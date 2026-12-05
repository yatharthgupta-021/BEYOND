"""Anti-drift contract tests for POST /recommendations."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.schemas import RecommendationResponse

EXPECTED_TOP_KEYS = {"student_profile", "recommendations"}
EXPECTED_PROFILE_KEYS = {"skills"}
EXPECTED_REC_KEYS = {
    "opportunity_id",
    "title",
    "type",
    "match_score",
    "matched_skills",
    "missing_skills",
    "explanation",
    "deadline",
}


def test_recommendations_matches_frozen_contract(
    client: TestClient, sample_resume_pdf: Path
) -> None:
    with sample_resume_pdf.open("rb") as f:
        resp = client.post(
            "/recommendations",
            files={"resume": ("sample_resume.pdf", f, "application/pdf")},
        )

    assert resp.status_code == 200
    assert resp.headers.get("x-ai-mode") == "mock"
    assert "x-request-id" in resp.headers
    assert "x-process-time-ms" in resp.headers

    payload = resp.json()
    # Anti-drift exact key assertions
    assert set(payload.keys()) == EXPECTED_TOP_KEYS
    assert set(payload["student_profile"].keys()) == EXPECTED_PROFILE_KEYS
    assert len(payload["recommendations"]) >= 1

    for rec in payload["recommendations"]:
        assert set(rec.keys()) == EXPECTED_REC_KEYS
        assert isinstance(rec["match_score"], (int, float))
        assert not isinstance(rec["match_score"], bool)
        assert 0 <= rec["match_score"] <= 100
        assert isinstance(rec["deadline"], str)
        assert isinstance(rec["matched_skills"], list)
        assert isinstance(rec["missing_skills"], list)

    # Validate strictly through Pydantic response model
    validated = RecommendationResponse.model_validate(payload)
    assert "Python" in validated.student_profile.skills
    assert "SQL" in validated.student_profile.skills

    # Sorted by match_score DESC, then opportunity_id ASC
    scores = [item.match_score for item in validated.recommendations]
    assert scores == sorted(scores, reverse=True)


def test_recommendations_deterministic_across_calls(
    client: TestClient, sample_resume_pdf: Path
) -> None:
    raw_bytes = sample_resume_pdf.read_bytes()
    r1 = client.post(
        "/recommendations",
        files={"resume": ("resume.pdf", raw_bytes, "application/pdf")},
    )
    r2 = client.post(
        "/recommendations",
        files={"resume": ("resume.pdf", raw_bytes, "application/pdf")},
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json() == r2.json()


def test_recommendations_with_no_detectable_skills_still_returns_200(
    client: TestClient, no_skills_pdf: Path
) -> None:
    with no_skills_pdf.open("rb") as f:
        resp = client.post(
            "/recommendations",
            files={"resume": ("no_skills.pdf", f, "application/pdf")},
        )

    assert resp.status_code == 200
    payload = resp.json()
    assert set(payload.keys()) == EXPECTED_TOP_KEYS
    validated = RecommendationResponse.model_validate(payload)
    assert validated.student_profile.skills == []
    assert len(validated.recommendations) >= 1
    assert "No specific skills detected" in validated.recommendations[0].explanation
