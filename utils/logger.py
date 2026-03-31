"""
utils/logger.py
───────────────
Configures a project-wide logger that writes to both the terminal
(coloured, human-readable) and a rotating log file.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config.settings import LOG_FILE, FONT_NAME   # noqa: F401 (LOG_FILE only)


# ── ANSI colour codes ─────────────────────────────────────────────────────────
class _ColourFormatter(logging.Formatter):
    _COLOURS = {
        logging.DEBUG:    "\033[90m",   # dark grey
        logging.INFO:     "\033[0m",    # default
        logging.WARNING:  "\033[33m",   # yellow
        logging.ERROR:    "\033[31m",   # red
        logging.CRITICAL: "\033[1;31m", # bold red
    }
    _RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        colour = self._COLOURS.get(record.levelno, self._RESET)
        message = super().format(record)
        return f"{colour}{message}{self._RESET}"


def get_logger(name: str = "bestbuy_matcher") -> logging.Logger:
    """Return (or create) the project logger."""
    logger = logging.getLogger(name)
    if logger.handlers:          # already configured
        return logger

    logger.setLevel(logging.DEBUG)
    fmt = logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler (INFO and above, coloured)
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(_ColourFormatter(
        "%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
    ))

    # File handler (DEBUG and above, plain text, max 5 MB × 3 backups)
    fh = RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    logger.addHandler(ch)
    logger.addHandler(fh)
    return logger
