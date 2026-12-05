"""Explanation generator module for human-readable match summaries."""


def _format_skill_list(skills):
    """Format a list of skill names into a readable English phrase."""
    cleaned = [str(skill).strip() for skill in (skills or []) if str(skill).strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    if len(cleaned) == 2:
        return f"{cleaned[0]} and {cleaned[1]}"
    return f"{', '.join(cleaned[:-1])}, and {cleaned[-1]}"


def generate_explanation(matched_skills, missing_skills, match_score):
    """Generate a plain-text explanation for an opportunity match result.

    Args:
        matched_skills (list[str]): Skills the student already has for the opportunity.
        missing_skills (list[str]): Required skills the student does not currently list.
        match_score (int): Calculated match percentage (0 to 100).

    Returns:
        str: Clear, readable explanation without external AI or unsupported claims.
    """
    matched_text = _format_skill_list(matched_skills)
    missing_text = _format_skill_list(missing_skills)

    # Handle case where the opportunity listed no required skills.
    if not matched_text and not missing_text:
        return (
            "This opportunity does not list specific required skills, "
            "so a skill match score could not be calculated."
        )

    parts = []

    if matched_text:
        parts.append(f"Your profile matches this opportunity in {matched_text}.")
    else:
        parts.append(
            "Your listed skills do not currently match the required skills for this opportunity."
        )

    if missing_text:
        parts.append(f"You may improve your suitability by learning {missing_text}.")
    elif matched_text and match_score == 100:
        parts.append("You have all the listed required skills for this opportunity.")

    return " ".join(parts)
