"""Idempotent seed-data generator and repair tool for data/opportunities.csv.

NOTE: All records generated here are synthetic sample opportunities for local
development, testing, and demonstration.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from backend.config import REPO_ROOT

CSV_HEADER = ["id", "title", "type", "description", "skills", "eligibility", "deadline"]

SYNTHETIC_OPPORTUNITIES: list[dict[str, str | int]] = [
    {
        "id": 101,
        "title": "Python Backend Developer Intern",
        "type": "Internship",
        "description": "Build and maintain REST APIs and data pipelines using Python and SQL. Ideal for students interested in scalable backend services.",
        "skills": "Python;SQL;Git;FastAPI",
        "eligibility": "B.Tech CSE/IT 2nd/3rd year, CGPA >= 7.0",
        "deadline": "2026-12-20",
    },
    {
        "id": 102,
        "title": "Cloud & DevOps Engineering Fellowship",
        "type": "Fellowship",
        "description": "12-week mentored fellowship covering containerization, CI/CD, and Linux systems. Includes hands-on production deployment labs.",
        "skills": "Python;Linux;Docker;Git",
        "eligibility": "B.Tech CSE/IT/ECE 3rd/4th year, CGPA >= 7.5",
        "deadline": "2027-01-15",
    },
    {
        "id": 103,
        "title": "National Open Data Hackathon",
        "type": "Hackathon",
        "description": "36-hour team hackathon focused on civic analytics and public datasets. Build dashboards or predictive models for urban mobility.",
        "skills": "Python;SQL;Pandas;Data Analysis",
        "eligibility": "Open to all undergraduate students",
        "deadline": "2027-02-01",
    },
    {
        "id": 104,
        "title": "Frontend React & TypeScript Intern",
        "type": "Internship",
        "description": "Develop accessible single-page web applications with React and TypeScript. Collaborate closely with UI/UX designers.",
        "skills": "JavaScript;TypeScript;React;HTML;CSS;Git",
        "eligibility": "B.Tech/BCA/MCA 2nd/3rd/4th year, CGPA >= 6.5",
        "deadline": "2027-01-10",
    },
    {
        "id": 105,
        "title": "Merit-cum-Means STEM Scholarship",
        "type": "Scholarship",
        "description": "Annual tuition and laptop grant for high-achieving engineering undergraduates. Supports students pursuing software or data tracks.",
        "skills": "Python;Data Analysis;Communication",
        "eligibility": "B.Tech All branches 1st/2nd/3rd year, CGPA >= 8.0",
        "deadline": "2027-01-25",
    },
    {
        "id": 106,
        "title": "Applied Machine Learning Intern",
        "type": "Internship",
        "description": "Train and evaluate classical ML and NLP models on structured datasets. Requires strong foundations in Python and scikit-learn.",
        "skills": "Python;NumPy;Pandas;Scikit-Learn;Machine Learning",
        "eligibility": "B.Tech CSE/IT/AI 3rd/4th year, CGPA >= 7.5",
        "deadline": "2027-02-10",
    },
    {
        "id": 107,
        "title": "Women in Tech Coding Fellowship",
        "type": "Fellowship",
        "description": "8-week mentorship and system design fellowship for aspiring software engineers. Covers DSA, REST APIs, and mock interviews.",
        "skills": "Python;Java;Git;REST API",
        "eligibility": "B.Tech CSE/IT/ECE 2nd/3rd year, CGPA >= 7.0",
        "deadline": "2027-01-30",
    },
    {
        "id": 108,
        "title": "FinTech API Innovation Challenge",
        "type": "Competition",
        "description": "Design resilient payment and fraud-detection prototypes using open APIs. Top teams win cash prizes and pre-placement interviews.",
        "skills": "Python;FastAPI;SQL;Docker",
        "eligibility": "Open to all engineering students 2nd/3rd/4th year",
        "deadline": "2027-02-18",
    },
    {
        "id": 109,
        "title": "Business & Product Analytics Intern",
        "type": "Internship",
        "description": "Analyze user funnels, retention cohorts, and A/B test outcomes. Present weekly insights to product managers.",
        "skills": "SQL;Excel;Power BI;Data Analysis;Communication",
        "eligibility": "All branches 3rd/4th year, CGPA >= 6.5",
        "deadline": "2027-01-18",
    },
    {
        "id": 110,
        "title": "Full-Stack Web Development Bootcamp",
        "type": "Training",
        "description": "Intensive 6-week hands-on training in React, Node.js, and relational databases. Culminates in a deployed capstone project.",
        "skills": "JavaScript;React;Node.js;SQL;Git",
        "eligibility": "Open to 1st/2nd/3rd year students",
        "deadline": "2027-02-22",
    },
    {
        "id": 111,
        "title": "Embedded Systems & IoT Hardware Intern",
        "type": "Internship",
        "description": "Write firmware in C++ and interface sensors with Linux edge gateways. Work on smart-campus telemetry prototypes.",
        "skills": "C++;Linux;Git",
        "eligibility": "B.Tech ECE/EE/CSE 3rd/4th year, CGPA >= 7.0",
        "deadline": "2027-01-28",
    },
    {
        "id": 112,
        "title": "AI for Healthcare Research Fellowship",
        "type": "Fellowship",
        "description": "Collaborate with faculty mentors on medical text classification and tabular risk models. Publish an open technical report.",
        "skills": "Python;PyTorch;NLP;Deep Learning;Research",
        "eligibility": "B.Tech CSE/IT/ECE 3rd/4th year, CGPA >= 8.0",
        "deadline": "2027-02-15",
    },
    {
        "id": 113,
        "title": "UI/UX Design & Prototyping Workshop",
        "type": "Workshop",
        "description": "Two-day practical workshop on wireframing, design systems, and usability testing in Figma. No prior coding required.",
        "skills": "Figma;UI/UX;Communication",
        "eligibility": "Open to all undergraduate students",
        "deadline": "2026-12-28",
    },
    {
        "id": 114,
        "title": "First-Year Coding Foundation Scholarship",
        "type": "Scholarship",
        "description": "Micro-scholarship supporting first-year students building foundational programming skills. Covers certification and book fees.",
        "skills": "Python;HTML;CSS;Git",
        "eligibility": "B.Tech All branches 1st year, CGPA >= 7.0",
        "deadline": "2027-02-05",
    },
    {
        "id": 115,
        "title": "Kubernetes & Microservices Workshop",
        "type": "Workshop",
        "description": "Weekend lab on container orchestration, service discovery, and observability. Bring a laptop with Docker installed.",
        "skills": "Docker;Kubernetes;Linux",
        "eligibility": "B.Tech CSE/IT 2nd/3rd/4th year",
        "deadline": "2027-03-01",
    },
    {
        "id": 116,
        "title": "Data Science & Visualization Intern",
        "type": "Internship",
        "description": "Clean multi-source datasets and build executive Tableau dashboards. Automate weekly KPI reporting in Python.",
        "skills": "Python;Pandas;SQL;Tableau;Data Science",
        "eligibility": "B.Tech/B.Sc All branches 2nd/3rd year, CGPA >= 7.0",
        "deadline": "2027-02-12",
    },
    {
        "id": 117,
        "title": "Campus Leadership & Public Policy Fellowship",
        "type": "Fellowship",
        "description": "Lead campus sustainability and digital literacy initiatives across student clubs. Develop stakeholder communication skills.",
        "skills": "Leadership;Public Speaking;Communication;Research",
        "eligibility": "Open to all branches 1st/2nd/3rd year, CGPA >= 6.0",
        "deadline": "2027-02-20",
    },
    {
        "id": 118,
        "title": "Java Enterprise Backend Intern",
        "type": "Internship",
        "description": "Develop and test microservices in Java with PostgreSQL persistence. Participate in agile code reviews.",
        "skills": "Java;SQL;REST API;Git",
        "eligibility": "B.Tech CSE/IT 3rd/4th year, CGPA >= 7.0",
        "deadline": "2027-01-22",
    },
    {
        "id": 119,
        "title": "Smart India Sustainability Hackathon",
        "type": "Hackathon",
        "description": "Build software or IoT solutions for water conservation and clean energy tracking. Mentorship provided by industry engineers.",
        "skills": "Python;React;REST API;Git",
        "eligibility": "Open to all undergraduate students",
        "deadline": "2027-03-10",
    },
    {
        "id": 120,
        "title": "Cloud Architecture & AWS Training",
        "type": "Training",
        "description": "4-week guided training on IAM, EC2, S3, and serverless deployment patterns. Prepares students for foundational cloud roles.",
        "skills": "AWS;Linux;Docker;Python",
        "eligibility": "B.Tech CSE/IT/ECE 2nd/3rd/4th year",
        "deadline": "2027-03-05",
    },
    {
        "id": 121,
        "title": "NLP & Conversational AI Competition",
        "type": "Competition",
        "description": "Build an offline retrieval-augmented FAQ assistant for university students. Judged on accuracy, latency, and grounding.",
        "skills": "Python;NLP;Scikit-Learn;Machine Learning",
        "eligibility": "B.Tech CSE/IT/AI 2nd/3rd/4th year, CGPA >= 7.0",
        "deadline": "2027-03-15",
    },
    {
        "id": 122,
        "title": "Django Web Engineering Intern",
        "type": "Internship",
        "description": "Build internal admin portals and reporting APIs using Django and PostgreSQL. Write unit tests for core workflows.",
        "skills": "Python;Django;SQL;HTML;CSS;Git",
        "eligibility": "B.Tech CSE/IT 2nd/3rd year, CGPA >= 6.8",
        "deadline": "2027-02-25",
    },
    {
        "id": 123,
        "title": "Undergraduate Research Excellence Grant",
        "type": "Scholarship",
        "description": "Research stipend supporting undergraduate thesis projects in computing or engineering. Covers conference travel.",
        "skills": "Research;Python;Data Analysis;Communication",
        "eligibility": "B.Tech All branches 3rd/4th year, CGPA >= 8.5",
        "deadline": "2027-03-20",
    },
    {
        "id": 124,
        "title": "Quantitative & Excel Modeling Workshop",
        "type": "Workshop",
        "description": "Practical workshop on financial modeling, pivot tables, and automated spreadsheet reporting. Ideal for non-tech and analytics tracks.",
        "skills": "Excel;Data Analysis;Communication",
        "eligibility": "Open to all branches 1st/2nd/3rd/4th year",
        "deadline": "2027-01-12",
    },
    {
        "id": 125,
        "title": "Deep Learning & Computer Vision Intern",
        "type": "Internship",
        "description": "Work on image classification and defect detection pipelines in TensorFlow and PyTorch. Includes GPU lab access.",
        "skills": "Python;Deep Learning;PyTorch;TensorFlow;NumPy",
        "eligibility": "B.Tech CSE/IT/ECE 3rd/4th year, CGPA >= 7.8",
        "deadline": "2027-03-25",
    },
    {
        "id": 126,
        "title": "Tailwind & Modern Frontend Workshop",
        "type": "Workshop",
        "description": "Hands-on 1-day sprint building responsive UI components with React and Tailwind CSS. Leave with a portfolio template.",
        "skills": "HTML;CSS;Tailwind CSS;React;JavaScript",
        "eligibility": "Open to all undergraduate students",
        "deadline": "2027-02-08",
    },
    {
        "id": 127,
        "title": "Flask Microservices & Testing Training",
        "type": "Training",
        "description": "Learn clean API design, pytest fixtures, and SQLite/SQL integration with Flask. Designed for 2nd-year backend learners.",
        "skills": "Python;Flask;SQL;REST API;Git",
        "eligibility": "B.Tech CSE/IT/ECE 2nd/3rd year",
        "deadline": "2027-03-12",
    },
    {
        "id": 128,
        "title": "National Case Study & Product Competition",
        "type": "Competition",
        "description": "Solve real-world product strategy and market-sizing challenges in teams of three. Finalists pitch to product leaders.",
        "skills": "Communication;Leadership;Excel;UI/UX;Public Speaking",
        "eligibility": "Open to all branches 1st/2nd/3rd/4th year",
        "deadline": "2027-04-01",
    },
]


def seed_opportunities_csv(target_path: Path | None = None, *, force: bool = False) -> Path:
    """Write data/opportunities.csv if missing, empty, or force=True."""
    dest = target_path or (REPO_ROOT / "data" / "opportunities.csv")
    dest.parent.mkdir(parents=True, exist_ok=True)

    needs_write = force or (not dest.is_file()) or dest.stat().st_size == 0
    if not needs_write:
        with dest.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader, None)
            rows = list(reader)
            if not header or [h.strip().lower() for h in header[: len(CSV_HEADER)]] != CSV_HEADER or not rows:
                needs_write = True

    if needs_write:
        with dest.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_HEADER)
            writer.writeheader()
            for row in SYNTHETIC_OPPORTUNITIES:
                writer.writerow(row)

    return dest


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    force = "--force" in args
    path = seed_opportunities_csv(force=force)
    print(f"Seeded {len(SYNTHETIC_OPPORTUNITIES)} synthetic opportunities to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
