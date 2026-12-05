"""Present Fit vs Future Fit simulation module."""

from ai_engine.deadline_analyzer import analyze_deadline
from ai_engine.skill_ontology import (
    get_learning_hours,
    get_skill_prerequisites,
    normalize_skill_name,
)

DEFAULT_FUTURE_FIT_CONFIG = {
    "apply_now_coverage_threshold": 75,
    "prepare_coverage_threshold": 40,
    "daily_learning_hours": 2.0,
    "tight_buffer_ratio": 1.0,
}


def _collect_prerequisites_and_effort(target_skills, possessed_lower):
    """Gather missing prerequisites and total estimated learning hours."""
    visited = set()
    missing_prereqs = []
    total_hours = 0

    def _visit(skill, is_prereq=False):
        nonlocal total_hours
        norm = normalize_skill_name(skill)
        low = norm.lower()
        if low in possessed_lower or low in visited:
            return
        visited.add(low)
        for prereq in get_skill_prerequisites(norm):
            _visit(prereq, is_prereq=True)
        if is_prereq and norm not in missing_prereqs:
            missing_prereqs.append(norm)
        total_hours += get_learning_hours(norm)

    for skill in target_skills:
        _visit(skill, is_prereq=False)

    return missing_prereqs, total_hours


def evaluate_future_fit(
    student_skills,
    opportunity,
    simulated_skills=None,
    current_date=None,
    config=None,
):
    """Evaluate Present Fit vs Future Fit for a single opportunity."""
    cfg = dict(DEFAULT_FUTURE_FIT_CONFIG)
    if isinstance(config, dict):
        cfg.update(config)

    possessed = [
        normalize_skill_name(s)
        for s in (student_skills or [])
        if isinstance(s, str) and s.strip()
    ]
    possessed_lower = {s.lower() for s in possessed}

    raw_req = opportunity.get("required_skills")
    if raw_req is None:
        raw_req = opportunity.get("skills")
    required_skills = []
    seen_req = set()
    for s in (raw_req or []):
        if isinstance(s, str) and s.strip():
            norm = normalize_skill_name(s)
            if norm.lower() not in seen_req:
                seen_req.add(norm.lower())
                required_skills.append(norm)

    matched_now = [s for s in required_skills if s.lower() in possessed_lower]
    missing_now = [s for s in required_skills if s.lower() not in possessed_lower]

    current_coverage = (
        round((len(matched_now) / len(required_skills)) * 100)
        if required_skills
        else 0
    )

    # Allow arbitrary hypothetical additional skills; default to missing skills.
    if simulated_skills is not None:
        hypothetical_skills = [
            normalize_skill_name(s)
            for s in simulated_skills
            if isinstance(s, str) and s.strip() and normalize_skill_name(s).lower() not in possessed_lower
        ]
    else:
        hypothetical_skills = list(missing_now)

    future_skill_set = possessed_lower | {s.lower() for s in hypothetical_skills}
    matched_future = [s for s in required_skills if s.lower() in future_skill_set]
    potential_coverage = (
        round((len(matched_future) / len(required_skills)) * 100)
        if required_skills
        else 0
    )

    skills_to_learn = [s for s in hypothetical_skills if s.lower() in {m.lower() for m in missing_now}]
    if not skills_to_learn and hypothetical_skills:
        skills_to_learn = hypothetical_skills

    prereqs, est_hours = _collect_prerequisites_and_effort(skills_to_learn, possessed_lower)
    deadline_info = analyze_deadline(
        opportunity.get("deadline"),
        current_date=current_date,
        estimated_learning_hours=est_hours,
        daily_learning_hours=cfg["daily_learning_hours"],
    )

    # Determine preparation feasibility and realistic preparation status.
    if not required_skills:
        feasibility = "unknown"
        prep_status = "Insufficient information"
        next_action = "Review the full opportunity description because required skills are not listed."
    elif deadline_info["is_expired"]:
        feasibility = "expired"
        prep_status = "Deadline passed"
        next_action = "Deadline has passed; use this skill gap only to prepare for similar future openings."
    elif current_coverage >= cfg["apply_now_coverage_threshold"]:
        feasibility = "feasible"
        prep_status = "Apply now"
        next_action = (
            f"Apply now with {current_coverage}% skill coverage"
            + (f" and review {', '.join(missing_now)} if time permits." if missing_now else ".")
        )
    elif deadline_info["status"] in {"missing", "invalid"}:
        feasibility = "unknown_deadline"
        if current_coverage >= cfg["prepare_coverage_threshold"]:
            prep_status = "Prepare and apply"
            next_action = f"Focus on learning {', '.join(skills_to_learn[:3])} (~{est_hours}h estimated) and verify the application deadline."
        else:
            prep_status = "Longer-term opportunity"
            next_action = f"Build foundational skills ({', '.join(skills_to_learn[:3])}) over time (~{est_hours}h estimated)."
    else:
        avail_hours = deadline_info["preparation_time_available_hours"] or 0.0
        if est_hours <= avail_hours * 0.8:
            feasibility = "feasible"
            prep_status = "Prepare and apply"
            next_action = f"Learn {', '.join(skills_to_learn[:3])} (~{est_hours}h) within your {avail_hours}h window before applying."
        elif est_hours <= avail_hours * cfg["tight_buffer_ratio"]:
            feasibility = "tight"
            prep_status = "Prepare and apply"
            next_action = f"Schedule focused study for {', '.join(skills_to_learn[:3])} (~{est_hours}h) to finish before the deadline."
        else:
            feasibility = "unlikely_before_deadline"
            prep_status = "Longer-term opportunity"
            next_action = f"Estimated effort (~{est_hours}h) exceeds the {avail_hours}h remaining; target a later cycle."

    return {
        "opportunity_id": opportunity.get("id", opportunity.get("opportunity_id")),
        "title": opportunity.get("title", ""),
        "possessed_matched_skills": matched_now,
        "hypothetical_future_skills": skills_to_learn,
        "missing_skills": missing_now,
        "current_required_coverage": current_coverage,
        "potential_skill_coverage": potential_coverage,
        "estimated_learning_hours": est_hours,
        "prerequisite_skills": prereqs,
        "available_preparation_days": deadline_info["days_remaining"],
        "available_preparation_hours": deadline_info["preparation_time_available_hours"],
        "preparation_feasibility": feasibility,
        "preparation_status": prep_status,
        "recommended_next_action": next_action,
        "note": "Skill simulation estimates coverage only and does not guarantee eligibility or selection.",
    }


def analyze_future_fit_batch(
    student_skills,
    opportunities,
    simulated_skills=None,
    current_date=None,
    config=None,
    top_k=10,
):
    """Evaluate Present Fit vs Future Fit for a bounded top-k slice of opportunities."""
    results = []
    for opp in (opportunities or [])[:top_k]:
        if isinstance(opp, dict):
            results.append(
                evaluate_future_fit(
                    student_skills,
                    opp,
                    simulated_skills=simulated_skills,
                    current_date=current_date,
                    config=config,
                )
            )
    return results
