"""Eligibility parsing and filtering for branch, academic year, CGPA, skills, and deadlines."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from backend.repositories.csv_repository import parse_skills_cell
from backend.services.skills import normalize_skill_list

_KNOWN_BRANCHES = {"CSE", "IT", "ECE", "EE", "ME", "CE", "AI", "DS", "BCA", "MCA", "B.SC"}
_CGPA_RE = re.compile(r"cgpa\s*(?:>=|>|of|min(?:imum)?)?\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b([1-4])(?:st|nd|rd|th)\s*(?:year)?\b", re.IGNORECASE)


@dataclass(frozen=True)
class EligibilityCriteria:
    """Structured eligibility constraints parsed from free-text CSV strings."""

    branches: frozenset[str] = frozenset()
    years: frozenset[int] = frozenset()
    min_cgpa: float | None = None
    open_to_all_branches: bool = True
    open_to_all_years: bool = True


@dataclass(frozen=True)
class EligibilityEvaluation:
    """Result of evaluating a student profile against an opportunity."""

    eligible: bool
    expired: bool
    reasons: list[str] = field(default_factory=list)
    score_factor: float = 1.0


def parse_eligibility_criteria(raw_text: str) -> EligibilityCriteria:
    """Parse branch, academic year, and minimum CGPA from an eligibility string."""
    text = (raw_text or "").strip()
    if not text:
        return EligibilityCriteria()

    lower = text.lower()
    open_all_branches = (
        "all branch" in lower
        or "open to all" in lower
        or "all undergraduate" in lower
        or "all engineering" in lower
    )

    found_branches: set[str] = set()
    if not open_all_branches:
        tokens = re.findall(r"[A-Za-z\.]+", text.upper())
        for tok in tokens:
            if tok in _KNOWN_BRANCHES:
                found_branches.add(tok)
        if not found_branches:
            open_all_branches = True

    found_years: set[int] = {int(m) for m in _YEAR_RE.findall(text)}
    if "final year" in lower or "final-year" in lower:
        found_years.add(4)
    open_all_years = len(found_years) == 0 or "all year" in lower or "1st/2nd/3rd/4th" in lower

    cgpa_match = _CGPA_RE.search(text)
    min_cgpa = float(cgpa_match.group(1)) if cgpa_match else None

    return EligibilityCriteria(
        branches=frozenset(found_branches),
        years=frozenset(found_years),
        min_cgpa=min_cgpa,
        open_to_all_branches=open_all_branches,
        open_to_all_years=open_all_years,
    )


def is_deadline_expired(
    deadline: str, *, reference_date: date | None = None
) -> bool:
    """Return True if deadline is strictly before reference_date."""
    text = (deadline or "").strip()
    if not text:
        return False
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return False
    ref = reference_date or date.today()
    return parsed < ref


def days_until_deadline(
    deadline: str, *, reference_date: date | None = None
) -> int | None:
    """Return signed day delta until deadline, or None if unknown."""
    text = (deadline or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None
    ref = reference_date or date.today()
    return (parsed - ref).days


def evaluate_eligibility(
    opportunity: dict[str, Any],
    *,
    branch: str | None = None,
    academic_year: int | None = None,
    cgpa: float | None = None,
    student_skills: list[str] | None = None,
    require_any_skill_match: bool = False,
    reference_date: date | None = None,
    filter_expired: bool = True,
) -> EligibilityEvaluation:
    """Evaluate whether a student satisfies branch, year, CGPA, skill, and deadline rules."""
    reasons: list[str] = []
    expired = is_deadline_expired(
        str(opportunity.get("deadline") or ""), reference_date=reference_date
    )
    if filter_expired and expired:
        reasons.append(f"Deadline {opportunity.get('deadline')} has passed.")
        return EligibilityEvaluation(eligible=False, expired=True, reasons=reasons, score_factor=0.0)

    criteria = parse_eligibility_criteria(str(opportunity.get("eligibility") or ""))
    eligible = True
    checks_passed = 0
    checks_total = 0

    if branch and not criteria.open_to_all_branches:
        checks_total += 1
        norm_branch = branch.strip().upper()
        if norm_branch in criteria.branches:
            checks_passed += 1
        else:
            eligible = False
            reasons.append(
                f"Requires branch in {', '.join(sorted(criteria.branches))} (got {norm_branch})."
            )

    if academic_year is not None and not criteria.open_to_all_years:
        checks_total += 1
        if academic_year in criteria.years:
            checks_passed += 1
        else:
            eligible = False
            reasons.append(
                f"Requires academic year in {sorted(criteria.years)} (got {academic_year})."
            )

    if cgpa is not None and criteria.min_cgpa is not None:
        checks_total += 1
        if cgpa >= criteria.min_cgpa:
            checks_passed += 1
        else:
            eligible = False
            reasons.append(
                f"Requires CGPA >= {criteria.min_cgpa:.1f} (got {cgpa:.2f})."
            )

    if require_any_skill_match and student_skills is not None:
        opp_skills = {
            s.lower()
            for s in normalize_skill_list(parse_skills_cell(opportunity.get("skills")))
        }
        stud_skills = {s.lower() for s in normalize_skill_list(student_skills)}
        if opp_skills and not (opp_skills & stud_skills):
            eligible = False
            reasons.append("No overlapping required skills.")

    if not eligible:
        return EligibilityEvaluation(
            eligible=False, expired=expired, reasons=reasons, score_factor=0.0
        )

    if checks_total > 0 and checks_passed == checks_total:
        return EligibilityEvaluation(
            eligible=True,
            expired=expired,
            reasons=["All specified eligibility criteria satisfied."],
            score_factor=1.0,
        )

    return EligibilityEvaluation(
        eligible=True,
        expired=expired,
        reasons=["Eligible (open or no conflicting constraints)."],
        score_factor=0.9 if (criteria.min_cgpa is not None and cgpa is None) else 1.0,
    )
