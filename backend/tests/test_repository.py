"""Tests for CsvOpportunityRepository parsing, resilience, and reloading."""

from __future__ import annotations

from pathlib import Path

from backend.repositories.csv_repository import CsvOpportunityRepository, parse_skills_cell


def test_parse_skills_in_all_four_formats() -> None:
    assert parse_skills_cell("Python;SQL;Git") == ["Python", "SQL", "Git"]
    assert parse_skills_cell("Python | SQL | Git") == ["Python", "SQL", "Git"]
    assert parse_skills_cell("Python, SQL, Git") == ["Python", "SQL", "Git"]
    assert parse_skills_cell('["Python", "SQL", "Git"]') == ["Python", "SQL", "Git"]


def test_broken_csv_skips_bad_rows_and_handles_bom_and_case(broken_csv: Path) -> None:
    repo = CsvOpportunityRepository(broken_csv)
    items = repo.list_all()
    assert len(items) == 2
    assert items[0]["id"] == 201
    assert items[0]["skills"] == ["Python", "Git"]
    assert items[0]["deadline"] == ""
    assert items[1]["id"] == "abc"
    assert items[1]["skills"] == ["SQL", "Docker"]
    assert items[1]["deadline"] == "2027-01-10"


def test_repository_reload_picks_up_edits(temp_opportunities_csv: Path) -> None:
    repo = CsvOpportunityRepository(temp_opportunities_csv)
    assert repo.count() == 3

    with temp_opportunities_csv.open("a", encoding="utf-8") as f:
        f.write("104,Cloud Workshop,Workshop,Hands-on Linux.,Linux;Docker,All years,2027-03-01\n")

    repo.reload()
    assert repo.count() == 4
    added = repo.get(104)
    assert added is not None
    assert added["title"] == "Cloud Workshop"
