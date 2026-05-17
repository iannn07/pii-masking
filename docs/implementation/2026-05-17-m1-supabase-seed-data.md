# M1 Task: Supabase Seed Data
*2026-05-17 · Milestone 1*

---

## What Was Done

Inserted synthetic Indonesian PII data across all 4 tables directly via `mcp__supabase__execute_sql`. Data is intentionally rich in PII entity types to stress-test the Presidio masking pipeline.

---

## Customers — 10 rows

| Name | NIK | Notes |
|---|---|---|
| Budi Santoso | 3171012345678901 | Jakarta Pusat |
| Siti Rahayu | 3273056701890002 | Bandung |
| Ahmad Fauzi | 3578097805990003 | Surabaya |
| Dewi Kusuma | 3374016209880004 | Semarang |
| Rizky Pratama | 3275081103950005 | Bandung |
| Nurul Hidayah | 3471042507870006 | Yogyakarta |
| Eko Prasetyo | 3578031408920007 | Surabaya |
| Fitri Wulandari | 3201095112960008 | Bogor |
| Hendra Wijaya | 3172030906850009 | Jakarta Utara |
| Indah Permatasari | 3374072811910010 | Semarang |

NIK format: 16 consecutive digits. Regex-only validation (no structural checksum) per design decision OQ-3.

---

## Vendors — 5 rows

| Company | NPWP | Contact |
|---|---|---|
| PT Maju Bersama | 12.345.678.9-012.345 | Agus Setiawan |
| CV Karya Mandiri | 73.456.789.0-123.456 | Rina Oktaviani |
| PT Teknologi Nusantara | 01.234.567.8-901.234 | Dian Purnomo |
| UD Sejahtera Abadi | 56.789.012.3-456.789 | Wahyu Hidayat |
| PT Global Solusi | 89.012.345.6-789.012 | Maya Anggraini |

NPWP format: old pre-2024 `XX.XXX.XXX.X-XXX.XXX` with dots and dash. This avoids regex conflict with NIK (16 consecutive digits). See design decision in `docs/design/2026-05-17-presidio-pii-masking-design.md`.

---

## Invoices — 20 rows

Status breakdown:
- **paid**: INV-2025-001, 002, 004, 007, 010, 013, 017, 019 (8 rows)
- **unpaid**: INV-2025-006, 009, 012, 015, 016, 018 (6 rows)
- **overdue**: INV-2025-003, 005, 008, 011, 014, 020 (6 rows)

Date range: 2025-01-05 to 2025-06-24. All customers and vendors are referenced.

---

## Transactions — 15 rows

Bank account format: IBAN-style `IDxx xxxx xxxx xxxx xxxx xx` — detectable by Presidio's built-in `IbanRecognizer`.

Description fields intentionally include customer names (e.g. `"Payment from Budi Santoso..."`) to test NER detection in free-text fields.

Status breakdown: 7 completed, 4 pending, 4 failed.

---

## Verification Query

```sql
SELECT
  (SELECT COUNT(*) FROM customers)    AS customers,
  (SELECT COUNT(*) FROM vendors)      AS vendors,
  (SELECT COUNT(*) FROM invoices)     AS invoices,
  (SELECT COUNT(*) FROM transactions) AS transactions;
-- { customers: 10, vendors: 5, invoices: 20, transactions: 15 }
```

---

## Status

Complete. All rows inserted and verified.
