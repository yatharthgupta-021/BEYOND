"""OpportunityHub FastAPI application factory and entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import Settings, load_settings
from backend.errors import register_exception_handlers
from backend.logging_conf import configure_logging, get_logger, log_event
from backend.middleware import RequestContextMiddleware
from backend.repositories.csv_repository import CsvOpportunityRepository
from backend.routers import advanced, health, insights, opportunities, profile, recommendations


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the OpportunityHub FastAPI application."""
    cfg = settings or load_settings()
    configure_logging(cfg.log_level)
    logger = get_logger("main")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        repo: CsvOpportunityRepository = app.state.repository
        log_event(
            logger,
            logging.INFO,
            "startup",
            extra={
                "env": cfg.app_env,
                "repo_root": str(cfg.repo_root),
                "data_path": str(cfg.resolved_data_path),
                "dataset_exists": repo.exists(),
                "dataset_count": repo.count(),
                "ai_engine_mode": cfg.ai_engine_mode,
            },
        )
        yield
        log_event(logger, logging.INFO, "shutdown")

    app = FastAPI(
        title="OpportunityHub Backend API",
        version=cfg.app_version,
        description=(
            "Backend API for OpportunityHub. Accepts a student resume PDF via "
            "POST /recommendations (multipart field 'resume') and returns matched "
            "internships, scholarships, hackathons, and workshops."
        ),
        lifespan=lifespan,
    )

    app.state.settings = cfg
    app.state.repository = CsvOpportunityRepository(cfg.resolved_data_path)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_origin_regex=cfg.cors_origin_regex,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-AI-Mode", "X-AI-Engine", "X-Request-ID", "X-Process-Time-Ms"],
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(opportunities.router)
    app.include_router(recommendations.router)
    app.include_router(profile.router)
    app.include_router(insights.router)
    app.include_router(advanced.router)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    runtime_settings = load_settings()
    uvicorn.run(
        "backend.main:app",
        host=runtime_settings.host,
        port=runtime_settings.port,
        log_level=runtime_settings.log_level.lower(),
    )
