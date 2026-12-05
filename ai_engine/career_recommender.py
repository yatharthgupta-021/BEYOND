"""Career path discovery engine with domain- and role-specific opportunity mapping."""

from functools import lru_cache
import json
from pathlib import Path

from ai_engine.deadline_analyzer import analyze_deadline
from ai_engine.eligibility_checker import check_eligibility
from ai_engine.skill_ontology import normalize_skill_name

CAREERS_FILE = Path(__file__).resolve().parent / "knowledge" / "careers.json"

_RELATED_DOMAINS = {
    "Data Science": {"Machine Learning", "Data Analytics", "Artificial Intelligence", "Research"},
    "Data Analytics": {"Data Science", "Business Analytics"},
    "Machine Learning": {"Artificial Intelligence", "Data Science"},
    "Artificial Intelligence": {"Machine Learning", "Data Science", "Research"},
    "Full-Stack Development": {"Frontend Development", "Backend Development", "Web Development"},
    "Frontend Development": {"Full-Stack Development", "UI/UX"},
    "Backend Development": {"Full-Stack Development", "Software Engineering", "Cloud Computing"},
    "Software Engineering": {"Backend Development", "Full-Stack Development", "DevOps"},
    "DevOps": {"Cloud Computing", "Software Engineering"},
    "Cloud Computing": {"DevOps", "Backend Development"},
    "Cybersecurity": {"Software Engineering", "Cloud Computing"},
    "Business Analytics": {"Data Analytics"},
    "UI/UX": {"Frontend Development"},
    "Research": {"Artificial Intelligence", "Machine Learning", "Data Science"},
}


@lru_cache(maxsize=1)
def load_career_profiles():
    """Load curated career profiles once per process."""
    with CAREERS_FILE.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("careers", [])


def _score_opportunity_for_career(opp, role, domain, core_lower, optional_lower):
    """Compute career-specific relevance for an opportunity; returns 0.0 if unrelated."""
    opp_domain = str(opp.get("domain") or "").strip()
    opp_title = str(opp.get("title") or "").strip().lower()

    opp_req = {
        normalize_skill_name(s).lower()
        for s in (opp.get("required_skills") or opp.get("skills") or [])
        if isinstance(s, str) and s.strip()
    }
    opp_pref = {
        normalize_skill_name(s).lower()
        for s in (opp.get("preferred_skills") or [])
        if isinstance(s, str) and s.strip()
    }
    all_opp_skills = opp_req | opp_pref

    core_hits = len(all_opp_skills & core_lower)
    opt_hits = len(all_opp_skills & optional_lower)

    exact_domain = bool(opp_domain and opp_domain.lower() == domain.lower())
    related_domain = bool(
        opp_domain and opp_domain.lower() in {d.lower() for d in _RELATED_DOMAINS.get(domain, set())}
    )

    # Check meaningful role title tokens (excluding generic words like 'developer'/'engineer').
    role_tokens = [
        tok for tok in role.lower().split()
        if tok not in {"developer", "engineer", "analyst", "assistant", "designer"}
    ]
    title_match = any(tok in opp_title for tok in role_tokens) or (role.lower() in opp_title)

    # Require genuine career relevance rather than a single generic skill like Python or SQL.
    if not (core_hits >= 2 or ((exact_domain or title_match) and core_hits >= 1)):
        return 0.0

    score = (
        (0.45 * (core_hits / max(1, len(core_lower))))
        + (0.15 * (opt_hits / max(1, len(optional_lower))))
        + (0.25 if exact_domain else (0.12 if related_domain else 0.0))
        + (0.15 if title_match else 0.0)
    )
    return round(score, 4)


def recommend_career_paths(
    student_skills,
    opportunities=None,
    student_profile=None,
    current_date=None,
    top_k=5,
):
    """Evaluate student core skill coverage across career roles and map relevant opportunities."""
    seen = set()
    for raw in (student_skills or []):
        if isinstance(raw, str) and raw.strip():
            seen.add(normalize_skill_name(raw).lower())

    profile_for_elig = student_profile if isinstance(student_profile, dict) else {"skills": list(seen)}
    careers = load_career_profiles()
    results = []

    for career in careers:
        role = career["role"]
        domain = career.get("domain", "")
        core = career.get("core_skills", [])
        optional = career.get("optional_skills", [])

        matched_core = [s for s in core if s.lower() in seen]
        missing_core = [s for s in core if s.lower() not in seen]
        transferable = [s for s in optional if s.lower() in seen]

        alignment = round((len(matched_core) / len(core)) * 100) if core else 0

        core_lower = {s.lower() for s in core}
        optional_lower = {s.lower() for s in optional}

        actionable_candidates = []
        longer_term_candidates = []

        for opp in (opportunities or []):
            if not isinstance(opp, dict):
                continue
            career_rel = _score_opportunity_for_career(opp, role, domain, core_lower, optional_lower)
            if career_rel <= 0.0:
                continue

            dl = analyze_deadline(opp.get("deadline"), current_date=current_date)
            if dl["is_expired"]:
                continue

            elig = check_eligibility(profile_for_elig, opp)
            opp_req = {
                normalize_skill_name(s).lower()
                for s in (opp.get("required_skills") or opp.get("skills") or [])
                if isinstance(s, str) and s.strip()
            }
            student_cov = round((len(opp_req & seen) / len(opp_req)) * 100) if opp_req else 0

            entry = {
                "opportunity_id": opp.get("id", opp.get("opportunity_id")),
                "title": opp.get("title", ""),
                "type": opp.get("type", ""),
                "domain": opp.get("domain", ""),
                "career_relevance": career_rel,
                "student_skill_coverage": student_cov,
                "eligibility_status": elig["status"],
            }

            if elig["status"] == "not_eligible" or student_cov < 40:
                entry["label"] = (
                    "longer_term_ineligible_now"
                    if elig["status"] == "not_eligible"
                    else "longer_term_skill_building"
                )
                longer_term_candidates.append(entry)
            else:
                actionable_candidates.append(entry)

        actionable_candidates.sort(
            key=lambda x: (x["career_relevance"], x["student_skill_coverage"]),
            reverse=True,
        )
        longer_term_candidates.sort(
            key=lambda x: (x["career_relevance"], x["student_skill_coverage"]),
            reverse=True,
        )

        if matched_core and missing_core:
            explanation = (
                f"Core skill coverage is {alignment}% for {role} "
                f"({', '.join(matched_core)}). Core skills to develop next: {', '.join(missing_core[:3])}."
            )
        elif matched_core:
            explanation = f"Core skill coverage is 100% ({', '.join(matched_core)}) for {role}."
        else:
            explanation = f"Core skill coverage is 0% for {role}; start with {missing_core[0] if missing_core else 'foundational skills'}."

        results.append(
            {
                "role_name": role,
                "domain": domain,
                "alignment_type": "core_skill_coverage",
                "current_skill_alignment": alignment,
                "matched_core_skills": matched_core,
                "missing_core_skills": missing_core,
                "transferable_skills": transferable,
                "relevant_opportunities": actionable_candidates[:3],
                "longer_term_opportunities": longer_term_candidates[:2],
                "recommended_next_steps": career.get("next_steps", []),
                "explanation": explanation,
                "disclaimer": (
                    "Core skill coverage estimate based on listed skills only — "
                    "not a professional qualification or prediction of career success."
                ),
            }
        )

    results.sort(
        key=lambda item: (item["current_skill_alignment"], len(item["transferable_skills"])),
        reverse=True,
    )
    return results[:top_k] if isinstance(top_k, int) and top_k > 0 else results
