"""Tests for manual student profiles, skill-gap analysis, and career-path optimizer."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.schemas import RecommendationResponse
from backend.tests.conftest import make_test_settings


def test_manual_profile_crud_and_recommendations(temp_opportunities_csv: Path) -> None:
    app = create_app(
        settings=make_test_settings(
            data_path=temp_opportunities_csv, ai_engine_mode="auto"
        )
    )
    with TestClient(app) as tc:
        create_resp = tc.post(
            "/profiles",
            json={
                "name": "Priya Verma",
                "branch": "cse",
                "academic_year": 3,
                "cgpa": 8.4,
                "skills": ["python", "sql"],
                "interests": ["Backend"],
                "weekly_hours": 12,
            },
        )
        assert create_resp.status_code == 201
        profile = create_resp.json()
        assert profile["branch"] == "CSE"
        assert profile["skills"] == ["Python", "SQL"]
        pid = profile["profile_id"]

        get_resp = tc.get(f"/profiles/{pid}")
        assert get_resp.status_code == 200
        assert get_resp.json()["name"] == "Priya Verma"

        missing_resp = tc.get("/profiles/does-not-exist")
        assert missing_resp.status_code == 404
        assert set(missing_resp.json()["detail"].keys()) == {"code", "message", "field"}

        rec_resp = tc.post(
            "/profiles/recommendations",
            json={
                "name": "Priya Verma",
                "branch": "CSE",
                "academic_year": 3,
                "cgpa": 8.4,
                "skills": ["Python", "SQL"],
                "interests": ["Backend"],
            },
        )
        assert rec_resp.status_code == 200
        assert rec_resp.headers.get("x-ai-mode") == "real"
        assert rec_resp.headers.get("x-ai-engine") == "advanced_v2.1.0"
        validated = RecommendationResponse.model_validate(rec_resp.json())
        assert len(validated.recommendations) >= 1
        assert validated.student_profile.skills == ["Python", "SQL"]


def test_skill_gap_analysis_identifies_unlocked_opportunities(
    temp_opportunities_csv: Path,
) -> None:
    app = create_app(settings=make_test_settings(data_path=temp_opportunities_csv))
    with TestClient(app) as tc:
        resp = tc.post(
            "/insights/skill-gap",
            json={"skills": ["Python"], "top_n": 5},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["current_skills"] == ["Python"]
    gap_skills = [g["skill"] for g in data["gaps"]]
    # Learning SQL or Git unlocks 101/103 in temp_opportunities_csv
    assert "SQL" in gap_skills or "Git" in gap_skills
    assert any(g["unlocked_count"] >= 1 for g in data["gaps"])


def test_career_path_optimizer_respects_prerequisites_and_weekly_hours(
    temp_opportunities_csv: Path,
) -> None:
    app = create_app(settings=make_test_settings(data_path=temp_opportunities_csv))
    with TestClient(app) as tc:
        resp = tc.post(
            "/insights/career-path",
            json={
                "current_skills": ["Python"],
                "target_skills": ["FastAPI", "Docker"],
                "weekly_hours": 8,
            },
        )
    assert resp.status_code == 200
    plan = resp.json()
    assert plan["weekly_hours"] == 8
    assert plan["total_estimated_hours"] > 0
    assert plan["total_weeks"] >= 1

    ordered_skills = [step["skill"] for step in plan["steps"]]
    # Prerequisites must appear before dependent skills
    assert ordered_skills.index("REST API") < ordered_skills.index("FastAPI")
    assert ordered_skills.index("Linux") < ordered_skills.index("Docker")
    for step in plan["steps"]:
        assert step["start_week"] <= step["end_week"]
