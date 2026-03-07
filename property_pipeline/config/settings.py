"""
Configuración centralizada con Pydantic Settings.

Todas las variables se leen desde .env (nunca hardcodeadas).
"""

from __future__ import annotations

from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class AIProvider(str, Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"


class Settings(BaseSettings):
    """Configuración del Property Pipeline."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── WordPress ────────────────────────────────
    wp_base_url: str = "https://inmobiliariarual.com/wp"
    wp_username: str = ""
    wp_app_password: str = ""
    wp_cpt_slug: str = "propiedad"

    # ── AI ────────────────────────────────────────
    ai_provider: AIProvider = AIProvider.ANTHROPIC

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # ── Seguridad ────────────────────────────────
    rate_limit_per_hour: int = 5
    dry_run: bool = False

    # ── Server ───────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # ── Paths (derivados) ────────────────────────
    @property
    def assets_dir(self) -> Path:
        d = BASE_DIR / "assets"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def backups_dir(self) -> Path:
        d = BASE_DIR / "backups"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def logs_dir(self) -> Path:
        d = BASE_DIR / "logs"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def wp_api_url(self) -> str:
        """URL base de la REST API de WordPress."""
        base = self.wp_base_url.rstrip("/")
        return f"{base}/wp-json/wp/v2"

    @property
    def wp_auth(self) -> tuple[str, str]:
        """Tupla (usuario, password) para autenticación básica."""
        return (self.wp_username, self.wp_app_password)

    @field_validator("wp_base_url")
    @classmethod
    def strip_trailing_slash(cls, v: str) -> str:
        return v.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    """Singleton de configuración (cacheado)."""
    return Settings()
