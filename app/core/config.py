"""
Configuration module for the PowerWords Backend.
Supports both Pydantic v1 (Render Python 3.11) and Pydantic v2 (local Python 3.12+).
"""

from functools import lru_cache
from typing import List, Optional

try:
    from pydantic_settings import BaseSettings  # type: ignore
    _PYDANTIC_V2_SETTINGS = True
except ImportError:
    from pydantic import BaseSettings  # type: ignore
    _PYDANTIC_V2_SETTINGS = False


class Settings(BaseSettings):
    """Application settings with environment variable loading."""

    # Application Settings
    app_name: str = "PowerWords AI Backend"
    app_version: str = "2.0.0"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000

    # Supabase Configuration (optional at boot; falls back cleanly if paused)
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None

    # Gemini API Configuration
    gemini_api_key: Optional[str] = None
    gemini_default_model: str = "gemini-3.5-flash-lite"
    gemini_quality_model: str = "gemini-4-hydrogen"

    # CORS Settings
    cors_origins: List[str] = ["*"]
    cors_credentials: bool = True
    cors_methods: List[str] = ["*"]
    cors_headers: List[str] = ["*"]

    if _PYDANTIC_V2_SETTINGS:
        model_config = {
            "env_file": ".env",
            "env_file_encoding": "utf-8",
            "case_sensitive": False,
            "extra": "ignore",
        }
    else:
        class Config:
            env_file = ".env"
            env_file_encoding = "utf-8"
            case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
