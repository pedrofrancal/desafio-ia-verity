"""Structured logging setup using structlog."""
from __future__ import annotations

import logging
import logging.handlers
import os
import sys
from pathlib import Path

import structlog

_LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", str(5 * 1024 * 1024)))   # 5 MB
_LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "7"))


def _build_file_handler(service: str) -> logging.handlers.RotatingFileHandler:
    log_dir = Path(os.getenv("LOG_DIR", "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{service}.log"
    handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=_LOG_MAX_BYTES,
        backupCount=_LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setLevel(logging.DEBUG)
    # File always uses JSON for machine-readable logs
    handler.setFormatter(logging.Formatter("%(message)s"))
    return handler


def configure_logging(service: str) -> None:
    """Configure structlog for the given service.

    Uses JSON format when LOG_FORMAT=json, human-readable console format otherwise.
    Binds ``service`` and a placeholder ``correlation_id`` to every log entry.

    Logs are always written to ``logs/<service>.log`` with rotation (5 MB / 7 backups).
    Set ``LOG_DIR``, ``LOG_MAX_BYTES``, or ``LOG_BACKUP_COUNT`` env vars to override.
    """
    log_format = os.getenv("LOG_FORMAT", "console")

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.ExceptionRenderer(),
    ]

    # ── stdlib root logger: writes JSON to rotating file ──────────────────
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    if not any(isinstance(h, logging.handlers.RotatingFileHandler) for h in root_logger.handlers):
        file_handler = _build_file_handler(service)
        # Render to JSON for the file sink
        file_handler.setFormatter(
            logging.Formatter("%(message)s")
        )
        root_logger.addHandler(file_handler)

    # ── console renderer ───────────────────────────────────────────────────
    if log_format == "json":
        console_renderer: structlog.types.Processor = structlog.processors.JSONRenderer()
    else:
        console_renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Attach a ProcessorFormatter to the root logger so both handlers receive
    # structlog-formatted output.
    formatter_console = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            console_renderer,
        ],
        foreign_pre_chain=shared_processors,
    )
    formatter_json = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
        foreign_pre_chain=shared_processors,
    )

    # Console handler (stdout)
    if not any(isinstance(h, logging.StreamHandler) and h.stream is sys.stdout for h in root_logger.handlers):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter_console)
        root_logger.addHandler(console_handler)

    # Apply JSON formatter to the rotating file handler
    for h in root_logger.handlers:
        if isinstance(h, logging.handlers.RotatingFileHandler):
            h.setFormatter(formatter_json)

    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(service=service, correlation_id="-")


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
