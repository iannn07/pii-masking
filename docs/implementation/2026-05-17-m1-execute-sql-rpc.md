# M1 Task: execute_sql Postgres RPC Function
*2026-05-17 · Milestone 1*

---

## What Was Done

Created a `SECURITY DEFINER` Postgres function in Supabase that allows the backend to execute raw SELECT queries via PostgREST's `/rest/v1/rpc/execute_sql` endpoint. This is required because `supabase-py` does not expose a raw SQL execution API — only ORM-style table/view access.

**Migration name:** `create_execute_sql_rpc`

---

## Why This Approach

The Text2SQL pipeline generates raw SQL strings (e.g. `SELECT name, email FROM customers WHERE ...`). Supabase's REST API only supports table-level access via PostgREST. To execute arbitrary SQL:

- Option A: Use Supabase Python management API (requires service_role + direct DB connection) — complex setup.
- Option B: Create a Postgres function that wraps `EXECUTE` — clean, works over standard REST.

**Option B chosen.** The function is `SECURITY DEFINER` so it runs with the DB owner's privileges, bypassing RLS. This is acceptable for a backend-only POC where the service role key is never exposed to the client.

---

## Function Definition

```sql
CREATE OR REPLACE FUNCTION execute_sql(query text)
RETURNS json
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE result json;
BEGIN
  IF upper(trim(query)) NOT LIKE 'SELECT%' THEN
    RAISE EXCEPTION 'Only SELECT queries are permitted';
  END IF;
  EXECUTE 'SELECT json_agg(t) FROM (' || query || ') t' INTO result;
  RETURN COALESCE(result, '[]'::json);
END;
$$;
```

---

## Security Guard

The function rejects any query that does not begin with `SELECT` (case-insensitive, trimmed). This prevents the Text2SQL pipeline from accidentally issuing `DROP`, `INSERT`, `UPDATE`, or `DELETE` even if the LLM system prompt constraint is bypassed.

This is a defence-in-depth measure — the Text2SQL system prompt already enforces SELECT-only at the LLM level.

---

## How the Backend Calls It

`backend/services/database.py` calls the RPC via `supabase-py`:

```python
response = client.rpc("execute_sql", {"query": sql}).execute()
```

Returns a `json_agg` result — a JSON array of row objects, already deserialised to `list[dict]` by the client.

---

## Caveats

- The function is also included in `supabase/seed.sql` so it can be re-created if the project is reset.
- Empty result sets return `'[]'::json` (not `null`) to avoid `None` in Python.
- SQL injection risk is mitigated by the SELECT guard, but the function should not be exposed to untrusted input beyond the LLM output. In production, consider a whitelist of allowed tables/columns.

---

## Status

Complete. Function exists in Supabase and is callable via `supabase-py`.
