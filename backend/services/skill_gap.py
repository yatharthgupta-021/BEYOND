"""Dynamic skill-gap analysis and unlocked-opportunities estimator."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

from backend.repositories.csv_repository import parse_skills_cell
from backend.services.eligibility import evaluate_eligibility
from backend.services.skills import normalize_skill_list


@dataclass(frozen=True)
class UnlockedOpportunitySummary:
    """Opportunity unlocked or meaningfully improved by learning a missing skill."""

    opportunity_id: int | str
    title: str
    type: str
    new_match_ratio: float


@dataclass(frozen=True)
class SkillGapItem:
    """Single missing skill with unlock impact metrics."""

    skill: str
    demand_count: int
    unlocked_count: int
    unlocked_opportunities: list[UnlockedOpportunitySummary] = field(default_factory=list)


@dataclass(frozen=True)
class SkillGapReport:
    """Aggregated skill-gap report for a student profile."""

    current_skills: list[str]
    eligible_opportunity_count: int
    ready_now_count: int
    gaps: list[SkillGapItem]


def analyze_skill_gaps(
    student_skills: list[str],
    opportunities: list[dict[str, Any]],
    *,
    branch: str | None = None,
    academic_year: int | None = None,
    cgpa: float | None = None,
    top_n: int = 8,
    unlock_threshold: float = 0.5,
    reference_date: date | None = None,
) -> SkillGapReport:
    """Identify missing skills and which opportunities each skill unlocks."""
    norm_student = normalize_skill_list(student_skills)
    student_set = {s.lower() for s in norm_student}

    eligible_opps: list[tuple[dict[str, Any], list[str]]] = []
    ready_now = 0

    for opp in opportunities:
        ev = evaluate_eligibility(
            opp,
            branch=branch,
            academic_year=academic_year,
            cgpa=cgpa,
            reference_date=reference_date,
            filter_expired=True,
        )
        if not ev.eligible:
            continue

        opp_skills = normalize_skill_list(parse_skills_cell(opp.get("skills")))
        if not opp_skills:
            continue

        eligible_opps.append((opp, opp_skills))
        matched_now = sum(1 for s in opp_skills if s.lower() in student_set)
        if (matched_now / len(opp_skills)) >= unlock_threshold:
            ready_now += 1

    # Collect every missing skill across eligible opportunities
    candidate_skills: dict[str, str] = {}
    for _, opp_skills in eligible_opps:
        for skill in opp_skills:
            low = skill.lower()
            if low not in student_set and low not in candidate_skills:
                candidate_skills[low] = skill

    gap_items: list[SkillGapItem] = []
    for low_skill, display_skill in candidate_skills.items():
        demand_count = 0
        unlocked: list[UnlockedOpportunitySummary] = []

        for opp, opp_skills in eligible_opps:
            opp_low = [s.lower() for s in opp_skills]
            if low_skill not in opp_low:
                continue
            demand_count += 1

            before_ratio = sum(1 for s in opp_low if s in student_set) / len(opp_low)
            after_ratio = sum(
                1 for s in opp_low if (s in student_set or s == low_skill)
            ) / len(opp_low)

            if before_ratio < unlock_threshold <= after_ratio:
                unlocked.append(
                    UnlockedOpportunitySummary(
                        opportunity_id=opp.get("id", 0),
                        title=str(opp.get("title") or ""),
                        type=str(opp.get("type") or "Opportunity"),
                        new_match_ratio=round(after_ratio, 2),
                    )
                )

        unlocked.sort(key=lambda u: (-u.new_match_ratio, str(u.opportunity_id)))
        gap_items.append(
            SkillGapItem(
                skill=display_skill,
                demand_count=demand_count,
                unlocked_count=len(unlocked),
                unlocked_opportunities=unlocked,
            )
        )

    gap_items.sort(key=lambda g: (-g.unlocked_count, -g.demand_count, g.skill))
    return SkillGapReport(
        current_skills=norm_student,
        eligible_opportunity_count=len(eligible_opps),
        ready_now_count=ready_now,
        gaps=gap_items[: max(1, top_n)],
    )
