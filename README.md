# API Support Troubleshooting Assistant

A lightweight internal tool prototype for **standardizing API support triage, troubleshooting, and escalation** — built for support teams who handle onboarding, debugging, documentation, and escalations daily.

## Why this exists

Support teams often face:

- Repeated client integration questions
- Inconsistent triage and escalation decisions
- Scattered documentation across GitHub tutorials, API refs, and internal runbooks

This assistant uses **rules-based classification** (not ML) to turn ticket intake into structured output: likely causes, steps, doc links, escalation guidance, checklists, and response templates.

## Architecture

| Layer | Stack |
|-------|--------|
| Backend | FastAPI + rules engine |
| Data | JSON mappings (`error_mappings.json`, `issue_rules.json`) |
| Frontend | React (Vite) dashboard |

**No** agents, complex ML, or production infra — intentionally lightweight and intern-friendly.

## Quick start

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

API: http://127.0.0.1:8001  
Docs: http://127.0.0.1:8001/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173

## Demo flow

1. Enter **401** + **REST** + **auth: invalid_key** + **Python**
2. Click **Run triage**
3. Review causes, steps, docs, escalation, checklist, and copy the response template

## Extending

- Add error codes in `backend/data/error_mappings.json`
- Add API types, socket/auth playbooks in `backend/data/issue_rules.json`
- Swap `docs.example.com` URLs for your team's real documentation
- Optional later: searchable internal KB endpoint

## Pitch framing (for interviews)

> One thing I noticed from API support ecosystems is how important **standardized onboarding and troubleshooting documentation** is. I built a lightweight internal troubleshooting assistant that helps **standardize issue triage and escalation workflows** for common API integration problems — aligned with how support teams already work: onboarding, debugging, docs, GitHub references, and escalations.

## API

`POST /api/triage`

```json
{
  "error_code": "401",
  "api_type": "rest",
  "auth_issue": "invalid_key",
  "client_language": "python",
  "request_payload": "{\"order_id\": \"...\"}",
  "logs_snippet": "HTTP 401 Unauthorized"
}
```

Returns: `classification`, `likely_causes`, `troubleshooting_steps`, `documentation`, `escalation`, `response_template`, `checklist`.
