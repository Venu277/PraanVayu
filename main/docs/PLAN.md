# PraanVayu - Development and Execution Plan

## 1. Overview
PraanVayu is a GenAI-powered Urban Air Quality Assistant designed to help families and communities navigate severe winter smog and urban air pollution.
Core Principle: **SEPARATE FACTS FROM REASONING**.
- APIs and deterministic code supply the numbers (CPCB AQI, pollutant breakdown, weather inversion hints, deterministic risk levels, guardrails, and action impact doses).
- The LLM (Gemini via the official `google-genai` SDK) performs personalization, empathetic explanation, daily planning, and conversational reasoning grounded **strictly** in those deterministic facts.

---

## 2. Directory Structure
```
/backend
  /api          # FastAPI router endpoints (health, cities, aqi, risk, plan, chat, whatif, community)
  /models       # Pydantic domain schemas (profile, aqi, risk, impact, llm schemas)
  /services     # Core domain services (aqi_service, risk_engine, impact_estimator, llm_service, validator)
/frontend       # Clean, framework-free basic UI (index.html, styles.css, app.js, api.js)
/data           # Static data (cities.json, cpcb_breakpoints.json, guardrails.json, impact_table.json, /prompts/)
/storage        # Persistence: SQLite database setup, schema migrations, repositories (profiles, chat, aqi cache)
  /db           # Gitignored directory containing SQLite databases
/main           # Main app entrypoint, config/settings loader, run scripts, docs, README
  /docs         # PLAN.md
  /scripts      # run_dev.sh, run_dev.bat, test.sh
```

---

## 3. Step-by-Step Execution Plan

### Step 1: Project Scaffold
- Initialize folder layout: `/backend`, `/frontend`, `/data`, `/storage`, `/main`.
- Create `.gitignore`, `.env.example`, `.env`.
- Create Python virtual environment (`venv`) using Python 3.11.
- Pin dependencies in `requirements.txt` (FastAPI, uvicorn, pydantic, httpx, google-genai, pytest, pytest-asyncio, python-dotenv).
- Create settings loader `main/config.py`.
- Create entry point `main/main.py` with `/api/health` and static frontend mounting.
- Add run scripts (`main/scripts/run_dev.sh`, `run_dev.bat`, `test.sh`).
- Add root `README.md` pointing to `main/README.md`.
- **Verification**: Run FastAPI with uvicorn and verify `/api/health` returns status OK.
- Commit & push to git remote `main`.

### Step 2: Static Data Files & Models
- Populate `/data/cities.json` with major Indian cities and accurate coordinates.
- Populate `/data/cpcb_breakpoints.json` with official CPCB National Air Quality Index (NAQI) breakpoints for PM2.5 and PM10.
- Populate `/data/guardrails.json` with deterministic health and safety guardrails per risk tier.
- Populate `/data/impact_table.json` with intervention mechanisms, confidence levels, cost, effort, and effectiveness ranges.
- Write prompt templates in `/data/prompts/` (`system_prompt.txt`, `plan_prompt.txt`, `chat_prompt.txt`).
- Define Pydantic models for data validation.
- **Verification**: Run validation tests ensuring all JSON data files parse cleanly and match schemas.
- Commit & push to git remote `main`.

### Step 3: Storage Layer & Repositories
- Implement SQLite database connection and initialization in `storage/database.py`.
- Implement repositories:
  - `ProfileRepository` for household profile storage (privacy-focused, rounded lat/lon, no personal names required).
  - `ChatRepository` for conversation turns and contextual retrieval.
  - `AqiCacheRepository` for caching API payloads with timestamps.
- **Verification**: Run CRUD unit tests verifying profile creation, message append/read, and cache expiration logic.
- Commit & push to git remote `main`.

### Step 4: AQI Service & Endpoints
- Implement `backend/services/aqi_service.py`:
  - Fetch air quality parameters (PM2.5, PM10, NO2, SO2, CO, O3) and 48-hour hourly forecasts from Open-Meteo Air Quality API.
  - Fetch weather (temperature, humidity, wind speed, boundary layer height) from Open-Meteo Weather API.
  - Calculate CPCB sub-indices and overall AQI category (Good, Satisfactory, Moderate, Poor, Very Poor, Severe).
  - Implement SQLite 30-minute caching and stale fallback with age indicator in minutes.
  - Detect cleanest upcoming windows in the next 24-48 hours.
- Expose `GET /api/aqi` and `GET /api/cities`.
- **Verification**: Test with live API call for Delhi, verify cache hit, verify stale fallback.
- Commit & push to git remote `main`.

### Step 5: Risk Engine & Impact Estimator
- Implement `backend/services/risk_engine.py`:
  - Deterministic evaluation from AQI category + household profile vulnerability flags.
  - Calculate personal risk per member + overall household risk.
  - Map risk levels to hard guardrails.
- Implement `backend/services/impact_estimator.py`:
  - Inhaled dose calculator: `dose = PM2.5 × breathing_rate × hours`.
  - Scenario comparison function (`/api/whatif`) returning comparative exposure ratios.
- Expose `POST /api/risk` and `POST /api/whatif`.
- **Verification**: Unit tests covering risk matrices, dose calculations, and scenario comparisons.
- Commit & push to git remote `main`.

### Step 6: LLM Orchestrator & Safety Validator
- Implement `backend/services/llm_service.py`:
  - Use official `google-genai` SDK.
  - Read `GEMINI_API_KEY` and configurable `GEMINI_MODEL`.
  - Build structured grounded context (facts, guardrails, impact data).
  - Enforce structured output via Pydantic response schema.
- Implement `backend/services/validator.py`:
  - Enforce guardrail compliance, check numeric grounding against context, attach medical disclaimers.
  - Fallback generator for schema or guardrail validation failures.
- Expose `POST /api/plan`, `POST /api/chat`, `POST /api/community-advisory`.
- **Verification**: Real end-to-end Gemini call for sample household (child + asthmatic elder in Delhi).
- Commit & push to git remote `main`.

### Step 7: Simple Basic UI
- Build in `/frontend`: `index.html`, `styles.css`, `app.js`, `api.js`.
- City dropdown, dynamic household member management, home and lifestyle options.
- Results view: AQI status, stale indicator, risk level, personalized day plan, actions, swaps, warnings, disclaimers.
- Grounded chat box for follow-up questions.
- **Verification**: Launch browser test, exercise complete flow, verify UI-API interaction.
- Commit & push to git remote `main`.

### Step 8: Hardening, Documentation & Verification
- Request logging middleware, global exception handlers, CORS configuration.
- Comprehensive test suite with mocks and integration tests.
- Complete documentation in `/main/README.md`.
- **Verification**: Run complete test suite and verify clean startup instructions.
- Commit & push final changes.

### Step 9: Canonical Household Demographics & Dynamic Member Rules
- Implement `/data/member_rules.json` as single source of truth for canonical age bands (`child`, `teen`, `adult`, `elder`).
- Restrict conditions: pregnancy only for `adult`; COPD and outdoor worker forbidden for `child` and `teen`; `under_5` flag valid only for `child`.
- Expose `GET /api/member-rules` endpoint for frontend dynamic consumption.
- Update Pydantic member schemas with custom validators returning HTTP 422 with clear messages on invalid demographic/condition pairings.
- Household limits: 1 to 12 members enforced; auto-generated numbering labels (`Adult 1`, `Child 1`) with optional cosmetic nickname.
- Update deterministic risk engine: child under-5 (+1), elder (+1), medical conditions (+1, capped at +2), high exposure (+1).
- Inhaled dose calculator updated for teen ventilation rates.
- Profile repository migration for legacy age band records.
- Frontend overhaul: dynamic condition checkboxes rendering from API, automatic condition stripping on age band switch, delete button locked on last member, and client-side validation hints.
- **Verification**: Run comprehensive test suite (all 57 tests passing), verify 422 HTTP responses via curl, and conduct interactive browser walkthrough.
- Commit & push final changes.
