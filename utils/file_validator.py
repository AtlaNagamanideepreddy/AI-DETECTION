"""
utils/file_validator.py
-----------------------
File and text validation utilities for the AI Detection API.

Each function raises a **ValueError** with a clear, user-facing message when
the content violates size / type constraints.  Routers catch ValueError and
map it to an HTTP 400 response.

Allowed types (per the user spec):
  Image → jpg, jpeg, png, webp         (max 10 MB)
  Video → mp4, avi, mov                (max 50 MB)
  Text  → plain string                 (min 50 chars, max 10 000 chars)
"""
from __future__ import annotations

import os
import logging
from fastapi import UploadFile

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Size limits
# ---------------------------------------------------------------------------
IMAGE_MAX_BYTES: int = int(os.getenv("MAX_IMAGE_SIZE_MB", "10")) * 1024 * 1024
VIDEO_MAX_BYTES: int = int(os.getenv("MAX_VIDEO_SIZE_MB", "50")) * 1024 * 1024
TEXT_MAX_CHARS:  int = int(os.getenv("MAX_TEXT_CHARS", "10000"))
TEXT_MIN_CHARS:  int = 50

# ---------------------------------------------------------------------------
# Allowed MIME types  (narrowed to the exact types specified)
# ---------------------------------------------------------------------------
ALLOWED_IMAGE_MIME_TYPES: frozenset[str] = frozenset(
    {
        "image/jpeg",    # .jpg / .jpeg
        "image/png",     # .png
        "image/webp",    # .webp
    }
)

ALLOWED_IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".webp"}
)

ALLOWED_VIDEO_MIME_TYPES: frozenset[str] = frozenset(
    {
        "video/mp4",           # .mp4
        "video/x-msvideo",     # .avi
        "video/quicktime",     # .mov
    }
)

ALLOWED_VIDEO_EXTENSIONS: frozenset[str] = frozenset(
    {".mp4", ".avi", ".mov"}
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_ext(filename: str | None) -> str:
    """Return the lowercased file extension (e.g. '.jpg') or ''."""
    if not filename:
        return ""
    _, ext = os.path.splitext(filename)
    return ext.lower()


async def _read_size(file: UploadFile) -> int:
    """Read the entire file to measure byte-length, then rewind to 0."""
    content = await file.read()
    await file.seek(0)
    return len(content)


# ---------------------------------------------------------------------------
# Image validator
# ---------------------------------------------------------------------------
async def validate_image(file: UploadFile) -> None:
    """
    Validate an uploaded image.

    Checks (in order):
      1. File extension is one of .jpg, .jpeg, .png, .webp
      2. MIME type matches the allowed set
      3. File size ≤ 10 MB

    Raises:
        ValueError with a descriptive message on any violation.
    """
    ext = _get_ext(file.filename)
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported image extension '{ext}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}"
        )

    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type not in ALLOWED_IMAGE_MIME_TYPES:
        raise ValueError(
            f"Unsupported image MIME type '{content_type}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_IMAGE_MIME_TYPES))}"
        )

    size = await _read_size(file)
    if size == 0:
        raise ValueError("Uploaded image file is empty (0 bytes).")

    if size > IMAGE_MAX_BYTES:
        raise ValueError(
            f"Image too large ({size / 1024 / 1024:.2f} MB). "
            f"Maximum allowed: {IMAGE_MAX_BYTES // 1024 // 1024} MB."
        )

    logger.info(
        "Image validated ✓  ext=%s  mime=%s  size=%.2f KB",
        ext, content_type, size / 1024,
    )


# ---------------------------------------------------------------------------
# Video validator
# ---------------------------------------------------------------------------
async def validate_video(file: UploadFile) -> None:
    """
    Validate an uploaded video.

    Checks (in order):
      1. File extension is one of .mp4, .avi, .mov
      2. MIME type matches the allowed set
      3. File size ≤ 50 MB

    Raises:
        ValueError with a descriptive message on any violation.
    """
    ext = _get_ext(file.filename)
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        raise ValueError(
            f"Unsupported video extension '{ext}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_VIDEO_EXTENSIONS))}"
        )

    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type not in ALLOWED_VIDEO_MIME_TYPES:
        raise ValueError(
            f"Unsupported video MIME type '{content_type}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_VIDEO_MIME_TYPES))}"
        )

    size = await _read_size(file)
    if size == 0:
        raise ValueError("Uploaded video file is empty (0 bytes).")

    if size > VIDEO_MAX_BYTES:
        raise ValueError(
            f"Video too large ({size / 1024 / 1024:.2f} MB). "
            f"Maximum allowed: {VIDEO_MAX_BYTES // 1024 // 1024} MB."
        )

    logger.info(
        "Video validated ✓  ext=%s  mime=%s  size=%.2f MB",
        ext, content_type, size / 1024 / 1024,
    )


# ---------------------------------------------------------------------------
# Text validator
# ---------------------------------------------------------------------------
def validate_text(text: str) -> None:
    """
    Validate a plain-text submission.

    Checks:
      1. Text is not empty / whitespace-only
      2. At least 50 characters
      3. At most 10 000 characters

    Raises:
        ValueError with a descriptive message on any violation.
    """
    if not text or not text.strip():
        raise ValueError("Text content must not be empty.")

    length = len(text)

    if length < TEXT_MIN_CHARS:
        raise ValueError(
            f"Text too short ({length:,} chars). "
            f"Minimum required: {TEXT_MIN_CHARS:,} characters."
        )

    if length > TEXT_MAX_CHARS:
        raise ValueError(
            f"Text too long ({length:,} chars). "
            f"Maximum allowed: {TEXT_MAX_CHARS:,} characters."
        )

    logger.info("Text validated ✓  length=%d chars", length)
