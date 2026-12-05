import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useApp } from '../context/AppContext.jsx';

function parseCsvList(text) {
  return String(text || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export default function ProfilePage() {
  const {
    studentProfile,
    activeSkills,
    resumeMeta,
    clearResumeAnalysis,
    syncProfileAndAnalyze,
  } = useApp();

  const [name, setName] = useState(studentProfile.name || '');
  const [education, setEducation] = useState(studentProfile.education || 'B.Tech');
  const [branch, setBranch] = useState(studentProfile.branch || '');
  const [academicYear, setAcademicYear] = useState(studentProfile.academic_year || 3);
  const [cgpa, setCgpa] = useState(studentProfile.cgpa ?? '');
  const [skillsText, setSkillsText] = useState(activeSkills.join(', '));
  const [interestsText, setInterestsText] = useState((studentProfile.interests || []).join(', '));
  const [weeklyHours, setWeeklyHours] = useState(studentProfile.weekly_hours || 10);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  async function handleSave(e) {
    e.preventDefault();
    const parsedSkills = parseCsvList(skillsText);
    if (parsedSkills.length === 0) {
      setError('Enter at least one skill to run profile analysis.');
      return;
    }
    setBusy(true);
    setError('');
    setMessage('');
    try {
      const { savedProfile } = await syncProfileAndAnalyze({
        name: name.trim() || 'Student',
        education: education.trim() || 'B.Tech',
        branch: branch.trim().toUpperCase() || null,
        academic_year: academicYear ? Number(academicYear) : null,
        cgpa: cgpa !== '' ? Number(cgpa) : null,
        skills: parsedSkills,
        interests: parseCsvList(interestsText),
        weekly_hours: Number(weeklyHours) || 10,
      });
      setMessage('Session profile updated and your recommendations have been refreshed.');
    } catch (err) {
      setError(err.message || 'Failed to update profile.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="shell section page-stack">
      <div className="page-head">
        <div>
          <span className="kicker">STUDENT PROFILE</span>
          <h1>Your session profile &amp; skills</h1>
          <p className="muted">
            Temporary session profile (not an authenticated user account). Changes update your
            recommendations and career insights.
          </p>
        </div>
        <Link className="btn" to="/dashboard">
          Open Dashboard ↗
        </Link>
      </div>

      <div className="notice-banner" role="note">
        <strong>Session state only:</strong> BEYOND does not require login. Your profile is kept in
        this browser session{studentProfile.profile_id ? ` (Backend profile ID: ${studentProfile.profile_id})` : ''}.
      </div>

      {resumeMeta && (
        <div className="panel-card">
          <div className="card-top">
            <div>
              <span className="kicker">ACTIVE RESUME ANALYSIS</span>
              <h3>{resumeMeta.fileName}</h3>
              <p className="muted">
                Analysed in this session. Raw resume text is not stored in browser storage.
              </p>
            </div>
            <div className="hero-cta-row">
              <Link className="btn btn-sm" to="/onboarding">
                Replace resume
              </Link>
              <button
                type="button"
                className="btn btn-outline-dark btn-sm"
                onClick={clearResumeAnalysis}
              >
                Clear analysis
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="panel-card">
        <h2>Academic details &amp; skill list</h2>
        <form className="profile-form" onSubmit={handleSave}>
          <div className="form-grid">
            <label>
              <span>Name</span>
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} />
            </label>
            <label>
              <span>Education</span>
              <input type="text" value={education} onChange={(e) => setEducation(e.target.value)} />
            </label>
            <label>
              <span>Branch</span>
              <input
                type="text"
                placeholder="CSE, IT, ECE..."
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
              />
            </label>
            <label>
              <span>Academic Year</span>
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
              <span>CGPA</span>
              <input
                type="number"
                step="0.1"
                min="0"
                max="10"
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
            <span>Skills (comma-separated)</span>
            <input
              type="text"
              placeholder="Python, SQL, React..."
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
            />
          </label>

          <label>
            <span>Interests (comma-separated)</span>
            <input
              type="text"
              placeholder="Backend, Data Science..."
              value={interestsText}
              onChange={(e) => setInterestsText(e.target.value)}
            />
          </label>

          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {message && (
            <p className="success-msg" role="status">
              {message}
            </p>
          )}

          <button type="submit" className="btn" disabled={busy}>
            {busy ? 'Updating recommendations…' : 'Update profile & refresh recommendations'}
          </button>
        </form>
      </div>
    </section>
  );
}
