"""Scheduling API contract types shared across modules."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, field_validator


class SchedulingRequest(BaseModel):
    """Payload submitted to POST /schedule."""

    exam_codes: list[str]
    correlation_id: str | None = None
    requested_at: datetime | None = None

    @field_validator("exam_codes")
    @classmethod
    def codes_not_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("exam_codes must not be empty")
        return v


class ScheduledExam(BaseModel):
    """One confirmed exam within a SchedulingResponse."""

    code: str
    name: str
    status: Literal["confirmed", "failed"]
    confirmation_number: str


class SchedulingResponse(BaseModel):
    """Response from POST /schedule."""

    scheduling_id: str
    exams: list[ScheduledExam]
    created_at: datetime
