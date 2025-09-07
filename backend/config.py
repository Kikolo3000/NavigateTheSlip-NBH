"""Simplified configuration (removed pydantic BaseSettings dependency)."""

from __future__ import annotations
import os
import logging
from dataclasses import dataclass, field
from typing import List


def _get_list(name: str, default: List[str]) -> List[str]:
    raw = os.getenv(name)
    if not raw:
        return default
    return [p.strip() for p in raw.split(',') if p.strip()]


@dataclass
class Settings:
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    debug: bool = field(default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true")
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    cors_origins: List[str] = field(default_factory=lambda: _get_list("CORS_ORIGINS", [
        "http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8080"
    ]))
    max_api_requests_per_day: int = field(default_factory=lambda: int(os.getenv("MAX_API_REQUESTS_PER_DAY", "100")))
    rate_limit_time_window: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_TIME_WINDOW", "86400")))
    session_cleanup_hours: int = field(default_factory=lambda: int(os.getenv("SESSION_CLEANUP_HOURS", "24")))
    max_concurrent_sessions: int = field(default_factory=lambda: int(os.getenv("MAX_CONCURRENT_SESSIONS", "100")))
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    reload_on_change: bool = field(default_factory=lambda: os.getenv("RELOAD_ON_CHANGE", "true").lower() == "true")
    log_format: str = field(default_factory=lambda: os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
    log_file: str | None = field(default_factory=lambda: os.getenv("LOG_FILE"))
    sentry_dsn: str | None = field(default_factory=lambda: os.getenv("SENTRY_DSN"))
    enable_metrics: bool = field(default_factory=lambda: os.getenv("ENABLE_METRICS", "false").lower() == "true")
    metrics_port: int = field(default_factory=lambda: int(os.getenv("METRICS_PORT", "9090")))

    def validate_required_keys(self) -> None:
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is required")

    def setup_logging(self) -> logging.Logger:
        level = getattr(logging, self.log_level.upper(), logging.INFO)
        logging.basicConfig(level=level, format=self.log_format)
        return logging.getLogger("navigate_the_slip")

    def setup_sentry(self) -> None:
        if self.sentry_dsn:
            try:
                import sentry_sdk  # type: ignore
                sentry_sdk.init(dsn=self.sentry_dsn, traces_sample_rate=0.1)
                logging.getLogger(__name__).info("Sentry initialized")
            except Exception:
                logging.getLogger(__name__).warning("Sentry not initialized (missing dependency)")

    @property
    def is_production(self) -> bool:
        return not self.debug


settings = Settings()
try:
    settings.validate_required_keys()
except Exception as e:
    logging.basicConfig(level=logging.WARNING)
    logging.warning(f"Configuration warning: {e}")
logger = settings.setup_logging()