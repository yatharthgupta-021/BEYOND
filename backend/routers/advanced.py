"""Advanced AI Engine 2.1 endpoints for simulation, comparison, roadmaps, and advice."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from backend.config import Settings
from backend.dependencies import get_repository, get_settings
from backend.errors import AppError, ErrorCode
from backend.repositories.base import OpportunityRepository
from backend.schemas import (
    AdvancedAnalysisResponse,
    AdvancedAnalyzeRequest,
    AdvancedRoadmapRequest,
    AdvancedRoadmapResponse,
    ErrorResponse,
    OpportunityCompareRequest,
    OpportunityCompareResponse,
    ResumeAdviceRequest,
    ResumeAdviceResponse,
    SkillSimulationRequest,
    SkillSimulationResponse,
)
from backend.services.advanced_engine import (
    run_advanced_analysis,
    run_advanced_roadmap,
    run_opportunity_comparison,
    run_resume_advice,
    run_skill_simulation,
)

router = APIRouter(prefix="/advanced", tags=["Advanced AI 2.1"])


def _set_advanced_headers(response: Response) -> None:
    response.headers["X-AI-Mode"] = "real"
    response.headers["X-AI-Engine"] = "advanced_v2.1"


@router.post(
    "/analyze",
    response_model=AdvancedAnalysisResponse,
    summary="Run Full Advanced AI Engine 2.1 Analysis",
    description=(
        "Execute the complete BEYOND AI Engine 2.1 pipeline from resume text and/or "
        "user-provided profile fields, returning Skill Passport, provenance, active "
        "recommendations, groups, career paths, unlock metrics, Future Fit, roadmaps, "
        "and resume advice."
    ),
    responses={503: {"model": ErrorResponse, "description": "AI engine error or timeout."}},
)
async def advanced_analyze(
    payload: AdvancedAnalyzeRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
) -> AdvancedAnalysisResponse:
    result = await run_advanced_analysis(payload, repository.list_all(), settings)
    _set_advanced_headers(response)
    return AdvancedAnalysisResponse(
        engine_mode="advanced_v2.1",
        engine_version=str(result.get("engine_version") or "2.1.0"),
        analysis=result,
    )


@router.post(
    "/simulate-skills",
    response_model=SkillSimulationResponse,
    summary="Simulate Future Fit & Skill Impact",
    description=(
        "Interactively simulate adding hypothetical skills to evaluate Future Fit "
        "coverage for a specific opportunity or across the opportunity catalogue."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Target opportunity not found."},
        503: {"model": ErrorResponse, "description": "AI engine error or timeout."},
    },
)
async def simulate_skills(
    payload: SkillSimulationRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
) -> SkillSimulationResponse:
    target_opp = None
    if payload.opportunity_id is not None:
        target_opp = repository.get(payload.opportunity_id)
        if target_opp is None:
            raise AppError(
                code=ErrorCode.DATA_UNAVAILABLE,
                message=f"Opportunity '{payload.opportunity_id}' was not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                field="opportunity_id",
            )

    sim_result = await run_skill_simulation(
        payload, repository.list_all(), target_opp, settings
    )
    _set_advanced_headers(response)
    return SkillSimulationResponse(
        engine_mode="advanced_v2.1",
        student_skills=payload.student_skills,
        simulated_skills=payload.simulated_skills,
        future_fit=sim_result["future_fit"],
        skill_impact=sim_result["skill_impact"],
    )


@router.post(
    "/compare",
    response_model=OpportunityCompareResponse,
    summary="Compare Two Opportunities Side-by-Side",
    description=(
        "Compare two opportunities across skills, eligibility, deadlines, learning effort, "
        "and actionability priority using BEYOND AI Engine 2.1."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "One or both opportunities not found."},
        503: {"model": ErrorResponse, "description": "AI engine error or timeout."},
    },
)
async def compare_two_opportunities(
    payload: OpportunityCompareRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
) -> OpportunityCompareResponse:
    opp_a = repository.get(payload.opportunity_id_a)
    if opp_a is None:
        raise AppError(
            code=ErrorCode.DATA_UNAVAILABLE,
            message=f"Opportunity '{payload.opportunity_id_a}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            field="opportunity_id_a",
        )
    opp_b = repository.get(payload.opportunity_id_b)
    if opp_b is None:
        raise AppError(
            code=ErrorCode.DATA_UNAVAILABLE,
            message=f"Opportunity '{payload.opportunity_id_b}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            field="opportunity_id_b",
        )

    comparison = await run_opportunity_comparison(payload, opp_a, opp_b, settings)
    _set_advanced_headers(response)
    return OpportunityCompareResponse(
        engine_mode="advanced_v2.1",
        comparison=comparison,
    )


@router.post(
    "/roadmap",
    response_model=AdvancedRoadmapResponse,
    summary="Generate Deadline-Aware Learning Roadmap",
    description=(
        "Generate a prerequisite-ordered, curated-resource learning roadmap in one of "
        "five modes: selected_opportunity, upcoming_deadlines, career_path, "
        "budget_max_impact, or general_long_term."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Target opportunity not found."},
        503: {"model": ErrorResponse, "description": "AI engine error or timeout."},
    },
)
async def advanced_roadmap(
    payload: AdvancedRoadmapRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
) -> AdvancedRoadmapResponse:
    target_opp = None
    if payload.opportunity_id is not None:
        target_opp = repository.get(payload.opportunity_id)
        if target_opp is None:
            raise AppError(
                code=ErrorCode.DATA_UNAVAILABLE,
                message=f"Opportunity '{payload.opportunity_id}' was not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                field="opportunity_id",
            )

    roadmap = await run_advanced_roadmap(
        payload, repository.list_all(), target_opp, settings
    )
    _set_advanced_headers(response)
    return AdvancedRoadmapResponse(
        engine_mode="advanced_v2.1",
        roadmap=roadmap,
    )


@router.post(
    "/resume-advice",
    response_model=ResumeAdviceResponse,
    summary="Get Opportunity-Specific Resume Advice",
    description=(
        "Generate truthful, grounded resume improvement suggestions for a specific "
        "opportunity based on resume text and/or declared skills."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Target opportunity not found."},
        503: {"model": ErrorResponse, "description": "AI engine error or timeout."},
    },
)
async def resume_advice(
    payload: ResumeAdviceRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
) -> ResumeAdviceResponse:
    opp = repository.get(payload.opportunity_id)
    if opp is None:
        raise AppError(
            code=ErrorCode.DATA_UNAVAILABLE,
            message=f"Opportunity '{payload.opportunity_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            field="opportunity_id",
        )

    advice = await run_resume_advice(payload, opp, settings)
    _set_advanced_headers(response)
    return ResumeAdviceResponse(
        engine_mode="advanced_v2.1",
        advice=advice,
    )
