"""Integration tests verifying BEYOND Advanced AI Engine 2.1 backend integration."""

from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.schemas import RecommendationResponse
from backend.tests.conftest import make_test_settings


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def _write_rich_csv(path: Path) -> None:
    fieldnames = [
        "id",
        "title",
        "type",
        "description",
        "skills",
        "preferred_skills",
        "eligibility",
        "education_requirements",
        "academic_year",
        "min_cgpa",
        "deadline",
        "domain",
        "location",
        "work_mode",
        "salary",
        "source",
    ]
    rows = [
        {
            "id": "2001",
            "title": "Data Analytics Intern",
            "type": "Internship",
            "description": "Analyze academic and product datasets using Python, Pandas, and SQL.",
            "skills": "Python;Pandas;SQL;Data Analysis",
            "preferred_skills": "Tableau;Git",
            "eligibility": "B.Tech CSE/IT 3rd year, CGPA >= 7.0",
            "education_requirements": "B.Tech",
            "academic_year": "3rd year",
            "min_cgpa": "7.0",
            "deadline": "2027-02-15",
            "domain": "Data & Analytics",
            "location": "Bengaluru",
            "work_mode": "Hybrid",
            "salary": "25000 INR/month",
            "source": "synthetic_demo_csv",
        },
        {
            "id": "2002",
            "title": "Senior M.Tech ML Research Intern (Ineligible)",
            "type": "Internship",
            "description": "Research in deep learning and Python.",
            "skills": "Python;SQL;Data Analysis",
            "preferred_skills": "PyTorch",
            "eligibility": "M.Tech only, CGPA >= 9.2",
            "education_requirements": "M.Tech",
            "academic_year": "1st year",
            "min_cgpa": "9.2",
            "deadline": "2027-02-20",
            "domain": "AI/ML",
            "location": "Hyderabad",
            "work_mode": "Onsite",
            "salary": "40000 INR/month",
            "source": "synthetic_demo_csv",
        },
        {
            "id": "2003",
            "title": "Expired Python Backend Role",
            "type": "Job",
            "description": "Backend APIs in Python and SQL.",
            "skills": "Python;SQL",
            "preferred_skills": "Docker",
            "eligibility": "B.Tech",
            "education_requirements": "B.Tech",
            "academic_year": "3rd year",
            "min_cgpa": "6.5",
            "deadline": "2025-01-10",
            "domain": "Backend",
            "location": "Remote",
            "work_mode": "Remote",
            "salary": "8 LPA",
            "source": "synthetic_demo_csv",
        },
        {
            "id": "2004",
            "title": "Frontend React Developer Intern",
            "type": "Internship",
            "description": "Build modern web UIs with React, TypeScript, HTML, CSS.",
            "skills": "JavaScript;TypeScript;React;HTML;CSS",
            "preferred_skills": "Tailwind CSS",
            "eligibility": "B.Tech",
            "education_requirements": "B.Tech",
            "academic_year": "3rd year",
            "min_cgpa": "6.5",
            "deadline": "2027-03-01",
            "domain": "Frontend",
            "location": "Remote",
            "work_mode": "Remote",
            "salary": "20000 INR/month",
            "source": "synthetic_demo_csv",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_real_engine_21_pdf_recommendations_and_provenance(tmp_path: Path) -> None:
    csv_path = tmp_path / "rich_opps.csv"
    _write_rich_csv(csv_path)

    resume_text = (
        "Aarav Sharma\n"
        "Education\n"
        "B.Tech in Computer Science, 3rd Year, CGPA: 8.1\n"
        "Objective\n"
        "Interested in Artificial Intelligence and distributed systems.\n"
        "Skills\n"
        "Python, Pandas, SQL\n"
        "Links: GitHub (github.com/aarav)\n"
        "Projects\n"
        "Student Performance Analysis\n"
        "Analysed academic records using Python, Pandas and SQL. Created charts and identified trends.\n"
    )
    pdf_bytes = _make_pdf_bytes(resume_text)

    app = create_app(settings=make_test_settings(data_path=csv_path, ai_engine_mode="real"))
    with TestClient(app) as tc:
        t0 = time.perf_counter()
        resp = tc.post(
            "/recommendations",
            files={"resume": ("aarav.pdf", pdf_bytes, "application/pdf")},
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    assert resp.status_code == 200
    assert resp.headers.get("x-ai-mode") == "real"
    assert resp.headers.get("x-ai-engine") == "advanced_v2.1.0"
    assert elapsed_ms >= 0

    payload = resp.json()
    # JSON serializable check
    json.dumps(payload)

    validated = RecommendationResponse.model_validate(payload)
    assert validated.engine_mode == "advanced_v2.1.0"

    # Existing frontend fields preserved
    skills = validated.student_profile.skills
    assert "Python" in skills
    assert "SQL" in skills
    # GitHub must NOT be converted into Git
    assert "Git" not in skills
    # Interest-only AI mention must NOT be treated as possessed skill
    assert "Artificial Intelligence" not in skills
    # Project-supported Data Analysis must be recognized
    assert "Data Analysis" in skills

    adv = validated.advanced_analysis
    assert adv is not None
    assert adv["engine_version"] == "2.1.0"
    assert "Artificial Intelligence" in adv["skill_provenance"]["interest_only_skills"]
    assert "Data Analysis" in adv["skill_provenance"]["project_supported_skills"]

    # Actionable recommendations must exclude confirmed ineligible (2002) and expired (2003)
    active_ids = [r.opportunity_id for r in validated.recommendations]
    assert 2001 in active_ids
    assert 2002 not in active_ids
    assert 2003 not in active_ids

    # Unavailable/ineligible and expired remain accessible in recommendation_groups
    groups = adv["recommendation_groups"]
    assert 2002 in groups["currently_ineligible"]
    assert 2003 in groups["expired"]

    # Rich advanced intelligence keys present
    for key in (
        "student_profile",
        "skill_provenance",
        "resume_evidence",
        "career_paths",
        "opportunity_unlock_analysis",
        "future_fit_analysis",
        "learning_roadmap",
        "roadmap_modes",
        "resume_improvement_suggestions",
        "eligibility_summary",
        "deadline_insights",
    ):
        assert key in adv


def test_different_resumes_produce_different_profiles_and_rankings(tmp_path: Path) -> None:
    csv_path = tmp_path / "rich_opps.csv"
    _write_rich_csv(csv_path)

    data_resume = _make_pdf_bytes(
        "Education\nB.Tech 3rd Year, CGPA: 8.2\nSkills\nPython, Pandas, SQL, Data Analysis\n"
    )
    frontend_resume = _make_pdf_bytes(
        "Education\nB.Tech 3rd Year, CGPA: 8.2\nSkills\nJavaScript, TypeScript, React, HTML, CSS\n"
    )

    app = create_app(settings=make_test_settings(data_path=csv_path, ai_engine_mode="real"))
    with TestClient(app) as tc:
        r_data = tc.post(
            "/recommendations",
            files={"resume": ("data.pdf", data_resume, "application/pdf")},
        ).json()
        r_fe = tc.post(
            "/recommendations",
            files={"resume": ("fe.pdf", frontend_resume, "application/pdf")},
        ).json()

    assert r_data["student_profile"]["skills"] != r_fe["student_profile"]["skills"]
    assert r_data["recommendations"][0]["opportunity_id"] == 2001
    assert r_fe["recommendations"][0]["opportunity_id"] == 2004


def test_real_mode_never_silently_falls_back_on_error(
    monkeypatch, tmp_path: Path, sample_resume_pdf: Path
) -> None:
    csv_path = tmp_path / "rich_opps.csv"
    _write_rich_csv(csv_path)
    monkeypatch.setitem(sys.modules, "ai_engine.recommendation_engine", None)

    app = create_app(settings=make_test_settings(data_path=csv_path, ai_engine_mode="real"))
    with TestClient(app) as tc:
        # Force ImportError on ai_engine.matcher too so RealMatcher fails cleanly
        monkeypatch.setitem(sys.modules, "ai_engine.matcher", None)
        resp = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", sample_resume_pdf.read_bytes(), "application/pdf")},
        )
    assert resp.status_code >= 500
    assert "detail" in resp.json()


def test_empty_dataset_and_invalid_pdf_in_real_mode(tmp_path: Path) -> None:
    missing_csv = tmp_path / "missing.csv"
    pdf_bytes = _make_pdf_bytes("Skills\nPython, SQL\n")

    app = create_app(settings=make_test_settings(data_path=missing_csv, ai_engine_mode="real"))
    with TestClient(app) as tc:
        ok_resp = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
        )
        bad_resp = tc.post(
            "/recommendations",
            files={"resume": ("not_pdf.txt", b"hello", "text/plain")},
        )

    assert ok_resp.status_code == 200
    assert ok_resp.json()["recommendations"] == []
    assert bad_resp.status_code == 415
    assert bad_resp.json()["detail"]["code"] == "NOT_PDF"


def test_advanced_endpoints_match_direct_engine_and_support_interactive_flows(
    tmp_path: Path,
) -> None:
    from ai_engine.recommendation_engine import analyze_student_from_text
    from backend.services.opportunity_mapper import map_opportunities_for_ai
    from backend.repositories.csv_repository import CsvOpportunityRepository

    csv_path = tmp_path / "rich_opps.csv"
    _write_rich_csv(csv_path)
    repo = CsvOpportunityRepository(csv_path)
    mapped = map_opportunities_for_ai(repo.list_all())

    resume_text = (
        "Education\nB.Tech 3rd Year, CGPA: 8.1\n"
        "Skills\nPython, Pandas, SQL\n"
        "Projects\nStudent Performance Analysis\n"
        "Analysed academic records using Python, Pandas and SQL.\n"
    )
    ref_date = "2026-12-05"

    direct = analyze_student_from_text(
        resume_text,
        mapped,
        preferences={
            "daily_learning_hours": 2.0,
            "readiness_threshold": 70,
            "top_k": 10,
        },
        current_date=ref_date,
    )

    app = create_app(settings=make_test_settings(data_path=csv_path, ai_engine_mode="real"))
    with TestClient(app) as tc:
        # 1. /advanced/analyze parity with direct engine
        ana_resp = tc.post(
            "/advanced/analyze",
            json={
                "resume_text": resume_text,
                "daily_learning_hours": 2.0,
                "readiness_threshold": 70,
                "top_k": 10,
                "current_date": ref_date,
            },
        )
        assert ana_resp.status_code == 200
        ana_data = ana_resp.json()["analysis"]
        assert ana_data["detected_skills"] == direct["detected_skills"]
        assert [r["opportunity_id"] for r in ana_data["active_recommendations"]] == [
            r["opportunity_id"] for r in direct["active_recommendations"]
        ]

        # 2. /advanced/simulate-skills
        sim_resp = tc.post(
            "/advanced/simulate-skills",
            json={
                "student_skills": ["Python", "SQL"],
                "simulated_skills": ["Pandas", "Data Analysis"],
                "opportunity_id": 2001,
                "current_date": ref_date,
            },
        )
        assert sim_resp.status_code == 200
        ff = sim_resp.json()["future_fit"]
        assert ff["potential_skill_coverage"] > ff["current_required_coverage"]

        # 3. /advanced/compare
        cmp_resp = tc.post(
            "/advanced/compare",
            json={
                "opportunity_id_a": 2001,
                "opportunity_id_b": 2002,
                "skills": ["Python", "Pandas", "SQL", "Data Analysis"],
                "education": "B.Tech",
                "academic_year": 3,
                "cgpa": 8.1,
                "current_date": ref_date,
            },
        )
        assert cmp_resp.status_code == 200
        assert cmp_resp.json()["comparison"]["immediate_application_priority"] == 2001

        # 4. /advanced/roadmap
        rm_resp = tc.post(
            "/advanced/roadmap",
            json={
                "student_skills": ["Python", "SQL"],
                "mode": "selected_opportunity",
                "opportunity_id": 2001,
                "current_date": ref_date,
            },
        )
        assert rm_resp.status_code == 200
        assert rm_resp.json()["roadmap"]["mode"] == "selected_opportunity"

        # 5. /advanced/resume-advice
        adv_resp = tc.post(
            "/advanced/resume-advice",
            json={
                "opportunity_id": 2001,
                "resume_text": resume_text,
            },
        )
        assert adv_resp.status_code == 200
        assert "emphasis_suggestions" in adv_resp.json()["advice"]
