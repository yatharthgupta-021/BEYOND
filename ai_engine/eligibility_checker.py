"""Eligibility intelligence module for evaluating explicit mandatory requirements."""

import re


_DEGREE_NORMALIZATION = {
    "btech": "b.tech",
    "b.tech": "b.tech",
    "be": "b.e",
    "b.e": "b.e",
    "bsc": "b.sc",
    "b.sc": "b.sc",
    "bca": "bca",
    "mtech": "m.tech",
    "m.tech": "m.tech",
    "me": "m.e",
    "m.e": "m.e",
    "msc": "m.sc",
    "m.sc": "m.sc",
    "mca": "mca",
    "mba": "mba",
    "phd": "ph.d",
    "ph.d": "ph.d",
}


def _normalize_degree_tokens(value):
    """Extract normalized degree identifiers from a string or list."""
    if isinstance(value, (list, tuple, set)):
        raw_items = [str(v) for v in value]
    elif isinstance(value, str):
        raw_items = [value]
    else:
        return set()

    tokens = set()
    for item in raw_items:
        lowered = item.lower()
        for raw_key, norm in _DEGREE_NORMALIZATION.items():
            if re.search(rf"(?<![a-z0-9]){re.escape(raw_key)}(?![a-z0-9])", lowered):
                tokens.add(norm)
        if "bachelor" in lowered or "undergraduate" in lowered:
            tokens.update({"b.tech", "b.e", "b.sc", "bca", "bachelor"})
        if "master" in lowered or "postgraduate" in lowered:
            tokens.update({"m.tech", "m.e", "m.sc", "mca", "mba", "master"})
    return tokens


def _normalize_academic_year(value):
    """Normalize academic year expressions like '3rd year', '3', or 'final year'."""
    if value is None or value == "unknown":
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    mapping = {
        "1": "1st year",
        "1st": "1st year",
        "first": "1st year",
        "2": "2nd year",
        "2nd": "2nd year",
        "second": "2nd year",
        "3": "3rd year",
        "3rd": "3rd year",
        "third": "3rd year",
        "4": "4th year",
        "4th": "4th year",
        "fourth": "4th year",
        "final": "4th year",
    }
    for key, norm in mapping.items():
        if key in text:
            return norm
    return text


def check_eligibility(student_profile, opportunity):
    """Evaluate explicit mandatory eligibility criteria for an opportunity.

    Returns one of: 'eligible', 'not_eligible', or 'unknown'.
    Only reports 'eligible' when all supplied mandatory criteria can be evaluated
    and are satisfied. Never infers eligibility from skill scores or demographics.
    """
    student_profile = student_profile if isinstance(student_profile, dict) else {}
    opportunity = opportunity if isinstance(opportunity, dict) else {}

    criteria_checked = []
    criteria_satisfied = []
    unmet_requirements = []
    criteria_unevaluable = []
    missing_information = []

    acad = student_profile.get("academic_qualifications")
    if not isinstance(acad, dict):
        acad = {}

    # 1. Education requirement
    req_edu = opportunity.get("education_requirements", opportunity.get("education", opportunity.get("eligibility")))
    if req_edu:
        criteria_checked.append("education")
        student_edu_raw = (
            student_profile.get("education")
            or acad.get("degree")
            or student_profile.get("education_details")
        )
        if not student_edu_raw or student_edu_raw == "unknown":
            missing_information.append("student_education")
            criteria_unevaluable.append("education")
        else:
            req_tokens = _normalize_degree_tokens(req_edu)
            stu_tokens = _normalize_degree_tokens(student_edu_raw)
            if not req_tokens:
                missing_information.append("evaluable_education_criteria")
                criteria_unevaluable.append("education")
            elif req_tokens & stu_tokens:
                criteria_satisfied.append("education")
            else:
                unmet_requirements.append(f"Education requirement not met (required: {req_edu})")

    # 2. Academic year requirement
    req_year = opportunity.get("academic_year")
    if req_year:
        criteria_checked.append("academic_year")
        stu_year = _normalize_academic_year(
            student_profile.get("academic_year", acad.get("academic_year"))
        )
        if not stu_year:
            missing_information.append("student_academic_year")
            criteria_unevaluable.append("academic_year")
        else:
            allowed_years = (
                {_normalize_academic_year(y) for y in req_year}
                if isinstance(req_year, (list, tuple, set))
                else {_normalize_academic_year(req_year)}
            )
            if stu_year in allowed_years:
                criteria_satisfied.append("academic_year")
            else:
                unmet_requirements.append(f"Academic year requirement not met (required: {req_year})")

    # 3. Minimum CGPA requirement
    min_cgpa = opportunity.get("min_cgpa")
    if min_cgpa is not None:
        criteria_checked.append("min_cgpa")
        stu_cgpa = student_profile.get("cgpa", acad.get("cgpa"))
        if stu_cgpa in (None, "unknown"):
            missing_information.append("student_cgpa")
            criteria_unevaluable.append("min_cgpa")
        else:
            try:
                if float(stu_cgpa) >= float(min_cgpa):
                    criteria_satisfied.append("min_cgpa")
                else:
                    unmet_requirements.append(
                        f"Minimum CGPA {min_cgpa} not met (student CGPA: {stu_cgpa})"
                    )
            except (TypeError, ValueError):
                missing_information.append("valid_student_cgpa")
                criteria_unevaluable.append("min_cgpa")

    # 4. Minimum experience requirement
    min_exp = opportunity.get("min_experience", opportunity.get("experience_required"))
    if min_exp is not None:
        criteria_checked.append("min_experience")
        stu_exp = student_profile.get("experience_years")
        if stu_exp in (None, "unknown"):
            missing_information.append("student_experience_years")
            criteria_unevaluable.append("min_experience")
        else:
            try:
                if float(stu_exp) >= float(min_exp):
                    criteria_satisfied.append("min_experience")
                else:
                    unmet_requirements.append(
                        f"Minimum experience {min_exp} year(s) not met (student: {stu_exp})"
                    )
            except (TypeError, ValueError):
                missing_information.append("valid_student_experience")
                criteria_unevaluable.append("min_experience")

    # 5. Graduation year requirement
    req_grad_year = opportunity.get("graduation_year")
    if req_grad_year is not None:
        criteria_checked.append("graduation_year")
        stu_grad_year = student_profile.get("graduation_year", acad.get("graduation_year"))
        if stu_grad_year in (None, "unknown"):
            missing_information.append("student_graduation_year")
            criteria_unevaluable.append("graduation_year")
        else:
            try:
                allowed = (
                    {int(y) for y in req_grad_year}
                    if isinstance(req_grad_year, (list, tuple, set))
                    else {int(req_grad_year)}
                )
                if int(stu_grad_year) in allowed:
                    criteria_satisfied.append("graduation_year")
                else:
                    unmet_requirements.append(
                        f"Graduation year {stu_grad_year} does not match required {req_grad_year}"
                    )
            except (TypeError, ValueError):
                missing_information.append("valid_student_graduation_year")
                criteria_unevaluable.append("graduation_year")

    # 6. Other documented mandatory criteria
    other_criteria = opportunity.get("other_mandatory_criteria")
    if isinstance(other_criteria, list) and other_criteria:
        for item in other_criteria:
            criteria_checked.append(str(item))
            criteria_unevaluable.append(str(item))
            missing_information.append(f"unverified_criterion:{item}")

    if not criteria_checked:
        status = "unknown"
        missing_information.append("no_mandatory_criteria_specified")
    elif unmet_requirements:
        status = "not_eligible"
    elif missing_information:
        status = "unknown"
    else:
        status = "eligible"

    return {
        "status": status,
        "criteria_checked": criteria_checked,
        "criteria_satisfied": criteria_satisfied,
        "unmet_requirements": unmet_requirements,
        "criteria_unevaluable": criteria_unevaluable,
        "missing_information": missing_information,
        "note": "Eligibility is evaluated strictly from explicit criteria and never inferred from skill scores.",
    }


def summarize_eligibility(recommendations):
    """Count eligible, not_eligible, and unknown recommendations."""
    summary = {"eligible": 0, "not_eligible": 0, "unknown": 0}
    for rec in (recommendations or []):
        status = (rec.get("eligibility") or {}).get("status", "unknown")
        if status in summary:
            summary[status] += 1
        else:
            summary["unknown"] += 1
    return summary
