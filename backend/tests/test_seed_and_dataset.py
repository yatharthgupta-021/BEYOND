"""Tests for synthetic opportunity dataset and seed_data tool."""

from __future__ import annotations

from pathlib import Path

from backend.config import REPO_ROOT
from backend.repositories.csv_repository import CsvOpportunityRepository
from backend.tools.seed_data import seed_opportunities_csv


def test_seed_opportunities_csv_creates_valid_dataset(tmp_path: Path) -> None:
    target = tmp_path / "opportunities.csv"
    out = seed_opportunities_csv(target)
    assert out.is_file()

    repo = CsvOpportunityRepository(out)
    items = repo.list_all()
    assert len(items) >= 25

    types = {item["type"] for item in items}
    assert {"Internship", "Scholarship", "Hackathon", "Fellowship"}.issubset(types)


def test_repo_root_dataset_exists_and_loads_cleanly() -> None:
    csv_path = REPO_ROOT / "data" / "opportunities.csv"
    assert csv_path.is_file()
    repo = CsvOpportunityRepository(csv_path)
    items = repo.list_all()
    assert len(items) >= 25
    assert all(item["id"] and item["title"] for item in items)
