import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { getOpportunities } from '../services/api.js';
import OpportunityCard from '../components/OpportunityCard.jsx';
import { useApp } from '../context/AppContext.jsx';

const CATEGORY_TABS = [
  { label: 'All', type: '', path: '/discover' },
  { label: 'Internships', type: 'Internship', path: '/internships' },
  { label: 'Jobs', type: 'Job', path: '/jobs' },
  { label: 'Hackathons', type: 'Hackathon', path: '/hackathons' },
  { label: 'Scholarships', type: 'Scholarship', path: '/scholarships' },
  { label: 'Workshops', type: 'Workshop', path: '/workshops' },
  { label: 'Fellowships', type: 'Fellowship', path: '/discover?type=Fellowship' },
  { label: 'Competitions', type: 'Competition', path: '/discover?type=Competition' },
  { label: 'Training', type: 'Training', path: '/discover?type=Training' },
];

export default function DiscoverPage({ defaultType = '', pageTitle, pageSubtitle }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const { compareIds } = useApp();

  const activeType = defaultType || searchParams.get('type') || '';

  const [query, setQuery] = useState(searchParams.get('q') || '');
  const [skillFilter, setSkillFilter] = useState(searchParams.get('skill') || '');
  const [activeOnly, setActiveOnly] = useState(false);
  const [sortBy, setSortBy] = useState('default');
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchList = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await getOpportunities({
        type: activeType || undefined,
        q: query.trim() || undefined,
        skill: skillFilter.trim() || undefined,
        active_only: activeOnly,
        limit: 200,
      });
      setItems(Array.isArray(res.items) ? res.items : []);
    } catch (err) {
      setError(err.message || 'Unable to load opportunities from backend.');
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, [activeType, query, skillFilter, activeOnly]);

  useEffect(() => {
    fetchList();
  }, [fetchList]);

  const sortedItems = useMemo(() => {
    const copy = [...items];
    if (sortBy === 'deadline_asc') {
      copy.sort((a, b) => (a.deadline || '9999-12-31').localeCompare(b.deadline || '9999-12-31'));
    } else if (sortBy === 'title_asc') {
      copy.sort((a, b) => String(a.title || '').localeCompare(String(b.title || '')));
    }
    return copy;
  }, [items, sortBy]);

  function handleSearchSubmit(e) {
    e.preventDefault();
    const next = new URLSearchParams(searchParams);
    if (query.trim()) next.set('q', query.trim());
    else next.delete('q');
    if (skillFilter.trim()) next.set('skill', skillFilter.trim());
    else next.delete('skill');
    setSearchParams(next, { replace: true });
    fetchList();
  }

  return (
    <section className="shell section page-stack">
      <div className="page-head">
        <div>
          <span className="kicker">OPPORTUNITY CATALOGUE</span>
          <h1>{pageTitle || (activeType ? `${activeType}s` : 'Discover opportunities')}</h1>
          <p className="muted">
            {pageSubtitle ||
              'Browse available opportunities directly from the backend without uploading a resume.'}
          </p>
        </div>
        {compareIds.length > 0 && (
          <Link className="btn" to="/dashboard#compare">
            Compare selected ({compareIds.length}/2) ↗
          </Link>
        )}
      </div>

      <div className="notice-banner" role="note">
        <strong>Synthetic Demonstration Dataset:</strong> These opportunities are loaded from the
        BEYOND demonstration dataset. External application URLs are not provided.
      </div>

      <div className="filter-tabs" role="navigation" aria-label="Opportunity categories">
        {CATEGORY_TABS.map((tab) => {
          const selected =
            tab.type.toLowerCase() === activeType.toLowerCase() ||
            (!tab.type && !activeType);
          return (
            <button
              key={tab.label}
              type="button"
              className={`filter-pill ${selected ? 'active' : ''}`}
              aria-pressed={selected}
              onClick={() => navigate(tab.path)}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      <form className="filter-bar" onSubmit={handleSearchSubmit}>
        <input
          type="search"
          placeholder="Search title, description, or eligibility…"
          aria-label="Search opportunities"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <input
          type="text"
          placeholder="Filter by skill (e.g. Python, React)"
          aria-label="Filter by skill"
          value={skillFilter}
          onChange={(e) => setSkillFilter(e.target.value)}
        />
        <select
          aria-label="Sort opportunities"
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
        >
          <option value="default">Sort: Default order</option>
          <option value="deadline_asc">Sort: Deadline (soonest)</option>
          <option value="title_asc">Sort: Title (A–Z)</option>
        </select>
        <label className="checkbox-inline">
          <input
            type="checkbox"
            checked={activeOnly}
            onChange={(e) => setActiveOnly(e.target.checked)}
          />
          <span>Active deadlines only</span>
        </label>
        <button type="submit" className="btn btn-sm">
          Apply
        </button>
      </form>

      {loading && <div className="state-box">Loading opportunities from backend…</div>}

      {!loading && error && (
        <div className="state-box error-box" role="alert">
          <p>{error}</p>
          <button type="button" className="btn btn-sm" onClick={fetchList}>
            Retry
          </button>
        </div>
      )}

      {!loading && !error && sortedItems.length === 0 && (
        <div className="state-box">
          <h3>No matching {activeType ? activeType.toLowerCase() : 'opportunity'} records found</h3>
          <p className="muted">
            {activeType === 'Job'
              ? 'The current demonstration dataset does not contain full-time Job entries yet. Explore Internships or Fellowships instead, or clear your search filters.'
              : 'Try clearing your search or skill filters, or browse all categories.'}
          </p>
          <div className="hero-cta-row">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setQuery('');
                setSkillFilter('');
                setActiveOnly(false);
                navigate('/discover');
              }}
            >
              View all opportunities
            </button>
            {activeType === 'Job' && (
              <Link className="btn btn-outline-dark btn-sm" to="/internships">
                Browse Internships
              </Link>
            )}
          </div>
        </div>
      )}

      {!loading && !error && sortedItems.length > 0 && (
        <>
          <p className="muted results-count">
            Showing {sortedItems.length} {sortedItems.length === 1 ? 'opportunity' : 'opportunities'}
          </p>
          <div className="result-grid">
            {sortedItems.map((item) => (
              <OpportunityCard key={item.id} opportunity={item} />
            ))}
          </div>
        </>
      )}
    </section>
  );
}
