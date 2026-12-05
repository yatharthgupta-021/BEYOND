"""Tests verifying uniform error envelope shape across all error codes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def _assert_error_envelope(resp_json: dict, expected_code: str) -> None:
    assert set(resp_json.keys()) == {"detail"}
    detail = resp_json["detail"]
    assert set(detail.keys()) == {"code", "message", "field"}
    assert detail["code"] == expected_code
    assert isinstance(detail["message"], str) and len(detail["message"]) > 0


def test_error_envelope_identical_across_error_codes(
    client: TestClient, blank_pdf: Path
) -> None:
    # NO_FILE
    r_no_file = client.post("/recommendations")
    _assert_error_envelope(r_no_file.json(), "NO_FILE")

    # NOT_PDF
    r_not_pdf = client.post(
        "/recommendations",
        files={"resume": ("notes.txt", b"hello", "text/plain")},
    )
    _assert_error_envelope(r_not_pdf.json(), "NOT_PDF")

    # EMPTY_FILE
    r_empty = client.post(
        "/recommendations",
        files={"resume": ("empty.pdf", b"", "application/pdf")},
    )
    _assert_error_envelope(r_empty.json(), "EMPTY_FILE")

    # PDF_UNREADABLE
    r_unreadable = client.post(
        "/recommendations",
        files={"resume": ("bad.pdf", b"%PDF-1.4\nbad", "application/pdf")},
    )
    _assert_error_envelope(r_unreadable.json(), "PDF_UNREADABLE")

    # NO_TEXT_IN_PDF
    with blank_pdf.open("rb") as f:
        r_no_text = client.post(
            "/recommendations",
            files={"resume": ("blank.pdf", f, "application/pdf")},
        )
    _assert_error_envelope(r_no_text.json(), "NO_TEXT_IN_PDF")

    # DATA_UNAVAILABLE (404 single opportunity)
    r_opp = client.get("/opportunities/does-not-exist")
    _assert_error_envelope(r_opp.json(), "DATA_UNAVAILABLE")
