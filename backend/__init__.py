"""
Navigate the Slip - Backend Package

This package contains backend components for the Navigate the Slip game:
- Gemini API client for image generation and analysis
- Configuration management
- Error handling and logging
"""

from .config import settings  # type: ignore
from .gemini_client import gemini_client, GeminiError  # type: ignore

__version__ = "0.1.0"
__author__ = "Navigate the Slip Team"

# Export main components for easy importing
__all__ = [
    "settings",
    "gemini_client",
    "GeminiError"
]