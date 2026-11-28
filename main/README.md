# PraanVayu (प्राणवायु)
### GenAI-Powered Urban Air Quality Assistant for Indian Cities

PraanVayu is an intelligent air quality assistant designed to help families and urban communities navigate severe winter smog and chronic urban air pollution. It combines deterministic environmental data with Google Gemini to generate highly personalized daily protection plans and grounded follow-up advice.

---

## 1. Core Principle: Separate Facts from Reasoning

To eliminate dangerous medical and environmental hallucinations, PraanVayu strictly separates deterministic computation from generative reasoning:

1. **APIs and Deterministic Code Supply All Numbers**:
   - Live air quality (PM2.5, PM10, NO2, SO2, CO, O3) and 48-hour hourly forecasts from Open-Meteo.
   - Live meteorological data (temperature, humidity, wind speed, planetary boundary layer mixing height) from Open-Meteo Weather API.
   - Indian CPCB National Air Quality Index (NAQI) sub-indices and categories computed via official linear interpolation breakpoints (`/data/cpcb_breakpoints.json`).
   - Personal and household risk assessment evaluated deterministically (`backend/services/risk_engine.py`).
   - Inhaled particulate dose and scenario exposure reductions calculated with empirical inhalation dosimetry formulas (`backend/services/impact_estimator.py`).
   - Non-negotiable safety guardrails loaded directly from `/data/guardrails.json`.

2. **Grounded GenAI (Google Gemini)**:
   - Personalizes, structures, and humanizes the plan for the household's unique demographics (e.g. infants, asthmatic elders, pregnant mothers).
   - Generates empathetic, actionable daily window timelines and sustainable swaps.
   - Grounded **strictly** in the deterministic numbers passed in the context block; prohibited from inventing values, percentages, or medical diagnoses.

---

## 2. Project Architecture & Folder Layout

```
praanvayu/
├── backend/
│   ├── api/                  # FastAPI routers
│   │   ├── aqi_routes.py     # /api/aqi
│   │   ├── city_routes.py    # /api/cities
│   │   ├── member_rules_routes.py # /api/member-rules
│   │   ├── plan_routes.py    # /api/plan, /api/chat, /api/community-advisory
│   │   ├── profile_routes.py # /api/profile
│   │   └── risk_routes.py    # /api/risk, /api/whatif
│   ├── models/               # Strongly-typed Pydantic schemas
│   │   ├── aqi.py            # AQI response, pollutant breakdown, weather
│   │   ├── plan.py           # Personalized plan, chat, community advisory
│   │   ├── profile.py        # Household profile and member definitions
│   │   ├── risk_impact.py    # Risk assessment and inhaled dose models
│   │   └── static_data.py    # Cities, breakpoints, guardrails, impact table
│   └── services/             # Core domain services
│       ├── aqi_service.py    # CPCB AQI calculation, SQLite cache & stale fallback
│       ├── impact_estimator.py # Inhaled dose comparison & impact table loader
│       ├── llm_service.py    # Official google-genai orchestrator
│       ├── risk_engine.py    # Deterministic household & member risk engine
│       └── validator.py      # Schema, grounding & guardrail validator + fallback
├── data/                     # Static, version-controlled reference datasets
│   ├── cities.json           # 16 major Indian cities with coordinates
│   ├── cpcb_breakpoints.json # Official CPCB NAQI breakpoints
│   ├── guardrails.json       # Non-negotiable activity rules per risk tier
│   ├── impact_table.json     # Evidence-based intervention reduction ranges
│   ├── member_rules.json     # Canonical age bands & condition validation rules
│   └── prompts/              # System, plan, and chat prompt templates
├── frontend/                 # Dark neumorphic frontend (framework-free, no build step)
│   ├── index.html            # Landing page (hero, live stats, bento, comparison, FAQ)
│   ├── dashboard.html        # Dashboard (centered input panel, plan results bento, chatbot)
│   ├── DESIGN.md             # Extracted design tokens & reference analysis
│   ├── css/
│   │   ├── tokens.css        # CSS variables (colors, neumorphic shadows, radii, typography)
│   │   ├── base.css          # CSS reset, Google Fonts (Onest, Instrument Serif), utilities
│   │   ├── components.css    # Cards, buttons, inset inputs, chips, segmented controls, badges
│   │   ├── landing.css       # Landing page sections, nav, marquee, parallax, accordions
│   │   └── dashboard.css     # Centered input panel, results bento grid, morphing chatbot
│   ├── js/
│   │   ├── api.js            # Modular async API client (/api/*)
│   │   ├── icons.js          # Lucide-style thin-stroke SVG icon library
│   │   ├── motion.js         # Scroll reveals, count-up animation, parallax, FAQ accordion
│   │   ├── members.js        # Canonical age bands, dynamic condition chips, validation
│   │   ├── dashboard.js      # Dashboard controller, live AQI readout, what-if, advisory
│   │   └── chat.js           # Expandable floating chatbot controller & message stream
│   └── assets/
│       └── images/           # Atmospheric dusk skylines & CTA landscapes (hero-dusk, cta-dusk)
├── main/                     # Application entry point & orchestration
│   ├── config.py             # Settings loader from .env
│   ├── docs/PLAN.md          # Multi-step architecture and execution roadmap
│   ├── main.py               # FastAPI entry point, middleware & static mount
│   └── scripts/              # Execution and testing automation scripts
│       ├── run_dev.bat       # Windows dev server launcher
│       ├── run_dev.sh        # Unix/Linux dev server launcher
│       ├── test.bat          # Windows pytest test runner
│       └── test.sh           # Unix/Linux pytest test runner
├── storage/                  # SQLite persistence layer
│   ├── database.py           # SQLite connection & schema initializer
│   ├── aqi_cache_repo.py     # 30-min AQI caching & stale fallback repository
│   ├── chat_repo.py          # Multi-turn conversation persistence
│   ├── profile_repo.py       # Privacy-preserving profile repository
│   └── db/                   # Local SQLite storage directory (.gitignored)
├── tests/                    # Comprehensive pytest test suite
├── .env.example              # Environment variables template
├── .gitignore                # Git exclusions (venv, .env, *.db, pycache)
├── pytest.ini                # Pytest configuration
├── requirements.txt          # Pinned Python dependencies
└── README.md                 # Root pointer
```

---

## 3. Environment Variables

Create a `.env` file in the project root based on `.env.example`:

| Variable | Description | Default |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | Google Gemini API key from Google AI Studio | `""` (runs deterministic fallback if omitted) |
| `GEMINI_MODEL` | Fast Gemini model name | `gemini-2.5-flash` |
| `HOST` | Local server bind address | `127.0.0.1` |
| `PORT` | Local server port | `8000` |
| `ENVIRONMENT` | Runtime environment mode | `development` |
| `LOG_LEVEL` | Logging level (`INFO`, `DEBUG`, `WARNING`) | `INFO` |
| `DATABASE_PATH` | Path to SQLite database | `storage/db/praanvayu.db` |

---

## 4. Setup and Installation

### Prerequisites
- Python 3.11+
- Git

### Step-by-Step Setup
1. **Clone the repository**:
   ```bash
   git clone https://github.com/Venu277/PraanVayu.git
   cd PraanVayu
   ```

2. **Create and activate a virtual environment**:
   - **Linux / macOS**:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   - **Windows**:
     ```powershell
     py -3.11 -m venv venv
     .\venv\Scripts\activate
     ```

3. **Install pinned dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # Add your GEMINI_API_KEY into .env (optional; fallback plan works offline)
   ```

---

## 5. Running the Application

### Development Server
Run the automated dev script from the project root:
- **Windows**:
  ```cmd
  main\scripts\run_dev.bat
  ```
- **Linux / macOS**:
  ```bash
  chmod +x main/scripts/run_dev.sh
  ./main/scripts/run_dev.sh
  ```
- **Direct Command**:
  ```bash
  uvicorn main.main:app --host 127.0.0.1 --port 8000 --reload
  ```

Once running:
- Open your browser at **`http://127.0.0.1:8000`** to access the web UI.
- Interactive Swagger API docs are available at **`http://127.0.0.1:8000/docs`**.

---

## 6. Running Tests

Run the complete automated test suite (unit tests, integration tests, mock tests):
- **Windows**:
  ```cmd
  main\scripts\test.bat
  ```
- **Linux / macOS**:
  ```bash
  chmod +x main/scripts/test.sh
  ./main/scripts/test.sh
  ```
- **Direct Command**:
  ```bash
  pytest tests -v
  ```

---

## 7. API Endpoints Overview

| Method | Endpoint | Description | Input / Parameters | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Service health status | None | `{"status": "ok", "service": "PraanVayu"}` |
| `GET` | `/api/cities` | List of 16 supported Indian cities | None | `List[CityItem]` |
| `GET` | `/api/member-rules` | Canonical age bands & allowed conditions matrix | None | `MemberRulesData` |
| `POST` | `/api/profile` | Create or update household profile | `ProfileCreate` body | `Profile` (with UUID and timestamps) |
| `GET` | `/api/profile/{id}` | Retrieve profile by ID | Path `id` | `Profile` |
| `GET` | `/api/aqi` | Live CPCB AQI, forecast & clean windows | Query: `lat`, `lon`, `city`, `refresh` | `AqiResponse` (with `is_stale` flag) |
| `POST` | `/api/risk` | Deterministic personal & household risk | `RiskRequest` | `RiskResponse` (with Guardrails) |
| `POST` | `/api/whatif` | Inhaled dose comparison between scenarios | `WhatIfRequest` | `WhatIfResponse` (doses, ratio, % reduction) |
| `POST` | `/api/plan` | Personalized daily protection plan JSON | `PlanRequest` | `PersonalizedPlan` |
| `POST` | `/api/chat` | Grounded multi-turn conversational follow-up | `ChatRequest` (`profile_id`, `message`) | `ChatResponse` |
| `POST` | `/api/community-advisory`| 1-page advisory for societies and RWAs | `CommunityAdvisoryRequest` | `CommunityAdvisoryResponse` |

---

## 8. Household Demographics & Member Validation Rules

To prevent impossible medical and demographic combinations (e.g. pregnancy in infants or elders, occupational exposure for children), PraanVayu enforces a single source of truth defined in `/data/member_rules.json` and exposed via `GET /api/member-rules`.

### Canonical Age Bands & Condition Matrix

| Age Band ID | Label | Age Range | Allowed Conditions | Sub-fields |
| :--- | :--- | :--- | :--- | :--- |
| `child` | Child | 0 – 12 years | Asthma (`asthma`), Heart condition (`heart_condition`) | `under_5` (boolean, "Younger than 5 years") |
| `teen` | Teen | 13 – 18 years | Asthma (`asthma`), Heart condition (`heart_condition`) | None |
| `adult` | Adult | 19 – 64 years | Asthma (`asthma`), COPD (`copd`), Heart condition (`heart_condition`), Pregnancy (`pregnancy`), Outdoor worker (`outdoor_worker`) | None |
| `elder` | Elder | 65+ years | Asthma (`asthma`), COPD (`copd`), Heart condition (`heart_condition`), Outdoor worker (`outdoor_worker`) | None |

### Key Validation & Sensitivity Rules
1. **Pregnancy Constraint**: Pregnancy is allowed **strictly** for adult members (19–64 yrs).
2. **Pediatric & Teen Protection**: COPD and Outdoor worker are **forbidden** for children (0–12 yrs) and teens (13–18 yrs).
3. **Under-5 Sensitivity**: The `under_5` boolean flag is valid **only** for `child` members. The risk engine assigns +1 vulnerability level for children under 5.
4. **Deterministic Sensitivity Logic**:
   - Healthy children (0–12 yrs) and teens (13–18 yrs) have a baseline vulnerability score of 0. They are treated as sensitive **only** through documented vulnerabilities (`under_5` flag or diagnosed asthma/heart conditions).
   - Elders (65+) receive a baseline +1 age vulnerability.
   - Medical conditions (`asthma`, `copd`, `heart_condition`, `pregnancy`) each add +1 vulnerability (total medical/age vulnerability is capped at +2).
   - High exposure (`outdoor_worker` / long commute) adds +1 vulnerability.
5. **Household Limits & Identity**:
   - Households must have between 1 and 12 members.
   - Display labels are auto-generated from the band and order (`Adult 1`, `Child 1`, `Elder 1`).
   - Members may have an optional cosmetic `nickname` (max 20 characters), which never overrides demographic logic.
6. **Frontend Dynamic Reactivity**:
   - Changing a member's age band in the UI immediately unchecks and strips any disallowed conditions and resets `under_5` if transitioning away from `child`.
   - The UI disables removing the last remaining member to enforce the minimum household size.
7. **Legacy Migration**:
   - Profiles stored with legacy band names (`under_12`, `12_to_18`, `18_to_65`, `over_65`) are automatically migrated upon read, dropping any conflicting conditions.

---

## 9. Assumptions Made
1. **CPCB NAQI Standard**: Indian National Air Quality Index calculation requires linear interpolation across pollutant concentrations. PM2.5 and PM10 are the primary drivers of ambient smog; other pollutants (NO2, SO2, CO in mg/m³, O3) are converted to standard units when computing sub-indices.
2. **Inversion Approximation**: Thermal inversion intensity is inferred from planetary boundary layer height (<250m indicates intense nocturnal/winter trapping) combined with surface wind speed (<5 km/h).
3. **Privacy by Design**: Geographic coordinates are automatically rounded to 2 decimal places (~1.1 km precision) to protect home privacy. No personal identifying names are required.
4. **Offline Resiliency**: If external APIs or the Gemini API are unreachable, the system automatically returns stale sensor cache and deterministic fallback plans without breaking.

---

## 10. Frontend Architecture (Phase 2)

PraanVayu ships a clean, dark neumorphic design inspired by atmospheric dusk landscapes and the [Nouva](https://nouva-template.framer.website/) aesthetic, built entirely with vanilla HTML5, CSS3 custom properties, and modern modular ES6 JavaScript without any bundler or build step.

### Key Capabilities
1. **Landing Page (`/`)**:
   - Floating sticky navigation with neumorphic backdrop blur on scroll.
   - Atmospheric hero with two-tone typography, serif italic emphasis, and slow parallax dusk city skyline.
   - Live CPCB NAQI stats strip for Delhi NCR, Mumbai, and Bengaluru with real count-up animations.
   - 3-step "How it works" bento cards featuring pure CSS mini-UIs.
   - 6-card features bento grid with mixed column spans.
   - Side-by-side "Grounded, not guessed" comparison block against generic AQI apps.
   - Dual-row auto-scrolling "Ask anything" question marquee (pauses on hover).
   - Interactive FAQ accordion and medical disclaimer footer.
2. **Dashboard (`/dashboard`)**:
   - Centered raised neumorphic panel (`max-width: 780px`) with inset inputs.
   - Searchable city dropdown with instant live AQI readout and cleanest upcoming window hint.
   - Dynamic household member management: canonical bands (`child`, `teen`, `adult`, `elder`), dynamic condition chips, infant under-5 toggle, auto-numbering display labels, optional cosmetic nicknames, and 1–12 household member limits.
   - Segmented lifestyle toggles (home type, cooking fuel, commute mode, distance, HEPA purifier, N95 masks, WFH, language).
   - Staged progress bar loader ("Reading live air data" → "Checking household risk" → "Writing plan").
3. **Plan Results Bento Grid**:
   - Smooth-scrolled into view below the panel.
   - Live AQI Hero card with CPCB category badge, pollutants, and cleanest window.
   - Household & member vulnerability assessment with individual member safety badges.
   - Hour-by-hour diurnal protection timeline.
   - Evidence-based indoor interventions with cost, confidence, and quantitative impact ranges.
   - Low-effort sustainable habit swaps.
   - Interactive What-If Inhaled Dose Comparison simulator with dual visual meter.
   - 1-page Society & RWA Advisory notice generator with instant clipboard copy.
   - Clinical emergency warning signs and official medical disclaimer.
4. **Expandable Chatbot**:
   - 56px circular floating action button in the bottom-right corner.
   - Smooth morph/scale transition into a 380x560px desktop panel (full-height sheet on mobile).
   - Grounded conversational Q&A via `/api/chat` with typing indicator and disclaimer.
   - Keyboard accessible with focus trapping (auto-focus on open, returns to button on close) and Esc key collapse.
5. **Accessibility & Reduced Motion**:
   - Strict dark mode with WCAG AAA contrast (18.5:1 text-to-canvas).
   - Focus ring outline on interactive elements (`:focus-visible`).
   - Full support for `prefers-reduced-motion` (disables parallax, count-up numbers, and marquee animations).

---

## 11. Known Limitations & Next Steps
1. **Multi-lingual Translation**: While Hindi option is present in the schema, full multi-lingual UI strings (Bengali, Tamil, Telugu, Marathi) can be expanded in subsequent localization passes.
2. **Native Geolocation**: Add browser `navigator.geolocation` one-click "Detect my city" button.
3. **PDF Export**: Print-optimized stylesheet for 1-page society RWA notice printouts.
