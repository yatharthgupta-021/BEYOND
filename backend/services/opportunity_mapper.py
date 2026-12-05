"""Structured opportunity mapping between backend CSV records and AI Engine 2.1."""

from __future__ import annotations

from typing import Any

from backend.repositories.csv_repository import parse_skills_cell

_OPTIONAL_STRING_FIELDS = (
    "company",
    "organisation",
    "domain",
    "education",
    "education_requirements",
    "location",
    "work_mode",
    "salary",
    "stipend",
    "application_url",
    "source",
)


def _parse_optional_float(raw: Any) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    text = str(raw).strip()
    if not text or text.lower() in {"unknown", "none", "null", "na", "n/a"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _parse_optional_int_or_list(raw: Any) -> int | list[int] | None:
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, list):
        parsed = [_parse_optional_int_or_list(x) for x in raw]
        ints = [x for x in parsed if isinstance(x, int)]
        return ints or None
    text = str(raw).strip()
    if not text or text.lower() in {"unknown", "none", "null", "na", "n/a"}:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def map_opportunity_for_ai(opp: dict[str, Any]) -> dict[str, Any]:
    """Map a CSV repository record into an AI Engine 2.1 opportunity dictionary.

    Preserves all available fields without fabricating missing eligibility or
    compensation metadata, and clearly labels synthetic demonstration listings.
    """
    opp_id = opp.get("id", opp.get("opportunity_id"))
    raw_skills = opp.get("required_skills")
    if raw_skills is None:
        raw_skills = opp.get("skills")
    skills = parse_skills_cell(raw_skills)

    mapped: dict[str, Any] = {
        "id": opp_id,
        "opportunity_id": opp_id,
        "title": str(opp.get("title") or "").strip(),
        "type": str(opp.get("type") or "Opportunity").strip(),
        "description": str(opp.get("description") or "").strip(),
        "skills": list(skills),
        "required_skills": list(skills),
        "eligibility": str(opp.get("eligibility") or "").strip(),
        "deadline": str(opp.get("deadline") or "").strip(),
    }

    if "preferred_skills" in opp and opp["preferred_skills"] is not None:
        pref = parse_skills_cell(opp["preferred_skills"])
        if pref:
            mapped["preferred_skills"] = pref

    for field_name in _OPTIONAL_STRING_FIELDS:
        val = opp.get(field_name)
        if val is not None and str(val).strip():
            mapped[field_name] = str(val).strip()

    # Label synthetic demonstration listings from the local CSV catalogue
    if "source" not in mapped:
        mapped["source"] = "synthetic_demo_csv"
    mapped["is_synthetic"] = "synthetic" in mapped["source"].lower() or mapped["source"] == "synthetic_demo_csv"

    # Preserve structured numeric/list eligibility fields only when explicitly present
    if opp.get("academic_year") is not None and str(opp.get("academic_year")).strip():
        raw_year = opp["academic_year"]
        if isinstance(raw_year, (list, tuple)):
            mapped["academic_year"] = [str(y).strip() for y in raw_year if str(y).strip()]
        else:
            text_year = str(raw_year).strip()
            if ";" in text_year or "|" in text_year or "," in text_year:
                mapped["academic_year"] = parse_skills_cell(text_year)
            else:
                mapped["academic_year"] = text_year

    min_cgpa = _parse_optional_float(opp.get("min_cgpa"))
    if min_cgpa is not None:
        mapped["min_cgpa"] = min_cgpa

    min_exp = _parse_optional_float(opp.get("min_experience", opp.get("experience_required")))
    if min_exp is not None:
        mapped["min_experience"] = min_exp

    grad_year = _parse_optional_int_or_list(opp.get("graduation_year"))
    if grad_year is not None:
        mapped["graduation_year"] = grad_year

    other_criteria = opp.get("other_mandatory_criteria")
    if isinstance(other_criteria, list) and other_criteria:
        mapped["other_mandatory_criteria"] = [str(c).strip() for c in other_criteria if str(c).strip()]

    return mapped


def map_opportunities_for_ai(opportunities: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map a list of repository opportunity records for AI Engine 2.1."""
    return [map_opportunity_for_ai(opp) for opp in opportunities if isinstance(opp, dict)]
