"""Independent regression tests for BEYOND Advanced AI Engine 2.1 repairs."""

import copy
import json
import unittest

from ai_engine import (
    advise_resume_for_opportunity,
    analyze_skill_impact,
    analyze_student_from_text,
    analyze_student_profile,
    check_eligibility,
    compare_opportunities,
    extract_skills,
    generate_learning_roadmap,
    get_recommendations,
    recommend_career_paths,
)


class TestRegressionV21(unittest.TestCase):
    """Regression suite verifying all BEYOND 2.1 targeted repairs."""

    def test_01_interest_only_and_negated_statements_not_possessed(self):
        text = """
        Summary:
        Interested in Artificial Intelligence.
        Currently learning React.
        Planning to study Docker.
        No experience with Kubernetes.

        Projects:
        Built a backend service
        - Developed a FastAPI application in Python.
        """
        profile = analyze_student_profile(text)
        self.assertIn("Python", profile["skills"])
        self.assertIn("FastAPI", profile["skills"])
        self.assertNotIn("Artificial Intelligence", profile["skills"])
        self.assertNotIn("React", profile["skills"])
        self.assertNotIn("Docker", profile["skills"])
        self.assertNotIn("Kubernetes", profile["skills"])
        self.assertIn("Artificial Intelligence", profile["interest_only_skills"])
        self.assertIn("React", profile["interest_only_skills"])
        self.assertIn("Kubernetes", profile["negated_skills"])

        # Original v1.0 extract_skills remains backward-compatible.
        self.assertIn("Python", extract_skills("Python and ML"))

    def test_02_declared_vs_project_evidence_and_html_css_categorization(self):
        text = """
        Skills:
        HTML, CSS, NumPy

        Projects:
        Portfolio Site
        - Built responsive pages using HTML and CSS.
        """
        profile = analyze_student_profile(text)
        self.assertIn("HTML", profile["project_supported_skills"])
        self.assertIn("NumPy", profile["declared_skills"])
        self.assertIn("HTML", profile["categorized_skills"]["markup_and_styling"])
        self.assertIn("CSS", profile["categorized_skills"]["markup_and_styling"])
        self.assertNotIn("HTML", profile["categorized_skills"]["frameworks_and_libraries"])
        self.assertNotIn("CSS", profile["categorized_skills"]["frameworks_and_libraries"])

    def test_03_active_recommendations_exclude_ineligible_and_expired(self):
        opps = [
            {
                "id": 1,
                "title": "Ineligible High Match",
                "type": "Internship",
                "skills": ["Python", "SQL"],
                "education": "M.Tech",
                "min_cgpa": 9.5,
                "deadline": "2027-01-20",
            },
            {
                "id": 2,
                "title": "Expired High Match",
                "type": "Internship",
                "skills": ["Python", "SQL"],
                "education": "B.Tech",
                "deadline": "2026-11-01",
            },
            {
                "id": 3,
                "title": "Actionable Eligible",
                "type": "Internship",
                "skills": ["Python", "SQL", "Git"],
                "education": "B.Tech",
                "min_cgpa": 7.0,
                "deadline": "2027-01-15",
            },
        ]
        res = analyze_student_from_text(
            "Education:\nB.Tech CGPA: 8.4\nSkills:\nPython, SQL",
            opps,
            current_date="2026-12-05",
        )
        active_ids = [r["opportunity_id"] for r in res["active_recommendations"]]
        self.assertEqual(active_ids, [3])
        self.assertEqual(res["recommendation_groups"]["currently_ineligible"], [1])
        self.assertEqual(res["recommendation_groups"]["expired"], [2])
        self.assertEqual(res["recommendation_groups"]["prepare_and_apply"], [3])

    def test_04_career_mapping_avoids_unrelated_java_backend(self):
        opps = [
            {
                "id": 1004,
                "title": "Java Backend Engineering Intern",
                "type": "Internship",
                "domain": "Software Engineering",
                "skills": ["Java", "Spring Boot", "SQL", "Git"],
                "deadline": "2027-01-05",
            },
            {
                "id": 1009,
                "title": "Data Analytics Intern",
                "type": "Internship",
                "domain": "Data Analytics",
                "skills": ["Python", "SQL", "Pandas", "Data Analysis"],
                "deadline": "2026-12-22",
            },
        ]
        careers = recommend_career_paths(
            ["Python", "SQL", "Pandas", "Data Analysis"],
            opportunities=opps,
            current_date="2026-12-05",
            top_k=10,
        )
        da = next(c for c in careers if c["role_name"] == "Data Analyst")
        da_ids = [o["opportunity_id"] for o in da["relevant_opportunities"]]
        self.assertIn(1009, da_ids)
        self.assertNotIn(1004, da_ids)

    def test_05_opportunity_unlock_prerequisites_and_cycle_safety(self):
        # Docker requires Linux (20h) + Docker (20h) = 40h when student lacks Linux.
        opps = [
            {"id": 1, "title": "DevOps", "skills": ["Python", "Docker"], "deadline": "2027-01-20"}
        ]
        impact = analyze_skill_impact({"skills": ["Python"]}, opps, current_date="2026-12-05")
        docker_item = next(i for i in impact["single_skill_impacts"] if i["skill"] == "Docker")
        self.assertEqual(docker_item["skill_prerequisites"], ["Linux"])
        self.assertEqual(docker_item["estimated_learning_hours"], 40)

    def test_06_deadline_aware_roadmap_modes_and_ready_apply_now(self):
        opp_ready = {"id": 1, "title": "Python Intern", "skills": ["Python", "SQL"], "deadline": "2026-12-20"}
        rm_ready = generate_learning_roadmap(
            ["Python", "SQL"],
            mode="selected_opportunity",
            target_opportunity=opp_ready,
            current_date="2026-12-05",
        )
        self.assertTrue(rm_ready["apply_immediately_recommended"])
        self.assertEqual(rm_ready["total_estimated_hours"], 0)

        rm_budget = generate_learning_roadmap(
            ["Python"],
            skill_impact_analysis={
                "single_skill_impacts": [
                    {"skill": "Git", "estimated_learning_hours": 10, "improved_required_opportunities_count": 3},
                    {"skill": "React", "estimated_learning_hours": 28, "improved_required_opportunities_count": 2},
                ]
            },
            mode="budget_max_impact",
            time_budget_hours=15,
        )
        budget_skills = [s["skill"] for st in rm_budget["stages"] for s in st["skills"]]
        self.assertEqual(budget_skills, ["Git"])

    def test_07_eligibility_evaluates_all_criteria_even_on_early_failure(self):
        student = {"education": "B.Tech", "cgpa": 8.0}
        opp = {"education": "M.Tech", "min_cgpa": 9.0, "graduation_year": 2026}
        elig = check_eligibility(student, opp)
        self.assertEqual(elig["status"], "not_eligible")
        self.assertEqual(len(elig["unmet_requirements"]), 2)
        self.assertIn("graduation_year", elig["criteria_unevaluable"])

    def test_08_intelligent_comparison_prioritizes_actionable_1009_over_1008(self):
        opp_1008 = {
            "id": 1008,
            "title": "M.Tech AI Research & ML Intern",
            "type": "Internship",
            "skills": ["Python", "Machine Learning", "Pandas", "NumPy", "SQL"],
            "education": "M.Tech",
            "min_cgpa": 9.2,
            "deadline": "2027-01-18",
        }
        opp_1009 = {
            "id": 1009,
            "title": "Data Analytics Intern",
            "type": "Internship",
            "skills": ["Python", "SQL", "Pandas", "Data Analysis", "Microsoft Excel"],
            "education": "B.Tech",
            "min_cgpa": 7.0,
            "deadline": "2026-12-22",
        }
        student = {
            "skills": ["Python", "Machine Learning", "Pandas", "NumPy", "SQL", "Data Analysis", "Microsoft Excel"],
            "education": "B.Tech",
            "cgpa": 8.4,
        }
        comp = compare_opportunities(opp_1008, opp_1009, student, current_date="2026-12-05")
        self.assertEqual(comp["immediate_application_priority"], 1009)
        self.assertEqual(comp["long_term_alternative"], 1008)

    def test_09_resume_advisor_project_titles_and_profile_isolation(self):
        text = """
        Skills:
        Python, NumPy

        Projects:
        Student Performance Analysis
        - Analysed academic records using Python and Pandas.
        """
        snapshot = copy.deepcopy(text)
        profile = analyze_student_profile(text)
        self.assertEqual(profile["structured_projects"][0]["title"], "Student Performance Analysis")

        advice = advise_resume_for_opportunity(
            profile,
            {"id": 1, "title": "Data Intern", "skills": ["Python", "SQL"], "preferred_skills": ["Power BI"]},
        )
        self.assertIn("Power BI", advice["missing_preferred_skills"])
        self.assertTrue(len(advice["conditional_bullet_examples"]) >= 1)
        self.assertEqual(text, snapshot)

        # JSON serializable + v1.0 contract unchanged.
        full = analyze_student_from_text(text, [{"id": 1, "title": "Data Intern", "type": "Internship", "skills": ["Python", "SQL"]}], current_date="2026-12-05")
        json.dumps(full)
        v1 = get_recommendations({"skills": ["Python"]}, [{"id": 1, "title": "Dev", "type": "Internship", "skills": ["Python", "SQL"], "deadline": "2026-12-20"}])
        self.assertEqual(v1[0]["match_score"], 50)


if __name__ == "__main__":
    unittest.main()
