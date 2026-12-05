import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { getOpportunityById } from '../services/api.js';
import { useApp } from '../context/AppContext.jsx';

export default function OpportunityDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { isSaved, toggleSave, compareIds, toggleCompareId } = useApp();

  const [item, setItem] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    getOpportunityById(id)
      .then((res) => {
        if (active) setItem(res);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Opportunity could not be loaded.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) {
    return (
      <section className="shell section">
        <div className="state-box">Loading opportunity details…</div>
      </section>
    );
  }

  if (error || !item) {
    return (
      <section className="shell section page-stack">
        <div className="state-box error-box" role="alert">
          <h2>Opportunity not found</h2>
          <p>{error || 'The requested opportunity is unavailable.'}</p>
          <div className="hero-cta-row">
            <button type="button" className="btn btn-sm" onClick={() => navigate(-1)}>
              ← Go back
            </button>
            <Link className="btn btn-outline-dark btn-sm" to="/discover">
              Browse catalogue
            </Link>
          </div>
        </div>
      </section>
    );
  }

  const saved = isSaved(item.id);
  const comparing = compareIds.includes(String(item.id));
  const skills = Array.isArray(item.skills) ? item.skills : [];

  return (
    <section className="shell section page-stack">
      <div className="breadcrumb-row">
        <button type="button" className="btn-link" onClick={() => navigate(-1)}>
          ← Back
        </button>
        <Link className="btn-link" to="/discover">
          All opportunities
        </Link>
      </div>

      <article className="detail-card">
        <div className="card-top">
          <div className="card-badges">
            <span className="tag">{item.type}</span>
            <span className="tag demo-badge">Synthetic demonstration opportunity</span>
          </div>
          <div className="hero-cta-row">
            <button
              type="button"
              className={`compare-toggle ${comparing ? 'comparing' : ''}`}
              aria-pressed={comparing}
              onClick={() => toggleCompareId(item.id)}
            >
              {comparing ? 'In Compare ✓' : '+ Compare'}
            </button>
            <button
              type="button"
              className={`save ${saved ? 'saved-active' : ''}`}
              aria-pressed={saved}
              onClick={() => toggleSave(item)}
            >
              {saved ? 'Saved ✓' : 'Save +'}
            </button>
          </div>
        </div>

        <h1>{item.title}</h1>
        <p className="detail-desc">{item.description || 'No description provided.'}</p>

        <div className="detail-meta-grid">
          <div className="detail-meta-box">
            <strong>Eligibility</strong>
            <p>{item.eligibility || 'Not specified in dataset'}</p>
          </div>
          <div className="detail-meta-box">
            <strong>Deadline</strong>
            <p>{item.deadline || 'Not provided'}</p>
          </div>
          <div className="detail-meta-box">
            <strong>Opportunity ID</strong>
            <p>#{item.id}</p>
          </div>
          <div className="detail-meta-box">
            <strong>Application URL</strong>
            <p className="muted">Not provided in demonstration dataset</p>
          </div>
        </div>

        <div>
          <strong>Required &amp; relevant skills</strong>
          <div className="tags">
            {skills.length > 0 ? (
              skills.map((s) => (
                <span className="tag" key={s}>
                  {s}
                </span>
              ))
            ) : (
              <span className="muted">None listed</span>
            )}
          </div>
        </div>

        <div className="detail-ai-actions">
          <Link className="btn" to={`/resume-advisor?opportunityId=${item.id}`}>
            Get Resume Advice for this role ↗
          </Link>
          <Link className="btn btn-outline-dark" to={`/learning-roadmap?opportunityId=${item.id}`}>
            Build Learning Roadmap
          </Link>
          <Link className="btn btn-outline-dark" to={`/future-fit?opportunityId=${item.id}`}>
            Simulate Future Fit
          </Link>
        </div>
      </article>
    </section>
  );
}
