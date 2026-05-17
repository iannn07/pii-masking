# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Project Overview

This is a **Presidio PII Masking POC** — a research project for Inforsys demonstrating reversible PII masking before sending ERP query results to an external LLM (OpenAI). The core constraint: **OpenAI must never see real PII — only labeled tokens.**

Compliance baseline: **GDPR** (stricter than Indonesia's UU PDP, satisfying both).

---

## Architecture

```
Next.js 16 (pii-masking-fe/: 3000)
    └── src/app/api/chat/route.ts  ← proxies to FastAPI (route.ts, not proxy.ts)
            │
            ▼
Python FastAPI (backend: 8000)
    ├── POST /chat
    │   ├── text2sql.py       → OpenAI gpt-4o-mini → SQL
    │   ├── database.py       → Supabase query execution
    │   ├── masking.py        → Presidio analysis + labeled token replacement
    │   ├── synthesis.py      → OpenAI gpt-4o-mini → natural language (tokens intact)
    │   └── masking.py        → validate tokens → demask → final answer
    └── recognizers/
        ├── nik_recognizer.py   (NIK: \b[0-9]{16}\b)
        └── npwp_recognizer.py  (\b\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}\b)
            │
            ▼
Supabase Cloud (mock ERP: customers, vendors, invoices, transactions)
```

The **masking pipeline** is the core of this POC:
1. Raw SQL rows from Supabase → Presidio `AnalyzerEngine` (built-in + custom recognizers)
2. Each entity replaced with `[ENTITY_TYPE_INDEX]` token (e.g., `[PERSON_1]`, `[NIK_1]`)
3. In-memory session mapping built: `{ "[PERSON_1]": "Budi Santoso", ... }`
4. Masked text sent to OpenAI for synthesis
5. Token presence validated before demasking
6. Regex replacement restores real values in final response

**The session mapping is never persisted** — it lives only in Python memory for the request lifecycle.

---

## Dev Commands

### Backend (Python FastAPI)

```bash
# Install dependencies
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_lg

# Run dev server
uvicorn main:app --reload --port 8000

# Run masking smoke test (standalone script, no test framework)
python test_masking.py
```

### Frontend (Next.js 16)

```bash
cd frontend
npm install

# Dev server
npm run dev

# Build
npm run build

# Lint
npm run lint
```

### Docker (full stack)

```bash
# Build and start both services
docker-compose up --build

# Start without rebuilding
docker-compose up

# Stop
docker-compose down
```

---

## Environment Variables

**`backend/.env`**
```
OPENAI_API_KEY=...
SUPABASE_URL=...
SUPABASE_ANON_KEY=...
```

**`frontend/.env.local`**
```
FASTAPI_URL=http://localhost:8000
```

---

## Key Implementation Rules

### Next.js 16 — Use `route.ts`, NOT `middleware.ts`
Next.js 16 changed middleware conventions. API proxying to FastAPI must be done via `frontend/app/api/chat/route.ts` (route handler pattern). Do **not** create `middleware.ts` for this.

### Token Format
Labeled tokens follow the format `[ENTITY_TYPE_INDEX]` — e.g., `[PERSON_1]`, `[EMAIL_2]`, `[NIK_1]`. Index increments per entity type across the full row set.

### Masking is Labeled Tokens (not Presidio EncryptOperator)
Presidio's `EncryptOperator` produces opaque strings that LLMs tend to drop or truncate. This POC uses readable labeled tokens intentionally for reliability and debuggability. The production upgrade path is `EncryptOperator` + stricter output parsing.

### Validation Step is Mandatory
Before calling `demask()`, always call `validate_tokens(synthesis_output, mapping)`. If any token is missing from the LLM output, return the response with a warning flag — never silently produce output with unresolved placeholders.

### OpenAI Model
Use `gpt-4o-mini` for both Text2SQL and synthesis. Text2SQL system prompt must include the full 4-table schema and a `SELECT only` constraint (no DROP/INSERT/UPDATE, limit 50 rows).

### spaCy Model
Presidio requires the `en_core_web_lg` spaCy model. This must be downloaded separately after `pip install` — it is not in `requirements.txt`. The backend Dockerfile handles this explicitly.

---

## Milestone Status

| Milestone | Goal | Status |
|---|---|---|
| M1 | Supabase schema seeded, queryable from Python | Complete |
| M2 | Presidio masking/demasking pipeline isolated and tested | Complete |
| M3 | Full backend pipeline: curl → real values returned | Complete |
| M4 | Docker Compose demo running in browser | Complete |

M1 and M2 have no dependencies on each other and can be built in parallel.

---

## Supabase Schema Summary

Four tables containing synthetic PII (for masking demonstration):
- `customers` — PERSON, EMAIL_ADDRESS, PHONE_NUMBER, NIK, LOCATION
- `vendors` — ORG, PERSON, EMAIL_ADDRESS, PHONE_NUMBER, NPWP, LOCATION
- `invoices` — joins customers + vendors, no direct PII
- `transactions` — IBAN_CODE (bank account), free-text description

Seed file: `supabase/seed.sql`

---

## Out of Scope (v1)

- Bahasa Indonesia NER
- Presidio EncryptOperator (production path)
- Authentication / RBAC
- Audit trail / GDPR logging
- Real Inforsys ERP data
- Local LLM for Text2SQL
