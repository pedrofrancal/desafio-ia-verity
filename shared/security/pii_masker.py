"""PII detection and masking for medical document text.

This is the sole enforcement point for PII masking in the system.
mask_pii() MUST be called on all OCR output before it leaves the OCR server.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class MaskedText:
    """PII-scrubbed text. Safe to pass to LLMs, logs, and downstream services."""

    text: str
    mask_count: int


# ---------------------------------------------------------------------------
# Pre-compiled PII patterns for Brazilian medical documents
# ---------------------------------------------------------------------------

# CPF: 123.456.789-09 or 12345678909
_CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")

# RG: 12.345.678-9 or 1.234.567-X
_RG = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-?[\dXx]\b")

# Date of birth: DD/MM/YYYY
_DOB = re.compile(r"\b\d{2}/\d{2}/\d{4}\b")

# Phone: (11) 98765-4321 or (11)98765-4321
_PHONE = re.compile(r"\(\d{2}\)\s*\d{4,5}-\d{4}")

# Full name heuristic: 2+ consecutive Title-Cased words (≥2 chars each)
# preceded or followed by PII-adjacent keywords
_NAME_KEYWORDS = re.compile(
    r"(?:paciente|nome|dr\.?|dra\.?|patient|name|solicitante)\s*:?\s*"
    r"([A-ZÁÉÍÓÚÀÂÊÔÃÕÇ][a-záéíóúàâêôãõç]{1,}\s+(?:[A-ZÁÉÍÓÚÀÂÊÔÃÕÇ][a-záéíóúàâêôãõç]{1,}\s*){1,4})",
    re.IGNORECASE,
)

_PATTERNS = [_CPF, _RG, _DOB, _PHONE]


def mask_pii(text: str) -> MaskedText:
    """Replace PII tokens in *text* with ``[MASKED]``.

    Returns a :class:`MaskedText` with the cleaned text and the replacement count.
    """
    if not text:
        return MaskedText(text="", mask_count=0)

    result = text
    count = 0

    for pattern in _PATTERNS:
        new, n = pattern.subn("[MASKED]", result)
        result = new
        count += n

    def _replace_name(m: re.Match[str]) -> str:
        nonlocal count
        keyword = m.group(0)[: m.start(1) - m.start()]
        count += 1
        return keyword + "[MASKED]"

    result = _NAME_KEYWORDS.sub(_replace_name, result)

    return MaskedText(text=result, mask_count=count)
