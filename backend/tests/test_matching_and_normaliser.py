"""Phase 2 tests: _normalise, LocalMatcher, RealMatcher, FallbackMatcher, and CORS expose_headers."""

from __future__ import annotations

import sys
import time
import types
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.schemas import RecommendationResponse
from backend.services.matching import _normalise
from backend.tests.conftest import make_test_settings


def test_normalise_handles_all_tolerated_variants() -> None:
    opps = [
        {"id": 101, "title": "Python Intern", "type": "Internship", "deadline": "2026-12-20"},
        {"id": 102, "title": "Data Fellowship", "type": "Training", "deadline": "2027-01-15"},
    ]

    # 1. Bare list + id/score(0..1 similarity)/matched/missing/why/deadline_date + extra unknown key
    bare = [
        {
            "id": "101",
            "similarity": 0.894,
            "matched": ["Python"],
            "missing": ["Git"],
            "why": "Strong Python fit.",
            "deadline_date": "20-12-2026",
            "unexpected_extra": "drop-me",
        }
    ]
    res1 = _normalise(bare, opportunities=opps, student_skills=["Python"])
    assert isinstance(res1, RecommendationResponse)
    assert res1.recommendations[0].opportunity_id == 101
    assert res1.recommendations[0].match_score == 89.4
    assert res1.recommendations[0].deadline == "2026-12-20"
    assert res1.recommendations[0].explanation == "Strong Python fit."

    # 2. {"results": [...]} + opp_id/score/skills_matched/skill_gap/rationale/last_date
    results_payload = {
        "results": [
            {
                "opp_id": 102,
                "score": 77,
                "skills_matched": ["SQL"],
                "skill_gap": ["Docker"],
                "rationale": "Matches SQL.",
                "last_date": "2027/01/15",
            }
        ]
    }
    res2 = _normalise(results_payload, opportunities=opps, student_skills=["SQL"])
    assert isinstance(res2, RecommendationResponse)
    assert res2.recommendations[0].opportunity_id == 102
    assert res2.recommendations[0].match_score == 77
    assert res2.recommendations[0].matched_skills == ["SQL"]
    assert res2.recommendations[0].missing_skills == ["Docker"]
    assert res2.recommendations[0].deadline == "2027-01-15"

    # 3. {"data": [...]} + reason + score clamping + dedupe + deterministic tie-break
    data_payload = {
        "data": [
            {"opportunity_id": 202, "title": "B", "type": "Workshop", "match_score": 150, "reason": "High"},
            {"opportunity_id": 201, "title": "A", "type": "Workshop", "match_score": 100, "reason": "Tie"},
            {"opportunity_id": 202, "title": "B-dup", "type": "Workshop", "match_score": 50, "reason": "Lower"},
        ]
    }
    res3 = _normalise(data_payload, student_skills=["Python"])
    assert isinstance(res3, RecommendationResponse)
    assert [r.opportunity_id for r in res3.recommendations] == [201, 202]
    assert [r.match_score for r in res3.recommendations] == [100, 100]


def test_auto_mode_without_ai_engine_uses_deterministic_local_matcher(
    monkeypatch, temp_opportunities_csv: Path, sample_resume_pdf: Path
) -> None:
    monkeypatch.setitem(sys.modules, "ai_engine", None)
    monkeypatch.setitem(sys.modules, "ai_engine.recommendation_engine", None)
    monkeypatch.setitem(sys.modules, "ai_engine.matcher", None)
    app = create_app(
        settings=make_test_settings(
            data_path=temp_opportunities_csv, ai_engine_mode="auto"
        )
    )
    with TestClient(app) as tc:
        health = tc.get("/health").json()
        assert health["ai_engine_available"] is False
        assert health["ai_engine_mode"] == "fallback"

        raw = sample_resume_pdf.read_bytes()
        r1 = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", raw, "application/pdf")},
        )
        r2 = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", raw, "application/pdf")},
        )

    assert r1.status_code == 200
    assert r1.headers.get("x-ai-mode") == "fallback"
    assert r1.json() == r2.json()

    validated = RecommendationResponse.model_validate(r1.json())
    assert len(validated.recommendations) == 3
    # 101 requires Python;SQL;Git (all 3 present in sample_resume_pdf) -> highest score
    assert validated.recommendations[0].opportunity_id == 101
    assert "AI engine unavailable" in validated.recommendations[0].explanation


def test_auto_mode_without_ai_engine_and_missing_csv_never_500s(
    monkeypatch, tmp_path: Path, sample_resume_pdf: Path
) -> None:
    monkeypatch.setitem(sys.modules, "ai_engine", None)
    monkeypatch.setitem(sys.modules, "ai_engine.recommendation_engine", None)
    monkeypatch.setitem(sys.modules, "ai_engine.matcher", None)
    app = create_app(
        settings=make_test_settings(
            data_path=tmp_path / "missing.csv", ai_engine_mode="auto"
        )
    )
    with TestClient(app) as tc:
        resp = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", sample_resume_pdf.read_bytes(), "application/pdf")},
        )
    assert resp.status_code == 200
    assert resp.headers.get("x-ai-mode") == "fallback"
    validated = RecommendationResponse.model_validate(resp.json())
    assert "AI engine unavailable" in validated.recommendations[0].explanation


def test_auto_mode_with_stub_ai_engine_returns_real_mode(
    monkeypatch, temp_opportunities_csv: Path, sample_resume_pdf: Path
) -> None:
    stub_pkg = types.ModuleType("ai_engine")
    stub_matcher = types.ModuleType("ai_engine.matcher")

    def fake_get_recommendations(student_profile: dict, opportunities: list[dict]) -> dict:
        return {
            "results": [
                {
                    "id": 103,
                    "similarity": 0.92,
                    "matched": ["SQL"],
                    "missing": ["Data Analysis"],
                    "why": "Stub AI engine ranked 103 first.",
                    "deadline_date": "2027-02-01",
                }
            ]
        }

    stub_matcher.get_recommendations = fake_get_recommendations  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_engine", stub_pkg)
    monkeypatch.setitem(sys.modules, "ai_engine.recommendation_engine", None)
    monkeypatch.setitem(sys.modules, "ai_engine.matcher", stub_matcher)

    app = create_app(
        settings=make_test_settings(
            data_path=temp_opportunities_csv, ai_engine_mode="auto"
        )
    )
    with TestClient(app) as tc:
        health = tc.get("/health").json()
        assert health["ai_engine_available"] is True
        assert health["ai_engine_mode"] == "real"

        resp = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", sample_resume_pdf.read_bytes(), "application/pdf")},
        )

    assert resp.status_code == 200
    assert resp.headers.get("x-ai-mode") == "real"
    validated = RecommendationResponse.model_validate(resp.json())
    assert validated.recommendations[0].opportunity_id == 103
    assert validated.recommendations[0].match_score == 92.0
    assert validated.recommendations[0].explanation == "Stub AI engine ranked 103 first."


def test_auto_mode_falls_back_when_stub_ai_engine_raises_or_times_out(
    monkeypatch, temp_opportunities_csv: Path, sample_resume_pdf: Path
) -> None:
    stub_pkg = types.ModuleType("ai_engine")
    stub_matcher = types.ModuleType("ai_engine.matcher")

    def exploding_get_recommendations(student_profile: dict, opportunities: list[dict]) -> dict:
        raise RuntimeError("boom")

    stub_matcher.get_recommendations = exploding_get_recommendations  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_engine", stub_pkg)
    monkeypatch.setitem(sys.modules, "ai_engine.recommendation_engine", None)
    monkeypatch.setitem(sys.modules, "ai_engine.matcher", stub_matcher)

    app = create_app(
        settings=make_test_settings(
            data_path=temp_opportunities_csv, ai_engine_mode="auto"
        )
    )
    with TestClient(app) as tc:
        resp = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", sample_resume_pdf.read_bytes(), "application/pdf")},
        )
    assert resp.status_code == 200
    assert resp.headers.get("x-ai-mode") == "fallback"
    RecommendationResponse.model_validate(resp.json())

    # Also test timeout fallback
    def slow_get_recommendations(student_profile: dict, opportunities: list[dict]) -> dict:
        time.sleep(0.5)
        return []

    stub_matcher.get_recommendations = slow_get_recommendations  # type: ignore[attr-defined]
    settings_fast_timeout = make_test_settings(
        data_path=temp_opportunities_csv, ai_engine_mode="auto"
    )
    # Create settings with 0.05s timeout
    from dataclasses import replace

    settings_fast_timeout = replace(settings_fast_timeout, ai_engine_timeout_seconds=0.05)
    app_timeout = create_app(settings=settings_fast_timeout)
    with TestClient(app_timeout) as tc:
        resp2 = tc.post(
            "/recommendations",
            files={"resume": ("resume.pdf", sample_resume_pdf.read_bytes(), "application/pdf")},
        )
    assert resp2.status_code == 200
    assert resp2.headers.get("x-ai-mode") == "fallback"


def test_cors_exposes_custom_headers(client: TestClient) -> None:
    resp = client.get(
        "/health",
        headers={"Origin": "http://localhost:5173"},
    )
    assert resp.status_code == 200
    exposed = resp.headers.get("access-control-expose-headers", "")
    for header in ("X-AI-Mode", "X-Request-ID", "X-Process-Time-Ms"):
        assert header in exposed
