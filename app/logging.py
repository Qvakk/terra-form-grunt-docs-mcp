"""Structured logging configuration for the MCP server."""
import logging
import sys
from typing import Optional
import structlog

from app.config import settings


def setup_logging(level: Optional[int] = None) -> structlog.BoundLogger:
    """
    Set up structured application logging using structlog.

    Args:
        level: Logging level. Defaults to INFO if not specified.

    Returns:
        Configured structlog logger instance.
    """
    if level is None:
        level = logging.INFO if not settings.API_DEBUG else logging.DEBUG

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer()
            if settings.API_DEBUG
            else structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logger = structlog.get_logger("mcp_server")
    logger.info("logging_initialized", level=logging.getLevelName(level))
    return logger


# Global logger instance
logger = setup_logging()