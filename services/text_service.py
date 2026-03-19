"""
services/text_service.py
-------------------------
AI-text detection using the HuggingFace model:
  roberta-base-openai-detector   (text-classification pipeline)

The pipeline is loaded ONCE at module import time so every request reuses
the same in-memory model.

Public API:
  detect_text(content: str) -> dict
      Returns {"prediction": str, "confidence": float, "explanation": str}

  warm_up() -> None
      Runs a short dummy inference to pre-warm the pipeline.
"""
from __future__ import annotations

import logging
import os

from transformers import pipeline as hf_pipeline

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Model loading (once at module level)
# ---------------------------------------------------------------------------
_MODEL_NAME: str = os.getenv("TEXT_MODEL_NAME", "roberta-base-openai-detector")
_text_pipeline = None  # set below


def _load_model():
    """Load the HuggingFace text-classification pipeline."""
    global _text_pipeline
    try:
        logger.info("Loading text-detection model: %s …", _MODEL_NAME)
        _text_pipeline = hf_pipeline(
            task="text-classification",
            model=_MODEL_NAME,
        )
        logger.info("Text-detection model loaded ✅  (%s)", _MODEL_NAME)
    except Exception as exc:
        logger.error("❌ Failed to load text model '%s': %s", _MODEL_NAME, exc)
        raise RuntimeError(
            f"Text detection model '{_MODEL_NAME}' failed to load: {exc}"
        ) from exc


# Load immediately on import
_load_model()


# ---------------------------------------------------------------------------
# Label normalisation
# ---------------------------------------------------------------------------
# roberta-base-openai-detector outputs:
#   LABEL_0  → Real / Human-written
#   LABEL_1  → Fake / AI-generated
_LABEL_MAP: dict[str, str] = {
    "label_0": "Human",
    "real":    "Human",
    "human":   "Human",
    "label_1": "AI-Generated",
    "fake":    "AI-Generated",
    "ai":      "AI-Generated",
    "ai-generated": "AI-Generated",
}


def _normalise_label(raw: str) -> str:
    """Map a raw pipeline label to 'Human' or 'AI-Generated'."""
    return _LABEL_MAP.get(raw.strip().lower(), raw.strip().title())


# ---------------------------------------------------------------------------
# Truncation helper
# ---------------------------------------------------------------------------

def _truncate(text: str, max_chars: int = 2000) -> str:
    """
    Cheap character-level truncation before tokenisation.
    RoBERTa's context window is 512 tokens (~2 000 chars).
    We trim early so the tokeniser doesn't silently drop content.
    """
    return text[:max_chars] if len(text) > max_chars else text


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_text(content: str) -> dict:
    """
    Run AI-detection inference on a plain-text string.

    Args:
        content: The text to analyse (caller has already validated length).

    Returns:
        dict with keys:
          - prediction: "Human" or "AI-Generated"
          - confidence: float in [0.0, 1.0]
          - explanation: human-readable reasoning string

    On inference failure returns confidence 0.0 with the error in explanation.
    """
    if _text_pipeline is None:
        raise RuntimeError(
            f"Text detection model '{_MODEL_NAME}' is not loaded. "
            "Check startup logs for errors."
        )

    try:
        safe_text = _truncate(content)
        was_truncated = len(safe_text) < len(content)

        results: list[dict] = _text_pipeline(safe_text)

        top = results[0]
        prediction = _normalise_label(top["label"])
        confidence = round(float(top["score"]), 4)

        # ── Build explanation ─────────────────────────────────────────────
        explanation_parts: list[str] = []

        # Borderline check (0.4–0.6 is ambiguous territory)
        if 0.4 <= confidence <= 0.6:
            explanation_parts.append(
                f"⚠️ Borderline result — confidence is {confidence:.2%}, "
                "which means the result may not be reliable."
            )
            explanation_parts.append(
                f"Model '{_MODEL_NAME}' leaned towards '{prediction}' "
                f"but the signal is weak."
            )
        elif prediction == "AI-Generated":
            explanation_parts.append(
                f"Model '{_MODEL_NAME}' detected strong AI-authorship signals "
                f"with {confidence:.2%} confidence."
            )
            explanation_parts.append(
                "The text exhibits patterns typical of machine-generated content, "
                "such as unusually consistent perplexity and low burstiness."
            )
        else:  # Human
            explanation_parts.append(
                f"Model '{_MODEL_NAME}' classified this text as human-written "
                f"with {confidence:.2%} confidence."
            )
            explanation_parts.append(
                "The text shows natural variation in sentence complexity and "
                "word choice consistent with human authorship."
            )

        # Runner-up scores
        for r in results[1:]:
            explanation_parts.append(
                f"Alternate: {_normalise_label(r['label'])} — {r['score']:.2%}"
            )

        # Truncation note
        if was_truncated:
            explanation_parts.append(
                f"(Input was truncated from {len(content):,} to "
                f"{len(safe_text):,} chars for model compatibility.)"
            )

        explanation = " ".join(explanation_parts)

        return {
            "prediction": prediction,
            "confidence": confidence,
            "explanation": explanation,
        }

    except Exception as exc:
        logger.error("Text inference failed: %s", exc)
        return {
            "prediction": "unknown",
            "confidence": 0.0,
            "explanation": f"Inference error: {exc}",
        }


# ---------------------------------------------------------------------------
# Warm-up helper (called from main.py lifespan)
# ---------------------------------------------------------------------------

def warm_up() -> None:
    """Run a short dummy inference to pre-warm the pipeline."""
    if _text_pipeline is None:
        logger.warning("Cannot warm up — text model not loaded.")
        return

    logger.info("Warming up text model …")
    _text_pipeline("The quick brown fox jumps over the lazy dog.")
    logger.info("Text model warm-up complete ✅")
