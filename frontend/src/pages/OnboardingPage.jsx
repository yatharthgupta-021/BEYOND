import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import ResumeUpload from '../components/ResumeUpload.jsx';
import { useApp } from '../context/AppContext.jsx';

function parseCsvList(text) {
  return String(text || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function OnboardingPage() {
  const navigate = useNavigate();
  const { studentProfile, syncProfileAndAnalyze } = useApp();

  const [name, setName] = useState(studentProfile.name || '');
  const [education, setEducation] = useState(studentProfile.education || 'B.Tech');
  const [branch, setBranch] = useState(studentProfile.branch || 'CSE');
  const [academicYear, setAcademicYear] = useState(studentProfile.academic_year || 3);
  const [cgpa, setCgpa] = useState(studentProfile.cgpa || '');
  const [skillsText, setSkillsText] = useState((studentProfile.skills || []).join(', '));
  const [interestsText, setInterestsText] = useState((studentProfile.interests || []).join(', '));
  const [weeklyHours, setWeeklyHours] = useState(studentProfile.weekly_hours || 10);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function handleManualSubmit(e) {
    e.preventDefault();
    const parsedSkills = parseCsvList(skillsText);
    if (parsedSkills.length === 0) {
      setError('Please enter at least one skill (e.g. Python, SQL, React).');
      return;
    }
    setBusy(true);
    setError('');
    try {
      await syncProfileAndAnalyze({
        name: name.trim() || 'Student',
        education: education.trim() || 'B.Tech',
        branch: branch.trim().toUpperCase() || null,
        academic_year: academicYear ? Number(academicYear) : null,
        cgpa: cgpa !== '' ? Number(cgpa) : null,
        skills: parsedSkills,
        interests: parseCsvList(interestsText),
        weekly_hours: Number(weeklyHours) || 10,
      });
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Could not create profile and run analysis.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="shell section page-stack">
      <div className="page-head">
        <div>
          <span className="kicker">STUDENT ONBOARDING</span>
          <h1>Set up your BEYOND profile.</h1>
          <p className="muted">
            Upload a resume PDF or enter your academic details and skills manually to unlock AI
            Engine 2.1 recommendations. No account login is required.
          </p>
        </div>
        <Link className="btn btn-outline-dark" to="/discover">
          Browse without onboarding →
        </Link>
      </div>

      <ResumeUpload compact onResult={() => navigate('/dashboard')} />

      <div className="panel-card">
        <span className="kicker">OR ENTER PROFILE MANUALLY</span>
        <h2>Build your profile without a PDF</h2>
        <p className="muted">
          This creates a temporary session profile and generates personalised recommendations.
        </p>

        <form className="profile-form" onSubmit={handleManualSubmit}>
          <div className="form-grid">
            <label>
              <span>Name</span>
              <input
                type="text"
                placeholder="e.g. Ananya Sharma"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label>
              <span>Education / Degree</span>
              <input
                type="text"
                placeholder="e.g. B.Tech"
                value={education}
                onChange={(e) => setEducation(e.target.value)}
              />
            </label>
            <label>
              <span>Branch</span>
              <input
                type="text"
                placeholder="e.g. CSE, IT, ECE"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
              />
            </label>
            <label>
              <span>Academic Year (1–4)</span>
              <select
                value={academicYear}
                onChange={(e) => setAcademicYear(Number(e.target.value))}
              >
                <option value={1}>1st Year</option>
                <option value={2}>2nd Year</option>
                <option value={3}>3rd Year</option>
                <option value={4}>4th Year</option>
              </select>
            </label>
            <label>
              <span>CGPA (0–10, optional)</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="10"
                placeholder="e.g. 8.2"
                value={cgpa}
                onChange={(e) => setCgpa(e.target.value)}
              />
            </label>
            <label>
              <span>Weekly study hours</span>
              <input
                type="number"
                min="1"
                max="60"
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(e.target.value)}
              />
            </label>
          </div>

          <label>
            <span>Skills (comma-separated) *</span>
            <input
              type="text"
              placeholder="e.g. Python, SQL, Git, React, FastAPI"
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
            />
          </label>

          <label>
            <span>Interests (comma-separated, optional)</span>
            <input
              type="text"
              placeholder="e.g. Backend, Data Science, Cloud"
              value={interestsText}
              onChange={(e) => setInterestsText(e.target.value)}
            />
          </label>

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}

          <div className="hero-cta-row">
            <button type="submit" className="btn" disabled={busy}>
              {busy ? 'Generating AI Dashboard…' : 'Save & open Student Dashboard ↗'}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
