"""Unified intelligence interface for BEYOND Advanced AI Engine 2.1."""

import time

import pymupdf

from ai_engine.advanced_matcher import (
    filter_recommendations_by_type,
    get_advanced_recommendations,
    group_and_prioritize_recommendations,
)
from ai_engine.career_recommender import recommend_career_paths
from ai_engine.deadline_analyzer import (
    analyze_catalogue_deadlines,
    analyze_deadline,
    resolve_current_date,
)
from ai_engine.eligibility_checker import check_eligibility, summarize_eligibility
from ai_engine.future_fit import analyze_future_fit_batch
from ai_engine.profile_analyzer import analyze_student_profile
from ai_engine.resume_advisor import advise_resume_for_opportunity
from ai_engine.roadmap_generator import generate_learning_roadmap
from ai_engine.skill_impact import analyze_skill_impact

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 20


def _safe_extract_pdf_with_limits(pdf_bytes):
    """Extract PDF text once with size and page-count safeguards."""
    if not isinstance(pdf_bytes, (bytes, bytearray)) or len(pdf_bytes) == 0:
        return "", ["empty_or_invalid_pdf_input"]

    if len(pdf_bytes) > MAX_PDF_BYTES:
        return "", [f"pdf_exceeds_max_size_bytes:{MAX_PDF_BYTES}"]

    doc = None
    try:
        doc = pymupdf.open(stream=bytes(pdf_bytes), filetype="pdf")
        if doc.page_count == 0:
            return "", ["pdf_has_zero_pages"]

        warnings = []
        pages_to_read = min(doc.page_count, MAX_PDF_PAGES)
        if doc.page_count > MAX_PDF_PAGES:
            warnings.append(f"pdf_truncated_to_max_pages:{MAX_PDF_PAGES}")

        texts = []
        for idx in range(pages_to_read):
            page_text = doc[idx].get_text("text")
            if page_text and page_text.strip():
                texts.append(page_text.strip())

        combined = "\n".join(texts).strip()
        if not combined:
            warnings.append("no_embedded_text_extracted_possible_scanned_pdf")
        return combined, warnings
    except Exception:
        return "", ["invalid_or_corrupted_pdf"]
    finally:
        if doc is not None:
            doc.close()


def analyze_student_from_text(
    resume_text,
    opportunities,
    preferences=None,
    current_date=None,
    _pdf_warnings=None,
):
    """Run the full BEYOND 2.1 analysis pipeline starting from extracted resume text."""
    start_time = time.perf_counter()
    prefs = preferences if isinstance(preferences, dict) else {}
    safe_opps = opportunities if isinstance(opportunities, list) else []
    ref_date = resolve_current_date(current_date)

    daily_hours = float(prefs.get("daily_learning_hours", 2.0))
    readiness_threshold = int(prefs.get("readiness_threshold", 70))
    top_k = prefs.get("top_k")
    category_filter = prefs.get("category")

    # 1. Contextual profile + skill provenance analysis.
    profile = analyze_student_profile(resume_text=resume_text, user_profile=prefs)
    detected_skills = profile["skills"]

    flat_profile = {
        "skills": detected_skills,
        "ambiguous_skills": profile["ambiguous_skills"],
        "education": (
            prefs.get("education")
            if prefs.get("education")
            else profile["academic_qualifications"].get("degree", "unknown")
        ),
        "academic_year": prefs.get(
            "academic_year", profile["academic_qualifications"].get("academic_year", "unknown")
        ),
        "cgpa": prefs.get("cgpa", profile["academic_qualifications"].get("cgpa", "unknown")),
        "graduation_year": prefs.get(
            "graduation_year", profile["academic_qualifications"].get("graduation_year", "unknown")
        ),
        "experience_years": prefs.get("experience_years", "unknown"),
        "interests": (
            prefs.get("interests")
            if prefs.get("interests")
            else (profile["domain_interests"] if profile["domain_interests"] != "unknown" else [])
        ),
        "preferred_locations": prefs.get("preferred_locations", "unknown"),
        "preferred_work_mode": prefs.get("preferred_work_mode", "unknown"),
        "academic_qualifications": profile["academic_qualifications"],
        "projects": profile["projects"],
        "structured_projects": profile["structured_projects"],
        "internships_and_work_experience": profile["internships_and_work_experience"],
        "resume_evidence": profile["resume_evidence"],
        "missing_information": profile["missing_information"],
    }

    # 2. Advanced opportunity matching + eligibility & deadline status.
    all_recs = get_advanced_recommendations(
        flat_profile,
        safe_opps,
        resume_evidence=profile["resume_evidence"],
    )

    opp_by_id = {
        opp.get("id", opp.get("opportunity_id")): opp
        for opp in safe_opps
        if isinstance(opp, dict)
    }
    for rec in all_recs:
        raw_opp = opp_by_id.get(rec["opportunity_id"], {})
        rec["eligibility"] = check_eligibility(flat_profile, raw_opp)
        rec["deadline_status"] = analyze_deadline(
            raw_opp.get("deadline"),
            current_date=ref_date,
            daily_learning_hours=daily_hours,
        )

    # 3. Separate decision & prioritization layer.
    grouped_result = group_and_prioritize_recommendations(
        all_recs, resume_evidence=profile["resume_evidence"]
    )
    active_recs = grouped_result["active_recommendations"]
    eligibility_summary = summarize_eligibility(all_recs)

    filtered_recs = filter_recommendations_by_type(all_recs, category=category_filter, top_k=top_k)
    filtered_active = filter_recommendations_by_type(active_recs, category=category_filter, top_k=top_k)

    internship_ids = [r["opportunity_id"] for r in filter_recommendations_by_type(active_recs, category="internships", top_k=top_k)]
    job_ids = [r["opportunity_id"] for r in filter_recommendations_by_type(active_recs, category="jobs", top_k=top_k)]
    other_ids = [r["opportunity_id"] for r in filter_recommendations_by_type(active_recs, category="other", top_k=top_k)]

    # 4. Career path discovery with domain/role-specific mapping.
    career_paths = recommend_career_paths(
        detected_skills,
        opportunities=safe_opps,
        student_profile=flat_profile,
        current_date=ref_date,
        top_k=5,
    )

    # 5. Opportunity Unlock Engine.
    unlock_analysis = analyze_skill_impact(
        flat_profile,
        safe_opps,
        readiness_threshold=readiness_threshold,
        current_date=ref_date,
        daily_learning_hours=daily_hours,
        top_k=8,
    )
    top_skills_to_learn = [
        item["skill"] for item in unlock_analysis.get("single_skill_impacts", [])[:5]
    ]

    # 6. Bounded Future-Fit analysis on top active opportunities.
    top_opps_for_future_fit = [
        opp_by_id[r["opportunity_id"]]
        for r in filtered_active[:5]
        if r["opportunity_id"] in opp_by_id
    ]
    future_fit = analyze_future_fit_batch(
        detected_skills,
        top_opps_for_future_fit,
        current_date=ref_date,
        config={"daily_learning_hours": daily_hours},
        top_k=5,
    )

    # 7. Deadline-aware insights.
    deadline_insights = analyze_catalogue_deadlines(
        safe_opps,
        current_date=ref_date,
        daily_learning_hours=daily_hours,
    )

    # 8. Multi-mode deadline-aware learning roadmaps.
    roadmap_upcoming = generate_learning_roadmap(
        detected_skills,
        skill_impact_analysis=unlock_analysis,
        career_paths=career_paths,
        daily_learning_hours=daily_hours,
        mode="upcoming_deadlines",
        opportunities=safe_opps,
        current_date=ref_date,
    )
    roadmap_general = generate_learning_roadmap(
        detected_skills,
        skill_impact_analysis=unlock_analysis,
        career_paths=career_paths,
        daily_learning_hours=daily_hours,
        mode="general_long_term",
        current_date=ref_date,
    )

    # 9. Resume advisor for top actionable opportunity.
    top_for_advice = filtered_active[0] if filtered_active else (filtered_recs[0] if filtered_recs else None)
    resume_suggestions = (
        advise_resume_for_opportunity(flat_profile, opp_by_id[top_for_advice["opportunity_id"]])
        if top_for_advice and top_for_advice["opportunity_id"] in opp_by_id
        else None
    )

    limitations = list(_pdf_warnings or [])
    for missing_field in profile["missing_information"]:
        limitations.append(f"missing_profile_field:{missing_field}")

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

    return {
        "engine_version": "2.1.0",
        "student_profile": profile,
        "detected_skills": detected_skills,
        "skill_provenance": {
            "confirmed_possessed_skills": profile["confirmed_possessed_skills"],
            "declared_skills": profile["declared_skills"],
            "project_supported_skills": profile["project_supported_skills"],
            "experience_supported_skills": profile["experience_supported_skills"],
            "interest_only_skills": profile["interest_only_skills"],
            "ambiguous_skills": profile["ambiguous_skills"],
            "negated_skills": profile["negated_skills"],
            "skills_requiring_confirmation": profile["skills_requiring_confirmation"],
        },
        "resume_evidence": profile["resume_evidence"],
        "active_recommendations": filtered_active,
        "recommendation_groups": {
            k: [r["opportunity_id"] for r in v]
            for k, v in grouped_result["groups"].items()
        },
        "recommendations": filtered_recs,
        "internship_recommendations": internship_ids,
        "job_recommendations": job_ids,
        "other_opportunity_recommendations": other_ids,
        "eligibility_summary": eligibility_summary,
        "career_paths": career_paths,
        "top_skills_to_learn": top_skills_to_learn,
        "opportunity_unlock_analysis": unlock_analysis,
        "future_fit_analysis": future_fit,
        "deadline_insights": deadline_insights,
        "learning_roadmap": roadmap_upcoming if roadmap_upcoming["stages"] else roadmap_general,
        "roadmap_modes": {
            "upcoming_deadlines": roadmap_upcoming,
            "general_long_term": roadmap_general,
        },
        "resume_improvement_suggestions": resume_suggestions,
        "processing_time_ms": elapsed_ms,
        "limitations_and_missing_information": limitations,
    }


def analyze_student(pdf_bytes, opportunities, preferences=None, current_date=None):
    """Unified entry point: parse PDF bytes once and run full BEYOND 2.1 analysis."""
    resume_text, pdf_warnings = _safe_extract_pdf_with_limits(pdf_bytes)
    return analyze_student_from_text(
        resume_text=resume_text,
        opportunities=opportunities,
        preferences=preferences,
        current_date=current_date,
        _pdf_warnings=pdf_warnings,
    )
