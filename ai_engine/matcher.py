"""Opportunity matcher module for ranking opportunities against a student profile."""

from .explanations import generate_explanation


def _normalize_required_skills(raw_skills):
    """Return unique, non-empty skill names preserving original display casing."""
    if not isinstance(raw_skills, (list, tuple, set)):
        return []

    seen = set()
    normalized = []
    for skill in raw_skills:
        if isinstance(skill, str):
            cleaned = skill.strip()
            lowered = cleaned.lower()
            if cleaned and lowered not in seen:
                seen.add(lowered)
                normalized.append(cleaned)
    return normalized


def _extract_student_skill_set(student_profile):
    """Return a lowercase set of skills from the student profile dictionary."""
    if not isinstance(student_profile, dict):
        return set()

    raw_skills = student_profile.get("skills")
    if not isinstance(raw_skills, (list, tuple, set)):
        return set()

    return {
        skill.strip().lower()
        for skill in raw_skills
        if isinstance(skill, str) and skill.strip()
    }


def get_recommendations(student_profile, opportunities):
    """Match a student profile against opportunities and return sorted recommendations.

    Args:
        student_profile (dict): Dictionary containing student details including "skills".
        opportunities (list[dict]): List of opportunity dictionaries.

    Returns:
        list[dict]: Recommended opportunities sorted from highest match_score to lowest.
    """
    if not isinstance(opportunities, list) or len(opportunities) == 0:
        return []

    student_skill_set = _extract_student_skill_set(student_profile)
    recommendations = []

    for opportunity in opportunities:
        if not isinstance(opportunity, dict):
            continue

        required_skills = _normalize_required_skills(opportunity.get("skills"))

        matched_skills = []
        missing_skills = []
        for skill in required_skills:
            if skill.lower() in student_skill_set:
                matched_skills.append(skill)
            else:
                missing_skills.append(skill)

        # Calculate rounded percentage score; assign 0 if no required skills are listed.
        if not required_skills:
            match_score = 0
        else:
            match_score = round((len(matched_skills) / len(required_skills)) * 100)

        explanation = generate_explanation(matched_skills, missing_skills, match_score)

        recommendations.append(
            {
                "opportunity_id": opportunity.get("id"),
                "title": opportunity.get("title", ""),
                "type": opportunity.get("type", ""),
                "match_score": match_score,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "explanation": explanation,
                "deadline": opportunity.get("deadline", ""),
            }
        )

    # Sort highest match score first.
    recommendations.sort(key=lambda item: item["match_score"], reverse=True)
    return recommendations
