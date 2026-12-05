"""Advanced student profile analyzer with contextual skill provenance and evidence."""

import re

from ai_engine.skill_ontology import (
    extract_ontology_skills,
    load_skill_ontology,
    normalize_skill_name,
)

_SECTION_HEADING_PATTERNS = [
    ("education", re.compile(r"^(?:education|academic\s+qualifications?|academic\s+background|qualifications?)\s*:?$", re.IGNORECASE)),
    ("skills", re.compile(r"^(?:skills|technical\s+skills|soft\s+skills|core\s+competencies|technologies|tech\s+stack)\s*:?$", re.IGNORECASE)),
    ("projects", re.compile(r"^(?:projects|academic\s+projects|personal\s+projects|key\s+projects)\s*:?$", re.IGNORECASE)),
    ("experience", re.compile(r"^(?:experience|work\s+experience|internships?|professional\s+experience|employment)\s*:?$", re.IGNORECASE)),
    ("certifications", re.compile(r"^(?:certifications?|licenses?\s*(?:&|and)?\s*certifications?|courses?)\s*:?$", re.IGNORECASE)),
    ("achievements", re.compile(r"^(?:achievements?|awards?|honors?|honours?|accomplishments?)\s*:?$", re.IGNORECASE)),
    ("interests", re.compile(r"^(?:interests?|domain\s+interests?|areas?\s+of\s+interest|career\s+interests?)\s*:?$", re.IGNORECASE)),
    ("summary", re.compile(r"^(?:summary|profile|about\s+me|career\s+objective|objective)\s*:?$", re.IGNORECASE)),
]

_DEGREE_REGEX = re.compile(
    r"\b(B\.?Tech|B\.?E\.?|B\.?Sc\.?|BCA|B\.?Com|B\.?A\.?|M\.?Tech|M\.?E\.?|M\.?Sc\.?|MCA|MBA|Ph\.?D\.?|Bachelor(?:'s)?|Master(?:'s)?|Diploma)\b",
    re.IGNORECASE,
)
_CGPA_REGEX = re.compile(r"(?:CGPA|GPA)\s*[:\-]?\s*(\d+(?:\.\d+)?)(?:\s*/\s*(10|4(?:\.0)?))?", re.IGNORECASE)
_GRAD_YEAR_REGEX = re.compile(r"\b(20[1-3]\d)\b")
_ACADEMIC_YEAR_REGEX = re.compile(r"\b(1st|2nd|3rd|4th|first|second|third|fourth|final)\s+year\b", re.IGNORECASE)

_KNOWN_DOMAINS = [
    "Artificial Intelligence",
    "Machine Learning",
    "Data Science",
    "Data Analytics",
    "Frontend Development",
    "Backend Development",
    "Full-Stack Development",
    "Mobile Development",
    "Cloud Computing",
    "DevOps",
    "Cybersecurity",
    "Software Engineering",
    "UI/UX",
    "Business Analytics",
    "Research",
    "Web Development",
]

# Contextual cue patterns around a matched skill mention.
_NEGATION_CUE_REGEX = re.compile(
    r"\b(?:no\s+experience\s+(?:with|in)|not\s+familiar\s+with|never\s+used|lack\s+(?:of\s+)?experience\s+(?:with|in)|without\s+experience\s+(?:with|in)|no\s+knowledge\s+of|not\s+proficient\s+in)\b",
    re.IGNORECASE,
)
_LEARNING_OR_INTEREST_CUE_REGEX = re.compile(
    r"\b(?:interested\s+in(?:\s+learning)?|currently\s+learning|planning\s+to\s+(?:study|learn)|want\s+to\s+learn|looking\s+to\s+learn|eager\s+to\s+learn|aiming\s+to\s+learn|exploring)\b",
    re.IGNORECASE,
)

# Defensible project/experience activity cue for Data Analysis.
_DATA_ANALYSIS_ACTIVITY_REGEX = re.compile(
    r"\b(?:analys(?:e|ed|ing)|analyz(?:e|ed|ing))\b.*\b(?:data|records|metrics|datasets?|trends|charts)\b"
    r"|\b(?:created\s+charts|identified\s+trends|data\s+cleaning|exploratory\s+analysis)\b",
    re.IGNORECASE,
)

_EVIDENCE_WEIGHTS = {
    "experience": 0.95,
    "project": 0.80,
    "certification": 0.65,
    "skills_section": 0.45,
    "unclear": 0.25,
}

_PROVENANCE_MAP = {
    "experience": "experience_supported",
    "project": "project_supported",
    "certification": "certification_supported",
    "skills_section": "explicitly_declared",
    "unclear": "ambiguous",
}


def _split_into_sections(resume_text):
    """Split resume text into normalized sections using common headings."""
    sections = {
        "header": [],
        "summary": [],
        "education": [],
        "skills": [],
        "projects": [],
        "experience": [],
        "certifications": [],
        "achievements": [],
        "interests": [],
    }
    current_section = "header"

    for raw_line in resume_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        matched_heading = None
        colon_parts = line.split(":", 1)
        heading_candidate = line
        inline_remainder = ""
        if len(colon_parts) == 2 and len(colon_parts[0].strip()) <= 35:
            heading_candidate = colon_parts[0].strip()
            inline_remainder = colon_parts[1].strip()

        for section_name, pattern in _SECTION_HEADING_PATTERNS:
            if pattern.match(line) or pattern.match(heading_candidate):
                matched_heading = section_name
                break

        if matched_heading:
            current_section = matched_heading
            if inline_remainder:
                sections[current_section].append(inline_remainder)
        else:
            sections[current_section].append(line)

    return sections


def _clean_list_items(lines):
    items = []
    for line in lines:
        cleaned = re.sub(r"^[\-\*\u2022\d\.\)\s]+", "", line).strip()
        if cleaned:
            items.append(cleaned)
    return items


def _parse_structured_projects(raw_project_lines):
    """Separate project titles from bulleted project descriptions."""
    structured = []
    current = None
    for raw_line in (raw_project_lines or []):
        stripped = raw_line.strip()
        if not stripped:
            continue
        is_bullet = bool(re.match(r"^[\-\*\u2022\d\.\)]+\s+", stripped))
        cleaned = re.sub(r"^[\-\*\u2022\d\.\)\s]+", "", stripped).strip()
        if not cleaned:
            continue

        # Heuristic: non-bullet short line without ending period is a project title.
        looks_like_title = (
            not is_bullet
            and len(cleaned) <= 80
            and not cleaned.endswith(".")
            and (current is None or len(current["descriptions"]) > 0 or ":" in cleaned)
        )
        if looks_like_title:
            if ":" in cleaned and len(cleaned.split(":", 1)[1].strip()) > 20:
                title_part, desc_part = cleaned.split(":", 1)
                current = {"title": title_part.strip(), "descriptions": [desc_part.strip()]}
            else:
                current = {"title": cleaned, "descriptions": []}
            structured.append(current)
        else:
            if current is None:
                current = {"title": "Untitled Project", "descriptions": []}
                structured.append(current)
            current["descriptions"].append(cleaned)

    return structured


def _extract_education_and_qualifications(sections):
    edu_lines = sections.get("education", [])
    combined_edu_text = "\n".join(edu_lines) if edu_lines else ""

    if not combined_edu_text:
        return {
            "education_details": "unknown",
            "academic_qualifications": {
                "degree": "unknown",
                "cgpa": "unknown",
                "graduation_year": "unknown",
                "academic_year": "unknown",
            },
        }

    degree_match = _DEGREE_REGEX.search(combined_edu_text)
    cgpa_match = _CGPA_REGEX.search(combined_edu_text)
    year_matches = _GRAD_YEAR_REGEX.findall(combined_edu_text)
    acad_year_match = _ACADEMIC_YEAR_REGEX.search(combined_edu_text)

    cgpa_val = "unknown"
    if cgpa_match:
        try:
            cgpa_val = float(cgpa_match.group(1))
        except ValueError:
            cgpa_val = "unknown"

    grad_year = "unknown"
    if year_matches:
        try:
            grad_year = max(int(y) for y in year_matches)
        except ValueError:
            grad_year = "unknown"

    return {
        "education_details": _clean_list_items(edu_lines),
        "academic_qualifications": {
            "degree": degree_match.group(1) if degree_match else "unknown",
            "cgpa": cgpa_val,
            "graduation_year": grad_year,
            "academic_year": acad_year_match.group(0) if acad_year_match else "unknown",
        },
    }


def _extract_explicit_domain_interests(sections):
    interest_text = " ".join(sections.get("interests", []) + sections.get("summary", []))
    if not interest_text.strip():
        return []

    found = []
    lowered_text = interest_text.lower()
    for domain in _KNOWN_DOMAINS:
        if domain.lower() in lowered_text:
            found.append(domain)
    return found


def _classify_line_context(line, section_name):
    """Determine if a line expresses negation, learning/interest-only intent, or normal section context."""
    if _NEGATION_CUE_REGEX.search(line):
        return "negated"
    if section_name == "interests" or _LEARNING_OR_INTEREST_CUE_REGEX.search(line):
        return "interest_only"
    if section_name in {"experience", "projects", "certifications", "skills"}:
        return section_name
    return "ambiguous"


def _analyze_contextual_skills(sections, user_skills):
    """Extract skills with section-aware and negation/intent-aware provenance."""
    ontology = load_skill_ontology()
    patterns_by_name = {item["name"]: item for item in ontology["compiled_patterns"]}

    section_order = [
        ("experience", "experience"),
        ("projects", "project"),
        ("certifications", "certification"),
        ("skills", "skills_section"),
        ("interests", "interest_only"),
        ("summary", "ambiguous"),
        ("achievements", "ambiguous"),
        ("education", "ambiguous"),
        ("header", "ambiguous"),
    ]

    skill_records = {}

    for sec_key, default_ctx in section_order:
        for raw_line in sections.get(sec_key, []):
            line = raw_line.strip()
            if not line:
                continue

            line_ctx = _classify_line_context(line, sec_key)
            # Extract skills appearing in this specific line.
            line_extracted = extract_ontology_skills(line)["skills"]

            # Defensible activity-based detection for Data Analysis in projects/experience.
            if (
                sec_key in {"projects", "experience"}
                and line_ctx not in {"negated", "interest_only"}
                and "Data Analysis" not in line_extracted
                and _DATA_ANALYSIS_ACTIVITY_REGEX.search(line)
            ):
                line_extracted.append("Data Analysis")

            for skill in line_extracted:
                rec = skill_records.setdefault(
                    skill,
                    {
                        "contexts": [],
                        "negated": False,
                        "interest_only": False,
                        "snippets": [],
                    },
                )
                snippet = line[:140]
                if snippet not in rec["snippets"] and len(rec["snippets"]) < 2:
                    rec["snippets"].append(snippet)

                if line_ctx == "negated":
                    rec["negated"] = True
                elif line_ctx == "interest_only":
                    rec["interest_only"] = True
                elif sec_key in {"experience", "projects", "certifications", "skills"}:
                    if default_ctx not in rec["contexts"]:
                        rec["contexts"].append(default_ctx)
                else:
                    if "unclear" not in rec["contexts"]:
                        rec["contexts"].append("unclear")

    confirmed_skills = []
    interest_only_skills = []
    ambiguous_skills = []
    negated_skills = []
    skills_requiring_confirmation = []
    evidence_entries = []
    skill_provenance = {}

    counts = {
        "experience": 0,
        "project": 0,
        "certification": 0,
        "skills_section": 0,
        "unclear": 0,
    }

    # Preserve canonical ontology order.
    for item in ontology["compiled_patterns"]:
        skill = item["name"]
        rec = skill_records.get(skill)
        if not rec:
            continue

        # Strong positive evidence in experience/projects/certifications/skills overrides negation elsewhere?
        # If no positive context exists and negated is True -> negated.
        positive_contexts = [c for c in rec["contexts"] if c in {"experience", "project", "certification", "skills_section"}]

        if rec["negated"] and not positive_contexts:
            negated_skills.append(skill)
            skill_provenance[skill] = {
                "provenance": "negated",
                "possessed": False,
                "supporting_snippets": rec["snippets"],
            }
            continue

        if not positive_contexts:
            if rec["interest_only"]:
                interest_only_skills.append(skill)
                skill_provenance[skill] = {
                    "provenance": "interest_only",
                    "possessed": False,
                    "supporting_snippets": rec["snippets"],
                }
            else:
                ambiguous_skills.append(skill)
                skills_requiring_confirmation.append(skill)
                skill_provenance[skill] = {
                    "provenance": "ambiguous",
                    "possessed": False,
                    "supporting_snippets": rec["snippets"],
                }
            continue

        # Possessed skill backed by at least one positive resume section.
        confirmed_skills.append(skill)
        primary_type = positive_contexts[0]
        counts[primary_type] += 1
        provenance_label = _PROVENANCE_MAP[primary_type]
        if primary_type == "skills_section":
            skills_requiring_confirmation.append(skill)

        base_score = _EVIDENCE_WEIGHTS[primary_type]
        corroboration_bonus = min(0.05 * (len(positive_contexts) - 1), 0.10)
        evidence_score = round(min(1.0, base_score + corroboration_bonus), 2)

        evidence_entries.append(
            {
                "skill": skill,
                "evidence_type": primary_type,
                "provenance": provenance_label,
                "all_evidence_types": positive_contexts,
                "evidence_score": evidence_score,
                "supporting_snippets": rec["snippets"],
            }
        )
        skill_provenance[skill] = {
            "provenance": provenance_label,
            "possessed": True,
            "evidence_score": evidence_score,
            "supporting_snippets": rec["snippets"],
        }

    # Merge self-reported user skills.
    for u_skill in user_skills:
        if u_skill not in confirmed_skills:
            confirmed_skills.append(u_skill)
            skill_provenance[u_skill] = {
                "provenance": "self_reported",
                "possessed": True,
                "evidence_score": 0.40,
                "supporting_snippets": [],
            }

    # Categorize confirmed possessed skills accurately (including markup_and_styling).
    categorized = {
        "technical_skills": [],
        "soft_skills": [],
        "programming_languages": [],
        "frameworks_and_libraries": [],
        "markup_and_styling": [],
        "databases": [],
        "development_tools": [],
    }
    for skill in confirmed_skills:
        info = ontology["skills_by_lower"].get(skill.lower())
        if not info:
            categorized["technical_skills"].append(skill)
            continue
        cat = info["category"]
        if cat == "soft_skill":
            categorized["soft_skills"].append(skill)
        else:
            categorized["technical_skills"].append(skill)
            if cat == "programming_language":
                categorized["programming_languages"].append(skill)
            elif cat == "framework_library":
                categorized["frameworks_and_libraries"].append(skill)
            elif cat == "markup_styling":
                categorized["markup_and_styling"].append(skill)
            elif cat == "database":
                categorized["databases"].append(skill)
            elif cat in {"tool", "cloud", "devops"}:
                categorized["development_tools"].append(skill)

    return {
        "confirmed_skills": confirmed_skills,
        "categorized_skills": categorized,
        "interest_only_skills": interest_only_skills,
        "ambiguous_skills": ambiguous_skills,
        "negated_skills": negated_skills,
        "skills_requiring_confirmation": skills_requiring_confirmation,
        "skill_provenance": skill_provenance,
        "resume_evidence": {
            "skills": evidence_entries,
            "summary": {
                "total_skills": len(evidence_entries),
                "experience_backed": counts["experience"],
                "project_backed": counts["project"],
                "certification_backed": counts["certification"],
                "skills_section_only": counts["skills_section"],
                "unclear": len(ambiguous_skills),
                "interest_only_excluded": len(interest_only_skills),
                "negated_excluded": len(negated_skills),
            },
            "note": (
                "Evidence scores reflect where skills appear in the resume, not independently verified proficiency. "
                "Interest-only, negated, and ambiguous mentions do not satisfy mandatory skill requirements."
            ),
        },
    }


def analyze_student_profile(resume_text="", user_profile=None):
    """Build a structured student profile with contextual skill provenance."""
    user_profile = user_profile if isinstance(user_profile, dict) else {}
    safe_text = resume_text if isinstance(resume_text, str) else ""

    sections = _split_into_sections(safe_text)

    user_skills_raw = user_profile.get("skills") or []
    user_skills = []
    for raw in user_skills_raw:
        if isinstance(raw, str) and raw.strip():
            norm = normalize_skill_name(raw)
            if norm not in user_skills:
                user_skills.append(norm)

    skill_analysis = _analyze_contextual_skills(sections, user_skills)
    combined_skills = skill_analysis["confirmed_skills"]

    edu_info = _extract_education_and_qualifications(sections)
    structured_projects = _parse_structured_projects(sections.get("projects", []))
    projects = _clean_list_items(sections.get("projects", []))
    experience = _clean_list_items(sections.get("experience", []))
    certifications = _clean_list_items(sections.get("certifications", []))
    achievements = _clean_list_items(sections.get("achievements", []))
    explicit_interests = _extract_explicit_domain_interests(sections)

    ontology = load_skill_ontology()
    domain_counts = {}
    for skill in combined_skills:
        info = ontology["skills_by_lower"].get(skill.lower())
        if info and info["domain"] != "Soft Skills":
            domain_counts[info["domain"]] = domain_counts.get(info["domain"], 0) + 1
    inferred_domains = [
        domain
        for domain, _ in sorted(domain_counts.items(), key=lambda x: x[1], reverse=True)[:3]
    ]

    user_interests = [
        str(i).strip()
        for i in (user_profile.get("interests") or [])
        if isinstance(i, str) and i.strip()
    ]

    missing_information = []
    if edu_info["education_details"] == "unknown":
        missing_information.append("education_details")
    if edu_info["academic_qualifications"]["degree"] == "unknown":
        missing_information.append("degree")
    if edu_info["academic_qualifications"]["cgpa"] == "unknown":
        missing_information.append("cgpa")
    if not projects:
        missing_information.append("projects")
    if not experience:
        missing_information.append("internships_and_work_experience")
    if not certifications:
        missing_information.append("certifications")

    return {
        "skills": combined_skills,
        "confirmed_possessed_skills": combined_skills,
        "declared_skills": [
            s for s, meta in skill_analysis["skill_provenance"].items()
            if meta["provenance"] == "explicitly_declared"
        ],
        "project_supported_skills": [
            s for s, meta in skill_analysis["skill_provenance"].items()
            if meta["provenance"] == "project_supported"
        ],
        "experience_supported_skills": [
            s for s, meta in skill_analysis["skill_provenance"].items()
            if meta["provenance"] == "experience_supported"
        ],
        "interest_only_skills": skill_analysis["interest_only_skills"],
        "ambiguous_skills": skill_analysis["ambiguous_skills"],
        "negated_skills": skill_analysis["negated_skills"],
        "skills_requiring_confirmation": skill_analysis["skills_requiring_confirmation"],
        "skill_provenance": skill_analysis["skill_provenance"],
        "categorized_skills": skill_analysis["categorized_skills"],
        "education_details": edu_info["education_details"],
        "academic_qualifications": edu_info["academic_qualifications"],
        "projects": projects if projects else "unknown",
        "structured_projects": structured_projects if structured_projects else "unknown",
        "internships_and_work_experience": experience if experience else "unknown",
        "certifications": certifications if certifications else "unknown",
        "relevant_achievements": achievements if achievements else "unknown",
        "domain_interests": explicit_interests if explicit_interests else (user_interests if user_interests else "unknown"),
        "provenance": {
            "explicitly_extracted": {
                "skills": [
                    s for s in combined_skills
                    if skill_analysis["skill_provenance"].get(s, {}).get("provenance") != "self_reported"
                ],
                "interest_only_skills": skill_analysis["interest_only_skills"],
                "ambiguous_skills": skill_analysis["ambiguous_skills"],
                "negated_skills": skill_analysis["negated_skills"],
                "domain_interests": explicit_interests,
            },
            "user_provided": {
                "skills": user_skills,
                "education": user_profile.get("education", "unknown"),
                "interests": user_interests,
                "experience_years": user_profile.get("experience_years", "unknown"),
                "preferred_locations": user_profile.get("preferred_locations", "unknown"),
                "preferred_work_mode": user_profile.get("preferred_work_mode", "unknown"),
            },
            "inferred_suggestions": {
                "suggested_domains": inferred_domains,
                "note": "Inferred from confirmed technical skills; not explicitly stated unless listed in domain_interests.",
            },
        },
        "resume_evidence": skill_analysis["resume_evidence"],
        "missing_information": missing_information,
    }
