# Implementation Plan — Presidio PII Masking POC
*2026-05-17 · Based on: 2026-05-17-presidio-pii-masking-design.md*

---

## Constraints

- POC only — no auth, no persistence of PII, no production infra
- Runs locally via Docker Desktop (Windows, i7-1165G7, 16GB RAM, MX450)
- OpenAI API key (gpt-4o-mini) — Dagger One's key
- Supabase project set up by Dagger One before M1 begins
- Claude Code + Cursor handle implementation — this plan is the input to them
- Next.js 16: use `proxy.ts` not `middleware.ts` (breaking change from v15)
- No local LLM — deferred to cloud deployment phase

---

## Open Questions — Resolve Before Starting

- [ ] **OQ-1:** Confirm Supabase project URL + anon key are ready (blocks M1 + M3)
- [ ] **OQ-2:** Confirm OpenAI API key has access to `gpt-4o-mini` (blocks M3)
- [ ] **OQ-3:** Decide NIK validation depth — regex-only or structural (region + DOB) validation?
       Recommendation: regex-only for POC, structural for production
- [ ] **OQ-4:** Token preservation threshold — if <90% of LLM responses preserve all tokens
       intact during M3 testing, system prompt needs revision before M4

---

## Plan

### M1 — Database is live and queryable
> Supabase schema exists, synthetic PII data is seeded, and a Python script
> can run a SQL query and return rows. Nothing else depends on anything else yet.

- [ ] Create Supabase project; note and store `SUPABASE_URL` and `SUPABASE_ANON_KEY`
- [ ] Write `supabase/seed.sql`:
      - `customers` table (id, name, email, phone, nik, address, created_at)
      - `vendors` table (id, company_name, contact_name, email, phone, npwp, address)
      - `invoices` table (id, invoice_number, customer_id, vendor_id, amount,
        tax_amount, status, issue_date, due_date)
      - `transactions` table (id, invoice_id, amount, bank_account_number,
        transaction_date, description, status)
- [ ] Seed synthetic PII data into Supabase:
      - Min 10 customers (include Indonesian names, valid NIK format, valid NPWP)
      - Min 5 vendors (include NPWP, Indonesian address)
      - Min 20 invoices (mix of statuses: paid, unpaid, overdue)
      - Min 15 transactions (include fake bank account numbers)
- [ ] Write `backend/services/database.py`: Supabase Python client + `execute_query(sql)`
- [ ] Run a smoke-test query from Python — confirm rows return with PII fields populated

---

### M2 — Presidio pipeline proves masking and demasking work
> The masking service can take raw text or row data containing PII, replace all
> detected entities with labeled tokens, validate token integrity, and demask back
> to real values. This milestone is testable WITHOUT OpenAI.

- [ ] Initialise Python FastAPI project structure:
      ```
      backend/
      ├── main.py
      ├── routers/
      ├── services/
      ├── recognizers/
      ├── models/
      ├── requirements.txt
      └── .env
      ```
- [ ] Add `requirements.txt`:
      `fastapi`, `uvicorn`, `presidio-analyzer`, `presidio-anonymizer`,
      `spacy`, `supabase`, `openai`, `python-dotenv`, `pydantic`
- [ ] Download spaCy model: `python -m spacy download en_core_web_lg`
- [ ] Write `backend/services/masking.py` — Phase 1: built-in recognizers only
      - Initialise `AnalyzerEngine` with default recognizers
      - Detect: PERSON, EMAIL_ADDRESS, PHONE_NUMBER, LOCATION, IBAN_CODE
      - Test on hardcoded sample row: confirm entities are detected
- [ ] Write `backend/recognizers/nik_recognizer.py`:
      - Pattern: `\b[0-9]{16}\b`
      - Entity label: `NIK`
      - Register with AnalyzerEngine
      - Test on sample NIK: `3171234567890001` — confirm detected
- [ ] Write `backend/recognizers/npwp_recognizer.py`:
      - Pattern: `\b\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}\b`
      - Entity label: `NPWP`
      - Register with AnalyzerEngine
      - Test on sample NPWP: `12.345.678.9-012.345` — confirm detected
- [ ] Extend `masking.py` — Phase 2: labeled token replacement
      - Replace Presidio default operators with custom labeled token operator
      - Format: `[ENTITY_TYPE_INDEX]` e.g. `[PERSON_1]`, `[EMAIL_2]`, `[NIK_1]`
      - Build session mapping dict: `{ "[PERSON_1]": "Budi Santoso", ... }`
      - Return: masked text + mapping
- [ ] Add `validate_tokens(masked_text, mapping)` to `masking.py`:
      - Check every key in mapping appears in masked_text
      - Return: `{ "valid": bool, "missing_tokens": list }`
- [ ] Add `demask(text, mapping)` to `masking.py`:
      - Regex replace each `[LABEL_N]` token with real value from mapping
      - Return: demasked text
- [ ] Write and run `test_masking.py` (standalone script, not a framework):
      - Input: sample row dict with name, email, phone, NIK, NPWP, bank account
      - Assert: all entities detected
      - Assert: all tokens in masked output
      - Assert: validate_tokens returns valid=True
      - Assert: demask output matches original values
      - Print pass/fail for each assertion

---

### M3 — Full pipeline is wired end-to-end (backend only)
> A curl or Postman request to POST /chat with a natural language ERP question
> returns a correctly demasked natural language response. OpenAI only ever
> sees labeled tokens, never real PII.

- [ ] Write `backend/services/text2sql.py`:
      - Function: `generate_sql(user_question: str) -> str`
      - OpenAI system prompt: schema description for all 4 tables + SQL generation rules
        (SELECT only, no DROP/INSERT/UPDATE, limit 50 rows)
      - Model: `gpt-4o-mini`
      - Return: raw SQL string
- [ ] Test `generate_sql` with 5 sample ERP questions:
      1. "Show me all unpaid invoices"
      2. "List all customers with their email and phone"
      3. "Which vendors have transactions over 10 million?"
      4. "Show me the 5 most recent transactions with customer names"
      5. "Find all invoices due this month"
      Confirm: SQL is syntactically valid and references correct tables/columns
- [ ] Write `backend/services/synthesis.py`:
      - Function: `synthesize(user_question: str, masked_rows: str) -> str`
      - OpenAI system prompt:
        "You are a data analyst assistant. Answer the user's question using the
        data provided. CRITICAL: preserve all tokens in the format [LABEL_N]
        exactly as they appear — do not modify, paraphrase, or omit any token."
      - Model: `gpt-4o-mini`
      - Return: synthesis string (with tokens intact)
- [ ] Write `backend/models/schemas.py`:
      - `ChatRequest`: `{ question: str }`
      - `ChatResponse`: `{ answer: str, token_validation: dict }`
- [ ] Write `backend/routers/chat.py` — POST `/chat` endpoint:
      ```
      1. generate_sql(question)
      2. execute_query(sql) → raw rows
      3. mask(rows) → masked_text + mapping
      4. validate_tokens(masked_text, mapping) → validation result
      5. synthesize(question, masked_text) → synthesis_output
      6. validate_tokens(synthesis_output, mapping) → confirm tokens survived LLM
      7. demask(synthesis_output, mapping) → final_answer
      8. return ChatResponse(answer=final_answer, token_validation=result)
      ```
- [ ] Register router in `backend/main.py`, add CORS middleware (allow localhost:3000)
- [ ] Test end-to-end via curl with all 5 sample questions from above:
      - Confirm: SQL generated is valid
      - Confirm: response contains real values (not tokens)
      - Confirm: token_validation shows valid=True for all responses
      - Log: if any question fails token validation, note it — fix synthesis prompt

---

### M4 — POC is fully demonstrable in browser
> A user opens the browser, types an ERP question, and sees a natural language
> response with real values. Both services run via Docker Compose.

> **Parallel track:** Next.js initialisation (first 3 tasks) can start during M3
> backend work — no dependency on M3 being complete.

- [ ] Initialise Next.js 16 project: `npx create-next-app@latest frontend`
      Select: TypeScript, App Router, Tailwind CSS
- [ ] Write `frontend/components/MessageBubble.tsx`:
      - Props: `{ role: "user" | "assistant", content: string }`
      - Simple styled bubble differentiating user vs assistant messages
- [ ] Write `frontend/components/ChatWindow.tsx`:
      - State: message history array
      - Input box + send button
      - Calls `/api/chat` on submit
      - Renders MessageBubble for each message
- [ ] Write `frontend/app/api/chat/route.ts`:
      - POST handler
      - Reads `FASTAPI_URL` from env
      - Proxies request body to `{FASTAPI_URL}/chat`
      - Returns FastAPI response to client
      **Note: use route handler pattern, NOT middleware.ts — Next.js 16 uses proxy.ts
      for middleware; route handlers are the correct pattern for API proxying**
- [ ] Write `frontend/app/page.tsx`:
      - Render `<ChatWindow />`
      - Minimal layout, no auth, no nav
- [ ] Add `frontend/.env.local`: `FASTAPI_URL=http://localhost:8000`
- [ ] Write `backend/Dockerfile`:
      - Base: `python:3.11-slim`
      - Copy requirements, install deps, download spaCy model
      - CMD: `uvicorn main:app --host 0.0.0.0 --port 8000`
- [ ] Write `frontend/Dockerfile`:
      - Base: `node:20-alpine`
      - Build Next.js, expose port 3000
- [ ] Write `docker-compose.yml`:
      ```yaml
      services:
        backend:
          build: ./backend
          ports: ["8000:8000"]
          env_file: ./backend/.env
        frontend:
          build: ./frontend
          ports: ["3000:3000"]
          env_file: ./frontend/.env.local
          depends_on: [backend]
      ```
- [ ] Run `docker-compose up --build` — confirm both services start without errors
- [ ] Run end-to-end demo — ask these 3 questions in the browser:
      1. "Show me all customers with their contact details"
         → Verify: real names, emails, phones appear (not tokens)
      2. "Which invoices are overdue and who are the customers?"
         → Verify: real customer names appear
      3. "Show me recent transactions and the associated bank account numbers"
         → Verify: real bank account numbers appear (not tokens)
- [ ] Write `README.md`:
      - Prerequisites (Docker Desktop, env vars needed)
      - Setup steps (clone, add .env files, docker-compose up)
      - How to run the demo
      - Architecture overview (2-paragraph summary)
      - Known limitations (English NER only, no auth, mock data only)

---

## Parallel Tracks

| Track | Can start when |
|---|---|
| M1 (Supabase schema + seed) | Immediately — no dependencies |
| M2 (Presidio spike) | Immediately — no dependencies |
| M3 (Backend pipeline) | After M1 AND M2 are complete |
| M4 Next.js init + components | During M3 — no dependency on M3 completion |
| M4 Docker + wiring | After M3 is complete |

**Recommended sequence for a single developer:**
Start M1 and M2 in the same session (Supabase setup first, then Presidio while
waiting for DB confirmation). M3 after both pass. M4 in the final session.

---

## Handing Off to Claude Code

When opening Claude Code, provide:
1. This plan document
2. The design document (`2026-05-17-presidio-pii-masking-design.md`)
3. The current milestone you're working on
4. One task at a time — do not ask Claude Code to implement an entire milestone
   in one prompt. Feed it task by task for better output quality.

Start with: **"I'm building M1. Create the Supabase seed.sql file with the schema
and synthetic PII data as described in the design doc."**

---

## Next Step

Invoke `gunawan-agent-webapp` skill to begin implementation, starting from M1.
