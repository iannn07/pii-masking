from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


class TokenValidation(BaseModel):
    valid: bool
    missing_tokens: list[str]


class PipelineStep(BaseModel):
    step: str          # e.g. "TEXT2SQL"
    label: str         # human-readable label
    status: str        # "ok" | "warn" | "error"
    detail: str        # one-line summary
    data: str | None = None  # optional artifact (SQL, masked text, mapping dump)


class ChatResponse(BaseModel):
    answer: str
    token_validation: TokenValidation
    pipeline_trace: list[PipelineStep] = []
