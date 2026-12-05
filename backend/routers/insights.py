"""Skill-gap analysis and career-path optimization endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.dependencies import get_repository
from backend.repositories.base import OpportunityRepository
from backend.schemas import (
    CareerPathRequest,
    CareerPathResponse,
    LearningStepOut,
    SkillGapItemOut,
    SkillGapRequest,
    SkillGapResponse,
    UnlockedOpportunityOut,
)
from backend.services.career_path import optimize_career_path
from backend.services.skill_gap import analyze_skill_gaps

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.post(
    "/skill-gap",
    response_model=SkillGapResponse,
    summary="Analyze Skill Gaps & Unlocked Opportunities",
    description="Identify missing skills across eligible opportunities and rank them by how many opportunities each skill unlocks.",
)
async def skill_gap_analysis(
    payload: SkillGapRequest,
    repository: OpportunityRepository = Depends(get_repository),
) -> SkillGapResponse:
    report = analyze_skill_gaps(
        payload.skills,
        repository.list_all(),
        branch=payload.branch,
        academic_year=payload.academic_year,
        cgpa=payload.cgpa,
        top_n=payload.top_n,
    )
    return SkillGapResponse(
        current_skills=report.current_skills,
        eligible_opportunity_count=report.eligible_opportunity_count,
        ready_now_count=report.ready_now_count,
        gaps=[
            SkillGapItemOut(
                skill=g.skill,
                demand_count=g.demand_count,
                unlocked_count=g.unlocked_count,
                unlocked_opportunities=[
                    UnlockedOpportunityOut(
                        opportunity_id=u.opportunity_id,
                        title=u.title,
                        type=u.type,
                        new_match_ratio=u.new_match_ratio,
                    )
                    for u in g.unlocked_opportunities
                ],
            )
            for g in report.gaps
        ],
    )


@router.post(
    "/career-path",
    response_model=CareerPathResponse,
    summary="Optimize Career Learning Path",
    description="Generate a prerequisite-ordered, week-by-week skill roadmap tailored to weekly study hours.",
)
async def career_path_plan(
    payload: CareerPathRequest,
    repository: OpportunityRepository = Depends(get_repository),
) -> CareerPathResponse:
    plan = optimize_career_path(
        payload.current_skills,
        payload.target_skills or None,
        repository.list_all(),
        weekly_hours=payload.weekly_hours,
        branch=payload.branch,
        academic_year=payload.academic_year,
        cgpa=payload.cgpa,
    )
    return CareerPathResponse(
        current_skills=plan.current_skills,
        target_skills=plan.target_skills,
        weekly_hours=plan.weekly_hours,
        total_estimated_hours=plan.total_estimated_hours,
        total_weeks=plan.total_weeks,
        steps=[
            LearningStepOut(
                order=s.order,
                skill=s.skill,
                prerequisites=s.prerequisites,
                estimated_hours=s.estimated_hours,
                start_week=s.start_week,
                end_week=s.end_week,
                unlocks_count=s.unlocks_count,
            )
            for s in plan.steps
        ],
    )
