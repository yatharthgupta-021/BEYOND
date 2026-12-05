"""Service layer for BEYOND Advanced AI Engine 2.1 interactive endpoints."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from starlette.concurrency import run_in_threadpool

from backend.config import Settings
from backend.errors import AppError, ErrorCode
from backend.logging_conf import get_logger, log_event
from backend.schemas import (
    AdvancedAnalyzeRequest,
    AdvancedRoadmapRequest,
    OpportunityCompareRequest,
    ResumeAdviceRequest,
    SkillSimulationRequest,
)
from backend.services.opportunity_mapper import (
    map_opportunities_for_ai,
    map_opportunity_for_ai,
)

logger = get_logger("services.advanced_engine")


async def _run_engine_call(
    settings: Settings, operation: str, fn: Any, *args: Any, **kwargs: Any
) -> Any:
    """Execute a synchronous ai_engine call in a threadpool with timeout and error handling."""
    try:
        return await asyncio.wait_for(
            run_in_threadpool(fn, *args, **kwargs),
            timeout=settings.ai_engine_timeout_seconds,
        )
    except asyncio.TimeoutError as exc:
        log_event(
            logger,
            logging.ERROR,
            "advanced_engine_timeout",
            extra={"operation": operation, "timeout_seconds": settings.ai_engine_timeout_seconds},
        )
        raise AppError(
            code=ErrorCode.AI_ENGINE_ERROR,
            message=f"Advanced AI engine timed out during {operation}.",
            status_code=503,
            field=None,
        ) from exc
    except AppError:
        raise
    except Exception as exc:
        log_event(
            logger,
            logging.ERROR,
            "advanced_engine_error",
            extra={"operation": operation, "error": f"{type(exc).__name__}: {exc}"},
        )
        raise AppError(
            code=ErrorCode.AI_ENGINE_ERROR,
            message=f"Advanced AI engine failed during {operation}: {type(exc).__name__}.",
            status_code=503,
            field=None,
        ) from exc


def _build_user_profile(
    *,
    skills: list[str] | None = None,
    education: str | None = None,
    academic_year: int | None = None,
    cgpa: float | None = None,
    graduation_year: int | None = None,
    experience_years: float | None = None,
    interests: list[str] | None = None,
    preferred_locations: list[str] | str | None = None,
    preferred_work_mode: str | None = None,
) -> dict[str, Any]:
    profile: dict[str, Any] = {}
    if skills:
        profile["skills"] = list(skills)
    if education and education.strip():
        profile["education"] = education.strip()
    if academic_year is not None:
        profile["academic_year"] = academic_year
    if cgpa is not None:
        profile["cgpa"] = cgpa
    if graduation_year is not None:
        profile["graduation_year"] = graduation_year
    if experience_years is not None:
        profile["experience_years"] = experience_years
    if interests:
        profile["interests"] = [i.strip() for i in interests if i.strip()]
    if preferred_locations:
        profile["preferred_locations"] = preferred_locations
    if preferred_work_mode and preferred_work_mode.strip():
        profile["preferred_work_mode"] = preferred_work_mode.strip()
    return profile


async def run_advanced_analysis(
    payload: AdvancedAnalyzeRequest,
    opportunities: list[dict[str, Any]],
    settings: Settings,
) -> dict[str, Any]:
    """Run unified BEYOND 2.1 analysis from text and/or user-provided profile fields."""
    from ai_engine.recommendation_engine import analyze_student_from_text

    mapped_opps = map_opportunities_for_ai(opportunities)
    prefs = _build_user_profile(
        skills=payload.skills,
        education=payload.education,
        academic_year=payload.academic_year,
        cgpa=payload.cgpa,
        graduation_year=payload.graduation_year,
        experience_years=payload.experience_years,
        interests=payload.interests,
        preferred_locations=payload.preferred_locations,
        preferred_work_mode=payload.preferred_work_mode,
    )
    prefs["daily_learning_hours"] = payload.daily_learning_hours
    prefs["readiness_threshold"] = payload.readiness_threshold
    if payload.top_k is not None:
        prefs["top_k"] = payload.top_k
    if payload.category:
        prefs["category"] = payload.category

    return await _run_engine_call(
        settings,
        "analyze_student_from_text",
        analyze_student_from_text,
        payload.resume_text,
        mapped_opps,
        preferences=prefs,
        current_date=payload.current_date,
    )


async def run_skill_simulation(
    payload: SkillSimulationRequest,
    opportunities: list[dict[str, Any]],
    target_opp: dict[str, Any] | None,
    settings: Settings,
) -> dict[str, Any]:
    """Simulate Future Fit and Opportunity Unlock impact for hypothetical skills."""
    from ai_engine.future_fit import analyze_future_fit_batch, evaluate_future_fit
    from ai_engine.skill_impact import analyze_skill_impact

    config = {"daily_learning_hours": payload.daily_learning_hours}
    if target_opp is not None:
        mapped_one = map_opportunity_for_ai(target_opp)
        ff_result = await _run_engine_call(
            settings,
            "evaluate_future_fit",
            evaluate_future_fit,
            payload.student_skills,
            mapped_one,
            simulated_skills=payload.simulated_skills or None,
            current_date=payload.current_date,
            config=config,
        )
        return {
            "future_fit": ff_result,
            "skill_impact": None,
        }

    mapped_opps = map_opportunities_for_ai(opportunities)
    ff_batch = await _run_engine_call(
        settings,
        "analyze_future_fit_batch",
        analyze_future_fit_batch,
        payload.student_skills,
        mapped_opps,
        simulated_skills=payload.simulated_skills or None,
        current_date=payload.current_date,
        config=config,
        top_k=payload.top_k,
    )
    combined_skills = list(
        dict.fromkeys([*payload.student_skills, *payload.simulated_skills])
    )
    impact = await _run_engine_call(
        settings,
        "analyze_skill_impact",
        analyze_skill_impact,
        {"skills": combined_skills},
        mapped_opps,
        readiness_threshold=payload.readiness_threshold,
        current_date=payload.current_date,
        daily_learning_hours=payload.daily_learning_hours,
        top_k=payload.top_k,
    )
    return {
        "future_fit": ff_batch,
        "skill_impact": impact,
    }


async def run_opportunity_comparison(
    payload: OpportunityCompareRequest,
    opp_a: dict[str, Any],
    opp_b: dict[str, Any],
    settings: Settings,
) -> dict[str, Any]:
    """Compare two opportunities side-by-side using AI Engine 2.1."""
    from ai_engine.opportunity_comparator import compare_opportunities

    mapped_a = map_opportunity_for_ai(opp_a)
    mapped_b = map_opportunity_for_ai(opp_b)
    student_profile = _build_user_profile(
        skills=payload.skills,
        education=payload.education,
        academic_year=payload.academic_year,
        cgpa=payload.cgpa,
        graduation_year=payload.graduation_year,
        experience_years=payload.experience_years,
        interests=payload.interests,
        preferred_locations=payload.preferred_locations,
        preferred_work_mode=payload.preferred_work_mode,
    )
    if "skills" not in student_profile:
        student_profile["skills"] = []

    return await _run_engine_call(
        settings,
        "compare_opportunities",
        compare_opportunities,
        mapped_a,
        mapped_b,
        student_profile,
        current_date=payload.current_date,
        daily_learning_hours=payload.daily_learning_hours,
    )


async def run_advanced_roadmap(
    payload: AdvancedRoadmapRequest,
    opportunities: list[dict[str, Any]],
    target_opp: dict[str, Any] | None,
    settings: Settings,
) -> dict[str, Any]:
    """Generate a deadline-aware multi-mode learning roadmap using AI Engine 2.1."""
    from ai_engine.career_recommender import recommend_career_paths
    from ai_engine.roadmap_generator import generate_learning_roadmap
    from ai_engine.skill_impact import analyze_skill_impact

    mapped_opps = map_opportunities_for_ai(opportunities)
    mapped_target = map_opportunity_for_ai(target_opp) if target_opp is not None else None

    def _compute() -> dict[str, Any]:
        unlock_analysis = analyze_skill_impact(
            {"skills": payload.student_skills},
            mapped_opps,
            current_date=payload.current_date,
            daily_learning_hours=payload.daily_learning_hours,
            top_k=8,
        )
        career_paths = recommend_career_paths(
            payload.student_skills,
            opportunities=mapped_opps,
            student_profile={"skills": payload.student_skills},
            current_date=payload.current_date,
            top_k=5,
        )
        return generate_learning_roadmap(
            payload.student_skills,
            skill_impact_analysis=unlock_analysis,
            career_paths=career_paths,
            daily_learning_hours=payload.daily_learning_hours,
            max_skills=payload.max_skills,
            mode=payload.mode,
            target_opportunity=mapped_target,
            opportunities=mapped_opps,
            time_budget_hours=payload.time_budget_hours,
            current_date=payload.current_date,
        )

    return await _run_engine_call(settings, "generate_learning_roadmap", _compute)


async def run_resume_advice(
    payload: ResumeAdviceRequest,
    opp: dict[str, Any],
    settings: Settings,
) -> dict[str, Any]:
    """Generate truthful, opportunity-specific resume improvement advice."""
    from ai_engine.profile_analyzer import analyze_student_profile
    from ai_engine.resume_advisor import advise_resume_for_opportunity

    mapped_opp = map_opportunity_for_ai(opp)

    def _compute() -> dict[str, Any]:
        user_prof = {"skills": payload.skills} if payload.skills else None
        profile = analyze_student_profile(
            resume_text=payload.resume_text,
            user_profile=user_prof,
        )
        return advise_resume_for_opportunity(profile, mapped_opp)

    return await _run_engine_call(settings, "advise_resume_for_opportunity", _compute)
