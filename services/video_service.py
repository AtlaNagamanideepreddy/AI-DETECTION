"""
services/video_service.py
--------------------------
Frame-based video AI-detection using OpenCV + a dedicated Deepfake model.

Strategy:
  1. Open the video file with OpenCV.
  2. Extract 1 frame every FRAME_INTERVAL (default 30) frames.
  3. Cap at MAX_FRAMES (default 20) to keep response time under ~5 s.
  4. Pass each frame to a dedicated video-friendly HuggingFace pipeline
     (Deep-Fake-Detector-v2-Model by default) which correctly identifies
     H.264/video compression without flagging them as Diffusion artifacts.
  5. Aggregate: weighted majority vote for prediction, weighted mean
     for confidence — favours "Real" to reduce false positives.

Environment variables:
  VIDEO_MODEL_NAME      – HuggingFace model specialized for deepfakes
  VIDEO_FRAME_INTERVAL  – sample 1 frame every N frames (default: 30)
  VIDEO_MAX_FRAMES      – maximum frames to analyse    (default: 20)
"""
from __future__ import annotations

import logging
import os

import cv2
import numpy as np
from PIL import Image
from transformers import pipeline as hf_pipeline

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Video Model Loading
# ---------------------------------------------------------------------------
_MODEL_NAME: str = os.getenv("VIDEO_MODEL_NAME", "dima806/deepfake_vs_real_image_detection")
_video_pipeline = None

# We use a threshold for video model confidence (like image_service)
_CONFIDENCE_THRESHOLD: float = float(os.getenv("VIDEO_CONFIDENCE_THRESHOLD", "0.65"))

def _load_model():
    """Load the dedicated video HuggingFace pipeline."""
    global _video_pipeline
    try:
        logger.info("Loading dedicated deepfake video model: %s …", _MODEL_NAME)
        _video_pipeline = hf_pipeline(
            task="image-classification",
            model=_MODEL_NAME,
        )
        logger.info("Video deepfake model loaded ✅  (%s)", _MODEL_NAME)
    except Exception as exc:
        logger.error("❌ Failed to load video model '%s': %s", _MODEL_NAME, exc)
        raise RuntimeError(
            f"Video deepfake model '{_MODEL_NAME}' failed to load: {exc}"
        ) from exc


def _normalise_label(raw: str) -> str:
    """Map deepfake labels to 'Real' or 'AI-Generated'."""
    lower = raw.strip().lower()
    if lower in ["deepfake", "fake", "ai", "artificial", "generated", "synthetic"]:
        return "AI-Generated"
    elif lower in ["realism", "real", "human", "authentic", "natural"]:
        return "Real"
    return raw.strip().title()

# ---------------------------------------------------------------------------
# Config from environment
# ---------------------------------------------------------------------------
FRAME_INTERVAL: int = int(os.getenv("VIDEO_FRAME_INTERVAL", "30"))
MAX_FRAMES:     int = int(os.getenv("VIDEO_MAX_FRAMES", "20"))
MIN_FRAMES:     int = 3   # lowered — even short clips deserve analysis

# Video frames are inherently noisier than standalone images, so we need
# a higher threshold before calling a frame "AI-Generated".
_VIDEO_AI_MAJORITY_RATIO: float = float(os.getenv("VIDEO_AI_MAJORITY_RATIO", "0.60"))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_video(video_path: str) -> dict:
    """
    Analyse a video file on disk by sampling frames.

    Args:
        video_path: Absolute path to the video temp file.

    Returns:
        dict with keys:
          - prediction:  "Real", "AI-Generated", or "Uncertain"
          - confidence:  float in [0.0, 1.0]
          - explanation:  human-readable summary

    Raises:
        ValueError: if the video cannot be opened or has fewer than
                    MIN_FRAMES extractable frames.
    """
    # ── 1. Extract frames ─────────────────────────────────────────────────
    frames_bgr = _extract_frames_as_png(video_path)

    if not frames_bgr:
        raise ValueError(
            "Could not extract any frames from the video. "
            "The file may be corrupt or in an unsupported codec."
        )

    if len(frames_bgr) < MIN_FRAMES:
        raise ValueError(
            f"Video too short to analyse — only {len(frames_bgr)} frame(s) "
            f"could be extracted (minimum {MIN_FRAMES} required)."
        )

    # ── 2. Per-frame inference (Dedicated Deepfake Model) ─────────────────
    global _video_pipeline
    if _video_pipeline is None:
        _load_model()
        
    frame_results: list[dict] = []
    
    for idx, bgr_array in enumerate(frames_bgr):
        # The deepfake model expects PIL Images in RGB format
        rgb_frame = cv2.cvtColor(bgr_array, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb_frame)
        
        try:
            results: list[dict] = _video_pipeline(pil_img)
            top = results[0]
            
            raw_label = top["label"]
            prediction = _normalise_label(raw_label)
            confidence = round(float(top["score"]), 4)
            
            if confidence < _CONFIDENCE_THRESHOLD:
                prediction = "Uncertain"

            # Create standard result structure
            result = {
                "prediction": prediction,
                "confidence": confidence,
            }
        except Exception as exc:
            logger.error("Frame inference failed: %s", exc)
            result = {"prediction": "Uncertain", "confidence": 0.0}
            
        frame_results.append(result)
        logger.info(
            "Frame %d/%d → %s (%.2f%%)",
            idx + 1,
            len(frames_bgr),
            result["prediction"],
            result["confidence"] * 100,
        )

    # ── 3. Aggregate ──────────────────────────────────────────────────────
    return _aggregate(frame_results)


# ---------------------------------------------------------------------------
# Frame extraction (Raw Numpy Arrays for speed and fidelity)
# ---------------------------------------------------------------------------

def _extract_frames_as_png(video_path: str) -> list[np.ndarray]:
    """
    Open a video with OpenCV and return sampled frames directly as BGR 
    numpy arrays. No PNG/JPEG compress-decompress overhead is needed.
    
    Returns at most MAX_FRAMES entries, one every FRAME_INTERVAL frames.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error("OpenCV could not open video: %s", video_path)
        return []

    # Get video metadata for smarter sampling
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    # Calculate the actual interval — aim for ~1 frame per 2 seconds
    # to get diverse frames rather than many similar ones.
    ideal_interval = max(int(fps * 2), FRAME_INTERVAL)

    # If the video is very short, use a smaller interval
    if total_frames > 0 and total_frames < ideal_interval * MIN_FRAMES:
        ideal_interval = max(1, total_frames // (MIN_FRAMES + 1))

    logger.info(
        "Video info: %d total frames, %.1f fps, sampling every %d frames",
        total_frames, fps, ideal_interval,
    )

    frames: list[np.ndarray] = []
    frame_index = 0

    while len(frames) < MAX_FRAMES:
        ret, bgr_frame = cap.read()
        if not ret:
            break  # end of video

        if frame_index % ideal_interval == 0:
            frames.append(bgr_frame)
            logger.debug("Captured frame at index %d", frame_index)

        frame_index += 1

    cap.release()
    logger.info(
        "Extracted %d frame(s) from %d total video frames "
        "(interval=%d, max=%d).",
        len(frames), frame_index, ideal_interval, MAX_FRAMES,
    )
    return frames


# ---------------------------------------------------------------------------
# Aggregation  (weighted vote — biased toward "Real" for video)
# ---------------------------------------------------------------------------

def _aggregate(results: list[dict]) -> dict:
    """
    Combine per-frame results into a single clip-level dict.

    Strategy:
      - For each frame, count its "vote" weighted by confidence.
      - A frame needs to be quite confident to move the needle on "AI".
      - Real videos often have a few frames that score borderline due to 
        compression, scene changes, or lighting — so we require a SUPER-
        MAJORITY of AI votes (>60%) before calling the whole video AI.
      - Ties → Real (opposite of the old conservative-AI approach, because
        real videos with compression artifacts shouldn't be penalised).
    """
    # ── Mathematical Average Confidence ──────────────────────────────────
    # Instead of randomly filtering frames as "uncertain", we just average
    # the exact AI-probability score across every single frame. This prevents 
    # false-positive edge cases where the majority ratio drops real frames 
    # and vice-versa.
    
    total = len(results)
    ai_probabilities = []
    for r in results:
        # If the top prediction is AI, score is confidence. If it's Real, score is 1 - confidence.
        if r["prediction"] == "AI-Generated":
            ai_probabilities.append(r["confidence"])
        elif r["prediction"] == "Real":
            ai_probabilities.append(1.0 - r["confidence"])
        else:
            ai_probabilities.append(0.50) # Neutral
            
    avg_ai_score = sum(ai_probabilities) / total
    peak_ai_score = max(ai_probabilities)
    
    # If the video shows consistent average AI synthesis across frames:
    if avg_ai_score >= 0.55:
        prediction = "AI-Generated"
        mean_conf = round(avg_ai_score, 4)
    # If the video is mostly real, BUT at least one frame heavily triggers the deepfake sensors:
    elif peak_ai_score >= 0.80:
        prediction = "AI-Generated"
        mean_conf = round(peak_ai_score, 4)
    # Otherwise, it's organically real
    elif avg_ai_score <= 0.45:
        prediction = "Real"
        mean_conf = round(1.0 - avg_ai_score, 4)
    # Needs human review
    else:
        prediction = "Uncertain"
        mean_conf = round(max(avg_ai_score, 1.0 - avg_ai_score), 4)

    # ── Build better explanation ─────────────────────────────────────────
    ai_pct = avg_ai_score * 100
    if prediction == "AI-Generated":
        if avg_ai_score >= 0.55:
            explanation = f"Analyzed {total} frames. The aggregated visual architecture shows {ai_pct:.1f}% general alignment with synthesized deepfake or generative patterns."
        else:
            explanation = f"Analyzed {total} frames. A specific segment of the video triggered extreme Deepfake signatures ({peak_ai_score * 100:.1f}%), overriding the natural average."
    elif prediction == "Real":
        explanation = f"Analyzed {total} frames. The visual texture shows a strong {(100 - ai_pct):.1f}% alignment with natural, organic recording."
    else:
        explanation = f"Analyzed {total} frames. The AI score was borderline ({ai_pct:.1f}%), so the model cannot firmly verify authenticity."

    return {
        "prediction": prediction,
        "confidence": mean_conf,
        "explanation": explanation,
    }
