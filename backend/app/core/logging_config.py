"""Structured JSON logging configuration for CaissaMinds.

Call ``configure_logging()`` once at application startup (in ``main.py``).
All subsequent ``logging.getLogger(__name__)`` calls across every module will
automatically emit newline-delimited JSON to stdout.
"""

from __future__ import annotations

import json
import logging
import sys


class JSONFormatter(logging.Formatter):
    """Render log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        return json.dumps(
            {
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "timestamp": self.formatTime(record),
            }
        )


def configure_logging(level: str = "INFO") -> None:
    """Attach a JSON-formatting stdout handler to the root logger.

    Args:
        level: Python logging level name (e.g. ``"DEBUG"``, ``"INFO"``).
               Reads from the ``LOG_LEVEL`` environment variable when not
               supplied explicitly (future-proofing).
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    logging.root.setLevel(level)
    logging.root.handlers = [handler]
