"""Real-world resume smoke test for the BEYOND basic AI engine."""

from pathlib import Path
import sys

# Ensure the repository root is on sys.path when run as a script:
# python ai_engine/test_real_resume.py
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_engine.matcher import get_recommendations
from ai_engine.resume_parser import extract_text_from_pdf
from ai_engine.skill_extractor import extract_skills


SAMPLE_OPPORTUNITIES = [
    {
        "id": 101,
        "title": "Python & Machine Learning Intern",
        "type": "Internship",
        "description": "Build ML pipelines and backend data workflows using Python.",
        "skills": ["Python", "SQL", "Machine Learning", "Git"],
        "eligibility": "Undergraduate students",
        "deadline": "2026-12-20",
    },
    {
        "id": 102,
        "title": "Full-Stack Web Hackathon",
        "type": "Hackathon",
        "description": "Collaborate in teams to ship a responsive web application.",
        "skills": ["HTML", "CSS", "JavaScript", "React", "GitHub"],
        "eligibility": "All college students",
        "deadline": "2026-12-28",
    },
    {
        "id": 103,
        "title": "Data Analytics Bootcamp Workshop",
        "type": "Workshop",
        "description": "Hands-on session covering data cleaning and reporting.",
        "skills": ["Python", "Pandas", "NumPy", "Data Analysis", "Microsoft Excel"],
        "eligibility": "Beginners and intermediate learners",
        "deadline": "2027-01-10",
    },
]


def main():
    """Read ai_engine/samples/resume.pdf, extract skills, and print recommendations."""
    resume_path = Path(__file__).resolve().parent / "samples" / "resume.pdf"

    if not resume_path.is_file():
        print(f"Error: Resume file not found at '{resume_path}'.")
        return 1

    try:
        pdf_bytes = resume_path.read_bytes()
    except OSError as exc:
        print(f"Error: Could not read '{resume_path}': {exc}")
        return 1

    resume_text = extract_text_from_pdf(pdf_bytes)
    if not resume_text:
        print(
            f"Warning: No readable text could be extracted from '{resume_path}'. "
            "The file may be invalid, empty, or scanned without embedded text."
        )
        return 1

    detected_skills = extract_skills(resume_text)

    print("=== BEYOND Real Resume Test ===")
    print(f"Resume File         : {resume_path}")
    print(f"Extracted Characters: {len(resume_text)}")
    print(
        f"Detected Skills ({len(detected_skills)}): "
        f"{', '.join(detected_skills) if detected_skills else 'None'}"
    )
    print()

    student_profile = {
        "student_id": 1,
        "name": "Sample Student",
        "skills": detected_skills,
    }

    recommendations = get_recommendations(student_profile, SAMPLE_OPPORTUNITIES)

    print("=== Opportunity Recommendations ===")
    for index, rec in enumerate(recommendations, start=1):
        matched = ", ".join(rec["matched_skills"]) if rec["matched_skills"] else "None"
        missing = ", ".join(rec["missing_skills"]) if rec["missing_skills"] else "None"

        print(f"{index}. {rec['title']}")
        print(f"   Match Score   : {rec['match_score']}%")
        print(f"   Matched Skills: {matched}")
        print(f"   Missing Skills: {missing}")
        print(f"   Explanation   : {rec['explanation']}")
        print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
