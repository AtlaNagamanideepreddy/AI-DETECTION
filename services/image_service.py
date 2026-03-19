"""
services/image_service.py
--------------------------
AI-image detection using the HuggingFace model:
  umm-maybe/AI-image-detector   (image-classification pipeline)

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
_MODEL_NAME: str = os.getenv("IMAGE_MODEL_NAME", "umm-maybe/AI-image-detector")
_image_pipeline = None  # set below


def _load_model():
    """Load the HuggingFace pipeline. Raises RuntimeError on failure."""
    global _image_pipeline
    try:
        logger.info("Loading image-detection model: %s …", _MODEL_NAME)
        _image_pipeline = hf_pipeline(
            task="image-classification",
            model=_MODEL_NAME,
        )
        logger.info("Image-detection model loaded ✅  (%s)", _MODEL_NAME)
    except Exception as exc:
        logger.error("❌ Failed to load image model '%s': %s", _MODEL_NAME, exc)
        raise RuntimeError(
            f"Image detection model '{_MODEL_NAME}' failed to load: {exc}"
        ) from exc


# Load immediately on import
_load_model()


# ---------------------------------------------------------------------------
# Label normalisation
# ---------------------------------------------------------------------------
_LABEL_MAP: dict[str, str] = {
    "artificial": "AI-Generated",
    "ai-generated": "AI-Generated",
    "ai generated": "AI-Generated",
    "human": "Real",
    "real": "Real",
    "human_generated": "Real",
}


def _normalise_label(raw: str) -> str:
    """Map a raw pipeline label to 'Real' or 'AI-Generated'."""
    return _LABEL_MAP.get(raw.strip().lower(), raw.strip().title())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_image(image_bytes: bytes) -> dict:
    """
    Run AI-detection inference on raw image bytes.

    Args:
        image_bytes: Raw file bytes of the uploaded image.

    Returns:
        dict with keys:
          - prediction: "Real" or "AI-Generated"
          - confidence: float in [0.0, 1.0]
          - explanation: human-readable description

    On inference failure returns confidence 0.0 with the error in explanation.
    """
    if _image_pipeline is None:
        raise RuntimeError(
            f"Image detection model '{_MODEL_NAME}' is not loaded. "
            "Check startup logs for errors."
        )

    try:
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        results: list[dict] = _image_pipeline(pil_image)

        # Pipeline returns results sorted by score descending
        top = results[0]
        prediction = _normalise_label(top["label"])
        confidence = round(float(top["score"]), 4)

        # Build explanation including runner-up scores
        parts = [
            f"Model '{_MODEL_NAME}' classified this image as '{prediction}' "
            f"with {confidence:.2%} confidence."
        ]
        for r in results[1:]:
            parts.append(
                f"{_normalise_label(r['label'])}: {r['score']:.2%}"
            )
        if len(parts) > 1:
            explanation = parts[0] + " Other scores — " + ", ".join(parts[1:]) + "."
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
    """Run a tiny dummy inference to pre-warm the pipeline and JIT paths."""
    if _image_pipeline is None:
        logger.warning("Cannot warm up — image model not loaded.")
        return

    logger.info("Warming up image model …")
    # Create a tiny 8×8 solid-colour image
    dummy = Image.fromarray(
        np.full((8, 8, 3), 128, dtype=np.uint8), mode="RGB"
    )
    _image_pipeline(dummy)
    logger.info("Image model warm-up complete ✅")
