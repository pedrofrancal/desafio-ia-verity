"""Scheduling FastAPI application.

Provides a POST /schedule endpoint that accepts a list of exam codes and
returns a scheduling confirmation for each one.
"""

import os
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from shared.contracts.scheduling import ScheduledExam, SchedulingRequest, SchedulingResponse
from shared.logging import configure_logging, get_logger
from shared.utils import generate_correlation_id

configure_logging(service="scheduling-api")
logger = get_logger(__name__)

app = FastAPI(
    title="Medical Exam Scheduling API",
    version="1.0.0",
    description="Schedules medical exams given their codes.",
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post(
    "/schedule",
    response_model=SchedulingResponse,
    status_code=status.HTTP_201_CREATED,
)
async def schedule_exams(request: SchedulingRequest) -> SchedulingResponse:
    """Schedule the requested exams and return confirmation numbers."""
    correlation_id = request.correlation_id or generate_correlation_id()
    logger.info(
        "schedule_request",
        correlation_id=correlation_id,
        exam_count=len(request.exam_codes),
    )

    scheduled: list[ScheduledExam] = []
    for code in request.exam_codes:
        confirmation = f"CONF-{code}-{uuid.uuid4().hex[:8].upper()}"
        scheduled.append(
            ScheduledExam(
                code=code,
                name=code,
                status="confirmed",
                confirmation_number=confirmation,
            )
        )

    response = SchedulingResponse(
        scheduling_id=uuid.uuid4().hex,
        exams=scheduled,
        created_at=datetime.now(tz=timezone.utc),
    )

    logger.info(
        "schedule_complete",
        correlation_id=correlation_id,
        scheduling_id=response.scheduling_id,
    )
    return response


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled_exception", error=str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
