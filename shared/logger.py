"""
Shared structured logger using loguru.
Import: from shared.logger import get_logger
Usage:  log = get_logger(__name__)
"""
import sys
from pathlib import Path
from loguru import logger

_LOGS_DIR = Path(__file__).parent.parent / "logs"
_LOGS_DIR.mkdir(exist_ok=True)
_configured = False


def get_logger(name: str):
    global _configured
    if not _configured:
        logger.remove()
        # Console — human-readable
        logger.add(
            sys.stderr,
            format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{extra[module]}</cyan> | {message}",
            level="INFO",
            colorize=True,
        )
        # File — JSON-style, rotated daily, kept 30 days
        logger.add(
            _LOGS_DIR / "nova_{time:YYYY-MM-DD}.log",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {extra[module]} | {message}",
            level="DEBUG",
            rotation="00:00",
            retention="30 days",
            enqueue=True,
        )
        _configured = True

    return logger.bind(module=name)
