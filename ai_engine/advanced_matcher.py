"""Advanced multi-signal opportunity matcher with normalized relevance scoring."""

from ai_engine.explanations import generate_explanation
from ai_engine.semantic_matcher import (
    build_corpus_idf,
    compute_interest_alignment,
    match_skills_with_ontology,
)

DEFAULT_RELEVANCE_WEIGHTS = {
    "required_skill_coverage": 0.45,
    "preferred_skill_coverage": 0.15,
    "interest_alignment": 0.15,
    "resume_evidence": 0.10,
    "experience_alignment": 0.10,
    "location_work_preference": 0.05,
}

INTERNSHIP_TYPES = frozenset({"internship", "research internship", "research_internship"})
JOB_TYPES = frozenset({"full-time job", "full_time_job", "part-time job", "part_time_job", "job", "full-time", "part-time"})


def _get_required_skills(opportunity):
    """Extract required skills from 'required_skills' or fallback 'skills' field."""
    raw = opportunity.get("required_skills")
    if raw is None:
        raw = opportunity.get("skills")
    if not isinstance(raw, (list, tuple, set)):
        return []
    return [str(s).strip() for s in raw if isinstance(s, str) and s.strip()]


def _get_preferred_skills(opportunity):
    """Extract optional preferred skills list."""
    raw = opportunity.get("preferred_skills")
    if not isinstance(raw, (list, tuple, set)):
        return []
    return [str(s).strip() for s in raw if isinstance(s, str) and s.strip()]


def _compute_evidence_signal(matched_skills, resume_evidence):
    """Compute average resume evidence score across matched skills, or None if unavailable."""
    if not matched_skills or not isinstance(resume_evidence, dict):
        return None
    skill_entries = resume_evidence.get("skills")
    if not isinstance(skill_entries, list) or not skill_entries:
        return None

    score_map = {
        entry["skill"].lower(): entry.get("evidence_score", 0.0)
        for entry in skill_entries
        if isinstance(entry, dict) and entry.get("skill")
    }
    if not score_map:
        return None

    matched_scores = [score_map.get(s.lower(), 0.25) for s in matched_skills]
    return round(sum(matched_scores) / len(matched_scores), 4)


def _compute_experience_alignment(student_profile, opportunity):
    """Compute experience alignment in [0.0, 1.0], or None if info is unavailable."""
    min_exp = opportunity.get("min_experience", opportunity.get("experience_required"))
    student_exp = student_profile.get("experience_years")

    if min_exp is None or student_exp in (None, "unknown"):
        return None

    try:
        req_years = float(min_exp)
        stu_years = float(student_exp)
    except (TypeError, ValueError):
        return None

    if req_years <= 0:
        return 1.0
    if stu_years >= req_years:
        return 1.0
    return round(max(0.0, stu_years / req_years), 4)


def _compute_location_work_alignment(student_profile, opportunity):
    """Compute location & work-mode alignment in [0.0, 1.0], or None if unavailable."""
    pref_mode = student_profile.get("preferred_work_mode")
    pref_locs = student_profile.get("preferred_locations")
    opp_mode = opportunity.get("work_mode")
    opp_loc = opportunity.get("location")

    checks = []
    if pref_mode and pref_mode != "unknown" and opp_mode:
        checks.append(1.0 if str(pref_mode).strip().lower() == str(opp_mode).strip().lower() else 0.0)

    if pref_locs and pref_locs != "unknown" and opp_loc:
        if isinstance(pref_locs, str):
            pref_list = [pref_locs]
        elif isinstance(pref_locs, (list, tuple, set)):
            pref_list = list(pref_locs)
        else:
            pref_list = []

        if pref_list:
            opp_loc_lower = str(opp_loc).strip().lower()
            loc_match = any(str(loc).strip().lower() in opp_loc_lower or opp_loc_lower in str(loc).strip().lower() for loc in pref_list if str(loc).strip())
            checks.append(1.0 if loc_match else 0.0)

    if not checks:
        return None
    return round(sum(checks) / len(checks), 4)


def get_advanced_recommendations(
    student_profile,
    opportunities,
    weights=None,
    resume_evidence=None,
    corpus_idf=None,
):
    """Rank opportunities with both classic match_score and normalized relevance_score.

    Preserves all fields of the basic recommendation dictionary while adding
    optional metadata, structured score breakdowns, and semantic match details.
    """
    if not isinstance(opportunities, list) or not opportunities:
        return []

    student_profile = student_profile if isinstance(student_profile, dict) else {}
    if resume_evidence is None:
        resume_evidence = student_profile.get("resume_evidence")
    student_skills = [
        str(s).strip()
        for s in (student_profile.get("skills") or [])
        if isinstance(s, str) and str(s).strip()
    ]
    student_interests = student_profile.get("interests")
    if student_interests == "unknown":
        student_interests = []

    active_weights = dict(DEFAULT_RELEVANCE_WEIGHTS)
    if isinstance(weights, dict):
        active_weights.update(weights)

    if corpus_idf is None:
        docs = [
            f"{opp.get('domain', '')} {opp.get('title', '')} {opp.get('description', '')}"
            for opp in opportunities
            if isinstance(opp, dict)
        ]
        corpus_idf = build_corpus_idf(docs)

    results = []

    for opp in opportunities:
        if not isinstance(opp, dict):
            continue

        req_skills = _get_required_skills(opp)
        pref_skills = _get_preferred_skills(opp)

        req_match = match_skills_with_ontology(student_skills, req_skills)
        matched_skills = req_match["matched_skills"]
        missing_skills = req_match["missing_skills"]
        total_unique_req = len(matched_skills) + len(missing_skills)

        # Preserve exact basic match_score calculation over deduplicated requirements.
        if total_unique_req == 0:
            match_score = 0
        else:
            match_score = round((len(matched_skills) / total_unique_req) * 100)

        # Preferred skill coverage (only evaluated if opportunity lists preferred skills).
        pref_match = match_skills_with_ontology(student_skills, pref_skills) if pref_skills else None
        total_unique_pref = (
            len(pref_match["matched_skills"]) + len(pref_match["missing_skills"])
            if pref_match
            else 0
        )
        pref_coverage = (
            round(len(pref_match["matched_skills"]) / total_unique_pref, 4)
            if total_unique_pref > 0 and pref_match
            else None
        )

        req_coverage = round(len(matched_skills) / total_unique_req, 4) if total_unique_req > 0 else None
        interest_score = compute_interest_alignment(
            student_interests,
            student_skills,
            opp,
            corpus_idf=corpus_idf,
        )
        evidence_score = _compute_evidence_signal(matched_skills, resume_evidence)
        exp_score = _compute_experience_alignment(student_profile, opp)
        loc_score = _compute_location_work_alignment(student_profile, opp)

        component_scores = {
            "required_skill_coverage": req_coverage,
            "preferred_skill_coverage": pref_coverage,
            "interest_alignment": interest_score,
            "resume_evidence": evidence_score,
            "experience_alignment": exp_score,
            "location_work_preference": loc_score,
        }

        # Normalize weights across only available signals so missing optional fields
        # never penalize the student.
        available_weight_sum = sum(
            active_weights[k]
            for k, val in component_scores.items()
            if val is not None and active_weights.get(k, 0) > 0
        )

        normalized_weights = {}
        weighted_sum = 0.0
        for key, val in component_scores.items():
            if val is not None and available_weight_sum > 0:
                norm_w = active_weights[key] / available_weight_sum
                normalized_weights[key] = round(norm_w, 4)
                weighted_sum += val * norm_w
            else:
                normalized_weights[key] = 0.0

        relevance_score = round(weighted_sum * 100) if available_weight_sum > 0 else 0

        # Small contextual nudge (up to +3 pts) when ontology-related skills exist
        # for missing requirements, without altering match_score.
        related_count = len(req_match["related_skill_suggestions"])
        if related_count > 0 and relevance_score < 100 and req_skills:
            relevance_score = min(100, relevance_score + min(3, related_count))

        explanation = generate_explanation(matched_skills, missing_skills, match_score)

        active_factors = [
            f"{k.replace('_', ' ')} ({round(v * 100)}%)"
            for k, v in component_scores.items()
            if v is not None
        ]
        ranking_explanation = (
            f"Relevance score {relevance_score}/100 computed over available signals: "
            + (", ".join(active_factors) if active_factors else "no evaluable skill signals")
            + "."
        )

        results.append(
            {
                "opportunity_id": opp.get("id", opp.get("opportunity_id")),
                "title": opp.get("title", ""),
                "type": opp.get("type", ""),
                "company": opp.get("company", opp.get("organisation", opp.get("organization", ""))),
                "domain": opp.get("domain", ""),
                "location": opp.get("location", ""),
                "work_mode": opp.get("work_mode", ""),
                "salary_or_stipend": opp.get("salary", opp.get("stipend", "")),
                "application_url": opp.get("application_url", ""),
                "source": opp.get("source", ""),
                "verification_info": opp.get("verification_info", opp.get("verified", "")),
                "match_score": match_score,
                "relevance_score": relevance_score,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "preferred_matched_skills": pref_match["matched_skills"] if pref_match else [],
                "preferred_missing_skills": pref_match["missing_skills"] if pref_match else [],
                "exact_matches": req_match["exact_matches"],
                "alias_matches": req_match["alias_matches"],
                "related_skill_suggestions": req_match["related_skill_suggestions"],
                "score_breakdown": {
                    "components": component_scores,
                    "normalized_weights": normalized_weights,
                    "matching_method": req_match["matching_method"],
                },
                "explanation": explanation,
                "ranking_explanation": ranking_explanation,
                "deadline": opp.get("deadline", ""),
            }
        )

    results.sort(
        key=lambda item: (item["relevance_score"], item["match_score"]),
        reverse=True,
    )
    return results


def filter_recommendations_by_type(recommendations, category=None, top_k=None):
    """Filter recommendations into 'internships', 'jobs', 'other', or custom type."""
    if not isinstance(recommendations, list):
        return []

    if category:
        cat_lower = category.strip().lower()
        if cat_lower == "internships":
            filtered = [r for r in recommendations if str(r.get("type", "")).strip().lower() in INTERNSHIP_TYPES]
        elif cat_lower == "jobs":
            filtered = [r for r in recommendations if str(r.get("type", "")).strip().lower() in JOB_TYPES]
        elif cat_lower == "other":
            filtered = [
                r
                for r in recommendations
                if str(r.get("type", "")).strip().lower() not in (INTERNSHIP_TYPES | JOB_TYPES)
            ]
        else:
            filtered = [r for r in recommendations if str(r.get("type", "")).strip().lower() == cat_lower]
    else:
        filtered = list(recommendations)

    if isinstance(top_k, int) and top_k > 0:
        return filtered[:top_k]
    return filtered


_GROUP_PRIORITY = {
    "ready_to_apply": 0,
    "prepare_and_apply": 1,
    "growth_opportunities": 2,
    "eligibility_unknown": 3,
    "deadline_unknown": 4,
    "currently_ineligible": 5,
    "expired": 6,
}


def classify_recommendation_group(rec):
    """Classify a recommendation into an actionable decision group with reason."""
    elig = rec.get("eligibility") or {}
    dl = rec.get("deadline_status") or {}
    elig_status = elig.get("status", "unknown")
    dl_status = dl.get("status", "missing")
    is_expired = bool(dl.get("is_expired"))
    match_score = rec.get("match_score", 0)

    if is_expired:
        return (
            "expired",
            "Do not apply; review skill gaps for future openings.",
            f"Deadline passed on {dl.get('deadline', 'an earlier date')}.",
            False,
        )
    if elig_status == "not_eligible":
        unmet = "; ".join(elig.get("unmet_requirements") or ["mandatory criteria not met"])
        return (
            "currently_ineligible",
            "Skip for now; focus on eligible opportunities.",
            f"Fails documented mandatory requirement(s): {unmet}.",
            False,
        )
    if dl_status in {"missing", "invalid"}:
        return (
            "deadline_unknown",
            "Verify the official application deadline before planning preparation.",
            "Application deadline is missing or could not be parsed.",
            True,
        )
    if elig_status == "unknown":
        missing = ", ".join(elig.get("missing_information") or ["eligibility details"])
        return (
            "eligibility_unknown",
            "Confirm missing eligibility details before applying.",
            f"Mandatory eligibility could not be fully verified ({missing}).",
            True,
        )
    if match_score >= 70:
        return (
            "ready_to_apply",
            "Prepare application materials and apply before the deadline.",
            f"All checked eligibility criteria are satisfied, deadline is active, and required skill coverage is {match_score}%.",
            True,
        )
    if match_score >= 40:
        return (
            "prepare_and_apply",
            "Bridge key missing skills before the deadline, then apply.",
            f"Eligible with active deadline and {match_score}% required skill coverage.",
            True,
        )
    return (
        "growth_opportunities",
        "Treat as a longer-term skill-building target.",
        f"Eligible with active deadline, but required skill coverage is currently {match_score}%.",
        True,
    )


def generate_advanced_explanation(rec, resume_evidence=None):
    """Generate a concise, context-aware explanation covering skills, eligibility, deadline, and action."""
    matched = rec.get("matched_skills") or []
    missing_req = rec.get("missing_skills") or []
    missing_pref = rec.get("preferred_missing_skills") or []
    elig = rec.get("eligibility") or {}
    dl = rec.get("deadline_status") or {}
    elig_status = elig.get("status", "unknown")

    parts = []
    if matched:
        parts.append(
            f"Technical alignment: matches {rec.get('match_score', 0)}% of required skills "
            f"({', '.join(matched)})."
        )
    else:
        parts.append("Technical alignment: 0% of listed required skills currently matched.")

    if missing_req:
        parts.append(f"Missing required: {', '.join(missing_req)}.")
    if missing_pref:
        parts.append(f"Missing preferred: {', '.join(missing_pref)}.")

    # Mention backed resume evidence if available.
    if isinstance(resume_evidence, dict) and matched:
        backed = [
            e["skill"]
            for e in resume_evidence.get("skills", [])
            if e.get("skill") in matched and e.get("evidence_type") in {"experience", "project"}
        ]
        if backed:
            parts.append(f"Project/experience evidence found for {', '.join(backed[:4])}.")

    if elig_status == "not_eligible":
        unmet = "; ".join(elig.get("unmet_requirements") or ["mandatory criteria"])
        parts.append(f"Eligibility conflict: not eligible ({unmet}).")
    elif elig_status == "unknown":
        missing_info = ", ".join(elig.get("missing_information") or ["unverified criteria"])
        parts.append(f"Eligibility uncertain (missing: {missing_info}).")
    else:
        parts.append("Eligibility: checked mandatory criteria satisfied.")

    if dl.get("is_expired"):
        parts.append(f"Deadline status: expired ({dl.get('deadline', '')}).")
    elif dl.get("status") == "valid":
        parts.append(f"Deadline: {dl.get('deadline')} ({dl.get('days_remaining')} days left).")
    else:
        parts.append("Deadline: missing or unverified.")

    if rec.get("recommended_action"):
        parts.append(f"Next action: {rec['recommended_action']}")

    return " ".join(parts)


def group_and_prioritize_recommendations(recommendations, resume_evidence=None):
    """Attach decision groups, advanced explanations, and build active + grouped views."""
    groups = {
        "ready_to_apply": [],
        "prepare_and_apply": [],
        "growth_opportunities": [],
        "eligibility_unknown": [],
        "deadline_unknown": [],
        "currently_ineligible": [],
        "expired": [],
    }

    for rec in recommendations:
        group_name, action, reason, actionable = classify_recommendation_group(rec)
        rec["recommendation_group"] = group_name
        rec["recommended_action"] = action
        rec["group_reason"] = reason
        rec["actionable"] = actionable
        rec["advanced_explanation"] = generate_advanced_explanation(rec, resume_evidence=resume_evidence)
        groups[group_name].append(rec)

    active = [
        rec
        for rec in recommendations
        if rec["recommendation_group"] not in {"expired", "currently_ineligible"}
    ]
    active.sort(
        key=lambda r: (
            _GROUP_PRIORITY.get(r["recommendation_group"], 99),
            -r.get("relevance_score", 0),
            -r.get("match_score", 0),
        )
    )

    return {
        "groups": groups,
        "active_recommendations": active,
    }
