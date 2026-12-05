import { Link } from 'react-router-dom';
import { isMock } from '../services/api.js';
import { useApp } from '../context/AppContext.jsx';

export default function Recommendations({ data }) {
  const { isSaved, toggleSave } = useApp();

  if (!data) return null;

  const recommendations = data.recommendations || [];
  const skills = data.student_profile?.skills || [];

  return (
    <section id="results" className="shell section">
      <div className="section-head-row">
        <div>
          <span className="kicker">03 / PERSONALISED FOR YOU</span>
          <h2>Meet your next opportunity.</h2>
        </div>
        <Link className="btn" to="/dashboard">
          Open full AI Dashboard ↗
        </Link>
      </div>

      {isMock && <p className="muted">Demo recommendations — not actual resume matches.</p>}

      <div className="profile">
        <strong>{isMock ? 'Example skills' : 'Detected skills'}</strong>
        <div className="tags">
          {skills.length > 0 ? (
            skills.map((s) => (
              <span className="tag" key={s}>
                {s}
              </span>
            ))
          ) : (
            <span className="muted">No skills detected.</span>
          )}
        </div>
      </div>

      <div className="result-grid">
        {recommendations.map((r) => {
          const saved = isSaved(r.opportunity_id);
          return (
            <article className="result-card" key={r.opportunity_id}>
              <div className="card-top">
                <div className="card-badges">
                  <span className="tag">{r.type}</span>
                  <span className="tag demo-badge">Demo dataset</span>
                </div>
                <button
                  type="button"
                  className={`save ${saved ? 'saved-active' : ''}`}
                  aria-pressed={saved}
                  onClick={() => toggleSave(r)}
                >
                  {saved ? 'Saved ✓' : 'Save +'}
                </button>
              </div>
              <h3>
                <Link to={`/opportunities/${r.opportunity_id}`} className="card-title-link">
                  {r.title}
                </Link>
              </h3>
              <strong className="score">{r.match_score}% match</strong>
              <div className="progress">
                <div
                  style={{ width: `${Math.max(0, Math.min(100, Number(r.match_score) || 0))}%` }}
                />
              </div>
              <p>{r.explanation}</p>
              <strong>Matched skills</strong>
              <div className="tags">
                {(r.matched_skills || []).map((s) => (
                  <span className="tag" key={s}>
                    {s}
                  </span>
                ))}
              </div>
              <strong>Skills to develop</strong>
              <div className="tags">
                {(r.missing_skills || []).map((s) => (
                  <span className="tag missing" key={s}>
                    {s}
                  </span>
                ))}
              </div>
              <div className="opp-actions">
                <small>Deadline: {r.deadline || 'Not provided'}</small>
                <Link className="btn-link" to={`/opportunities/${r.opportunity_id}`}>
                  View details →
                </Link>
              </div>
            </article>
          );
        })}
      </div>
      {!recommendations.length && <p>No recommendations returned.</p>}
    </section>
  );
}
