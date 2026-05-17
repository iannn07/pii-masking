# PII Masking POC

A research demonstration for **Inforsys** showing how to safely pass ERP query results to an external LLM without exposing real PII. The core guarantee: **OpenAI never sees real names, emails, phone numbers, or Indonesian identity numbers — only labeled tokens.**

Compliance baseline: **GDPR** data minimisation (stricter than Indonesia's UU PDP, satisfying both).

---

## What This Does

A user asks a natural language question about ERP data (e.g. *"Show me all customers with overdue invoices"*). Behind the scenes:

```
User question
    │
    ▼
① Text→SQL      gpt-4o-mini generates a SELECT query from the question
    │
    ▼
② DB Query      Supabase returns raw rows — real names, NIKs, emails, etc.
    │
    ▼
③ PII Masking   Presidio detects entities, replaces each with [PERSON_1],
                [EMAIL_2], [NIK_1], etc. A session mapping is built in memory.
    │
    ▼
④ Validation    All tokens verified present before sending to LLM
    │
    ▼
⑤ Synthesis     gpt-4o-mini answers the question using only masked data
    │
    ▼
⑥ Validation    Tokens verified preserved by LLM (warns if any were dropped)
    │
    ▼
⑦ Demasking     Tokens replaced with real values from the in-memory mapping
    │
    ▼
User sees the final answer with real values restored
```

The session mapping is **never persisted** — it lives only in Python memory for the duration of one request.

---

## Architecture

```
pii-masking-fe/          Next.js 16 — chat UI (port 3000)
  src/app/
    api/chat/route.ts    Proxies POST /chat → FastAPI
  src/components/
    ChatWindow.tsx        Message state, send logic, prompt chips
    MessageBubble.tsx     User / assistant bubbles
    PipelineLog.tsx       Collapsible per-request pipeline trace

backend/                 Python FastAPI (port 8000)
  routers/chat.py        8-step masking pipeline, structured logging
  services/
    text2sql.py          OpenAI → SQL generation
    masking.py           Presidio analysis + labeled token replacement
    synthesis.py         OpenAI → natural language (tokens intact)
    database.py          Supabase query executor via RPC
  recognizers/
    nik_recognizer.py    NIK: \b[0-9]{16}\b  (score 0.85)
    npwp_recognizer.py   NPWP: XX.XXX.XXX.X-XXX.XXX  (score 0.90)
    bank_account_recognizer.py  IBAN-style + local Indonesian formats

supabase/seed.sql        Mock ERP schema + synthetic PII seed data
docker-compose.yml       Runs both services locally
```

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11+ | 3.14 works; 3.11 recommended for Docker |
| Node.js | 20+ | |
| Docker Desktop | Latest | Only needed for Docker Compose path |
| OpenAI API key | — | Must have access to `gpt-4o-mini` |
| Supabase project | — | Cloud project, not local |

---

## Environment Variables

Create **`backend/.env`**:
```env
OPENAI_API_KEY=sk-...
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
```

Create **`pii-masking-fe/.env.local`**:
```env
FASTAPI_URL=http://localhost:8000
```

> The frontend `.env.local` is only needed for local dev. Docker Compose injects `FASTAPI_URL=http://backend:8000` automatically.

---

## Running Locally (without Docker)

### 1. Backend

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Download the spaCy NER model (~750 MB, one-time)
python -m spacy download en_core_web_lg

# Start the API server
uvicorn main:app --reload --port 8000
```

Verify it's running: http://localhost:8000/docs

### 2. Frontend

```bash
cd pii-masking-fe

npm install
npm run dev
```

Open http://localhost:3000

---

## Running with Docker Compose

```bash
# First time — builds images (downloads spaCy model, ~2–3 min)
docker-compose up --build

# Subsequent runs (no rebuild)
docker-compose up

# Stop
docker-compose down
```

Open http://localhost:3000. The frontend will not be available until the backend healthcheck passes.

> **Note:** The first Docker build downloads `en_core_web_lg` (~750 MB) inside the backend image. Subsequent builds use the Docker layer cache.

---

## Supabase Setup

The schema and seed data must be applied to your Supabase project before the backend can serve queries.

**Option A — Supabase SQL Editor:**
1. Open your Supabase project → SQL Editor
2. Paste the contents of `supabase/seed.sql` and run

**Option B — Supabase MCP (if configured):**
```
apply_migration(name="create_erp_schema", query=<contents of seed.sql>)
```

The seed file creates all 4 tables and an `execute_sql` RPC function (used by the backend for raw SQL execution), then inserts synthetic data.

---

## Verifying the Masking Pipeline

Run the standalone smoke test (requires spaCy model downloaded):

```bash
cd backend
python test_masking.py
```

Expected output: all assertions `[PASS]`, exit code 0. This validates `mask()`, `validate_tokens()`, and `demask()` end-to-end without OpenAI or Supabase.

---

## Using the Demo

Open http://localhost:3000. Use the prompt chips on the empty state screen or type your own question:

| Example question | What it demonstrates |
|---|---|
| Show me all customers with their contact details | PERSON, EMAIL_ADDRESS, PHONE_NUMBER masking |
| Which invoices are overdue? | Temporal query with date passthrough (dates are not masked) |
| Show recent transactions with bank account numbers | BANK_ACCOUNT masking |
| List all vendors with their tax IDs | NPWP (Indonesian tax ID) masking |
| Show me customer NIK numbers | NIK (Indonesian national ID) masking |

Each response includes a **PIPELINE TRACE** panel (click to expand) showing every step: the generated SQL, the token mapping, what was sent to OpenAI (masked), and what came back.

---

## PII Entity Coverage

| Entity | Recognizer | Pattern / Method |
|---|---|---|
| PERSON | spaCy NER (`en_core_web_lg`) | Named entity recognition |
| EMAIL_ADDRESS | Presidio built-in | Regex + validation |
| PHONE_NUMBER | Presidio built-in | Regex (international formats) |
| LOCATION | spaCy NER | Named entity recognition |
| NIK | Custom (`NikRecognizer`) | `\b[0-9]{16}\b`, score 0.85 |
| NPWP | Custom (`NpwpRecognizer`) | `\b\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}\b`, score 0.90 |
| BANK_ACCOUNT | Custom (`BankAccountRecognizer`) | IBAN-style `IDxx ...` + local 10–16 digit |

**Not masked (intentional):** DATE_TIME, CARDINAL, ORDINAL, MONEY, PERCENT, QUANTITY — these are not PII and must reach the LLM for correct reasoning (e.g. "overdue" requires visible due dates).

**NPWP note:** Since 2024, Indonesian NPWP for individuals equals NIK (16 digits). This POC uses the pre-2024 dot-dash format only to avoid regex conflicts between NIK and NPWP recognizers.

---

## Token Format

```
[ENTITY_TYPE_INDEX]

Examples:
  [PERSON_1]         first person entity in the result set
  [EMAIL_ADDRESS_2]  second email address
  [NIK_1]            first NIK found
  [BANK_ACCOUNT_3]   third bank account number
```

Indices are assigned left-to-right per entity type across the full serialised row set. The mapping `{ "[PERSON_1]": "Budi Santoso", ... }` lives in Python memory for the request lifetime and is discarded after the response is returned.

---

## Project Structure

```
PII-Masking/
├── backend/
│   ├── main.py                  FastAPI app + logging config
│   ├── routers/chat.py          8-step pipeline endpoint
│   ├── services/
│   │   ├── text2sql.py          OpenAI Text→SQL
│   │   ├── masking.py           Presidio pipeline
│   │   ├── synthesis.py         OpenAI synthesis
│   │   └── database.py          Supabase query executor
│   ├── recognizers/
│   │   ├── nik_recognizer.py
│   │   ├── npwp_recognizer.py
│   │   └── bank_account_recognizer.py
│   ├── models/schemas.py        Pydantic schemas (incl. PipelineStep)
│   ├── test_masking.py          Standalone smoke test
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env                     ← create this (see above)
│
├── pii-masking-fe/
│   ├── src/
│   │   ├── app/
│   │   │   ├── api/chat/route.ts  Proxy to FastAPI
│   │   │   ├── page.tsx
│   │   │   ├── layout.tsx
│   │   │   └── globals.css
│   │   └── components/
│   │       ├── ChatWindow.tsx
│   │       ├── MessageBubble.tsx
│   │       └── PipelineLog.tsx
│   ├── next.config.ts           output: standalone (Docker)
│   ├── Dockerfile
│   └── .env.local               ← create this (see above)
│
├── supabase/
│   └── seed.sql                 Schema + synthetic PII seed data
│
├── docs/
│   ├── design/                  Architecture decision record
│   ├── plans/                   Implementation plans
│   └── implementation/          Per-task completion docs
│
├── docker-compose.yml
├── CLAUDE.md                    AI assistant context file
└── README.md
```

---

## Known Limitations (v1 POC)

- **English NER only** — Bahasa Indonesia entity recognition is not implemented. Indonesian names may be missed by spaCy's English NER model.
- **Labeled tokens, not encrypted** — Production should use Presidio's `EncryptOperator` for opaque tokens. Readable tokens (`[PERSON_1]`) are used here for debuggability.
- **No authentication** — The API and UI have no auth layer.
- **No audit trail** — GDPR-compliant logging of who queried what is not implemented.
- **Mock data only** — The Supabase schema contains synthetic PII. No real Inforsys ERP connection.
- **In-memory mapping** — The demask mapping is request-scoped and not recoverable if the process crashes mid-request.
- **No local LLM** — Text2SQL and synthesis both use OpenAI. A local model (for Text2SQL at minimum) is the production upgrade path.

---

## Production Upgrade Path

| POC (now) | Production (later) |
|---|---|
| Labeled tokens `[PERSON_1]` | Presidio `EncryptOperator` |
| External OpenAI for Text2SQL | Local LLM (cloud GPU) |
| In-memory mapping | Encrypted session store (Redis) |
| English NER only | + Bahasa Indonesia custom model |
| No auth | Auth + RBAC |
| No audit trail | GDPR audit logging |
| Mock ERP data | Real Inforsys ERP schema |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16.2 (App Router, TypeScript, Tailwind CSS v4) |
| Backend | Python FastAPI + Uvicorn |
| PII Detection | Microsoft Presidio 2.x + spaCy `en_core_web_lg` |
| LLM | OpenAI `gpt-4o-mini` (Text2SQL + synthesis) |
| Database | Supabase (PostgreSQL, cloud) |
| Containerisation | Docker + Docker Compose |

---

*Built by Dagger One + Inforsys research collaboration, 2026.*
