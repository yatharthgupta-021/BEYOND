"""Comprehensive unit and integration tests for BEYOND Advanced AI Engine 2.0."""

import json
import time
import unittest

import pymupdf

from ai_engine import (
    advise_resume_for_opportunity,
    analyze_deadline,
    analyze_skill_impact,
    analyze_student,
    analyze_student_profile,
    check_eligibility,
    evaluate_future_fit,
    extract_ontology_skills,
    extract_skills,
    generate_learning_roadmap,
    get_advanced_recommendations,
    get_recommendations,
    match_skills_with_ontology,
    recommend_career_paths,
)
from ai_engine.skill_ontology import get_all_skills, load_skill_ontology, validate_skill_knowledge


def _make_pdf_bytes(text):
    """Create an in-memory PDF from fictional resume text."""
    doc = pymupdf.open()
    try:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
        return doc.tobytes()
    finally:
        doc.close()


FICTIONAL_RESUME = """
Aarav Verma
Career Objective:
Interested in Machine Learning and Backend Development.

Education:
B.Tech in Computer Science, 2027, CGPA: 8.4/10, 3rd year

Skills:
Python, SQL, ML, JS, FastAPI, Git, Teamwork, Communication

Projects:
- Student Hub API: Built REST APIs using FastAPI and PostgreSQL with unit testing.
- ML Predictor: Trained Scikit-learn classification models in Python using Pandas and NumPy.

Internships:
- Software Intern at Acme Labs: Wrote Python scripts and SQL queries for ETL reporting.

Certifications:
- AWS Cloud Practitioner Essentials
"""


class TestAdvancedAIEngine(unittest.TestCase):
    """Tests covering all BEYOND 2.0 modules, edge cases, and backward compatibility."""

    def test_01_skill_ontology_count_and_validation(self):
        skills = get_all_skills()
        self.assertGreaterEqual(len(skills), 150)
        self.assertLessEqual(len(skills), 250)
        # Validate no duplicate aliases or conflicting mappings.
        ontology = load_skill_ontology()
        self.assertIn("python", ontology["skills_by_lower"])
        with self.assertRaises(ValueError):
            validate_skill_knowledge(
                {
                    "skills": [
                        {"name": "SkillA", "aliases": ["dup"]},
                        {"name": "SkillB", "aliases": ["dup"]},
                    ]
                }
            )

    def test_02_expanded_aliases_and_false_positive_prevention(self):
        text = (
            "Worked with k8s, gcp, drf, tf, sklearn, ts, postgres, a11y, "
            "and built HTML templates, JSON APIs, C++ services on GitHub, and email tools in JavaScript. Ready to go."
        )
        res = extract_ontology_skills(text)
        skills = res["skills"]
        for expected in [
            "Kubernetes",
            "Google Cloud Platform",
            "Django",
            "TensorFlow",
            "Scikit-learn",
            "TypeScript",
            "PostgreSQL",
            "Web Accessibility",
            "C++",
            "JavaScript",
            "HTML",
            "GitHub",
        ]:
            self.assertIn(expected, skills)

        for forbidden in ["C", "Java", "Git", "Go", "Machine Learning", "Artificial Intelligence"]:
            self.assertNotIn(forbidden, skills)

    def test_03_profile_analyzer_missing_info_and_no_fabrication(self):
        sparse_profile = analyze_student_profile("Skills:\nPython, SQL")
        self.assertEqual(sparse_profile["education_details"], "unknown")
        self.assertEqual(sparse_profile["academic_qualifications"]["degree"], "unknown")
        self.assertEqual(sparse_profile["academic_qualifications"]["cgpa"], "unknown")
        self.assertEqual(sparse_profile["projects"], "unknown")
        self.assertEqual(sparse_profile["internships_and_work_experience"], "unknown")
        self.assertEqual(sparse_profile["certifications"], "unknown")
        self.assertIn("education_details", sparse_profile["missing_information"])

    def test_04_resume_evidence_integrity(self):
        profile = analyze_student_profile(FICTIONAL_RESUME)
        evidence_map = {
            e["skill"]: e for e in profile["resume_evidence"]["skills"]
        }
        self.assertEqual(evidence_map["Python"]["evidence_type"], "experience")
        self.assertEqual(evidence_map["PostgreSQL"]["evidence_type"], "project")
        self.assertEqual(evidence_map["AWS"]["evidence_type"], "certification")
        self.assertEqual(evidence_map["Communication"]["evidence_type"], "skills_section")
        self.assertTrue(len(evidence_map["PostgreSQL"]["supporting_snippets"]) >= 1)
        self.assertIn("FastAPI", evidence_map["PostgreSQL"]["supporting_snippets"][0])

    def test_05_mandatory_vs_preferred_and_related_skills(self):
        # Student has React (related to Next.js), but NOT Next.js itself.
        match = match_skills_with_ontology(["React", "Python"], ["Python", "Next.js"])
        self.assertEqual(match["matched_skills"], ["Python"])
        self.assertEqual(match["missing_skills"], ["Next.js"])
        self.assertEqual(len(match["related_skill_suggestions"]), 1)
        self.assertEqual(match["related_skill_suggestions"][0]["missing_skill"], "Next.js")

        # Duplicate requirements & zero-score / missing optional fields.
        recs = get_advanced_recommendations(
            {"skills": ["Python", "React"]},
            [
                {
                    "id": 1,
                    "title": "Frontend Role",
                    "type": "Full-time job",
                    "skills": ["Python", "python", "Next.js"],
                    "preferred_skills": ["React"],
                },
                {
                    "id": 2,
                    "title": "Unrelated Role",
                    "type": "Workshop",
                    "skills": ["Docker", "Kubernetes"],
                },
                {
                    "id": 3,
                    "title": "No Skills Listed",
                    "type": "Scholarship",
                },
            ],
        )
        self.assertEqual(recs[0]["opportunity_id"], 1)
        self.assertEqual(recs[0]["match_score"], 50)
        self.assertEqual(recs[0]["preferred_matched_skills"], ["React"])
        self.assertEqual(recs[2]["match_score"], 0)

    def test_06_eligibility_checker_statuses(self):
        student = {
            "skills": ["Python", "SQL", "Machine Learning"],
            "education": "B.Tech",
            "cgpa": 8.4,
            "graduation_year": 2027,
            "academic_year": "3rd year",
            "experience_years": 0,
        }
        eligible_opp = {
            "id": 1,
            "education": "B.Tech",
            "min_cgpa": 7.5,
            "graduation_year": 2027,
        }
        not_eligible_opp = {
            "id": 2,
            "education": "B.Tech",
            "min_cgpa": 9.0,
        }
        unknown_opp = {
            "id": 3,
            "education": "B.Tech",
            "other_mandatory_criteria": ["Must hold active national scholarship"],
        }
        no_criteria_opp = {"id": 4, "title": "Open Hackathon"}

        self.assertEqual(check_eligibility(student, eligible_opp)["status"], "eligible")
        self.assertEqual(check_eligibility(student, not_eligible_opp)["status"], "not_eligible")
        self.assertEqual(check_eligibility(student, unknown_opp)["status"], "unknown")
        self.assertEqual(check_eligibility(student, no_criteria_opp)["status"], "unknown")

    def test_07_deadline_analyzer_expired_missing_and_valid(self):
        expired = analyze_deadline("2026-12-01", current_date="2026-12-05")
        self.assertTrue(expired["is_expired"])
        self.assertEqual(expired["status"], "expired")

        missing = analyze_deadline("", current_date="2026-12-05")
        self.assertEqual(missing["status"], "missing")
        self.assertIsNone(missing["days_remaining"])

        valid = analyze_deadline(
            "2026-12-20",
            current_date="2026-12-05",
            estimated_learning_hours=20,
            daily_learning_hours=2.0,
        )
        self.assertEqual(valid["days_remaining"], 15)
        self.assertTrue(valid["fits_available_time"])

    def test_08_future_fit_and_prerequisites(self):
        opp = {
            "id": 10,
            "title": "DevOps Intern",
            "skills": ["Python", "Docker", "Kubernetes"],
            "deadline": "2026-12-20",
        }
        ff = evaluate_future_fit(["Python"], opp, current_date="2026-12-05")
        self.assertEqual(ff["current_required_coverage"], 33)
        self.assertEqual(ff["potential_skill_coverage"], 100)
        self.assertIn("Linux", ff["prerequisite_skills"])
        self.assertEqual(ff["preparation_status"], "Longer-term opportunity")

        # Arbitrary skill simulation
        ff_partial = evaluate_future_fit(
            ["Python"], opp, simulated_skills=["Docker"], current_date="2026-12-05"
        )
        self.assertEqual(ff_partial["potential_skill_coverage"], 67)

    def test_09_opportunity_unlock_engine(self):
        student = {"skills": ["Python", "SQL"]}
        opps = [
            {"id": 1, "title": "A", "skills": ["Python", "SQL", "Docker"], "deadline": "2026-12-30"},
            {"id": 2, "title": "B", "skills": ["Python", "SQL", "Docker"], "deadline": "2026-12-30"},
            {"id": 3, "title": "C", "skills": ["Python", "FastAPI"], "deadline": "2026-12-30"},
        ]
        impact = analyze_skill_impact(student, opps, readiness_threshold=70, current_date="2026-12-05")
        top = impact["single_skill_impacts"][0]
        self.assertEqual(top["skill"], "Docker")
        self.assertEqual(top["improved_opportunities_count"], 2)
        self.assertEqual(top["crossing_readiness_threshold_count"], 2)
        self.assertEqual(set(top["affected_opportunity_ids"]), {1, 2})
        self.assertTrue(len(impact["skill_combinations"]) >= 1)

    def test_10_career_roadmap_and_advisor(self):
        careers = recommend_career_paths(["Python", "SQL", "FastAPI", "Git"], top_k=5)
        self.assertGreaterEqual(len(careers), 1)
        self.assertEqual(careers[0]["role_name"], "Python Developer")

        roadmap = generate_learning_roadmap(["Python"], career_paths=careers)
        self.assertGreater(roadmap["total_estimated_hours"], 0)
        self.assertTrue(len(roadmap["stages"]) >= 1)

        profile = analyze_student_profile(FICTIONAL_RESUME)
        advice = advise_resume_for_opportunity(
            profile,
            {"id": 99, "title": "Backend Intern", "skills": ["Python", "FastAPI", "Docker"]},
        )
        self.assertIn("Docker", advice["missing_required_skills"])
        self.assertNotIn("ATS score", advice["note"].replace("not an official ATS score", ""))

    def test_11_unified_interface_json_serializable_and_invalid_pdf(self):
        pdf_bytes = _make_pdf_bytes(FICTIONAL_RESUME)
        opps = [
            {
                "id": 101,
                "title": "ML Intern",
                "type": "Internship",
                "skills": ["Python", "Machine Learning", "Docker"],
                "preferred_skills": ["FastAPI"],
                "education": "B.Tech",
                "min_cgpa": 7.5,
                "deadline": "2026-12-25",
            },
            {
                "id": 102,
                "title": "Backend Engineer",
                "type": "Full-time job",
                "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
                "deadline": "2026-12-28",
            },
        ]
        result = analyze_student(pdf_bytes, opps, current_date="2026-12-05")
        serialized = json.dumps(result)
        self.assertIsInstance(serialized, str)
        self.assertEqual(result["internship_recommendations"], [101])
        self.assertEqual(result["job_recommendations"], [102])

        # Invalid PDF must not crash and must return valid JSON-serializable output.
        bad_result = analyze_student(b"corrupted-bytes", opps, current_date="2026-12-05")
        self.assertIn("invalid_or_corrupted_pdf", bad_result["limitations_and_missing_information"])
        json.dumps(bad_result)

    def test_12_backward_compatibility_and_large_dataset_speed(self):
        basic = get_recommendations(
            {"skills": ["Python", "SQL"]},
            [{"id": 1, "title": "Dev", "type": "Internship", "skills": ["Python", "SQL", "Git"], "deadline": "2026-12-20"}],
        )
        self.assertEqual(basic[0]["match_score"], 67)
        self.assertEqual(extract_skills("Python and ML"), ["Python", "Machine Learning"])

        # Synthetic 500-opportunity benchmark check inside test suite.
        synthetic_opps = [
            {
                "id": i,
                "title": f"Opportunity {i}",
                "type": "Internship" if i % 2 == 0 else "Hackathon",
                "skills": ["Python", "SQL", "Docker", "Git"][:(i % 4) + 1],
                "deadline": "2026-12-30",
            }
            for i in range(500)
        ]
        pdf_bytes = _make_pdf_bytes(FICTIONAL_RESUME)
        t0 = time.perf_counter()
        res = analyze_student(pdf_bytes, synthetic_opps, current_date="2026-12-05")
        elapsed = time.perf_counter() - t0
        self.assertEqual(len(res["recommendations"]), 500)
        self.assertLess(elapsed, 3.0)


if __name__ == "__main__":
    unittest.main()
