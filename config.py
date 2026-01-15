"""Configuration and environment settings.

Configuration is centralized here and loaded from environment variables.
All configuration is immutable after creation.

Usage:
    from config import config
    config.database.host
    config.api.port
"""

import os
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


def _get_env_int(key: str, default: int) -> int:
    """Safely get integer from environment."""
    try:
        return int(os.getenv(key, default))
    except ValueError:
        logger.warning(f"Invalid integer for {key}, using default {default}")
        return default


def _get_env_float(key: str, default: float) -> float:
    """Safely get float from environment."""
    try:
        return float(os.getenv(key, default))
    except ValueError:
        logger.warning(f"Invalid float for {key}, using default {default}")
        return default


def _get_env_bool(key: str, default: bool = False) -> bool:
    """Safely get boolean from environment."""
    value = os.getenv(key, str(default)).lower()
    return value in ("true", "1", "yes", "on")


@dataclass(frozen=True)
class DatabaseConfig:
    """Database connection settings - immutable."""
    host: str = os.getenv("DB_HOST", "localhost")
    port: int = _get_env_int("DB_PORT", 5432)
    user: str = os.getenv("DB_USER", "zraos_user")
    password: str = os.getenv("DB_PASSWORD", "changeme")
    database: str = os.getenv("DB_NAME", "zraos_db")
    pool_size: int = _get_env_int("DB_POOL_SIZE", 10)
    max_overflow: int = _get_env_int("DB_MAX_OVERFLOW", 20)
    echo: bool = _get_env_bool("DB_ECHO", False)
    ssl_mode: str = os.getenv("DB_SSL_MODE", "prefer")

    def __post_init__(self) -> None:
        """Validate database configuration."""
        if self.pool_size < 1:
            raise ValueError(f"pool_size must be >= 1, got {self.pool_size}")
        if self.port < 1 or self.port > 65535:
            raise ValueError(f"port must be 1-65535, got {self.port}")
        if not self.user:
            raise ValueError("Database user cannot be empty")
        if not self.database:
            raise ValueError("Database name cannot be empty")
        logger.info(f"Database config: {self.host}:{self.port}/{self.database}")

    @property
    def connection_string(self) -> str:
        """PostgreSQL connection string - safe for logs (password masked)."""
        return (
            f"postgresql://{self.user}:***@"
            f"{self.host}:{self.port}/{self.database}"
            f"?sslmode={self.ssl_mode}"
        )


@dataclass(frozen=True)
class APIConfig:
    """API server settings - immutable."""
    host: str = os.getenv("API_HOST", "0.0.0.0")
    port: int = _get_env_int("API_PORT", 8000)
    debug: bool = _get_env_bool("API_DEBUG", False)
    workers: int = _get_env_int("API_WORKERS", 4)
    request_timeout: int = _get_env_int("API_REQUEST_TIMEOUT", 30)

    def __post_init__(self) -> None:
        """Validate API configuration."""
        if self.port < 1 or self.port > 65535:
            raise ValueError(f"port must be 1-65535, got {self.port}")
        if self.workers < 1:
            raise ValueError(f"workers must be >= 1, got {self.workers}")
        if self.request_timeout < 1:
            raise ValueError(f"request_timeout must be >= 1, got {self.request_timeout}")
        logger.info(f"API config: {self.host}:{self.port} (debug={self.debug})")


@dataclass(frozen=True)
class AIModelConfig:
    """AI model settings - immutable."""
    model_version: str = os.getenv("AI_MODEL_VERSION", "v1.0")
    prediction_lookahead_hours: int = _get_env_int("AI_LOOKAHEAD_HOURS", 4)
    confidence_threshold: float = _get_env_float("AI_CONFIDENCE_THRESHOLD", 0.7)
    max_history_snapshots: int = _get_env_int("AI_MAX_HISTORY_SNAPSHOTS", 100)

    def __post_init__(self) -> None:
        """Validate AI model configuration."""
        if self.prediction_lookahead_hours < 1:
            raise ValueError(f"lookahead_hours must be >= 1")
        if not (0 <= self.confidence_threshold <= 1.0):
            raise ValueError(f"confidence_threshold must be 0-1.0")
        logger.info(f"AI config: {self.model_version} (confidence_threshold={self.confidence_threshold})")


@dataclass(frozen=True)
class SnapshotConfig:
    """Snapshot computation settings - immutable."""
    compute_interval_seconds: int = _get_env_int("SNAPSHOT_INTERVAL_SECONDS", 300)
    retention_days: int = _get_env_int("SNAPSHOT_RETENTION_DAYS", 30)

    def __post_init__(self) -> None:
        """Validate snapshot configuration."""
        if self.compute_interval_seconds < 1:
            raise ValueError(f"compute_interval must be >= 1 second")
        if self.retention_days < 1:
            raise ValueError(f"retention_days must be >= 1 day")
        logger.info(f"Snapshot config: interval={self.compute_interval_seconds}s, retention={self.retention_days}d")


@dataclass(frozen=True)
class RecommendationConfig:
    """Action recommendation settings - immutable."""
    risk_threshold_critical: float = _get_env_float("RISK_THRESHOLD_CRITICAL", 0.85)
    risk_threshold_high: float = _get_env_float("RISK_THRESHOLD_HIGH", 0.65)
    risk_threshold_medium: float = _get_env_float("RISK_THRESHOLD_MEDIUM", 0.45)

    def __post_init__(self) -> None:
        """Validate recommendation configuration."""
        if not (0 <= self.risk_threshold_critical <= 1.0):
            raise ValueError("risk_threshold_critical must be 0-1.0")
        if not (0 <= self.risk_threshold_high <= 1.0):
            raise ValueError("risk_threshold_high must be 0-1.0")
        if not (0 <= self.risk_threshold_medium <= 1.0):
            raise ValueError("risk_threshold_medium must be 0-1.0")
        if not (self.risk_threshold_medium < self.risk_threshold_high < self.risk_threshold_critical):
            raise ValueError("Risk thresholds must be ordered: medium < high < critical")
        logger.info(f"Recommendation config: thresholds={self.risk_threshold_medium}/{self.risk_threshold_high}/{self.risk_threshold_critical}")


@dataclass(frozen=True)
class Config:
    """Root configuration object - immutable."""
    database: DatabaseConfig
    api: APIConfig
    ai_model: AIModelConfig
    snapshot: SnapshotConfig
    recommendation: RecommendationConfig

    @staticmethod
    def from_env() -> "Config":
        """Load configuration from environment variables.
        
        Raises:
            ValueError: If any configuration is invalid
            
        Returns:
            Fully configured and validated Config object
        """
        try:
            return Config(
                database=DatabaseConfig(),
                api=APIConfig(),
                ai_model=AIModelConfig(),
                snapshot=SnapshotConfig(),
                recommendation=RecommendationConfig()
            )
        except ValueError as e:
            logger.error(f"Configuration error: {e}")
            raise


# Load configuration on module import
try:
    config = Config.from_env()
    logger.info("Configuration loaded successfully")
except ValueError as e:
    logger.critical(f"Failed to load configuration: {e}")
    raise SystemExit(1)
