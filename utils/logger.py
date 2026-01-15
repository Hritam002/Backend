"""Utility functions and logging."""

import logging
import sys
from typing import Optional


def setup_logger(name: str, level: Optional[int] = None) -> logging.Logger:
    """
    Setup structured logging.
    
    Args:
        name: Logger name (usually __name__)
        level: Log level (default: INFO)
    
    Returns:
        Configured logger instance
    """
    level = level or logging.INFO
    
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Only add handlers if not already configured
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger


logger = setup_logger(__name__)
