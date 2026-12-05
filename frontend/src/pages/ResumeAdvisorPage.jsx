import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import { useApp } from '../context/AppContext.jsx';
import { getOpportunities, getResumeAdvice } from '../services/api.js';

export default function ResumeAdvisorPage() {
  const [searchParams] = useSearchParams();
  const { activeSkills } = useApp();

  const [opportunityId, setOpportunityId] = useState(searchParams.get('opportunityId') || '');
  const [catalogue, setCatalogue] = useState([]);
  const [advice, setAdvice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getOpportunities({ limit: 200 })
      .then((res) => {
        const items = res.items || [];
        setCatalogue(items);
        if (!opportunityId && items[0]) {
          setOpportunityId(String(items[0].id));
        }
      })
      .catch(() => {});
  }, []);

  async function handleAdvise(e) {
    e.preventDefault();
    if (!opportunityId) {
      setError('Select a target opportunity.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const res = await getResumeAdvice({
        opportunity_id: Number(opportunityId) || opportunityId,
        resume_text: '',
        skills: activeSkills,
      });
      setAdvice(res.advice);
    } catch (err) {
      setError(err.message || 'Unable to generate resume advice.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <DashboardLayout
      title="Make your resume stand out"
      kicker="TRUTHFUL RESUME FEEDBACK"
      subtitle="Get role-specific guidance on highlighting real strengths and closing skill gaps—without fabricating experience."
    >
      <div className="panel-card">
        <h2>Select a target opportunity</h2>
        <p className="muted">
          Advisory suggestions only. BEYOND does not rewrite or export a downloadable resume file.
        </p>
        <form className="filter-bar" onSubmit={handleAdvise}>
          <select
            aria-label="Target opportunity"
            value={opportunityId}
            onChange={(e) => setOpportunityId(e.target.value)}
          >
            <option value="">Select target opportunity…</option>
            {catalogue.map((o) => (
              <option key={o.id} value={o.id}>
                #{o.id} — {o.title} ({o.type})
              </option>
            ))}
          </select>
          <button type="submit" className="btn btn-sm" disabled={busy}>
            {busy ? 'Reviewing fit…' : 'Get tailored advice ↗'}
          </button>
        </form>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </div>

      {advice && (
        <div className="page-stack">
          {advice.note && (
            <div className="notice-banner" role="note">
              {advice.note}
            </div>
          )}

          <div className="two-col-grid">
            <div className="panel-card">
              <h3>Existing skills to highlight</h3>
              <div className="tags">
                {(advice.relevant_existing_skills || []).length > 0 ? (
                  advice.relevant_existing_skills.map((s) => (
                    <span className="tag" key={s}>
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted">No matching skills detected yet.</span>
                )}
              </div>
            </div>

            <div className="panel-card">
              <h3>Skills to develop</h3>
              <div className="tags">
                {(advice.missing_required_skills || []).length > 0 ? (
                  advice.missing_required_skills.map((s) => (
                    <span className="tag missing" key={s}>
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted">All listed required skills are covered.</span>
                )}
              </div>
            </div>
          </div>

          {(advice.unclear_or_unbacked_skills || []).length > 0 && (
            <div className="panel-card">
              <h3>Weakly supported claims to back with project evidence</h3>
              <div className="tags">
                {advice.unclear_or_unbacked_skills.map((s) => (
                  <span className="tag missing" key={s}>
                    {s}
                  </span>
                ))}
              </div>
            </div>
          )}

          {Array.isArray(advice.relevant_project_evidence) &&
            advice.relevant_project_evidence.length > 0 && (
              <div className="panel-card">
                <h3>Relevant project evidence found</h3>
                <ul className="advice-list">
                  {advice.relevant_project_evidence.map((ev, i) => {
                    if (typeof ev === 'string') return <li key={i}>{ev}</li>;
                    if (!ev || typeof ev !== 'object') return null;
                    const snip = Array.isArray(ev.snippets) ? ev.snippets[0] : ev.snippet;
                    return (
                      <li key={i}>
                        {ev.skill ? <strong>{ev.skill}: </strong> : ''}
                        {snip || ev.title || 'Project evidence detected'}
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}

          <div className="panel-card">
            <h3>Resume presentation improvements</h3>
            {(advice.truthful_improvements || []).length > 0 ? (
              <ul className="advice-list">
                {advice.truthful_improvements.map((tip, i) => (
                  <li key={i}>{tip}</li>
                ))}
              </ul>
            ) : (
              <p className="muted">No additional presentation improvements flagged.</p>
            )}
          </div>

          {(advice.suggested_projects_to_build || []).length > 0 && (
            <div className="panel-card">
              <h3>Suggested projects to build</h3>
              <ul className="advice-list">
                {advice.suggested_projects_to_build.map((proj, i) => (
                  <li key={i}>{proj}</li>
                ))}
              </ul>
            </div>
          )}

          {(advice.missing_information_suggestions || []).length > 0 && (
            <div className="panel-card">
              <h3>Missing resume sections</h3>
              <ul className="advice-list">
                {advice.missing_information_suggestions.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {advice.opportunity_id && (
            <div className="hero-cta-row">
              <Link className="btn btn-outline-dark btn-sm" to={`/opportunities/${advice.opportunity_id}`}>
                View opportunity details →
              </Link>
              <Link
                className="btn btn-outline-dark btn-sm"
                to={`/learning-roadmap?opportunityId=${advice.opportunity_id}`}
              >
                Build learning plan for this role →
              </Link>
            </div>
          )}
        </div>
      )}
    </DashboardLayout>
  );
}
