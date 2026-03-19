"""
routers/image.py
-----------------
POST /detect/image

Accepts a multipart/form-data image upload (JPEG, PNG, WebP — max 10 MB),
validates it, runs the AI image detection model, saves the result to
Supabase, and returns a DetectionResult.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from models.schemas import DetectionResult, ErrorResponse
from services.image_service import detect_image
from utils.database import save_detection
from utils.file_validator import validate_image

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/image",
    response_model=DetectionResult,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file type or size"},
        500: {"model": ErrorResponse, "description": "Model inference error"},
    },
    summary="Detect AI-generated image",
    description=(
        "Upload an image file (JPEG, PNG, WebP — max 10 MB) "
        "and receive an AI-generation prediction."
    ),
)
async def detect_image_endpoint(
    file: UploadFile = File(..., description="Image file to analyse"),
) -> DetectionResult:
    """Validate → infer → save to Supabase → respond."""

    # ── 1. Validation ─────────────────────────────────────────────────────
    try:
        await validate_image(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ── 2. Read bytes + log ───────────────────────────────────────────────
    raw_bytes = await file.read()
    size_kb = len(raw_bytes) / 1024
    logger.info(
        "📥 Image upload  |  filename=%s  size=%.1f KB  mime=%s",
        file.filename,
        size_kb,
        file.content_type,
    )

    # ── 3. Run model inference ────────────────────────────────────────────
    try:
        result = detect_image(raw_bytes)
    except RuntimeError as exc:
        # Model not loaded
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    prediction  = result["prediction"]
    confidence  = result["confidence"]
    explanation = result["explanation"]

    logger.info(
        "🔍 Image result  |  prediction=%s  confidence=%.4f",
        prediction,
        confidence,
    )

    # ── 4. Save to Supabase (non-blocking — don't fail the response) ─────
    try:
        await save_detection(
            file_type="image",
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
        file_type="image",
        explanation=explanation,
    )
