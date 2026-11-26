"""Shared Python logging configuration."""

from __future__ import annotations

import logging
import sys
from typing import Optional

from src.config.settings import settings

_CONFIGURED = False


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """Return a logger writing to stdout with a consistent format."""
    global _CONFIGURED
    if not _CONFIGURED:
        logging.basicConfig(
            level=getattr(logging, settings.log_level, logging.INFO),
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            stream=sys.stdout,
        )
        _CONFIGURED = True
    logger = logging.getLogger(name)
    if level:
        logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger
