import { mockData } from './mockData.js';

export const isMock = import.meta.env.VITE_USE_MOCK !== 'false';
const rawApiUrl = (import.meta.env.VITE_API_URL || '').trim();
const API_BASE = rawApiUrl ? rawApiUrl.replace(/\/+$/, '') : '/api';

async function parseError(response) {
  let message = `Request failed (${response.status}).`;
  try {
    const body = await response.json();
    if (body?.detail?.message) {
      message = body.detail.message;
    } else if (typeof body?.detail === 'string') {
      message = body.detail;
    } else if (body?.message) {
      message = body.message;
    }
  } catch {
    // Keep default status message when response body is not JSON
  }
  const err = new Error(message);
  err.status = response.status;
  return err;
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  return response.json();
}

export async function getHealth() {
  return requestJson('/health');
}

export async function getOpportunities(params = {}) {
  const qs = new URLSearchParams();
  if (params.type) qs.set('type', params.type);
  if (params.skill) qs.set('skill', params.skill);
  if (params.q) qs.set('q', params.q);
  if (params.branch) qs.set('branch', params.branch);
  if (params.year) qs.set('year', String(params.year));
  if (params.cgpa !== undefined && params.cgpa !== '' && params.cgpa !== null) {
    qs.set('cgpa', String(params.cgpa));
  }
  if (params.active_only) qs.set('active_only', 'true');
  qs.set('limit', String(params.limit || 200));

  const query = qs.toString();
  return requestJson(`/opportunities${query ? `?${query}` : ''}`);
}

export async function getOpportunityById(id) {
  return requestJson(`/opportunities/${encodeURIComponent(id)}`);
}

export async function getRecommendations(file) {
  if (isMock) {
    await new Promise((r) => setTimeout(r, 500));
    return mockData;
  }
  const form = new FormData();
  form.append('resume', file);
  const response = await fetch(`${API_BASE}/recommendations`, {
    method: 'POST',
    body: form,
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const data = await response.json();
  if (!Array.isArray(data.recommendations)) {
    throw new Error('Unexpected backend response.');
  }
  return data;
}

export async function createManualProfile(payload) {
  return requestJson('/profiles', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getManualProfile(profileId) {
  return requestJson(`/profiles/${encodeURIComponent(profileId)}`);
}

export async function getProfileRecommendations(payload) {
  if (isMock) {
    await new Promise((r) => setTimeout(r, 400));
    return mockData;
  }
  return requestJson('/profiles/recommendations', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function analyzeAdvanced(payload) {
  return requestJson('/advanced/analyze', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function simulateSkills(payload) {
  return requestJson('/advanced/simulate-skills', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function compareOpportunities(payload) {
  return requestJson('/advanced/compare', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getAdvancedRoadmap(payload) {
  return requestJson('/advanced/roadmap', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getResumeAdvice(payload) {
  return requestJson('/advanced/resume-advice', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getSkillGap(payload) {
  return requestJson('/insights/skill-gap', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getCareerPath(payload) {
  return requestJson('/insights/career-path', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
