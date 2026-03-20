"""
services/image_service.py
--------------------------
AI-image detection using the HuggingFace model:
  Organika/sdxl-detector   (image-classification pipeline)

Uses a Swin Transformer fine-tuned on Wikimedia-SDXL image pairs.
Much more accurate than the older umm-maybe/AI-image-detector for
modern AI generators and real-world photographs.

The pipeline is loaded ONCE at module import time so every request reuses
the same in-memory model.

Public API:
  detect_image(image_bytes: bytes) -> dict
      Returns {"prediction": str, "confidence": float, "explanation": str}

  warm_up() -> None
      Runs a tiny dummy inference to pre-warm the pipeline.
"""
from __future__ import annotations

import io
import logging
import os

import numpy as np
from PIL import Image
from transformers import pipeline as hf_pipeline

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Model loading (once at module level)
# ---------------------------------------------------------------------------
_MODEL_NAME: str = os.getenv("IMAGE_MODEL_NAME", "Organika/sdxl-detector")
_image_pipeline = None  # set below

# Confidence threshold: below this, we report "Uncertain" instead of
# making a definitive Real / AI-Generated call. This prevents borderline
# scores (e.g. 52% "artificial") from being treated as confident verdicts.
_CONFIDENCE_THRESHOLD: float = float(os.getenv("IMAGE_CONFIDENCE_THRESHOLD", "0.65"))


def _load_model():
    """Load the HuggingFace pipeline. Raises RuntimeError on failure."""
    global _image_pipeline
    try:
        logger.info("Loading image-detection model: %s …", _MODEL_NAME)
        _image_pipeline = hf_pipeline(
            task="image-classification",
            model=_MODEL_NAME,
        )
        # Log the model's known labels so we can debug mapping issues
        if hasattr(_image_pipeline.model, "config") and hasattr(
            _image_pipeline.model.config, "id2label"
        ):
            logger.info(
                "Model labels: %s", _image_pipeline.model.config.id2label
            )
        logger.info("Image-detection model loaded ✅  (%s)", _MODEL_NAME)
    except Exception as exc:
        logger.error("❌ Failed to load image model '%s': %s", _MODEL_NAME, exc)
        raise RuntimeError(
            f"Image detection model '{_MODEL_NAME}' failed to load: {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Label normalisation — comprehensive mapping for multiple models
# ---------------------------------------------------------------------------
_LABEL_MAP: dict[str, str] = {
    # umm-maybe/AI-image-detector labels
    "artificial": "AI-Generated",
    "ai-generated": "AI-Generated",
    "ai generated": "AI-Generated",
    # Organika/sdxl-detector labels
    "ai": "AI-Generated",
    # prithivMLmods/Deep-Fake-Detector-v2-Model labels
    "deepfake": "AI-Generated",
    "fake": "AI-Generated",
    # Generic AI labels
    "generated": "AI-Generated",
    "synthetic": "AI-Generated",
    # Real / Human labels
    "human": "Real",
    "real": "Real",
    "realism": "Real",
    "human_generated": "Real",
    "natural": "Real",
    "authentic": "Real",
}


def _normalise_label(raw: str) -> str:
    """Map a raw pipeline label to 'Real' or 'AI-Generated'.

    Falls back to the raw label (title-cased) if no mapping is found,
    but also logs a warning so we can update the map.
    """
    normalised = _LABEL_MAP.get(raw.strip().lower())
    if normalised is None:
        logger.warning(
            "⚠️  Unknown model label '%s' — add it to _LABEL_MAP in image_service.py",
            raw,
        )
        # Best-effort: try to infer from common substrings
        lower = raw.strip().lower()
        if any(k in lower for k in ("fake", "ai", "artificial", "generated", "synthetic")):
            return "AI-Generated"
        if any(k in lower for k in ("real", "human", "natural", "authentic")):
            return "Real"
        return raw.strip().title()
    return normalised


# ---------------------------------------------------------------------------
# Image preprocessing
# ---------------------------------------------------------------------------

def _preprocess_image(pil_image: Image.Image) -> Image.Image:
    """Standardise the image before inference.

    - Convert to RGB (drop alpha / palette issues)
    - Resize extremely large images to a max dimension of 1024 to avoid
      unnecessarily long inference and potential OOM.
    - Apply LANCZOS resampling for high-quality downscaling.
    """
    img = pil_image.convert("RGB")

    # Cap at 1024 px on the longest side to keep inference fast
    max_dim = 1024
    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.LANCZOS)
        logger.info("Resized large image to %s for inference", img.size)

    return img


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_image(image_bytes: bytes) -> dict:
    """Detect if an image was generated by AI."""
    global _image_pipeline
    if _image_pipeline is None:
        _load_model()

    try:
        pil_image = Image.open(io.BytesIO(image_bytes))
        pil_image = _preprocess_image(pil_image)
        results: list[dict] = _image_pipeline(pil_image)

        logger.info("Raw model output: %s", results)

        # Pipeline returns results sorted by score descending
        top = results[0]
        raw_label = top["label"]
        prediction = _normalise_label(raw_label)
        confidence = round(float(top["score"]), 4)

        # ── Confidence thresholding ──────────────────────────────────────
        # If the model is not confident enough, mark as "Uncertain"
        # to avoid false positives (real images flagged as AI).
        if confidence < _CONFIDENCE_THRESHOLD:
            original_prediction = prediction
            prediction = "Uncertain"
            logger.info(
                "Confidence %.4f below threshold %.2f — marking as Uncertain "
                "(original: %s)",
                confidence, _CONFIDENCE_THRESHOLD, original_prediction,
            )

        # Build explanation including runner-up scores
        parts = [
            f"Model '{_MODEL_NAME}' classified this image as '{prediction}' "
            f"with {confidence:.2%} confidence."
        ]
        if confidence < _CONFIDENCE_THRESHOLD:
            parts.append(
                f"(Below {_CONFIDENCE_THRESHOLD:.0%} confidence threshold — "
                f"result is uncertain.)"
            )
        for r in results[1:]:
            parts.append(
                f"{_normalise_label(r['label'])}: {r['score']:.2%}"
            )
        if len(parts) > 1:
            explanation = parts[0] + " " + " | ".join(parts[1:])
        else:
            explanation = parts[0]

        return {
            "prediction": prediction,
            "confidence": confidence,
            "explanation": explanation,
        }

    except Exception as exc:
        logger.error("Image inference failed: %s", exc)
        return {
            "prediction": "unknown",
            "confidence": 0.0,
            "explanation": f"Inference error: {exc}",
        }


# ---------------------------------------------------------------------------
# Warm-up helper (called from main.py lifespan)
# ---------------------------------------------------------------------------

def warm_up() -> None:
    """Trigger the loader + run a tiny dummy inference to pre-cache."""
    global _image_pipeline
    if _image_pipeline is None:
        _load_model()

    logger.info("Warming up image model …")
    # Create a tiny 8×8 solid-colour image
    dummy = Image.fromarray(
        np.full((8, 8, 3), 128, dtype=np.uint8), mode="RGB"
    )
    _image_pipeline(dummy)
    logger.info("Image model warm-up complete ✅")
