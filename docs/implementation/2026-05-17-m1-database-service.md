# M1 Task: backend/services/database.py
*2026-05-17 · Milestone 1*

---

## What Was Done

Implemented `backend/services/database.py` — the Supabase query executor used by the M3 chat pipeline to retrieve raw ERP rows after Text2SQL generates a SQL string.

---

## File: `backend/services/database.py`

```python
import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()


def _get_client() -> Client:
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    return create_client(url, key)


def execute_query(sql: str) -> list[dict]:
    client = _get_client()
    response = client.rpc("execute_sql", {"query": sql}).execute()
    data = response.data
    if data is None:
        return []
    if isinstance(data, list):
        return data
    return data if isinstance(data, list) else []
```

---

## Design Decisions

**Uses `SUPABASE_SERVICE_ROLE_KEY`, not `SUPABASE_ANON_KEY`**  
The service role key bypasses Supabase Row Level Security (RLS). Since no RLS policies are defined on the mock ERP tables and the backend is the only caller, this is correct for the POC. In production, per-user RLS policies should be added and the anon key (+ JWT) used instead.

**Client created per call, not as a module singleton**  
`_get_client()` is called inside `execute_query()` so the connection is fresh each request. For a high-traffic service, a singleton with connection pooling would be preferable. Acceptable for a POC with low concurrency.

**Delegates SQL safety to the `execute_sql` RPC**  
The SELECT-only guard lives in Postgres (see `docs/implementation/2026-05-17-m1-execute-sql-rpc.md`), not here. This function trusts that the guard will reject non-SELECT queries.

---

## Environment Variables Required

| Variable | Source |
|---|---|
| `SUPABASE_URL` | `backend/.env` |
| `SUPABASE_SERVICE_ROLE_KEY` | `backend/.env` |

Both are populated in `backend/.env`.

---

## Usage in M3 Pipeline

```python
from services.database import execute_query

sql = generate_sql(user_question)   # from text2sql.py
rows = execute_query(sql)           # list[dict] — raw ERP data with PII
masked_text, mapping = mask(str(rows))
```

---

## Status

Complete. `database.py` is fully implemented (not a stub). Depends on the `execute_sql` RPC being present in Supabase.
