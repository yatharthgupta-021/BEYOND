import { useState } from 'react';
import { Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import { useApp } from '../context/AppContext.jsx';
import { getCareerPath } from '../services/api.js';
import { formatEligibility, isFiniteNumber } from '../services/adapters.js';

export default function CareerDiscoveryPage() {
  const { advancedAnalysis, activeSkills, studentProfile } = useApp();
  const careerPaths = Array.isArray(advancedAnalysis?.career_paths)
    ? advancedAnalysis.career_paths
    : [];

  const [targetSkillsText, setTargetSkillsText] = useState('FastAPI, Docker, System Design');
  const [plan, setPlan] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function handlePlan(e) {
    e.preventDefault();
    const targetSkills = targetSkillsText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    if (targetSkills.length === 0) {
      setError('Enter at least one target skill to plan a transition.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const res = await getCareerPath({
        current_skills: activeSkills,
        target_skills: targetSkills,
        weekly_hours: Number(studentProfile.weekly_hours) || 10,
        branch: studentProfile.branch || null,
        academic_year: studentProfile.academic_year ? Number(studentProfile.academic_year) : null,
        cgpa:
          studentProfile.cgpa !== '' && studentProfile.cgpa !== null
            ? Number(studentProfile.cgpa)
            : null,
      });
      setPlan(res);
    } catch (err) {
      setError(err.message || 'Could not compute transition plan.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <DashboardLayout
      title="Explore your career paths"
      kicker="CAREER ALIGNMENT"
      subtitle="Compare career tracks matched to your skills, see core skill gaps, and plan your next transition."
    >
      {careerPaths.length === 0 ? (
        <div className="state-box">
          <h3>No career paths analysed yet</h3>
          <p className="muted">
            Upload your resume or complete your student profile to see career tracks aligned with
            your skills.
          </p>
          <Link className="btn btn-sm" to="/onboarding">
            Complete onboarding ↗
          </Link>
        </div>
      ) : (
        <div className="result-grid">
          {careerPaths.map((cp) => {
            const alignment = isFiniteNumber(cp.current_skill_alignment)
              ? cp.current_skill_alignment
              : null;
            return (
              <article className="result-card" key={cp.role_name}>
                <div className="card-top">
                  <span className="tag">{cp.domain || 'Career Track'}</span>
                  <strong className="score">
                    {alignment !== null ? `${alignment}% aligned` : 'Alignment unavailable'}
                  </strong>
                </div>
                <h3>{cp.role_name}</h3>
                {alignment !== null && (
                  <div className="progress">
                    <div style={{ width: `${Math.max(0, Math.min(100, alignment))}%` }} />
                  </div>
                )}

                {cp.explanation && <p>{cp.explanation}</p>}

                <strong>Existing relevant skills</strong>
                <div className="tags">
                  {(cp.matched_core_skills || []).length > 0 ? (
                    cp.matched_core_skills.map((s) => (
                      <span className="tag" key={s}>
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="muted">None matched yet</span>
                  )}
                </div>

                <strong>Skills to develop</strong>
                <div className="tags">
                  {(cp.missing_core_skills || []).length > 0 ? (
                    cp.missing_core_skills.map((s) => (
                      <span className="tag missing" key={s}>
                        {s}
                      </span>
                    ))
                  ) : (
                    <span className="muted">Core skills covered</span>
                  )}
                </div>

                {(cp.recommended_next_steps || []).length > 0 && (
                  <div>
                    <strong>Suggested learning direction</strong>
                    <ul className="advice-list">
                      {cp.recommended_next_steps.map((step, i) => (
                        <li key={i}>{step}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {(cp.relevant_opportunities || []).length > 0 && (
                  <div>
                    <strong>Relevant opportunities</strong>
                    <ul className="compact-list">
                      {cp.relevant_opportunities.slice(0, 3).map((op) => {
                        const elig = formatEligibility(op.eligibility_status);
                        return (
                          <li key={op.opportunity_id}>
                            <Link to={`/opportunities/${op.opportunity_id}`}>{op.title}</Link>
                            <span>
                              {op.student_skill_coverage}% skill fit · {elig.label}
                            </span>
                          </li>
                        );
                      })}
                    </ul>
                  </div>
                )}

                {cp.disclaimer && <small className="muted">{cp.disclaimer}</small>}

                <div className="opp-actions">
                  <Link className="btn-link" to="/learning-roadmap?mode=career_path">
                    Build career learning plan →
                  </Link>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <div className="panel-card">
        <span className="kicker">SKILL TRANSITION PLANNER</span>
        <h2>Plan a custom skill transition</h2>
        <p className="muted">
          Enter target skills you want to learn to see a prerequisite-ordered week-by-week
          estimate.
        </p>
        <form className="filter-bar" onSubmit={handlePlan}>
          <input
            type="text"
            value={targetSkillsText}
            onChange={(e) => setTargetSkillsText(e.target.value)}
            placeholder="Target skills (comma-separated)"
            aria-label="Target skills"
          />
          <button type="submit" className="btn btn-sm" disabled={busy}>
            {busy ? 'Planning…' : 'Generate transition plan ↗'}
          </button>
        </form>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {plan && (
          <div className="page-stack">
            <p className="muted">
              Estimated {plan.total_estimated_hours} hours across {plan.total_weeks} weeks (at{' '}
              {plan.weekly_hours} hrs/week).
            </p>
            {plan.steps.length === 0 ? (
              <p className="muted">Your current profile already includes all target skills.</p>
            ) : (
              <div className="provenance-grid">
                {plan.steps.map((step) => (
                  <div className="detail-meta-box" key={step.order}>
                    <strong>
                      Step {step.order}: {step.skill}
                    </strong>
                    <p className="muted">
                      Weeks {step.start_week}–{step.end_week} (Est. {step.estimated_hours}h) ·
                      Supports {step.unlocks_count} roles
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
