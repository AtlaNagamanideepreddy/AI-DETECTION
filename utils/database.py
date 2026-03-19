"""
utils/database.py
-----------------
Supabase database integration helpers for the AI Detection API.

Functions
---------
get_supabase_client()       – Returns a configured Supabase client.
save_detection()            – Inserts a detection result into the 'detections' table.
get_recent_detections()     – Fetches the 20 most-recent detection records.
"""

import os
import logging
from typing import Optional

from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Client factory
# ---------------------------------------------------------------------------

def get_supabase_client() -> Client:
    """
    Build and return a Supabase client using SUPABASE_URL and SUPABASE_KEY
    from the environment (loaded from .env by load_dotenv() above).

    Raises
    ------
    ValueError
        If either environment variable is missing.
    """
    url: Optional[str] = os.getenv("SUPABASE_URL")
    key: Optional[str] = os.getenv("SUPABASE_KEY")

    if not url:
        raise ValueError(
            "SUPABASE_URL is not set. "
            "Add it to your .env file (see .env.example)."
        )
    if not key:
        raise ValueError(
            "SUPABASE_KEY is not set. "
            "Add it to your .env file (see .env.example)."
        )

    return create_client(url, key)


# ---------------------------------------------------------------------------
# Write helpers
# ---------------------------------------------------------------------------

async def save_detection(
    file_type: str,
    prediction: str,
    confidence: float,
    explanation: str,
) -> dict:
    """
    Insert a single detection record into the 'detections' table.

    Parameters
    ----------
    file_type   : "image" | "video" | "text"
    prediction  : "Real" | "AI-Generated" | "Human" | "AI"
    confidence  : float in [0.0, 1.0]
    explanation : human-readable reasoning string

    Returns
    -------
    dict
        The inserted row as returned by Supabase (includes server-generated
        id and created_at).

    Raises
    ------
    Exception
        Propagates any Supabase / network error after logging it.
    """
    try:
        client = get_supabase_client()
        payload = {
            "file_type": file_type,
            "prediction": prediction,
            "confidence": confidence,
            "explanation": explanation,
        }
        response = (
            client.table("detections")
            .insert(payload)
            .execute()
        )
        inserted = response.data[0] if response.data else {}
        logger.info(
            "Detection saved | id=%s file_type=%s prediction=%s confidence=%.4f",
            inserted.get("id", "N/A"),
            file_type,
            prediction,
            confidence,
        )
        return inserted
    except Exception as exc:
        logger.error("Failed to save detection to Supabase: %s", exc)
        raise


# ---------------------------------------------------------------------------
# Read helpers
# ---------------------------------------------------------------------------

def get_recent_detections(limit: int = 20) -> list[dict]:
    """
    Fetch the most-recent detection records, ordered by creation time descending.

    Parameters
    ----------
    limit : int
        Maximum number of rows to return (default 20).

    Returns
    -------
    list[dict]
        List of detection records, newest first.

    Raises
    ------
    Exception
        Propagates any Supabase / network error after logging it.
    """
    try:
        client = get_supabase_client()
        response = (
            client.table("detections")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        records = response.data or []
        logger.info("Fetched %d recent detection(s) from Supabase.", len(records))
        return records
    except Exception as exc:
        logger.error("Failed to fetch detections from Supabase: %s", exc)
        raise
