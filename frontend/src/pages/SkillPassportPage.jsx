import { Link } from 'react-router-dom';
import DashboardLayout from '../components/DashboardLayout.jsx';
import { useApp } from '../context/AppContext.jsx';

const PROVENANCE_LABELS = {
  experience_supported: 'Work Experience',
  project_supported: 'Project Evidence',
  certification_supported: 'Certification',
  explicitly_declared: 'Skills Section Only',
  self_reported: 'Self-Reported Profile',
  interest_only: 'Learning Interest Only',
  ambiguous: 'Needs Clarification',
  negated: 'Negated / Not Possessed',
};

const EVIDENCE_TYPE_LABELS = {
  experience: 'Experience',
  project: 'Project',
  certification: 'Certification',
  skills_section: 'Skills Section',
};

function formatProvenanceLabel(raw) {
  if (!raw || typeof raw !== 'string') return 'Source unavailable';
  return PROVENANCE_LABELS[raw] || raw.replace(/_/g, ' ');
}

function formatEvidenceScore(score) {
  if (typeof score === 'number' && Number.isFinite(score)) {
    return `${Math.round(score * 100)}%`;
  }
  return 'Evidence score unavailable';
}

function SkillCategoryCard({ title, description, skills, emptyText, tagClass = 'tag' }) {
  const list = Array.isArray(skills) ? skills : [];
  return (
    <div className="panel-card">
      <div className="card-top">
        <h3>{title}</h3>
        <span className="tag">{list.length}</span>
      </div>
      {description && <p className="muted">{description}</p>}
      <div className="tags">
        {list.length > 0 ? (
          list.map((s) => (
            <span className={tagClass} key={s}>
              {s}
            </span>
          ))
        ) : (
          <span className="muted">{emptyText}</span>
        )}
      </div>
    </div>
  );
}

export default function SkillPassportPage() {
  const { advancedAnalysis, activeSkills } = useApp();
  const profile = advancedAnalysis?.student_profile;
  const grouped = advancedAnalysis?.skill_provenance;
  const resumeEvidence = advancedAnalysis?.resume_evidence;

  const confirmedSkills =
    grouped?.confirmed_possessed_skills ?? profile?.confirmed_possessed_skills ?? [];
  const declaredSkills = grouped?.declared_skills ?? profile?.declared_skills ?? [];
  const projectSkills =
    grouped?.project_supported_skills ?? profile?.project_supported_skills ?? [];
  const experienceSkills =
    grouped?.experience_supported_skills ?? profile?.experience_supported_skills ?? [];
  const interestSkills = grouped?.interest_only_skills ?? profile?.interest_only_skills ?? [];
  const clarificationSkills =
    grouped?.skills_requiring_confirmation ??
    profile?.skills_requiring_confirmation ??
    grouped?.ambiguous_skills ??
    profile?.ambiguous_skills ??
    [];
  const negatedSkills = grouped?.negated_skills ?? profile?.negated_skills ?? [];

  // Per-skill provenance lives on student_profile.skill_provenance (NOT top-level advancedAnalysis.skill_provenance, which is grouped arrays)
  const rawPerSkill = profile?.skill_provenance;
  const perSkillEntries =
    rawPerSkill && typeof rawPerSkill === 'object' && !Array.isArray(rawPerSkill)
      ? Object.entries(rawPerSkill).filter(
          ([, info]) => info && typeof info === 'object' && !Array.isArray(info)
        )
      : [];

  // Merge all_evidence_types from resume_evidence.skills if present
  const evidenceBySkill = new Map(
    (Array.isArray(resumeEvidence?.skills) ? resumeEvidence.skills : []).map((entry) => [
      entry.skill,
      entry,
    ])
  );

  const summary = resumeEvidence?.summary;

  return (
    <DashboardLayout
      title="Skill Passport"
      kicker="AI ENGINE 2.1 · SKILL PROVENANCE"
      subtitle="Verified, declared, project-supported, and experience-supported skill breakdown."
    >
      {!profile ? (
        <div className="state-box">
          <h3>Skill Passport not generated yet</h3>
          <p className="muted">
            Upload a resume or complete onboarding to generate your Skill Passport with provenance
            scores.
          </p>
          {activeSkills.length > 0 && (
            <div className="tags">
              {activeSkills.map((s) => (
                <span className="tag" key={s}>
                  {s}
                </span>
              ))}
            </div>
          )}
          <Link className="btn btn-sm" to="/onboarding">
            Go to Onboarding ↗
          </Link>
        </div>
      ) : (
        <div className="page-stack">
          {summary && (
            <div className="kpi-grid">
              <div className="kpi-card">
                <span className="kicker">CONFIRMED SKILLS</span>
                <strong>{confirmedSkills.length}</strong>
                <small className="muted">Matched against skill ontology</small>
              </div>
              <div className="kpi-card">
                <span className="kicker">PROJECT-BACKED</span>
                <strong>{summary.project_backed ?? projectSkills.length}</strong>
                <small className="muted">Found in project descriptions</small>
              </div>
              <div className="kpi-card">
                <span className="kicker">EXPERIENCE-BACKED</span>
                <strong>{summary.experience_backed ?? experienceSkills.length}</strong>
                <small className="muted">Found in work or internships</small>
              </div>
              <div className="kpi-card">
                <span className="kicker">NEEDS CLARIFICATION</span>
                <strong>{clarificationSkills.length}</strong>
                <small className="muted">Skills section only or ambiguous</small>
              </div>
            </div>
          )}

          {resumeEvidence?.note && (
            <div className="notice-banner" role="note">
              {resumeEvidence.note}
            </div>
          )}

          <div className="two-col-grid">
            <SkillCategoryCard
              title="Confirmed Skills"
              description="Skills backed by positive evidence in your resume or profile."
              skills={confirmedSkills}
              emptyText="No confirmed skills detected yet."
            />
            <SkillCategoryCard
              title="Declared Skills (Skills Section)"
              description="Listed in your Skills section without supporting project or work bullets."
              skills={declaredSkills}
              emptyText="All declared skills are backed by projects or experience."
            />
          </div>

          <div className="two-col-grid">
            <SkillCategoryCard
              title="Project-Supported Skills"
              description="Directly demonstrated in project descriptions."
              skills={projectSkills}
              emptyText="No project-linked skill evidence detected yet."
            />
            <SkillCategoryCard
              title="Experience-Supported Skills"
              description="Demonstrated in internships or work experience."
              skills={experienceSkills}
              emptyText="No work-experience skill evidence detected yet."
            />
          </div>

          <div className="two-col-grid">
            <SkillCategoryCard
              title="Learning Interests"
              description="Mentioned as areas of interest rather than current proficiency."
              skills={interestSkills}
              emptyText="No interest-only mentions detected."
              tagClass="tag demo-badge"
            />
            <SkillCategoryCard
              title="Skills Requiring Clarification"
              description="Unbacked or ambiguous mentions — add concrete project bullets to strengthen these."
              skills={clarificationSkills}
              emptyText="No skills flagged for clarification."
              tagClass="tag missing"
            />
          </div>

          {negatedSkills.length > 0 && (
            <SkillCategoryCard
              title="Excluded / Negated Mentions"
              description="Explicitly marked as not possessed in the resume text."
              skills={negatedSkills}
              emptyText="None."
              tagClass="tag demo-badge"
            />
          )}

          <div className="panel-card">
            <div className="card-top">
              <div>
                <h3>Skill Provenance &amp; Evidence Scores</h3>
                <p className="muted">
                  Individual evidence source, score, and supporting resume excerpts for each
                  detected skill.
                </p>
              </div>
            </div>

            {perSkillEntries.length === 0 ? (
              <p className="muted">
                Per-skill provenance details are not available for the current session.
              </p>
            ) : (
              <div className="provenance-grid">
                {perSkillEntries.map(([skill, info]) => {
                  const evDetail = evidenceBySkill.get(skill);
                  const allTypes = Array.isArray(evDetail?.all_evidence_types)
                    ? evDetail.all_evidence_types.map((t) => EVIDENCE_TYPE_LABELS[t] || t)
                    : [];
                  const snippets = Array.isArray(info.supporting_snippets)
                    ? info.supporting_snippets
                    : [];
                  const hasScore =
                    typeof info.evidence_score === 'number' &&
                    Number.isFinite(info.evidence_score);

                  return (
                    <div className="detail-meta-box" key={skill}>
                      <div className="card-top">
                        <strong>{skill}</strong>
                        <span className={info.possessed ? 'tag' : 'tag missing'}>
                          {hasScore
                            ? `Evidence: ${formatEvidenceScore(info.evidence_score)}`
                            : 'Evidence score unavailable'}
                        </span>
                      </div>
                      <p className="muted">
                        Source: {formatProvenanceLabel(info.provenance)}
                        {allTypes.length > 0 ? ` (${allTypes.join(', ')})` : ''}
                      </p>
                      {snippets.length > 0 && (
                        <ul className="compact-list">
                          {snippets.slice(0, 2).map((snip, idx) => (
                            <li key={idx}>
                              <span className="muted">{snip}</span>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
