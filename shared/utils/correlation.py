"""Correlation ID utilities."""
from __future__ import annotations

import uuid


def generate_correlation_id() -> str:
    """Return a short 12-character hex correlation ID."""
    return uuid.uuid4().hex[:12]
