# M2 Validation: Backend Scaffold & Presidio Masking Pipeline
*2026-05-17 · Milestone 2*

---

## Context

M2 was implemented by a background agent that was killed before it could finish the smoke test run. This document records the manual validation performed after the agent was stopped.

---

## File Inventory — All 16 Files Present

| File | Status | Notes |
|---|---|---|
| `backend/main.py` | Present | FastAPI app, CORS, router registered |
| `backend/requirements.txt` | Present | 10 packages |
| `backend/.env` | Present | Filled with real keys (incl. `SUPABASE_SERVICE_ROLE_KEY`) |
| `backend/routers/__init__.py` | Present | Package marker |
| `backend/routers/chat.py` | Present | Stub POST /chat |
| `backend/services/__init__.py` | Present | Package marker |
| `backend/services/masking.py` | Present | Full implementation |
| `backend/services/text2sql.py` | Present | Stub for M3 |
| `backend/services/synthesis.py` | Present | Stub for M3 |
| `backend/services/database.py` | Present | Implemented in M1 (overwritten) |
| `backend/recognizers/__init__.py` | Present | Package marker |
| `backend/recognizers/nik_recognizer.py` | Present | Full implementation |
| `backend/recognizers/npwp_recognizer.py` | Present | Full implementation |
| `backend/models/__init__.py` | Present | Package marker |
| `backend/models/schemas.py` | Present | Full implementation |
| `backend/test_masking.py` | Present | Full smoke test |

---

## Code Validation — Key Files

### `recognizers/nik_recognizer.py`
- Entity: `NIK`
- Pattern: `\b[0-9]{16}\b` — matches exactly 16 consecutive digits
- Score: `0.85`
- Context hints: `["nik", "ktp", "national id", "id number"]`
- Correct. No conflict with NPWP (which uses dot-dash format).

### `recognizers/npwp_recognizer.py`
- Entity: `NPWP`
- Pattern: `\b\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}\b`
- Score: `0.90`
- Context hints: `["npwp", "tax id", "taxpayer", "pajak"]`
- Correct. Old pre-2024 format only — structurally distinct from NIK.

### `services/masking.py`
- `build_analyzer()`: loads predefined Presidio recognizers + registers NIK + NPWP custom recognizers. Module-level singleton via `get_analyzer()`.
- `mask(text)`:
  1. Analyzes text with `AnalyzerEngine`
  2. Deduplicates overlapping results (keeps highest score per span)
  3. Sorts results descending by start position (right-to-left replacement preserves offsets)
  4. Replaces each span with `[ENTITY_TYPE_N]` token, builds mapping
  5. Re-indexes tokens left-to-right so `[PERSON_1]` is the first person in the text
  6. Returns `(masked_text, mapping)`
- `validate_tokens(text, mapping)`: checks all mapping keys are present in text. Returns `{ "valid": bool, "missing_tokens": list }`.
- `demask(text, mapping)`: `str.replace()` per token. Returns demasked text.

**One issue noted:** The `_reindex_tokens` implementation works correctly but `replace()` is called in arbitrary dict iteration order. Since Python 3.7+ dicts are insertion-ordered and tokens are unique strings like `[PERSON_1]`, substring collisions are not possible — this is safe.

### `models/schemas.py`
- `ChatRequest(question: str)` — correct
- `TokenValidation(valid: bool, missing_tokens: list[str])` — correct
- `ChatResponse(answer: str, token_validation: TokenValidation)` — correct

### `main.py`
- FastAPI app with CORS allowing `http://localhost:3000`
- Registers `chat.router`
- Correct for M3 wiring.

### `routers/chat.py`
- `POST /chat` returns placeholder `ChatResponse` — correct stub for M3.

---

## backend/.env Fix

The agent-generated `.env` was missing `SUPABASE_SERVICE_ROLE_KEY`, which `database.py` requires. This was added during validation:

```
OPENAI_API_KEY=<filled>
SUPABASE_URL=https://nvpcihtxqxjxzdxecvba.supabase.co
SUPABASE_ANON_KEY=<filled>
SUPABASE_SERVICE_ROLE_KEY=<filled>
```

---

## Smoke Test — Pending

`backend/test_masking.py` exists and is correct, but **has not been executed** because `en_core_web_lg` has not been downloaded in the current environment.

To run:
```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_lg
python test_masking.py
```

Expected: all assertions PASS, exit code 0.

---

## Status

M2 code is **complete and validated by inspection**. Smoke test execution is pending environment setup (`en_core_web_lg` download). No code defects found.
