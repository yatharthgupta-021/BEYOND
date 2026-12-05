"""Frozen contract recommendation endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Response, UploadFile

from backend.config import Settings
from backend.dependencies import get_matcher, get_repository, get_settings
from backend.repositories.base import OpportunityRepository
from backend.schemas import ErrorResponse, RecommendationResponse, StudentProfileDraft
from backend.services.matching import Matcher
from backend.services.pdf import validate_and_extract_pdf
from backend.services.skills import extract_skills_fallback

router = APIRouter(tags=["Recommendations"])

_ERROR_RESPONSES = {
    400: {
        "model": ErrorResponse,
        "description": "Empty file uploaded (EMPTY_FILE).",
        "content": {
            "application/json": {
                "example": {
                    "detail": {
                        "code": "EMPTY_FILE",
                        "message": "Uploaded PDF file is empty (0 bytes).",
                        "field": "resume",
                    }
                }
            }
        },
    },
    413: {
        "model": ErrorResponse,
        "description": "Uploaded file exceeds size limit (FILE_TOO_LARGE).",
        "content": {
            "application/json": {
                "example": {
                    "detail": {
                        "code": "FILE_TOO_LARGE",
                        "message": "File exceeds maximum allowed size of 5 MB.",
                        "field": "resume",
                    }
                }
            }
        },
    },
    415: {
        "model": ErrorResponse,
        "description": "File is not a valid PDF (NOT_PDF).",
        "content": {
            "application/json": {
                "example": {
                    "detail": {
                        "code": "NOT_PDF",
                        "message": "Uploaded file must have a .pdf extension.",
                        "field": "resume",
                    }
                }
            }
        },
    },
    422: {
        "model": ErrorResponse,
        "description": "Missing file, unreadable PDF, or PDF has no extractable text (NO_FILE, PDF_UNREADABLE, NO_TEXT_IN_PDF).",
        "content": {
            "application/json": {
                "examples": {
                    "no_file": {
                        "summary": "Missing resume field",
                        "value": {
                            "detail": {
                                "code": "NO_FILE",
                                "message": "Missing required PDF file in multipart field 'resume'.",
                                "field": "resume",
                            }
                        },
                    },
                    "no_text": {
                        "summary": "Blank or scanned PDF",
                        "value": {
                            "detail": {
                                "code": "NO_TEXT_IN_PDF",
                                "message": "No extractable text found in PDF. Please upload a text-based PDF rather than a scanned image.",
                                "field": "resume",
                            }
                        },
                    },
                }
            }
        },
    },
    503: {
        "model": ErrorResponse,
        "description": "Dataset or AI engine error (DATA_UNAVAILABLE, AI_ENGINE_ERROR).",
    },
}


@router.post(
    "/recommendations",
    response_model=RecommendationResponse,
    response_model_exclude_none=True,
    summary="Generate Opportunity Recommendations from Resume PDF",
    description=(
        "Upload a single student resume PDF using multipart/form-data with field name **`resume`**. "
        "Validates the PDF, extracts text off the event loop, detects skills, and returns ranked "
        "opportunity recommendations sorted by `match_score` descending then `opportunity_id` ascending."
    ),
    responses=_ERROR_RESPONSES,
)
async def recommend_opportunities(
    response: Response,
    resume: UploadFile = File(
        ...,
        description="Student resume PDF file (multipart field name must be 'resume').",
    ),
    settings: Settings = Depends(get_settings),
    repository: OpportunityRepository = Depends(get_repository),
    matcher: Matcher = Depends(get_matcher),
) -> RecommendationResponse:
    extracted = await validate_and_extract_pdf(resume, settings)
    skills = (
        extract_skills_fallback(extracted.text)
        if settings.ai_engine_mode == "mock"
        else []
    )
    profile = StudentProfileDraft(skills=skills, resume_text=extracted.text)

    opportunities = repository.list_all()
    result = await matcher.recommend(profile, opportunities)
    response.headers["X-AI-Mode"] = getattr(
        matcher, "last_mode", getattr(matcher, "mode_name", "mock")
    )
    response.headers["X-AI-Engine"] = getattr(
        matcher, "engine_indicator", response.headers["X-AI-Mode"]
    )
    return result
