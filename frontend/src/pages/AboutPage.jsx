import { Link } from 'react-router-dom';

export default function AboutPage() {
  return (
    <section className="shell section page-stack">
      <div className="about">
        <span className="kicker">ABOUT BEYOUND.</span>
        <h1>
          More than a degree.
          <br />
          <em>More than a resume.</em>
        </h1>
        <p>
          BEYOND is a student opportunity discovery and career intelligence platform built to help
          students navigate internships, hackathons, scholarships, fellowships, competitions, and
          workshops with clarity.
        </p>
        <div className="hero-cta-row center-row">
          <Link className="btn" to="/discover">
            Discover opportunities ↗
          </Link>
          <Link className="btn btn-outline-dark" to="/dashboard">
            Open AI Dashboard
          </Link>
        </div>
      </div>

      <div className="info-grid">
        <article className="info-card">
          <span className="kicker">01 / OPEN DISCOVERY</span>
          <h3>Browse without barriers</h3>
          <p className="muted">
            Students can explore all opportunities, filter by category, search by skill, and check
            eligibility criteria without uploading a resume first.
          </p>
        </article>
        <article className="info-card">
          <span className="kicker">02 / AI ENGINE 2.1</span>
          <h3>Truthful skill intelligence</h3>
          <p className="muted">
            When you upload a resume or enter your profile, BEYOND builds a Skill Passport with
            evidence provenance, Future Fit simulation, Opportunity Unlock analysis, and
            prerequisite-ordered roadmaps.
          </p>
        </article>
        <article className="info-card">
          <span className="kicker">03 / DATA TRANSPARENCY</span>
          <h3>Synthetic demonstration dataset</h3>
          <p className="muted">
            Opportunities currently shown in BEYOND come from the shared demonstration CSV dataset.
            We never invent vacancies, application URLs, or fabricated analytical scores.
          </p>
        </article>
      </div>
    </section>
  );
}
