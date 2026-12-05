"""Career-path optimizer using skill prerequisites, effort hours, and weekly study budget."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from backend.services.skill_gap import analyze_skill_gaps
from backend.services.skills import normalize_skill, normalize_skill_list

# Directed prerequisites: skill -> list of prerequisite skills
SKILL_PREREQUISITES: dict[str, list[str]] = {
    "FastAPI": ["Python", "REST API"],
    "Django": ["Python", "SQL"],
    "Flask": ["Python", "REST API"],
    "Pandas": ["Python"],
    "NumPy": ["Python"],
    "Scikit-Learn": ["Python", "NumPy", "Pandas"],
    "Machine Learning": ["Python", "Pandas", "Scikit-Learn"],
    "Deep Learning": ["Python", "NumPy", "Machine Learning"],
    "PyTorch": ["Python", "Deep Learning"],
    "TensorFlow": ["Python", "Deep Learning"],
    "NLP": ["Python", "Machine Learning"],
    "Data Science": ["Python", "SQL", "Pandas"],
    "Data Analysis": ["SQL"],
    "Power BI": ["SQL", "Data Analysis"],
    "Tableau": ["Data Analysis"],
    "TypeScript": ["JavaScript"],
    "React": ["HTML", "CSS", "JavaScript"],
    "Tailwind CSS": ["HTML", "CSS"],
    "Node.js": ["JavaScript"],
    "Docker": ["Linux"],
    "Kubernetes": ["Linux", "Docker"],
    "AWS": ["Linux"],
}

# Estimated focused learning hours to reach internship-ready proficiency
DEFAULT_SKILL_HOURS = 12
SKILL_HOURS: dict[str, int] = {
    "Git": 6,
    "HTML": 8,
    "CSS": 10,
    "Tailwind CSS": 6,
    "Python": 18,
    "SQL": 12,
    "REST API": 8,
    "FastAPI": 10,
    "Flask": 10,
    "Django": 16,
    "JavaScript": 16,
    "TypeScript": 10,
    "React": 18,
    "Node.js": 14,
    "Linux": 10,
    "Docker": 10,
    "Kubernetes": 16,
    "AWS": 16,
    "Pandas": 10,
    "NumPy": 8,
    "Scikit-Learn": 14,
    "Machine Learning": 22,
    "Deep Learning": 24,
    "PyTorch": 16,
    "TensorFlow": 16,
    "NLP": 16,
    "Data Analysis": 12,
    "Data Science": 20,
    "Excel": 8,
    "Power BI": 10,
    "Tableau": 10,
    "Java": 20,
    "C++": 22,
    "Figma": 8,
    "UI/UX": 12,
    "Communication": 6,
    "Leadership": 6,
    "Public Speaking": 6,
    "Research": 10,
}


@dataclass(frozen=True)
class LearningStep:
    """Single scheduled skill acquisition step in the career roadmap."""

    order: int
    skill: str
    prerequisites: list[str]
    estimated_hours: int
    start_week: int
    end_week: int
    unlocks_count: int


@dataclass(frozen=True)
class CareerPathPlan:
    """Complete weekly-scheduled career learning roadmap."""

    current_skills: list[str]
    target_skills: list[str]
    weekly_hours: int
    total_estimated_hours: int
    total_weeks: int
    steps: list[LearningStep] = field(default_factory=list)


def _collect_with_prerequisites(
    targets: list[str], known_lower: set[str]
) -> list[str]:
    """Expand targets with any missing transitive prerequisites."""
    required: dict[str, str] = {}

    def visit(skill: str, visiting: set[str]) -> None:
        canon = normalize_skill(skill)
        low = canon.lower()
        if not canon or low in known_lower or low in required or low in visiting:
            return
        visiting.add(low)
        for prereq in SKILL_PREREQUISITES.get(canon, []):
            visit(prereq, visiting)
        visiting.remove(low)
        required[low] = canon

    for t in targets:
        visit(t, set())

    return list(required.values())


def optimize_career_path(
    current_skills: list[str],
    target_skills: list[str] | None,
    opportunities: list[dict[str, Any]],
    *,
    weekly_hours: int = 10,
    branch: str | None = None,
    academic_year: int | None = None,
    cgpa: float | None = None,
    max_targets: int = 5,
    reference_date: date | None = None,
) -> CareerPathPlan:
    """Build a prerequisite-ordered, weekly-scheduled learning path."""
    norm_current = normalize_skill_list(current_skills)
    known_lower = {s.lower() for s in norm_current}
    budget = max(1, weekly_hours)

    gap_report = analyze_skill_gaps(
        norm_current,
        opportunities,
        branch=branch,
        academic_year=academic_year,
        cgpa=cgpa,
        top_n=25,
        reference_date=reference_date,
    )
    unlock_map = {g.skill.lower(): g.unlocked_count for g in gap_report.gaps}
    demand_map = {g.skill.lower(): g.demand_count for g in gap_report.gaps}

    if target_skills:
        chosen_targets = [
            s
            for s in normalize_skill_list(target_skills)
            if s.lower() not in known_lower
        ]
    else:
        chosen_targets = [g.skill for g in gap_report.gaps[: max(1, max_targets)]]

    to_learn = _collect_with_prerequisites(chosen_targets, known_lower)

    # Topological sort respecting prerequisites, deterministic priority tie-break
    remaining: dict[str, str] = {s.lower(): s for s in to_learn}
    completed_lower = set(known_lower)
    ordered: list[str] = []

    while remaining:
        ready = [
            canon
            for low, canon in remaining.items()
            if all(
                p.lower() in completed_lower or p.lower() not in remaining
                for p in SKILL_PREREQUISITES.get(canon, [])
            )
        ]
        if not ready:
            ready = list(remaining.values())

        ready.sort(
            key=lambda s: (
                -unlock_map.get(s.lower(), 0),
                -demand_map.get(s.lower(), 0),
                SKILL_HOURS.get(s, DEFAULT_SKILL_HOURS),
                s,
            )
        )
        picked = ready[0]
        ordered.append(picked)
        completed_lower.add(picked.lower())
        del remaining[picked.lower()]

    steps: list[LearningStep] = []
    cumulative_hours = 0
    for idx, skill in enumerate(ordered, start=1):
        hrs = SKILL_HOURS.get(skill, DEFAULT_SKILL_HOURS)
        start_week = (cumulative_hours // budget) + 1
        cumulative_hours += hrs
        end_week = max(start_week, math.ceil(cumulative_hours / budget))
        prereqs = [
            p
            for p in SKILL_PREREQUISITES.get(skill, [])
            if p.lower() not in known_lower
        ]
        steps.append(
            LearningStep(
                order=idx,
                skill=skill,
                prerequisites=prereqs,
                estimated_hours=hrs,
                start_week=start_week,
                end_week=end_week,
                unlocks_count=unlock_map.get(skill.lower(), 0),
            )
        )

    total_weeks = math.ceil(cumulative_hours / budget) if cumulative_hours > 0 else 0
    return CareerPathPlan(
        current_skills=norm_current,
        target_skills=chosen_targets,
        weekly_hours=budget,
        total_estimated_hours=cumulative_hours,
        total_weeks=total_weeks,
        steps=steps,
    )
