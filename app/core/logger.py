"""
Centralized logging for Subtitle Maker.
Ensures diagnostics are persisted to app.log with timestamps and severity levels.
"""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from app.core.config import LOG_FILE_PATH

_LOG_FORMAT = "%(asctime)s [%(levelname)s] [%(name)s]: %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_INITIALIZED = False


def setup_logging(
    log_file: Optional[Path] = None,
    log_level: int = logging.INFO,
    console_output: bool = True,
) -> logging.Logger:
    """Configures rotating file logging and optional console streaming."""
    global _INITIALIZED
    root_logger = logging.getLogger()

    if _INITIALIZED:
        return logging.getLogger("app")

    target_log_file = log_file or LOG_FILE_PATH

    # Set root logger level
    root_logger.setLevel(log_level)

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # Rotating file handler (max 5 MB per file, keep up to 3 backups)
    try:
        target_log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            str(target_log_file),
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    except Exception as e:
        # Fallback to stderr if file handler cannot be written
        sys_logger = logging.getLogger("bootstrap")
        sys_logger.warning("Failed to initialize file logger at %s: %s", target_log_file, e)

    # Optional console handler
    if console_output:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    _INITIALIZED = True
    return logging.getLogger("app")


def get_logger(name: str) -> logging.Logger:
    """Retrieves a logger instance tagged with the component name."""
    if not _INITIALIZED:
        setup_logging()
    return logging.getLogger(f"app.{name}")
