import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="footer">
      <div className="shell footer-grid">
        <div className="footer-brand-col">
          <Link to="/" className="footer-brand">
            beyound.
          </Link>
          <p>THERE'S MORE TO YOU.</p>
          <p className="footer-note">
            Student opportunity discovery &amp; personalised career intelligence.
          </p>
        </div>

        <nav aria-label="Explore opportunities">
          <strong>Explore</strong>
          <Link to="/discover">Discover all</Link>
          <Link to="/internships">Internships</Link>
          <Link to="/jobs">Jobs</Link>
          <Link to="/hackathons">Hackathons</Link>
          <Link to="/scholarships">Scholarships</Link>
          <Link to="/workshops">Workshops</Link>
        </nav>

        <nav aria-label="Student tools">
          <strong>Career Tools</strong>
          <Link to="/dashboard">Student dashboard</Link>
          <Link to="/skill-passport">Your skills &amp; strengths</Link>
          <Link to="/career-discovery">Explore career paths</Link>
          <Link to="/future-fit">Discover future potential</Link>
          <Link to="/opportunity-unlock">Skills that open doors</Link>
          <Link to="/learning-roadmap">Personalised learning plan</Link>
          <Link to="/resume-advisor">Make your resume stand out</Link>
        </nav>

        <nav aria-label="Platform">
          <strong>Platform</strong>
          <Link to="/onboarding">Student onboarding</Link>
          <Link to="/profile">Student profile</Link>
          <Link to="/saved">Saved opportunities</Link>
          <Link to="/about">About us</Link>
        </nav>
      </div>
      <div className="shell copyright">
        © 2026 beyound. · Made for the next generation. · Synthetic demonstration dataset active.
      </div>
    </footer>
  );
}
