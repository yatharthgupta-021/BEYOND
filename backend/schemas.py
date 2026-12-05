"""Frozen Pydantic v2 request/response schemas and Swagger examples."""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


@dataclass
class StudentProfileDraft:
    """Internal profile representation passed to matchers (never exposed directly)."""

    skills: list[str] = dc_field(default_factory=list)
    resume_text: str = ""
    pdf_bytes: bytes | None = None
    student_id: int = 1
    name: str = "Student"
    education: str = "Unknown"
    interests: list[str] = dc_field(default_factory=list)
    branch: str | None = None
    academic_year: int | None = None
    cgpa: float | None = None
    graduation_year: int | None = None
    experience_years: float | None = None
    weekly_hours: int | None = None
    preferred_locations: list[str] | str | None = None
    preferred_work_mode: str | None = None
    has_user_skills: bool = False
    has_user_education: bool = False

    def to_ai_dict(self) -> dict[str, Any]:
        """Convert to the agreed StudentProfile dict shape for legacy ai_engine."""
        return {
            "student_id": self.student_id,
            "name": self.name,
            "skills": list(self.skills),
            "education": self.education,
            "interests": list(self.interests),
            "resume_text": self.resume_text,
        }

    def to_ai_preferences(
        self,
        *,
        daily_learning_hours: float = 2.0,
        readiness_threshold: int = 70,
        top_k: int | None = None,
        category: str | None = None,
    ) -> dict[str, Any]:
        """Build preferences dict for AI Engine 2.1 without fabricating missing user fields."""
        hours = (
            round(self.weekly_hours / 7.0, 2)
            if self.weekly_hours is not None and self.weekly_hours > 0
            else daily_learning_hours
        )
        prefs: dict[str, Any] = {
            "daily_learning_hours": hours,
            "readiness_threshold": readiness_threshold,
        }
        if top_k is not None:
            prefs["top_k"] = top_k
        if category:
            prefs["category"] = category
        if self.has_user_skills and self.skills:
            prefs["skills"] = list(self.skills)
        if self.has_user_education and self.education and self.education.lower() != "unknown":
            edu_str = f"{self.education} {self.branch}".strip() if self.branch else self.education
            prefs["education"] = edu_str
        elif self.branch:
            prefs["education"] = self.branch
        if self.academic_year is not None:
            prefs["academic_year"] = self.academic_year
        if self.cgpa is not None:
            prefs["cgpa"] = self.cgpa
        if self.graduation_year is not None:
            prefs["graduation_year"] = self.graduation_year
        if self.experience_years is not None:
            prefs["experience_years"] = self.experience_years
        if self.interests:
            prefs["interests"] = list(self.interests)
        if self.preferred_locations:
            prefs["preferred_locations"] = self.preferred_locations
        if self.preferred_work_mode:
            prefs["preferred_work_mode"] = self.preferred_work_mode
        return prefs


class StudentProfile(BaseModel):
    """Frozen contract student_profile object."""

    model_config = ConfigDict(extra="forbid")

    skills: list[str] = Field(
        default_factory=list,
        description="Normalized skills extracted from the uploaded resume.",
        examples=[["Python", "SQL"]],
    )


class RecommendationItem(BaseModel):
    """Frozen contract recommendation entry."""

    model_config = ConfigDict(extra="forbid")

    opportunity_id: int | str = Field(
        ...,
        description="Unique opportunity identifier (int preferred).",
        examples=[101],
    )
    title: str = Field(
        ...,
        description="Opportunity title.",
        examples=["Python Developer Intern"],
    )
    type: str = Field(
        ...,
        description="Opportunity type as listed in the dataset.",
        examples=["Internship"],
    )
    match_score: int | float = Field(
        ...,
        ge=0,
        le=100,
        description="Match score in 0..100 (int if integer-valued, else 1-decimal float).",
        examples=[89],
    )
    matched_skills: list[str] = Field(
        default_factory=list,
        description="Skills present in both the resume and the opportunity.",
        examples=[["Python", "SQL"]],
    )
    missing_skills: list[str] = Field(
        default_factory=list,
        description="Opportunity skills not detected in the resume.",
        examples=[["Git"]],
    )
    explanation: str = Field(
        ...,
        description="Human-readable rationale for the recommendation.",
        examples=["Strong match because of Python and SQL."],
    )
    deadline: str = Field(
        default="",
        description='Deadline formatted as "YYYY-MM-DD", or "" if unknown.',
        examples=["2026-12-20"],
    )

    @field_validator("match_score", mode="before")
    @classmethod
    def _validate_match_score(cls, value: Any) -> int | float:
        if isinstance(value, bool) or isinstance(value, str):
            raise ValueError("match_score must be a numeric int or float, never a string or bool")
        if isinstance(value, int):
            return max(0, min(100, value))
        if isinstance(value, float):
            clamped = max(0.0, min(100.0, value))
            return round(clamped, 1)
        raise ValueError("match_score must be int or float")

    @field_validator("deadline", mode="before")
    @classmethod
    def _validate_deadline(cls, value: Any) -> str:
        if value is None:
            return ""
        return str(value)


class RecommendationResponse(BaseModel):
    """Frozen POST /recommendations 200 response shape."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "student_profile": {"skills": ["Python", "SQL"]},
                "recommendations": [
                    {
                        "opportunity_id": 101,
                        "title": "Python Developer Intern",
                        "type": "Internship",
                        "match_score": 89,
                        "matched_skills": ["Python", "SQL"],
                        "missing_skills": ["Git"],
                        "explanation": "Strong match because of Python and SQL.",
                        "deadline": "2026-12-20",
                    }
                ],
            }
        },
    )

    student_profile: StudentProfile
    recommendations: list[RecommendationItem]
    engine_mode: str | None = Field(
        default=None,
        description="Active engine indicator when Advanced AI Engine 2.1 is used (e.g., 'advanced_v2.1').",
    )
    advanced_analysis: dict[str, Any] | None = Field(
        default=None,
        description="Complete BEYOND Advanced AI Engine 2.1 intelligence payload.",
    )


class ErrorDetail(BaseModel):
    """Structured error payload inside detail."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., examples=["NOT_PDF"])
    message: str = Field(..., examples=["Uploaded file must be a valid PDF."])
    field: str | None = Field(default=None, examples=["resume"])


class ErrorResponse(BaseModel):
    """Frozen non-2xx error envelope."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "detail": {
                    "code": "NOT_PDF",
                    "message": "Uploaded file must be a valid PDF (.pdf).",
                    "field": "resume",
                }
            }
        },
    )

    detail: ErrorDetail


class RootResponse(BaseModel):
    """GET / response."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(..., examples=["OpportunityHub API is running"])


class DatasetStatus(BaseModel):
    """Dataset summary in GET /health."""

    model_config = ConfigDict(extra="forbid")

    path: str = Field(..., examples=["data/opportunities.csv"])
    exists: bool = Field(..., examples=[True])
    count: int = Field(..., examples=[20])


class HealthResponse(BaseModel):
    """GET /health response."""

    model_config = ConfigDict(extra="forbid")

    status: str = Field(..., examples=["ok"])
    app_version: str = Field(..., examples=["0.1.0"])
    env: str = Field(..., examples=["dev"])
    ai_engine_mode: str = Field(..., examples=["mock"])
    ai_engine_available: bool = Field(..., examples=[False])
    ai_engine_version: str | None = Field(default=None, examples=["2.1.0"])
    dataset: DatasetStatus
    timestamp: str = Field(..., examples=["2026-12-05T10:00:00Z"])


class VersionResponse(BaseModel):
    """GET /version response."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., examples=["opportunityhub-backend"])
    version: str = Field(..., examples=["0.1.0"])
    build: str = Field(..., examples=["dev"])


class OpportunitiesListResponse(BaseModel):
    """GET /opportunities response."""

    model_config = ConfigDict(extra="forbid")

    count: int = Field(..., examples=[0])
    items: list[dict[str, Any]] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 3 additive schemas (never alter frozen RecommendationResponse above)
# ---------------------------------------------------------------------------


class ManualProfileRequest(BaseModel):
    """Manually entered student profile payload."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(default="Student", min_length=1, max_length=100)
    branch: str | None = Field(default=None, examples=["CSE"])
    academic_year: int | None = Field(default=None, ge=1, le=4, examples=[3])
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0, examples=[8.2])
    education: str = Field(default="B.Tech", max_length=120)
    skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])
    interests: list[str] = Field(default_factory=list, examples=[["Backend", "Data"]])
    weekly_hours: int = Field(default=10, ge=1, le=60, examples=[12])


class StudentProfileRecord(ManualProfileRequest):
    """Stored manual student profile with generated ID."""

    profile_id: str


class SkillGapRequest(BaseModel):
    """Request payload for dynamic skill-gap analysis."""

    model_config = ConfigDict(extra="forbid")

    skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])
    branch: str | None = Field(default=None, examples=["CSE"])
    academic_year: int | None = Field(default=None, ge=1, le=4, examples=[3])
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0, examples=[7.8])
    top_n: int = Field(default=8, ge=1, le=25)


class UnlockedOpportunityOut(BaseModel):
    """Opportunity unlocked by acquiring a missing skill."""

    opportunity_id: int | str
    title: str
    type: str
    new_match_ratio: float


class SkillGapItemOut(BaseModel):
    """Missing skill impact summary."""

    skill: str
    demand_count: int
    unlocked_count: int
    unlocked_opportunities: list[UnlockedOpportunityOut] = Field(default_factory=list)


class SkillGapResponse(BaseModel):
    """Response payload for POST /insights/skill-gap."""

    current_skills: list[str]
    eligible_opportunity_count: int
    ready_now_count: int
    gaps: list[SkillGapItemOut]


class CareerPathRequest(BaseModel):
    """Request payload for career-path optimization."""

    model_config = ConfigDict(extra="forbid")

    current_skills: list[str] = Field(default_factory=list, examples=[["Python"]])
    target_skills: list[str] = Field(default_factory=list, examples=[["FastAPI", "Docker"]])
    weekly_hours: int = Field(default=10, ge=1, le=60, examples=[10])
    branch: str | None = Field(default=None, examples=["CSE"])
    academic_year: int | None = Field(default=None, ge=1, le=4, examples=[3])
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0, examples=[7.8])


class LearningStepOut(BaseModel):
    """Ordered learning step in a career roadmap."""

    order: int
    skill: str
    prerequisites: list[str]
    estimated_hours: int
    start_week: int
    end_week: int
    unlocks_count: int


class CareerPathResponse(BaseModel):
    """Response payload for POST /insights/career-path."""

    current_skills: list[str]
    target_skills: list[str]
    weekly_hours: int
    total_estimated_hours: int
    total_weeks: int
    steps: list[LearningStepOut]


# ---------------------------------------------------------------------------
# Advanced AI Engine 2.1 interactive schemas
# ---------------------------------------------------------------------------


class AdvancedAnalyzeRequest(BaseModel):
    """Request payload for POST /advanced/analyze."""

    model_config = ConfigDict(extra="forbid")

    resume_text: str = Field(default="", description="Optional raw resume text.")
    skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])
    education: str | None = Field(default=None, examples=["B.Tech CSE"])
    academic_year: int | None = Field(default=None, ge=1, le=4, examples=[3])
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0, examples=[8.2])
    graduation_year: int | None = Field(default=None, ge=2020, le=2035, examples=[2027])
    experience_years: float | None = Field(default=None, ge=0.0, le=30.0)
    interests: list[str] = Field(default_factory=list, examples=[["Data Science"]])
    preferred_locations: list[str] | str | None = Field(default=None)
    preferred_work_mode: str | None = Field(default=None, examples=["Remote"])
    daily_learning_hours: float = Field(default=2.0, ge=0.5, le=16.0)
    readiness_threshold: int = Field(default=70, ge=1, le=100)
    top_k: int | None = Field(default=10, ge=1, le=100)
    category: str | None = Field(default=None, examples=["internships"])
    current_date: str | None = Field(default=None, examples=["2026-12-05"])


class AdvancedAnalysisResponse(BaseModel):
    """Response payload for POST /advanced/analyze."""

    engine_mode: str = Field(..., examples=["advanced_v2.1"])
    engine_version: str = Field(..., examples=["2.1.0"])
    analysis: dict[str, Any]


class SkillSimulationRequest(BaseModel):
    """Request payload for POST /advanced/simulate-skills."""

    model_config = ConfigDict(extra="forbid")

    student_skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])
    simulated_skills: list[str] = Field(default_factory=list, examples=[["Docker", "FastAPI"]])
    opportunity_id: int | str | None = Field(default=None, examples=[101])
    daily_learning_hours: float = Field(default=2.0, ge=0.5, le=16.0)
    readiness_threshold: int = Field(default=70, ge=1, le=100)
    top_k: int = Field(default=10, ge=1, le=50)
    current_date: str | None = Field(default=None, examples=["2026-12-05"])


class SkillSimulationResponse(BaseModel):
    """Response payload for POST /advanced/simulate-skills."""

    engine_mode: str = Field(..., examples=["advanced_v2.1"])
    student_skills: list[str]
    simulated_skills: list[str]
    future_fit: dict[str, Any] | list[dict[str, Any]]
    skill_impact: dict[str, Any] | None = None


class OpportunityCompareRequest(BaseModel):
    """Request payload for POST /advanced/compare."""

    model_config = ConfigDict(extra="forbid")

    opportunity_id_a: int | str = Field(..., examples=[101])
    opportunity_id_b: int | str = Field(..., examples=[102])
    skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])
    education: str | None = Field(default=None, examples=["B.Tech CSE"])
    academic_year: int | None = Field(default=None, ge=1, le=4, examples=[3])
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0, examples=[8.0])
    graduation_year: int | None = Field(default=None, ge=2020, le=2035)
    experience_years: float | None = Field(default=None, ge=0.0, le=30.0)
    interests: list[str] = Field(default_factory=list)
    preferred_locations: list[str] | str | None = Field(default=None)
    preferred_work_mode: str | None = Field(default=None)
    daily_learning_hours: float = Field(default=2.0, ge=0.5, le=16.0)
    current_date: str | None = Field(default=None, examples=["2026-12-05"])


class OpportunityCompareResponse(BaseModel):
    """Response payload for POST /advanced/compare."""

    engine_mode: str = Field(..., examples=["advanced_v2.1"])
    comparison: dict[str, Any]


class AdvancedRoadmapRequest(BaseModel):
    """Request payload for POST /advanced/roadmap."""

    model_config = ConfigDict(extra="forbid")

    student_skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])
    mode: str = Field(default="upcoming_deadlines", examples=["upcoming_deadlines"])
    opportunity_id: int | str | None = Field(default=None, examples=[101])
    daily_learning_hours: float = Field(default=2.0, ge=0.5, le=16.0)
    max_skills: int = Field(default=6, ge=1, le=20)
    time_budget_hours: float | None = Field(default=None, ge=1.0, le=500.0)
    current_date: str | None = Field(default=None, examples=["2026-12-05"])


class AdvancedRoadmapResponse(BaseModel):
    """Response payload for POST /advanced/roadmap."""

    engine_mode: str = Field(..., examples=["advanced_v2.1"])
    roadmap: dict[str, Any]


class ResumeAdviceRequest(BaseModel):
    """Request payload for POST /advanced/resume-advice."""

    model_config = ConfigDict(extra="forbid")

    opportunity_id: int | str = Field(..., examples=[101])
    resume_text: str = Field(default="")
    skills: list[str] = Field(default_factory=list, examples=[["Python", "SQL"]])


class ResumeAdviceResponse(BaseModel):
    """Response payload for POST /advanced/resume-advice."""

    engine_mode: str = Field(..., examples=["advanced_v2.1"])
    advice: dict[str, Any]
