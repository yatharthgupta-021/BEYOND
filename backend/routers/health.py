"""Root, health check, and version endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from backend.config import Settings
from backend.dependencies import (
    ai_engine_status,
    ai_engine_version,
    get_effective_ai_mode,
    get_repository,
    get_settings,
)
from backend.repositories.base import OpportunityRepository
from backend.schemas import (
    DatasetStatus,
    HealthResponse,
    RootResponse,
    VersionResponse,
)

router = APIRouter(tags=["System"])


@router.get(
    "/",
    response_model=RootResponse,
    summary="API Root",
    description="Confirms the OpportunityHub API is running.",
)
async def root() -> RootResponse:
    return RootResponse(message="OpportunityHub API is running")


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description=(
        "Reports backend liveness, AI engine availability, and opportunity dataset status. "
        "Never raises even if the dataset CSV is missing or malformed."
    ),
)
async def health(
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
) -> HealthResponse:
    ai_available, _ = ai_engine_status()

    dataset_path_str = settings.data_path
    dataset_exists = False
    dataset_count = 0
    try:
        dataset_exists = settings.resolved_data_path.is_file()
        dataset_count = repository.count() if dataset_exists else 0
    except Exception:
        dataset_exists = False
        dataset_count = 0

    return HealthResponse(
        status="ok",
        app_version=settings.app_version,
        env=settings.app_env,
        ai_engine_mode=get_effective_ai_mode(settings),
        ai_engine_available=ai_available,
        ai_engine_version=ai_engine_version() if settings.ai_engine_mode != "mock" else None,
        dataset=DatasetStatus(
            path=dataset_path_str,
            exists=dataset_exists,
            count=dataset_count,
        ),
        timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


@router.get(
    "/version",
    response_model=VersionResponse,
    summary="Service Version",
    description="Returns service package name, version, and environment build tag.",
)
async def version(settings: Settings = Depends(get_settings)) -> VersionResponse:
    return VersionResponse(
        name=settings.app_name,
        version=settings.app_version,
        build=settings.app_env,
    )
