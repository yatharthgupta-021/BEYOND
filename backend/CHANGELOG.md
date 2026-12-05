# OpportunityHub Backend Changelog

- 2026-12-05: Phase 1 — Built base FastAPI backend with frozen contract schemas, MockMatcher, PDF validation/extraction, CSV repository, structured JSON logging, Swagger docs, and pytest suite.
- 2026-12-05: Phase 2 — Implemented RealMatcher, LocalMatcher, FallbackMatcher, _normalise() adapter, lazy ai_engine PDF/skill hooks, CORS expose_headers, Python 3.11+ dependency bounds, and Phase 2 test suite.
- 2026-12-05: Phase 3 — Seeded 26 synthetic opportunities via seed_data.py, added explainable scoring, eligibility filtering (branch/year/CGPA/deadline), manual student profiles (/profiles), skill-gap analysis (/insights/skill-gap), and career-path optimizer (/insights/career-path).
- 2026-12-05: Phase 4 — Added backend/INTEGRATION.md with complete frontend-backend contract, fetch/error snippets, JSON examples for all endpoints, TypeScript shapes, CORS rules, checklist, and troubleshooting table.
- 2026-12-05: Phase 5 — Integrated BEYOND Advanced AI Engine 2.1 (`analyze_student_from_text` / `analyze_student`), preserved backward-compatible `RecommendationResponse` with `advanced_analysis` and `engine_mode`, added structured opportunity mapper, enforced strict `AI_ENGINE_MODE=real` error reporting, and exposed `/advanced/*` endpoints (analyze, simulate-skills, compare, roadmap, resume-advice) with full integration tests.
