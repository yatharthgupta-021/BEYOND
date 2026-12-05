"""Opportunity listing and lookup endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, status

from backend.dependencies import get_repository
from backend.errors import AppError, ErrorCode
from backend.repositories.base import OpportunityRepository
from backend.schemas import ErrorResponse, OpportunitiesListResponse
from backend.services.eligibility import evaluate_eligibility

router = APIRouter(prefix="/opportunities", tags=["Opportunities"])


@router.get(
    "",
    response_model=OpportunitiesListResponse,
    summary="List Opportunities",
    description=(
        "Returns opportunity records loaded from the shared CSV dataset. "
        "If the dataset file is missing, returns count=0 and an empty list."
    ),
)
async def list_opportunities(
    type: str | None = Query(default=None, description="Filter by opportunity type (case-insensitive)."),
    skill: str | None = Query(default=None, description="Filter by required skill substring."),
    q: str | None = Query(default=None, description="Search title, description, or eligibility."),
    branch: str | None = Query(default=None, description="Filter by eligible branch (e.g., CSE, IT, ECE)."),
    year: int | None = Query(default=None, ge=1, le=4, description="Filter by eligible academic year (1-4)."),
    cgpa: float | None = Query(default=None, ge=0.0, le=10.0, description="Filter by student CGPA."),
    active_only: bool = Query(default=False, description="Exclude opportunities with expired deadlines."),
    limit: int = Query(default=50, ge=1, le=200, description="Maximum items to return."),
    repository: OpportunityRepository = Depends(get_repository),
) -> OpportunitiesListResponse:
    items = repository.list_all()

    if type:
        target_type = type.strip().lower()
        items = [
            row for row in items if str(row.get("type", "")).strip().lower() == target_type
        ]

    if skill:
        target_skill = skill.strip().lower()
        items = [
            row
            for row in items
            if any(target_skill in str(s).lower() for s in (row.get("skills") or []))
        ]

    if q:
        needle = q.strip().lower()
        items = [
            row
            for row in items
            if needle in str(row.get("title", "")).lower()
            or needle in str(row.get("description", "")).lower()
            or needle in str(row.get("eligibility", "")).lower()
        ]

    if active_only or branch is not None or year is not None or cgpa is not None:
        items = [
            row
            for row in items
            if evaluate_eligibility(
                row,
                branch=branch,
                academic_year=year,
                cgpa=cgpa,
                filter_expired=active_only,
            ).eligible
        ]

    sliced = items[:limit]
    return OpportunitiesListResponse(count=len(sliced), items=sliced)


@router.get(
    "/{opportunity_id}",
    response_model=dict[str, Any],
    summary="Get Opportunity by ID",
    description="Returns a single opportunity record or 404 with the standard error envelope.",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Opportunity not found or dataset unavailable.",
        }
    },
)
async def get_opportunity(
    opportunity_id: str,
    repository: OpportunityRepository = Depends(get_repository),
) -> dict[str, Any]:
    record = repository.get(opportunity_id)
    if record is None:
        raise AppError(
            code=ErrorCode.DATA_UNAVAILABLE,
            message=f"Opportunity '{opportunity_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            field="id",
        )
    return record
