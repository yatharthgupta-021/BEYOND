import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  analyzeAdvanced,
  createManualProfile,
  getHealth,
  getProfileRecommendations,
} from '../services/api.js';

const AppContext = createContext(null);

const SAVED_STORAGE_KEY = 'beyond_saved_opportunities_v1';
const ANALYSIS_STORAGE_KEY = 'beyond_session_analysis_v1';
const PROFILE_STORAGE_KEY = 'beyond_session_profile_v1';

const DEFAULT_PROFILE = {
  profile_id: null,
  name: '',
  education: 'B.Tech',
  branch: '',
  academic_year: 3,
  cgpa: '',
  skills: [],
  interests: [],
  weekly_hours: 10,
  preferred_work_mode: '',
};

const DEFAULT_ANALYSIS = {
  recommendationData: null,
  advancedAnalysis: null,
  resumeMeta: null,
};

function readStorage(storage, key, fallback) {
  try {
    const raw = storage.getItem(key);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw);
    if (parsed === null || parsed === undefined) return fallback;
    return parsed;
  } catch {
    return fallback;
  }
}

function sanitizeSavedItems(raw) {
  if (!Array.isArray(raw)) return [];
  return raw
    .filter((item) => item && typeof item === 'object' && (item.id ?? item.opportunity_id) != null)
    .map((item) => ({
      id: item.id ?? item.opportunity_id,
      title: typeof item.title === 'string' ? item.title : `Opportunity #${item.id ?? item.opportunity_id}`,
      type: typeof item.type === 'string' ? item.type : 'Opportunity',
      description: typeof item.description === 'string' ? item.description : '',
      skills: Array.isArray(item.skills) ? item.skills.filter((s) => typeof s === 'string') : [],
      eligibility: typeof item.eligibility === 'string' ? item.eligibility : '',
      deadline: typeof item.deadline === 'string' ? item.deadline : '',
    }));
}

function sanitizeSessionAnalysis(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return DEFAULT_ANALYSIS;
  }
  return {
    recommendationData:
      raw.recommendationData && typeof raw.recommendationData === 'object'
        ? raw.recommendationData
        : null,
    advancedAnalysis:
      raw.advancedAnalysis && typeof raw.advancedAnalysis === 'object'
        ? raw.advancedAnalysis
        : null,
    resumeMeta:
      raw.resumeMeta && typeof raw.resumeMeta === 'object' ? raw.resumeMeta : null,
  };
}

function writeStorage(storage, key, value) {
  try {
    if (value === null || value === undefined) {
      storage.removeItem(key);
    } else {
      storage.setItem(key, JSON.stringify(value));
    }
  } catch {
    // Ignore storage quota errors
  }
}

export function AppProvider({ children }) {
  const [savedItems, setSavedItems] = useState(() =>
    sanitizeSavedItems(readStorage(localStorage, SAVED_STORAGE_KEY, []))
  );

  const [sessionAnalysis, setSessionAnalysis] = useState(() =>
    sanitizeSessionAnalysis(readStorage(sessionStorage, ANALYSIS_STORAGE_KEY, DEFAULT_ANALYSIS))
  );

  const [studentProfile, setStudentProfileState] = useState(() => {
    const stored = readStorage(sessionStorage, PROFILE_STORAGE_KEY, {});
    const safeStored = stored && typeof stored === 'object' && !Array.isArray(stored) ? stored : {};
    return {
      ...DEFAULT_PROFILE,
      ...safeStored,
      skills: Array.isArray(safeStored.skills) ? safeStored.skills : [],
      interests: Array.isArray(safeStored.interests) ? safeStored.interests : [],
    };
  });

  const [compareIds, setCompareIds] = useState([]);
  const [backendHealth, setBackendHealth] = useState(null);
  const [healthError, setHealthError] = useState('');

  useEffect(() => {
    let active = true;
    getHealth()
      .then((res) => {
        if (active) {
          setBackendHealth(res);
          setHealthError('');
        }
      })
      .catch((err) => {
        if (active) {
          setHealthError(err.message || 'Backend health check failed.');
        }
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    writeStorage(localStorage, SAVED_STORAGE_KEY, savedItems);
  }, [savedItems]);

  useEffect(() => {
    writeStorage(sessionStorage, ANALYSIS_STORAGE_KEY, sessionAnalysis);
  }, [sessionAnalysis]);

  useEffect(() => {
    writeStorage(sessionStorage, PROFILE_STORAGE_KEY, studentProfile);
  }, [studentProfile]);

  const savedIdSet = useMemo(
    () => new Set(savedItems.map((item) => String(item.id ?? item.opportunity_id))),
    [savedItems]
  );

  const isSaved = useCallback((id) => savedIdSet.has(String(id)), [savedIdSet]);

  const toggleSave = useCallback((opportunity) => {
    const rawId = opportunity?.id ?? opportunity?.opportunity_id;
    if (rawId === undefined || rawId === null) return;
    const key = String(rawId);
    setSavedItems((prev) => {
      const exists = prev.some((item) => String(item.id ?? item.opportunity_id) === key);
      if (exists) {
        return prev.filter((item) => String(item.id ?? item.opportunity_id) !== key);
      }
      return [
        {
          id: rawId,
          title: typeof opportunity.title === 'string' ? opportunity.title : `Opportunity #${rawId}`,
          type: typeof opportunity.type === 'string' ? opportunity.type : 'Opportunity',
          description:
            typeof opportunity.description === 'string'
              ? opportunity.description
              : typeof opportunity.explanation === 'string'
                ? opportunity.explanation
                : '',
          skills: Array.isArray(opportunity.skills)
            ? opportunity.skills.filter((s) => typeof s === 'string')
            : [
                ...(Array.isArray(opportunity.matched_skills) ? opportunity.matched_skills : []),
                ...(Array.isArray(opportunity.missing_skills) ? opportunity.missing_skills : []),
              ],
          eligibility: typeof opportunity.eligibility === 'string' ? opportunity.eligibility : '',
          deadline: typeof opportunity.deadline === 'string' ? opportunity.deadline : '',
        },
        ...prev,
      ];
    });
  }, []);

  const setResumeAnalysis = useCallback((data, fileName) => {
    const extractedSkills = Array.isArray(data?.student_profile?.skills)
      ? data.student_profile.skills
      : [];
    setSessionAnalysis({
      recommendationData: data || null,
      advancedAnalysis: data?.advanced_analysis || null,
      resumeMeta: {
        fileName: fileName || 'Uploaded resume.pdf',
        analyzedAt: new Date().toISOString(),
      },
    });
    if (extractedSkills.length) {
      setStudentProfileState((prev) => ({
        ...prev,
        skills: prev.skills?.length ? prev.skills : extractedSkills,
      }));
    }
  }, []);

  const clearResumeAnalysis = useCallback(() => {
    setSessionAnalysis(DEFAULT_ANALYSIS);
  }, []);

  const updateStudentProfile = useCallback((updater) => {
    setStudentProfileState((prev) =>
      typeof updater === 'function' ? updater(prev) : { ...prev, ...updater }
    );
  }, []);

  const syncProfileAndAnalyze = useCallback(
    async (profileOverride = null) => {
      const prof = profileOverride || studentProfile;
      const skillsList = Array.isArray(prof.skills) ? prof.skills : [];
      const interestsList = Array.isArray(prof.interests) ? prof.interests : [];
      const cgpaNum =
        prof.cgpa !== '' && prof.cgpa !== null && prof.cgpa !== undefined
          ? Number(prof.cgpa)
          : null;
      const yearNum =
        prof.academic_year !== '' && prof.academic_year !== null && prof.academic_year !== undefined
          ? Number(prof.academic_year)
          : null;
      const weeklyHoursNum = Number(prof.weekly_hours) || 10;

      const manualPayload = {
        name: (prof.name || '').trim() || 'Student',
        branch: prof.branch ? prof.branch.trim().toUpperCase() : null,
        academic_year: yearNum,
        cgpa: cgpaNum,
        education: (prof.education || '').trim() || 'B.Tech',
        skills: skillsList,
        interests: interestsList,
        weekly_hours: weeklyHoursNum,
      };

      const [savedProfile, recData, advData] = await Promise.all([
        createManualProfile(manualPayload),
        getProfileRecommendations(manualPayload),
        analyzeAdvanced({
          skills: skillsList,
          education: prof.branch
            ? `${manualPayload.education} ${prof.branch}`
            : manualPayload.education,
          academic_year: yearNum,
          cgpa: cgpaNum,
          interests: interestsList,
          preferred_work_mode: prof.preferred_work_mode || null,
          daily_learning_hours: Number((weeklyHoursNum / 7).toFixed(2)) || 2.0,
          top_k: 10,
        }),
      ]);

      setStudentProfileState((prev) => ({
        ...prev,
        ...prof,
        profile_id: savedProfile.profile_id,
        skills: Array.isArray(savedProfile.skills) ? savedProfile.skills : skillsList,
      }));

      setSessionAnalysis((prev) => ({
        ...prev,
        recommendationData: recData,
        advancedAnalysis: advData?.analysis || recData?.advanced_analysis || null,
      }));

      return { savedProfile, recData, advData };
    },
    [studentProfile]
  );

  const toggleCompareId = useCallback((id) => {
    const key = String(id);
    setCompareIds((prev) => {
      if (prev.includes(key)) {
        return prev.filter((item) => item !== key);
      }
      if (prev.length >= 2) {
        return [prev[1], key];
      }
      return [...prev, key];
    });
  }, []);

  const activeSkills = useMemo(() => {
    if (Array.isArray(studentProfile.skills) && studentProfile.skills.length) {
      return studentProfile.skills;
    }
    if (Array.isArray(sessionAnalysis.advancedAnalysis?.student_profile?.skills) &&
        sessionAnalysis.advancedAnalysis.student_profile.skills.length) {
      return sessionAnalysis.advancedAnalysis.student_profile.skills;
    }
    if (Array.isArray(sessionAnalysis.recommendationData?.student_profile?.skills) &&
        sessionAnalysis.recommendationData.student_profile.skills.length) {
      return sessionAnalysis.recommendationData.student_profile.skills;
    }
    return [];
  }, [studentProfile.skills, sessionAnalysis]);

  const value = {
    savedItems,
    isSaved,
    toggleSave,
    recommendationData: sessionAnalysis.recommendationData,
    advancedAnalysis: sessionAnalysis.advancedAnalysis,
    resumeMeta: sessionAnalysis.resumeMeta,
    setResumeAnalysis,
    clearResumeAnalysis,
    studentProfile,
    updateStudentProfile,
    syncProfileAndAnalyze,
    activeSkills,
    compareIds,
    toggleCompareId,
    setCompareIds,
    backendHealth,
    healthError,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error('useApp must be used within AppProvider');
  }
  return ctx;
}
