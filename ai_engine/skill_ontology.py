"""Comprehensive skill ontology, alias resolution, and knowledge validation."""

from functools import lru_cache
import json
from pathlib import Path
import re

KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge"
SKILLS_FILE = KNOWLEDGE_DIR / "skills.json"

_BOUNDARY_PREFIX = r"(?<![A-Za-z0-9_+#])"
_BOUNDARY_SUFFIX = r"(?![A-Za-z0-9_+#])"

# Short English words that are only unambiguous as skills when capitalized
# (or matched via explicit aliases like "golang" or "r programming").
_CASE_SENSITIVE_CANONICAL = {"Go", "R"}


def validate_skill_knowledge(skills_data):
    """Validate skill knowledge entries for duplicate names or conflicting aliases.

    Args:
        skills_data (dict): Parsed JSON dictionary from skills.json.

    Raises:
        ValueError: If duplicate canonical names or conflicting aliases exist.
    """
    if not isinstance(skills_data, dict) or not isinstance(skills_data.get("skills"), list):
        raise ValueError("Invalid skills knowledge structure: expected 'skills' list.")

    seen_names = {}
    seen_aliases = {}

    for entry in skills_data["skills"]:
        name = entry.get("name", "").strip()
        if not name:
            raise ValueError("Skill entry missing canonical 'name'.")

        lowered_name = name.lower()
        if lowered_name in seen_names:
            raise ValueError(f"Duplicate canonical skill name: '{name}'.")
        if lowered_name in seen_aliases:
            raise ValueError(
                f"Skill name '{name}' conflicts with alias of '{seen_aliases[lowered_name]}'."
            )
        seen_names[lowered_name] = name

        for alias in entry.get("aliases", []):
            alias_clean = alias.strip().lower()
            if not alias_clean:
                continue
            if alias_clean in seen_names and seen_names[alias_clean] != name:
                raise ValueError(
                    f"Alias '{alias}' on '{name}' conflicts with skill '{seen_names[alias_clean]}'."
                )
            if alias_clean in seen_aliases and seen_aliases[alias_clean] != name:
                raise ValueError(
                    f"Duplicate alias '{alias}' found on both '{seen_aliases[alias_clean]}' and '{name}'."
                )
            seen_aliases[alias_clean] = name


def _compile_token_regex(term, case_sensitive=False):
    """Compile a strict token-boundary regex for a skill name or alias."""
    escaped = re.escape(term.strip())
    # Allow flexible whitespace for multi-word terms.
    escaped = escaped.replace(r"\ ", r"\s+")
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(f"{_BOUNDARY_PREFIX}{escaped}{_BOUNDARY_SUFFIX}", flags)


@lru_cache(maxsize=1)
def load_skill_ontology():
    """Load, validate, and index the skill ontology once per process."""
    with SKILLS_FILE.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    validate_skill_knowledge(data)

    skills_by_lower = {}
    alias_to_canonical = {}
    compiled_patterns = []

    for entry in data["skills"]:
        name = entry["name"].strip()
        lowered = name.lower()
        normalized_entry = {
            "name": name,
            "category": entry.get("category", "other"),
            "domain": entry.get("domain", "General"),
            "aliases": [a.strip() for a in entry.get("aliases", []) if a.strip()],
            "prerequisites": list(entry.get("prerequisites", [])),
            "related": list(entry.get("related", [])),
            "learning_hours": int(entry.get("learning_hours", 16)),
        }
        skills_by_lower[lowered] = normalized_entry
        alias_to_canonical[lowered] = name

        canonical_regex = _compile_token_regex(
            name, case_sensitive=(name in _CASE_SENSITIVE_CANONICAL)
        )
        alias_regexes = []
        for alias in normalized_entry["aliases"]:
            alias_to_canonical[alias.lower()] = name
            alias_regexes.append((alias, _compile_token_regex(alias, case_sensitive=False)))

        compiled_patterns.append(
            {
                "name": name,
                "canonical_regex": canonical_regex,
                "alias_regexes": alias_regexes,
            }
        )

    return {
        "skills": [skills_by_lower[s["name"].strip().lower()] for s in data["skills"]],
        "skills_by_lower": skills_by_lower,
        "alias_to_canonical": alias_to_canonical,
        "compiled_patterns": compiled_patterns,
    }


def get_all_skills():
    """Return all canonical skill metadata dictionaries."""
    return load_skill_ontology()["skills"]


def get_skill_info(skill_name):
    """Return metadata for a canonical skill or alias, or None if unknown."""
    if not isinstance(skill_name, str) or not skill_name.strip():
        return None
    ontology = load_skill_ontology()
    canonical = ontology["alias_to_canonical"].get(skill_name.strip().lower())
    if not canonical:
        return None
    return ontology["skills_by_lower"].get(canonical.lower())


def normalize_skill_name(raw_skill):
    """Normalize a skill name or alias to its canonical name if known."""
    if not isinstance(raw_skill, str):
        return ""
    cleaned = raw_skill.strip()
    if not cleaned:
        return ""
    ontology = load_skill_ontology()
    return ontology["alias_to_canonical"].get(cleaned.lower(), cleaned)


def get_skill_prerequisites(skill_name):
    """Return prerequisite canonical skills for a given skill."""
    info = get_skill_info(skill_name)
    return list(info["prerequisites"]) if info else []


def get_related_skills(skill_name):
    """Return related canonical skills for a given skill."""
    info = get_skill_info(skill_name)
    return list(info["related"]) if info else []


def get_learning_hours(skill_name, default_hours=16):
    """Return estimated introductory learning hours for a skill."""
    info = get_skill_info(skill_name)
    return info["learning_hours"] if info else default_hours


def extract_ontology_skills(text):
    """Extract canonical skills from text using the expanded ontology.

    Returns:
        dict: {
            "skills": list[str],
            "exact_matches": list[str],
            "alias_matches": list[dict],
            "categorized": dict[str, list[str]],
        }
    """
    if not isinstance(text, str) or not text.strip():
        return {
            "skills": [],
            "exact_matches": [],
            "alias_matches": [],
            "categorized": {
                "technical_skills": [],
                "soft_skills": [],
                "programming_languages": [],
                "frameworks_and_libraries": [],
                "databases": [],
                "development_tools": [],
            },
        }

    ontology = load_skill_ontology()
    found_skills = []
    exact_matches = []
    alias_matches = []

    categorized = {
        "technical_skills": [],
        "soft_skills": [],
        "programming_languages": [],
        "frameworks_and_libraries": [],
        "markup_and_styling": [],
        "databases": [],
        "development_tools": [],
    }

    for item in ontology["compiled_patterns"]:
        name = item["name"]
        matched_exact = bool(item["canonical_regex"].search(text))
        matched_alias = None
        if not matched_exact:
            for alias_text, alias_regex in item["alias_regexes"]:
                if alias_regex.search(text):
                    matched_alias = alias_text
                    break

        if not matched_exact and not matched_alias:
            continue

        found_skills.append(name)
        if matched_exact:
            exact_matches.append(name)
        else:
            alias_matches.append({"skill": name, "matched_via": matched_alias})

        info = ontology["skills_by_lower"][name.lower()]
        cat = info["category"]
        if cat == "soft_skill":
            categorized["soft_skills"].append(name)
        else:
            categorized["technical_skills"].append(name)
            if cat == "programming_language":
                categorized["programming_languages"].append(name)
            elif cat == "framework_library":
                categorized["frameworks_and_libraries"].append(name)
            elif cat == "markup_styling":
                categorized["markup_and_styling"].append(name)
            elif cat == "database":
                categorized["databases"].append(name)
            elif cat in {"tool", "cloud", "devops"}:
                categorized["development_tools"].append(name)

    return {
        "skills": found_skills,
        "exact_matches": exact_matches,
        "alias_matches": alias_matches,
        "categorized": categorized,
    }
