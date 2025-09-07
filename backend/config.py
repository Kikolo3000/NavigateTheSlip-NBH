"""
Configuration module for Navigate the Slip game.
Handles environment variables and application settings.
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, Field
import logging

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # API Configuration
    gemini_api_key: str = Field(..., env='GEMINI_API_KEY')
    supabase_url: str = Field(..., env='SUPABASE_URL')
    supabase_key: str = Field(..., env='SUPABASE_KEY')
    
    # Application Configuration
    debug: bool = Field(default=False, env='DEBUG')
    log_level: str = Field(default="INFO", env='LOG_LEVEL')
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8080"],
        env='CORS_ORIGINS'
    )
    
    # Rate Limiting
    max_api_requests_per_day: int = Field(default=100, env='MAX_API_REQUESTS_PER_DAY')
    rate_limit_time_window: int = Field(default=86400, env='RATE_LIMIT_TIME_WINDOW')  # 24 hours
    
    # Database Configuration
    db_pool_size: int = Field(default=10, env='DB_POOL_SIZE')
    db_max_overflow: int = Field(default=20, env='DB_MAX_OVERFLOW')
    db_pool_timeout: int = Field(default=30, env='DB_POOL_TIMEOUT')
    
    # Session Configuration
    session_cleanup_hours: int = Field(default=24, env='SESSION_CLEANUP_HOURS')
    max_concurrent_sessions: int = Field(default=100, env='MAX_CONCURRENT_SESSIONS')
    
    # Server Configuration
    host: str = Field(default="127.0.0.1", env='HOST')
    port: int = Field(default=8000, env='PORT')
    reload_on_change: bool = Field(default=True, env='RELOAD_ON_CHANGE')
    
    # Logging Configuration
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        env='LOG_FORMAT'
    )
    log_file: Optional[str] = Field(default=None, env='LOG_FILE')
    
    # Optional Features
    sentry_dsn: Optional[str] = Field(default=None, env='SENTRY_DSN')
    enable_metrics: bool = Field(default=False, env='ENABLE_METRICS')
    metrics_port: int = Field(default=9090, env='METRICS_PORT')
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        
    def setup_logging(self):
        """Configure application logging"""
        # Convert string log level to logging constant
        log_level_map = {
            'DEBUG': logging.DEBUG,
            'INFO': logging.INFO,
            'WARNING': logging.WARNING,
            'ERROR': logging.ERROR,
            'CRITICAL': logging.CRITICAL
        }
        
        level = log_level_map.get(self.log_level.upper(), logging.INFO)
        
        # Configure root logger
        logging.basicConfig(
            level=level,
            format=self.log_format,
            handlers=[]
        )
        
        # Add console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_formatter = logging.Formatter(self.log_format)
        console_handler.setFormatter(console_formatter)
        
        # Add file handler if specified
        handlers = [console_handler]
        if self.log_file:
            # Ensure log directory exists
            os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            file_handler = logging.FileHandler(self.log_file)
            file_handler.setLevel(level)
            file_handler.setFormatter(console_formatter)
            handlers.append(file_handler)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.handlers = handlers
        root_logger.setLevel(level)
        
        # Set specific loggers
        logging.getLogger("uvicorn").setLevel(level)
        logging.getLogger("fastapi").setLevel(level)
        
        return root_logger
    
    def setup_sentry(self):
        """Configure Sentry error tracking if DSN is provided"""
        if self.sentry_dsn:
            try:
                import sentry_sdk
                from sentry_sdk.integrations.fastapi import FastApiIntegration
                from sentry_sdk.integrations.logging import LoggingIntegration
                
                sentry_logging = LoggingIntegration(
                    level=logging.INFO,  # Capture info and above as breadcrumbs
                    event_level=logging.ERROR  # Send errors as events
                )
                
                sentry_sdk.init(
                    dsn=self.sentry_dsn,
                    integrations=[
                        FastApiIntegration(auto_enable=True),
                        sentry_logging,
                    ],
                    traces_sample_rate=1.0 if self.debug else 0.1,
                    debug=self.debug,
                )
                logging.info("Sentry error tracking initialized")
            except ImportError:
                logging.warning("Sentry SDK not available, error tracking disabled")
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode"""
        return not self.debug
    
    def validate_required_keys(self) -> bool:
        """Validate that all required API keys are present"""
        missing_keys = []
        
        if not self.gemini_api_key:
            missing_keys.append("GEMINI_API_KEY")
        if not self.supabase_url:
            missing_keys.append("SUPABASE_URL")
        if not self.supabase_key:
            missing_keys.append("SUPABASE_KEY")
        
        if missing_keys:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_keys)}")
        
        return True

# Create global settings instance
try:
    settings = Settings()
    settings.validate_required_keys()
    logger = settings.setup_logging()
    settings.setup_sentry()
except Exception as e:
    # Fallback logging if settings fail
    logging.basicConfig(level=logging.ERROR)
    logging.error(f"Failed to load settings: {e}")
    raise