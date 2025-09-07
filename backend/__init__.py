"""
Navigate the Slip - Backend Package

This package contains the backend components for the Navigate the Slip game:
- Database integration with Supabase
- Gemini API client for image generation and analysis
- Configuration management
- Error handling and logging
"""

from .config import settings
from .db import db_client, DatabaseError
from .gemini_client import gemini_client, GeminiError

__version__ = "0.1.0"
__author__ = "Navigate the Slip Team"

# Export main components for easy importing
__all__ = [
    "settings",
    "db_client", 
    "DatabaseError",
    "gemini_client",
    "GeminiError"
]