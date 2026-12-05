"""Opportunity Unlock Engine: quantifies skill and combination impact accurately."""

from itertools import combinations

from ai_engine.deadline_analyzer import analyze_deadline
from ai_engine.eligibility_checker import check_eligibility
from ai_engine.skill_ontology import (
    get_learning_hours,
    get_skill_prerequisites,
    normalize_skill_name,
)


def _collect_missing_prereqs_and_effort(target_skills, possessed_lower):
    """Collect deduplicated missing prerequisites and total hours with cycle detection."""
    visited = set()
    visiting = set()
    missing_prereqs = []
    total_hours = 0

    def _visit(skill_name, is_prereq=False):
        nonlocal total_hours
        norm = normalize_skill_name(skill_name)
        low = norm.lower()
        if low in possessed_lower or low in visited or low in visiting:
            return
        visiting.add(low)
        for prereq in get_skill_prerequisites(norm):
            _visit(prereq, is_prereq=True)
        visiting.remove(low)
        visited.add(low)
        if is_prereq and norm not in missing_prereqs:
            missing_prereqs.append(norm)
        total_hours += max(1, get_learning_hours(norm))

    for skill in target_skills:
        _visit(skill, is_prereq=False)

    return missing_prereqs, total_hours


def _precompute_opportunity_sets(opportunities, student_profile, current_date=None, daily_learning_hours=2.0):
    """Precompute canonical required/preferred skill sets, baseline scores, eligibility, and deadlines."""
    student_skills = {
        normalize_skill_name(s).lower()
        for s in (student_profile.get("skills") or [])
        if isinstance(s, str) and s.strip()
    }

    precomputed = []
    missing_skill_universe = {}

    for opp in (opportunities or []):
        if not isinstance(opp, dict):
            continue

        raw_req = opp.get("required_skills")
        if raw_req is None:
            raw_req = opp.get("skills")
        req_set = set()
        for raw_s in (raw_req or []):
            if isinstance(raw_s, str) and raw_s.strip():
                norm = normalize_skill_name(raw_s)
                req_set.add(norm.lower())
                if norm.lower() not in student_skills and norm.lower() not in missing_skill_universe:
                    missing_skill_universe[norm.lower()] = norm

        pref_set = set()
        for raw_p in (opp.get("preferred_skills") or []):
            if isinstance(raw_p, str) and raw_p.strip():
                norm_p = normalize_skill_name(raw_p)
                pref_set.add(norm_p.lower())
                if norm_p.lower() not in student_skills and norm_p.lower() not in missing_skill_universe:
                    missing_skill_universe[norm_p.lower()] = norm_p

        if not req_set and not pref_set:
            continue

        matched_req_count = len(req_set & student_skills)
        base_score = round((matched_req_count / len(req_set)) * 100) if req_set else 0

        elig = check_eligibility(student_profile, opp)
        dl = analyze_deadline(
            opp.get("deadline"),
            current_date=current_date,
            daily_learning_hours=daily_learning_hours,
        )

        precomputed.append(
            {
                "opportunity_id": opp.get("id", opp.get("opportunity_id")),
                "title": opp.get("title", ""),
                "req_set": req_set,
                "pref_set": pref_set,
                "matched_req_count": matched_req_count,
                "total_req": len(req_set),
                "base_score": base_score,
                "is_expired": bool(dl["is_expired"]),
                "is_ineligible": elig["status"] == "not_eligible",
                "is_eligible_and_open": (not dl["is_expired"]) and (elig["status"] == "eligible"),
                "prep_hours_available": dl["preparation_time_available_hours"],
            }
        )

    return precomputed, missing_skill_universe, student_skills


def _simulate_skill_combo(combo_lower_set, precomputed, readiness_threshold, total_learning_hours):
    """Evaluate required, preferred, threshold, actionable, and feasible gains."""
    improved_req_ids = []
    improved_pref_ids = []
    crossing_threshold = 0
    newly_actionable = 0
    feasible_prep_windows = 0
    total_gain = 0

    for item in precomputed:
        added_req = len(item["req_set"] & combo_lower_set)
        added_pref = len(item["pref_set"] & combo_lower_set)

        if added_pref > 0:
            improved_pref_ids.append(item["opportunity_id"])

        if added_req > 0 and item["total_req"] > 0:
            new_matched = item["matched_req_count"] + added_req
            new_score = round((new_matched / item["total_req"]) * 100)
            gain = new_score - item["base_score"]
            if gain > 0:
                improved_req_ids.append(item["opportunity_id"])
                total_gain += gain

                if item["base_score"] < readiness_threshold <= new_score:
                    crossing_threshold += 1
                    if item["is_eligible_and_open"]:
                        newly_actionable += 1

                avail = item["prep_hours_available"]
                if not item["is_expired"] and not item["is_ineligible"] and avail is not None and total_learning_hours <= avail:
                    feasible_prep_windows += 1

    avg_improvement = round(total_gain / len(improved_req_ids), 2) if improved_req_ids else 0.0
    return {
        "improved_req_count": len(improved_req_ids),
        "improved_pref_count": len(improved_pref_ids),
        "crossing_threshold": crossing_threshold,
        "newly_actionable": newly_actionable,
        "feasible_prep_windows": feasible_prep_windows,
        "affected_opportunity_ids": improved_req_ids,
        "preferred_affected_ids": improved_pref_ids,
        "total_gain": total_gain,
        "average_score_improvement": avg_improvement,
    }


def analyze_skill_impact(
    student_profile,
    opportunities,
    readiness_threshold=70,
    current_date=None,
    daily_learning_hours=2.0,
    top_k=10,
    max_combo_candidates=6,
):
    """Rank missing skills and bounded 2/3-skill combinations by opportunity unlock impact."""
    student_profile = student_profile if isinstance(student_profile, dict) else {}
    precomputed, missing_universe, possessed_lower = _precompute_opportunity_sets(
        opportunities,
        student_profile,
        current_date=current_date,
        daily_learning_hours=daily_learning_hours,
    )

    if not precomputed or not missing_universe:
        return {
            "readiness_threshold": readiness_threshold,
            "single_skill_impacts": [],
            "skill_combinations": [],
        }

    single_results = []
    for skill_lower, canonical_skill in missing_universe.items():
        prereqs, total_hours = _collect_missing_prereqs_and_effort([canonical_skill], possessed_lower)
        sim = _simulate_skill_combo({skill_lower}, precomputed, readiness_threshold, total_hours)
        if sim["improved_req_count"] == 0 and sim["improved_pref_count"] == 0:
            continue

        benefit_per_hour = round(sim["total_gain"] / max(1, total_hours), 2)

        explanation = (
            f"Learning {canonical_skill} (~{total_hours}h incl. missing prerequisites) improves required "
            f"skill coverage for {sim['improved_req_count']} opportunity(ies) by +{sim['average_score_improvement']} avg points"
            + (f" and preferred coverage for {sim['improved_pref_count']}." if sim["improved_pref_count"] else ".")
            + (
                f" Moves {sim['crossing_threshold']} past the {readiness_threshold}% skill coverage threshold "
                f"({sim['newly_actionable']} eligible & active)."
                if sim["crossing_threshold"] > 0
                else ""
            )
        )

        single_results.append(
            {
                "skill": canonical_skill,
                "improved_opportunities_count": sim["improved_req_count"],
                "improved_required_opportunities_count": sim["improved_req_count"],
                "improved_preferred_opportunities_count": sim["improved_pref_count"],
                "crossing_readiness_threshold_count": sim["crossing_threshold"],
                "newly_actionable_count": sim["newly_actionable"],
                "feasible_prep_window_count": sim["feasible_prep_windows"],
                "affected_opportunity_ids": sim["affected_opportunity_ids"],
                "preferred_affected_opportunity_ids": sim["preferred_affected_ids"],
                "total_score_gain": sim["total_gain"],
                "average_score_improvement": sim["average_score_improvement"],
                "estimated_learning_hours": total_hours,
                "skill_prerequisites": prereqs,
                "benefit_to_effort_ratio": benefit_per_hour,
                "explanation": explanation,
            }
        )

    single_results.sort(
        key=lambda x: (
            x["newly_actionable_count"],
            x["crossing_readiness_threshold_count"],
            x["improved_required_opportunities_count"],
            x["benefit_to_effort_ratio"],
        ),
        reverse=True,
    )

    # Bounded candidate search for 2-skill and 3-skill combinations,
    # deduplicating shared prerequisites across skills in the combination.
    top_candidates = [
        item["skill"]
        for item in single_results
        if item["improved_required_opportunities_count"] > 0
    ][:max_combo_candidates]

    combo_results = []
    for size in (2, 3):
        if len(top_candidates) < size:
            continue
        for combo in combinations(top_candidates, size):
            combo_lower = {c.lower() for c in combo}
            combo_prereqs, combo_hours = _collect_missing_prereqs_and_effort(combo, possessed_lower)
            sim = _simulate_skill_combo(combo_lower, precomputed, readiness_threshold, combo_hours)
            if sim["improved_req_count"] == 0:
                continue
            combo_results.append(
                {
                    "skills": list(combo),
                    "combination_size": size,
                    "improved_opportunities_count": sim["improved_req_count"],
                    "improved_required_opportunities_count": sim["improved_req_count"],
                    "improved_preferred_opportunities_count": sim["improved_pref_count"],
                    "crossing_readiness_threshold_count": sim["crossing_threshold"],
                    "newly_actionable_count": sim["newly_actionable"],
                    "feasible_prep_window_count": sim["feasible_prep_windows"],
                    "affected_opportunity_ids": sim["affected_opportunity_ids"],
                    "total_score_gain": sim["total_gain"],
                    "average_score_improvement": sim["average_score_improvement"],
                    "estimated_learning_hours": combo_hours,
                    "missing_prerequisites": combo_prereqs,
                    "benefit_to_effort_ratio": round(sim["total_gain"] / max(1, combo_hours), 2),
                }
            )

    combo_results.sort(
        key=lambda x: (
            x["newly_actionable_count"],
            x["crossing_readiness_threshold_count"],
            x["improved_required_opportunities_count"],
            x["benefit_to_effort_ratio"],
        ),
        reverse=True,
    )

    return {
        "readiness_threshold": readiness_threshold,
        "single_skill_impacts": single_results[:top_k],
        "skill_combinations": combo_results[:5],
    }
