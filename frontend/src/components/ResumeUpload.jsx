import { useState } from 'react';
import { Link } from 'react-router-dom';
import { getRecommendations, isMock } from '../services/api.js';
import { useApp } from '../context/AppContext.jsx';

export default function ResumeUpload({ onResult, compact = false }) {
  const { recommendationData, resumeMeta, setResumeAnalysis, clearResumeAnalysis } = useApp();
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [replacing, setReplacing] = useState(false);

  const hasExisting = Boolean(recommendationData && resumeMeta && !replacing);

  function choose(f) {
    setError('');
    if (!f) return;
    if (!f.name.toLowerCase().endsWith('.pdf')) {
      setFile(null);
      setError('Please choose a PDF resume.');
      return;
    }
    setFile(f);
  }

  async function submit(e) {
    e.preventDefault();
    if (!file) {
      setError('Choose your resume first.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const data = await getRecommendations(file);
      setResumeAnalysis(data, file.name);
      setReplacing(false);
      setFile(null);
      if (onResult) {
        onResult(data);
      }
    } catch (err) {
      setError(err.message || 'Unable to connect to backend.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={compact ? '' : 'shell section'} id="match">
      <div className="upload-section">
        <div className="upload-copy">
          <span className="kicker">02 / YOUR NEXT MOVE</span>
          <h2>
            Good things
            <br />
            <em>start with you.</em>
          </h2>
          <p>
            Upload your PDF resume intentionally when you want BEYOND to extract your skills and
            personalise your matches. Your analysis stays active as you browse.
          </p>
          <ol>
            <li>Upload your PDF resume once</li>
            <li>Review your Skill Passport &amp; eligibility</li>
            <li>Explore personalised matches &amp; roadmaps</li>
          </ol>
        </div>

        <div className="upload-panel">
          {hasExisting ? (
            <div className="retained-analysis">
              <span className="tag">Resume analysed in session</span>
              <h3>{resumeMeta.fileName}</h3>
              <p>
                {recommendationData.student_profile?.skills?.length || 0} skills detected ·{' '}
                {recommendationData.recommendations?.length || 0} ranked recommendations ready.
                Raw resume text is not persisted unnecessarily.
              </p>
              <div className="retained-actions">
                <Link className="btn" to="/dashboard">
                  Open Student Dashboard ↗
                </Link>
                <button
                  type="button"
                  className="btn btn-outline-dark"
                  onClick={() => setReplacing(true)}
                >
                  Replace or re-analyse resume
                </button>
                <button
                  type="button"
                  className="btn-link danger-link"
                  onClick={() => {
                    clearResumeAnalysis();
                    setFile(null);
                    setReplacing(false);
                  }}
                >
                  Clear session analysis
                </button>
              </div>
            </div>
          ) : (
            <form onSubmit={submit} className="upload-form-inner">
              <h3>{replacing ? 'Replace your resume.' : "Let's get to know you."}</h3>
              <p>Upload a text-based PDF resume (max 5 MB).</p>
              <label
                className="upload-box"
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  if (!busy) choose(e.dataTransfer.files[0]);
                }}
              >
                <span className="upload-icon">↑</span>
                <strong>{file ? file.name : 'Choose your resume'}</strong>
                <small>PDF documents only · or drag and drop</small>
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  disabled={busy}
                  onChange={(e) => choose(e.target.files[0])}
                />
              </label>
              {error && (
                <p className="error" role="alert">
                  {error}
                </p>
              )}
              <div className="retained-actions">
                <button type="submit" className="btn" disabled={busy}>
                  {busy ? 'Analysing resume…' : 'Find my opportunities ↗'}
                </button>
                {replacing && (
                  <button
                    type="button"
                    className="btn btn-outline-dark"
                    onClick={() => {
                      setReplacing(false);
                      setError('');
                    }}
                  >
                    Cancel
                  </button>
                )}
              </div>
              <small>
                {isMock
                  ? 'Demo mode — sample results, no resume analysis'
                  : 'Live mode — analysed directly by BEYOND'}
              </small>
            </form>
          )}
        </div>
      </div>
    </section>
  );
}
