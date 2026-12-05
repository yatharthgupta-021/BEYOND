"""Deadline-aware, multi-mode personalized learning roadmap generator."""

from functools import lru_cache
import json
from pathlib import Path

from ai_engine.deadline_analyzer import analyze_deadline
from ai_engine.skill_ontology import (
    get_learning_hours,
    get_skill_prerequisites,
    normalize_skill_name,
)

RESOURCES_FILE = Path(__file__).resolve().parent / "knowledge" / "learning_resources.json"

ROADMAP_MODES = (
    "selected_opportunity",
    "upcoming_deadlines",
    "career_path",
    "budget_max_impact",
    "general_long_term",
)


@lru_cache(maxsize=1)
def load_learning_resources():
    """Load curated local free learning resources once per process."""
    with RESOURCES_FILE.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("resources", {})


def _topological_skill_order(target_skills, possessed_lower):
    """Order missing skills so prerequisites appear before dependent skills (cycle-safe)."""
    ordered = []
    visiting = set()
    visited = set()

    def _dfs(skill):
        norm = normalize_skill_name(skill)
        low = norm.lower()
        if low in possessed_lower or low in visited or low in visiting:
            return
        visiting.add(low)
        for prereq in get_skill_prerequisites(norm):
            _dfs(prereq)
        visiting.remove(low)
        visited.add(low)
        ordered.append(norm)

    for skill in target_skills:
        _dfs(skill)
    return ordered


def _get_curated_resources(skill_name, resources_map):
    """Return curated resources with known URLs or mark unavailable without inventing links."""
    if skill_name in resources_map:
        return list(resources_map[skill_name])
    return [
        {
            "status": "unavailable",
            "title": f"No curated offline URL available for {skill_name}",
            "url": None,
            "url_verified": False,
        }
    ]


def _build_skill_step(skill, possessed_lower, resources_map, objective_label, daily_hours, impact_by_skill):
    all_prereqs = get_skill_prerequisites(skill)
    prereqs_satisfied = [p for p in all_prereqs if p.lower() in possessed_lower]
    missing_prereqs = [p for p in all_prereqs if p.lower() not in possessed_lower]
    est_hours = get_learning_hours(skill)
    est_days = round(est_hours / daily_hours, 1)
    impact = impact_by_skill.get(skill.lower())

    return {
        "skill": skill,
        "estimated_introductory_hours": est_hours,
        "estimated_days": est_days,
        "proficiency_target": "introductory_familiarity",
        "prerequisites_already_satisfied": prereqs_satisfied,
        "missing_prerequisites": missing_prereqs,
        "practice_objective": f"Build a small working exercise in {skill} tailored to {objective_label}.",
        "mini_project_idea": f"Create a focused {skill} module for {objective_label} with reproducible test cases.",
        "free_resources": _get_curated_resources(skill, resources_map),
        "unlock_impact_summary": (
            f"Improves required skill coverage for {impact['improved_required_opportunities_count']} opportunity(ies)."
            if impact
            else f"Supports {objective_label}."
        ),
    }


def generate_learning_roadmap(
    student_skills,
    skill_impact_analysis=None,
    career_paths=None,
    daily_learning_hours=2.0,
    max_skills=6,
    mode="general_long_term",
    target_opportunity=None,
    opportunities=None,
    time_budget_hours=None,
    current_date=None,
):
    """Generate a deadline-aware, mode-specific learning roadmap."""
    if mode not in ROADMAP_MODES:
        mode = "general_long_term"

    possessed_lower = {
        normalize_skill_name(s).lower()
        for s in (student_skills or [])
        if isinstance(s, str) and s.strip()
    }
    daily_hours = max(0.5, float(daily_learning_hours or 2.0))
    resources_map = load_learning_resources()

    impact_by_skill = {
        item["skill"].lower(): item
        for item in (skill_impact_analysis or {}).get("single_skill_impacts", [])
        if item.get("skill")
    }

    objective_label = "general software & data growth"
    target_deadline_info = None
    target_skills = []
    ready_to_apply_now = False

    if mode == "selected_opportunity" and isinstance(target_opportunity, dict):
        objective_label = target_opportunity.get("title", "selected opportunity")
        raw_req = target_opportunity.get("required_skills") or target_opportunity.get("skills") or []
        req_missing = [
            normalize_skill_name(s)
            for s in raw_req
            if isinstance(s, str) and s.strip() and normalize_skill_name(s).lower() not in possessed_lower
        ]
        if not req_missing:
            ready_to_apply_now = True
        else:
            target_skills = req_missing[:max_skills]
        target_deadline_info = analyze_deadline(
            target_opportunity.get("deadline"),
            current_date=current_date,
            daily_learning_hours=daily_hours,
        )

    elif mode == "upcoming_deadlines":
        objective_label = "upcoming active deadlines"
        upcoming_opps = []
        for opp in (opportunities or []):
            if not isinstance(opp, dict):
                continue
            dl = analyze_deadline(opp.get("deadline"), current_date=current_date, daily_learning_hours=daily_hours)
            if not dl["is_expired"] and dl["status"] == "valid":
                upcoming_opps.append((dl["days_remaining"], dl["preparation_time_available_hours"], opp))
        upcoming_opps.sort(key=lambda x: x[0])

        for _, avail_hrs, opp in upcoming_opps:
            for raw_s in (opp.get("required_skills") or opp.get("skills") or []):
                norm = normalize_skill_name(raw_s)
                if norm.lower() not in possessed_lower and norm not in target_skills:
                    if avail_hrs is None or get_learning_hours(norm) <= avail_hrs:
                        target_skills.append(norm)
                if len(target_skills) >= max_skills:
                    break
            if len(target_skills) >= max_skills:
                break

    elif mode == "career_path" and career_paths:
        top_career = career_paths[0]
        objective_label = f"{top_career['role_name']} career alignment"
        for s in top_career.get("missing_core_skills", []):
            norm = normalize_skill_name(s)
            if norm.lower() not in possessed_lower and norm not in target_skills:
                target_skills.append(norm)
        target_skills = target_skills[:max_skills]

    elif mode == "budget_max_impact":
        budget = float(time_budget_hours if time_budget_hours is not None else daily_hours * 14)
        objective_label = f"maximum impact within {budget}h budget"
        running_hours = 0
        for item in (skill_impact_analysis or {}).get("single_skill_impacts", []):
            s = item.get("skill")
            if not s or s.lower() in possessed_lower:
                continue
            hrs = item.get("estimated_learning_hours", get_learning_hours(s))
            if running_hours + hrs <= budget:
                target_skills.append(s)
                running_hours += hrs
            if len(target_skills) >= max_skills:
                break

    else:
        for item in (skill_impact_analysis or {}).get("single_skill_impacts", []):
            s = item.get("skill")
            if s and s.lower() not in possessed_lower and s not in target_skills:
                target_skills.append(s)
        if career_paths:
            for s in career_paths[0].get("missing_core_skills", []):
                norm = normalize_skill_name(s)
                if norm.lower() not in possessed_lower and norm not in target_skills:
                    target_skills.append(norm)
        target_skills = target_skills[:max_skills]

    if ready_to_apply_now:
        return {
            "mode": mode,
            "objective": objective_label,
            "daily_learning_hours": daily_hours,
            "total_estimated_hours": 0,
            "estimated_days_at_pace": 0,
            "apply_immediately_recommended": True,
            "deadline_feasibility": "feasible",
            "stages": [],
            "note": "You already meet the listed required skills for this opportunity; apply directly instead of delaying for a roadmap.",
        }

    ordered_skills = _topological_skill_order(target_skills, possessed_lower)
    if not ordered_skills:
        return {
            "mode": mode,
            "objective": objective_label,
            "daily_learning_hours": daily_hours,
            "total_estimated_hours": 0,
            "estimated_days_at_pace": 0,
            "apply_immediately_recommended": False,
            "deadline_feasibility": "no_target_skills",
            "stages": [],
            "note": "No missing target skills identified for this roadmap mode.",
        }

    prereq_set = set()
    for s in target_skills:
        for p in get_skill_prerequisites(s):
            if p.lower() not in possessed_lower:
                prereq_set.add(p.lower())

    foundation_items = []
    core_items = []
    for skill in ordered_skills:
        step = _build_skill_step(skill, possessed_lower, resources_map, objective_label, daily_hours, impact_by_skill)
        if skill.lower() in prereq_set:
            foundation_items.append(step)
        else:
            core_items.append(step)

    stages = []
    if foundation_items:
        stages.append({"stage_number": 1, "stage_title": "Missing Prerequisites & Foundations", "skills": foundation_items})
    if core_items:
        stages.append({"stage_number": len(stages) + 1, "stage_title": "Target Skills & Applied Practice", "skills": core_items})

    total_hours = sum(get_learning_hours(s) for s in ordered_skills)

    deadline_feasibility = "no_deadline"
    if target_deadline_info and target_deadline_info["status"] == "valid":
        avail = target_deadline_info["preparation_time_available_hours"] or 0.0
        deadline_feasibility = "feasible" if total_hours <= avail else "infeasible"
    elif target_deadline_info and target_deadline_info["is_expired"]:
        deadline_feasibility = "expired"

    return {
        "mode": mode,
        "objective": objective_label,
        "daily_learning_hours": daily_hours,
        "total_estimated_hours": total_hours,
        "estimated_days_at_pace": round(total_hours / daily_hours, 1),
        "apply_immediately_recommended": False,
        "deadline_feasibility": deadline_feasibility,
        "stages": stages,
        "note": (
            "Durations are estimates for introductory working familiarity, not professional mastery. "
            "Resource URLs are not live-verified offline."
        ),
    }
