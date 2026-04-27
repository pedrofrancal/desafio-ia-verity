"""OCR contract types."""
from __future__ import annotations

from pydantic import BaseModel


class OCRResult(BaseModel):
    """Raw OCR result before masking. Never leave this component unmasked."""

    raw_text: str
    image_path: str
    word_count: int
