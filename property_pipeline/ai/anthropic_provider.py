"""
Implementación del proveedor de IA: Anthropic Claude.

Proveedor primario para el Property Pipeline.
"""

from __future__ import annotations

import json

from anthropic import AsyncAnthropic
from loguru import logger

from ai.base import AIProvider
from ai.prompts import SYSTEM_PROMPT, EXTRACTION_PROMPT, FIELDS_CONTEXT_TEMPLATE, NO_FIELDS_CONTEXT
from config.settings import get_settings
from models.schemas import (
    AIEnhancedResult,
    FacebookPostData,
    StructuredPropertyData,
    TipoPropiedad,
)


class AnthropicProvider(AIProvider):
    """Proveedor de IA usando Anthropic Claude."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model = settings.anthropic_model

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model

    async def enhance_property(
        self,
        post_data: FacebookPostData,
        existing_fields: list[str] | None = None,
    ) -> AIEnhancedResult:
        """Procesa publicación de Facebook con Claude."""

        # Construir contexto de campos existentes
        if existing_fields:
            fields_context = FIELDS_CONTEXT_TEMPLATE.format(
                fields_list=", ".join(existing_fields)
            )
        else:
            fields_context = NO_FIELDS_CONTEXT

        user_prompt = EXTRACTION_PROMPT.format(
            raw_text=post_data.text,
            fields_context=fields_context,
        )

        logger.info(f"Enviando a Anthropic ({self._model})...")

        message = await self._client.messages.create(
            model=self._model,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": user_prompt},
            ],
        )

        raw_response = message.content[0].text
        tokens_used = (message.usage.input_tokens or 0) + (message.usage.output_tokens or 0)

        logger.info(f"Anthropic respondió. Tokens usados: {tokens_used}")

        return self._parse_response(raw_response, tokens_used)

    async def health_check(self) -> bool:
        """Verifica que la API de Anthropic está disponible."""
        try:
            message = await self._client.messages.create(
                model=self._model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return bool(message.content)
        except Exception as e:
            logger.error(f"Anthropic health check failed: {e}")
            return False

    def _parse_response(self, raw: str, tokens_used: int) -> AIEnhancedResult:
        """Parsea la respuesta JSON de Claude con manejo robusto de errores."""

        # Intentar limpiar el JSON si viene con markdown
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            # Remover bloques de código markdown
            lines = cleaned.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(lines)

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Respuesta de IA no es JSON válido, intentando extracción parcial...")
            # Intentar encontrar JSON dentro del texto
            start = cleaned.find("{")
            end = cleaned.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    data = json.loads(cleaned[start:end])
                except json.JSONDecodeError:
                    logger.error("No se pudo parsear la respuesta de IA")
                    return AIEnhancedResult(
                        title="[Error al procesar con IA]",
                        description=raw,
                        meta_description="",
                        structured_data=StructuredPropertyData(),
                        raw_ai_response=raw,
                        provider_used=self.provider_name,
                        model_used=self.model_name,
                        tokens_used=tokens_used,
                    )
            else:
                return AIEnhancedResult(
                    title="[Error al procesar con IA]",
                    description=raw,
                    meta_description="",
                    structured_data=StructuredPropertyData(),
                    raw_ai_response=raw,
                    provider_used=self.provider_name,
                    model_used=self.model_name,
                    tokens_used=tokens_used,
                )

        # Parsear structured_data
        sd_raw = data.get("structured_data", {})
        tipo_str = sd_raw.get("tipo", "desconocido")
        try:
            tipo = TipoPropiedad(tipo_str.lower())
        except ValueError:
            tipo = TipoPropiedad.DESCONOCIDO

        structured = StructuredPropertyData(
            precio=str(sd_raw["precio"]) if sd_raw.get("precio") is not None else None,
            tipo=tipo,
            recamaras=sd_raw.get("recamaras"),
            banos=sd_raw.get("banos"),
            estacionamientos=sd_raw.get("estacionamientos"),
            metros_construccion=sd_raw.get("metros_construccion"),
            metros_terreno=sd_raw.get("metros_terreno"),
            ubicacion=sd_raw.get("ubicacion"),
            colonia=sd_raw.get("colonia"),
        )

        return AIEnhancedResult(
            title=data.get("title", "[Sin título]"),
            description=data.get("description", ""),
            meta_description=data.get("meta_description", ""),
            structured_data=structured,
            raw_ai_response=raw,
            provider_used=self.provider_name,
            model_used=self.model_name,
            tokens_used=tokens_used,
        )
