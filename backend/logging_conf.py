"""Structured JSON logging to stderr with request-scoped context."""

from __future__ import annotations

import contextvars
import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

# Context variables populated per request by middleware
request_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default="-"
)
request_path_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_path", default="-"
)
request_method_ctx: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_method", default="-"
)


class JsonLogFormatter(logging.Formatter):
    """Format log records as single-line JSON matching observability schema."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "level": record.levelname,
            "request_id": getattr(record, "request_id", request_id_ctx.get()),
            "path": getattr(record, "path", request_path_ctx.get()),
            "method": getattr(record, "method", request_method_ctx.get()),
            "status": getattr(record, "status", None),
            "ms": getattr(record, "ms", None),
            "event": getattr(record, "event", record.getMessage()),
            "extra": getattr(record, "extra_data", {}),
        }
        if record.exc_info:
            payload["extra"] = {
                **payload["extra"],
                "exception": self.formatException(record.exc_info),
            }
        return json.dumps(payload, default=str)


def configure_logging(level_name: str = "INFO") -> None:
    """Configure root and backend loggers to emit structured JSON to stderr."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonLogFormatter())

    backend_logger = logging.getLogger("opportunityhub")
    backend_logger.handlers.clear()
    backend_logger.addHandler(handler)
    backend_logger.setLevel(level)
    backend_logger.propagate = False


def get_logger(name: str = "opportunityhub") -> logging.Logger:
    """Return a child logger under the opportunityhub namespace."""
    if name.startswith("opportunityhub"):
        return logging.getLogger(name)
    return logging.getLogger(f"opportunityhub.{name}")


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    *,
    status: int | None = None,
    ms: float | None = None,
    extra: dict[str, Any] | None = None,
    exc_info: bool = False,
) -> None:
    """Emit a structured log record without leaking sensitive text."""
    logger.log(
        level,
        event,
        extra={
            "event": event,
            "status": status,
            "ms": round(ms, 2) if ms is not None else None,
            "extra_data": extra or {},
        },
        exc_info=exc_info,
    )
