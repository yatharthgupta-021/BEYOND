"""Skill normalization and deterministic local fallback keyword extraction."""

from __future__ import annotations

import re
from typing import Iterable

# Canonical mapping: lowercase alias -> canonical display label
_SKILL_ALIASES: dict[str, str] = {
    "python": "Python",
    "sql": "SQL",
    "postgresql": "SQL",
    "postgres": "SQL",
    "mysql": "SQL",
    "sqlite": "SQL",
    "git": "Git",
    "github": "Git",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "react": "React",
    "reactjs": "React",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",
    "data analysis": "Data Analysis",
    "data science": "Data Science",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "nlp": "NLP",
    "java": "Java",
    "c++": "C++",
    "cpp": "C++",
    "html": "HTML",
    "css": "CSS",
    "tailwind": "Tailwind CSS",
    "rest api": "REST API",
    "linux": "Linux",
    "aws": "AWS",
    "excel": "Excel",
    "power bi": "Power BI",
    "tableau": "Tableau",
    "figma": "Figma",
    "ui/ux": "UI/UX",
    "communication": "Communication",
    "leadership": "Leadership",
    "public speaking": "Public Speaking",
    "research": "Research",
}

# Precompile deterministic boundary patterns (longest alias first)
_SORTED_ALIASES = sorted(_SKILL_ALIASES.keys(), key=len, reverse=True)
_ALIAS_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(rf"(?<![A-Za-z0-9_]){re.escape(alias)}(?![A-Za-z0-9_])", re.IGNORECASE),
        _SKILL_ALIASES[alias],
    )
    for alias in _SORTED_ALIASES
]


def normalize_skill(raw: str) -> str:
    """Return canonical casing for known skills, else trimmed original."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    return _SKILL_ALIASES.get(cleaned.lower(), cleaned)


def normalize_skill_list(skills: Iterable[str]) -> list[str]:
    """Deduplicate skills while preserving deterministic order."""
    seen: set[str] = set()
    result: list[str] = []
    for item in skills:
        canon = normalize_skill(str(item))
        if not canon:
            continue
        key = canon.lower()
        if key not in seen:
            seen.add(key)
            result.append(canon)
    return result


def extract_skills_fallback(text: str) -> list[str]:
    """Deterministically extract canonical skills from plain resume text."""
    if not text or not text.strip():
        return []

    found_positions: list[tuple[int, str]] = []
    seen_canonical: set[str] = set()

    for pattern, canonical in _ALIAS_PATTERNS:
        if canonical.lower() in seen_canonical:
            continue
        match = pattern.search(text)
        if match:
            seen_canonical.add(canonical.lower())
            found_positions.append((match.start(), canonical))

    # Deterministic order: appearance order in resume, tie-break alphabetically
    found_positions.sort(key=lambda pair: (pair[0], pair[1]))
    return [skill for _, skill in found_positions]


def extract_skills_with_ai_fallback(text: str, *, use_ai_engine: bool = True) -> list[str]:
    """Prefer ai_engine.extract_skills when available, else use local keyword extractor."""
    if not text or not text.strip():
        return []

    if use_ai_engine:
        for module_name in (
            "ai_engine.skill_extractor",
            "ai_engine.skills",
            "ai_engine.matcher",
            "ai_engine",
        ):
            try:
                mod = __import__(module_name, fromlist=["extract_skills"])
                fn = getattr(mod, "extract_skills", None)
                if callable(fn):
                    raw = fn(text)
                    if isinstance(raw, (list, tuple)):
                        normalized = normalize_skill_list(str(s) for s in raw)
                        if normalized:
                            return normalized
            except Exception:
                continue

    return extract_skills_fallback(text)
