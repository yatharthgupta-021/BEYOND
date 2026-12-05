"""Shared pytest fixtures for OpportunityHub backend tests."""

from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend.config import REPO_ROOT, Settings
from backend.main import create_app


def _make_pdf(path: Path, pages: list[str]) -> Path:
    """Create a text-based PDF using PyMuPDF (no network)."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text, fontsize=11)
    doc.save(path)
    doc.close()
    return path


@pytest.fixture(scope="session")
def sample_resume_pdf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Session-scoped 2-page valid resume PDF generated locally with PyMuPDF."""
    pdf_dir = tmp_path_factory.mktemp("pdfs")
    pdf_path = pdf_dir / "sample_resume.pdf"
    return _make_pdf(
        pdf_path,
        [
            "Aarav Sharma\nB.Tech Computer Science\nSkills: Python, SQL, FastAPI",
            "Experience:\nBuilt REST API services with Python and SQL.\nProjects: Git workflow automation.",
        ],
    )


@pytest.fixture()
def blank_pdf(tmp_path: Path) -> Path:
    """Valid PDF with a blank page and no extractable text."""
    return _make_pdf(tmp_path / "blank.pdf", [""])


@pytest.fixture()
def no_skills_pdf(tmp_path: Path) -> Path:
    """Valid PDF with text that matches zero technical skill keywords."""
    return _make_pdf(
        tmp_path / "no_skills.pdf",
        ["Hello world. I enjoy painting landscapes and playing chess."],
    )


@pytest.fixture()
def temp_opportunities_csv(tmp_path: Path) -> Path:
    """Temporary valid opportunities CSV with 3 rows."""
    csv_path = tmp_path / "opportunities.csv"
    csv_path.write_text(
        "id,title,type,description,skills,eligibility,deadline\n"
        '101,Python Developer Intern,Internship,Build backend APIs.,Python;SQL;Git,B.Tech 2nd/3rd year,2026-12-20\n'
        '102,Backend Engineering Fellowship,Training,Learn FastAPI and Docker.,Python;FastAPI;Docker,Final year CS,2027-01-15\n'
        '103,Open Data Hackathon,Hackathon,Solve analytics challenges.,SQL;Data Analysis,Open to all students,2027-02-01\n',
        encoding="utf-8",
    )
    return csv_path


@pytest.fixture()
def broken_csv(tmp_path: Path) -> Path:
    """CSV with missing columns and malformed rows to test graceful degradation."""
    csv_path = tmp_path / "broken.csv"
    csv_path.write_text(
        "\ufeffID,Title,Skills,Deadline\n"
        ",Missing ID Row,Python;SQL,2026-12-20\n"
        "201,Valid Row Without Type,Python|Git,not-a-date\n"
        "abc,Non Int Id Row,\"[\"\"SQL\"\", \"\"Docker\"\"]\",2027-01-10\n",
        encoding="utf-8",
    )
    return csv_path


def make_test_settings(
    *,
    data_path: Path,
    max_upload_mb: int = 5,
    max_pdf_pages: int = 15,
    ai_engine_mode: str = "mock",
) -> Settings:
    """Construct isolated Settings for test clients."""
    return Settings(
        app_name="opportunityhub-backend",
        app_version="0.1.0",
        app_env="test",
        log_level="WARNING",
        host="127.0.0.1",
        port=8000,
        cors_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        data_path=str(data_path),
        max_upload_mb=max_upload_mb,
        max_pdf_pages=max_pdf_pages,
        top_k_recommendations=10,
        min_match_score=0.0,
        ai_engine_mode=ai_engine_mode,
        ai_engine_timeout_seconds=20.0,
        embeddings_enabled="off",
        repo_root=REPO_ROOT,
    )


@pytest.fixture()
def client(temp_opportunities_csv: Path) -> TestClient:
    """FastAPI TestClient configured with AI_ENGINE_MODE=mock and a temp CSV."""
    settings = make_test_settings(data_path=temp_opportunities_csv)
    app = create_app(settings=settings)
    with TestClient(app) as test_client:
        yield test_client
