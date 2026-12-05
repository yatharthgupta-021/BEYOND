# BEYOND — Advanced AI Engine 2.1 Quality Assurance Report

**Date:** 2026-12-05
**Engine Version:** `2.1.0`
**Scope:** `ai_engine/` only (no frontend, backend, or shared `data/` files modified)
**Interactive Console Command:**
```bash
python ai_engine/demo_console.py
```

---

## 1. Manual Audit Findings

Manual inspection of v2.0 against `ai_engine/samples/resume.pdf` and 50 synthetic opportunities (`ai_engine/samples/demo_opportunities.json`) revealed:
- Interest-only mentions (`"interested in ... AI"`) and ambiguous objective text (`"analytical skills"`) were counted as possessed skills (`16` instead of `14` confirmed skills).
- `HTML` and `CSS` were misclassified under `frameworks_and_libraries`.
- Ineligible (`[ID 1008]`) and expired (`[ID 1044]`) opportunities outranked eligible active opportunities (`[ID 1009]`).
- `Data Scientist`, `Data Analyst`, and `Full-Stack Developer` career paths returned nearly identical opportunities (including `[ID 1004] Java Backend Engineering Intern`).
- Hypothetical `Git` simulation in `demo_console.py` inflated `ID 1041` relevance (`97 -> 100`).
- `skill_impact.py` omitted missing prerequisite hours and cycle protection.
- `roadmap_generator.py` had a single 112h mode ignoring deadlines and used placeholder resource text.
- `demo_console.py` Option 11 printed raw cards without an intelligent comparison decision.

---

## 2. Confirmed Bugs & Root Causes

1. **Unscoped Skill Extraction (`profile_analyzer.py`):** Ran `extract_ontology_skills()` across the entire raw resume string without section-level negation or learning-intent guards.
2. **HTML/CSS Category (`skills.json`, `skill_ontology.py`):** Assigned `framework_library` to `HTML` and `CSS` instead of `markup_styling`.
3. **Single-Skill Career Matching (`career_recommender.py`):** `if (opp_skills & core_lower)` matched any opportunity sharing `Python` or `SQL` and `break`ed in catalogue order.
4. **Dropped `resume_evidence` in Simulation (`demo_console.py`, `advanced_matcher.py`):** `demo_console.py` called `get_advanced_recommendations(sim_profile, opportunities)` without `resume_evidence`, causing `resume_evidence` to become `None` and re-normalizing weights (`97 -> 100`).
5. **Domain Leakage in Interest Alignment (`semantic_matcher.py`):** `compute_interest_alignment()` checked `student_skills` domains, allowing unrelated skill additions to shift interest alignment.
6. **Missing Prerequisites in Unlock Effort (`skill_impact.py`):** Only summed `get_learning_hours(canonical_skill)` without traversing missing prerequisites.

---

## 3. Suspected Issues Investigated

- **`Data Analysis` Evidence in Sample Resume:** Confirmed that the student's `"Student Performance Analysis"` project (`"Analysed academic records using Python, Pandas and SQL. Created charts and identified trends..."`) provides defensible `project_supported` evidence of `Data Analysis` (added `_DATA_ANALYSIS_ACTIVITY_REGEX` for `projects`/`experience` sections).
- **Entry-Level Jobs Showing `eligibility: "unknown"`:** Confirmed truthful behavior — `resume.pdf` has no `Experience` section, so `student_experience_years` is `unknown` rather than fabricated as `0`.

---

## 4. Actual Fixes Implemented

- **Repair 1 (`profile_analyzer.py`, `skills.json`, `skill_ontology.py`):** Context- and section-aware provenance (`experience_supported`, `project_supported`, `certification_supported`, `explicitly_declared`, `interest_only`, `ambiguous`, `self_reported`, `hypothetical`, plus `negated`), `markup_and_styling` category, and `structured_projects` (titles separated from descriptions).
- **Repair 2 & 8 (`advanced_matcher.py`, `recommendation_engine.py`):** Added `classify_recommendation_group()`, `group_and_prioritize_recommendations()`, `active_recommendations` (excluding confirmed expired and ineligible), `recommendation_groups` (7 buckets), and `generate_advanced_explanation()`.
- **Repair 3 (`career_recommender.py`):** Domain/role-specific scoring requiring `>= 2` core skills or `(exact_domain/title_match and >= 1 core skill)`, excluding expired/ineligible from `relevant_opportunities`, and labeling `alignment_type: "core_skill_coverage"`.
- **Repair 4 (`advanced_matcher.py`, `semantic_matcher.py`, `demo_console.py`):** Preserved `resume_evidence` fallback, restricted interest alignment to explicit interests, and separated required vs preferred improvements in simulation.
- **Repair 5 (`skill_impact.py`):** Added cycle-safe prerequisite traversal, deduplicated combo prerequisites, `improved_required_opportunities_count`, `improved_preferred_opportunities_count`, `newly_actionable_count`, `feasible_prep_window_count`, and `total_score_gain`.
- **Repair 6 (`roadmap_generator.py`, `learning_resources.json`):** Added 5 modes (`selected_opportunity`, `upcoming_deadlines`, `career_path`, `budget_max_impact`, `general_long_term`), satisfied vs missing prerequisites, and curated official resource URLs (`url_verified: false`) or explicit `unavailable` status.
- **Repair 7 (`eligibility_checker.py`):** Added `criteria_unevaluable` and `summarize_eligibility()`.
- **Repair 9 (`opportunity_comparator.py`):** Added reusable `compare_opportunities()` prioritizing actionable opportunities over ineligible/expired ones.
- **Repair 10 (`resume_advisor.py`):** Uses `structured_projects`, separates explicit/ambiguous/missing required/missing preferred skills, and provides conditional `[placeholder]` bullet examples.
- **Repair 11 (`recommendation_engine.py`, `__init__.py`):** Unified `2.1.0` JSON-serializable response and public exports.

---

## 5. Files Created and Modified (All Inside `ai_engine/`)

- **Created:** `opportunity_comparator.py`, `test_regression_v21.py`
- **Modified:** `__init__.py`, `knowledge/skills.json`, `knowledge/learning_resources.json`, `skill_ontology.py`, `profile_analyzer.py`, `semantic_matcher.py`, `advanced_matcher.py`, `eligibility_checker.py`, `career_recommender.py`, `skill_impact.py`, `roadmap_generator.py`, `resume_advisor.py`, `recommendation_engine.py`, `demo_console.py`, `QA_REPORT.md`

---

## 6. Original Test Results (35 Tests)

- `test_ai.py` (13), `test_advanced_ai.py` (12), `test_quality_audit.py` (10): **35/35 passed** in the combined run.

---

## 7. New Regression Test Results (9 Tests)

Ran `python -m unittest ai_engine/test_ai.py ai_engine/test_advanced_ai.py ai_engine/test_quality_audit.py ai_engine/test_regression_v21.py -v`:
- **44/44 tests passed in 0.528s (`OK`)** — 0 failures, 0 errors.

---

## 8. Updated Benchmark Results (`ai_engine/benchmark.py`)

Hardware: **Windows 10 | AMD64 Family 23 Model 17 Stepping 0, AuthenticAMD | 4 CPU cores | Python 3.14.3**

| Stage / Dataset | v2.0 Median | v2.1 Median | v2.1 Worst |
|---|---:|---:|---:|
| Resume Parsing | 1.83 ms | 1.78 ms | 2.08 ms |
| Skill Extraction | 0.41 ms | 0.41 ms | 0.44 ms |
| Complete Analysis (100 opps) | 56.23 ms | 122.77 ms | 132.33 ms |
| Complete Analysis (500 opps) | 233.47 ms | 602.96 ms | 626.56 ms |
| Complete Analysis (1,000 opps) | 462.84 ms | 1183.71 ms | 1350.96 ms |

*Target (< 3,000 ms for 500 opportunities) remains comfortably met at **602.96 ms** median (~5x faster than target).*

---

## 9. Remaining Limitations

- Scanned image-only PDFs without embedded text are not OCR'd.
- Curated learning resource URLs are marked `url_verified: false` because offline execution does not check live HTTP status.
- Unconventional multi-column resume layouts may still classify some skills as `ambiguous`.

---

## 10. Manual Before-and-After Examples (`ai_engine/samples/resume.pdf`)

- **Possessed Skills:** `16` (included `Artificial Intelligence` from `"interested in AI"` and `Analytical Thinking` from objective) -> **`14` confirmed possessed** (`Artificial Intelligence` moved to `interest_only_skills`, `Analytical Thinking` moved to `ambiguous_skills`).
- **Top Internship:** `[ID 1008]` (`M.Tech` / `CGPA 9.2` ineligible) -> **`[ID 1009] Data Analytics Intern`** (`100%` match, `80/100` relevance, `eligible`, `ready_to_apply`).
- **Career Mapping:** All top 3 roles shared `[1001, 1002, 1004]` -> **`Data Scientist`** (`1011, 1036, 1009`), **`Data Analyst`** (`1009, 1033, 1022`), **`Full-Stack Developer`** (`1017, 1032, 1023`).
- **Opportunity Comparison (`1008` vs `1009`):** `Immediate Application Priority: 1009`, `Long-Term Alternative: 1008`.

---

## 11. Backend Integration Readiness

- **v1.0 API (`extract_text_from_pdf`, `extract_skills`, `get_recommendations`, `generate_explanation`):** Fully preserved and tested.
- **v2.1 API (`analyze_student`, `compare_opportunities`, `generate_learning_roadmap`, `advise_resume_for_opportunity`):** Pure Python, JSON-serializable, no FastAPI/network/key dependencies. **Ready for backend integration.**

---

## 12. Career Copilot Integration Readiness

- Structured `skill_provenance`, `recommendation_groups`, `active_recommendations`, `eligibility_summary`, `roadmap_modes`, `opportunity_unlock_analysis`, `compare_opportunities()`, and `advise_resume_for_opportunity()` expose all grounded facts needed for a future Career Copilot without hallucinating qualifications or deadlines. **Ready for Copilot integration.**

---

## 13. Final Recommendation

**GO** — All 44 tests pass, all confirmed v2.0 quality issues are repaired and regression-tested, performance on 500 opportunities is 602.96 ms median (well under the 3,000 ms budget), and no files outside `ai_engine/` were modified.
