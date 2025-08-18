import logging
import sys
from typing import Dict, Any, Optional
import json
from datetime import datetime
import traceback

# Configure the root logger
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)

class JsonFormatter(logging.Formatter):
    """
    Formatter that outputs JSON strings after parsing the log record.
    """
    def format(self, record: logging.LogRecord) -> str:
        """Format the log record as JSON."""
        log_data: Dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
        }

        # Add exception info if available
        if record.exc_info:
            exc_type, exc_value, exc_traceback = record.exc_info
            log_data["exception"] = {
                "type": exc_type.__name__ if exc_type else "Unknown",
                "message": str(exc_value) if exc_value else "",
                "traceback": traceback.format_exception(*record.exc_info)
            }

        # Add extra fields from the record
        for key, value in record.__dict__.items():
            if key not in {"args", "asctime", "created", "exc_info", "exc_text",
                          "filename", "funcName", "id", "levelname", "levelno",
                          "lineno", "module", "msecs", "message", "msg",
                          "name", "pathname", "process", "processName",
                          "relativeCreated", "stack_info", "thread", "threadName"}:
                log_data[key] = value

        return json.dumps(log_data)


def get_logger(name: str,
               level: Optional[int] = None,
               json_output: bool = False) -> logging.Logger:
    """
    Get a logger with the given name and configuration.

    Args:
        name: The name of the logger
        level: The logging level (defaults to INFO if not specified)
        json_output: Whether to output logs as JSON

    Returns:
        A configured logger instance
    """
    logger = logging.getLogger(name)

    # Set level if provided
    if level is not None:
        logger.setLevel(level)

    # Configure JSON output if requested
    if json_output and not any(isinstance(h.formatter, JsonFormatter) for h in logger.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)

    return logger


# Default application logger
app_logger = get_logger("seyeon")
