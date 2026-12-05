# BEYOND – AI Engine (v1.0 + Advanced v2.0)

The `ai_engine` package powers **BEYOND**, an explainable, offline Student Opportunity and Skill Matching Hub. It preserves the lightweight v1.0 API while adding BEYOND 2.0 career intelligence modules designed to run locally on standard student hardware (no paid APIs, no heavy LLMs, no GPU required).

## File Overview

### Basic v1.0 (Preserved & Backward-Compatible)
- `resume_parser.py` – `extract_text_from_pdf(pdf_bytes)` using PyMuPDF in memory.
- `skill_extractor.py` – `extract_skills(resume_text)` using case-insensitive regex keyword/alias matching.
- `matcher.py` – `get_recommendations(student_profile, opportunities)` returning exact v1.0 dictionaries sorted by `match_score`.
- `explanations.py` – `generate_explanation(matched_skills, missing_skills, match_score)` for plain-text feedback.
- `test_ai.py` – 13 baseline `unittest` cases.
- `test_real_resume.py` – Real-world smoke test against `ai_engine/samples/resume.pdf`.

### Advanced v2.0 Modules
- `knowledge/skills.json` – Curated ontology of 197 technical & soft skills with aliases, categories, domains, prerequisites, related skills, and estimated learning hours.
- `knowledge/careers.json` – Curated skill profiles for 17 career roles.
- `knowledge/learning_resources.json` – Curated free local study guides (no unverified external URLs).
- `skill_ontology.py` – Loads, validates, and indexes `skills.json` once per process with strict token-boundary matching.
- `profile_analyzer.py` – Extracts structured student profiles, section evidence (`experience`, `project`, `certification`, `skills_section`, `unclear`), and provenance without fabricating missing fields or extracting sensitive PII.
- `semantic_matcher.py` – Ontology-assisted and TF-IDF lexical similarity matching separating exact, alias, and related-skill suggestions.
- `advanced_matcher.py` – Multi-signal `relevance_score` (normalized over available signals) alongside preserved `match_score` and type filters (`internships`, `jobs`, `other`).
- `eligibility_checker.py` – Evaluates explicit mandatory criteria (`eligible`, `not_eligible`, `unknown`) without inferring eligibility from skill scores.
- `deadline_analyzer.py` – Calculates days remaining, expired/upcoming status, and preparation time feasibility using an injectable `current_date`.
- `future_fit.py` – Simulates Present Fit vs Future Fit coverage, prerequisite effort, and preparation status (`Apply now`, `Prepare and apply`, `Longer-term opportunity`, `Insufficient information`, `Deadline passed`).
- `skill_impact.py` – **Opportunity Unlock Engine** ranking single skills and bounded 2/3-skill combinations by readiness threshold crossings and benefit-to-effort ratio.
- `career_recommender.py` – Evaluates alignment across 17 career roles.
- `roadmap_generator.py` – Dependency-ordered, time-estimated learning stages using curated local resources.
- `resume_advisor.py` – Truthful, opportunity-specific resume improvement advice (explicitly not an official ATS score).
- `recommendation_engine.py` – Unified `analyze_student(pdf_bytes, opportunities, preferences=None, current_date=None)` entry point.
- `benchmark.py` – Benchmarks 100, 500, and 1,000 synthetic opportunities.
- `test_advanced_ai.py` – Comprehensive `unittest` suite for all v2.0 features.

## Installing Dependencies

```bash
pip install -r ai_engine/requirements.txt
```

## Running Tests & Benchmarks

```bash
# Baseline v1.0 tests (13 tests)
python -m unittest ai_engine/test_ai.py -v

# Advanced v2.0 tests (12 tests)
python -m unittest ai_engine/test_advanced_ai.py -v

# Both suites together (25 tests)
python -m unittest ai_engine/test_ai.py ai_engine/test_advanced_ai.py -v

# Real sample resume smoke test
python ai_engine/test_real_resume.py

# Performance benchmark (100, 500, 1000 synthetic opportunities)
python ai_engine/benchmark.py
```

## Backend Integration

### Basic v1.0 Integration (Unchanged)

```python
from ai_engine.resume_parser import extract_text_from_pdf
from ai_engine.skill_extractor import extract_skills
from ai_engine.matcher import get_recommendations

text = extract_text_from_pdf(pdf_bytes)
skills = extract_skills(text)
recommendations = get_recommendations(
    {"student_id": 1, "name": "Rahul", "skills": skills},
    opportunities,
)
```

### Advanced v2.0 Integration

```python
from ai_engine import analyze_student

analysis = analyze_student(
    pdf_bytes=pdf_bytes,
    opportunities=opportunities,
    preferences={
        "daily_learning_hours": 2.0,
        "readiness_threshold": 70,
        "top_k": 10,
    },
)
```

## Opportunity Catalogue Schema

- **Required/Core Fields:** `id`, `title`, `type`, `skills` (or `required_skills`), `deadline`
- **Optional Fields:** `company` (or `organisation`), `description`, `preferred_skills`, `min_experience`, `education` (or `education_requirements`), `academic_year`, `min_cgpa`, `graduation_year`, `domain`, `location`, `work_mode`, `salary` (or `stipend`), `application_url`, `source`, `verification_info` (or `verified`), `other_mandatory_criteria`
