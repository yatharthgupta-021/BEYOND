"""Interactive testing console for BEYOND Advanced AI Engine 2.0."""

import copy
import json
from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_engine import (
    advise_resume_for_opportunity,
    analyze_student,
    compare_opportunities,
    evaluate_future_fit,
    filter_recommendations_by_type,
    get_advanced_recommendations,
    normalize_skill_name,
)

AI_ENGINE_DIR = Path(__file__).resolve().parent
DEFAULT_RESUME_PATH = AI_ENGINE_DIR / "samples" / "resume.pdf"
DEFAULT_OPPS_PATH = AI_ENGINE_DIR / "samples" / "demo_opportunities.json"
DEFAULT_EXPORT_PATH = AI_ENGINE_DIR / "samples" / "latest_demo_analysis.json"


def _load_opportunities(path=DEFAULT_OPPS_PATH):
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _run_analysis(resume_path, opportunities, current_date=None):
    pdf_bytes = resume_path.read_bytes()
    return analyze_student(
        pdf_bytes=pdf_bytes,
        opportunities=opportunities,
        preferences={"daily_learning_hours": 2.0, "readiness_threshold": 70},
        current_date=current_date,
    )


def _fmt_list(items):
    return ", ".join(str(x) for x in items) if items else "None"


def _print_recommendation_card(rec, index=None):
    prefix = f"{index}. " if index is not None else ""
    print(f"{prefix}[ID {rec['opportunity_id']}] {rec['title']}")
    print(f"   Category              : {rec.get('type', 'unknown')} | Domain: {rec.get('domain', 'unknown')}")
    print(f"   Required Skill Coverage: {rec['match_score']}%")
    print(f"   Advanced Relevance    : {rec['relevance_score']}/100")

    breakdown = rec.get("score_breakdown", {}).get("components", {})
    active_parts = [
        f"{k}={round(v * 100)}%"
        for k, v in breakdown.items()
        if v is not None
    ]
    print(f"   Score Breakdown       : {', '.join(active_parts) if active_parts else 'N/A'}")
    print(f"   Matched Skills        : {_fmt_list(rec.get('matched_skills'))}")
    print(f"   Missing Required      : {_fmt_list(rec.get('missing_skills'))}")
    print(f"   Missing Preferred     : {_fmt_list(rec.get('preferred_missing_skills'))}")

    elig = rec.get("eligibility", {})
    elig_detail = ""
    if elig.get("unmet_requirements"):
        elig_detail = f" ({'; '.join(elig['unmet_requirements'])})"
    elif elig.get("missing_information"):
        elig_detail = f" (missing: {', '.join(elig['missing_information'])})"
    print(f"   Eligibility Status    : {elig.get('status', 'unknown')}{elig_detail}")

    dl = rec.get("deadline_status", {})
    dl_text = f"{dl.get('status', 'unknown')}"
    if dl.get("deadline"):
        dl_text += f" | {dl['deadline']}"
    if dl.get("days_remaining") is not None:
        dl_text += f" ({dl['days_remaining']} days remaining)"
    print(f"   Deadline Status       : {dl_text}")
    if rec.get("recommendation_group"):
        print(f"   Action Group          : {rec['recommendation_group']} — {rec.get('group_reason', '')}")
    if rec.get("recommended_action"):
        print(f"   Recommended Action    : {rec['recommended_action']}")
    print(f"   Explanation           : {rec.get('advanced_explanation') or rec.get('explanation', '')}")
    print()


def _view_profile(analysis):
    p = analysis["student_profile"]
    print("\n=== 1. Extracted Student Profile ===")
    print(f"Confirmed Possessed ({len(p['skills'])}): {_fmt_list(p['skills'])}")
    print(f"Interest-Only Mentions    : {_fmt_list(p.get('interest_only_skills'))}")
    print(f"Ambiguous Mentions        : {_fmt_list(p.get('ambiguous_skills'))}")
    print(f"Negated Mentions          : {_fmt_list(p.get('negated_skills'))}")
    cats = p["categorized_skills"]
    print(f"  Programming Languages   : {_fmt_list(cats.get('programming_languages'))}")
    print(f"  Frameworks & Libraries  : {_fmt_list(cats.get('frameworks_and_libraries'))}")
    print(f"  Markup & Styling        : {_fmt_list(cats.get('markup_and_styling'))}")
    print(f"  Databases               : {_fmt_list(cats.get('databases'))}")
    print(f"  Development Tools       : {_fmt_list(cats.get('development_tools'))}")
    print(f"  Soft Skills             : {_fmt_list(cats.get('soft_skills'))}")
    print(f"Education Details         : {p['education_details']}")
    print(f"Academic Qualifications   : {p['academic_qualifications']}")
    print(f"Structured Projects       : {p.get('structured_projects', p['projects'])}")
    print(f"Experience / Internships  : {p['internships_and_work_experience']}")
    print(f"Certifications            : {p['certifications']}")
    print(f"Achievements              : {p['relevant_achievements']}")
    print(f"Explicit Domain Interests : {p['domain_interests']}")
    print(f"Inferred Domain Suggestions: {_fmt_list(p['provenance']['inferred_suggestions']['suggested_domains'])}")
    print(f"Missing Information       : {_fmt_list(p['missing_information'])}")


def _view_filtered_recommendations(analysis, category, title_label):
    source_list = (
        analysis.get("active_recommendations", analysis["recommendations"])
        if category in {"internships", "jobs"}
        else analysis["recommendations"]
    )
    recs = filter_recommendations_by_type(source_list, category=category)
    print(f"\n=== {title_label} ({len(recs)} total) ===")
    if not recs:
        print("No opportunities matched this category.")
        return
    try:
        limit_raw = input("How many top results to display? [default 5]: ").strip()
        limit = int(limit_raw) if limit_raw else 5
        if limit <= 0:
            limit = 5
    except (ValueError, EOFError):
        limit = 5

    for idx, rec in enumerate(recs[:limit], start=1):
        _print_recommendation_card(rec, index=idx)


def _view_careers(analysis):
    print("\n=== 5. Recommended Career Paths ===")
    for idx, career in enumerate(analysis["career_paths"], start=1):
        print(f"{idx}. {career['role_name']} ({career['domain']}) — Alignment: {career['current_skill_alignment']}%")
        print(f"   Matched Core Skills  : {_fmt_list(career['matched_core_skills'])}")
        print(f"   Missing Core Skills  : {_fmt_list(career['missing_core_skills'])}")
        print(f"   Transferable Skills  : {_fmt_list(career['transferable_skills'])}")
        rel_titles = [o["title"] for o in career.get("relevant_opportunities", [])]
        print(f"   Relevant Opportunities: {_fmt_list(rel_titles)}")
        print(f"   Explanation          : {career['explanation']}")
        print()


def _view_unlock_analysis(analysis):
    unlock = analysis["opportunity_unlock_analysis"]
    print(f"\n=== 6. Opportunity Unlock Engine (Threshold: {unlock['readiness_threshold']}%) ===")
    for idx, item in enumerate(unlock["single_skill_impacts"], start=1):
        print(
            f"{idx}. {item['skill']} (~{item['estimated_learning_hours']}h) | "
            f"Improved: {item['improved_opportunities_count']} | "
            f"Crosses {unlock['readiness_threshold']}%: {item['crossing_readiness_threshold_count']} | "
            f"Avg Gain: +{item['average_score_improvement']} | "
            f"Benefit/hr: {item['benefit_to_effort_ratio']}"
        )
        print(f"   Affected IDs : {item['affected_opportunity_ids']}")
        print(f"   Prerequisites: {_fmt_list(item['skill_prerequisites'])}")
        print(f"   Summary      : {item['explanation']}")

    combos = unlock.get("skill_combinations", [])
    if combos:
        print("\nTop Multi-Skill Combinations:")
        for c in combos[:3]:
            print(
                f"  - {' + '.join(c['skills'])} (~{c['estimated_learning_hours']}h): "
                f"improves {c['improved_opportunities_count']} opps, "
                f"{c['crossing_readiness_threshold_count']} cross threshold"
            )


def _simulate_skill(analysis, opportunities, current_date=None):
    print("\n=== 7. Hypothetical Skill Simulation ===")
    try:
        raw_skill = input("Enter skill name to simulate learning (e.g., Git, React, Docker): ").strip()
    except EOFError:
        raw_skill = "Git"

    if not raw_skill:
        print("No skill entered.")
        return

    sim_skill = normalize_skill_name(raw_skill)
    base_skills = list(analysis["detected_skills"])
    if sim_skill.lower() in {s.lower() for s in base_skills}:
        print(f"'{sim_skill}' is already in the student's detected skills.")
        return

    # Build non-mutated copy with identical profile metadata & resume_evidence.
    hypothetical_skills = copy.deepcopy(base_skills) + [sim_skill]
    before_recs = {r["opportunity_id"]: r for r in analysis["recommendations"]}

    p = analysis["student_profile"]
    sim_profile = {
        "skills": hypothetical_skills,
        "interests": p.get("domain_interests", []) if p.get("domain_interests") != "unknown" else [],
        "resume_evidence": analysis["resume_evidence"],
    }
    after_recs = get_advanced_recommendations(
        sim_profile,
        opportunities,
        resume_evidence=analysis["resume_evidence"],
    )

    req_improved = []
    pref_improved = []
    for after in after_recs:
        oid = after["opportunity_id"]
        before = before_recs.get(oid)
        if not before:
            continue
        if after["match_score"] > before["match_score"]:
            req_improved.append((before, after))
        elif len(after.get("preferred_matched_skills", [])) > len(before.get("preferred_matched_skills", [])):
            pref_improved.append((before, after))

    print(f"\nSimulation Result for Adding '{sim_skill}' (original profile unchanged):")
    print(f"Required skill coverage improved : {len(req_improved)} opportunity(ies)")
    print(f"Preferred skill coverage improved: {len(pref_improved)} opportunity(ies)")
    for before, after in req_improved[:8]:
        print(
            f"  - [ID {after['opportunity_id']}] {after['title']}: "
            f"Match {before['match_score']}% -> {after['match_score']}% | "
            f"Relevance {before['relevance_score']} -> {after['relevance_score']}"
        )

    # Prioritize an opportunity that actually gained required skill coverage for Future-Fit preview.
    preview_pair = req_improved[0] if req_improved else (pref_improved[0] if pref_improved else None)
    if preview_pair:
        sample_opp = next(
            (o for o in opportunities if o.get("id") == preview_pair[1]["opportunity_id"]),
            None,
        )
        if sample_opp:
            ff = evaluate_future_fit(
                base_skills,
                sample_opp,
                simulated_skills=[sim_skill],
                current_date=current_date,
            )
            print(
                f"\nFuture-Fit Preview on [ID {ff['opportunity_id']}] {ff['title']}: "
                f"{ff['current_required_coverage']}% -> {ff['potential_skill_coverage']}% "
                f"(~{ff['estimated_learning_hours']}h, status: {ff['preparation_status']})"
            )


def _view_roadmap(analysis):
    rm = analysis["learning_roadmap"]
    print("\n=== 8. Personalized Learning Roadmap ===")
    print(
        f"Mode: {rm.get('mode', 'general_long_term')} | Objective: {rm.get('objective', '')} | "
        f"Pace: {rm['daily_learning_hours']}h/day | "
        f"Total Estimated: {rm['total_estimated_hours']}h (~{rm['estimated_days_at_pace']} days)"
    )
    print(f"Note: {rm['note']}\n")
    for stage in rm.get("stages", []):
        print(f"Stage {stage['stage_number']}: {stage['stage_title']}")
        for step in stage["skills"]:
            print(
                f"  * {step['skill']} (~{step['estimated_introductory_hours']}h / {step['estimated_days']}d) "
                f"[{step['proficiency_target']}]"
            )
            print(f"    Satisfied Prereqs: {_fmt_list(step['prerequisites_already_satisfied'])}")
            print(f"    Missing Prereqs  : {_fmt_list(step['missing_prerequisites'])}")
            print(f"    Practice         : {step['practice_objective']}")
            print(f"    Mini-Project     : {step['mini_project_idea']}")
            res_titles = [
                f"{r['title']} ({r.get('url') or 'URL unavailable'})"
                for r in step["free_resources"]
            ]
            print(f"    Free Resources   : {_fmt_list(res_titles)}")
            print(f"    Impact           : {step['unlock_impact_summary']}")


def _view_eligibility_and_deadlines(analysis):
    print("\n=== 9. Eligibility Conflicts & Deadline Insights ===")
    esum = analysis.get("eligibility_summary", {})
    print(
        f"Eligibility Summary: Eligible={esum.get('eligible', 0)}, "
        f"Not Eligible={esum.get('not_eligible', 0)}, Unknown={esum.get('unknown', 0)}"
    )
    conflicts = [
        r for r in analysis["recommendations"] if r["eligibility"]["status"] == "not_eligible"
    ]
    print(f"Eligibility Conflicts ({len(conflicts)}):")
    for r in conflicts:
        print(
            f"  - [ID {r['opportunity_id']}] {r['title']} | "
            f"Skill Match: {r['match_score']}% | "
            f"Unmet: {'; '.join(r['eligibility']['unmet_requirements'])}"
        )

    dl = analysis["deadline_insights"]
    print(
        f"\nDeadline Summary (Ref: {dl['reference_date']}): "
        f"Expired={dl['expired_count']}, Upcoming(<=14d)={dl['upcoming_count']}, "
        f"Missing={dl['missing_deadline_count']}"
    )
    if dl["expired_opportunities"]:
        print("Expired Opportunities:")
        for e in dl["expired_opportunities"]:
            print(f"  - [ID {e['opportunity_id']}] {e['title']} (expired {e['deadline']})")
    if dl["upcoming_deadlines"]:
        print("Upcoming Deadlines (next 5):")
        for u in dl["upcoming_deadlines"][:5]:
            print(
                f"  - [ID {u['opportunity_id']}] {u['title']} | "
                f"{u['deadline']} ({u['days_remaining']}d left, {u['preparation_time_available_hours']}h prep)"
            )


def _view_resume_evidence(analysis):
    ev = analysis["resume_evidence"]
    print("\n=== 10. Resume Evidence Intelligence ===")
    print(f"Summary: {ev['summary']}")
    print(f"Note   : {ev['note']}\n")
    for item in ev["skills"]:
        print(
            f"  - {item['skill']:24s} | Type: {item['evidence_type']:14s} | "
            f"Score: {item['evidence_score']:.2f}"
        )
        for snip in item["supporting_snippets"]:
            print(f"      Snippet: \"{snip}\"")


def _compare_two_opportunities(analysis, opportunities):
    print("\n=== 11. Compare Two Opportunities ===")
    opp_by_id = {o.get("id"): o for o in opportunities}
    sample_ids = sorted(opp_by_id.keys())[:8]
    print(f"Available sample IDs (first 8): {sample_ids} ... (1001-1050)")
    try:
        id1 = int(input("Enter first opportunity ID: ").strip())
        id2 = int(input("Enter second opportunity ID: ").strip())
    except (ValueError, EOFError):
        print("Invalid opportunity ID input.")
        return

    if id1 not in opp_by_id or id2 not in opp_by_id:
        print("One or both opportunity IDs were not found in the catalogue.")
        return

    p = analysis["student_profile"]
    flat_profile = {
        "skills": p["skills"],
        "education": p["academic_qualifications"].get("degree", "unknown"),
        "cgpa": p["academic_qualifications"].get("cgpa", "unknown"),
        "graduation_year": p["academic_qualifications"].get("graduation_year", "unknown"),
        "interests": p.get("domain_interests", []) if p.get("domain_interests") != "unknown" else [],
        "resume_evidence": analysis["resume_evidence"],
    }
    comp = compare_opportunities(opp_by_id[id1], opp_by_id[id2], flat_profile)
    for side in comp["side_by_side"]:
        print(
            f"  [ID {side['opportunity_id']}] {side['title']} | Match: {side['match_score']}% | "
            f"Relevance: {side['relevance_score']} | Eligibility: {side['eligibility_status']} | "
            f"Deadline: {side['deadline_status']} | Prep: ~{side['estimated_learning_hours']}h"
        )
    print(f"Immediate Application Priority: {comp['immediate_application_priority']}")
    print(f"Long-Term Alternative         : {comp['long_term_alternative']}")
    for reason in comp["reasons"]:
        print(f"  Reason    : {reason}")
    for diff in comp["key_differences"]:
        print(f"  Difference: {diff}")
    for toff in comp["trade_offs"]:
        print(f"  Trade-off : {toff}")
    for unc in comp["uncertainty_and_missing_info"]:
        print(f"  Uncertain : {unc}")


def _view_resume_advisor(analysis, opportunities):
    print("\n=== 12. Personalized Resume Advisor ===")
    opp_by_id = {o.get("id"): o for o in opportunities}
    try:
        raw_id = input("Enter opportunity ID [default top recommendation]: ").strip()
        target_id = int(raw_id) if raw_id else analysis["recommendations"][0]["opportunity_id"]
    except (ValueError, IndexError, EOFError):
        print("Invalid opportunity ID.")
        return

    opp = opp_by_id.get(target_id)
    if not opp:
        print(f"Opportunity ID {target_id} not found.")
        return

    p = analysis["student_profile"]
    flat_profile = {
        "skills": p["skills"],
        "projects": p["projects"],
        "internships_and_work_experience": p["internships_and_work_experience"],
        "resume_evidence": p["resume_evidence"],
        "missing_information": p["missing_information"],
    }
    advice = advise_resume_for_opportunity(flat_profile, opp)
    print(f"Target Opportunity      : [ID {advice['opportunity_id']}] {advice['opportunity_title']}")
    print(f"Relevant Existing Skills: {_fmt_list(advice['relevant_existing_skills'])}")
    print(f"Missing Required Skills : {_fmt_list(advice['missing_required_skills'])}")
    print(f"Unbacked/Unclear Skills : {_fmt_list(advice['unclear_or_unbacked_skills'])}")
    print("Emphasis Suggestions    :")
    for s in advice["emphasis_suggestions"] or ["None"]:
        print(f"  - {s}")
    print("Truthful Improvements   :")
    for s in advice["truthful_improvements"] or ["None"]:
        print(f"  - {s}")
    print("Suggested Mini-Projects :")
    for s in advice["suggested_projects_to_build"] or ["None"]:
        print(f"  - {s}")
    print(f"Note: {advice['note']}")


def _export_json(analysis):
    DEFAULT_EXPORT_PATH.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    print(f"\nExported complete analysis JSON to: {DEFAULT_EXPORT_PATH}")


def _run_quality_audit():
    print("\n=== 14. Running Independent Quality Audit ===")
    suite = unittest.defaultTestLoader.loadTestsFromName("ai_engine.test_quality_audit")
    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)


def _print_menu(resume_path, analysis):
    print("\n" + "=" * 60)
    print("BEYOND Advanced AI Engine 2.0 — Interactive Testing Console")
    print(f"Active Resume: {resume_path.name} | Skills: {len(analysis['detected_skills'])} | Opportunities: {len(analysis['recommendations'])}")
    print("=" * 60)
    print(" 1. View extracted student profile")
    print(" 2. View internship recommendations")
    print(" 3. View job recommendations")
    print(" 4. View all opportunity recommendations")
    print(" 5. View recommended career paths")
    print(" 6. View Opportunity Unlock analysis")
    print(" 7. Simulate learning a new skill")
    print(" 8. Generate personalised learning roadmap")
    print(" 9. Check opportunity eligibility and deadlines")
    print("10. View resume evidence")
    print("11. Compare two opportunities")
    print("12. Generate resume improvement suggestions")
    print("13. Export complete analysis to JSON")
    print("14. Run independent quality audit")
    print("15. Load a different PDF resume")
    print(" 0. Exit")


def main():
    if not DEFAULT_OPPS_PATH.is_file():
        print(f"Error: Demo opportunities file missing at '{DEFAULT_OPPS_PATH}'.")
        return 1
    if not DEFAULT_RESUME_PATH.is_file():
        print(f"Error: Sample resume missing at '{DEFAULT_RESUME_PATH}'.")
        return 1

    opportunities = _load_opportunities()
    resume_path = DEFAULT_RESUME_PATH
    analysis = _run_analysis(resume_path, opportunities)

    while True:
        _print_menu(resume_path, analysis)
        try:
            choice = input("Select an option (0-15): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting console.")
            break

        if choice == "0":
            print("Goodbye.")
            break
        elif choice == "1":
            _view_profile(analysis)
        elif choice == "2":
            _view_filtered_recommendations(analysis, "internships", "2. Internship Recommendations")
        elif choice == "3":
            _view_filtered_recommendations(analysis, "jobs", "3. Job Recommendations")
        elif choice == "4":
            _view_filtered_recommendations(analysis, None, "4. All Opportunity Recommendations")
        elif choice == "5":
            _view_careers(analysis)
        elif choice == "6":
            _view_unlock_analysis(analysis)
        elif choice == "7":
            _simulate_skill(analysis, opportunities)
        elif choice == "8":
            _view_roadmap(analysis)
        elif choice == "9":
            _view_eligibility_and_deadlines(analysis)
        elif choice == "10":
            _view_resume_evidence(analysis)
        elif choice == "11":
            _compare_two_opportunities(analysis, opportunities)
        elif choice == "12":
            _view_resume_advisor(analysis, opportunities)
        elif choice == "13":
            _export_json(analysis)
        elif choice == "14":
            _run_quality_audit()
        elif choice == "15":
            try:
                new_path_str = input("Enter path to PDF resume: ").strip()
            except EOFError:
                continue
            new_path = Path(new_path_str)
            if not new_path.is_file():
                print(f"Error: File not found at '{new_path}'. Keeping current resume.")
                continue
            resume_path = new_path
            analysis = _run_analysis(resume_path, opportunities)
            print(f"Loaded and analyzed '{resume_path}'.")
        else:
            print(f"Invalid option '{choice}'. Please enter a number between 0 and 15.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
