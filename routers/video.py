"""
routers/video.py
-----------------
POST /detect/video

Accepts a multipart/form-data video upload (MP4, AVI, MOV — max 50 MB),
validates it, saves to a temp file, runs the AI video detection model 
(frame extraction + AI image detection), saves the result to Supabase, 
and returns a DetectionResult.
"""
from __future__ import annotations

import logging
import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile

from models.schemas import DetectionResult, ErrorResponse
from services.video_service import detect_video
from utils.database import save_detection
from utils.file_validator import validate_video

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/video",
    response_model=DetectionResult,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file type or size"},
        500: {"model": ErrorResponse, "description": "Model inference error or video processing error"},
    },
    summary="Detect AI-generated video",
    description=(
        "Upload a video file (MP4, AVI, MOV — max 50 MB) "
        "and receive an AI-generation prediction."
    ),
)
async def detect_video_endpoint(
    file: UploadFile = File(..., description="Video file to analyse"),
) -> DetectionResult:
    """Validate → save temp → infer → save to Supabase → clean up → respond."""

    # ── 1. Validation ─────────────────────────────────────────────────────
    try:
        await validate_video(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ── 2. Read bytes + log ───────────────────────────────────────────────
    raw_bytes = await file.read()
    await file.seek(0)
    size_mb = len(raw_bytes) / 1024 / 1024
    logger.info(
        "📥 Video upload  |  filename=%s  size=%.2f MB  mime=%s",
        file.filename,
        size_mb,
        file.content_type,
    )

    # ── 3. Save to temp file (for OpenCV processing) ──────────────────────
    tmp_path: str | None = None
    try:
        ext = os.path.splitext(file.filename or ".mp4")[1]
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(raw_bytes)
            tmp_path = tmp.name

        logger.info("Temp file created: %s", tmp_path)

        # ── 4. Run model inference ────────────────────────────────────────
        try:
            result = detect_video(tmp_path)
        except ValueError as exc:
            # E.g. video too short, no frames
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            # Model or other unknown error
            raise HTTPException(status_code=500, detail=f"Video analysis error: {str(exc)}") from exc

        prediction  = result["prediction"]
        confidence  = result["confidence"]
        explanation = result["explanation"]

        logger.info(
            "🔍 Video result  |  prediction=%s  confidence=%.4f",
            prediction,
            confidence,
        )

        # ── 5. Save to Supabase (non-fatal) ───────────────────────────────
        try:
            await save_detection(
                file_type="video",
                prediction=prediction,
                confidence=confidence,
                explanation=explanation,
            )
        except Exception as exc:
            logger.warning("Supabase save failed (non-fatal): %s", exc)

        # ── 6. Return DetectionResult ─────────────────────────────────────
        return DetectionResult(
            prediction=prediction,
            confidence=confidence,
            file_type="video",
            explanation=explanation,
        )

    finally:
        # ── 7. Cleanup temp file ──────────────────────────────────────────
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
                logger.debug("Temp file cleaned up: %s", tmp_path)
            except OSError as e:
                logger.error("Failed to clean up temp file %s: %s", tmp_path, e)
