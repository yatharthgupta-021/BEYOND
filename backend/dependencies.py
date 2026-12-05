"""FastAPI dependency providers and lazy AI engine capability probe."""

from __future__ import annotations

from fastapi import Depends, Request

from backend.config import Settings, load_settings
from backend.repositories.base import OpportunityRepository
from backend.repositories.csv_repository import CsvOpportunityRepository
from backend.services.matching import FallbackMatcher, Matcher, MockMatcher, RealMatcher


def ai_engine_status() -> tuple[bool, str]:
    """Probe ai_engine availability without importing it at module top level."""
    try:
        from ai_engine.recommendation_engine import analyze_student_from_text  # noqa: F401

        return True, "available:2.1.0"
    except Exception:
        try:
            from ai_engine.matcher import get_recommendations  # noqa: F401

            return True, "available:1.0.0"
        except Exception as exc:
            return False, f"{type(exc).__name__}: {exc}"


def ai_engine_version() -> str | None:
    """Return detected AI engine version string if available."""
    available, detail = ai_engine_status()
    if not available:
        return None
    if ":" in detail:
        return detail.split(":", 1)[1]
    return None


def get_settings(request: Request) -> Settings:
    """Provide runtime settings from app state (or fresh env load)."""
    app_settings = getattr(request.app.state, "settings", None)
    if isinstance(app_settings, Settings):
        return app_settings
    return load_settings()


def get_repository(
    request: Request, settings: Settings = Depends(get_settings)
) -> OpportunityRepository:
    """Provide the shared OpportunityRepository instance."""
    repo = getattr(request.app.state, "repository", None)
    if repo is not None:
        return repo
    new_repo = CsvOpportunityRepository(settings.resolved_data_path)
    request.app.state.repository = new_repo
    return new_repo


def get_effective_ai_mode(settings: Settings) -> str:
    """Return active AI mode label for health reporting without false 'real' claims."""
    if settings.ai_engine_mode == "mock":
        return "mock"
    available, _ = ai_engine_status()
    return "real" if available else "fallback"


def get_matcher(settings: Settings = Depends(get_settings)) -> Matcher:
    """Provide the active recommendation matcher based on AI_ENGINE_MODE."""
    if settings.ai_engine_mode == "mock":
        return MockMatcher(settings)
    if settings.ai_engine_mode == "real":
        return RealMatcher(settings)
    return FallbackMatcher(settings)
