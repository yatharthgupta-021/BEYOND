"""PDF validation and off-loop text extraction via PyMuPDF."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

import pymupdf
from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from backend.config import Settings
from backend.errors import AppError, ErrorCode
from backend.logging_conf import get_logger, log_event

logger = get_logger("services.pdf")

_ALLOWED_CONTENT_TYPES = {
    "",
    "application/pdf",
    "application/x-pdf",
    "application/acrobat",
    "applications/vnd.pdf",
    "text/pdf",
    "text/x-pdf",
    "application/octet-stream",
}
_READ_CHUNK_SIZE = 256 * 1024  # 256 KB


@dataclass(frozen=True)
class ExtractedPdf:
    """Result of PDF validation and text extraction."""

    text: str
    page_count: int
    byte_size: int


def _try_ai_extract_text(data: bytes) -> str | None:
    """Lazy-import ai_engine PDF extractor if present; return None on unavailability."""
    for module_name in (
        "ai_engine.resume_parser",
        "ai_engine.pdf",
        "ai_engine.matcher",
        "ai_engine",
    ):
        try:
            mod = __import__(module_name, fromlist=["extract_text_from_pdf"])
            fn = getattr(mod, "extract_text_from_pdf", None)
            if callable(fn):
                result = fn(data)
                if isinstance(result, str) and result.strip():
                    return result.strip()
        except Exception:
            continue
    return None


def _extract_sync(data: bytes, max_pages: int, use_ai_engine: bool = False) -> tuple[str, int]:
    """Synchronously parse PDF bytes and extract text inside a worker thread."""
    # Always validate PDF structure & page count with PyMuPDF first
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise AppError(
            code=ErrorCode.PDF_UNREADABLE,
            message="Uploaded PDF could not be opened or is corrupted.",
            status_code=422,
            field="resume",
        ) from exc

    try:
        if doc.needs_pass:
            raise AppError(
                code=ErrorCode.PDF_UNREADABLE,
                message="Password-protected PDFs are not supported. Please upload an unlocked PDF.",
                status_code=422,
                field="resume",
            )

        page_count = doc.page_count
        if page_count <= 0:
            raise AppError(
                code=ErrorCode.PDF_UNREADABLE,
                message="Uploaded PDF has no pages.",
                status_code=422,
                field="resume",
            )

        if page_count > max_pages:
            raise AppError(
                code=ErrorCode.PDF_UNREADABLE,
                message=f"PDF has {page_count} pages, exceeding the maximum allowed {max_pages} pages.",
                status_code=422,
                field="resume",
            )

        if use_ai_engine:
            ai_text = _try_ai_extract_text(data)
            if ai_text:
                return ai_text, page_count

        pages_text = [page.get_text("text") or "" for page in doc]
    finally:
        doc.close()

    combined = "\n".join(pages_text).strip()
    if not combined:
        raise AppError(
            code=ErrorCode.NO_TEXT_IN_PDF,
            message="No extractable text found in PDF. Please upload a text-based PDF rather than a scanned image.",
            status_code=422,
            field="resume",
        )

    return combined, page_count


def _validate_pdf_metadata_and_header(
    filename: str, content_type: str, data: bytes
) -> None:
    """Verify extension, MIME type, and %PDF- magic bytes."""
    lower_name = filename.strip().lower()
    if lower_name and not lower_name.endswith(".pdf"):
        raise AppError(
            code=ErrorCode.NOT_PDF,
            message="Uploaded file must have a .pdf extension.",
            status_code=415,
            field="resume",
        )

    clean_ct = (content_type or "").split(";", 1)[0].strip().lower()
    if clean_ct and clean_ct not in _ALLOWED_CONTENT_TYPES:
        raise AppError(
            code=ErrorCode.NOT_PDF,
            message=f"Unsupported content type '{clean_ct}'. Please upload a PDF file.",
            status_code=415,
            field="resume",
        )

    if b"%PDF-" not in data[:1024]:
        raise AppError(
            code=ErrorCode.NOT_PDF,
            message="Uploaded file is not a valid PDF (missing PDF signature).",
            status_code=415,
            field="resume",
        )


async def read_upload_bytes(upload: UploadFile, max_bytes: int) -> bytes:
    """Read uploaded file up to max_bytes without unbounded memory allocation."""
    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await upload.read(_READ_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise AppError(
                code=ErrorCode.FILE_TOO_LARGE,
                message=f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
                status_code=413,
                field="resume",
            )
        chunks.append(chunk)

    return b"".join(chunks)


async def validate_and_extract_pdf(
    upload: UploadFile | None, settings: Settings
) -> ExtractedPdf:
    """Validate uploaded multipart file and extract text off the event loop."""
    if upload is None or not (upload.filename or "").strip():
        raise AppError(
            code=ErrorCode.NO_FILE,
            message="No resume PDF file was uploaded in field 'resume'.",
            status_code=422,
            field="resume",
        )

    data = await read_upload_bytes(upload, settings.max_upload_bytes)
    if len(data) == 0:
        raise AppError(
            code=ErrorCode.EMPTY_FILE,
            message="Uploaded PDF file is empty (0 bytes).",
            status_code=400,
            field="resume",
        )

    _validate_pdf_metadata_and_header(
        filename=upload.filename or "",
        content_type=upload.content_type or "",
        data=data,
    )

    use_ai = settings.ai_engine_mode != "mock"
    try:
        text, page_count = await asyncio.wait_for(
            run_in_threadpool(_extract_sync, data, settings.max_pdf_pages, use_ai),
            timeout=settings.ai_engine_timeout_seconds,
        )
    except asyncio.TimeoutError as exc:
        raise AppError(
            code=ErrorCode.PDF_UNREADABLE,
            message="Timed out while extracting text from PDF.",
            status_code=422,
            field="resume",
        ) from exc

    log_event(
        logger,
        logging.INFO,
        "pdf_extracted",
        extra={
            "byte_size": len(data),
            "page_count": page_count,
            "text_length": len(text),
        },
    )
    return ExtractedPdf(text=text, page_count=page_count, byte_size=len(data))
