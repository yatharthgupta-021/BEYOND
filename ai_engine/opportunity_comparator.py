"""Intelligent side-by-side opportunity comparison module."""

from ai_engine.advanced_matcher import get_advanced_recommendations
from ai_engine.deadline_analyzer import analyze_deadline
from ai_engine.eligibility_checker import check_eligibility
from ai_engine.future_fit import evaluate_future_fit


def compare_opportunities(
    opp_a,
    opp_b,
    student_profile,
    current_date=None,
    daily_learning_hours=2.0,
):
    """Compare two opportunities across skills, eligibility, deadlines, effort, and preferences."""
    if not isinstance(opp_a, dict) or not isinstance(opp_b, dict):
        return {
            "error": "Both opportunities must be valid dictionaries.",
            "immediate_application_priority": "insufficient_information",
        }

    student_profile = student_profile if isinstance(student_profile, dict) else {}
    student_skills = student_profile.get("skills") or []

    recs = get_advanced_recommendations(student_profile, [opp_a, opp_b])
    rec_by_id = {r["opportunity_id"]: r for r in recs}

    def _build_side(opp):
        oid = opp.get("id", opp.get("opportunity_id"))
        rec = rec_by_id.get(oid, {})
        elig = check_eligibility(student_profile, opp)
        dl = analyze_deadline(
            opp.get("deadline"),
            current_date=current_date,
            daily_learning_hours=daily_learning_hours,
        )
        ff = evaluate_future_fit(
            student_skills,
            opp,
            current_date=current_date,
            config={"daily_learning_hours": daily_learning_hours},
        )
        return {
            "opportunity_id": oid,
            "title": opp.get("title", ""),
            "type": opp.get("type", ""),
            "match_score": rec.get("match_score", 0),
            "relevance_score": rec.get("relevance_score", 0),
            "matched_skills": rec.get("matched_skills", []),
            "missing_skills": rec.get("missing_skills", []),
            "eligibility_status": elig["status"],
            "unmet_requirements": elig["unmet_requirements"],
            "eligibility_missing_info": elig["missing_information"],
            "deadline_status": dl["status"],
            "days_remaining": dl["days_remaining"],
            "estimated_learning_hours": ff["estimated_learning_hours"],
            "preparation_status": ff["preparation_status"],
            "interest_alignment": (rec.get("score_breakdown", {}).get("components", {}).get("interest_alignment")),
            "resume_evidence_score": (rec.get("score_breakdown", {}).get("components", {}).get("resume_evidence")),
        }

    side_a = _build_side(opp_a)
    side_b = _build_side(opp_b)

    def _actionability_tier(side):
        if side["deadline_status"] == "expired":
            return 0
        if side["eligibility_status"] == "not_eligible":
            return 1
        if side["eligibility_status"] == "unknown" or side["deadline_status"] in {"missing", "invalid"}:
            return 2
        return 3  # eligible and active

    tier_a = _actionability_tier(side_a)
    tier_b = _actionability_tier(side_b)

    key_differences = []
    if side_a["eligibility_status"] != side_b["eligibility_status"]:
        key_differences.append(
            f"Eligibility differs: ID {side_a['opportunity_id']} is '{side_a['eligibility_status']}' "
            f"vs ID {side_b['opportunity_id']} is '{side_b['eligibility_status']}'."
        )
    if side_a["match_score"] != side_b["match_score"]:
        key_differences.append(
            f"Required skill coverage: ID {side_a['opportunity_id']} ({side_a['match_score']}%) "
            f"vs ID {side_b['opportunity_id']} ({side_b['match_score']}%)."
        )
    if side_a["estimated_learning_hours"] != side_b["estimated_learning_hours"]:
        key_differences.append(
            f"Estimated prep effort: ID {side_a['opportunity_id']} (~{side_a['estimated_learning_hours']}h) "
            f"vs ID {side_b['opportunity_id']} (~{side_b['estimated_learning_hours']}h)."
        )

    trade_offs = []
    reasons = []
    uncertainty = []

    for side in (side_a, side_b):
        if side["eligibility_status"] == "unknown":
            uncertainty.append(
                f"ID {side['opportunity_id']} eligibility is unknown ({', '.join(side['eligibility_missing_info'])})."
            )
        if side["deadline_status"] in {"missing", "invalid"}:
            uncertainty.append(f"ID {side['opportunity_id']} has a missing or invalid deadline.")

    key_a = (tier_a, side_a["relevance_score"], side_a["match_score"], -side_a["estimated_learning_hours"])
    key_b = (tier_b, side_b["relevance_score"], side_b["match_score"], -side_b["estimated_learning_hours"])

    if tier_a < 2 and tier_b < 2:
        priority = "none_currently_actionable"
        long_term = side_a["opportunity_id"] if side_a["match_score"] >= side_b["match_score"] else side_b["opportunity_id"]
        reasons.append("Both opportunities are currently expired or academically/experience-ineligible.")
    elif key_a == key_b:
        priority = "tie_or_insufficient_difference"
        long_term = None
        reasons.append("Both opportunities are tied on actionability, relevance, skill coverage, and learning effort.")
    elif key_a > key_b:
        priority = side_a["opportunity_id"]
        long_term = side_b["opportunity_id"]
        if tier_a > tier_b:
            reasons.append(
                f"ID {side_a['opportunity_id']} is immediately actionable ('{side_a['eligibility_status']}', active deadline), "
                f"whereas ID {side_b['opportunity_id']} is '{side_b['eligibility_status']}' / '{side_b['deadline_status']}'."
            )
        else:
            reasons.append(
                f"ID {side_a['opportunity_id']} scores higher on relevance ({side_a['relevance_score']} vs {side_b['relevance_score']}) "
                f"and skill coverage ({side_a['match_score']}% vs {side_b['match_score']}%)."
            )
    else:
        priority = side_b["opportunity_id"]
        long_term = side_a["opportunity_id"]
        if tier_b > tier_a:
            reasons.append(
                f"ID {side_b['opportunity_id']} is immediately actionable ('{side_b['eligibility_status']}', active deadline), "
                f"whereas ID {side_a['opportunity_id']} is '{side_a['eligibility_status']}' / '{side_a['deadline_status']}'."
            )
        else:
            reasons.append(
                f"ID {side_b['opportunity_id']} scores higher on relevance ({side_b['relevance_score']} vs {side_a['relevance_score']}) "
                f"and skill coverage ({side_b['match_score']}% vs {side_a['match_score']}%)."
            )

    if side_a["match_score"] > side_b["match_score"] and priority == side_b["opportunity_id"]:
        trade_offs.append(
            f"ID {side_a['opportunity_id']} has higher raw skill coverage ({side_a['match_score']}%), "
            f"but ID {side_b['opportunity_id']} is prioritized due to actionability/eligibility."
        )
    elif side_b["match_score"] > side_a["match_score"] and priority == side_a["opportunity_id"]:
        trade_offs.append(
            f"ID {side_b['opportunity_id']} has higher raw skill coverage ({side_b['match_score']}%), "
            f"but ID {side_a['opportunity_id']} is prioritized due to actionability/eligibility."
        )

    return {
        "side_by_side": [side_a, side_b],
        "key_differences": key_differences,
        "trade_offs": trade_offs,
        "immediate_application_priority": priority,
        "long_term_alternative": long_term,
        "reasons": reasons,
        "uncertainty_and_missing_info": uncertainty,
    }
