import test from 'node:test';
import assert from 'node:assert/strict';
import {
  adaptComparisonResponse,
  adaptFutureFitResponse,
  adaptOpportunityUnlock,
  adaptRoadmapResponse,
  formatEligibility,
  formatGroupLabel,
  formatHours,
  formatPercent,
} from './adapters.js';

test('formatPercent and formatHours distinguish genuine zero from missing', () => {
  assert.equal(formatPercent(0), '0%');
  assert.equal(formatPercent(75), '75%');
  assert.equal(formatPercent(null), 'Unavailable');
  assert.equal(formatPercent(undefined), 'Unavailable');

  assert.equal(formatHours(0), '0h');
  assert.equal(formatHours(16), '16h');
  assert.equal(formatHours(null), 'Unavailable');
});

test('adaptFutureFitResponse maps Docker + FastAPI simulation accurately', () => {
  const sample = {
    future_fit: [
      {
        opportunity_id: 101,
        title: 'Python Backend Developer Intern',
        possessed_matched_skills: ['Python', 'SQL'],
        hypothetical_future_skills: ['FastAPI'],
        missing_skills: ['Git', 'FastAPI'],
        current_required_coverage: 50,
        potential_skill_coverage: 75,
        estimated_learning_hours: 16,
        prerequisite_skills: [],
        available_preparation_days: 15,
        available_preparation_hours: 30.0,
        preparation_feasibility: 'feasible',
        preparation_status: 'Prepare and apply',
        recommended_next_action: 'Learn FastAPI (~16h) within your 30.0h window before applying.',
      },
    ],
    skill_impact: {
      readiness_threshold: 70,
      single_skill_impacts: [{ skill: 'FastAPI', improved_opportunities_count: 2, newly_actionable_count: 1 }],
      skill_combinations: [],
    },
  };

  const adapted = adaptFutureFitResponse(sample);
  assert.equal(adapted.items.length, 1);
  assert.equal(adapted.items[0].beforeCoverage, 50);
  assert.equal(adapted.items[0].afterCoverage, 75);
  assert.equal(adapted.items[0].deltaPoints, 25);
  assert.equal(adapted.items[0].estimatedLearningHours, 16);
  assert.equal(adapted.summary.improvedOpportunitiesCount, 1);
  assert.equal(adapted.summary.newlyActionableCount, 1);
  assert.equal(adapted.summary.minEstimatedHours, 16);
});

test('adaptRoadmapResponse extracts career_path stages and filters unavailable resources', () => {
  const roadmap = {
    mode: 'career_path',
    objective: 'Data Scientist career alignment',
    daily_learning_hours: 2.0,
    total_estimated_hours: 24,
    estimated_days_at_pace: 12.0,
    apply_immediately_recommended: false,
    deadline_feasibility: 'no_deadline',
    stages: [
      {
        stage_number: 1,
        stage_title: 'Target Skills & Applied Practice',
        skills: [
          {
            skill: 'Statistical Analysis',
            estimated_introductory_hours: 24,
            estimated_days: 12.0,
            prerequisites_already_satisfied: [],
            missing_prerequisites: [],
            practice_objective: 'Build a working exercise.',
            mini_project_idea: 'Create a module.',
            free_resources: [
              { status: 'unavailable', title: 'No curated offline URL', url: '' },
              { title: 'Khan Academy Statistics', url: 'https://example.com', type: 'Course' },
            ],
            unlock_impact_summary: 'Supports Data Scientist career alignment.',
          },
        ],
      },
    ],
  };

  const adapted = adaptRoadmapResponse(roadmap, 2.0);
  assert.equal(adapted.modeLabel, 'Career Path');
  assert.equal(adapted.totalEstimatedHours, 24);
  assert.equal(adapted.estimatedDays, 12);
  assert.equal(adapted.totalSteps, 1);
  assert.equal(adapted.stages[0].skills[0].skill, 'Statistical Analysis');
  assert.equal(adapted.stages[0].skills[0].resources.length, 1);
  assert.equal(adapted.stages[0].skills[0].resources[0].title, 'Khan Academy Statistics');
});

test('adaptOpportunityUnlock maps single_skill_impacts and skill_combinations', () => {
  const adv = {
    recommendations: [
      { opportunity_id: 101, title: 'Python Backend Developer Intern', type: 'Internship', eligibility: { status: 'eligible' } },
    ],
    opportunity_unlock_analysis: {
      readiness_threshold: 70,
      single_skill_impacts: [
        {
          skill: 'Git',
          improved_opportunities_count: 11,
          newly_actionable_count: 3,
          crossing_readiness_threshold_count: 4,
          estimated_learning_hours: 10,
          affected_opportunity_ids: [101],
        },
      ],
      skill_combinations: [
        {
          skills: ['Git', 'FastAPI'],
          improved_opportunities_count: 12,
          newly_actionable_count: 4,
          estimated_learning_hours: 26,
          affected_opportunity_ids: [101],
        },
      ],
    },
  };

  const adapted = adaptOpportunityUnlock(adv, null);
  assert.equal(adapted.singleImpacts[0].skill, 'Git');
  assert.equal(adapted.singleImpacts[0].improvedCount, 11);
  assert.equal(adapted.singleImpacts[0].affectedOpportunities[0].title, 'Python Backend Developer Intern');
  assert.equal(adapted.combinations[0].skills.length, 2);
});

test('adaptComparisonResponse and label formatters avoid raw snake_case', () => {
  const cmp = adaptComparisonResponse({
    side_by_side: [{ opportunity_id: 101, title: 'Backend Intern', match_score: 50 }],
    immediate_application_priority: 101,
    key_differences: ['Coverage: 50% vs 25%'],
    reasons: ['Higher skill match'],
  });
  assert.equal(cmp.immediatePriorityId, 101);
  assert.equal(cmp.sideBySide[0].match_score, 50);

  assert.equal(formatEligibility('not_eligible').label, 'Confirmed Ineligible');
  assert.equal(formatEligibility('unknown').label, 'Eligibility Needs Verification');
  assert.equal(formatGroupLabel('ready_to_apply').label, 'Ready to Apply');
});
