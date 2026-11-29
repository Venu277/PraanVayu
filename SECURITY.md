# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

We take the security of PraanVayu and our users' privacy very seriously. If you discover a security vulnerability, please do NOT create a public issue on GitHub. Instead, please follow this process:

1. **Email:** Report findings privately to `security@praanvayu.internal` or open a private advisory on GitHub.
2. **Details:** Include a detailed description of the vulnerability, reproduction steps, affected endpoints or components, and any potential exploit scenarios.
3. **Response SLA:** The development team will acknowledge receipt of the report within 24 hours and provide a remediation timeline within 72 hours.
4. **Responsible Disclosure:** We kindly request that you give us adequate time to investigate and address the vulnerability before public disclosure.

## Security Controls in PraanVayu

- **Strict Environment Isolation:** API keys and sensitive credentials (`GEMINI_API_KEY`) are managed strictly through environment variables and never logged or serialized to the client.
- **Input Validation & Sanitization:** All incoming requests are strictly parsed and sanitized using Pydantic v2 schemas with bounds checks (e.g., latitude [-90, 90], longitude [-180, 180]).
- **Deterministic Medical Guardrails:** Generative LLM responses are strictly validated against predetermined safety guardrails to prevent harmful health advice or hallucinations.
- **Zero-Storage Privacy by Default:** Household profiles can be created anonymously without requiring PII (Personally Identifiable Information), email addresses, or phone numbers.
