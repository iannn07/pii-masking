import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

_client: OpenAI | None = None

_SCHEMA = """
You are a SQL expert for a PostgreSQL ERP database. Generate a single SELECT query based on the user's question.

Schema:
  customers(id UUID, name TEXT, email TEXT, phone TEXT, nik TEXT, address TEXT, created_at TIMESTAMPTZ)
  vendors(id UUID, company_name TEXT, contact_name TEXT, email TEXT, phone TEXT, npwp TEXT, address TEXT)
  invoices(id UUID, invoice_number TEXT, customer_id UUID, vendor_id UUID, amount NUMERIC, tax_amount NUMERIC, status TEXT CHECK('paid','unpaid','overdue'), issue_date DATE, due_date DATE)
  transactions(id UUID, invoice_id UUID, amount NUMERIC, bank_account_number TEXT, transaction_date TIMESTAMPTZ, description TEXT, status TEXT CHECK('completed','pending','failed'))

Foreign keys:
  invoices.customer_id -> customers.id
  invoices.vendor_id -> vendors.id
  transactions.invoice_id -> invoices.id

Rules:
  - Output ONLY the SQL query, no explanation, no markdown, no code fences.
  - Use SELECT only. Never use DROP, INSERT, UPDATE, DELETE, TRUNCATE, or any DDL.
  - Always add LIMIT 50 unless the user asks for a specific number.
  - Use table aliases for clarity in JOINs.
  - Return only columns relevant to the question.
"""


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    return _client


def generate_sql(user_question: str) -> str:
    """Convert a natural language ERP question to a SELECT SQL query."""
    client = _get_client()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": _SCHEMA},
            {"role": "user", "content": user_question},
        ],
        temperature=0,
        max_tokens=512,
    )
    sql = response.choices[0].message.content.strip()
    # Strip accidental markdown fences
    if sql.startswith("```"):
        lines = sql.split("\n")
        sql = "\n".join(line for line in lines if not line.startswith("```")).strip()
    # Strip trailing semicolon — Supabase execute_sql wraps the query in a subquery
    sql = sql.rstrip().rstrip(";").strip()
    return sql
