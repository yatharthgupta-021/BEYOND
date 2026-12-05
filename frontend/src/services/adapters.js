export function isFiniteNumber(value) {
  return typeof value === 'number' && Number.isFinite(value);
}

export function formatPercent(value) {
  return isFiniteNumber(value) ? `${Math.round(value)}%` : 'Unavailable';
}

export function formatHours(value) {
  return isFiniteNumber(value) ? `${value}h` : 'Unavailable';
}

const ELIGIBILITY_LABELS = {
  eligible: { label: 'Eligible', tone: 'success' },
  not_eligible: { label: 'Confirmed Ineligible', tone: 'danger' },
  unknown: { label: 'Eligibility Needs Verification', tone: 'caution' },
};

const GROUP_LABELS = {
  ready_to_apply: { label: 'Ready to Apply', tone: 'success' },
  prepare_and_apply: { label: 'Prepare & Apply', tone: 'info' },
  growth_opportunities: { label: 'Growth Opportunity', tone: 'caution' },
  currently_ineligible: { label: 'Currently Ineligible', tone: 'danger' },
  expired: { label: 'Expired', tone: 'muted' },
};

const FEASIBILITY_LABELS = {
  feasible: { label: 'Feasible before deadline', tone: 'success' },
  tight: { label: 'Tight timeline', tone: 'caution' },
  insufficient_time: { label: 'Insufficient time before deadline', tone: 'danger' },
  expired: { label: 'Deadline passed', tone: 'danger' },
  no_deadline: { label: 'No fixed deadline', tone: 'info' },
  already_ready: { label: 'Already ready', tone: 'success' },
};

const ROADMAP_MODE_LABELS = {
  upcoming_deadlines: 'Upcoming Deadlines',
  selected_opportunity: 'Selected Opportunity',
  career_path: 'Career Path',
  budget_max_impact: 'Time-Budget Max Impact',
  general_long_term: 'General Long-Term',
};

export function formatEligibility(eligibility) {
  const status = eligibility?.status || (typeof eligibility === 'string' ? eligibility : 'unknown');
  const mapped = ELIGIBILITY_LABELS[status] || {
    label: 'Eligibility Needs Verification',
    tone: 'caution',
  };
  return {
    status,
    label: mapped.label,
    tone: mapped.tone,
    unmetRequirements: Array.isArray(eligibility?.unmet_requirements)
      ? eligibility.unmet_requirements
      : [],
    missingInfo: Array.isArray(eligibility?.missing_information)
      ? eligibility.missing_information
      : [],
    note: eligibility?.note || '',
  };
}

export function formatGroupLabel(groupKey) {
  if (!groupKey) return null;
  return (
    GROUP_LABELS[groupKey] || {
      label: String(groupKey).replace(/_/g, ' '),
      tone: 'info',
    }
  );
}

export function formatFeasibility(code) {
  if (!code) return { label: 'Timeline unavailable', tone: 'muted' };
  return (
    FEASIBILITY_LABELS[code] || {
      label: String(code).replace(/_/g, ' '),
      tone: 'info',
    }
  );
}

export function formatRoadmapMode(mode) {
  return ROADMAP_MODE_LABELS[mode] || 'Personalised Plan';
}

export function adaptFutureFitResponse(res, catalogueMap = new Map()) {
  const rawItems = Array.isArray(res?.future_fit)
    ? res.future_fit
    : res?.future_fit
      ? [res.future_fit]
      : [];

  const items = rawItems.map((item) => {
    const before = isFiniteNumber(item.current_required_coverage)
      ? item.current_required_coverage
      : null;
    const after = isFiniteNumber(item.potential_skill_coverage)
      ? item.potential_skill_coverage
      : null;
    const delta = before !== null && after !== null ? after - before : null;
    const catMeta = catalogueMap.get(String(item.opportunity_id));

    return {
      opportunityId: item.opportunity_id,
      title: item.title || catMeta?.title || `Opportunity #${item.opportunity_id}`,
      type: item.type || catMeta?.type || '',
      deadline: item.deadline || catMeta?.deadline || '',
      eligibilityText: catMeta?.eligibility || '',
      beforeCoverage: before,
      afterCoverage: after,
      deltaPoints: delta,
      matchedSkills: Array.isArray(item.possessed_matched_skills)
        ? item.possessed_matched_skills
        : [],
      simulatedMatchedSkills: Array.isArray(item.hypothetical_future_skills)
        ? item.hypothetical_future_skills
        : [],
      remainingGaps: Array.isArray(item.missing_skills) ? item.missing_skills : [],
      prerequisites: Array.isArray(item.prerequisite_skills) ? item.prerequisite_skills : [],
      estimatedLearningHours: isFiniteNumber(item.estimated_learning_hours)
        ? item.estimated_learning_hours
        : null,
      availablePrepDays: isFiniteNumber(item.available_preparation_days)
        ? item.available_preparation_days
        : null,
      availablePrepHours: isFiniteNumber(item.available_preparation_hours)
        ? item.available_preparation_hours
        : null,
      feasibility: formatFeasibility(item.preparation_feasibility),
      preparationStatus: item.preparation_status || '',
      recommendedAction: item.recommended_next_action || '',
      note: item.note || '',
    };
  });

  const singleImpacts = Array.isArray(res?.skill_impact?.single_skill_impacts)
    ? res.skill_impact.single_skill_impacts
    : [];
  const combinations = Array.isArray(res?.skill_impact?.skill_combinations)
    ? res.skill_impact.skill_combinations
    : Array.isArray(res?.skill_impact?.top_unlock_combinations)
      ? res.skill_impact.top_unlock_combinations
      : [];

  // Aggregate meaningful summary metrics from actual backend fields without inventing values
  const improvedCount = items.filter((i) => i.deltaPoints !== null && i.deltaPoints > 0).length;
  const threshold = isFiniteNumber(res?.skill_impact?.readiness_threshold)
    ? res.skill_impact.readiness_threshold
    : 70;
  const newlyActionableCount = items.filter(
    (i) =>
      i.beforeCoverage !== null &&
      i.afterCoverage !== null &&
      i.beforeCoverage < threshold &&
      i.afterCoverage >= threshold
  ).length;
  const hourValues = items
    .map((i) => i.estimatedLearningHours)
    .filter((h) => isFiniteNumber(h));

  return {
    items,
    singleImpacts,
    combinations,
    readinessThreshold: threshold,
    summary: {
      improvedOpportunitiesCount: improvedCount,
      newlyActionableCount,
      maxEstimatedHours: hourValues.length > 0 ? Math.max(...hourValues) : null,
      minEstimatedHours: hourValues.length > 0 ? Math.min(...hourValues) : null,
    },
  };
}

export function adaptOpportunityUnlock(advancedAnalysis, skillGapResponse) {
  const unlock = advancedAnalysis?.opportunity_unlock_analysis || null;
  const singleImpacts = Array.isArray(unlock?.single_skill_impacts)
    ? unlock.single_skill_impacts
    : [];
  const combinations = Array.isArray(unlock?.skill_combinations)
    ? unlock.skill_combinations
    : Array.isArray(unlock?.top_unlock_combinations)
      ? unlock.top_unlock_combinations
      : [];

  const recs = Array.isArray(advancedAnalysis?.recommendations)
    ? advancedAnalysis.recommendations
    : [];
  const recById = new Map(recs.map((r) => [String(r.opportunity_id), r]));

  const enrichOppIds = (ids) =>
    (Array.isArray(ids) ? ids : []).map((id) => {
      const rec = recById.get(String(id));
      return {
        id,
        title: rec?.title || `Opportunity #${id}`,
        type: rec?.type || '',
        eligibilityStatus: rec?.eligibility?.status || 'unknown',
        missingSkills: Array.isArray(rec?.missing_skills) ? rec.missing_skills : [],
      };
    });

  return {
    readinessThreshold: isFiniteNumber(unlock?.readiness_threshold)
      ? unlock.readiness_threshold
      : null,
    singleImpacts: singleImpacts.map((s) => ({
      skill: s.skill,
      improvedCount: isFiniteNumber(s.improved_opportunities_count)
        ? s.improved_opportunities_count
        : 0,
      newlyActionableCount: isFiniteNumber(s.newly_actionable_count)
        ? s.newly_actionable_count
        : 0,
      crossingThresholdCount: isFiniteNumber(s.crossing_readiness_threshold_count)
        ? s.crossing_readiness_threshold_count
        : 0,
      averageScoreImprovement: isFiniteNumber(s.average_score_improvement)
        ? s.average_score_improvement
        : null,
      estimatedHours: isFiniteNumber(s.estimated_learning_hours)
        ? s.estimated_learning_hours
        : null,
      prerequisites: Array.isArray(s.skill_prerequisites) ? s.skill_prerequisites : [],
      benefitRatio: isFiniteNumber(s.benefit_to_effort_ratio) ? s.benefit_to_effort_ratio : null,
      explanation: s.explanation || '',
      affectedOpportunities: enrichOppIds(s.affected_opportunity_ids),
    })),
    combinations: combinations.map((c) => ({
      skills: Array.isArray(c.skills) ? c.skills : [],
      improvedCount: isFiniteNumber(c.improved_opportunities_count)
        ? c.improved_opportunities_count
        : 0,
      newlyActionableCount: isFiniteNumber(c.newly_actionable_count)
        ? c.newly_actionable_count
        : 0,
      crossingThresholdCount: isFiniteNumber(c.crossing_readiness_threshold_count)
        ? c.crossing_readiness_threshold_count
        : 0,
      estimatedHours: isFiniteNumber(c.estimated_learning_hours)
        ? c.estimated_learning_hours
        : null,
      missingPrerequisites: Array.isArray(c.missing_prerequisites)
        ? c.missing_prerequisites
        : [],
      affectedOpportunities: enrichOppIds(c.affected_opportunity_ids),
    })),
    skillGap: skillGapResponse || null,
  };
}

export function adaptRoadmapResponse(roadmap, dailyHoursOverride = null) {
  if (!roadmap || typeof roadmap !== 'object') return null;

  const stages = Array.isArray(roadmap.stages)
    ? roadmap.stages.map((st, idx) => ({
        stageNumber: st.stage_number ?? idx + 1,
        stageTitle: st.stage_title || `Stage ${idx + 1}`,
        skills: Array.isArray(st.skills)
          ? st.skills.map((sk) => ({
              skill: sk.skill || 'Skill',
              estimatedHours: isFiniteNumber(sk.estimated_introductory_hours)
                ? sk.estimated_introductory_hours
                : isFiniteNumber(sk.estimated_hours)
                  ? sk.estimated_hours
                  : null,
              estimatedDays: isFiniteNumber(sk.estimated_days) ? sk.estimated_days : null,
              satisfiedPrerequisites: Array.isArray(sk.prerequisites_already_satisfied)
                ? sk.prerequisites_already_satisfied
                : [],
              missingPrerequisites: Array.isArray(sk.missing_prerequisites)
                ? sk.missing_prerequisites
                : [],
              practiceObjective: sk.practice_objective || '',
              miniProjectIdea: sk.mini_project_idea || '',
              unlockImpact: sk.unlock_impact_summary || '',
              resources: Array.isArray(sk.free_resources)
                ? sk.free_resources.filter((r) => r && r.status !== 'unavailable' && r.title)
                : [],
            }))
          : [],
      }))
    : [];

  const totalHours = isFiniteNumber(roadmap.total_estimated_hours)
    ? roadmap.total_estimated_hours
    : null;
  const dailyHours = isFiniteNumber(dailyHoursOverride) && dailyHoursOverride > 0
    ? dailyHoursOverride
    : isFiniteNumber(roadmap.daily_learning_hours) && roadmap.daily_learning_hours > 0
      ? roadmap.daily_learning_hours
      : null;

  const estimatedDays =
    isFiniteNumber(roadmap.estimated_days_at_pace)
      ? roadmap.estimated_days_at_pace
      : totalHours !== null && dailyHours !== null
        ? Math.ceil(totalHours / dailyHours)
        : null;

  const totalSteps = stages.reduce((acc, s) => acc + s.skills.length, 0);

  return {
    mode: roadmap.mode || 'upcoming_deadlines',
    modeLabel: formatRoadmapMode(roadmap.mode),
    objective: roadmap.objective || '',
    dailyLearningHours: dailyHours,
    totalEstimatedHours: totalHours,
    estimatedDays,
    applyImmediatelyRecommended: Boolean(roadmap.apply_immediately_recommended),
    feasibility: formatFeasibility(roadmap.deadline_feasibility),
    stages,
    totalSteps,
    note: roadmap.note || '',
  };
}

export function adaptComparisonResponse(comparison) {
  if (!comparison || typeof comparison !== 'object') return null;
  return {
    sideBySide: Array.isArray(comparison.side_by_side) ? comparison.side_by_side : [],
    immediatePriorityId: comparison.immediate_application_priority ?? null,
    longTermAlternativeId: comparison.long_term_alternative ?? null,
    keyDifferences: Array.isArray(comparison.key_differences) ? comparison.key_differences : [],
    tradeOffs: Array.isArray(comparison.trade_offs) ? comparison.trade_offs : [],
    reasons: Array.isArray(comparison.reasons) ? comparison.reasons : [],
    uncertainty: Array.isArray(comparison.uncertainty_and_missing_info)
      ? comparison.uncertainty_and_missing_info
      : [],
  };
}
