# -*- coding: utf-8 -*-

"""
Logger utility for Griffin TUI application.

This module provides logging configuration and functions for the application.
"""

import os
import sys
import time
import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Any, Callable, Final, override

# ANSI escape sequences for colors
BLACK = "\033[0;30m"
RED = "\033[0;31m"
GREEN = "\033[0;32m"
ORANGE = "\033[0;33m"
BLUE = "\033[0;34m"
PURPLE = "\033[0;35m"
CYAN = "\033[0;36m"
LIGHT_GRAY = "\033[0;37m"
DARK_GRAY = "\033[1;30m"
LIGHT_RED = "\033[1;31m"
LIGHT_GREEN = "\033[1;32m"
YELLOW = "\033[1;33m"
LIGHT_BLUE = "\033[1;34m"
LIGHT_PURPLE = "\033[1;35m"
LIGHT_CYAN = "\033[1;36m"
WHITE = "\033[1;37m"
BOLD = "\033[1m"
FAINT = "\033[2m"
ITALIC = "\033[3m"
UNDERLINE = "\033[4m"
BLINK = "\033[5m"
NEGATIVE = "\033[7m"
CROSSED = "\033[9m"
END = "\033[0m"

# Get environment directly from environment variables to avoid circular import
ENVIRONMENT = os.environ.get("GRIFFIN_ENVIRONMENT", "production")

if ENVIRONMENT == "production":
    LOG_FILE = "/var/app/current/logs/app.log"
    LOG_DIR = Path(__file__).parent.parent / "logs"
else:
    # idk why but pyright think LOG_DIR and LOG_FILE are redefined
    LOG_DIR = Path(__file__).parent.parent / "logs"  # pyright: ignore[reportConstantRedefinition]
    os.makedirs(LOG_DIR, exist_ok=True)
    LOG_FILE = LOG_DIR / f"griffin_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"  # pyright: ignore[reportConstantRedefinition]


class ColoredFormatter(logging.Formatter):
    """Custom formatter for colored console output."""

    COLORS: Final[dict[str, str]] = {
        "DEBUG": DARK_GRAY,
        "INFO": GREEN,
        "WARNING": ORANGE,
        "ERROR": RED,
        "CRITICAL": PURPLE + BOLD,
    }

    @override
    def format(self, record: logging.LogRecord):
        orig_format = self._style._fmt

        self._style._fmt = (
            f"{self.COLORS.get(record.levelname, END)}%(levelname)s{END} - %(message)s"
        )

        result = logging.Formatter.format(self, record)

        self._style._fmt = orig_format

        return result


def setup_logger(name: str, level: int=logging.INFO) -> logging.Logger:
    """Set up and configure a logger.

    Args:
        name (str): Logger name
        level (int): Logging level

    Returns:
        logging.Logger: Configured logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(ColoredFormatter())
    logger.addHandler(console_handler)

    file_format = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)

    return logger


def log_execution_time[R](func: Callable[..., R]) -> Callable[..., R]:
    """Decorator to log function execution time."""
    logger = setup_logger(f"{func.__module__}.timing")

    def wrapper(*args: Any, **kwargs: Any):  # pyright: ignore[reportExplicitAny, reportAny]
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        execution_time = end_time - start_time
        logger.debug(f"{func.__name__} executed in {execution_time:.4f} seconds")
        return result

    return wrapper
