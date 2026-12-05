"""Tests for eligibility filtering and dynamic explainable scoring."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.services.eligibility import (
    evaluate_eligibility,
    is_deadline_expired,
    parse_eligibility_criteria,
)
from backend.services.explainability import compute_explainable_score
from backend.tests.conftest import make_test_settings


def test_parse_and_evaluate_eligibility_criteria() -> None:
    criteria = parse_eligibility_criteria("B.Tech CSE/IT 2nd/3rd year, CGPA >= 7.5")
    assert {"CSE", "IT"}.issubset(criteria.branches)
    assert criteria.years == frozenset({2, 3})
    assert criteria.min_cgpa == 7.5

    opp = {
        "id": 1,
        "title": "Backend Intern",
        "eligibility": "B.Tech CSE/IT 2nd/3rd year, CGPA >= 7.5",
        "skills": ["Python", "SQL"],
        "deadline": "2027-01-20",
    }

    ok = evaluate_eligibility(
        opp,
        branch="CSE",
        academic_year=3,
        cgpa=8.0,
        reference_date=date(2026, 12, 5),
    )
    assert ok.eligible is True
    assert ok.expired is False
    assert ok.score_factor == 1.0

    wrong_branch = evaluate_eligibility(
        opp, branch="ME", academic_year=3, cgpa=8.0, reference_date=date(2026, 12, 5)
    )
    assert wrong_branch.eligible is False

    low_cgpa = evaluate_eligibility(
        opp, branch="CSE", academic_year=3, cgpa=6.9, reference_date=date(2026, 12, 5)
    )
    assert low_cgpa.eligible is False

    expired = evaluate_eligibility(
        opp, branch="CSE", academic_year=3, cgpa=8.0, reference_date=date(2027, 2, 1)
    )
    assert expired.eligible is False
    assert expired.expired is True
    assert is_deadline_expired("2026-12-01", reference_date=date(2026, 12, 5)) is True


def test_explainable_score_components_and_rationale() -> None:
    elig_ok = evaluate_eligibility(
        {"eligibility": "Open to all", "deadline": "2027-01-20"},
        reference_date=date(2026, 12, 5),
    )
    breakdown = compute_explainable_score(
        matched_skills=["Python", "SQL"],
        missing_skills=["Git"],
        total_opp_skills=3,
        text_overlap_ratio=0.5,
        eligibility_eval=elig_ok,
        deadline="2027-01-20",
        student_has_skills=True,
        reference_date=date(2026, 12, 5),
    )
    assert 0 <= breakdown.total_score <= 100
    assert breakdown.skill_score > 0
    assert breakdown.eligibility_score == 15.0
    assert breakdown.deadline_score == 5.0
    assert "Matched: Python, SQL" in breakdown.explanation
    assert "Missing: Git" in breakdown.explanation


def test_opportunities_endpoint_supports_eligibility_query_filters(tmp_path: Path) -> None:
    csv_path = tmp_path / "opps.csv"
    csv_path.write_text(
        "id,title,type,description,skills,eligibility,deadline\n"
        "1,CSE High CGPA Intern,Internship,Backend.,Python,B.Tech CSE 3rd year, CGPA >= 8.0,2027-01-20\n"
        "2,Open Hackathon,Hackathon,Civic tech.,Python,Open to all students,2027-01-20\n"
        "3,Expired Workshop,Workshop,Old.,Git,Open to all,2020-01-01\n",
        encoding="utf-8",
    )
    # Quote eligibility with comma properly
    csv_path.write_text(
        "id,title,type,description,skills,eligibility,deadline\n"
        '1,CSE High CGPA Intern,Internship,Backend.,Python,"B.Tech CSE 3rd year, CGPA >= 8.0",2027-01-20\n'
        "2,Open Hackathon,Hackathon,Civic tech.,Python,Open to all students,2027-01-20\n"
        "3,Expired Workshop,Workshop,Old.,Git,Open to all,2020-01-01\n",
        encoding="utf-8",
    )
    app = create_app(settings=make_test_settings(data_path=csv_path))
    with TestClient(app) as tc:
        resp = tc.get(
            "/opportunities",
            params={"branch": "ME", "year": 3, "cgpa": 7.5, "active_only": True},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 1
    assert data["items"][0]["id"] == 2
