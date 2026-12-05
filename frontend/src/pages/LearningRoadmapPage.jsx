import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import { useApp } from '../context/AppContext.jsx';
import { getAdvancedRoadmap, getOpportunities } from '../services/api.js';
import {
  adaptRoadmapResponse,
  formatHours,
  isFiniteNumber,
} from '../services/adapters.js';

const MODES = [
  { value: 'upcoming_deadlines', label: 'Upcoming deadlines' },
  { value: 'selected_opportunity', label: 'Selected opportunity' },
  { value: 'career_path', label: 'Career path' },
  { value: 'budget_max_impact', label: 'Time-budget max impact' },
  { value: 'general_long_term', label: 'General long-term' },
];

const CHECKLIST_KEY = 'beyond_roadmap_checklist_v1';

export default function LearningRoadmapPage() {
  const [searchParams] = useSearchParams();
  const { activeSkills, studentProfile, advancedAnalysis } = useApp();

  const initialOppId = searchParams.get('opportunityId') || '';
  const initialMode = searchParams.get('mode') || (initialOppId ? 'selected_opportunity' : 'upcoming_deadlines');

  const [mode, setMode] = useState(initialMode);
  const [opportunityId, setOpportunityId] = useState(initialOppId);
  const [dailyHours, setDailyHours] = useState(
    Number(((Number(studentProfile.weekly_hours) || 14) / 7).toFixed(1))
  );
  const [timeBudget, setTimeBudget] = useState(30);
  const [maxSkills, setMaxSkills] = useState(6);
  const [catalogue, setCatalogue] = useState([]);
  const [rawRoadmap, setRawRoadmap] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [completedSteps, setCompletedSteps] = useState(() => {
    try {
      const saved = localStorage.getItem(CHECKLIST_KEY);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    getOpportunities({ limit: 200 })
      .then((res) => setCatalogue(res.items || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(CHECKLIST_KEY, JSON.stringify(completedSteps));
    } catch {
      // Ignore storage errors
    }
  }, [completedSteps]);

  function toggleCompleted(skillName) {
    setCompletedSteps((prev) =>
      prev.includes(skillName) ? prev.filter((s) => s !== skillName) : [...prev, skillName]
    );
  }

  async function handleGenerate(e) {
    e.preventDefault();
    if (mode === 'selected_opportunity' && !opportunityId) {
      setError('Please select a target opportunity before generating this roadmap.');
      return;
    }
    const hoursNum = Number(dailyHours);
    if (!Number.isFinite(hoursNum) || hoursNum < 0.5 || hoursNum > 16) {
      setError('Daily learning commitment must be between 0.5 and 16 hours.');
      return;
    }
    if (mode === 'budget_max_impact') {
      const budgetNum = Number(timeBudget);
      if (!Number.isFinite(budgetNum) || budgetNum < 1) {
        setError('Time budget must be at least 1 hour.');
        return;
      }
    }

    setBusy(true);
    setError('');
    try {
      const res = await getAdvancedRoadmap({
        student_skills: activeSkills,
        mode,
        opportunity_id:
          mode === 'selected_opportunity' && opportunityId
            ? Number(opportunityId) || opportunityId
            : null,
        daily_learning_hours: hoursNum,
        max_skills: Number(maxSkills) || 6,
        time_budget_hours: mode === 'budget_max_impact' ? Number(timeBudget) : null,
      });
      setRawRoadmap(res.roadmap);
    } catch (err) {
      setError(err.message || 'Unable to generate learning plan.');
      setRawRoadmap(null);
    } finally {
      setBusy(false);
    }
  }

  const adapted = useMemo(
    () => adaptRoadmapResponse(rawRoadmap, Number(dailyHours)),
    [rawRoadmap, dailyHours]
  );

  const careerPaths = Array.isArray(advancedAnalysis?.career_paths)
    ? advancedAnalysis.career_paths
    : [];

  return (
    <DashboardLayout
      title="Build your personalised learning plan"
      kicker="STEP-BY-STEP STUDY PLANNER"
      subtitle="Generate a prerequisite-ordered roadmap tailored to your available study hours and goals."
    >
      <div className="panel-card">
        <h2>Configure your learning plan</h2>
        <form className="profile-form" onSubmit={handleGenerate}>
          <div className="form-grid">
            <label>
              <span>Planning focus</span>
              <select
                value={mode}
                onChange={(e) => {
                  setMode(e.target.value);
                  setError('');
                }}
              >
                {MODES.map((m) => (
                  <option key={m.value} value={m.value}>
                    {m.label}
                  </option>
                ))}
              </select>
            </label>

            {mode === 'selected_opportunity' && (
              <label>
                <span>Target opportunity *</span>
                <select
                  value={opportunityId}
                  onChange={(e) => setOpportunityId(e.target.value)}
                >
                  <option value="">Choose an opportunity…</option>
                  {catalogue.map((o) => (
                    <option key={o.id} value={o.id}>
                      #{o.id} — {o.title}
                    </option>
                  ))}
                </select>
              </label>
            )}

            <label>
              <span>Daily learning commitment (hours)</span>
              <input
                type="number"
                step="0.5"
                min="0.5"
                max="16"
                value={dailyHours}
                onChange={(e) => setDailyHours(e.target.value)}
              />
            </label>

            {mode === 'budget_max_impact' && (
              <label>
                <span>Total time budget (hours)</span>
                <input
                  type="number"
                  min="1"
                  max="500"
                  value={timeBudget}
                  onChange={(e) => setTimeBudget(e.target.value)}
                />
              </label>
            )}

            <label>
              <span>Maximum skills to include</span>
              <select value={maxSkills} onChange={(e) => setMaxSkills(Number(e.target.value))}>
                <option value={3}>Up to 3 skills</option>
                <option value={6}>Up to 6 skills</option>
                <option value={10}>Up to 10 skills</option>
              </select>
            </label>
          </div>

          {mode === 'career_path' && careerPaths.length > 0 && (
            <p className="muted">
              Aligning with your top career track: <strong>{careerPaths[0].role_name}</strong>.
            </p>
          )}

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          <button type="submit" className="btn btn-sm" disabled={busy}>
            {busy ? 'Building learning plan…' : 'Generate learning plan ↗'}
          </button>
        </form>
      </div>

      {!error && adapted && (
        <div className="panel-card page-stack">
          <div className="card-top">
            <div>
              <span className="kicker">PLAN FOCUS: {adapted.modeLabel}</span>
              <h3>
                {adapted.totalEstimatedHours !== null
                  ? `Estimated total: ${formatHours(adapted.totalEstimatedHours)}`
                  : 'Generated study plan'}
              </h3>
              {adapted.objective && <p className="muted">Goal: {adapted.objective}</p>}
            </div>
            <div className="card-badges">
              {isFiniteNumber(adapted.estimatedDays) && (
                <span className="tag">
                  Estimate: ~{adapted.estimatedDays} days ({adapted.dailyLearningHours}h/day)
                </span>
              )}
              <span className="tag demo-badge">{adapted.feasibility.label}</span>
            </div>
          </div>

          {adapted.note && (
            <div className="notice-banner" role="note">
              {adapted.note} Checking off steps below tracks your local study progress only and does
              not alter your verified skills.
            </div>
          )}

          {adapted.totalSteps === 0 ? (
            <div className="state-box">
              <h3>No additional skills required for this target</h3>
              <p className="muted">
                Your current skill set already covers the target skills for this selection.
                {adapted.applyImmediatelyRecommended
                  ? ' You are ready to prepare and submit your application.'
                  : ' Try another planning mode or target opportunity to explore further growth.'}
              </p>
              {mode === 'selected_opportunity' && opportunityId && (
                <Link className="btn btn-sm" to={`/opportunities/${opportunityId}`}>
                  Review opportunity details →
                </Link>
              )}
            </div>
          ) : (
            <div className="timeline-stack">
              {adapted.stages.map((stage) => (
                <div className="timeline-stage" key={stage.stageNumber}>
                  <div className="stage-header">
                    <span className="tag">Phase {stage.stageNumber}</span>
                    <h4>{stage.stageTitle}</h4>
                  </div>

                  <div className="timeline-list">
                    {stage.skills.map((step, idx) => {
                      const done = completedSteps.includes(step.skill);
                      return (
                        <div
                          className={`detail-meta-box timeline-item ${done ? 'step-done' : ''}`}
                          key={step.skill || idx}
                        >
                          <div className="card-top">
                            <label className="checkbox-inline">
                              <input
                                type="checkbox"
                                checked={done}
                                onChange={() => toggleCompleted(step.skill)}
                              />
                              <strong>
                                Step {idx + 1}: {step.skill}
                              </strong>
                            </label>
                            {isFiniteNumber(step.estimatedHours) && (
                              <span className="tag">
                                Est. {step.estimatedHours}h
                                {isFiniteNumber(step.estimatedDays)
                                  ? ` (~${step.estimatedDays}d)`
                                  : ''}
                              </span>
                            )}
                          </div>

                          {step.unlockImpact && <p className="muted">{step.unlockImpact}</p>}
                          {step.practiceObjective && (
                            <p className="muted">
                              <strong>Milestone:</strong> {step.practiceObjective}
                            </p>
                          )}
                          {step.miniProjectIdea && (
                            <p className="muted">
                              <strong>Mini-project:</strong> {step.miniProjectIdea}
                            </p>
                          )}

                          {step.satisfiedPrerequisites.length > 0 && (
                            <small className="muted">
                              Prerequisites satisfied: {step.satisfiedPrerequisites.join(', ')}
                            </small>
                          )}
                          {step.missingPrerequisites.length > 0 && (
                            <small className="muted">
                              Prerequisites to cover first: {step.missingPrerequisites.join(', ')}
                            </small>
                          )}

                          {step.resources.length > 0 && (
                            <ul className="compact-list">
                              {step.resources.map((res, rIdx) => (
                                <li key={rIdx}>
                                  {res.url ? (
                                    <a href={res.url} target="_blank" rel="noreferrer">
                                      {res.title} ({res.type || 'Resource'}) ↗
                                    </a>
                                  ) : (
                                    <span>
                                      {res.title} {res.provider ? `(${res.provider})` : ''}
                                    </span>
                                  )}
                                </li>
                              ))}
                            </ul>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
