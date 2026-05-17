# Presidio PII Masking POC — Design Document
*2026-05-17 · Dagger One + co-worker research project*

---

## Problem

Inforsys and their clients need a chatbot that allows users to query sensitive ERP data
in natural language. The query results contain high-risk PII (customer names, emails,
phone numbers, Indonesian NIK/NPWP identifiers, bank account numbers). Before those
results are sent to an external LLM for synthesis, all PII must be masked. After
synthesis, real values must be restored in the final output — complying with GDPR data
minimisation principles as the design standard.

**Key constraint:** The external LLM (OpenAI) must never see real PII — only encrypted
tokens. The masking must be reversible within the lifecycle of a single request.

---

## Compliance Standard

**GDPR** — used as best-practice design standard (stricter than Indonesia's UU PDP,
satisfying both by default). Key principles applied:

- **Data minimisation** — only masked data leaves the application boundary
- **Purpose limitation** — PII is decrypted only to serve the user's own query result
- **Storage limitation** — the demask mapping is in-memory, per-request, never persisted

---

## Pipeline (Confirmed Design)

```
User Question (Next.js UI)
        │
        ▼
[1] FastAPI receives question
        │
        ▼
[2] OpenAI → Text2SQL
    Input:  schema description + user question
    Output: SQL query
    Note:   mock data only — no real PII risk at this step
        │
        ▼
[3] Execute SQL on Supabase
    Output: raw result rows containing PII
        │
        ▼
[4] Presidio AnalyzerEngine
    Detects PII entities in result rows:
    - PERSON, EMAIL_ADDRESS, PHONE_NUMBER (built-in)
    - NIK — custom recognizer (Indonesian national ID, 16 digits)
    - NPWP — custom recognizer (Indonesian tax ID, XX.XXX.XXX.X-XXX.XXX)
    - IBAN_CODE / custom for bank account numbers
        │
        ▼
[5] Token Replacement + Session Mapping
    Each detected entity replaced with labeled token: [PERSON_1], [EMAIL_1], [NIK_1]
    Session mapping stored in-memory: { "[PERSON_1]": "Budi Santoso", ... }
    Mapping is scoped to this single request lifecycle
        │
        ▼
[6] OpenAI → Synthesis
    Input:  masked result rows + user question
    System prompt instructs: preserve all [LABEL_N] tokens exactly as-is
    Output: natural language response with tokens intact
        │
        ▼
[7] Validation Step
    Verify all tokens from step [5] are present in the synthesis output
    If any token is missing or malformed → flag in response (do not silently fail)
        │
        ▼
[8] Demask
    Regex replace all [LABEL_N] tokens in synthesis output using session mapping
    Real values restored in final response
        │
        ▼
[9] Return to Next.js
    Final output: natural language response with real values
```

---

## Masking Strategy

### Why Labeled Tokens (not Presidio EncryptOperator)

Presidio's built-in `EncryptOperator` produces cryptographically opaque strings
(e.g., `gA3kXmBqP2wL8...`). These are more secure but have a known failure mode:
LLMs tend to truncate, "correct", or drop opaque strings they don't recognise as
meaningful. For a POC where token preservation must be demonstrable, readable labeled
tokens are more reliable and easier to debug.

**Token format:** `[ENTITY_TYPE_INDEX]` — e.g., `[PERSON_1]`, `[EMAIL_2]`, `[NIK_1]`

**Production note:** For production deployment, replace labeled tokens with
Presidio's EncryptOperator and add a stricter system prompt + output parser.

### Presidio Configuration

```
AnalyzerEngine:
  - Built-in recognizers: PERSON, EMAIL_ADDRESS, PHONE_NUMBER, LOCATION, IBAN_CODE
  - Custom recognizers:
      NIK: regex \b[0-9]{16}\b with checksum validation (Luhn-adjacent)
      NPWP: regex \b\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}\b
  - Language: en (primary for POC)
  - Note: Bahasa Indonesia NER is OUT OF SCOPE for v1

AnonymizerEngine:
  - Operator: custom labeled token replacement
  - Session mapping: Python dict, in-memory, request-scoped
```

---

## Architecture

```
┌─────────────────────────────────────────┐
│           Next.js 16.2 LTS              │
│                                         │
│   Chat UI (app/page.tsx)                │
│   API Route (app/api/chat/route.ts)     │
│   → proxies to FastAPI                  │
└─────────────────┬───────────────────────┘
                  │ HTTP (localhost:8000)
┌─────────────────▼───────────────────────┐
│         Python FastAPI                  │
│                                         │
│  /chat endpoint (POST)                  │
│  ├── services/text2sql.py               │
│  ├── services/masking.py   ← Presidio   │
│  ├── services/synthesis.py              │
│  ├── services/database.py  ← Supabase  │
│  └── recognizers/                       │
│      ├── nik_recognizer.py              │
│      └── npwp_recognizer.py             │
└─────────────────┬───────────────────────┘
                  │ Supabase Python Client
┌─────────────────▼───────────────────────┐
│         Supabase (Cloud)                │
│         Mock ERP Database               │
└─────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Version | Rationale |
|---|---|---|---|
| Frontend | Next.js | 16.2.6 LTS | User's preference, current LTS |
| Frontend runtime | React | 19.x (bundled) | Ships with Next.js 16 |
| Backend | Python FastAPI | Latest stable | Presidio is Python-native |
| ASGI server | Uvicorn | Latest stable | FastAPI standard |
| PII Detection | Microsoft Presidio | 2.x | Core research subject |
| LLM API | OpenAI | gpt-4o-mini | Text2SQL + synthesis (POC) |
| Database | Supabase | Cloud | User's preference, MCP connected |
| DB driver | supabase-py | Latest stable | Official Python client |
| Containerisation | Docker + Docker Compose | Desktop | Local development |

---

## Mock ERP Schema (Supabase)

Tables designed to be PII-rich for demonstrating masking across entity types.

### `customers`
| Column | Type | PII Type |
|---|---|---|
| id | uuid | — |
| name | text | PERSON |
| email | text | EMAIL_ADDRESS |
| phone | text | PHONE_NUMBER |
| nik | text | NIK (custom) |
| address | text | LOCATION |
| created_at | timestamp | — |

### `vendors`
| Column | Type | PII Type |
|---|---|---|
| id | uuid | — |
| company_name | text | ORG |
| contact_name | text | PERSON |
| email | text | EMAIL_ADDRESS |
| phone | text | PHONE_NUMBER |
| npwp | text | NPWP (custom) |
| address | text | LOCATION |

### `invoices`
| Column | Type | PII Type |
|---|---|---|
| id | uuid | — |
| invoice_number | text | — |
| customer_id | uuid (FK) | — |
| vendor_id | uuid (FK) | — |
| amount | numeric | — |
| tax_amount | numeric | — |
| status | text | — |
| issue_date | date | — |
| due_date | date | — |

### `transactions`
| Column | Type | PII Type |
|---|---|---|
| id | uuid | — |
| invoice_id | uuid (FK) | — |
| amount | numeric | — |
| bank_account_number | text | IBAN_CODE / custom |
| transaction_date | timestamp | — |
| description | text | free-text (NER needed) |
| status | text | — |

---

## Project Structure

```
presidio-poc/
├── frontend/
│   ├── app/
│   │   ├── page.tsx               # Chat UI
│   │   ├── globals.css
│   │   └── api/
│   │       └── chat/
│   │           └── route.ts       # Proxies to FastAPI
│   ├── components/
│   │   ├── ChatWindow.tsx
│   │   └── MessageBubble.tsx
│   ├── next.config.ts
│   ├── package.json
│   └── .env.local                 # FASTAPI_URL
│
├── backend/
│   ├── main.py                    # FastAPI app entry
│   ├── routers/
│   │   └── chat.py                # POST /chat
│   ├── services/
│   │   ├── text2sql.py            # OpenAI → SQL generation
│   │   ├── masking.py             # Presidio pipeline + mapping
│   │   ├── synthesis.py           # OpenAI → natural language
│   │   └── database.py            # Supabase query executor
│   ├── recognizers/
│   │   ├── nik_recognizer.py      # Custom NIK pattern
│   │   └── npwp_recognizer.py     # Custom NPWP pattern
│   ├── models/
│   │   └── schemas.py             # Pydantic request/response models
│   ├── requirements.txt
│   └── .env                       # OPENAI_API_KEY, SUPABASE_URL, SUPABASE_KEY
│
├── supabase/
│   └── seed.sql                   # Mock ERP schema + synthetic PII data
│
├── docker-compose.yml             # Frontend + Backend services
└── README.md
```

---

## Key Design Decisions

### 1. Token Validation Before Demask
Before demasking, validate that all tokens in the session mapping appear in the LLM
synthesis output. If any are missing, return the response with a warning flag rather
than silently producing a response with placeholders. This makes failures visible.

### 2. Stateless Masking (Request-Scoped)
The demask mapping is never written to disk or Supabase. It exists only in Python
memory during the request. When the response is returned, the mapping is discarded.
This is the correct GDPR posture — no intermediate PII state persists.

### 3. Schema Sent to OpenAI for Text2SQL
The Supabase schema description (table names, column names, relationships) is included
in the Text2SQL prompt. This is acceptable for the POC because:
- The schema contains no actual PII (column names only)
- The data is synthetic/mock
- In production, schema aliasing should be considered

### 4. Next.js `proxy.ts` (not `middleware.ts`)
Next.js 16 replaced `middleware.ts` with `proxy.ts`. Any middleware logic must use the
new convention. Claude Code must be instructed to use `proxy.ts` explicitly.

### 5. OpenAI Model Choice
Use `gpt-4o-mini` for both Text2SQL and synthesis in the POC:
- Sufficient quality for both tasks
- Lower cost during development
- Easy to upgrade to `gpt-4o` for production

---

## MVP Scope

### In (v1 POC)
- Next.js 16 chat UI (minimal, functional)
- Python FastAPI orchestrator
- OpenAI for Text2SQL + synthesis
- Presidio AnalyzerEngine with built-in + NIK + NPWP recognizers
- Labeled token masking with session-scoped demask mapping
- Validation step (token presence check before demask)
- Supabase mock ERP schema with synthetic PII data
- Docker Compose for local development
- Full demonstrable round-trip: question → masked to LLM → real values in output

### Out (deferred)
- Local LLM for Text2SQL (requires cloud GPU deployment)
- Bahasa Indonesia NER model
- Column-level deterministic masking (Framing 3)
- Presidio EncryptOperator (production upgrade path)
- Authentication / user management
- Audit trail / GDPR logging
- Production cloud infrastructure
- Real Inforsys ERP database connection

---

## Open Questions (Resolve Before or During Build)

1. **OpenAI model access** — confirm `gpt-4o-mini` is available on Dagger One's API key
2. **Supabase project** — confirm project URL + anon key are available before backend build
3. **Token preservation reliability** — during testing, measure what % of LLM responses
   preserve all tokens intact. If below ~90%, tighten the system prompt.
4. **NIK validation depth** — Indonesian NIK has structural meaning (region code, DOB,
   sequence). Decide if regex-only is sufficient or if structural validation is needed
   for the recognizer.

---

## Production Upgrade Path (Post-POC)

```
POC (Now)                    →    Production (Later)
────────────────────────────────────────────────────
External LLM for Text2SQL   →    Local LLM (cloud GPU)
Labeled tokens               →    Presidio EncryptOperator
In-memory mapping            →    Session store (Redis, encrypted)
Mock ERP data                →    Real Supabase schema
English NER only             →    + Bahasa Indonesia custom model
No auth                      →    Auth + RBAC
No audit trail               →    GDPR audit logging
```

---

## Next Step

Hand off to `writing-plans` skill to produce a sequenced implementation plan.
