"""Application error codes, AppError exception, and FastAPI exception handlers."""

from __future__ import annotations

import logging
from enum import StrEnum

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.logging_conf import get_logger, log_event
from backend.schemas import ErrorDetail, ErrorResponse

logger = get_logger("errors")


class ErrorCode(StrEnum):
    """Standardized error codes for the frozen error envelope."""

    NO_FILE = "NO_FILE"
    NOT_PDF = "NOT_PDF"
    EMPTY_FILE = "EMPTY_FILE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    PDF_UNREADABLE = "PDF_UNREADABLE"
    NO_TEXT_IN_PDF = "NO_TEXT_IN_PDF"
    DATA_UNAVAILABLE = "DATA_UNAVAILABLE"
    AI_ENGINE_ERROR = "AI_ENGINE_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AppError(Exception):
    """Domain error mapped directly to the frozen JSON error envelope."""

    def __init__(
        self,
        code: ErrorCode | str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        field: str | None = "resume",
    ) -> None:
        super().__init__(message)
        self.code = str(code)
        self.message = message
        self.status_code = status_code
        self.field = field


def build_error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    field: str | None = None,
) -> JSONResponse:
    """Create a JSONResponse conforming strictly to ErrorResponse."""
    payload = ErrorResponse(
        detail=ErrorDetail(code=code, message=message, field=field)
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    """Attach contract-compliant exception handlers to the FastAPI app."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        log_event(
            logger,
            logging.WARNING,
            "app_error",
            status=exc.status_code,
            extra={"code": exc.code, "field": exc.field, "message": exc.message},
        )
        return build_error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            field=exc.field,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        # Surface missing/invalid multipart 'resume' uploads as clean NO_FILE or NOT_PDF
        if request.url.path.rstrip("/") == "/recommendations":
            content_type = request.headers.get("content-type", "").lower()
            if content_type and "multipart/form-data" not in content_type:
                return build_error_response(
                    code=ErrorCode.NOT_PDF,
                    message="Request must use multipart/form-data with a PDF file in field 'resume'.",
                    status_code=415,
                    field="resume",
                )
            for err in errors:
                loc = err.get("loc", ())
                if "resume" in loc:
                    return build_error_response(
                        code=ErrorCode.NO_FILE,
                        message="Missing required PDF file in multipart field 'resume'.",
                        status_code=422,
                        field="resume",
                    )
            return build_error_response(
                code=ErrorCode.NO_FILE,
                message="Invalid request payload; expected multipart/form-data with field 'resume'.",
                status_code=422,
                field="resume",
            )

        first_msg = errors[0].get("msg", "Validation error") if errors else "Validation error"
        first_loc = errors[0].get("loc", []) if errors else []
        field_name = str(first_loc[-1]) if first_loc else None
        return build_error_response(
            code=ErrorCode.INTERNAL_ERROR if not field_name else "VALIDATION_ERROR",
            message=first_msg,
            status_code=422,
            field=field_name,
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, dict) and {"code", "message"}.issubset(exc.detail.keys()):
            return build_error_response(
                code=str(exc.detail["code"]),
                message=str(exc.detail["message"]),
                status_code=exc.status_code,
                field=exc.detail.get("field"),
            )
        code = (
            ErrorCode.DATA_UNAVAILABLE
            if exc.status_code in (404, 503)
            else ErrorCode.INTERNAL_ERROR
        )
        return build_error_response(
            code=code,
            message=str(exc.detail) if exc.detail else "HTTP error",
            status_code=exc.status_code,
            field=None,
        )

    @app.exception_handler(Exception)
    async def handle_unhandled_exception(
        request: Request, exc: Exception
    ) -> JSONResponse:
        log_event(
            logger,
            logging.ERROR,
            "unhandled_exception",
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            extra={"error_type": type(exc).__name__},
            exc_info=True,
        )
        return build_error_response(
            code=ErrorCode.INTERNAL_ERROR,
            message="An unexpected internal error occurred.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            field=None,
        )
