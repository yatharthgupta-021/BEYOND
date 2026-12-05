"""Application configuration and repo-root path resolution."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Single source of truth for the repository root (OpportunityHub/)
REPO_ROOT: Path = Path(__file__).resolve().parent.parent
BACKEND_DIR: Path = Path(__file__).resolve().parent

# Load optional .env files without failing when absent
load_dotenv(REPO_ROOT / ".env", override=False)
load_dotenv(BACKEND_DIR / ".env", override=False)

VALID_AI_MODES = {"auto", "mock", "real"}
VALID_EMBEDDINGS_MODES = {"auto", "off"}


def _parse_cors_origins(raw: str) -> list[str]:
    origins = [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]
    # Never allow wildcard when allow_credentials=True is enabled
    return [o for o in origins if o and o != "*"]


def _parse_int(name: str, default: int, minimum: int = 0) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        val = int(raw.strip())
        return max(minimum, val)
    except ValueError:
        return default


def _parse_float(name: str, default: float, minimum: float = 0.0) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        val = float(raw.strip())
        return max(minimum, val)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings derived from environment variables."""

    app_name: str
    app_version: str
    app_env: str
    log_level: str
    host: str
    port: int
    cors_origins: list[str]
    data_path: str
    max_upload_mb: int
    max_pdf_pages: int
    top_k_recommendations: int
    min_match_score: float
    ai_engine_mode: str
    ai_engine_timeout_seconds: float
    embeddings_enabled: str
    default_daily_learning_hours: float = 2.0
    default_readiness_threshold: int = 70
    cors_origin_regex: str | None = None
    repo_root: Path = REPO_ROOT

    @property
    def resolved_data_path(self) -> Path:
        candidate = Path(self.data_path)
        if candidate.is_absolute():
            return candidate.resolve()
        return (self.repo_root / candidate).resolve()

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def load_settings() -> Settings:
    """Load settings from environment variables with safe local defaults."""
    ai_mode = os.getenv("AI_ENGINE_MODE", "auto").strip().lower()
    if ai_mode not in VALID_AI_MODES:
        ai_mode = "auto"

    embeddings = os.getenv("EMBEDDINGS_ENABLED", "auto").strip().lower()
    if embeddings not in VALID_EMBEDDINGS_MODES:
        embeddings = "auto"

    cors_raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    cors_regex = os.getenv("CORS_ORIGIN_REGEX", "").strip() or None
    default_host = "0.0.0.0" if os.getenv("PORT", "").strip() else "127.0.0.1"

    return Settings(
        app_name="opportunityhub-backend",
        app_version="0.1.0",
        app_env=os.getenv("APP_ENV", "dev").strip() or "dev",
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
        host=os.getenv("HOST", default_host).strip() or default_host,
        port=_parse_int("PORT", 8000, minimum=1),
        cors_origins=_parse_cors_origins(cors_raw),
        cors_origin_regex=cors_regex,
        data_path=os.getenv("DATA_PATH", "data/opportunities.csv").strip()
        or "data/opportunities.csv",
        max_upload_mb=_parse_int("MAX_UPLOAD_MB", 5, minimum=1),
        max_pdf_pages=_parse_int("MAX_PDF_PAGES", 15, minimum=1),
        top_k_recommendations=_parse_int("TOP_K_RECOMMENDATIONS", 10, minimum=1),
        min_match_score=_parse_float("MIN_MATCH_SCORE", 0.0, minimum=0.0),
        ai_engine_mode=ai_mode,
        ai_engine_timeout_seconds=_parse_float(
            "AI_ENGINE_TIMEOUT_SECONDS", 20.0, minimum=1.0
        ),
        embeddings_enabled=embeddings,
        default_daily_learning_hours=_parse_float(
            "DEFAULT_DAILY_LEARNING_HOURS", 2.0, minimum=0.5
        ),
        default_readiness_threshold=_parse_int(
            "DEFAULT_READINESS_THRESHOLD", 70, minimum=1
        ),
        repo_root=REPO_ROOT,
    )
