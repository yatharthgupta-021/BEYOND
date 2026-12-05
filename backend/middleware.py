"""Request ID, timing header, and structured access logging middleware."""

from __future__ import annotations

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from backend.logging_conf import (
    get_logger,
    log_event,
    request_id_ctx,
    request_method_ctx,
    request_path_ctx,
)

logger = get_logger("access")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID, X-Process-Time-Ms, and emit one access log line per request."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        start = time.perf_counter()

        token_id = request_id_ctx.set(req_id)
        token_path = request_path_ctx.set(request.url.path)
        token_method = request_method_ctx.set(request.method)

        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            log_event(
                logger,
                logging.INFO,
                "http_request",
                status=status_code,
                ms=elapsed_ms,
                extra={"query": str(request.url.query)} if request.url.query else {},
            )
            request_id_ctx.reset(token_id)
            request_path_ctx.reset(token_path)
            request_method_ctx.reset(token_method)

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response
