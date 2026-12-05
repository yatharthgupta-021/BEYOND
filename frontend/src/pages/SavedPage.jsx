import { Link } from 'react-router-dom';
import { useApp } from '../context/AppContext.jsx';
import OpportunityCard from '../components/OpportunityCard.jsx';

export default function SavedPage() {
  const { savedItems, compareIds } = useApp();

  return (
    <section className="shell section page-stack">
      <div className="page-head">
        <div>
          <span className="kicker">SAVED OPPORTUNITIES</span>
          <h1>Your shortlist ({savedItems.length})</h1>
          <p className="muted">
            Saved opportunities persist across navigation and reloads in this browser.
          </p>
        </div>
        <div className="hero-cta-row">
          {compareIds.length > 0 && (
            <Link className="btn" to="/dashboard#compare">
              Compare selected ({compareIds.length}/2) ↗
            </Link>
          )}
          <Link className="btn btn-outline-dark" to="/discover">
            Discover more
          </Link>
        </div>
      </div>

      {savedItems.length === 0 ? (
        <div className="state-box">
          <h3>No saved opportunities yet</h3>
          <p className="muted">
            Click <strong>Save +</strong> on any opportunity in Discover or on your Dashboard to
            keep it here.
          </p>
          <Link className="btn btn-sm" to="/discover">
            Explore opportunities ↗
          </Link>
        </div>
      ) : (
        <div className="result-grid">
          {savedItems.map((item) => (
            <OpportunityCard key={item.id ?? item.opportunity_id} opportunity={item} />
          ))}
        </div>
      )}
    </section>
  );
}
