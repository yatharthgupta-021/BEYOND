"""PDF upload validation tests."""

from __future__ import annotations

from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.tests.conftest import make_test_settings


def test_no_file_returns_no_file_code(client: TestClient) -> None:
    resp = client.post("/recommendations")
    assert resp.status_code == 422
    assert resp.json()["detail"]["code"] == "NO_FILE"
    assert resp.json()["detail"]["field"] == "resume"


def test_txt_upload_returns_not_pdf(client: TestClient) -> None:
    resp = client.post(
        "/recommendations",
        files={"resume": ("notes.txt", b"Python SQL resume", "text/plain")},
    )
    assert resp.status_code == 415
    assert resp.json()["detail"]["code"] == "NOT_PDF"


def test_fake_pdf_extension_without_magic_bytes_returns_not_pdf(client: TestClient) -> None:
    resp = client.post(
        "/recommendations",
        files={"resume": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert resp.status_code == 415
    assert resp.json()["detail"]["code"] == "NOT_PDF"


def test_empty_file_returns_empty_file_code(client: TestClient) -> None:
    resp = client.post(
        "/recommendations",
        files={"resume": ("empty.pdf", b"", "application/pdf")},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "EMPTY_FILE"


def test_oversized_upload_returns_file_too_large(
    temp_opportunities_csv: Path,
) -> None:
    app = create_app(
        settings=make_test_settings(data_path=temp_opportunities_csv, max_upload_mb=1)
    )
    oversized = b"%PDF-1.4\n" + (b"0" * (1024 * 1024 + 100))
    with TestClient(app) as tc:
        resp = tc.post(
            "/recommendations",
            files={"resume": ("big.pdf", oversized, "application/pdf")},
        )
    assert resp.status_code == 413
    assert resp.json()["detail"]["code"] == "FILE_TOO_LARGE"


def test_corrupt_pdf_returns_pdf_unreadable(client: TestClient) -> None:
    resp = client.post(
        "/recommendations",
        files={"resume": ("corrupt.pdf", b"%PDF-1.4\ncorrupted-garbage", "application/pdf")},
    )
    assert resp.status_code == 422
    assert resp.json()["detail"]["code"] == "PDF_UNREADABLE"


def test_too_many_pages_returns_pdf_unreadable(
    tmp_path: Path, temp_opportunities_csv: Path
) -> None:
    pdf_path = tmp_path / "many_pages.pdf"
    doc = pymupdf.open()
    for i in range(4):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i} Python")
    doc.save(pdf_path)
    doc.close()

    app = create_app(
        settings=make_test_settings(data_path=temp_opportunities_csv, max_pdf_pages=2)
    )
    with TestClient(app) as tc:
        resp = tc.post(
            "/recommendations",
            files={"resume": ("many_pages.pdf", pdf_path.read_bytes(), "application/pdf")},
        )
    assert resp.status_code == 422
    assert resp.json()["detail"]["code"] == "PDF_UNREADABLE"


def test_blank_pdf_returns_no_text_in_pdf(client: TestClient, blank_pdf: Path) -> None:
    with blank_pdf.open("rb") as f:
        resp = client.post(
            "/recommendations",
            files={"resume": ("blank.pdf", f, "application/pdf")},
        )
    assert resp.status_code == 422
    body = resp.json()
    assert body["detail"]["code"] == "NO_TEXT_IN_PDF"
    assert "text-based PDF" in body["detail"]["message"]
