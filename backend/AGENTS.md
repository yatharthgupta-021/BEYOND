# OpportunityHub Backend — Standing Rules (AGENTS.md)

- **backend/ only.** Never touch `frontend/`, `ai_engine/`, or `data/` schema without asking.
- **Never rename a field in `schemas.py`.** If a change is genuinely needed, stop and ask the backend owner.
- **Never import `ai_engine` at module top level.** Use the lazy capability probe in `dependencies.py` and lazy imports inside service methods.
- **Every new route:** `response_model` set, typed return, described in Swagger.
- **No paid API, no API keys, no network calls at runtime.** Everything must run offline locally.
- **Any magic number goes into `config.py` immediately.**
- **Run `pytest -q backend/tests` before declaring any phase done.**
- **Keep `main.py` under 150 lines;** business logic lives in `services/`.
- **Append one dated line to `backend/CHANGELOG.md` at the end of each phase.**
