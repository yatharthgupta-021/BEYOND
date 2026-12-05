"""Performance benchmark for BEYOND Basic & Advanced AI Engine 2.0."""

import os
from pathlib import Path
import platform
import statistics
import sys
import time

import pymupdf

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_engine.advanced_matcher import get_advanced_recommendations
from ai_engine.career_recommender import recommend_career_paths
from ai_engine.matcher import get_recommendations
from ai_engine.profile_analyzer import analyze_student_profile
from ai_engine.recommendation_engine import analyze_student
from ai_engine.resume_parser import extract_text_from_pdf
from ai_engine.skill_extractor import extract_skills
from ai_engine.skill_impact import analyze_skill_impact

SAMPLE_RESUME_TEXT = """
Aarav Verma
Education:
B.Tech in Computer Science, 2027, CGPA: 8.4/10, 3rd year

Skills:
Python, SQL, Machine Learning, JavaScript, FastAPI, Pandas, NumPy, Git, GitHub, Communication, Teamwork

Projects:
- Student Hub API: Built REST APIs using FastAPI and PostgreSQL.
- ML Predictor: Trained Scikit-learn classification models in Python.

Internships:
- Software Intern at Acme Labs: Wrote Python scripts and SQL queries.
"""


def _build_synthetic_pdf():
    doc = pymupdf.open()
    try:
        page = doc.new_page()
        page.insert_text((72, 72), SAMPLE_RESUME_TEXT)
        return doc.tobytes()
    finally:
        doc.close()


def _build_synthetic_opportunities(count):
    skill_pools = [
        ["Python", "SQL", "Machine Learning", "Git"],
        ["HTML", "CSS", "JavaScript", "React", "GitHub"],
        ["Python", "FastAPI", "PostgreSQL", "Docker"],
        ["Python", "Pandas", "NumPy", "Data Analysis", "Microsoft Excel"],
        ["Java", "Spring Boot", "SQL", "Docker", "Kubernetes"],
    ]
    types = ["Internship", "Full-time job", "Hackathon", "Workshop", "Scholarship"]
    opps = []
    for i in range(count):
        opps.append(
            {
                "id": i + 1,
                "title": f"Synthetic Opportunity {i + 1}",
                "type": types[i % len(types)],
                "domain": "Artificial Intelligence" if i % 2 == 0 else "Software Engineering",
                "description": "Build and test software or data pipelines in collaborative teams.",
                "skills": skill_pools[i % len(skill_pools)],
                "preferred_skills": ["Docker", "Communication"],
                "education": "B.Tech",
                "min_cgpa": 7.0,
                "deadline": "2026-12-25",
            }
        )
    return opps


def _measure(fn, iterations=5):
    timings_ms = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        timings_ms.append((time.perf_counter() - t0) * 1000.0)
    return {
        "median_ms": round(statistics.median(timings_ms), 2),
        "worst_ms": round(max(timings_ms), 2),
    }


def main():
    pdf_bytes = _build_synthetic_pdf()
    resume_text = extract_text_from_pdf(pdf_bytes)
    profile = analyze_student_profile(resume_text)
    flat_profile = {
        "skills": profile["skills"],
        "education": "B.Tech",
        "cgpa": 8.4,
        "interests": ["Machine Learning", "Backend Development"],
        "resume_evidence": profile["resume_evidence"],
    }

    print("=== BEYOND AI Engine Benchmark ===")
    print(
        f"Hardware Context: {platform.system()} {platform.release()} | "
        f"Processor: {platform.processor() or 'unknown'} | "
        f"CPU cores: {os.cpu_count()} | Python: {platform.python_version()}"
    )
    print()

    # Warm up once so one-time JSON knowledge loading is reflected accurately.
    _ = analyze_student(pdf_bytes, _build_synthetic_opportunities(10), current_date="2026-12-05")

    parse_stats = _measure(lambda: extract_text_from_pdf(pdf_bytes))
    extract_stats = _measure(lambda: extract_skills(resume_text))
    print(f"Resume Parsing   : median={parse_stats['median_ms']} ms | worst={parse_stats['worst_ms']} ms")
    print(f"Skill Extraction : median={extract_stats['median_ms']} ms | worst={extract_stats['worst_ms']} ms")
    print()

    for size in (100, 500, 1000):
        opps = _build_synthetic_opportunities(size)
        basic_stats = _measure(lambda: get_recommendations(flat_profile, opps))
        adv_stats = _measure(
            lambda: get_advanced_recommendations(
                flat_profile, opps, resume_evidence=profile["resume_evidence"]
            )
        )
        career_stats = _measure(lambda: recommend_career_paths(profile["skills"], opps))
        unlock_stats = _measure(
            lambda: analyze_skill_impact(flat_profile, opps, current_date="2026-12-05")
        )
        complete_stats = _measure(
            lambda: analyze_student(pdf_bytes, opps, current_date="2026-12-05")
        )

        print(f"--- Dataset Size: {size} opportunities ---")
        print(f"  Basic Matching     : median={basic_stats['median_ms']} ms | worst={basic_stats['worst_ms']} ms")
        print(f"  Advanced Ranking   : median={adv_stats['median_ms']} ms | worst={adv_stats['worst_ms']} ms")
        print(f"  Career Analysis    : median={career_stats['median_ms']} ms | worst={career_stats['worst_ms']} ms")
        print(f"  Opportunity Unlock : median={unlock_stats['median_ms']} ms | worst={unlock_stats['worst_ms']} ms")
        print(f"  Complete Analysis  : median={complete_stats['median_ms']} ms | worst={complete_stats['worst_ms']} ms")
        print()


if __name__ == "__main__":
    main()
