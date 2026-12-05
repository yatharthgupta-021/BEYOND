# OpportunityHub Backend — Frontend Integration Guide

This document is the complete contract and integration reference for connecting the React + Vite frontend to the OpportunityHub FastAPI backend.

---

## 1. One-Shot Local Setup

Run these commands from the **repository root** (`OpportunityHub/`):

```bash
# 1. Install backend dependencies (Python 3.11+ supported)
pip install -r backend/requirements.txt

# 2. (Optional) Verify/seed synthetic dataset (26 opportunities)
python -m backend.tools.seed_data

# 3. Start the API server
python -m uvicorn backend.main:app --reload
```

Verify the server is running:
- **Base URL:** `http://127.0.0.1:8000`
- **Root check:** `GET http://127.0.0.1:8000/` -> `{"message": "OpportunityHub API is running"}`
- **Health & Dataset count:** `GET http://127.0.0.1:8000/health`
- **Interactive Swagger UI:** `http://127.0.0.1:8000/docs`

---

## 2. Primary Contract Endpoint (`POST /recommendations`)

- **Base URL:** `http://127.0.0.1:8000`
- **Endpoint:** `/recommendations`
- **Method:** `POST`
- **Content-Type:** `multipart/form-data`
- **Form Field Name:** **`resume`** (exact string; single `.pdf` file, max `5 MB`, max `15` pages)

### Copy-Paste `fetch` Example

> **IMPORTANT:** Do **NOT** set the `Content-Type` header manually when using `FormData`. The browser must set `multipart/form-data; boundary=...` automatically, or FastAPI will reject the request with `415 NOT_PDF`.

```javascript
export async function getResumeRecommendations(pdfFile) {
  const formData = new FormData();
  formData.append("resume", pdfFile); // field name MUST be "resume"

  const response = await fetch("http://127.0.0.1:8000/recommendations", {
    method: "POST",
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    const code = data?.detail?.code ?? "UNKNOWN_ERROR";
    const message = data?.detail?.message ?? "Failed to get recommendations.";
    throw new Error(`[${code}] ${message}`);
  }

  const aiMode = response.headers.get("X-AI-Mode"); // "mock" | "real" | "fallback"
  return { data, aiMode };
}
```

### Copy-Paste Error Handling Snippet

```javascript
function formatApiError(errorPayload) {
  const code = errorPayload?.detail?.code || "INTERNAL_ERROR";
  const message =
    errorPayload?.detail?.message || "Something went wrong. Please try again.";
  return { code, message };
}
```

---

## 3. CORS Configuration

- **Allowed Origins (`CORS_ORIGINS`):** `http://localhost:5173`, `http://127.0.0.1:5173`
- **Allowed Methods:** `GET`, `POST`, `OPTIONS`
- **Allowed Headers:** `*`
- **Credentials:** `allow_credentials = true` (explicit origins only)
- **Exposed Response Headers:** `X-AI-Mode`, `X-Request-ID`, `X-Process-Time-Ms`

---

## 4. Literal JSON Examples (`POST /recommendations` & Errors)

### Success (`200 OK`)

```json
{
  "student_profile": {
    "skills": ["Python", "SQL", "Git"]
  },
  "recommendations": [
    {
      "opportunity_id": 101,
      "title": "Python Backend Developer Intern",
      "type": "Internship",
      "match_score": 89,
      "matched_skills": ["Python", "SQL", "Git"],
      "missing_skills": ["FastAPI"],
      "explanation": "Local rule match (AI engine unavailable) [score 89/100: skills 49/65, text 15/15, eligibility 15/15, deadline 5/5]. Matched: Python, SQL, Git. Missing: FastAPI.",
      "deadline": "2026-12-20"
    }
  ]
}
```

### Error Responses (`4xx` / `5xx`)

All non-2xx responses use the identical envelope `{ "detail": { "code", "message", "field" } }`:

- **`NO_FILE` (`422`):**
```json
{
  "detail": {
    "code": "NO_FILE",
    "message": "Missing required PDF file in multipart field 'resume'.",
    "field": "resume"
  }
}
```

- **`NOT_PDF` (`415`):**
```json
{
  "detail": {
    "code": "NOT_PDF",
    "message": "Uploaded file must have a .pdf extension.",
    "field": "resume"
  }
}
```

- **`FILE_TOO_LARGE` (`413`):**
```json
{
  "detail": {
    "code": "FILE_TOO_LARGE",
    "message": "File exceeds maximum allowed size of 5 MB.",
    "field": "resume"
  }
}
```

- **`AI_ENGINE_ERROR` (`503`):**
```json
{
  "detail": {
    "code": "AI_ENGINE_ERROR",
    "message": "AI matching engine failed or timed out.",
    "field": "resume"
  }
}
```

Other upload validation codes sharing the exact same shape:
- `EMPTY_FILE` (`400`) — 0-byte file uploaded
- `PDF_UNREADABLE` (`422`) — corrupt, encrypted, or >15-page PDF
- `NO_TEXT_IN_PDF` (`422`) — blank or scanned image-only PDF
- `DATA_UNAVAILABLE` (`404` / `503`) — requested opportunity/profile ID not found

---

## 5. Complete API Reference & Sample Payloads

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | API liveness check |
| `GET` | `/health` | Health, AI mode, and dataset count |
| `GET` | `/version` | Package name, version, build tag |
| `GET` | `/opportunities` | List & filter opportunities (`type`, `skill`, `q`, `branch`, `year`, `cgpa`, `active_only`, `limit`) |
| `GET` | `/opportunities/{id}` | Single opportunity lookup |
| `POST` | `/recommendations` | Frozen contract PDF resume matching (`resume` multipart field) |
| `POST` | `/profiles` | Create manual student profile |
| `GET` | `/profiles/{profile_id}` | Fetch saved manual student profile |
| `POST` | `/profiles/recommendations` | Recommendations from manual JSON profile (no PDF needed) |
| `POST` | `/insights/skill-gap` | Missing skills & opportunities unlocked by learning them |
| `POST` | `/insights/career-path` | Prerequisite-ordered weekly learning roadmap |

### A. Opportunity Listing & Filtering (`GET /opportunities`)

Example: `GET http://127.0.0.1:8000/opportunities?type=Internship&branch=CSE&year=3&cgpa=7.5&active_only=true&limit=20`

```json
{
  "count": 1,
  "items": [
    {
      "id": 101,
      "title": "Python Backend Developer Intern",
      "type": "Internship",
      "description": "Build and maintain REST APIs and data pipelines using Python and SQL.",
      "skills": ["Python", "SQL", "Git", "FastAPI"],
      "eligibility": "B.Tech CSE/IT 2nd/3rd year, CGPA >= 7.0",
      "deadline": "2026-12-20"
    }
  ]
}
```

### B. Student Profile Creation (`POST /profiles`)

**Request:**
```json
{
  "name": "Priya Verma",
  "branch": "CSE",
  "academic_year": 3,
  "cgpa": 8.4,
  "education": "B.Tech",
  "skills": ["Python", "SQL"],
  "interests": ["Backend", "Data"],
  "weekly_hours": 12
}
```

**Response (`201 Created`):**
```json
{
  "profile_id": "a1b2c3d4e5f6",
  "name": "Priya Verma",
  "branch": "CSE",
  "academic_year": 3,
  "cgpa": 8.4,
  "education": "B.Tech",
  "skills": ["Python", "SQL"],
  "interests": ["Backend", "Data"],
  "weekly_hours": 12
}
```

### C. Manual Profile Recommendations (`POST /profiles/recommendations`)

**Request:**
```json
{
  "name": "Priya Verma",
  "branch": "CSE",
  "academic_year": 3,
  "cgpa": 8.4,
  "skills": ["Python", "SQL"],
  "interests": ["Backend"],
  "weekly_hours": 10
}
```

**Response (`200 OK` — identical shape to `POST /recommendations`):**
```json
{
  "student_profile": {
    "skills": ["Python", "SQL"]
  },
  "recommendations": [
    {
      "opportunity_id": 101,
      "title": "Python Backend Developer Intern",
      "type": "Internship",
      "match_score": 68,
      "matched_skills": ["Python", "SQL"],
      "missing_skills": ["Git", "FastAPI"],
      "explanation": "Local rule match (AI engine unavailable) [score 68/100: skills 32/65, text 15/15, eligibility 15/15, deadline 5/5]. Matched: Python, SQL. Missing: Git, FastAPI.",
      "deadline": "2026-12-20"
    }
  ]
}
```

### D. Skill-Gap Analysis (`POST /insights/skill-gap`)

**Request:**
```json
{
  "skills": ["Python"],
  "branch": "CSE",
  "academic_year": 3,
  "cgpa": 8.0,
  "top_n": 5
}
```

**Response (`200 OK`):**
```json
{
  "current_skills": ["Python"],
  "eligible_opportunity_count": 20,
  "ready_now_count": 1,
  "gaps": [
    {
      "skill": "Git",
      "demand_count": 8,
      "unlocked_count": 4,
      "unlocked_opportunities": [
        {
          "opportunity_id": 101,
          "title": "Python Backend Developer Intern",
          "type": "Internship",
          "new_match_ratio": 0.5
        }
      ]
    }
  ]
}
```

### E. Career-Path Optimization (`POST /insights/career-path`)

**Request:**
```json
{
  "current_skills": ["Python"],
  "target_skills": ["FastAPI", "Docker"],
  "weekly_hours": 8,
  "branch": "CSE",
  "academic_year": 3,
  "cgpa": 8.0
}
```

**Response (`200 OK`):**
```json
{
  "current_skills": ["Python"],
  "target_skills": ["FastAPI", "Docker"],
  "weekly_hours": 8,
  "total_estimated_hours": 38,
  "total_weeks": 5,
  "steps": [
    {
      "order": 1,
      "skill": "REST API",
      "prerequisites": [],
      "estimated_hours": 8,
      "start_week": 1,
      "end_week": 1,
      "unlocks_count": 2
    },
    {
      "order": 2,
      "skill": "Linux",
      "prerequisites": [],
      "estimated_hours": 10,
      "start_week": 2,
      "end_week": 3,
      "unlocks_count": 1
    },
    {
      "order": 3,
      "skill": "FastAPI",
      "prerequisites": ["REST API"],
      "estimated_hours": 10,
      "start_week": 3,
      "end_week": 4,
      "unlocks_count": 1
    },
    {
      "order": 4,
      "skill": "Docker",
      "prerequisites": ["Linux"],
      "estimated_hours": 10,
      "start_week": 4,
      "end_week": 5,
      "unlocks_count": 1
    }
  ]
}
```

---

## 6. TypeScript / JSDoc Response Shapes

```ts
export interface StudentProfile {
  skills: string[];
}

export interface RecommendationItem {
  opportunity_id: number | string;
  title: string;
  type: string;
  match_score: number; // 0..100 (int or 1-decimal float)
  matched_skills: string[];
  missing_skills: string[];
  explanation: string;
  deadline: string; // "YYYY-MM-DD" or ""
}

export interface RecommendationResponse {
  student_profile: StudentProfile;
  recommendations: RecommendationItem[];
}

export interface ApiErrorResponse {
  detail: {
    code: string;
    message: string;
    field: string | null;
  };
}
```

---

## 7. Known Behaviours

- **Top-K cap:** `POST /recommendations` returns at most `10` items by default (`TOP_K_RECOMMENDATIONS=10`).
- **Deterministic sort order:** Always sorted by `match_score` descending, then `opportunity_id` ascending.
- **Deadlines:** Always a string (`"YYYY-MM-DD"`), or `""` (empty string) when unknown — never `null`.
- **Empty arrays:** `skills`, `matched_skills`, `missing_skills`, and `recommendations` are always arrays (never `null`), possibly `[]`.
- **`X-AI-Mode` header:**
  - `mock` — `AI_ENGINE_MODE=mock` (hardcoded Phase 1 sample items).
  - `real` — `ai_engine` executed and returned normalised AI recommendations.
  - `fallback` — `ai_engine` unavailable, errored, or timed out; deterministic local rule/text matching over `data/opportunities.csv` was used.

---

## 8. 5-Step Manual Integration Checklist

1. Start backend (`python -m uvicorn backend.main:app --reload`) and verify `GET /health` shows `"status": "ok"` and `"count": 26`.
2. Start frontend (`npm run dev` on `http://localhost:5173`) and confirm `GET /opportunities` renders opportunity cards with zero CORS errors.
3. Upload a text-based `.pdf` resume in the frontend and verify `student_profile.skills`, `recommendations`, and `X-AI-Mode` render cleanly.
4. Upload a `.txt` file and verify the UI displays `detail.message` (`NOT_PDF`) gracefully without crashing.
5. Submit a manual profile (`POST /profiles/recommendations`) and verify skill-gap (`POST /insights/skill-gap`) and career-path (`POST /insights/career-path`) views populate.

---

## 9. Troubleshooting Table

| Symptom | Likely Cause | Fix |
|---|---|---|
| CORS error in browser console | Frontend origin not in `CORS_ORIGINS` | Run Vite on `http://localhost:5173` or add origin to `CORS_ORIGINS` in `.env` |
| `422 NO_FILE` on `POST /recommendations` | Wrong `FormData` field name | Use `formData.append("resume", file)` (exact name `resume`) |
| `415 NOT_PDF` on valid PDF | `Content-Type` header manually forced | Remove manual `Content-Type` header in `fetch()` |
| Empty `recommendations` or `count: 0` | `data/opportunities.csv` missing | Check `/health` `dataset.count`; run `python -m backend.tools.seed_data` |
| `422 NO_TEXT_IN_PDF` | Scanned image-only PDF uploaded | Upload a text-based PDF |

---

## 10. Features You Can Build Against Today

- Resume PDF upload & recommendation results screen (`POST /recommendations`)
- Opportunity explorer with type, skill, search, branch, year, CGPA, and active-deadline filters (`GET /opportunities`, `GET /opportunities/{id}`)
- Manual student profile form & instant recommendations (`POST /profiles`, `POST /profiles/recommendations`)
- Skill-gap & unlocked-opportunities widget (`POST /insights/skill-gap`)
- Interactive weekly career-path roadmap (`POST /insights/career-path`)
- Live backend/AI status indicator (`GET /health` + `X-AI-Mode` response header)
