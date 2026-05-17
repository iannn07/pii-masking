# M2 Backend Scaffold & Presidio Masking Pipeline — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Scaffold the full Python FastAPI backend directory structure and implement a fully-tested Presidio masking/demasking pipeline — testable without OpenAI or Supabase.

**Architecture:** The masking pipeline is isolated in `services/masking.py` and uses Presidio's `AnalyzerEngine` with built-in recognizers plus two custom Indonesian recognizers (NIK, NPWP). Each detected entity is replaced with a labeled token `[ENTITY_TYPE_INDEX]`, a session mapping is built in memory, and `demask()` restores original values via regex replacement. All other service files are stubs for M3.

**Tech Stack:** Python 3.11, FastAPI, Presidio Analyzer, Presidio Anonymizer, spaCy (`en_core_web_lg`), Pydantic v2, python-dotenv

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `backend/main.py` | Create | FastAPI app entrypoint, CORS, router registration |
| `backend/requirements.txt` | Create | All Python dependencies |
| `backend/.env` | Create | Empty placeholder |
| `backend/routers/__init__.py` | Create | Package marker |
| `backend/routers/chat.py` | Create | Stub POST /chat endpoint |
| `backend/services/__init__.py` | Create | Package marker |
| `backend/services/masking.py` | Create | CORE: build_analyzer, mask, validate_tokens, demask |
| `backend/services/text2sql.py` | Create | Stub only |
| `backend/services/synthesis.py` | Create | Stub only |
| `backend/services/database.py` | Create | Stub only (M1 owns) |
| `backend/recognizers/__init__.py` | Create | Package marker |
| `backend/recognizers/nik_recognizer.py` | Create | Custom Presidio recognizer for NIK |
| `backend/recognizers/npwp_recognizer.py` | Create | Custom Presidio recognizer for NPWP |
| `backend/models/__init__.py` | Create | Package marker |
| `backend/models/schemas.py` | Create | Pydantic request/response schemas |
| `backend/test_masking.py` | Create | Standalone smoke test — no test framework |

---

### Task 1: Directory skeleton and requirements

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/.env`
- Create: `backend/routers/__init__.py`
- Create: `backend/services/__init__.py`
- Create: `backend/recognizers/__init__.py`
- Create: `backend/models/__init__.py`

- [ ] **Step 1: Create the backend directory and all package `__init__.py` files**

```bash
mkdir -p backend/routers backend/services backend/recognizers backend/models
touch backend/routers/__init__.py backend/services/__init__.py backend/recognizers/__init__.py backend/models/__init__.py
```

- [ ] **Step 2: Write `backend/requirements.txt`**

```
fastapi
uvicorn[standard]
presidio-analyzer
presidio-anonymizer
spacy
supabase
openai
python-dotenv
pydantic
httpx
```

- [ ] **Step 3: Write `backend/.env` (empty placeholder)**

```
# Fill in before M3
OPENAI_API_KEY=
SUPABASE_URL=
SUPABASE_ANON_KEY=
```

- [ ] **Step 4: Install dependencies (requires Python 3.11 environment)**

```bash
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_lg
```

Expected: All packages install without error. spaCy model downloads (~750 MB).

- [ ] **Step 5: Commit**

```bash
git add backend/requirements.txt backend/.env backend/routers/__init__.py backend/services/__init__.py backend/recognizers/__init__.py backend/models/__init__.py
git commit -m "feat(m2): scaffold backend directory structure and requirements"
```

---

### Task 2: Pydantic schemas

**Files:**
- Create: `backend/models/schemas.py`

- [ ] **Step 1: Write `backend/models/schemas.py`**

```python
from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


class TokenValidation(BaseModel):
    valid: bool
    missing_tokens: list[str]


class ChatResponse(BaseModel):
    answer: str
    token_validation: TokenValidation
```

- [ ] **Step 2: Verify import works**

```bash
cd backend
python -c "from models.schemas import ChatRequest, ChatResponse, TokenValidation; print('schemas OK')"
```

Expected output: `schemas OK`

- [ ] **Step 3: Commit**

```bash
git add backend/models/schemas.py
git commit -m "feat(m2): add Pydantic request/response schemas"
```

---

### Task 3: NIK recognizer

**Files:**
- Create: `backend/recognizers/nik_recognizer.py`

- [ ] **Step 1: Write `backend/recognizers/nik_recognizer.py`**

```python
from presidio_analyzer import PatternRecognizer, Pattern


class NikRecognizer(PatternRecognizer):
    """
    Recognizer for Indonesian National ID (NIK).
    Format: exactly 16 consecutive digits.
    Note: the new post-2024 NPWP format is also 16 digits. This recognizer
    is intentionally scoped to NIK only; NPWP uses old dot-dash format to
    avoid regex conflicts.
    """

    PATTERNS = [Pattern("NIK", r"\b[0-9]{16}\b", 0.85)]
    CONTEXT = ["nik", "ktp", "national id", "id number"]

    def __init__(self):
        super().__init__(
            supported_entity="NIK",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
```

- [ ] **Step 2: Verify the recognizer can be instantiated and detects a sample NIK**

```bash
cd backend
python -c "
from recognizers.nik_recognizer import NikRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
registry = RecognizerRegistry()
registry.load_predefined_recognizers()
registry.add_recognizer(NikRecognizer())
engine = AnalyzerEngine(registry=registry)
results = engine.analyze('NIK: 3171012345678901', language='en')
nik_results = [r for r in results if r.entity_type == 'NIK']
assert len(nik_results) == 1, f'Expected 1 NIK, got {nik_results}'
print('NIK recognizer OK')
"
```

Expected output: `NIK recognizer OK`

- [ ] **Step 3: Commit**

```bash
git add backend/recognizers/nik_recognizer.py
git commit -m "feat(m2): add NIK custom Presidio recognizer"
```

---

### Task 4: NPWP recognizer

**Files:**
- Create: `backend/recognizers/npwp_recognizer.py`

- [ ] **Step 1: Write `backend/recognizers/npwp_recognizer.py`**

```python
from presidio_analyzer import PatternRecognizer, Pattern


class NpwpRecognizer(PatternRecognizer):
    """
    Recognizer for Indonesian Tax ID — old pre-2024 format only.
    Format: XX.XXX.XXX.X-XXX.XXX (e.g. 12.345.678.9-012.345)
    The new post-2024 format equals NIK (16 digits) and is out of scope
    for this POC to avoid regex conflicts with NikRecognizer.
    """

    PATTERNS = [
        Pattern(
            "NPWP",
            r"\b\d{2}\.\d{3}\.\d{3}\.\d{1}-\d{3}\.\d{3}\b",
            0.90,
        )
    ]
    CONTEXT = ["npwp", "tax id", "taxpayer", "pajak"]

    def __init__(self):
        super().__init__(
            supported_entity="NPWP",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
```

- [ ] **Step 2: Verify the recognizer detects a sample NPWP**

```bash
cd backend
python -c "
from recognizers.npwp_recognizer import NpwpRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
registry = RecognizerRegistry()
registry.load_predefined_recognizers()
registry.add_recognizer(NpwpRecognizer())
engine = AnalyzerEngine(registry=registry)
results = engine.analyze('NPWP: 12.345.678.9-012.345', language='en')
npwp_results = [r for r in results if r.entity_type == 'NPWP']
assert len(npwp_results) == 1, f'Expected 1 NPWP, got {npwp_results}'
print('NPWP recognizer OK')
"
```

Expected output: `NPWP recognizer OK`

- [ ] **Step 3: Commit**

```bash
git add backend/recognizers/npwp_recognizer.py
git commit -m "feat(m2): add NPWP custom Presidio recognizer"
```

---

### Task 5: Core masking service

**Files:**
- Create: `backend/services/masking.py`

This is the most important file. Key design decisions:
- Entities are sorted by start position **descending** so replacing from end-to-start preserves character offsets for earlier spans.
- The counter is per entity type (so `PERSON_1`, `PERSON_2` but `EMAIL_1`).
- `demask()` uses `re.escape` on the token key to safely handle brackets.

- [ ] **Step 1: Write `backend/services/masking.py`**

```python
import re
from collections import defaultdict

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry

from recognizers.nik_recognizer import NikRecognizer
from recognizers.npwp_recognizer import NpwpRecognizer


def build_analyzer() -> AnalyzerEngine:
    """Build and return a Presidio AnalyzerEngine with all recognizers registered."""
    registry = RecognizerRegistry()
    registry.load_predefined_recognizers()
    registry.add_recognizer(NikRecognizer())
    registry.add_recognizer(NpwpRecognizer())
    return AnalyzerEngine(registry=registry)


# Module-level singleton — built once per process startup.
_analyzer: AnalyzerEngine | None = None


def get_analyzer() -> AnalyzerEngine:
    global _analyzer
    if _analyzer is None:
        _analyzer = build_analyzer()
    return _analyzer


def mask(text: str) -> tuple[str, dict[str, str]]:
    """
    Detect PII entities in *text*, replace each with a labeled token of the
    form [ENTITY_TYPE_INDEX], and return the masked text together with a
    session mapping { "[ENTITY_TYPE_INDEX]": "original_value" }.

    Replacement is performed right-to-left (descending start position) so that
    earlier character offsets remain valid as later spans are substituted.
    """
    analyzer = get_analyzer()
    results = analyzer.analyze(text=text, language="en")

    # Deduplicate overlapping results — keep the one with highest score.
    results = _deduplicate(results)

    # Sort descending by start so we replace from end of string first.
    results_sorted = sorted(results, key=lambda r: r.start, reverse=True)

    mapping: dict[str, str] = {}
    counters: dict[str, int] = defaultdict(int)
    masked = text

    for result in results_sorted:
        entity_type = result.entity_type
        counters[entity_type] += 1
        token = f"[{entity_type}_{counters[entity_type]}]"
        original_value = masked[result.start : result.end]

        # Only create a mapping entry if the token is not yet used
        # (dedup should prevent this, but guard anyway).
        if token not in mapping:
            mapping[token] = original_value

        masked = masked[: result.start] + token + masked[result.end :]

    # Token indices were assigned right-to-left, so PERSON_1 is actually the
    # *last* person in the string. Rebuild mapping with left-to-right indices
    # so token numbers read naturally.
    mapping, masked = _reindex_tokens(mapping, masked, text)

    return masked, mapping


def _deduplicate(results: list) -> list:
    """Remove overlapping Presidio results, keeping highest-score result per span."""
    results = sorted(results, key=lambda r: (r.start, -r.score))
    deduped = []
    last_end = -1
    for r in results:
        if r.start >= last_end:
            deduped.append(r)
            last_end = r.end
    return deduped


def _reindex_tokens(
    mapping: dict[str, str], masked: str, original: str
) -> tuple[dict[str, str], str]:
    """
    After right-to-left replacement, token indices are assigned in reverse order.
    This function rebuilds indices so that [ENTITY_TYPE_1] refers to the
    *first* occurrence of that entity type reading left-to-right.

    Strategy: scan masked text left-to-right to discover token insertion order,
    then build a rename table and apply it.
    """
    # Find all tokens in left-to-right order as they appear in masked text.
    token_pattern = re.compile(r"\[([A-Z_]+)_(\d+)\]")
    found_order: list[str] = []
    for match in token_pattern.finditer(masked):
        tok = match.group(0)
        if tok in mapping and tok not in found_order:
            found_order.append(tok)

    # Build rename map: old_token -> new_token with left-to-right index.
    rename: dict[str, str] = {}
    new_counters: dict[str, int] = defaultdict(int)
    for old_token in found_order:
        m = token_pattern.match(old_token)
        if m:
            entity_type = m.group(1)
            new_counters[entity_type] += 1
            new_token = f"[{entity_type}_{new_counters[entity_type]}]"
            rename[old_token] = new_token

    # Apply renames to masked text and rebuild mapping.
    new_masked = masked
    new_mapping: dict[str, str] = {}
    for old_tok, new_tok in rename.items():
        new_masked = new_masked.replace(old_tok, new_tok)
        new_mapping[new_tok] = mapping[old_tok]

    return new_mapping, new_masked


def validate_tokens(text: str, mapping: dict[str, str]) -> dict:
    """
    Check that every token key in *mapping* is present in *text*.
    Returns { "valid": bool, "missing_tokens": list[str] }.
    """
    missing = [token for token in mapping if token not in text]
    return {"valid": len(missing) == 0, "missing_tokens": missing}


def demask(text: str, mapping: dict[str, str]) -> str:
    """
    Replace every labeled token in *text* with the original value from *mapping*.
    Returns the demasked string.
    """
    result = text
    for token, original in mapping.items():
        result = result.replace(token, original)
    return result
```

- [ ] **Step 2: Quick import smoke test**

```bash
cd backend
python -c "from services.masking import build_analyzer, mask, validate_tokens, demask; print('masking imports OK')"
```

Expected output: `masking imports OK`

- [ ] **Step 3: Commit**

```bash
git add backend/services/masking.py
git commit -m "feat(m2): implement core Presidio masking/demasking pipeline"
```

---

### Task 6: Stub services

**Files:**
- Create: `backend/services/text2sql.py`
- Create: `backend/services/synthesis.py`
- Create: `backend/services/database.py`

- [ ] **Step 1: Write `backend/services/text2sql.py`**

```python
"""
Text-to-SQL service — implemented in M3.
Converts a natural language ERP question into a safe SELECT-only SQL statement
using OpenAI gpt-4o-mini.
"""


def generate_sql(user_question: str) -> str:
    """Generate a SELECT SQL query from a natural language question."""
    raise NotImplementedError("Implemented in M3")
```

- [ ] **Step 2: Write `backend/services/synthesis.py`**

```python
"""
Synthesis service — implemented in M3.
Takes a masked data string and produces a natural language answer using
OpenAI gpt-4o-mini while preserving all [ENTITY_TYPE_INDEX] tokens.
"""


def synthesize(user_question: str, masked_rows: str) -> str:
    """Produce a natural language answer from masked ERP data."""
    raise NotImplementedError("Implemented in M3")
```

- [ ] **Step 3: Write `backend/services/database.py`**

```python
"""
Database service — implemented in M1.
Provides Supabase query execution for raw ERP data retrieval.
"""


def execute_query(sql: str) -> list[dict]:
    """Execute a SQL query against Supabase and return rows as dicts."""
    raise NotImplementedError("Implemented in M1")
```

- [ ] **Step 4: Commit**

```bash
git add backend/services/text2sql.py backend/services/synthesis.py backend/services/database.py
git commit -m "feat(m2): add stub services for text2sql, synthesis, and database"
```

---

### Task 7: FastAPI app and chat router stub

**Files:**
- Create: `backend/main.py`
- Create: `backend/routers/chat.py`

- [ ] **Step 1: Write `backend/routers/chat.py`**

```python
from fastapi import APIRouter

from models.schemas import ChatRequest, ChatResponse, TokenValidation

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Full pipeline stub — M3 will wire text2sql → database → mask → synthesize → demask.
    """
    return ChatResponse(
        answer="Pipeline not yet wired (M3)",
        token_validation=TokenValidation(valid=True, missing_tokens=[]),
    )
```

- [ ] **Step 2: Write `backend/main.py`**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import chat

app = FastAPI(title="PII Masking POC — Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
```

- [ ] **Step 3: Verify FastAPI app starts (Ctrl+C to stop after seeing startup message)**

```bash
cd backend
uvicorn main:app --port 8000
```

Expected: `INFO: Application startup complete.` — no import errors.

- [ ] **Step 4: Commit**

```bash
git add backend/main.py backend/routers/chat.py
git commit -m "feat(m2): add FastAPI app entrypoint and stub chat router"
```

---

### Task 8: Standalone smoke test

**Files:**
- Create: `backend/test_masking.py`

This script must run standalone with `python test_masking.py` from the `backend/` directory. It must print PASS/FAIL for each assertion and never raise an unhandled exception.

- [ ] **Step 1: Write `backend/test_masking.py`**

```python
"""
M2 smoke test — run with: python test_masking.py (from backend/ directory)
No test framework required. Prints PASS/FAIL for each assertion.
Requires: pip install -r requirements.txt && python -m spacy download en_core_web_lg
"""

import sys

from services.masking import mask, validate_tokens, demask

SAMPLE = {
    "name": "Budi Santoso",
    "email": "budi.santoso@email.com",
    "phone": "+62 812 3456 7890",
    "nik": "3171012345678901",
    "npwp": "12.345.678.9-012.345",
    "bank_account": "ID12 3456 7890 1234 5678 90",
}

# Convert sample dict to a flat string resembling a serialised row.
SAMPLE_TEXT = (
    f"name: {SAMPLE['name']}, "
    f"email: {SAMPLE['email']}, "
    f"phone: {SAMPLE['phone']}, "
    f"nik: {SAMPLE['nik']}, "
    f"npwp: {SAMPLE['npwp']}, "
    f"bank_account: {SAMPLE['bank_account']}"
)

PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"

failures = 0


def check(label: str, condition: bool, detail: str = "") -> None:
    global failures
    status = PASS if condition else FAIL
    suffix = f" — {detail}" if detail and not condition else ""
    print(f"  [{status}] {label}{suffix}")
    if not condition:
        failures += 1


print("\n=== M2 Masking Smoke Test ===\n")
print(f"Input text:\n  {SAMPLE_TEXT}\n")

# ── Step 1: mask ──────────────────────────────────────────────────────────────
print("1. mask()")
try:
    masked_text, mapping = mask(SAMPLE_TEXT)
    print(f"  Masked:  {masked_text}")
    print(f"  Mapping: {mapping}\n")

    check("At least 5 entities detected", len(mapping) >= 5,
          f"got {len(mapping)}: {list(mapping.keys())}")

    # Every original PII value must be absent from masked text.
    pii_values = list(SAMPLE.values())
    for val in pii_values:
        check(
            f"'{val}' not visible in masked text",
            val not in masked_text,
            f"found in: {masked_text}",
        )

    # Every token key must appear in the masked text.
    for token in mapping:
        check(
            f"Token {token} present in masked text",
            token in masked_text,
        )

except Exception as exc:
    print(f"  [{FAIL}] mask() raised an exception: {exc}")
    failures += 1
    masked_text, mapping = "", {}

# ── Step 2: validate_tokens ───────────────────────────────────────────────────
print("\n2. validate_tokens()")
try:
    validation = validate_tokens(masked_text, mapping)
    print(f"  Result: {validation}\n")
    check("valid is True", validation["valid"],
          f"missing: {validation['missing_tokens']}")
    check("missing_tokens is empty list", validation["missing_tokens"] == [],
          f"got: {validation['missing_tokens']}")
except Exception as exc:
    print(f"  [{FAIL}] validate_tokens() raised an exception: {exc}")
    failures += 1

# ── Step 3: demask ────────────────────────────────────────────────────────────
print("\n3. demask()")
try:
    restored = demask(masked_text, mapping)
    print(f"  Restored: {restored}\n")

    for val in SAMPLE.values():
        check(
            f"'{val}' restored in demasked text",
            val in restored,
            f"not found in: {restored}",
        )

    # No tokens should remain after demasking.
    import re
    leftover = re.findall(r"\[[A-Z_]+_\d+\]", restored)
    check("No tokens remain after demask", leftover == [],
          f"leftover: {leftover}")

except Exception as exc:
    print(f"  [{FAIL}] demask() raised an exception: {exc}")
    failures += 1

# ── Step 4: validate_tokens on a degraded synthesis (missing token test) ───────
print("\n4. validate_tokens() — missing token detection")
try:
    if mapping:
        first_token = next(iter(mapping))
        degraded = masked_text.replace(first_token, "[REDACTED]")
        val2 = validate_tokens(degraded, mapping)
        check("valid is False when token is missing", not val2["valid"],
              f"got valid={val2['valid']}")
        check(f"missing_tokens contains {first_token}",
              first_token in val2["missing_tokens"],
              f"got: {val2['missing_tokens']}")
    else:
        print("  (skipped — no mapping produced)")
except Exception as exc:
    print(f"  [{FAIL}] validate_tokens missing-token check raised: {exc}")
    failures += 1

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 40)
if failures == 0:
    print(f"  {PASS}  All assertions passed.")
else:
    print(f"  {FAIL}  {failures} assertion(s) failed.")
print("=" * 40 + "\n")

sys.exit(failures)
```

- [ ] **Step 2: Run the smoke test**

```bash
cd backend
python test_masking.py
```

Expected: All assertions print `[PASS]`. Exit code 0.

If any assertion fails:
- Check that `en_core_web_lg` is downloaded (`python -m spacy download en_core_web_lg`)
- Check Presidio versions match requirements
- Inspect the printed mapping and masked text to diagnose which entity was missed

- [ ] **Step 3: Commit**

```bash
git add backend/test_masking.py
git commit -m "feat(m2): add standalone masking smoke test"
```

---

## Self-Review Checklist

### Spec coverage

| Spec requirement | Covered by |
|---|---|
| `backend/` directory structure with all listed subdirs | Task 1 |
| `requirements.txt` with all listed packages | Task 1 |
| `recognizers/nik_recognizer.py` — entity NIK, pattern `\b[0-9]{16}\b`, score 0.85 | Task 3 |
| `recognizers/npwp_recognizer.py` — entity NPWP, dot-dash pattern, score 0.90 | Task 4 |
| `services/masking.py` — `build_analyzer`, `mask`, `validate_tokens`, `demask` | Task 5 |
| `mask()` returns `(masked_text, mapping)` with `[ENTITY_TYPE_INDEX]` tokens | Task 5 |
| `validate_tokens()` returns `{ valid, missing_tokens }` | Task 5 |
| `demask()` restores all values via regex replace | Task 5 |
| Stub services: `text2sql.py`, `synthesis.py`, `database.py` | Task 6 |
| `main.py` with CORS, router registration | Task 7 |
| `routers/chat.py` stub returning placeholder | Task 7 |
| `models/schemas.py` with `ChatRequest`, `ChatResponse`, `TokenValidation` | Task 2 |
| `test_masking.py` — 5+ entity check, token presence, validate_tokens, demask | Task 8 |
| spaCy model NOT in requirements.txt (downloaded separately) | Task 1 step 4 note |

All spec requirements are covered.

### Caveats for running `test_masking.py`

1. **spaCy model required:** `python -m spacy download en_core_web_lg` must be run before the test. Without it, `build_analyzer()` will raise a `OSError` when spaCy tries to load the model.
2. **Run from `backend/` directory:** The test uses relative imports (`from services.masking import ...`). It must be run as `python test_masking.py` from within `backend/`.
3. **PHONE_NUMBER detection:** Presidio's built-in phone recognizer may or may not detect `+62 812 3456 7890` depending on the spaCy model and Presidio version. The test requires ≥5 entities, so the test passes even if phone is missed — but the masked text check will catch it if the phone number leaks through.
4. **IBAN detection:** `ID12 3456 7890 1234 5678 90` is a valid IBAN format. Presidio's `IbanRecognizer` should detect it, but IBAN detection can be context-sensitive.
