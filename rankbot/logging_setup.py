from __future__ import annotations

import os
from pathlib import Path
from loguru import logger


def setup_logging() -> None:
    # Clear default handlers
    logger.remove()

    level = os.getenv("RANKBOT_LOG_LEVEL", "INFO").upper()
    fmt = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> "
        "| <level>{level:<8}</level> "
        "| <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    # Console
    logger.add(lambda msg: print(msg, end=""), level=level, format=fmt, colorize=True)

    # Rotating file
    log_dir = Path(os.getenv("RANKBOT_LOG_DIR", "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    logger.add(
        log_dir / "rankbot.log",
        rotation=os.getenv("RANKBOT_LOG_ROTATION", "10 MB"),
        retention=os.getenv("RANKBOT_LOG_RETENTION", "14 days"),
        level=level,
        format=fmt,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )
