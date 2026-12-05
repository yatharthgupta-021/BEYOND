import { NavLink, Link } from 'react-router-dom';
import { useApp } from '../context/AppContext.jsx';

const DASHBOARD_NAV = [
  { to: '/dashboard', label: 'Overview', end: true },
  { to: '/skill-passport', label: 'Skill Passport' },
  { to: '/career-discovery', label: 'Career discovery' },
  { to: '/future-fit', label: 'Future Fit' },
  { to: '/opportunity-unlock', label: 'Opportunity Unlock' },
  { to: '/learning-roadmap', label: 'Learning roadmap' },
  { to: '/resume-advisor', label: 'Resume advisor' },
];

export default function DashboardLayout({ title, kicker, subtitle, children }) {
  const { activeSkills, resumeMeta, studentProfile, backendHealth } = useApp();

  return (
    <section className="shell section dashboard-shell">
      <div className="dashboard-header">
        <div>
          <span className="kicker">{kicker || 'BEYOND CAREER INTELLIGENCE'}</span>
          <h1>{title}</h1>
          {subtitle && <p className="muted">{subtitle}</p>}
        </div>
        <div className="dashboard-status-box">
          <div className="status-row">
            <span className="status-dot live" />
            <small>
              {backendHealth
                ? `Live mode · ${backendHealth.dataset?.count ?? ''} opportunities loaded`
                : 'Connecting to service…'}
            </small>
          </div>
          <small className="muted">
            {resumeMeta
              ? `Resume: ${resumeMeta.fileName}`
              : studentProfile.profile_id
                ? `Profile: ${studentProfile.name || 'Student'}`
                : 'No resume or profile analysed yet'}
            {activeSkills.length > 0 ? ` · ${activeSkills.length} skills` : ''}
          </small>
          <div className="status-actions">
            <Link className="btn-link" to="/profile">
              Edit profile
            </Link>
            <Link className="btn-link" to="/onboarding">
              Upload / Replace resume
            </Link>
          </div>
        </div>
      </div>

      <nav className="dashboard-tabs" aria-label="Dashboard sections">
        {DASHBOARD_NAV.map((item) => (
          <NavLink key={item.to} to={item.to} end={item.end}>
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="dashboard-content">{children}</div>
    </section>
  );
}
