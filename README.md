# PraanVayu (प्राणवायु)
### Grounded GenAI Urban Air Quality Assistant for Indian Cities

[![Live on Vercel](https://img.shields.io/badge/Live_Demo-Vercel-black?style=for-the-badge&logo=vercel)](https://praanvayu.vercel.app)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python)](https://python.org)
[![Gemini](https://img.shields.io/badge/Google_Gemini-2.5_Flash_Lite-8E75B2?style=for-the-badge&logo=googlegemini)](https://ai.google.dev)
[![Tests Passing](https://img.shields.io/badge/Tests-58%20Passed-brightgreen?style=for-the-badge)](tests/)
[![CI Pipeline](https://github.com/Venu277/PraanVayu/actions/workflows/ci.yml/badge.svg)](https://github.com/Venu277/PraanVayu/actions)
[![Security Policy](https://img.shields.io/badge/Security-Policy_Enforced-success?style=for-the-badge&logo=shield)](SECURITY.md)
[![Code Style: Ruff](https://img.shields.io/badge/Code_Style-Ruff-000000?style=for-the-badge&logo=ruff)](https://github.com/astral-sh/ruff)
[![Linting: Flake8](https://img.shields.io/badge/Linting-Flake8-informational?style=for-the-badge)](https://flake8.pycqa.org)
[![Type Safety: Pydantic v2](https://img.shields.io/badge/Type_Safety-Pydantic_v2-e92063?style=for-the-badge&logo=pydantic)](https://docs.pydantic.dev)

> **Live Deployment:** [https://praanvayu.vercel.app](https://praanvayu.vercel.app)  
> **Dashboard:** [https://praanvayu.vercel.app/dashboard](https://praanvayu.vercel.app/dashboard)

---

## 🌟 Overview

**PraanVayu** is an intelligent, privacy-preserving air quality and health protection platform designed specifically for Indian urban centers facing severe seasonal smog, atmospheric temperature inversions, and high particulate pollution (PM2.5 / PM10).

Unlike generic weather apps that only show a raw air quality index (AQI) number, PraanVayu translates environmental measurements into **personalized, hour-by-hour household protection plans** tailored to the physiological vulnerability of each family member (infants, asthmatic elders, pregnant mothers, outdoor workers).

---

## 🧭 Core Architectural Principle: Separate Facts from Reasoning

To eliminate dangerous medical and environmental hallucinations, PraanVayu strictly isolates deterministic environmental computation from generative reasoning:

```
┌────────────────────────────────────────────────────────┐
│             DETERMINISTIC FACTS LAYER                 │
│  • Open-Meteo Air Quality & Weather API (PM2.5, PM10)  │
│  • Official CPCB NAQI Linear Interpolation Formulas    │
│  • Diurnal Boundary Layer / Inversion Modeling         │
│  • Rule-Based Vulnerability Risk Matrix                │
│  • Peer-Reviewed Inhaled Particulate Dosimetry         │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼ Context Block Injection
┌────────────────────────────────────────────────────────┐
│           GENAI REASONING LAYER (Gemini)               │
│  • Structured Personalization via google-genai SDK     │
│  • Diurnal Day Plan (Morning peak, Cleanest window)    │
│  • Actionable Indoor Interventions & Sustainable Swaps │
│  • Grounded Conversational Follow-Up Assistant         │
│  • 100% Guardrail Validated (Zero-Hallucination)      │
└────────────────────────────────────────────────────────┘
```

1. **APIs and Deterministic Code Supply All Numbers**:
   - Live pollutants (PM2.5, PM10, NO2, SO2, CO, O3) and 48-hour hourly forecasts from Open-Meteo.
   - Live meteorological data (temperature, humidity, wind speed, planetary boundary layer height).
   - Indian CPCB National Air Quality Index (NAQI) sub-indices and categories computed via official linear interpolation breakpoints (`data/cpcb_breakpoints.json`).
   - Personal and household risk assessment evaluated deterministically (`backend/services/risk_engine.py`).
   - Inhaled particulate dose and scenario exposure reductions calculated with empirical inhalation dosimetry formulas (`backend/services/impact_estimator.py`).
   - Non-negotiable safety guardrails loaded directly from `data/guardrails.json`.

2. **Grounded GenAI (Google Gemini)**:
   - Personalizes, structures, and humanizes the plan for the household's unique demographics.
   - Generates empathetic, actionable daily window timelines and sustainable swaps.
   - Grounded **strictly** in the deterministic numbers passed in the context block; prohibited from inventing values, percentages, or medical diagnoses.

---

## ✨ Key Features

- **🏛️ Cinematic Dark-Themed Landing Page**:
  - Atmospheric dusk aesthetics inspired by contemporary minimal design systems.
  - Interactive count-up metrics, responsive bento grid showcase, comparison matrix, and accordion FAQs.
  - Designed with zero heavy frameworks (vanilla CSS tokens and vanilla JS).

- **📊 Comprehensive Household Dashboard**:
  - Live AQI readout and diurnal inversion forecast across **16 major Indian metropolitan cities**.
  - Dynamic household member configuration with strict demographic validation rules (`data/member_rules.json`).
  - Home and lifestyle factor inputs (housing structure, cooking fuel, commute mode, distance, air purifier, mask ownership).

- **🛡️ Strict Household Member Rules (Single Source of Truth)**:
  - Canonical age bands: `Child (0-12 yrs)`, `Teen (13-18 yrs)`, `Adult (19-64 yrs)`, `Elder (65+ yrs)`.
  - Condition gating: Pregnancy restricted exclusively to Adults; COPD and Outdoor worker tags blocked for Children/Teens.
  - Dedicated `under_5` vulnerability toggle for children under 5 years old.

- **⏱️ Diurnal Protection Day Plan**:
  - Identifies cleanest upcoming outdoor air windows in the next 24–48 hours based on atmospheric boundary layer height.
  - Generates specific behavioural advice for each time segment (Morning Smog Peak, Midday Window, Evening Inversion, Night).

- **💬 Grounded Conversational AI Assistant**:
  - Expandable circular floating widget morphing into a full chat panel on the dashboard.
  - Chat history and household profile context injected into every turn.
  - Fully grounded in current AQI and safety guardrails — will never give unsafe advice (e.g. will strictly advise keeping a 4-year-old indoors during Very Poor air).

- **🔄 What-If Inhaled Dose Simulator**:
  - Computes baseline daily particulate intake (µg/day) based on ventilation rate and exposure duration.
  - Estimates quantitative dose reduction from interventions (wearing N95 mask, running HEPA purifier, working from home).

- **📢 Community Air Quality Advisory Generator**:
  - Instant one-click generation of 1-page actionable advisories tailored for Apartment Societies, Schools, and Resident Welfare Associations (RWAs).

---

## 🏗️ Tech Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.11, [FastAPI](https://fastapi.tiangolo.com/), [Pydantic v2](https://docs.pydantic.dev/), [Uvicorn](https://www.uvicorn.org/) |
| **GenAI SDK** | Official Google GenAI SDK (`google-genai`), Gemini 2.5 Flash Lite / Gemini 3.1 Flash Lite |
| **Frontend** | Vanilla HTML5, CSS3 Tokens, Vanilla ES Modules, Lucide-style SVG Icons (zero build step) |
| **Data & APIs** | Open-Meteo Air Quality & Weather API, CPCB NAQI Standards, linear interpolation |
| **Database** | SQLite (ephemeral `/tmp/praanvayu.db` on serverless, local disk in development) |
| **Deployment** | [Vercel](https://vercel.com) Serverless Functions + Edge CDN (`vercel.json`) |
| **Testing** | [pytest](https://pytest.org/), `pytest-asyncio`, Starlette TestClient (58 tests) |

---

## 📂 Project Structure

```
PraanVayu/
├── api/
│   └── index.py              # Vercel serverless entry point exporting FastAPI app
├── backend/
│   ├── api/                  # FastAPI REST routes
│   │   ├── aqi_routes.py     # /api/aqi (Open-Meteo + CPCB calculation)
│   │   ├── city_routes.py    # /api/cities (16 Indian metros)
│   │   ├── member_rules_routes.py # /api/member-rules (single source of truth)
│   │   ├── plan_routes.py    # /api/plan, /api/chat, /api/community-advisory
│   │   ├── profile_routes.py # /api/profile (CRUD)
│   │   └── risk_routes.py    # /api/risk, /api/whatif
│   ├── models/               # Strongly-typed Pydantic data schemas
│   │   ├── aqi.py            # AQI responses, pollutant breakdown, weather
│   │   ├── plan.py           # Personalized plan, chat, community advisory
│   │   ├── profile.py        # Household profile & member validation
│   │   ├── risk_impact.py    # Risk assessment and inhaled dose models
│   │   └── static_data.py    # Breakpoints, guardrails, impact actions
│   └── services/             # Core domain logic
│       ├── aqi_service.py    # CPCB AQI calculator & 30-min cache
│       ├── impact_estimator.py # Inhaled dose formulas & intervention impact
│       ├── llm_service.py    # Gemini client with fallback & retry logic
│       ├── risk_engine.py    # Deterministic household & member risk scoring
│       └── validator.py      # Guardrail compliance check & deterministic fallback
├── data/                     # Static verified reference datasets
│   ├── cities.json           # 16 major Indian cities with coordinates
│   ├── cpcb_breakpoints.json # Official CPCB NAQI breakpoints
│   ├── guardrails.json       # Tier-based non-negotiable activity rules
│   ├── impact_table.json     # Evidence-based intervention reduction ranges
│   ├── member_rules.json     # Age categories, conditions, and validation rules
│   └── prompts/              # System, plan, and chat prompt templates
├── frontend/                 # Development frontend source
│   ├── index.html            # Landing page
│   ├── dashboard.html        # Interactive dashboard
│   ├── css/                  # CSS tokens, base, components, landing, dashboard
│   ├── js/                   # api.js, chat.js, dashboard.js, members.js, motion.js
│   └── assets/               # SVG visuals and dusk landscapes
├── public/                   # Production static directory served by Vercel CDN
├── main/
│   ├── config.py             # Settings loader (supports local & Vercel /tmp)
│   └── main.py               # FastAPI application setup, routes & middleware
├── storage/                  # SQLite persistence layer
│   ├── database.py           # Connection manager & table schema init
│   ├── aqi_cache_repo.py     # 30-minute AQI caching repository
│   ├── chat_repo.py          # Conversational turn persistence
│   └── profile_repo.py       # Privacy-preserving household profile storage
├── tests/                    # 58 automated tests
│   ├── test_aqi_service.py
│   ├── test_data_files.py
│   ├── test_frontend_serving.py
│   ├── test_health.py
│   ├── test_llm_service.py
│   ├── test_member_rules.py
│   ├── test_risk_impact.py
│   └── test_storage.py
├── vercel.json               # Vercel deployment configuration
├── requirements.txt          # Pinned dependencies
└── README.md
```

---

## 🚀 Quickstart & Local Setup

### Prerequisites
- **Python 3.11+** installed
- A **Google Gemini API Key** (from [Google AI Studio](https://aistudio.google.com/))

### 1. Clone the Repository
```bash
git clone https://github.com/Venu277/PraanVayu.git
cd PraanVayu
```

### 2. Create Virtual Environment & Install Dependencies
```bash
python -m venv venv

# Windows
.\venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Create a `.env` file in the project root:
```env
# Google Gemini API
GEMINI_API_KEY=your_actual_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash-lite

# Server Configuration
HOST=127.0.0.1
PORT=8000
ENVIRONMENT=development
LOG_LEVEL=INFO
DATABASE_PATH=storage/db/praanvayu.db
```

### 4. Start the Application
```bash
python -m uvicorn main.main:app --host 127.0.0.1 --port 8000 --reload
```

Open your browser:
- **Homepage:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Dashboard:** [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard)
- **Interactive API Docs (Swagger):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🧪 Running Tests & Quality Checks

The test suite covers all calculation engines, API endpoints, schema validations, guardrail enforcements, and database transactions:

```bash
# Run all unit and integration tests
python -m pytest -v

# Run Ruff linter and import checker (zero errors)
python -m ruff check .

# Run Flake8 PEP 8 conformance check (zero violations)
python -m flake8 backend main storage api tests
```

Expected test output:
```text
======================= 58 passed, 1 warning in 5.05s =======================
```

---

## 🌐 Deploying to Vercel

The repository is pre-configured for seamless Vercel deployment using `vercel.json`:

1. Install the Vercel CLI:
   ```bash
   npm install -g vercel
   ```
2. Link your project and add your `GEMINI_API_KEY`:
   ```bash
   vercel link
   vercel env add GEMINI_API_KEY production
   ```
3. Deploy to production:
   ```bash
   vercel --prod
   ```

---

## ⚕️ Medical Disclaimer

> **Important Notice:** PraanVayu provides environmental exposure guidance based on atmospheric data, epidemiological risk indices, and peer-reviewed indoor air quality literature. It **does not** provide medical diagnosis, clinical treatment, or prescription advice. In case of acute respiratory distress, severe asthma exacerbation, persistent chest tightness, or wheezing, seek immediate emergency medical care.

---

## 📄 License

This project is licensed under the MIT License — see the repository for details.
