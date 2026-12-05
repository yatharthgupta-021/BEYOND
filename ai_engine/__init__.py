"""BEYOND AI Engine package.

Exports backward-compatible v1.0 functions and Advanced AI Engine 2.1
career intelligence modules.
"""

from ai_engine.advanced_matcher import (
    classify_recommendation_group,
    filter_recommendations_by_type,
    generate_advanced_explanation,
    get_advanced_recommendations,
    group_and_prioritize_recommendations,
)
from ai_engine.career_recommender import recommend_career_paths
from ai_engine.deadline_analyzer import analyze_catalogue_deadlines, analyze_deadline
from ai_engine.eligibility_checker import check_eligibility, summarize_eligibility
from ai_engine.explanations import generate_explanation
from ai_engine.future_fit import analyze_future_fit_batch, evaluate_future_fit
from ai_engine.matcher import get_recommendations
from ai_engine.opportunity_comparator import compare_opportunities
from ai_engine.profile_analyzer import analyze_student_profile
from ai_engine.recommendation_engine import analyze_student, analyze_student_from_text
from ai_engine.resume_advisor import advise_resume_for_opportunity
from ai_engine.resume_parser import extract_text_from_pdf
from ai_engine.roadmap_generator import generate_learning_roadmap
from ai_engine.semantic_matcher import match_skills_with_ontology
from ai_engine.skill_extractor import extract_skills
from ai_engine.skill_impact import analyze_skill_impact
from ai_engine.skill_ontology import extract_ontology_skills, normalize_skill_name

__all__ = [
    # Basic v1.0 API (preserved)
    "extract_text_from_pdf",
    "extract_skills",
    "get_recommendations",
    "generate_explanation",
    # Advanced v2.1 API
    "analyze_student",
    "analyze_student_from_text",
    "analyze_student_profile",
    "extract_ontology_skills",
    "normalize_skill_name",
    "match_skills_with_ontology",
    "get_advanced_recommendations",
    "filter_recommendations_by_type",
    "classify_recommendation_group",
    "group_and_prioritize_recommendations",
    "generate_advanced_explanation",
    "check_eligibility",
    "summarize_eligibility",
    "analyze_deadline",
    "analyze_catalogue_deadlines",
    "evaluate_future_fit",
    "analyze_future_fit_batch",
    "analyze_skill_impact",
    "recommend_career_paths",
    "generate_learning_roadmap",
    "advise_resume_for_opportunity",
    "compare_opportunities",
]
