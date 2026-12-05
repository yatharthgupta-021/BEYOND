"""Manual student profile management and profile-based recommendation endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request, Response

from backend.dependencies import get_matcher, get_repository
from backend.errors import AppError, ErrorCode
from backend.repositories.base import OpportunityRepository
from backend.schemas import (
    ErrorResponse,
    ManualProfileRequest,
    RecommendationResponse,
    StudentProfileDraft,
    StudentProfileRecord,
)
from backend.services.matching import Matcher
from backend.services.skills import normalize_skill_list

router = APIRouter(prefix="/profiles", tags=["Profiles"])


def _get_profile_store(request: Request) -> dict[str, StudentProfileRecord]:
    store = getattr(request.app.state, "profile_store", None)
    if store is None:
        store = {}
        request.app.state.profile_store = store
    return store


@router.post(
    "",
    response_model=StudentProfileRecord,
    status_code=201,
    summary="Create Manual Student Profile",
    description="Create and normalize a manually entered student profile for recommendations and career insights.",
)
async def create_profile(
    payload: ManualProfileRequest,
    request: Request,
) -> StudentProfileRecord:
    profile_id = uuid.uuid4().hex[:12]
    record = StudentProfileRecord(
        profile_id=profile_id,
        name=payload.name.strip(),
        branch=payload.branch.strip().upper() if payload.branch else None,
        academic_year=payload.academic_year,
        cgpa=payload.cgpa,
        education=payload.education.strip(),
        skills=normalize_skill_list(payload.skills),
        interests=[i.strip() for i in payload.interests if i.strip()],
        weekly_hours=payload.weekly_hours,
    )
    _get_profile_store(request)[profile_id] = record
    return record


@router.get(
    "/{profile_id}",
    response_model=StudentProfileRecord,
    summary="Get Student Profile by ID",
    description="Retrieve a previously created manual student profile.",
    responses={404: {"model": ErrorResponse, "description": "Profile not found."}},
)
async def get_profile(profile_id: str, request: Request) -> StudentProfileRecord:
    record = _get_profile_store(request).get(profile_id.strip())
    if record is None:
        raise AppError(
            code=ErrorCode.DATA_UNAVAILABLE,
            message=f"Profile '{profile_id}' was not found.",
            status_code=404,
            field="profile_id",
        )
    return record


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    response_model_exclude_none=True,
    summary="Recommend Opportunities from Manual Profile",
    description="Generate ranked recommendations from a manually entered JSON student profile without uploading a PDF.",
)
async def recommend_for_manual_profile(
    payload: ManualProfileRequest,
    response: Response,
    repository: OpportunityRepository = Depends(get_repository),
    matcher: Matcher = Depends(get_matcher),
) -> RecommendationResponse:
    norm_skills = normalize_skill_list(payload.skills)
    draft = StudentProfileDraft(
        name=payload.name.strip(),
        skills=norm_skills,
        education=payload.education.strip(),
        interests=[i.strip() for i in payload.interests if i.strip()],
        branch=payload.branch.strip().upper() if payload.branch else None,
        academic_year=payload.academic_year,
        cgpa=payload.cgpa,
        weekly_hours=payload.weekly_hours,
        has_user_skills=bool(norm_skills),
        has_user_education=bool(payload.education and payload.education.strip()),
        resume_text="",
    )
    opportunities = repository.list_all()
    result = await matcher.recommend(draft, opportunities)
    response.headers["X-AI-Mode"] = getattr(
        matcher, "last_mode", getattr(matcher, "mode_name", "mock")
    )
    response.headers["X-AI-Engine"] = getattr(
        matcher, "engine_indicator", response.headers["X-AI-Mode"]
    )
    return result
