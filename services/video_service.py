"""
services/video_service.py
--------------------------
Frame-based video AI-detection using OpenCV + the existing image model.

Strategy:
  1. Open the video file with OpenCV.
  2. Extract 1 frame every FRAME_INTERVAL (default 30) frames.
  3. Cap at MAX_FRAMES (default 20) to keep response time under ~5 s.
  4. Encode each frame as JPEG bytes and pass to detect_image().
  5. Aggregate: majority vote for prediction, mean for confidence.

No separate video model — all detection is frame-level via image_service.

Environment variables:
  VIDEO_FRAME_INTERVAL  – sample 1 frame every N frames (default: 30)
  VIDEO_MAX_FRAMES      – maximum frames to analyse    (default: 20)
"""
from __future__ import annotations

import logging
import os
from collections import Counter

import cv2
import numpy as np

from services.image_service import detect_image

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config from environment
# ---------------------------------------------------------------------------
FRAME_INTERVAL: int = int(os.getenv("VIDEO_FRAME_INTERVAL", "30"))
MAX_FRAMES:     int = int(os.getenv("VIDEO_MAX_FRAMES", "20"))
MIN_FRAMES:     int = 5   # below this the video is too short to analyse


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
          - prediction:  "Real" or "AI-Generated"
          - confidence:  float in [0.0, 1.0]
          - explanation:  human-readable summary

    Raises:
        ValueError: if the video cannot be opened or has fewer than 5
                    extractable frames.
    """
    # ── 1. Extract frames ─────────────────────────────────────────────────
    frames_jpeg = _extract_frames_as_jpeg(video_path)

    if not frames_jpeg:
        raise ValueError(
            "Could not extract any frames from the video. "
            "The file may be corrupt or in an unsupported codec."
        )

    if len(frames_jpeg) < MIN_FRAMES:
        raise ValueError(
            f"Video too short to analyse — only {len(frames_jpeg)} frame(s) "
            f"could be extracted (minimum {MIN_FRAMES} required)."
        )

    # ── 2. Per-frame inference ────────────────────────────────────────────
    frame_results: list[dict] = []
    for idx, jpeg_bytes in enumerate(frames_jpeg):
        result = detect_image(jpeg_bytes)
        frame_results.append(result)
        logger.debug(
            "Frame %d/%d → %s (%.2f%%)",
            idx + 1,
            len(frames_jpeg),
            result["prediction"],
            result["confidence"] * 100,
        )

    # ── 3. Aggregate ──────────────────────────────────────────────────────
    return _aggregate(frame_results)


# ---------------------------------------------------------------------------
# Frame extraction
# ---------------------------------------------------------------------------

def _extract_frames_as_jpeg(video_path: str) -> list[bytes]:
    """
    Open a video with OpenCV and return sampled frames as JPEG byte-strings.

    Returns at most MAX_FRAMES entries, one every FRAME_INTERVAL frames.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logger.error("OpenCV could not open video: %s", video_path)
        return []

    frames: list[bytes] = []
    frame_index = 0

    while len(frames) < MAX_FRAMES:
        ret, bgr_frame = cap.read()
        if not ret:
            break  # end of video

        if frame_index % FRAME_INTERVAL == 0:
            # Encode BGR frame as JPEG bytes
            success, buffer = cv2.imencode(".jpg", bgr_frame)
            if success:
                frames.append(buffer.tobytes())
                logger.debug("Captured frame at index %d", frame_index)

        frame_index += 1

    cap.release()
    logger.info(
        "Extracted %d frame(s) from %d total video frames "
        "(interval=%d, max=%d).",
        len(frames), frame_index, FRAME_INTERVAL, MAX_FRAMES,
    )
    return frames


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------

def _aggregate(results: list[dict]) -> dict:
    """
    Combine per-frame results into a single clip-level dict.

    Strategy:
      - prediction: majority vote (ties → AI-Generated conservatively)
      - confidence: arithmetic mean across all frames
    """
    total = len(results)

    # Count votes
    votes: Counter[str] = Counter(r["prediction"] for r in results)
    ai_count = sum(
        1 for r in results
        if "ai" in r["prediction"].lower() or "generated" in r["prediction"].lower()
    )
    real_count = total - ai_count

    # Majority vote — break ties conservatively (AI-Generated wins)
    if ai_count >= real_count:
        prediction = "AI-Generated"
    else:
        prediction = "Real"

    # Average confidence
    mean_conf = round(sum(r["confidence"] for r in results) / total, 4)

    explanation = (
        f"Analyzed {total} frames. "
        f"{ai_count} flagged as AI-generated."
    )

    return {
        "prediction": prediction,
        "confidence": mean_conf,
        "explanation": explanation,
    }
