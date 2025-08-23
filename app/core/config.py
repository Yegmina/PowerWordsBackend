"""
Configuration module for the Finnish Learning Game Backend.
Manages all application settings and environment variables.
"""

from typing import Optional, List
from pydantic import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with validation."""
    
    # Application Settings
    app_name: str = "Finnish Learning Game Backend"
    app_version: str = "1.0.0"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Supabase Configuration
    supabase_url: str
    supabase_key: str
    
    # Gemini API Configuration (for future features)
    gemini_api_key: Optional[str] = None
    
    # CORS Settings
    cors_origins: List[str] = ["*"]  # In production, specify your Unity app origin
    cors_credentials: bool = True
    cors_methods: List[str] = ["*"]
    cors_headers: List[str] = ["*"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Create a global settings instance
settings = get_settings()
