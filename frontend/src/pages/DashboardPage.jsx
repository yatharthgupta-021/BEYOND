import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import OpportunityCard from '../components/OpportunityCard.jsx';
import { useApp } from '../context/AppContext.jsx';
import { compareOpportunities, getOpportunities } from '../services/api.js';
import {
  adaptComparisonResponse,
  formatEligibility,
  formatHours,
  isFiniteNumber,
} from '../services/adapters.js';

export default function DashboardPage() {
  const {
    recommendationData,
    advancedAnalysis,
    activeSkills,
    studentProfile,
    compareIds,
    setCompareIds,
    syncProfileAndAnalyze,
  } = useApp();

  const [catalogue, setCatalogue] = useState([]);
  const [oppA, setOppA] = useState(compareIds[0] || '');
  const [oppB, setOppB] = useState(compareIds[1] || '');
  const [rawCompare, setRawCompare] = useState(null);
  const [compareBusy, setCompareBusy] = useState(false);
  const [compareError, setCompareError] = useState('');
  const [analyzeBusy, setAnalyzeBusy] = useState(false);
  const [analyzeError, setAnalyzeError] = useState('');

  useEffect(() => {
    let active = true;
    getOpportunities({ limit: 200 })
      .then((res) => {
        if (!active) return;
        const items = Array.isArray(res?.items) ? res.items : [];
        setCatalogue(items);
        if (!oppA && items[0]) setOppA(String(items[0].id));
        if (!oppB && items[1]) setOppB(String(items[1].id));
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (compareIds[0]) setOppA(String(compareIds[0]));
    if (compareIds[1]) setOppB(String(compareIds[1]));
  }, [compareIds]);

  async function handleRunCompare(e) {
    e.preventDefault();
    if (!oppA || !oppB || oppA === oppB) {
      setCompareError('Select two different opportunities to compare.');
      return;
    }
    setCompareBusy(true);
    setCompareError('');
    try {
      const res = await compareOpportunities({
        opportunity_id_a: Number(oppA) || oppA,
        opportunity_id_b: Number(oppB) || oppB,
        skills: activeSkills,
        education: studentProfile?.education || null,
        academic_year: studentProfile?.academic_year ? Number(studentProfile.academic_year) : null,
        cgpa:
          studentProfile?.cgpa !== '' &&
          studentProfile?.cgpa !== null &&
          studentProfile?.cgpa !== undefined
            ? Number(studentProfile.cgpa)
            : null,
        daily_learning_hours: Number(((Number(studentProfile?.weekly_hours) || 14) / 7).toFixed(2)),
      });
      setRawCompare(res?.comparison || null);
    } catch (err) {
      setCompareError(err.message || 'Comparison failed.');
    } finally {
      setCompareBusy(false);
    }
  }

  async function handleQuickAnalyze() {
    setAnalyzeBusy(true);
    setAnalyzeError('');
    try {
      await syncProfileAndAnalyze();
    } catch (err) {
      setAnalyzeError(err.message || 'Unable to run analysis.');
    } finally {
      setAnalyzeBusy(false);
    }
  }

  const eligibility =
    advancedAnalysis?.eligibility_summary && typeof advancedAnalysis.eligibility_summary === 'object'
      ? advancedAnalysis.eligibility_summary
      : null;
  const deadlines =
    advancedAnalysis?.deadline_insights && typeof advancedAnalysis.deadline_insights === 'object'
      ? advancedAnalysis.deadline_insights
      : null;
  const groups =
    advancedAnalysis?.recommendation_groups &&
    typeof advancedAnalysis.recommendation_groups === 'object'
      ? advancedAnalysis.recommendation_groups
      : null;

  const allAdvRecs = useMemo(() => {
    const list =
      advancedAnalysis?.active_recommendations ??
      advancedAnalysis?.recommendations ??
      recommendationData?.recommendations;
    return Array.isArray(list) ? list.filter((r) => r && typeof r === 'object') : [];
  }, [advancedAnalysis, recommendationData]);

  const recById = useMemo(() => {
    const baseList = Array.isArray(advancedAnalysis?.recommendations)
      ? advancedAnalysis.recommendations
      : allAdvRecs;
    return new Map(
      baseList
        .filter((r) => r && typeof r === 'object')
        .map((r) => [String(r.opportunity_id ?? r.id), r])
    );
  }, [advancedAnalysis, allAdvRecs]);

  const resolveRecList = (rawList, fallbackType) => {
    if (Array.isArray(rawList)) {
      const resolved = rawList
        .map((entry) => {
          if (entry && typeof entry === 'object') return entry;
          return recById.get(String(entry)) || null;
        })
        .filter(Boolean);
      if (resolved.length > 0) return resolved;
    }
    return allAdvRecs.filter(
      (r) => String(r.type || '').toLowerCase() === fallbackType.toLowerCase()
    );
  };

  const internships = resolveRecList(advancedAnalysis?.internship_recommendations, 'Internship');
  const jobs = resolveRecList(advancedAnalysis?.job_recommendations, 'Job');
  const comparison = useMemo(() => adaptComparisonResponse(rawCompare), [rawCompare]);

  const priorityLabel =
    comparison?.immediatePriorityId && typeof comparison.immediatePriorityId === 'object'
      ? comparison.immediatePriorityId.opportunity_id ?? comparison.immediatePriorityId.title ?? ''
      : comparison?.immediatePriorityId;

  return (
    <DashboardLayout
      title="Student Dashboard"
      kicker="STUDENT INTELLIGENCE HUB"
      subtitle="Personalised matches, eligibility checks, deadline tracking, and career planning tools."
    >
      {!recommendationData && !advancedAnalysis && (
        <div className="panel-card highlight-panel">
          <span className="kicker">GET STARTED</span>
          <h2>No resume or profile analysed yet</h2>
          <p className="muted">
            Upload your resume or enter your profile details to unlock personalised matches, skill
            provenance, future potential simulation, and learning plans.
          </p>
          {analyzeError && (
            <p className="error" role="alert">
              {analyzeError}
            </p>
          )}
          <div className="hero-cta-row">
            <Link className="btn" to="/onboarding">
              Start onboarding / Upload resume ↗
            </Link>
            {studentProfile?.skills?.length > 0 && (
              <button
                type="button"
                className="btn btn-outline-dark"
                disabled={analyzeBusy}
                onClick={handleQuickAnalyze}
              >
                {analyzeBusy ? 'Analysing profile…' : 'Run analysis from saved skills'}
              </button>
            )}
          </div>
        </div>
      )}

      <div className="kpi-grid">
        <div className="kpi-card">
          <span className="kicker">DETECTED SKILLS</span>
          <strong>{activeSkills.length}</strong>
          <small className="muted">
            <Link to="/skill-passport">View your skills and strengths →</Link>
          </small>
        </div>
        <div className="kpi-card">
          <span className="kicker">ELIGIBILITY CHECK</span>
          <strong>{eligibility && isFiniteNumber(eligibility.eligible) ? eligibility.eligible : '—'}</strong>
          <small className="muted">
            {eligibility
              ? `${eligibility.eligible ?? 0} eligible · ${eligibility.not_eligible ?? 0} ineligible · ${eligibility.unknown ?? 0} need verification`
              : 'Run analysis to evaluate eligibility'}
          </small>
        </div>
        <div className="kpi-card">
          <span className="kicker">DEADLINE TRACKING</span>
          <strong>
            {deadlines && isFiniteNumber(deadlines.upcoming_count) ? deadlines.upcoming_count : '—'}
          </strong>
          <small className="muted">
            {deadlines
              ? `${deadlines.upcoming_count ?? 0} closing soon · ${deadlines.expired_count ?? 0} expired`
              : 'Tracks prep time vs. deadlines'}
          </small>
        </div>
        <div className="kpi-card">
          <span className="kicker">ACTIONABLE MATCHES</span>
          <strong>{allAdvRecs.length}</strong>
          <small className="muted">
            {internships.length} internships · {jobs.length} jobs
          </small>
        </div>
      </div>

      {groups && (
        <div className="notice-banner" role="note">
          <strong>Actionability breakdown:</strong>{' '}
          {Array.isArray(groups.ready_to_apply) ? groups.ready_to_apply.length : 0} Ready to Apply ·{' '}
          {Array.isArray(groups.prepare_and_apply) ? groups.prepare_and_apply.length : 0} Prepare &amp; Apply ·{' '}
          {Array.isArray(groups.growth_opportunities) ? groups.growth_opportunities.length : 0} Growth Opportunities
          {Array.isArray(groups.currently_ineligible) && groups.currently_ineligible.length > 0
            ? ` · ${groups.currently_ineligible.length} Confirmed Ineligible`
            : ''}
          {Array.isArray(groups.expired) && groups.expired.length > 0
            ? ` · ${groups.expired.length} Expired`
            : ''}
        </div>
      )}

      <div className="feature-links-grid">
        <Link className="feature-tile" to="/skill-passport">
          <strong>Your skills and strengths ↗</strong>
          <small>Skill evidence, sources &amp; areas needing clarification</small>
        </Link>
        <Link className="feature-tile" to="/career-discovery">
          <strong>Explore your career paths ↗</strong>
          <small>Aligned career tracks, core gaps &amp; transition planner</small>
        </Link>
        <Link className="feature-tile" to="/future-fit">
          <strong>Discover your future potential ↗</strong>
          <small>Simulate learning new skills and preview readiness gains</small>
        </Link>
        <Link className="feature-tile" to="/opportunity-unlock">
          <strong>Skills that open more doors ↗</strong>
          <small>High-impact skills that unlock the most opportunities</small>
        </Link>
        <Link className="feature-tile" to="/learning-roadmap">
          <strong>Build your personalised learning plan ↗</strong>
          <small>Prerequisite-ordered study plans with free resources</small>
        </Link>
        <Link className="feature-tile" to="/resume-advisor">
          <strong>Make your resume stand out ↗</strong>
          <small>Truthful, role-specific improvements &amp; project ideas</small>
        </Link>
      </div>

      {allAdvRecs.length > 0 && (
        <div className="dashboard-section">
          <div className="section-head-row">
            <div>
              <span className="kicker">PERSONALISED MATCHES</span>
              <h2>Top matched opportunities</h2>
            </div>
            <Link className="btn-link" to="/discover">
              Browse full catalogue →
            </Link>
          </div>
          <div className="result-grid">
            {allAdvRecs.slice(0, 6).map((r) => {
              const recId = r.opportunity_id ?? r.id;
              const recSkills = [
                ...(Array.isArray(r.matched_skills) ? r.matched_skills : []),
                ...(Array.isArray(r.missing_skills) ? r.missing_skills : []),
              ];
              return (
                <OpportunityCard
                  key={recId}
                  opportunity={{
                    id: recId,
                    title: r.title,
                    type: r.type,
                    deadline: r.deadline,
                    description: r.explanation,
                    skills: recSkills,
                    eligibility: typeof r.eligibility === 'string' ? r.eligibility : '',
                  }}
                  matchScore={r.match_score}
                  explanation={r.explanation}
                  eligibility={typeof r.eligibility === 'object' ? r.eligibility : null}
                  deadlineStatus={typeof r.deadline_status === 'object' ? r.deadline_status : null}
                  recommendationGroup={r.recommendation_group}
                  recommendedAction={r.recommended_action}
                />
              );
            })}
          </div>
        </div>
      )}

      {advancedAnalysis && (
        <div className="dashboard-section">
          <span className="kicker">INTERNSHIPS &amp; JOBS BREAKDOWN</span>
          <h2>Personalised internships &amp; jobs</h2>
          <div className="two-col-grid">
            <div className="panel-card">
              <h3>Internships ({internships.length})</h3>
              {internships.length === 0 ? (
                <p className="muted">No internship recommendations in the current analysis.</p>
              ) : (
                <ul className="compact-list">
                  {internships.slice(0, 5).map((item) => (
                    <li key={item.opportunity_id ?? item.id}>
                      <Link to={`/opportunities/${item.opportunity_id ?? item.id}`}>
                        <strong>{item.title}</strong>
                      </Link>
                      <span>
                        {isFiniteNumber(item.match_score) ? `${item.match_score}% skill match` : ''}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="panel-card">
              <h3>Jobs ({jobs.length})</h3>
              {jobs.length === 0 ? (
                <p className="muted">
                  No full-time Job records exist in the current demonstration dataset. Explore
                  Internships or Fellowships instead.
                </p>
              ) : (
                <ul className="compact-list">
                  {jobs.slice(0, 5).map((item) => (
                    <li key={item.opportunity_id ?? item.id}>
                      <Link to={`/opportunities/${item.opportunity_id ?? item.id}`}>
                        <strong>{item.title}</strong>
                      </Link>
                      <span>
                        {isFiniteNumber(item.match_score) ? `${item.match_score}% skill match` : ''}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      <div id="compare" className="panel-card dashboard-section">
        <div className="card-top">
          <div>
            <span className="kicker">OPPORTUNITY COMPARISON</span>
            <h2>Find your best next move</h2>
          </div>
          {compareIds.length > 0 && (
            <button
              type="button"
              className="btn-link"
              onClick={() => {
                setCompareIds([]);
                setRawCompare(null);
              }}
            >
              Clear selection
            </button>
          )}
        </div>
        <p className="muted">
          Compare two opportunities side-by-side across skill match, eligibility, deadlines, and
          preparation effort.
        </p>

        <form className="compare-form" onSubmit={handleRunCompare}>
          <select
            aria-label="First opportunity"
            value={oppA}
            onChange={(e) => setOppA(e.target.value)}
          >
            <option value="">Select Opportunity A…</option>
            {catalogue.map((o) => (
              <option key={o.id} value={o.id}>
                #{o.id} — {o.title} ({o.type})
              </option>
            ))}
          </select>
          <select
            aria-label="Second opportunity"
            value={oppB}
            onChange={(e) => setOppB(e.target.value)}
          >
            <option value="">Select Opportunity B…</option>
            {catalogue.map((o) => (
              <option key={o.id} value={o.id}>
                #{o.id} — {o.title} ({o.type})
              </option>
            ))}
          </select>
          <button type="submit" className="btn btn-sm" disabled={compareBusy}>
            {compareBusy ? 'Comparing…' : 'Compare side-by-side ↗'}
          </button>
        </form>

        {compareError && (
          <p className="error" role="alert">
            {compareError}
          </p>
        )}

        {comparison && (
          <div className="compare-output">
            {priorityLabel !== null && priorityLabel !== '' && (
              <div className="notice-banner">
                <strong>Recommended immediate priority:</strong> Opportunity #{String(priorityLabel)}
                {comparison.reasons.length > 0 ? ` — ${comparison.reasons[0]}` : ''}
              </div>
            )}

            {comparison.sideBySide.length > 0 && (
              <div className="two-col-grid">
                {comparison.sideBySide.map((side) => {
                  const elig = formatEligibility(side.eligibility_status);
                  return (
                    <div className="detail-meta-box" key={side.opportunity_id}>
                      <div className="card-top">
                        <Link to={`/opportunities/${side.opportunity_id}`} className="card-title-link">
                          <strong>{side.title}</strong>
                        </Link>
                        <span className="tag">{side.type}</span>
                      </div>
                      <p className="muted">
                        Skill match:{' '}
                        <strong>
                          {isFiniteNumber(side.match_score) ? `${side.match_score}%` : 'Unavailable'}
                        </strong>{' '}
                        · <span className={`tag tone-${elig.tone}`}>{elig.label}</span>
                      </p>
                      <p className="muted">
                        {isFiniteNumber(side.days_remaining)
                          ? `${side.days_remaining} days left · `
                          : ''}
                        Learning effort: {formatHours(side.estimated_learning_hours)} ·{' '}
                        {side.preparation_status || 'Status unavailable'}
                      </p>
                      {Array.isArray(side.matched_skills) && side.matched_skills.length > 0 && (
                        <div className="tags">
                          {side.matched_skills.map((s) => (
                            <span className="tag" key={s}>
                              Matched: {s}
                            </span>
                          ))}
                        </div>
                      )}
                      {Array.isArray(side.missing_skills) && side.missing_skills.length > 0 && (
                        <div className="tags">
                          {side.missing_skills.map((s) => (
                            <span className="tag missing" key={s}>
                              Missing: {s}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

            {comparison.keyDifferences.length > 0 && (
              <div>
                <strong>Key differences</strong>
                <ul className="advice-list">
                  {comparison.keyDifferences.map((diff, i) => (
                    <li key={i}>{String(diff)}</li>
                  ))}
                </ul>
              </div>
            )}

            {comparison.tradeOffs.length > 0 && (
              <div>
                <strong>Trade-offs</strong>
                <ul className="advice-list">
                  {comparison.tradeOffs.map((t, i) => (
                    <li key={i}>{String(t)}</li>
                  ))}
                </ul>
              </div>
            )}

            {comparison.uncertainty.length > 0 && (
              <small className="muted">
                Note: {comparison.uncertainty.map((u) => String(u)).join(' · ')}
              </small>
            )}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
