"""Configuration module for the MCP server."""
import os
from typing import Optional
from pydantic import BaseModel


class Settings(BaseModel):
    """Application settings."""

    # GitHub settings
    GITHUB_TOKEN: Optional[str] = None

    # Vector store settings
    VECTOR_DIMENSION: int = 768
    VECTOR_STORE_PATH: str = "data/embeddings"

    # Cache settings
    VERSION_CACHE_TTL: int = 3600  # 1 hour
    DOCS_CACHE_TTL: int = 86400  # 24 hours

    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_DEBUG: bool = False

    # Auth settings
    AUTH_ENABLED: bool = False
    API_KEY: Optional[str] = None
    API_KEY_HEADER: str = "Authorization"  # "Authorization: Bearer <token>" or "X-API-Key: <key>"
    API_KEY_SCHEME: str = "Bearer"  # "Bearer" or "ApiKey"

    # CORS settings
    CORS_ORIGINS: list = ["*"]
    CORS_CREDENTIALS: bool = True
    CORS_METHODS: list = ["*"]
    CORS_HEADERS: list = ["*"]

    # Metrics settings
    METRICS_ENABLED: bool = True

    class Config:
        env_file = ".env"


# Global settings instance
settings = Settings()