import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

_client: OpenAI | None = None

_SYSTEM_PROMPT = """You are a data analyst assistant for an ERP system.
The user asked a question about ERP data. You will be given the relevant data rows with PII replaced by labeled tokens in the format [ENTITY_TYPE_N] (e.g. [PERSON_1], [EMAIL_2], [NIK_1]).

CRITICAL RULES:
1. Preserve every token exactly as given — do not modify, paraphrase, abbreviate, or omit any [LABEL_N] token.
2. Answer the user's question in clear, natural language using the provided data.
3. If the data is empty, say so clearly.
4. Do not invent data not present in the rows.
5. Format numbers with appropriate units (e.g. currency amounts in IDR).
"""


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    return _client


def synthesize(user_question: str, masked_rows: str) -> str:
    """Produce a natural language answer from masked ERP data, preserving all tokens."""
    client = _get_client()
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Question: {user_question}\n\nData:\n{masked_rows}",
            },
        ],
        temperature=0.2,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()
