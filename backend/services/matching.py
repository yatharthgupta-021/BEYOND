"""Matcher adapter: MockMatcher, RealMatcher, LocalMatcher, FallbackMatcher, and _normalise."""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Protocol

from starlette.concurrency import run_in_threadpool

from backend.config import Settings
from backend.errors import AppError, ErrorCode
from backend.logging_conf import get_logger, log_event
from backend.repositories.csv_repository import coerce_deadline, parse_skills_cell
from backend.schemas import (
    RecommendationItem,
    RecommendationResponse,
    StudentProfile,
    StudentProfileDraft,
)
from backend.services.eligibility import evaluate_eligibility
from backend.services.explainability import compute_explainable_score
from backend.services.opportunity_mapper import map_opportunities_for_ai
from backend.services.ranking import rank_recommendations
from backend.services.skills import extract_skills_fallback, normalize_skill_list

logger = get_logger("services.matching")

_TOKEN_RE = re.compile(r"[a-z0-9\+\#\.]{2,}", re.IGNORECASE)
_STOP_WORDS = {
    "and",
    "the",
    "for",
    "with",
    "from",
    "that",
    "this",
    "your",
    "will",
    "are",
    "using",
    "into",
    "build",
    "learn",
    "work",
}


class Matcher(Protocol):
    """Unified recommendation interface used by POST /recommendations."""

    mode_name: str
    last_mode: str

    async def recommend(
        self, profile: StudentProfileDraft, opportunities: list[dict[str, Any]]
    ) -> RecommendationResponse:
        ...


def _warn_coercion_once(warned: set[str], key: str, detail: str) -> None:
    if key not in warned:
        warned.add(key)
        log_event(
            logger,
            logging.WARNING,
            "ai_output_coerced",
            extra={"coercion": key, "detail": detail},
        )


def _coerce_opportunity_id(raw: Any) -> int | str:
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    text = str(raw).strip() if raw is not None else ""
    if not text:
        return 0
    try:
        return int(text)
    except ValueError:
        return text


def _coerce_score(raw: Any, warned: set[str]) -> int | float:
    if isinstance(raw, bool) or raw is None:
        _warn_coercion_once(warned, "missing_or_bool_score", "Defaulted invalid score to 0")
        return 0

    try:
        numeric: int | float
        if isinstance(raw, int):
            numeric = raw
        elif isinstance(raw, float):
            numeric = raw
        else:
            parsed = float(str(raw).strip())
            _warn_coercion_once(warned, "string_score", "Converted string score to numeric")
            numeric = int(parsed) if parsed.is_integer() else parsed
    except (ValueError, TypeError):
        _warn_coercion_once(warned, "unparseable_score", "Defaulted unparseable score to 0")
        return 0

    if isinstance(numeric, float) and 0.0 <= numeric <= 1.0:
        _warn_coercion_once(
            warned, "unit_similarity_score", "Scaled 0..1 similarity score to 0..100"
        )
        numeric = round(numeric * 100.0, 1)

    if isinstance(numeric, int):
        return max(0, min(100, numeric))
    return round(max(0.0, min(100.0, float(numeric))), 1)


def _coerce_skill_list(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, (list, tuple, set)):
        return normalize_skill_list(str(s) for s in raw if str(s).strip())
    if isinstance(raw, str):
        return normalize_skill_list(parse_skills_cell(raw))
    return []


def _normalise(
    ai_result: Any,
    *,
    opportunities: list[dict[str, Any]] | None = None,
    student_skills: list[str] | None = None,
    top_k: int = 10,
    min_score: float = 0.0,
) -> RecommendationResponse:
    """Normalise tolerated ai_engine output variants onto the frozen contract."""
    warned: set[str] = set()
    opp_lookup: dict[str, dict[str, Any]] = {
        str(row.get("id")): row for row in (opportunities or []) if row.get("id") is not None
    }

    raw_items: list[Any]
    if isinstance(ai_result, list):
        _warn_coercion_once(warned, "bare_list", "Wrapped bare list into recommendations")
        raw_items = ai_result
    elif isinstance(ai_result, dict):
        if isinstance(ai_result.get("recommendations"), list):
            raw_items = ai_result["recommendations"]
        elif isinstance(ai_result.get("results"), list):
            _warn_coercion_once(warned, "results_key", "Mapped 'results' to 'recommendations'")
            raw_items = ai_result["results"]
        elif isinstance(ai_result.get("data"), list):
            _warn_coercion_once(warned, "data_key", "Mapped 'data' to 'recommendations'")
            raw_items = ai_result["data"]
        else:
            _warn_coercion_once(
                warned, "missing_recommendations_key", "No list found; defaulted to empty"
            )
            raw_items = []
    else:
        _warn_coercion_once(
            warned, "unexpected_top_type", f"Unexpected {type(ai_result).__name__}; defaulted to empty"
        )
        raw_items = []

    normalised_items: list[RecommendationItem] = []
    deadline_warned: set[str] = set()

    for idx, entry in enumerate(raw_items):
        if not isinstance(entry, dict):
            _warn_coercion_once(warned, "non_dict_item", "Skipped non-dict recommendation item")
            continue

        # opportunity_id
        if "opportunity_id" in entry:
            raw_id = entry["opportunity_id"]
        elif "id" in entry:
            _warn_coercion_once(warned, "id_alias", "Mapped 'id' to 'opportunity_id'")
            raw_id = entry["id"]
        elif "opp_id" in entry:
            _warn_coercion_once(warned, "opp_id_alias", "Mapped 'opp_id' to 'opportunity_id'")
            raw_id = entry["opp_id"]
        else:
            _warn_coercion_once(warned, "missing_id", "Synthesized missing opportunity_id")
            raw_id = idx + 1

        opp_id = _coerce_opportunity_id(raw_id)
        opp_meta = opp_lookup.get(str(opp_id), {})

        # match_score
        if "match_score" in entry:
            raw_score = entry["match_score"]
        elif "score" in entry:
            _warn_coercion_once(warned, "score_alias", "Mapped 'score' to 'match_score'")
            raw_score = entry["score"]
        elif "similarity" in entry:
            _warn_coercion_once(warned, "similarity_alias", "Mapped 'similarity' to 'match_score'")
            raw_score = entry["similarity"]
        else:
            raw_score = 0
        score = _coerce_score(raw_score, warned)

        # matched_skills
        if "matched_skills" in entry:
            raw_matched = entry["matched_skills"]
        elif "matched" in entry:
            _warn_coercion_once(warned, "matched_alias", "Mapped 'matched' to 'matched_skills'")
            raw_matched = entry["matched"]
        elif "skills_matched" in entry:
            _warn_coercion_once(
                warned, "skills_matched_alias", "Mapped 'skills_matched' to 'matched_skills'"
            )
            raw_matched = entry["skills_matched"]
        else:
            raw_matched = []

        # missing_skills
        if "missing_skills" in entry:
            raw_missing = entry["missing_skills"]
        elif "missing" in entry:
            _warn_coercion_once(warned, "missing_alias", "Mapped 'missing' to 'missing_skills'")
            raw_missing = entry["missing"]
        elif "skill_gap" in entry:
            _warn_coercion_once(warned, "skill_gap_alias", "Mapped 'skill_gap' to 'missing_skills'")
            raw_missing = entry["skill_gap"]
        else:
            raw_missing = []

        # explanation
        raw_explanation = (
            entry.get("explanation")
            or entry.get("why")
            or entry.get("reason")
            or entry.get("rationale")
        )
        if "explanation" not in entry and raw_explanation:
            _warn_coercion_once(warned, "explanation_alias", "Mapped rationale alias to 'explanation'")
        explanation = (
            str(raw_explanation).strip()
            if raw_explanation
            else "Matched based on your profile skills and background."
        )

        # deadline
        if "deadline" in entry:
            raw_deadline = entry["deadline"]
        elif "deadline_date" in entry:
            _warn_coercion_once(
                warned, "deadline_date_alias", "Mapped 'deadline_date' to 'deadline'"
            )
            raw_deadline = entry["deadline_date"]
        elif "last_date" in entry:
            _warn_coercion_once(warned, "last_date_alias", "Mapped 'last_date' to 'deadline'")
            raw_deadline = entry["last_date"]
        else:
            raw_deadline = opp_meta.get("deadline", "")

        deadline = coerce_deadline(raw_deadline, deadline_warned)
        title = str(entry.get("title") or opp_meta.get("title") or f"Opportunity {opp_id}").strip()
        opp_type = str(entry.get("type") or opp_meta.get("type") or "Opportunity").strip()

        normalised_items.append(
            RecommendationItem(
                opportunity_id=opp_id,
                title=title,
                type=opp_type,
                match_score=score,
                matched_skills=_coerce_skill_list(raw_matched),
                missing_skills=_coerce_skill_list(raw_missing),
                explanation=explanation,
                deadline=deadline,
            )
        )

    ranked = rank_recommendations(normalised_items, top_k=top_k, min_score=min_score)

    profile_skills = list(student_skills or [])
    if isinstance(ai_result, dict) and isinstance(ai_result.get("student_profile"), dict):
        sp_skills = ai_result["student_profile"].get("skills")
        if isinstance(sp_skills, list) and sp_skills:
            profile_skills = normalize_skill_list(str(s) for s in sp_skills)

    return RecommendationResponse(
        student_profile=StudentProfile(skills=profile_skills),
        recommendations=ranked,
    )


class MockMatcher:
    """Deterministic Phase 1 mock matcher built through the frozen Pydantic models."""

    mode_name = "mock"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.last_mode = "mock"
        self.engine_indicator = "mock"

    async def recommend(
        self,
        profile: StudentProfileDraft,
        opportunities: list[dict[str, Any]],
        *,
        extra_note: str = "",
    ) -> RecommendationResponse:
        log_event(
            logger,
            logging.INFO,
            "ai_mode_selected",
            extra={"mode": self.mode_name, "skill_count": len(profile.skills)},
        )

        no_skills_note = (
            " No specific skills detected in resume; showing sample recommendations."
            if not profile.skills
            else ""
        )
        suffix = f"{no_skills_note}{extra_note}"

        raw_items = [
            RecommendationItem(
                opportunity_id=101,
                title="Python Developer Intern",
                type="Internship",
                match_score=89,
                matched_skills=["Python", "SQL"],
                missing_skills=["Git"],
                explanation=f"Strong match because of Python and SQL.{suffix}",
                deadline="2026-12-20",
            ),
            RecommendationItem(
                opportunity_id=102,
                title="Backend Engineering Fellowship",
                type="Training",
                match_score=76,
                matched_skills=["Python"],
                missing_skills=["FastAPI", "Docker"],
                explanation=(
                    "Good foundational match on Python; adding FastAPI and Docker "
                    f"will strengthen your profile.{suffix}"
                ),
                deadline="2027-01-15",
            ),
            RecommendationItem(
                opportunity_id=103,
                title="Open Data & Analytics Hackathon",
                type="Hackathon",
                match_score=64,
                matched_skills=["SQL"],
                missing_skills=["Git", "Data Analysis"],
                explanation=f"Relevant SQL background for the data engineering track.{suffix}",
                deadline="2027-02-01",
            ),
        ]

        ranked = rank_recommendations(
            raw_items,
            top_k=self._settings.top_k_recommendations,
            min_score=self._settings.min_match_score,
        )

        self.last_mode = "mock"
        return RecommendationResponse(
            student_profile=StudentProfile(skills=list(profile.skills)),
            recommendations=ranked,
        )


def _tokenize(text: str) -> set[str]:
    return {
        tok
        for tok in _TOKEN_RE.findall(text.lower())
        if tok not in _STOP_WORDS
    }


class LocalMatcher:
    """Deterministic local rule + text-overlap matcher over opportunity CSV records."""

    mode_name = "fallback"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.last_mode = "fallback"
        self.engine_indicator = "local_fallback"

    async def recommend(
        self, profile: StudentProfileDraft, opportunities: list[dict[str, Any]]
    ) -> RecommendationResponse:
        # Extract fallback skills from resume_text if not already provided
        raw_skills = (
            profile.skills
            if profile.skills
            else extract_skills_fallback(profile.resume_text)
        )
        student_skills = normalize_skill_list(raw_skills)
        student_skill_map = {s.lower(): s for s in student_skills}
        resume_tokens = _tokenize(
            f"{profile.resume_text} {' '.join(profile.interests)}"
        )

        items: list[RecommendationItem] = []
        has_explicit_eligibility_profile = (
            profile.branch is not None
            or profile.academic_year is not None
            or profile.cgpa is not None
        )

        for idx, opp in enumerate(opportunities):
            elig_eval = evaluate_eligibility(
                opp,
                branch=profile.branch,
                academic_year=profile.academic_year,
                cgpa=profile.cgpa,
                filter_expired=True,
            )
            if has_explicit_eligibility_profile and not elig_eval.eligible:
                continue
            if elig_eval.expired:
                continue

            opp_id = _coerce_opportunity_id(opp.get("id", idx + 1))
            title = str(opp.get("title") or f"Opportunity {opp_id}").strip()
            opp_type = str(opp.get("type") or "Opportunity").strip()
            description = str(opp.get("description") or "").strip()
            deadline = str(opp.get("deadline") or "")

            opp_skills = normalize_skill_list(
                parse_skills_cell(opp.get("skills"))
            )

            matched = [s for s in opp_skills if s.lower() in student_skill_map]
            missing = [s for s in opp_skills if s.lower() not in student_skill_map]

            opp_tokens = _tokenize(f"{title} {description} {' '.join(opp_skills)}")
            text_ratio = (
                len(resume_tokens & opp_tokens) / len(opp_tokens)
                if (resume_tokens and opp_tokens)
                else 0.0
            )

            breakdown = compute_explainable_score(
                matched_skills=matched,
                missing_skills=missing,
                total_opp_skills=len(opp_skills),
                text_overlap_ratio=text_ratio,
                eligibility_eval=elig_eval,
                deadline=deadline,
                student_has_skills=bool(student_skills),
            )

            items.append(
                RecommendationItem(
                    opportunity_id=opp_id,
                    title=title,
                    type=opp_type,
                    match_score=breakdown.total_score,
                    matched_skills=matched,
                    missing_skills=missing,
                    explanation=breakdown.explanation,
                    deadline=deadline,
                )
            )

        ranked = rank_recommendations(
            items,
            top_k=self._settings.top_k_recommendations,
            min_score=self._settings.min_match_score,
        )
        self.last_mode = "fallback"
        return RecommendationResponse(
            student_profile=StudentProfile(skills=student_skills),
            recommendations=ranked,
        )


def _build_advanced_response(ai_result: dict[str, Any]) -> RecommendationResponse:
    """Convert AI Engine 2.1 unified output into RecommendationResponse without re-ranking."""
    deadline_warned: set[str] = set()
    detected_skills = [
        str(s) for s in (ai_result.get("detected_skills") or []) if str(s).strip()
    ]
    active_recs = ai_result.get("active_recommendations") or []

    items: list[RecommendationItem] = []
    for rec in active_recs:
        if not isinstance(rec, dict):
            continue
        opp_id = _coerce_opportunity_id(rec.get("opportunity_id"))
        raw_score = rec.get("match_score", 0)
        if isinstance(raw_score, bool) or raw_score is None:
            score: int | float = 0
        elif isinstance(raw_score, int):
            score = max(0, min(100, raw_score))
        else:
            fscore = max(0.0, min(100.0, float(raw_score)))
            score = int(fscore) if fscore.is_integer() else round(fscore, 1)

        matched = [str(s) for s in (rec.get("matched_skills") or []) if str(s).strip()]
        missing = [str(s) for s in (rec.get("missing_skills") or []) if str(s).strip()]
        explanation = str(
            rec.get("advanced_explanation")
            or rec.get("explanation")
            or "Matched based on your profile."
        ).strip()
        deadline = coerce_deadline(rec.get("deadline"), deadline_warned)

        items.append(
            RecommendationItem(
                opportunity_id=opp_id,
                title=str(rec.get("title") or f"Opportunity {opp_id}").strip(),
                type=str(rec.get("type") or "Opportunity").strip(),
                match_score=score,
                matched_skills=matched,
                missing_skills=missing,
                explanation=explanation,
                deadline=deadline,
            )
        )

    engine_version = str(ai_result.get("engine_version") or "2.1.0")
    advanced_payload = dict(ai_result)
    # Expose full unfiltered list clearly under all_recommendations as well
    if "recommendations" in advanced_payload and "all_recommendations" not in advanced_payload:
        advanced_payload["all_recommendations"] = advanced_payload.pop("recommendations")

    return RecommendationResponse(
        student_profile=StudentProfile(skills=detected_skills),
        recommendations=items,
        engine_mode=f"advanced_v{engine_version}",
        advanced_analysis=advanced_payload,
    )


class RealMatcher:
    """Adapter wrapping BEYOND Advanced AI Engine 2.1 via lazy import + threadpool."""

    mode_name = "real"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.last_mode = "real"
        self.engine_indicator = "advanced_v2.1"

    async def recommend(
        self, profile: StudentProfileDraft, opportunities: list[dict[str, Any]]
    ) -> RecommendationResponse:
        try:
            from ai_engine.recommendation_engine import (
                analyze_student,
                analyze_student_from_text,
            )

            use_v21 = True
        except ImportError:
            use_v21 = False

        if not use_v21:
            try:
                from ai_engine.matcher import get_recommendations

                ai_profile = profile.to_ai_dict()
                raw_result = await asyncio.wait_for(
                    run_in_threadpool(get_recommendations, ai_profile, opportunities),
                    timeout=self._settings.ai_engine_timeout_seconds,
                )
            except Exception as exc:
                if self._settings.ai_engine_mode == "real":
                    raise AppError(
                        code=ErrorCode.AI_ENGINE_ERROR,
                        message=f"AI engine failed: {type(exc).__name__}.",
                        status_code=503,
                        field="resume",
                    ) from exc
                raise
            self.last_mode = "real"
            self.engine_indicator = "legacy_v1.0"
            return _normalise(
                raw_result,
                opportunities=opportunities,
                student_skills=profile.skills,
                top_k=self._settings.top_k_recommendations,
                min_score=self._settings.min_match_score,
            )

        mapped_opps = map_opportunities_for_ai(opportunities)
        prefs = profile.to_ai_preferences(
            daily_learning_hours=self._settings.default_daily_learning_hours,
            readiness_threshold=self._settings.default_readiness_threshold,
            top_k=self._settings.top_k_recommendations,
        )

        try:
            if profile.resume_text or not profile.pdf_bytes:
                ai_result = await asyncio.wait_for(
                    run_in_threadpool(
                        analyze_student_from_text,
                        profile.resume_text,
                        mapped_opps,
                        prefs,
                    ),
                    timeout=self._settings.ai_engine_timeout_seconds,
                )
            else:
                ai_result = await asyncio.wait_for(
                    run_in_threadpool(
                        analyze_student,
                        profile.pdf_bytes,
                        mapped_opps,
                        prefs,
                    ),
                    timeout=self._settings.ai_engine_timeout_seconds,
                )
        except asyncio.TimeoutError as exc:
            log_event(
                logger,
                logging.ERROR,
                "ai_engine_timeout",
                extra={"timeout_seconds": self._settings.ai_engine_timeout_seconds},
            )
            if self._settings.ai_engine_mode == "real":
                raise AppError(
                    code=ErrorCode.AI_ENGINE_ERROR,
                    message="Advanced AI engine timed out while analyzing the resume.",
                    status_code=503,
                    field="resume",
                ) from exc
            raise
        except AppError:
            raise
        except Exception as exc:
            log_event(
                logger,
                logging.ERROR,
                "ai_engine_failure",
                extra={"error": f"{type(exc).__name__}: {exc}"},
            )
            if self._settings.ai_engine_mode == "real":
                raise AppError(
                    code=ErrorCode.AI_ENGINE_ERROR,
                    message=f"Advanced AI engine failed: {type(exc).__name__}.",
                    status_code=503,
                    field="resume",
                ) from exc
            raise

        self.last_mode = "real"
        self.engine_indicator = f"advanced_v{ai_result.get('engine_version', '2.1.0')}"
        return _build_advanced_response(ai_result)


class FallbackMatcher:
    """Wraps RealMatcher; falls back deterministically to LocalMatcher or MockMatcher on failure."""

    mode_name = "auto"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._real = RealMatcher(settings)
        self._local = LocalMatcher(settings)
        self._mock = MockMatcher(settings)
        self.last_mode = "fallback"
        self.engine_indicator = "local_fallback"

    async def recommend(
        self, profile: StudentProfileDraft, opportunities: list[dict[str, Any]]
    ) -> RecommendationResponse:
        try:
            response = await self._real.recommend(profile, opportunities)
            self.last_mode = "real"
            self.engine_indicator = getattr(self._real, "engine_indicator", "advanced_v2.1")
            log_event(
                logger,
                logging.INFO,
                "ai_mode_selected",
                extra={
                    "mode": "real",
                    "engine": self.engine_indicator,
                    "count": len(response.recommendations),
                },
            )
            return response
        except Exception as exc:
            log_event(
                logger,
                logging.WARNING,
                "ai_engine_fallback",
                extra={
                    "reason": f"{type(exc).__name__}: {exc}",
                    "has_opportunities": bool(opportunities),
                },
            )
            self.last_mode = "fallback"
            self.engine_indicator = "local_fallback"
            if opportunities:
                return await self._local.recommend(profile, opportunities)
            return await self._mock.recommend(
                profile,
                opportunities,
                extra_note=" AI engine unavailable, showing sample results.",
            )
