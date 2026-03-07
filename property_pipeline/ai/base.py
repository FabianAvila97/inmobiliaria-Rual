"""
Interfaz abstracta para proveedores de IA.

Patrón Strategy: cualquier proveedor debe implementar esta interfaz.
El resto del sistema nunca importa Anthropic u OpenAI directamente.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from models.schemas import AIEnhancedResult, FacebookPostData


class AIProvider(ABC):
    """Interfaz base para proveedores de IA."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Nombre del proveedor (e.g., 'anthropic', 'openai')."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Nombre del modelo utilizado."""
        ...

    @abstractmethod
    async def enhance_property(
        self,
        post_data: FacebookPostData,
        existing_fields: list[str] | None = None,
    ) -> AIEnhancedResult:
        """
        Procesa una publicación de Facebook y devuelve:
        - Título optimizado
        - Descripción profesional
        - Meta description SEO
        - Datos estructurados extraídos

        Args:
            post_data: Datos crudos del scraping de Facebook.
            existing_fields: Lista de campos ACF existentes para guiar la extracción.

        Returns:
            AIEnhancedResult con toda la información procesada.
        """
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Verifica que la API del proveedor está disponible."""
        ...
