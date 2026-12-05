"""Personalized resume advisor for truthful, opportunity-specific improvements."""

from ai_engine.skill_ontology import normalize_skill_name


def advise_resume_for_opportunity(student_profile, opportunity):
    """Generate truthful, actionable resume suggestions for a selected opportunity."""
    student_profile = student_profile if isinstance(student_profile, dict) else {}
    opportunity = opportunity if isinstance(opportunity, dict) else {}

    student_skills = [
        normalize_skill_name(s)
        for s in (student_profile.get("skills") or [])
        if isinstance(s, str) and s.strip()
    ]
    student_lower = {s.lower(): s for s in student_skills}

    raw_req = opportunity.get("required_skills")
    if raw_req is None:
        raw_req = opportunity.get("skills")
    req_skills = [
        normalize_skill_name(s)
        for s in (raw_req or [])
        if isinstance(s, str) and s.strip()
    ]
    pref_skills = [
        normalize_skill_name(s)
        for s in (opportunity.get("preferred_skills") or [])
        if isinstance(s, str) and s.strip()
    ]

    relevant_existing_skills = [s for s in req_skills if s.lower() in student_lower]
    missing_required_skills = [s for s in req_skills if s.lower() not in student_lower]
    missing_preferred_skills = [s for s in pref_skills if s.lower() not in student_lower]

    evidence_obj = student_profile.get("resume_evidence") or {}
    evidence_by_skill = {
        entry["skill"].lower(): entry
        for entry in evidence_obj.get("skills", [])
        if isinstance(entry, dict) and entry.get("skill")
    }

    ambiguous_set = {s.lower() for s in (student_profile.get("ambiguous_skills") or [])}
    relevant_project_evidence = []
    declared_only_skills = []
    ambiguous_relevant_skills = []

    for skill in relevant_existing_skills:
        ev = evidence_by_skill.get(skill.lower())
        if not ev:
            if skill.lower() in ambiguous_set:
                ambiguous_relevant_skills.append(skill)
            else:
                declared_only_skills.append(skill)
            continue
        if ev["evidence_type"] in {"project", "experience"}:
            relevant_project_evidence.append(
                {
                    "skill": skill,
                    "evidence_type": ev["evidence_type"],
                    "snippets": ev.get("supporting_snippets", []),
                }
            )
        else:
            declared_only_skills.append(skill)

    # Use structured projects (title + descriptions) when available.
    emphasis_suggestions = []
    conditional_bullet_examples = []
    structured_projects = student_profile.get("structured_projects")
    if isinstance(structured_projects, list) and structured_projects:
        for proj in structured_projects:
            title = proj.get("title", "Project")
            desc_joined = " ".join(proj.get("descriptions", []))
            combined_lower = f"{title} {desc_joined}".lower()
            matched_in_proj = [s for s in relevant_existing_skills if s.lower() in combined_lower]
            if matched_in_proj:
                emphasis_suggestions.append(
                    f"Emphasize project '{title}' — highlight your hands-on work with {', '.join(matched_in_proj)}."
                )
                conditional_bullet_examples.append(
                    f"[{title}] Applied {', '.join(matched_in_proj)} to [describe specific task], achieving [insert verifiable outcome/metric if available]."
                )
    else:
        projects = student_profile.get("projects")
        if isinstance(projects, list) and projects:
            for proj in projects:
                matched_in_proj = [s for s in relevant_existing_skills if s.lower() in proj.lower()]
                if matched_in_proj:
                    emphasis_suggestions.append(
                        f"Emphasize project detail '{proj[:90]}' using {', '.join(matched_in_proj)}."
                    )

    experiences = student_profile.get("internships_and_work_experience")
    if isinstance(experiences, list) and experiences:
        for exp in experiences:
            matched_in_exp = [s for s in relevant_existing_skills if s.lower() in exp.lower()]
            if matched_in_exp:
                emphasis_suggestions.append(
                    f"Highlight experience '{exp[:90]}' for {', '.join(matched_in_exp)}."
                )

    truthful_improvements = []
    if declared_only_skills:
        truthful_improvements.append(
            f"Declared skills ({', '.join(declared_only_skills)}) appear only in your Skills section; "
            "if you used them in coursework or projects, add a concrete bullet describing what you built."
        )
    if emphasis_suggestions:
        truthful_improvements.append(
            "Where you can substantiate results from your existing projects, add concrete scope or measurable outcomes (e.g., dataset size, latency, or accuracy)."
        )
    if missing_preferred_skills:
        truthful_improvements.append(
            f"Learning preferred skills ({', '.join(missing_preferred_skills[:3])}) would strengthen this application."
        )

    opp_title = opportunity.get("title", "this role")
    suggested_projects = [
        f"Build a small {skill} prototype aligned with '{opp_title}' and document it clearly."
        for skill in (missing_required_skills[:2] or declared_only_skills[:2])
    ]

    missing_info_suggestions = []
    missing_profile_fields = student_profile.get("missing_information", [])
    if "projects" in missing_profile_fields:
        missing_info_suggestions.append("Add a Projects section detailing tools used and what you built.")
    if "education_details" in missing_profile_fields or "degree" in missing_profile_fields:
        missing_info_suggestions.append("Include your degree and institution in an Education section.")
    if opportunity.get("min_cgpa") is not None and "cgpa" in missing_profile_fields:
        missing_info_suggestions.append("Include your CGPA if comfortable, as this opportunity specifies a minimum CGPA.")

    return {
        "opportunity_id": opportunity.get("id", opportunity.get("opportunity_id")),
        "opportunity_title": opp_title,
        "relevant_existing_skills": relevant_existing_skills,
        "relevant_project_evidence": relevant_project_evidence,
        "emphasis_suggestions": emphasis_suggestions[:4],
        "conditional_bullet_examples": conditional_bullet_examples[:3],
        "missing_required_skills": missing_required_skills,
        "missing_preferred_skills": missing_preferred_skills,
        "unclear_or_unbacked_skills": declared_only_skills + ambiguous_relevant_skills,
        "ambiguous_skills": ambiguous_relevant_skills,
        "truthful_improvements": truthful_improvements,
        "suggested_projects_to_build": suggested_projects,
        "missing_information_suggestions": missing_info_suggestions,
        "note": (
            "Advisory suggestions only (not an official ATS score). "
            "Never fabricate numerical metrics, skills, certifications, or experience."
        ),
    }
