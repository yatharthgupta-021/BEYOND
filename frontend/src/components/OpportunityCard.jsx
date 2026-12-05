import { Link } from 'react-router-dom';
import { useApp } from '../context/AppContext.jsx';
import { formatEligibility, formatGroupLabel, isFiniteNumber } from '../services/adapters.js';

export default function OpportunityCard({
  opportunity,
  matchScore = null,
  explanation = null,
  eligibility = null,
  deadlineStatus = null,
  recommendationGroup = null,
  recommendedAction = null,
}) {
  const { isSaved, toggleSave, compareIds, toggleCompareId } = useApp();
  if (!opportunity || typeof opportunity !== 'object') return null;

  const id = opportunity.id ?? opportunity.opportunity_id;
  const saved = isSaved(id);
  const comparing = compareIds.includes(String(id));
  const skills = Array.isArray(opportunity.skills)
    ? opportunity.skills.filter((s) => typeof s === 'string')
    : [];

  // Guard against eligibility being either a descriptive string (from GET /opportunities)
  // or a structured object (from advanced_analysis recommendations).
  const rawEligibilityObj =
    eligibility && typeof eligibility === 'object'
      ? eligibility
      : opportunity.eligibility && typeof opportunity.eligibility === 'object'
        ? opportunity.eligibility
        : null;

  const eligibilityText =
    typeof opportunity.eligibility === 'string' ? opportunity.eligibility : '';

  const eligInfo = rawEligibilityObj ? formatEligibility(rawEligibilityObj) : null;
  const groupInfo = recommendationGroup ? formatGroupLabel(recommendationGroup) : null;
  const isExpired = Boolean(deadlineStatus?.is_expired);

  return (
    <article className="result-card opp-card">
      <div className="card-top">
        <div className="card-badges">
          <span className="tag">
            {typeof opportunity.type === 'string' ? opportunity.type : 'Opportunity'}
          </span>
          {groupInfo && (
            <span className={`tag tone-${groupInfo.tone}`}>{groupInfo.label}</span>
          )}
          {eligInfo && (
            <span className={`tag tone-${eligInfo.tone}`}>{eligInfo.label}</span>
          )}
          {!groupInfo && !eligInfo && (
            <span className="tag demo-badge" title="Loaded from demonstration dataset">
              Demo dataset
            </span>
          )}
        </div>
        <button
          type="button"
          className={`save ${saved ? 'saved-active' : ''}`}
          aria-pressed={saved}
          onClick={() => toggleSave(opportunity)}
        >
          {saved ? 'Saved ✓' : 'Save +'}
        </button>
      </div>

      <h3>
        <Link to={`/opportunities/${id}`} className="card-title-link">
          {typeof opportunity.title === 'string' ? opportunity.title : `Opportunity #${id}`}
        </Link>
      </h3>

      {isFiniteNumber(matchScore) && (
        <div>
          <strong className="score">{matchScore}% skill match</strong>
          <div className="progress">
            <div style={{ width: `${Math.max(0, Math.min(100, matchScore))}%` }} />
          </div>
          {eligInfo && eligInfo.status === 'unknown' && (
            <small className="muted">
              Skill match does not confirm eligibility — check requirements below.
            </small>
          )}
        </div>
      )}

      <p>
        {typeof explanation === 'string' && explanation
          ? explanation
          : typeof opportunity.description === 'string' && opportunity.description
            ? opportunity.description
            : 'No description provided.'}
      </p>

      {typeof recommendedAction === 'string' &&
        recommendedAction &&
        !isExpired &&
        eligInfo?.status !== 'not_eligible' && (
          <small className="muted">
            <strong>Next step:</strong> {recommendedAction}
          </small>
        )}

      {skills.length > 0 && (
        <div className="tags">
          {skills.slice(0, 6).map((s) => (
            <span className="tag" key={s}>
              {s}
            </span>
          ))}
        </div>
      )}

      <div className="opp-meta">
        {eligibilityText && <small>Eligibility: {eligibilityText}</small>}
        {!eligibilityText && eligInfo?.unmetRequirements?.length > 0 && (
          <small>Unmet criteria: {eligInfo.unmetRequirements.join(', ')}</small>
        )}
        {!eligibilityText && eligInfo?.missingInfo?.length > 0 && (
          <small>Needs verification: {eligInfo.missingInfo.join(', ').replace(/_/g, ' ')}</small>
        )}
        <small>
          Deadline: {typeof opportunity.deadline === 'string' && opportunity.deadline ? opportunity.deadline : 'Not provided'}
          {isFiniteNumber(deadlineStatus?.days_remaining) && !isExpired
            ? ` (${deadlineStatus.days_remaining} days left)`
            : isExpired
              ? ' (Expired)'
              : ''}
        </small>
      </div>

      <div className="opp-actions">
        <Link className="btn-link" to={`/opportunities/${id}`}>
          View details →
        </Link>
        <button
          type="button"
          className={`compare-toggle ${comparing ? 'comparing' : ''}`}
          aria-pressed={comparing}
          onClick={() => toggleCompareId(id)}
        >
          {comparing ? 'In Compare ✓' : '+ Compare'}
        </button>
      </div>
    </article>
  );
}
