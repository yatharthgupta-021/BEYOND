"""Unit tests for the BEYOND basic AI engine."""

import unittest

import pymupdf

from ai_engine.explanations import generate_explanation
from ai_engine.matcher import get_recommendations
from ai_engine.resume_parser import extract_text_from_pdf
from ai_engine.skill_extractor import extract_skills


def _create_sample_pdf_bytes(pages):
    """Create an in-memory PDF from a list of page text strings using PyMuPDF."""
    doc = pymupdf.open()
    try:
        for page_text in pages:
            page = doc.new_page()
            if page_text:
                page.insert_text((72, 72), page_text)
        return doc.tobytes()
    finally:
        doc.close()


class TestResumeParser(unittest.TestCase):
    """Tests for PDF resume text extraction."""

    def test_pdf_text_extraction_single_and_multi_page(self):
        pdf_bytes = _create_sample_pdf_bytes(
            [
                "Rahul Sharma\nSkills: Python, SQL, Machine Learning",
                "Experience: Git, FastAPI, Teamwork",
            ]
        )
        extracted = extract_text_from_pdf(pdf_bytes)
        self.assertIsInstance(extracted, str)
        self.assertIn("Rahul Sharma", extracted)
        self.assertIn("Python", extracted)
        self.assertIn("FastAPI", extracted)

    def test_invalid_and_empty_pdf_handling(self):
        self.assertEqual(extract_text_from_pdf(b"not a valid pdf file"), "")
        self.assertEqual(extract_text_from_pdf(b""), "")
        self.assertEqual(extract_text_from_pdf(None), "")

        blank_pdf = _create_sample_pdf_bytes([""])
        self.assertEqual(extract_text_from_pdf(blank_pdf), "")


class TestSkillExtractor(unittest.TestCase):
    """Tests for keyword and regex skill extraction."""

    def test_skill_extraction_technical_and_soft_skills(self):
        resume_text = (
            "Technical Skills: Python, C++, React, PostgreSQL, Pandas, NumPy, "
            "Scikit-learn, TensorFlow, PyTorch, Flask, GitHub, Microsoft Excel.\n"
            "Soft Skills: Communication, Leadership, Problem Solving, Teamwork."
        )
        skills = extract_skills(resume_text)
        expected = [
            "Python",
            "C++",
            "React",
            "PostgreSQL",
            "Pandas",
            "NumPy",
            "Scikit-learn",
            "TensorFlow",
            "PyTorch",
            "Flask",
            "GitHub",
            "Microsoft Excel",
            "Communication",
            "Leadership",
            "Problem Solving",
            "Teamwork",
        ]
        for skill in expected:
            self.assertIn(skill, skills)

    def test_case_insensitive_matching(self):
        resume_text = "Experienced in python, sql, data analysis, and communication."
        skills = extract_skills(resume_text)
        self.assertEqual(
            skills,
            ["Python", "SQL", "Data Analysis", "Communication"],
        )

    def test_alias_handling(self):
        resume_text = "Worked on ML, DL, AI, JS, sklearn, CPP, Postgres, and Excel."
        skills = extract_skills(resume_text)
        self.assertEqual(
            skills,
            [
                "C++",
                "JavaScript",
                "PostgreSQL",
                "Machine Learning",
                "Deep Learning",
                "Artificial Intelligence",
                "Scikit-learn",
                "Microsoft Excel",
            ],
        )

    def test_duplicate_skill_prevention(self):
        resume_text = (
            "Python developer using PYTHON and python. "
            "Also worked on ML and Machine Learning with JS and JavaScript."
        )
        skills = extract_skills(resume_text)
        self.assertEqual(skills.count("Python"), 1)
        self.assertEqual(skills.count("Machine Learning"), 1)
        self.assertEqual(skills.count("JavaScript"), 1)

    def test_avoids_partial_word_false_matches(self):
        # Should NOT match Java (from JavaScript), Git (from GitHub),
        # C (from C++), ML (from HTML), AI (from email), or JS (from JSON).
        resume_text = "Built HTML templates, JSON APIs, C++ tools on GitHub, and email clients in JavaScript."
        skills = extract_skills(resume_text)
        self.assertIn("C++", skills)
        self.assertIn("JavaScript", skills)
        self.assertIn("HTML", skills)
        self.assertIn("GitHub", skills)
        self.assertNotIn("C", skills)
        self.assertNotIn("Java", skills)
        self.assertNotIn("Git", skills)
        self.assertNotIn("Machine Learning", skills)
        self.assertNotIn("Artificial Intelligence", skills)

    def test_empty_or_no_match_returns_empty_list(self):
        self.assertEqual(extract_skills(""), [])
        self.assertEqual(extract_skills(None), [])
        self.assertEqual(extract_skills("Enjoys painting and photography."), [])


class TestMatcherAndExplanations(unittest.TestCase):
    """Tests for opportunity matching, scoring, sorting, and explanations."""

    def test_match_score_matched_missing_and_exact_output_format(self):
        student = {
            "student_id": 1,
            "name": "Rahul",
            "skills": ["python", "sql", "Machine Learning"],
            "education": "B.Tech",
            "interests": ["AI", "Software Development"],
        }
        opportunities = [
            {
                "id": 101,
                "title": "Python Developer Intern",
                "type": "Internship",
                "description": "Work on Python applications",
                "skills": ["Python", "SQL", "Git"],
                "eligibility": "B.Tech students",
                "deadline": "2026-12-20",
            }
        ]

        results = get_recommendations(student, opportunities)
        self.assertEqual(len(results), 1)
        item = results[0]

        expected_keys = {
            "opportunity_id",
            "title",
            "type",
            "match_score",
            "matched_skills",
            "missing_skills",
            "explanation",
            "deadline",
        }
        self.assertEqual(set(item.keys()), expected_keys)
        self.assertEqual(item["opportunity_id"], 101)
        self.assertEqual(item["title"], "Python Developer Intern")
        self.assertEqual(item["type"], "Internship")
        self.assertEqual(item["match_score"], 67)
        self.assertEqual(item["matched_skills"], ["Python", "SQL"])
        self.assertEqual(item["missing_skills"], ["Git"])
        self.assertEqual(
            item["explanation"],
            "Your profile matches this opportunity in Python and SQL. "
            "You may improve your suitability by learning Git.",
        )
        self.assertEqual(item["deadline"], "2026-12-20")

    def test_recommendation_sorting_highest_first(self):
        student = {"student_id": 2, "name": "Asha", "skills": ["Python", "SQL", "Git"]}
        opportunities = [
            {
                "id": 1,
                "title": "Frontend Intern",
                "type": "Internship",
                "skills": ["HTML", "CSS", "React"],
                "deadline": "2026-12-10",
            },
            {
                "id": 2,
                "title": "Backend Intern",
                "type": "Internship",
                "skills": ["Python", "SQL", "Git"],
                "deadline": "2026-12-15",
            },
            {
                "id": 3,
                "title": "Data Workshop",
                "type": "Workshop",
                "skills": ["Python", "Pandas"],
                "deadline": "2026-12-18",
            },
        ]

        results = get_recommendations(student, opportunities)
        scores = [r["match_score"] for r in results]
        ids = [r["opportunity_id"] for r in results]
        self.assertEqual(scores, [100, 50, 0])
        self.assertEqual(ids, [2, 3, 1])

    def test_empty_student_skills(self):
        student = {"student_id": 3, "name": "Dev", "skills": []}
        opportunities = [
            {
                "id": 201,
                "title": "AI Hackathon",
                "type": "Hackathon",
                "skills": ["Python", "Machine Learning"],
                "deadline": "2026-12-30",
            }
        ]
        results = get_recommendations(student, opportunities)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["match_score"], 0)
        self.assertEqual(results[0]["matched_skills"], [])
        self.assertEqual(results[0]["missing_skills"], ["Python", "Machine Learning"])

    def test_empty_opportunity_list_and_no_required_skills(self):
        student = {"student_id": 1, "name": "Rahul", "skills": ["Python"]}
        self.assertEqual(get_recommendations(student, []), [])
        self.assertEqual(get_recommendations(student, None), [])

        no_skills_opp = [
            {
                "id": 301,
                "title": "Open Orientation",
                "type": "Workshop",
                "skills": [],
                "deadline": "2026-12-25",
            }
        ]
        results = get_recommendations(student, no_skills_opp)
        self.assertEqual(results[0]["match_score"], 0)
        self.assertEqual(results[0]["matched_skills"], [])
        self.assertEqual(results[0]["missing_skills"], [])

    def test_generate_explanation_directly(self):
        text = generate_explanation(["Python", "SQL"], ["Git"], 67)
        self.assertEqual(
            text,
            "Your profile matches this opportunity in Python and SQL. "
            "You may improve your suitability by learning Git.",
        )


if __name__ == "__main__":
    unittest.main()
