"""
Factory para crear el proveedor de IA adecuado.

Usa la variable de entorno AI_PROVIDER para decidir.
"""

from __future__ import annotations

from loguru import logger

from ai.base import AIProvider
from config.settings import get_settings, AIProvider as AIProviderEnum


class AIProviderFactory:
    """Factory que crea el proveedor de IA configurado."""

    @staticmethod
    def create(provider_override: str | None = None) -> AIProvider:
        """
        Crea una instancia del proveedor de IA.

        Args:
            provider_override: Forzar un proveedor específico (ignora .env).

        Returns:
            Instancia de AIProvider (Anthropic o OpenAI).

        Raises:
            ValueError: Si el proveedor no es soportado.
        """
        settings = get_settings()
        provider_name = provider_override or settings.ai_provider.value

        if provider_name == AIProviderEnum.ANTHROPIC.value:
            from ai.anthropic_provider import AnthropicProvider

            if not settings.anthropic_api_key:
                raise ValueError(
                    "ANTHROPIC_API_KEY no está configurada en .env. "
                    "Obtén tu API key en https://console.anthropic.com"
                )
            logger.info(f"Inicializando proveedor Anthropic ({settings.anthropic_model})")
            return AnthropicProvider()

        elif provider_name == AIProviderEnum.OPENAI.value:
            from ai.openai_provider import OpenAIProvider

            if not settings.openai_api_key:
                raise ValueError(
                    "OPENAI_API_KEY no está configurada en .env. "
                    "Obtén tu API key en https://platform.openai.com"
                )
            logger.info(f"Inicializando proveedor OpenAI ({settings.openai_model})")
            return OpenAIProvider()

        else:
            raise ValueError(
                f"Proveedor de IA no soportado: '{provider_name}'. "
                f"Opciones: 'anthropic', 'openai'"
            )
