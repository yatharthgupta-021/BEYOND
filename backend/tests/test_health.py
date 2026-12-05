"""Tests for /, /health, /version, /opportunities, and CORS."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.tests.conftest import make_test_settings


def test_root_returns_exact_message(client: TestClient) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json() == {"message": "OpportunityHub API is running"}


def test_version_returns_expected_shape(client: TestClient) -> None:
    resp = client.get("/version")
    assert resp.status_code == 200
    data = resp.json()
    assert data == {
        "name": "opportunityhub-backend",
        "version": "0.1.0",
        "build": "test",
    }


def test_health_reports_dataset_count(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["app_version"] == "0.1.0"
    assert data["ai_engine_mode"] == "mock"
    assert isinstance(data["ai_engine_available"], bool)
    assert data["dataset"]["exists"] is True
    assert data["dataset"]["count"] == 3
    assert data["timestamp"].endswith("Z")


def test_health_returns_200_when_dataset_missing(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.csv"
    app = create_app(settings=make_test_settings(data_path=missing))
    with TestClient(app) as tc:
        resp = tc.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["dataset"]["exists"] is False
        assert data["dataset"]["count"] == 0

        opp_resp = tc.get("/opportunities")
        assert opp_resp.status_code == 200
        assert opp_resp.json() == {"count": 0, "items": []}


def test_opportunities_listing_and_filters(client: TestClient) -> None:
    resp = client.get("/opportunities")
    assert resp.status_code == 200
    assert resp.json()["count"] == 3

    filtered = client.get("/opportunities", params={"type": "internship", "skill": "python"})
    assert filtered.status_code == 200
    assert filtered.json()["count"] == 1
    assert filtered.json()["items"][0]["id"] == 101

    single = client.get("/opportunities/101")
    assert single.status_code == 200
    assert single.json()["title"] == "Python Developer Intern"

    missing = client.get("/opportunities/9999")
    assert missing.status_code == 404
    assert set(missing.json()["detail"].keys()) == {"code", "message", "field"}


def test_cors_preflight_allows_vite_origin(client: TestClient) -> None:
    resp = client.options(
        "/recommendations",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert resp.headers.get("access-control-allow-credentials") == "true"


def test_env_cors_trailing_slash_port_and_strict_real_mode(monkeypatch) -> None:
    from backend.config import load_settings

    monkeypatch.setenv(
        "CORS_ORIGINS",
        "https://beyound-app.vercel.app/, http://localhost:5173/",
    )
    monkeypatch.setenv("CORS_ORIGIN_REGEX", r"https://beyound-.*\.vercel\.app")
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.setenv("AI_ENGINE_MODE", "real")

    cfg = load_settings()
    assert cfg.port == 10000
    assert cfg.host == "0.0.0.0"
    assert cfg.ai_engine_mode == "real"
    assert cfg.cors_origins == [
        "https://beyound-app.vercel.app",
        "http://localhost:5173",
    ]

    app = create_app(settings=cfg)
    with TestClient(app) as tc:
        health_resp = tc.get("/health")
        assert health_resp.status_code == 200
        hdata = health_resp.json()
        assert hdata["status"] == "ok"
        assert hdata["ai_engine_mode"] == "real"
        assert hdata["ai_engine_available"] is True
        assert hdata["dataset"]["exists"] is True
        assert hdata["dataset"]["count"] > 0

        vercel_cors = tc.options(
            "/health",
            headers={
                "Origin": "https://beyound-app.vercel.app",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert vercel_cors.status_code == 200
        assert (
            vercel_cors.headers.get("access-control-allow-origin")
            == "https://beyound-app.vercel.app"
        )

        preview_cors = tc.options(
            "/health",
            headers={
                "Origin": "https://beyound-git-main.vercel.app",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preview_cors.status_code == 200
        assert (
            preview_cors.headers.get("access-control-allow-origin")
            == "https://beyound-git-main.vercel.app"
        )
