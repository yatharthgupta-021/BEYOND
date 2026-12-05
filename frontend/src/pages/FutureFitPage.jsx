import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import { useApp } from '../context/AppContext.jsx';
import { getOpportunities, simulateSkills } from '../services/api.js';
import {
  adaptFutureFitResponse,
  formatHours,
  formatPercent,
  isFiniteNumber,
} from '../services/adapters.js';

export default function FutureFitPage() {
  const [searchParams] = useSearchParams();
  const { activeSkills, advancedAnalysis } = useApp();

  const initialSkills = useMemo(() => {
    const param = searchParams.get('skills');
    if (param) {
      return param
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
    }
    return ['Docker', 'FastAPI'];
  }, [searchParams]);

  const [selectedSkills, setSelectedSkills] = useState(initialSkills);
  const [skillInput, setSkillInput] = useState('');
  const [opportunityId, setOpportunityId] = useState(searchParams.get('opportunityId') || '');
  const [catalogue, setCatalogue] = useState([]);
  const [rawResult, setRawResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getOpportunities({ limit: 200 })
      .then((res) => setCatalogue(res.items || []))
      .catch(() => {});
  }, []);

  const catalogueMap = useMemo(
    () => new Map(catalogue.map((o) => [String(o.id), o])),
    [catalogue]
  );

  const suggestedSkills = useMemo(() => {
    const fromTop = Array.isArray(advancedAnalysis?.top_skills_to_learn)
      ? advancedAnalysis.top_skills_to_learn.map((item) =>
          typeof item === 'string' ? item : item?.skill
        )
      : [];
    const fromUnlock = Array.isArray(advancedAnalysis?.opportunity_unlock_analysis?.single_skill_impacts)
      ? advancedAnalysis.opportunity_unlock_analysis.single_skill_impacts.map((s) => s.skill)
      : [];
    const activeLower = new Set(activeSkills.map((s) => s.toLowerCase()));
    const selectedLower = new Set(selectedSkills.map((s) => s.toLowerCase()));
    const merged = [...new Set([...fromUnlock, ...fromTop].filter(Boolean))];
    return merged
      .filter((s) => !activeLower.has(s.toLowerCase()) && !selectedLower.has(s.toLowerCase()))
      .slice(0, 8);
  }, [advancedAnalysis, activeSkills, selectedSkills]);

  function addSkill(name) {
    const clean = String(name || '').trim();
    if (!clean) {
      setError('Enter a skill name before adding.');
      return;
    }
    if (selectedSkills.some((s) => s.toLowerCase() === clean.toLowerCase())) {
      setError(`"${clean}" is already in your simulation list.`);
      return;
    }
    setError('');
    setSelectedSkills((prev) => [...prev, clean]);
    setSkillInput('');
  }

  function removeSkill(name) {
    setSelectedSkills((prev) => prev.filter((s) => s !== name));
    setError('');
  }

  async function handleSimulate(e) {
    e.preventDefault();
    if (selectedSkills.length === 0) {
      setError('Add at least one hypothetical skill to simulate.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const res = await simulateSkills({
        student_skills: activeSkills,
        simulated_skills: selectedSkills,
        opportunity_id: opportunityId ? Number(opportunityId) || opportunityId : null,
        top_k: 8,
      });
      setRawResult(res);
    } catch (err) {
      setError(err.message || 'Unable to run skill simulation right now.');
    } finally {
      setBusy(false);
    }
  }

  const adapted = useMemo(
    () => (rawResult ? adaptFutureFitResponse(rawResult, catalogueMap) : null),
    [rawResult, catalogueMap]
  );

  const roadmapHref = opportunityId
    ? `/learning-roadmap?opportunityId=${opportunityId}`
    : '/learning-roadmap';

  return (
    <DashboardLayout
      title="Discover your future potential"
      kicker="WHAT-IF SKILL SIMULATOR"
      subtitle="Test how learning new skills could improve your readiness across upcoming opportunities."
    >
      <div className="panel-card">
        <h2>Choose skills to simulate</h2>
        <p className="muted">
          Your current skills ({activeSkills.length}):{' '}
          {activeSkills.length > 0
            ? activeSkills.join(', ')
            : 'No skills loaded yet — simulation starts from a blank skill baseline'}
        </p>

        <form className="profile-form" onSubmit={handleSimulate}>
          <div className="form-grid">
            <label>
              <span>Add a skill to simulate</span>
              <div className="chip-input-row">
                <input
                  type="text"
                  value={skillInput}
                  onChange={(e) => setSkillInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      addSkill(skillInput);
                    }
                  }}
                  placeholder="e.g. Docker, FastAPI, TypeScript"
                />
                <button
                  type="button"
                  className="btn btn-outline-dark btn-sm"
                  onClick={() => addSkill(skillInput)}
                >
                  Add +
                </button>
              </div>
            </label>

            <label>
              <span>Target opportunity (optional)</span>
              <select
                value={opportunityId}
                onChange={(e) => setOpportunityId(e.target.value)}
              >
                <option value="">Top opportunities in catalogue</option>
                {catalogue.map((o) => (
                  <option key={o.id} value={o.id}>
                    #{o.id} — {o.title}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div>
            <small className="muted">Selected hypothetical skills ({selectedSkills.length}):</small>
            <div className="tags">
              {selectedSkills.length > 0 ? (
                selectedSkills.map((s) => (
                  <button
                    type="button"
                    key={s}
                    className="tag tag-removable"
                    onClick={() => removeSkill(s)}
                    aria-label={`Remove ${s}`}
                    title={`Remove ${s}`}
                  >
                    {s} ✕
                  </button>
                ))
              ) : (
                <span className="muted">No skills selected yet.</span>
              )}
            </div>
          </div>

          {suggestedSkills.length > 0 && (
            <div>
              <small className="muted">Recommended high-impact skills from your profile:</small>
              <div className="tags">
                {suggestedSkills.map((s) => (
                  <button
                    type="button"
                    key={s}
                    className="filter-pill"
                    onClick={() => addSkill(s)}
                  >
                    + {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          <div className="hero-cta-row">
            <button type="submit" className="btn btn-sm" disabled={busy}>
              {busy ? 'Simulating potential…' : 'Simulate potential ↗'}
            </button>
            <Link className="btn btn-outline-dark btn-sm" to={roadmapHref}>
              Build learning plan →
            </Link>
          </div>
        </form>
      </div>

      {adapted && (
        <div className="page-stack">
          <div className="notice-banner" role="note">
            <strong>Hypothetical simulation only:</strong> These numbers estimate technical skill
            coverage if you learn the selected skills. They do not guarantee eligibility or
            selection.
          </div>

          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kicker">OPPORTUNITIES IMPROVED</span>
              <strong>{adapted.summary.improvedOpportunitiesCount}</strong>
              <small className="muted">Among evaluated opportunities</small>
            </div>
            <div className="kpi-card">
              <span className="kicker">CROSSING {adapted.readinessThreshold}% READINESS</span>
              <strong>{adapted.summary.newlyActionableCount}</strong>
              <small className="muted">Newly reaching target skill threshold</small>
            </div>
            <div className="kpi-card">
              <span className="kicker">ESTIMATED LEARNING EFFORT</span>
              <strong>
                {adapted.summary.minEstimatedHours !== null
                  ? adapted.summary.minEstimatedHours === adapted.summary.maxEstimatedHours
                    ? formatHours(adapted.summary.minEstimatedHours)
                    : `${adapted.summary.minEstimatedHours}–${adapted.summary.maxEstimatedHours}h`
                  : 'Unavailable'}
              </strong>
              <small className="muted">Introductory familiarity estimate</small>
            </div>
          </div>

          {adapted.singleImpacts.length > 0 && (
            <div className="panel-card">
              <h3>Catalogue-wide skill impact</h3>
              <div className="provenance-grid">
                {adapted.singleImpacts.slice(0, 4).map((imp) => (
                  <div className="detail-meta-box" key={imp.skill}>
                    <div className="card-top">
                      <strong>{imp.skill}</strong>
                      <span className="tag">
                        {imp.improved_opportunities_count} improved ·{' '}
                        {imp.newly_actionable_count} newly actionable
                      </span>
                    </div>
                    <p className="muted">{imp.explanation}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {adapted.items.length === 0 ? (
            <div className="state-box">
              <h3>No simulation results returned</h3>
              <p className="muted">
                Try selecting a different target opportunity or adding different skills.
              </p>
            </div>
          ) : (
            <div className="result-grid">
              {adapted.items.map((item, idx) => (
                <article className="result-card" key={item.opportunityId || idx}>
                  <div className="card-top">
                    <span className="tag">{item.preparationStatus || 'Simulation'}</span>
                    {isFiniteNumber(item.deltaPoints) && (
                      <strong className="score">
                        {item.deltaPoints > 0 ? `+${item.deltaPoints} pts` : '0 pts change'}
                      </strong>
                    )}
                  </div>

                  <h3>
                    <Link to={`/opportunities/${item.opportunityId}`} className="card-title-link">
                      {item.title}
                    </Link>
                  </h3>

                  <div className="sim-bars">
                    <div className="sim-bar-row">
                      <div className="card-top">
                        <small className="muted">Current readiness</small>
                        <strong>{formatPercent(item.beforeCoverage)}</strong>
                      </div>
                      <div className="progress">
                        <div
                          style={{
                            width: `${isFiniteNumber(item.beforeCoverage) ? item.beforeCoverage : 0}%`,
                          }}
                        />
                      </div>
                    </div>
                    <div className="sim-bar-row">
                      <div className="card-top">
                        <small className="muted">Simulated readiness</small>
                        <strong>{formatPercent(item.afterCoverage)}</strong>
                      </div>
                      <div className="progress progress-after">
                        <div
                          style={{
                            width: `${isFiniteNumber(item.afterCoverage) ? item.afterCoverage : 0}%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>

                  {item.recommendedAction && <p>{item.recommendedAction}</p>}

                  <div className="opp-meta">
                    <small>
                      Estimated learning effort: {formatHours(item.estimatedLearningHours)}
                      {isFiniteNumber(item.availablePrepDays)
                        ? ` · ${item.availablePrepDays} days left (${item.feasibility.label})`
                        : ` · ${item.feasibility.label}`}
                    </small>
                    {item.eligibilityText && (
                      <small>Eligibility criteria: {item.eligibilityText}</small>
                    )}
                  </div>

                  {item.simulatedMatchedSkills.length > 0 && (
                    <div className="tags">
                      {item.simulatedMatchedSkills.map((s) => (
                        <span className="tag" key={s}>
                          Simulated: {s}
                        </span>
                      ))}
                    </div>
                  )}

                  {item.remainingGaps.length > 0 && (
                    <div className="tags">
                      {item.remainingGaps.map((s) => (
                        <span className="tag missing" key={s}>
                          Remaining gap: {s}
                        </span>
                      ))}
                    </div>
                  )}

                  {item.prerequisites.length > 0 && (
                    <small className="muted">
                      Prerequisites needed: {item.prerequisites.join(', ')}
                    </small>
                  )}

                  <div className="opp-actions">
                    <Link
                      className="btn-link"
                      to={`/learning-roadmap?opportunityId=${item.opportunityId}`}
                    >
                      Open learning plan →
                    </Link>
                    <Link className="btn-link" to={`/opportunities/${item.opportunityId}`}>
                      View details →
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
