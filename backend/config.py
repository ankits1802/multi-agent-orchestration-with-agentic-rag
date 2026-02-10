"""
Multi-Agent Sales Intelligence Platform - Configuration Module
==============================================================
Centralized configuration management using pydantic-settings.
Loads from environment variables and .env file.
"""

import os
from pathlib import Path
from typing import Optional, Literal
from pydantic_settings import BaseSettings
from pydantic import Field

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent
BACKEND_DIR = Path(__file__).parent
DATA_DIR = BACKEND_DIR / "data"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # --- LLM Provider Keys ---
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = Field(default=None, alias="GOOGLE_API_KEY")

    # --- Default LLM Provider ---
    default_llm_provider: Literal["openai", "anthropic", "gemini"] = Field(
        default="openai", alias="DEFAULT_LLM_PROVIDER"
    )

    # --- Model Names ---
    openai_model: str = Field(default="gpt-4o", alias="OPENAI_MODEL")
    anthropic_model: str = Field(
        default="claude-sonnet-4-5-20250929", alias="ANTHROPIC_MODEL"
    )
    gemini_model: str = Field(default="gemini-3-pro-preview", alias="GEMINI_MODEL")

    # --- Embedding Model ---
    embedding_model: str = Field(
        default="all-MiniLM-L6-v2", alias="EMBEDDING_MODEL"
    )

    # --- Server ---
    backend_port: int = Field(default=8001, alias="BACKEND_PORT")
    frontend_port: int = Field(default=3000, alias="FRONTEND_PORT")

    # --- Cache ---
    cache_ttl_seconds: int = Field(default=300, alias="CACHE_TTL_SECONDS")
    cache_max_size: int = Field(default=1000, alias="CACHE_MAX_SIZE")

    # --- Anomaly Detection ---
    anomaly_zscore_threshold: float = Field(
        default=2.0, alias="ANOMALY_ZSCORE_THRESHOLD"
    )
    anomaly_pct_change_threshold: float = Field(
        default=25.0, alias="ANOMALY_PCT_CHANGE_THRESHOLD"
    )

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

    def get_available_providers(self) -> list[str]:
        """Return list of providers that have API keys configured."""
        providers = []
        if self.openai_api_key and self.openai_api_key != "your_openai_api_key_here":
            providers.append("openai")
        if self.anthropic_api_key and self.anthropic_api_key != "your_anthropic_api_key_here":
            providers.append("anthropic")
        if self.google_api_key and self.google_api_key != "your_google_api_key_here":
            providers.append("gemini")
        return providers

    def get_active_provider(self) -> Optional[str]:
        """Return the active LLM provider (default if available, else first available)."""
        available = self.get_available_providers()
        if not available:
            return None
        if self.default_llm_provider in available:
            return self.default_llm_provider
        return available[0]

    def get_model_for_provider(self, provider: str) -> str:
        """Return the model name for a given provider."""
        models = {
            "openai": self.openai_model,
            "anthropic": self.anthropic_model,
            "gemini": self.gemini_model,
        }
        return models.get(provider, self.openai_model)

    def get_api_key_for_provider(self, provider: str) -> Optional[str]:
        """Return the API key for a given provider."""
        keys = {
            "openai": self.openai_api_key,
            "anthropic": self.anthropic_api_key,
            "gemini": self.google_api_key,
        }
        return keys.get(provider)


# Singleton settings instance
settings = Settings()
