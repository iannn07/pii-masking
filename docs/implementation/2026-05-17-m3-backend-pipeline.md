# M3: Full Backend Pipeline
*2026-05-17 · Milestone 3*

---

## What Was Done

Implemented the complete 8-step PII masking pipeline in `backend/routers/chat.py`, `backend/services/text2sql.py`, and `backend/services/synthesis.py`. Also fixed two bugs in `masking.py` discovered during smoke testing.

---

## Files Implemented

### `backend/services/text2sql.py`
- Function: `generate_sql(user_question: str) -> str`
- Model: `gpt-4o-mini`, temperature 0 (deterministic SQL)
- System prompt includes full 4-table schema with column names, types, FK relationships
- Enforces SELECT-only, LIMIT 50 in the prompt
- Post-processes output: strips markdown fences and trailing semicolons (the Supabase `execute_sql` RPC wraps the query in a subquery — trailing `;` breaks it)

### `backend/services/synthesis.py`
- Function: `synthesize(user_question: str, masked_rows: str) -> str`
- Model: `gpt-4o-mini`, temperature 0.2
- System prompt explicitly instructs: preserve every `[LABEL_N]` token exactly, do not modify or omit
- Returns natural language answer with tokens intact for demasking

### `backend/routers/chat.py`
Full 8-step pipeline:
```
1. generate_sql(question)          → SQL string
2. execute_query(sql)              → list[dict] raw rows with PII
3. mask(json.dumps(rows))          → (masked_text, mapping)
4. validate_tokens(masked, mapping) → pre-LLM sanity check (500 if fails)
5. synthesize(question, masked)    → LLM output with tokens
6. validate_tokens(synthesis, mapping) → post-LLM check
7. demask(synthesis, mapping)      → final answer
8. return ChatResponse(answer, token_validation)
```

If no rows returned from DB → early return "No data found."
If pre-validation fails (masking bug) → 500 error.
If post-validation fails (LLM dropped tokens) → response returned with `token_validation.valid = false` and `missing_tokens` populated — never silently fails.

---

## Bugs Fixed in `masking.py`

### Bug 1: `_reindex_tokens` sequential replace conflict
**Root cause:** After right-to-left replacement, tokens need reindexing (e.g. `[PERSON_2]` → `[PERSON_1]`). Using sequential `str.replace` causes conflicts when indices swap: `[PERSON_2]`→`[PERSON_1]` then `[PERSON_1]`→`[PERSON_2]` overwrites the first rename.

**Fix:** Single-pass regex substitution using `re.sub` with a callback function:
```python
def _apply_rename(match):
    return rename.get(match.group(0), match.group(0))
new_masked = token_pattern.sub(_apply_rename, masked)
```

### Bug 2: Low-confidence NER false positives
**Root cause:** spaCy's `en_core_web_lg` NER detects short label words like `"nik"` as PERSON (low confidence), and partial IBAN digits like `5678 90` as DATE_TIME.

**Fix:** Added `score_threshold=0.6` to `analyzer.analyze()` to filter out low-confidence detections. Pattern-based recognizers (NIK at 0.85, NPWP at 0.90) are unaffected.

---

## End-to-End Test Result

```
POST /chat {"question": "List all customers with their name and email"}

Response:
{
  "answer": "Here is the list of customers with their names and emails:\n\n1. Name: Budi Santoso, Email: budi.santoso@gmail.com\n...",
  "token_validation": { "valid": true, "missing_tokens": [] }
}
```

Real PII values appear in the final answer. `token_validation.valid = true` confirms all tokens survived the LLM and were correctly demasked.

---

## Status

Complete. Full pipeline verified end-to-end via curl.
