# PraanVayu: Urban Air Quality Assistant

PraanVayu is a GenAI-powered Urban Air Quality Assistant that helps families and communities navigate severe winter smog and urban air pollution.

## Core Principle: Separate Facts from Reasoning
- **Deterministic engine**: Open-Meteo Air Quality & Weather APIs, Indian CPCB AQI breakpoints, rule-based personal risk engine, and empirical inhaled dose calculation.
- **Grounded GenAI**: Google Gemini (via official `google-genai` SDK) provides empathetic, personalized, guardrail-compliant recommendations without inventing statistics or numbers.

## Project Structure
- `/backend`: API routes, domain services, risk engine, impact estimator, LLM orchestrator, validation layer, Pydantic schemas.
- `/frontend`: Minimal, clean vanilla HTML/CSS/JS interface.
- `/data`: Static data (cities, CPCB breakpoints, guardrails, impact table, prompt templates).
- `/storage`: SQLite database setup and repository classes.
- `/main`: Application entry point, configuration, execution scripts, documentation.

## Setup & Running
See `/main/scripts/run_dev.sh` or `/main/scripts/run_dev.bat` to run the development server.
