# M1 Task: Supabase Schema Creation
*2026-05-17 · Milestone 1*

---

## What Was Done

Applied the mock ERP schema to the Supabase project via MCP `apply_migration`. Created 4 tables from scratch (the project had no existing tables).

**Migration name:** `create_erp_schema`  
**Supabase project:** `nvpcihtxqxjxzdxecvba`

---

## Tables Created

### `customers`
| Column | Type | PII Entity |
|---|---|---|
| id | UUID PK (auto) | — |
| name | TEXT NOT NULL | PERSON |
| email | TEXT NOT NULL | EMAIL_ADDRESS |
| phone | TEXT NOT NULL | PHONE_NUMBER |
| nik | TEXT NOT NULL | NIK (custom) |
| address | TEXT NOT NULL | LOCATION |
| created_at | TIMESTAMPTZ (auto) | — |

### `vendors`
| Column | Type | PII Entity |
|---|---|---|
| id | UUID PK (auto) | — |
| company_name | TEXT NOT NULL | ORG |
| contact_name | TEXT NOT NULL | PERSON |
| email | TEXT NOT NULL | EMAIL_ADDRESS |
| phone | TEXT NOT NULL | PHONE_NUMBER |
| npwp | TEXT NOT NULL | NPWP (custom, old format) |
| address | TEXT NOT NULL | LOCATION |

### `invoices`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK (auto) | — |
| invoice_number | TEXT UNIQUE | — |
| customer_id | UUID FK → customers | — |
| vendor_id | UUID FK → vendors | — |
| amount | NUMERIC(15,2) | — |
| tax_amount | NUMERIC(15,2) | — |
| status | TEXT CHECK (paid/unpaid/overdue) | — |
| issue_date | DATE | — |
| due_date | DATE | — |

### `transactions`
| Column | Type | PII Entity |
|---|---|---|
| id | UUID PK (auto) | — |
| invoice_id | UUID FK → invoices | — |
| amount | NUMERIC(15,2) | — |
| bank_account_number | TEXT NOT NULL | IBAN_CODE / custom |
| transaction_date | TIMESTAMPTZ (auto) | — |
| description | TEXT | free-text (may contain PERSON) |
| status | TEXT CHECK (completed/pending/failed) | — |

---

## Verification

```sql
SELECT
  (SELECT COUNT(*) FROM customers)    AS customers,
  (SELECT COUNT(*) FROM vendors)      AS vendors,
  (SELECT COUNT(*) FROM invoices)     AS invoices,
  (SELECT COUNT(*) FROM transactions) AS transactions;
-- Result: { customers: 10, vendors: 5, invoices: 20, transactions: 15 }
```

---

## Source File

Schema is also saved at `supabase/seed.sql` for re-applying if the project is reset.

---

## Status

Complete. All 4 tables exist in Supabase.
