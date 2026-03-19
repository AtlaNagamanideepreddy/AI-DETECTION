"""
Pydantic schemas shared across the entire application.
"""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class DetectionResult(BaseModel):
    """Standard response model for every AI-detection endpoint."""

    prediction: str = Field(
        ...,
        description="Verdict returned by the model, e.g. 'AI-generated' or 'Human-created'.",
        examples=["AI-generated"],
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model confidence score in the range [0.0, 1.0].",
        examples=[0.93],
    )
    file_type: str = Field(
        ...,
        description="MIME type or category of the analysed content.",
        examples=["image/jpeg"],
    )
    explanation: str = Field(
        ...,
        description="Human-readable explanation of the prediction.",
        examples=["High-frequency noise patterns consistent with GAN synthesis were detected."],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "prediction": "AI-generated",
                "confidence": 0.93,
                "file_type": "image/jpeg",
                "explanation": "High-frequency noise patterns consistent with GAN synthesis were detected.",
            }
        }
    }


class ErrorResponse(BaseModel):
    """Standard error envelope."""

    detail: str = Field(..., description="Human-readable error message.")
    code: Optional[str] = Field(None, description="Optional machine-readable error code.")
