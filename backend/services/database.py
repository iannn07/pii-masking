import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()


def _get_client() -> Client:
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    return create_client(url, key)


def execute_query(sql: str) -> list[dict]:
    """Execute a SELECT query via the execute_sql Postgres RPC function.

    Raw SQL is passed to a SECURITY DEFINER function in Supabase that
    enforces SELECT-only access. Returns a list of row dicts.
    """
    client = _get_client()
    response = client.rpc("execute_sql", {"query": sql}).execute()
    data = response.data
    if data is None:
        return []
    # RPC returns json_agg result — already a list of dicts
    if isinstance(data, list):
        return data
    return data if isinstance(data, list) else []
