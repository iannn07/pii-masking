-- Presidio PII Masking POC — Mock ERP Schema + Synthetic Seed Data
-- Apply via Supabase MCP (apply_migration) or SQL Editor.

-- ============================================================
-- SCHEMA
-- ============================================================

CREATE TABLE IF NOT EXISTS customers (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name       TEXT NOT NULL,         -- PERSON
  email      TEXT NOT NULL,         -- EMAIL_ADDRESS
  phone      TEXT NOT NULL,         -- PHONE_NUMBER
  nik        TEXT NOT NULL,         -- NIK (16 consecutive digits)
  address    TEXT NOT NULL,         -- LOCATION
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS vendors (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  company_name TEXT NOT NULL,       -- ORG
  contact_name TEXT NOT NULL,       -- PERSON
  email        TEXT NOT NULL,       -- EMAIL_ADDRESS
  phone        TEXT NOT NULL,       -- PHONE_NUMBER
  npwp         TEXT NOT NULL,       -- NPWP old format: XX.XXX.XXX.X-XXX.XXX
  address      TEXT NOT NULL        -- LOCATION
);

CREATE TABLE IF NOT EXISTS invoices (
  id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  invoice_number TEXT NOT NULL UNIQUE,
  customer_id    UUID REFERENCES customers(id),
  vendor_id      UUID REFERENCES vendors(id),
  amount         NUMERIC(15,2) NOT NULL,
  tax_amount     NUMERIC(15,2) NOT NULL,
  status         TEXT NOT NULL CHECK (status IN ('paid', 'unpaid', 'overdue')),
  issue_date     DATE NOT NULL,
  due_date       DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  invoice_id          UUID REFERENCES invoices(id),
  amount              NUMERIC(15,2) NOT NULL,
  bank_account_number TEXT NOT NULL,     -- IBAN_CODE / custom
  transaction_date    TIMESTAMPTZ DEFAULT NOW(),
  description         TEXT,              -- free-text, may contain PII
  status              TEXT NOT NULL CHECK (status IN ('completed', 'pending', 'failed'))
);

-- RPC helper for raw SELECT execution (used by backend/services/database.py)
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

-- ============================================================
-- SEED DATA — Customers (10 rows, Indonesian PII)
-- ============================================================

INSERT INTO customers (name, email, phone, nik, address) VALUES
  ('Budi Santoso',      'budi.santoso@gmail.com',      '+62 812 3456 7890', '3171012345678901', 'Jl. Sudirman No. 12, Jakarta Pusat'),
  ('Siti Rahayu',       'siti.rahayu@yahoo.com',       '+62 821 9876 5432', '3273056701890002', 'Jl. Gatot Subroto No. 45, Bandung'),
  ('Ahmad Fauzi',       'ahmad.fauzi@outlook.com',     '+62 813 1122 3344', '3578097805990003', 'Jl. Pahlawan No. 7, Surabaya'),
  ('Dewi Kusuma',       'dewi.kusuma@email.com',        '+62 815 5566 7788', '3374016209880004', 'Jl. Diponegoro No. 88, Semarang'),
  ('Rizky Pratama',     'rizky.pratama@gmail.com',     '+62 822 4433 2211', '3275081103950005', 'Jl. Asia Afrika No. 3, Bandung'),
  ('Nurul Hidayah',     'nurul.hidayah@email.com',     '+62 811 7788 9900', '3471042507870006', 'Jl. Malioboro No. 56, Yogyakarta'),
  ('Eko Prasetyo',      'eko.prasetyo@gmail.com',      '+62 817 2233 4455', '3578031408920007', 'Jl. Pemuda No. 19, Surabaya'),
  ('Fitri Wulandari',   'fitri.wulandari@yahoo.com',   '+62 819 6677 8899', '3201095112960008', 'Jl. Raya Bogor No. 101, Bogor'),
  ('Hendra Wijaya',     'hendra.wijaya@outlook.com',   '+62 856 1234 5678', '3172030906850009', 'Jl. Thamrin No. 34, Jakarta Utara'),
  ('Indah Permatasari', 'indah.permatasari@gmail.com', '+62 878 9900 1122', '3374072811910010', 'Jl. Imam Bonjol No. 77, Semarang');

-- ============================================================
-- SEED DATA — Vendors (5 rows)
-- ============================================================

INSERT INTO vendors (company_name, contact_name, email, phone, npwp, address) VALUES
  ('PT Maju Bersama',        'Agus Setiawan',  'agus@majubersama.co.id',   '+62 21 5550 1234',  '12.345.678.9-012.345', 'Jl. Industri No. 5, Kawasan EJIP, Bekasi'),
  ('CV Karya Mandiri',       'Rina Oktaviani', 'rina@karyamandiri.com',    '+62 22 5551 5678',  '73.456.789.0-123.456', 'Jl. Soekarno Hatta No. 88, Bandung'),
  ('PT Teknologi Nusantara', 'Dian Purnomo',   'dian@teknusinusa.com',     '+62 31 5552 9012',  '01.234.567.8-901.234', 'Jl. Raya Darmo No. 22, Surabaya'),
  ('UD Sejahtera Abadi',     'Wahyu Hidayat',  'wahyu@sejahteraabadi.com', '+62 274 5553 3456', '56.789.012.3-456.789', 'Jl. Kaliurang No. 14, Yogyakarta'),
  ('PT Global Solusi',       'Maya Anggraini', 'maya@globalsolusi.id',     '+62 21 5554 7890',  '89.012.345.6-789.012', 'Jl. Sudirman Kav. 52, Jakarta Selatan');

-- ============================================================
-- SEED DATA — Invoices (20 rows, mixed statuses)
-- ============================================================

INSERT INTO invoices (invoice_number, customer_id, vendor_id, amount, tax_amount, status, issue_date, due_date)
SELECT
  inv.invoice_number,
  c.id AS customer_id,
  v.id AS vendor_id,
  inv.amount, inv.tax_amount, inv.status, inv.issue_date::date, inv.due_date::date
FROM (VALUES
  ('INV-2025-001', 'Budi Santoso',      'PT Maju Bersama',        15000000.00, 1650000.00, 'paid',    '2025-01-05', '2025-02-04'),
  ('INV-2025-002', 'Siti Rahayu',       'CV Karya Mandiri',        8750000.00,  962500.00, 'paid',    '2025-01-12', '2025-02-11'),
  ('INV-2025-003', 'Ahmad Fauzi',       'PT Teknologi Nusantara', 22000000.00, 2420000.00, 'overdue', '2025-01-20', '2025-02-19'),
  ('INV-2025-004', 'Dewi Kusuma',       'UD Sejahtera Abadi',      5500000.00,  605000.00, 'paid',    '2025-02-01', '2025-03-03'),
  ('INV-2025-005', 'Rizky Pratama',     'PT Global Solusi',       31000000.00, 3410000.00, 'overdue', '2025-02-10', '2025-03-12'),
  ('INV-2025-006', 'Nurul Hidayah',     'PT Maju Bersama',         9200000.00, 1012000.00, 'unpaid',  '2025-02-15', '2025-03-17'),
  ('INV-2025-007', 'Eko Prasetyo',      'CV Karya Mandiri',       17500000.00, 1925000.00, 'paid',    '2025-03-01', '2025-03-31'),
  ('INV-2025-008', 'Fitri Wulandari',   'PT Teknologi Nusantara',  4300000.00,  473000.00, 'overdue', '2025-03-05', '2025-04-04'),
  ('INV-2025-009', 'Hendra Wijaya',     'UD Sejahtera Abadi',     28000000.00, 3080000.00, 'unpaid',  '2025-03-15', '2025-04-14'),
  ('INV-2025-010', 'Indah Permatasari', 'PT Global Solusi',       12500000.00, 1375000.00, 'paid',    '2025-03-20', '2025-04-19'),
  ('INV-2025-011', 'Budi Santoso',      'CV Karya Mandiri',        6800000.00,  748000.00, 'overdue', '2025-04-01', '2025-05-01'),
  ('INV-2025-012', 'Siti Rahayu',       'PT Teknologi Nusantara', 19000000.00, 2090000.00, 'unpaid',  '2025-04-10', '2025-05-10'),
  ('INV-2025-013', 'Ahmad Fauzi',       'UD Sejahtera Abadi',      3750000.00,  412500.00, 'paid',    '2025-04-15', '2025-05-15'),
  ('INV-2025-014', 'Dewi Kusuma',       'PT Global Solusi',       45000000.00, 4950000.00, 'overdue', '2025-04-20', '2025-05-20'),
  ('INV-2025-015', 'Rizky Pratama',     'PT Maju Bersama',        11200000.00, 1232000.00, 'unpaid',  '2025-05-01', '2025-05-31'),
  ('INV-2025-016', 'Nurul Hidayah',     'CV Karya Mandiri',        7600000.00,  836000.00, 'unpaid',  '2025-05-05', '2025-06-04'),
  ('INV-2025-017', 'Eko Prasetyo',      'PT Teknologi Nusantara', 33000000.00, 3630000.00, 'paid',    '2025-05-10', '2025-06-09'),
  ('INV-2025-018', 'Fitri Wulandari',   'UD Sejahtera Abadi',      9900000.00, 1089000.00, 'unpaid',  '2025-05-15', '2025-06-14'),
  ('INV-2025-019', 'Hendra Wijaya',     'PT Global Solusi',       16400000.00, 1804000.00, 'paid',    '2025-05-20', '2025-06-19'),
  ('INV-2025-020', 'Indah Permatasari', 'PT Maju Bersama',        24000000.00, 2640000.00, 'overdue', '2025-05-25', '2025-06-24')
) AS inv(invoice_number, customer_name, vendor_name, amount, tax_amount, status, issue_date, due_date)
JOIN customers c ON c.name = inv.customer_name
JOIN vendors   v ON v.company_name = inv.vendor_name;

-- ============================================================
-- SEED DATA — Transactions (15 rows)
-- ============================================================

INSERT INTO transactions (invoice_id, amount, bank_account_number, transaction_date, description, status)
SELECT
  i.id,
  tx.amount,
  tx.bank_account_number,
  tx.transaction_date::timestamptz,
  tx.description,
  tx.status
FROM (VALUES
  ('INV-2025-001', 16650000.00, 'ID12 3456 7890 1234 5678 90', '2025-02-04 10:30:00+07', 'Payment from Budi Santoso for services rendered in January 2025.', 'completed'),
  ('INV-2025-002',  9712500.00, 'ID23 4567 8901 2345 6789 01', '2025-02-11 14:15:00+07', 'Transfer received from Siti Rahayu, invoice INV-2025-002 cleared.', 'completed'),
  ('INV-2025-003', 24420000.00, 'ID34 5678 9012 3456 7890 12', '2025-02-20 09:00:00+07', 'Partial payment from Ahmad Fauzi — remainder overdue.', 'pending'),
  ('INV-2025-004',  6105000.00, 'ID45 6789 0123 4567 8901 23', '2025-03-03 11:45:00+07', 'Full settlement by Dewi Kusuma via BCA transfer.', 'completed'),
  ('INV-2025-005', 34410000.00, 'ID56 7890 1234 5678 9012 34', '2025-03-14 16:00:00+07', 'Rizky Pratama — overdue payment, penalty applied.', 'failed'),
  ('INV-2025-006',  9200000.00, 'ID67 8901 2345 6789 0123 45', '2025-03-17 08:20:00+07', 'Invoice from Nurul Hidayah pending bank confirmation.', 'pending'),
  ('INV-2025-007', 19425000.00, 'ID78 9012 3456 7890 1234 56', '2025-03-31 13:10:00+07', 'Full payment by Eko Prasetyo. Reference: TXN-EPR-2025031.', 'completed'),
  ('INV-2025-008',  4773000.00, 'ID89 0123 4567 8901 2345 67', '2025-04-04 10:55:00+07', 'Fitri Wulandari — overdue, collection notice sent.', 'failed'),
  ('INV-2025-009', 28000000.00, 'ID90 1234 5678 9012 3456 78', '2025-04-14 15:30:00+07', 'Hendra Wijaya payment pending — awaiting bank transfer confirmation.', 'pending'),
  ('INV-2025-010', 13875000.00, 'ID01 2345 6789 0123 4567 89', '2025-04-19 09:45:00+07', 'Payment received from Indah Permatasari. INV-2025-010 settled.', 'completed'),
  ('INV-2025-011',  7548000.00, 'ID12 3456 7890 9876 5432 10', '2025-05-02 11:00:00+07', 'Budi Santoso — second invoice overdue. Final reminder issued.', 'failed'),
  ('INV-2025-012', 21090000.00, 'ID23 4567 8901 8765 4321 09', '2025-05-10 14:00:00+07', 'Siti Rahayu payment for INV-2025-012, bank: Mandiri.', 'pending'),
  ('INV-2025-013',  4162500.00, 'ID34 5678 9012 7654 3210 98', '2025-05-15 10:00:00+07', 'Ahmad Fauzi settled INV-2025-013 in full via BNI transfer.', 'completed'),
  ('INV-2025-014', 49950000.00, 'ID45 6789 0123 6543 2109 87', '2025-05-20 16:30:00+07', 'Dewi Kusuma — large invoice overdue. Escalated to finance team.', 'failed'),
  ('INV-2025-015', 12432000.00, 'ID56 7890 1234 5432 1098 76', '2025-05-31 08:00:00+07', 'Rizky Pratama — payment received for INV-2025-015 via CIMB Niaga.', 'completed')
) AS tx(invoice_number, amount, bank_account_number, transaction_date, description, status)
JOIN invoices i ON i.invoice_number = tx.invoice_number;
