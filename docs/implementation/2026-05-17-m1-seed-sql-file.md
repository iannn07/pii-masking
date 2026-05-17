# M1 Task: supabase/seed.sql
*2026-05-17 · Milestone 1*

---

## What Was Done

Wrote `supabase/seed.sql` — a single self-contained SQL file that recreates the full ERP schema and inserts all synthetic seed data. This is the source-of-truth record for the database state, independent of the Supabase project.

---

## File: `supabase/seed.sql`

Contains in order:
1. `CREATE TABLE IF NOT EXISTS` for all 4 tables (idempotent)
2. `CREATE OR REPLACE FUNCTION execute_sql(...)` RPC helper
3. `INSERT INTO customers` — 10 rows
4. `INSERT INTO vendors` — 5 rows
5. `INSERT INTO invoices` — 20 rows (uses JOIN on customer/vendor name to resolve UUIDs, making the file order-independent of auto-generated IDs)
6. `INSERT INTO transactions` — 15 rows (uses JOIN on invoice_number)

---

## Why UUID Resolution via JOIN

Supabase generates UUIDs automatically (`gen_random_uuid()`). The seed inserts for `invoices` and `transactions` use subquery JOINs rather than hardcoded UUIDs:

```sql
INSERT INTO invoices (...)
SELECT c.id AS customer_id, v.id AS vendor_id, ...
FROM (...) AS inv
JOIN customers c ON c.name = inv.customer_name
JOIN vendors   v ON v.company_name = inv.vendor_name;
```

This makes the seed file re-runnable on a clean project without needing to know the generated IDs in advance.

---

## How to Apply

**Via Supabase MCP:**
```
apply_migration(name="recreate_schema", query=<contents of seed.sql>)
```

**Via Supabase SQL Editor:**
Paste the full file contents and run.

**Note:** The file uses `IF NOT EXISTS` on CREATE TABLE, so it is safe to run against a project that already has the tables — it will skip creation and only insert data. If the tables already have data, the inserts will duplicate rows.

---

## Status

Complete. File exists at `supabase/seed.sql`.
