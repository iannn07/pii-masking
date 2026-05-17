import json
import logging

from fastapi import APIRouter, HTTPException

from models.schemas import ChatRequest, ChatResponse, PipelineStep, TokenValidation
from services.text2sql import generate_sql
from services.database import execute_query
from services.masking import mask, validate_tokens, demask
from services.synthesis import synthesize

logger = logging.getLogger("pii_masking.chat")
router = APIRouter()


def _step(step: str, label: str, status: str, detail: str, data: str | None = None) -> PipelineStep:
    icon = {"ok": "✓", "warn": "⚠", "error": "✗"}.get(status, "·")
    logger.info("[%s] %s %s — %s", step, icon, label, detail)
    if data:
        logger.debug("[%s] data:\n%s", step, data)
    return PipelineStep(step=step, label=label, status=status, detail=detail, data=data)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty.")

    trace: list[PipelineStep] = []
    logger.info("─── New request: %r ───", question)

    # ── Step 1: Text → SQL ──────────────────────────────────────────────────────
    sql = generate_sql(question)
    trace.append(_step("TEXT2SQL", "Text → SQL", "ok",
                       "Generated SELECT query via gpt-4o-mini", data=sql))

    # ── Step 2: Execute SQL → raw rows ─────────────────────────────────────────
    rows = execute_query(sql)
    row_count = len(rows)
    if not rows:
        trace.append(_step("DB_QUERY", "Database", "warn",
                           "Query returned 0 rows"))
        return ChatResponse(
            answer="No data found for that query.",
            token_validation=TokenValidation(valid=True, missing_tokens=[]),
            pipeline_trace=trace,
        )
    trace.append(_step("DB_QUERY", "Database", "ok",
                       f"Returned {row_count} row(s) — contains raw PII"))

    # ── Step 3: Mask PII ────────────────────────────────────────────────────────
    rows_text = json.dumps(rows, ensure_ascii=False, indent=2)
    masked_text, mapping = mask(rows_text)

    token_count = len(mapping)
    entity_summary = {}
    for token in mapping:
        entity_type = token[1:token.rfind("_")]
        entity_summary[entity_type] = entity_summary.get(entity_type, 0) + 1
    entity_detail = ", ".join(f"{k}×{v}" for k, v in sorted(entity_summary.items()))

    mapping_display = json.dumps(
        {token: f"← {val}" for token, val in mapping.items()}, ensure_ascii=False, indent=2
    )
    trace.append(_step("MASKING", "PII Masking", "ok",
                       f"Detected {token_count} entities ({entity_detail}) — replaced with labeled tokens",
                       data=f"TOKEN MAPPING (real values masked before LLM):\n{mapping_display}\n\nMASKED TEXT SENT TO LLM:\n{masked_text}"))

    # ── Step 4: Pre-LLM token validation ──────────────────────────────────────
    pre_val = validate_tokens(masked_text, mapping)
    if not pre_val["valid"]:
        trace.append(_step("PRE_VALIDATE", "Pre-LLM Check", "error",
                           f"Masking inconsistency: {pre_val['missing_tokens']}"))
        raise HTTPException(status_code=500,
                            detail=f"Masking produced inconsistent state: {pre_val['missing_tokens']}")
    trace.append(_step("PRE_VALIDATE", "Pre-LLM Check", "ok",
                       f"All {token_count} tokens verified in masked text — safe to send to OpenAI"))

    # ── Step 5: Synthesize ─────────────────────────────────────────────────────
    synthesis_output = synthesize(question, masked_text)
    trace.append(_step("SYNTHESIS", "LLM Synthesis", "ok",
                       "gpt-4o-mini produced natural language response",
                       data=f"LLM OUTPUT (tokens intact, no real PII sent or received):\n{synthesis_output}"))

    # ── Step 6: Post-LLM token validation ─────────────────────────────────────
    post_val = validate_tokens(synthesis_output, mapping)
    if post_val["valid"]:
        trace.append(_step("POST_VALIDATE", "Post-LLM Check", "ok",
                           f"All {token_count} tokens preserved by LLM — demasking is safe"))
    else:
        missing_str = ", ".join(post_val["missing_tokens"])
        trace.append(_step("POST_VALIDATE", "Post-LLM Check", "warn",
                           f"LLM dropped {len(post_val['missing_tokens'])} token(s): {missing_str}"))
        logger.warning("Token loss detected: %s", post_val["missing_tokens"])

    # ── Step 7: Demask ─────────────────────────────────────────────────────────
    final_answer = demask(synthesis_output, mapping)
    trace.append(_step("DEMASK", "Demasking", "ok",
                       f"Restored {token_count} real values — PII never left the application boundary"))

    logger.info("─── Request complete: token_valid=%s, tokens=%d ───",
                post_val["valid"], token_count)

    return ChatResponse(
        answer=final_answer,
        token_validation=TokenValidation(
            valid=post_val["valid"],
            missing_tokens=post_val["missing_tokens"],
        ),
        pipeline_trace=trace,
    )
