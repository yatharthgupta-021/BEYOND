"""Dynamic, transparent score breakdown and explanation builder."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from backend.services.eligibility import EligibilityEvaluation, days_until_deadline


@dataclass(frozen=True)
class ScoreBreakdown:
    """Understandable sub-score components summing to total_score (0..100)."""

    skill_score: float       # 0..65
    text_score: float        # 0..15
    eligibility_score: float # 0..15
    deadline_score: float    # 0..5
    total_score: int         # 0..100
    explanation: str


def compute_explainable_score(
    *,
    matched_skills: list[str],
    missing_skills: list[str],
    total_opp_skills: int,
    text_overlap_ratio: float,
    eligibility_eval: EligibilityEvaluation,
    deadline: str,
    student_has_skills: bool,
    reference_date: date | None = None,
    mode_prefix: str = "Local rule match (AI engine unavailable)",
) -> ScoreBreakdown:
    """Compute a deterministic, component-wise explainable score in 0..100."""
    if total_opp_skills > 0:
        skill_ratio = len(matched_skills) / total_opp_skills
        skill_pts = round(skill_ratio * 65.0, 1)
    else:
        skill_pts = round(min(1.0, max(0.0, text_overlap_ratio)) * 65.0, 1)

    text_pts = round(min(1.0, max(0.0, text_overlap_ratio)) * 15.0, 1)
    elig_pts = round(eligibility_eval.score_factor * 15.0, 1) if eligibility_eval.eligible else 0.0

    delta = days_until_deadline(deadline, reference_date=reference_date)
    if delta is None:
        deadline_pts = 2.0
    elif delta < 0:
        deadline_pts = 0.0
    elif delta >= 7:
        deadline_pts = 5.0
    else:
        deadline_pts = 3.0

    raw_total = skill_pts + text_pts + elig_pts + deadline_pts
    if not eligibility_eval.eligible:
        raw_total = min(raw_total, 25.0)
    total = max(0, min(100, int(round(raw_total))))

    parts: list[str] = [
        f"{mode_prefix} [score {total}/100: skills {skill_pts:.0f}/65, "
        f"text {text_pts:.0f}/15, eligibility {elig_pts:.0f}/15, deadline {deadline_pts:.0f}/5]."
    ]
    if not student_has_skills:
        parts.append("No specific skills detected in profile.")
    elif matched_skills:
        parts.append(f"Matched: {', '.join(matched_skills)}.")
    else:
        parts.append("No direct skill overlap yet.")

    if missing_skills:
        parts.append(f"Missing: {', '.join(missing_skills[:4])}.")
    if not eligibility_eval.eligible and eligibility_eval.reasons:
        parts.append(f"Eligibility note: {eligibility_eval.reasons[0]}")

    return ScoreBreakdown(
        skill_score=skill_pts,
        text_score=text_pts,
        eligibility_score=elig_pts,
        deadline_score=deadline_pts,
        total_score=total,
        explanation=" ".join(parts),
    )
