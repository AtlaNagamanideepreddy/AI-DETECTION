"""
routers/text.py
----------------
POST /detect/text

Accepts a JSON body with a ``content`` string field (50–10 000 chars),
validates it, runs the AI text detection model, saves the result to
Supabase, and returns a DetectionResult.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, Field

from models.schemas import DetectionResult, ErrorResponse
from services.text_service import detect_text
from utils.database import save_detection
from utils.file_validator import validate_text

logger = logging.getLogger(__name__)
router = APIRouter()


# ---------------------------------------------------------------------------
# Request schema (local to this router)
# ---------------------------------------------------------------------------
class TextDetectionRequest(BaseModel):
    content: str = Field(
        ...,
        min_length=1,
        description="The text to analyse (50–10 000 characters).",
    )


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@router.post(
    "/text",
    response_model=DetectionResult,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid text (too short / too long / empty)"},
        500: {"model": ErrorResponse, "description": "Model inference error"},
    },
    summary="Detect AI-generated text",
    description="Submit 50–10 000 characters of text and receive an AI-generation prediction.",
)
async def detect_text_endpoint(
    body: TextDetectionRequest = Body(...),
) -> DetectionResult:
    """Validate → infer → save to Supabase → respond."""

    # ── 1. Validation ─────────────────────────────────────────────────────
    try:
        validate_text(body.content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ── 2. Log ────────────────────────────────────────────────────────────
    char_count = len(body.content)
    preview = body.content[:80].replace("\n", " ")
    logger.info(
        '📥 Text upload  |  length=%d chars  preview="%s…"',
        char_count,
        preview,
    )

    # ── 3. Run model inference ────────────────────────────────────────────
    try:
        result = detect_text(body.content)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    prediction  = result["prediction"]
    confidence  = result["confidence"]
    explanation = result["explanation"]

    logger.info(
        "🔍 Text result  |  prediction=%s  confidence=%.4f",
        prediction,
        confidence,
    )

    # ── 4. Save to Supabase (non-fatal) ───────────────────────────────────
    try:
        await save_detection(
            file_type="text",
            prediction=prediction,
            confidence=confidence,
            explanation=explanation,
        )
    except Exception as exc:
        logger.warning("Supabase save failed (non-fatal): %s", exc)

    # ── 5. Return DetectionResult ─────────────────────────────────────────
    return DetectionResult(
        prediction=prediction,
        confidence=confidence,
        file_type="text",
        explanation=explanation,
    )
