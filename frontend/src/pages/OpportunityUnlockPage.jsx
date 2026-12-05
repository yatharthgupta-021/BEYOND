import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import { useApp } from '../context/AppContext.jsx';
import { getSkillGap } from '../services/api.js';
import { adaptOpportunityUnlock, formatHours, isFiniteNumber } from '../services/adapters.js';

export default function OpportunityUnlockPage() {
  const { advancedAnalysis, activeSkills, studentProfile } = useApp();
  const [gapData, setGapData] = useState(null);
  const [selectedSkill, setSelectedSkill] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    getSkillGap({
      skills: activeSkills,
      branch: studentProfile.branch || null,
      academic_year: studentProfile.academic_year ? Number(studentProfile.academic_year) : null,
      cgpa:
        studentProfile.cgpa !== '' && studentProfile.cgpa !== null
          ? Number(studentProfile.cgpa)
          : null,
      top_n: 8,
    })
      .then((res) => {
        if (active) setGapData(res);
      })
      .catch((err) => {
        if (active) setError(err.message || 'Unable to load skill-unlock insights.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activeSkills, studentProfile]);

  const adapted = useMemo(
    () => adaptOpportunityUnlock(advancedAnalysis, gapData),
    [advancedAnalysis, gapData]
  );

  return (
    <DashboardLayout
      title="Skills that open more doors"
      kicker="HIGH-LEVERAGE SKILL DISCOVERY"
      subtitle="See which skills improve your fit across multiple roles and which ones help you cross readiness thresholds."
    >
      <div className="notice-banner" role="note">
        <strong>Skill readiness vs. eligibility:</strong> Improving technical skill coverage does
        not override degree, branch, year, or CGPA requirements. We separate{' '}
        <strong>opportunities improved</strong> from <strong>newly actionable roles</strong>.
      </div>

      {loading && <div className="state-box">Evaluating skill-unlock opportunities…</div>}
      {error && (
        <div className="state-box error-box" role="alert">
          {error}
        </div>
      )}

      {gapData && (
        <div className="kpi-grid">
          <div className="kpi-card">
            <span className="kicker">ELIGIBLE OPPORTUNITIES</span>
            <strong>{gapData.eligible_opportunity_count}</strong>
            <small className="muted">Matching your current profile criteria</small>
          </div>
          <div className="kpi-card">
            <span className="kicker">READY NOW</span>
            <strong>{gapData.ready_now_count}</strong>
            <small className="muted">All required skills already met</small>
          </div>
          <div className="kpi-card">
            <span className="kicker">HIGH-IMPACT GAPS</span>
            <strong>{gapData.gaps.length}</strong>
            <small className="muted">Missing skills ranked by demand</small>
          </div>
        </div>
      )}

      {selectedSkill && (
        <div className="panel-card highlight-panel">
          <div className="card-top">
            <div>
              <span className="kicker">SELECTED SKILL</span>
              <h3>{selectedSkill}</h3>
            </div>
            <button
              type="button"
              className="btn-link"
              onClick={() => setSelectedSkill(null)}
            >
              Clear selection ✕
            </button>
          </div>
          <div className="hero-cta-row">
            <Link
              className="btn btn-sm"
              to={`/future-fit?skills=${encodeURIComponent(selectedSkill)}`}
            >
              Simulate {selectedSkill} in Future Fit ↗
            </Link>
            <Link className="btn btn-outline-dark btn-sm" to="/learning-roadmap">
              Build learning plan →
            </Link>
          </div>
        </div>
      )}

      {adapted.singleImpacts.length > 0 && (
        <div className="panel-card">
          <h2>Highest-impact individual skills</h2>
          <p className="muted">
            Ranked by how many opportunities each skill improves and your estimated learning effort.
            Select any skill card to simulate it or plan your study path.
          </p>
          <div className="result-grid">
            {adapted.singleImpacts.map((item, idx) => {
              const isSelected = selectedSkill === item.skill;
              return (
                <article
                  key={item.skill}
                  className={`detail-meta-box interactive-card ${isSelected ? 'selected-card' : ''}`}
                >
                  <div className="card-top">
                    <strong>
                      #{idx + 1} · {item.skill}
                    </strong>
                    <span className="tag">
                      Est. {formatHours(item.estimatedHours)}
                    </span>
                  </div>

                  <p className="muted">
                    <strong>{item.improvedCount}</strong> opportunities improved ·{' '}
                    <strong>{item.newlyActionableCount}</strong> newly actionable ·{' '}
                    <strong>{item.crossingThresholdCount}</strong> crossing{' '}
                    {adapted.readinessThreshold ?? 70}% readiness
                  </p>

                  {isFiniteNumber(item.averageScoreImprovement) && (
                    <small className="muted">
                      Average coverage gain: +{item.averageScoreImprovement} pts
                    </small>
                  )}

                  {item.prerequisites.length > 0 && (
                    <small className="muted">
                      Prerequisites: {item.prerequisites.join(', ')}
                    </small>
                  )}

                  {item.affectedOpportunities.length > 0 && (
                    <ul className="compact-list">
                      {item.affectedOpportunities.slice(0, 3).map((opp) => (
                        <li key={opp.id}>
                          <Link to={`/opportunities/${opp.id}`}>{opp.title}</Link>
                          <span>{opp.type || 'Opportunity'}</span>
                        </li>
                      ))}
                    </ul>
                  )}

                  <div className="opp-actions">
                    <button
                      type="button"
                      className="btn-link"
                      onClick={() => setSelectedSkill(item.skill)}
                    >
                      {isSelected ? 'Selected ✓' : 'Select skill →'}
                    </button>
                    <Link
                      className="btn-link"
                      to={`/future-fit?skills=${encodeURIComponent(item.skill)}`}
                    >
                      Simulate →
                    </Link>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}

      {gapData && gapData.gaps.length > 0 && (
        <div className="panel-card">
          <h2>Skills that unlock full opportunity readiness</h2>
          <div className="result-grid">
            {gapData.gaps.map((g) => (
              <div className="detail-meta-box" key={g.skill}>
                <div className="card-top">
                  <strong>{g.skill}</strong>
                  <span className="tag">Unlocks {g.unlocked_count}</span>
                </div>
                <p className="muted">Demanded in {g.demand_count} eligible opportunities</p>
                {g.unlocked_opportunities.length > 0 && (
                  <ul className="compact-list">
                    {g.unlocked_opportunities.slice(0, 3).map((u) => (
                      <li key={u.opportunity_id}>
                        <Link to={`/opportunities/${u.opportunity_id}`}>{u.title}</Link>
                        <span>{Math.round(u.new_match_ratio * 100)}% fit</span>
                      </li>
                    ))}
                  </ul>
                )}
                <div className="opp-actions">
                  <Link
                    className="btn-link"
                    to={`/future-fit?skills=${encodeURIComponent(g.skill)}`}
                  >
                    Simulate {g.skill} →
                  </Link>
                  <Link className="btn-link" to="/learning-roadmap">
                    Plan study →
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {adapted.combinations.length > 0 && (
        <div className="panel-card">
          <h2>Combined skill recommendations</h2>
          <p className="muted">
            Pairs or groups of skills that together unlock the broadest set of opportunities.
          </p>
          <div className="result-grid">
            {adapted.combinations.slice(0, 4).map((combo, idx) => (
              <div className="detail-meta-box" key={idx}>
                <div className="tags">
                  {combo.skills.map((s) => (
                    <span className="tag" key={s}>
                      {s}
                    </span>
                  ))}
                </div>
                <p className="muted">
                  <strong>{combo.improvedCount}</strong> improved ·{' '}
                  <strong>{combo.newlyActionableCount}</strong> newly actionable · Est.{' '}
                  {formatHours(combo.estimatedHours)}
                </p>
                {combo.missingPrerequisites.length > 0 && (
                  <small className="muted">
                    Prerequisites: {combo.missingPrerequisites.join(', ')}
                  </small>
                )}
                <div className="opp-actions">
                  <Link
                    className="btn-link"
                    to={`/future-fit?skills=${encodeURIComponent(combo.skills.join(','))}`}
                  >
                    Simulate combination →
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
