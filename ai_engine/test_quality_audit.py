"""Independent quality audit tests for BEYOND Advanced AI Engine 2.0."""

import copy
import json
import unittest

from ai_engine import (
    analyze_deadline,
    analyze_skill_impact,
    analyze_student,
    analyze_student_from_text,
    analyze_student_profile,
    check_eligibility,
    evaluate_future_fit,
    filter_recommendations_by_type,
    get_advanced_recommendations,
    get_recommendations,
    match_skills_with_ontology,
)


class TestQualityAudit(unittest.TestCase):
    """Independent mathematical and behavioral verification of the AI engine."""

    def test_adding_required_vs_unrelated_skill_coverage(self):
        opps = [
            {"id": 1, "title": "Backend", "type": "Internship", "skills": ["Python", "SQL", "Git", "Docker"]}
        ]
        base = get_recommendations({"skills": ["Python"]}, opps)[0]["match_score"]
        self.assertEqual(base, 25)  # 1 / 4 = 25%

        with_req = get_recommendations({"skills": ["Python", "SQL"]}, opps)[0]["match_score"]
        self.assertEqual(with_req, 50)  # 2 / 4 = 50%
        self.assertGreaterEqual(with_req, base)

        with_unrelated = get_recommendations({"skills": ["Python", "Figma", "Photoshop"]}, opps)[0]["match_score"]
        self.assertEqual(with_unrelated, base)

    def test_related_skills_do_not_satisfy_mandatory_requirements(self):
        # PostgreSQL is related to MySQL, React is related to Next.js,
        # but neither satisfies the mandatory requirement.
        res = match_skills_with_ontology(["PostgreSQL", "React"], ["MySQL", "Next.js"])
        self.assertEqual(res["matched_skills"], [])
        self.assertEqual(res["missing_skills"], ["MySQL", "Next.js"])
        self.assertEqual(len(res["related_skill_suggestions"]), 2)

        recs = get_advanced_recommendations(
            {"skills": ["PostgreSQL", "React"]},
            [{"id": 1, "title": "Role", "type": "Internship", "skills": ["MySQL", "Next.js"]}],
        )
        self.assertEqual(recs[0]["match_score"], 0)

    def test_future_simulation_does_not_mutate_original_profile(self):
        original_skills = ["Python", "SQL"]
        snapshot = copy.deepcopy(original_skills)
        opp = {"id": 10, "title": "ML Intern", "skills": ["Python", "SQL", "Docker", "Git"], "deadline": "2027-01-15"}

        ff = evaluate_future_fit(original_skills, opp, simulated_skills=["Docker", "Git"], current_date="2026-12-05")
        self.assertEqual(ff["current_required_coverage"], 50)
        self.assertEqual(ff["potential_skill_coverage"], 100)
        self.assertEqual(original_skills, snapshot)

    def test_opportunity_unlock_counts_match_independent_calculation(self):
        student = {"skills": ["Python"]}
        opps = [
            {"id": 1, "title": "O1", "skills": ["Python", "Git"], "deadline": "2027-01-10"},       # 50% -> 100% with Git (+50, crosses 70)
            {"id": 2, "title": "O2", "skills": ["Python", "SQL", "Git"], "deadline": "2027-01-10"}, # 33% -> 67% with Git (+34, does NOT cross 70)
            {"id": 3, "title": "O3", "skills": ["Python", "Docker", "Linux"], "deadline": "2027-01-10"}, # 33% -> 67% with Docker (+34)
        ]
        impact = analyze_skill_impact(student, opps, readiness_threshold=70, current_date="2026-12-05")
        by_skill = {item["skill"]: item for item in impact["single_skill_impacts"]}

        self.assertEqual(by_skill["Git"]["improved_opportunities_count"], 2)
        self.assertEqual(by_skill["Git"]["crossing_readiness_threshold_count"], 1)
        self.assertEqual(set(by_skill["Git"]["affected_opportunity_ids"]), {1, 2})
        self.assertAlmostEqual(by_skill["Git"]["average_score_improvement"], 42.0, places=2)

    def test_expired_opportunities_identified(self):
        dl = analyze_deadline("2026-11-30", current_date="2026-12-05")
        self.assertTrue(dl["is_expired"])
        self.assertEqual(dl["days_remaining"], -5)
        self.assertEqual(dl["status"], "expired")

    def test_eligibility_not_inferred_from_high_skill_score(self):
        student = {"skills": ["Python", "SQL", "Machine Learning"], "education": "B.Tech", "cgpa": 8.0}
        opp = {
            "id": 99,
            "title": "High Match Ineligible",
            "type": "Internship",
            "skills": ["Python", "SQL", "Machine Learning"],
            "education": "M.Tech",
            "min_cgpa": 9.0,
        }
        rec = get_advanced_recommendations(student, [opp])[0]
        elig = check_eligibility(student, opp)
        self.assertEqual(rec["match_score"], 100)
        self.assertEqual(elig["status"], "not_eligible")

    def test_different_profiles_produce_different_rankings(self):
        opps = [
            {"id": 1, "title": "Frontend", "type": "Internship", "skills": ["HTML", "CSS", "React"]},
            {"id": 2, "title": "Data", "type": "Internship", "skills": ["Python", "Pandas", "SQL"]},
        ]
        fe_recs = get_advanced_recommendations({"skills": ["HTML", "CSS", "React"]}, opps)
        data_recs = get_advanced_recommendations({"skills": ["Python", "Pandas", "SQL"]}, opps)
        self.assertEqual(fe_recs[0]["opportunity_id"], 1)
        self.assertEqual(data_recs[0]["opportunity_id"], 2)

    def test_internship_and_job_filters(self):
        recs = [
            {"opportunity_id": 1, "type": "Internship"},
            {"opportunity_id": 2, "type": "Research internship"},
            {"opportunity_id": 3, "type": "Full-time job"},
            {"opportunity_id": 4, "type": "Part-time job"},
            {"opportunity_id": 5, "type": "Hackathon"},
        ]
        self.assertEqual([r["opportunity_id"] for r in filter_recommendations_by_type(recs, "internships")], [1, 2])
        self.assertEqual([r["opportunity_id"] for r in filter_recommendations_by_type(recs, "jobs")], [3, 4])
        self.assertEqual([r["opportunity_id"] for r in filter_recommendations_by_type(recs, "other")], [5])

    def test_missing_info_not_fabricated_and_json_serializable(self):
        profile = analyze_student_profile("Name: Test Student\nSkills: Python")
        self.assertEqual(profile["education_details"], "unknown")
        self.assertEqual(profile["certifications"], "unknown")
        self.assertEqual(profile["internships_and_work_experience"], "unknown")

        result = analyze_student_from_text("Skills: Python", [{"id": 1, "title": "Role", "type": "Internship", "skills": ["Python"]}])
        serialized = json.dumps(result)
        self.assertIsInstance(serialized, str)

    def test_consistency_duplicates_and_invalid_inputs(self):
        opps = [
            {"id": 1, "title": "A", "type": "Internship", "skills": ["python", "Python", "ML"]},
            {"id": 1, "title": "A_dup_id", "type": "Internship", "skills": ["SQL"]},
        ]
        r1 = analyze_student_from_text("Skills: Python, Machine Learning", opps, current_date="2026-12-05")
        r2 = analyze_student_from_text("Skills: Python, Machine Learning", opps, current_date="2026-12-05")
        # Ignore processing_time_ms when checking deterministic output equality.
        r1.pop("processing_time_ms", None)
        r2.pop("processing_time_ms", None)
        self.assertEqual(r1, r2)
        self.assertEqual(r1["recommendations"][0]["match_score"], 100)

        # Invalid inputs must not raise unhandled exceptions.
        bad = analyze_student(None, None, preferences="invalid", current_date=None)
        self.assertEqual(bad["recommendations"], [])


if __name__ == "__main__":
    unittest.main()
