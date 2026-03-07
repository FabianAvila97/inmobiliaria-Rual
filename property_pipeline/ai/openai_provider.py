"""
Implementación del proveedor de IA: OpenAI.

Proveedor alternativo — activar con AI_PROVIDER=openai en .env.
"""

from __future__ import annotations

import json

from openai import AsyncOpenAI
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


class OpenAIProvider(AIProvider):
    """Proveedor de IA usando OpenAI GPT."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._model = settings.openai_model

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    async def enhance_property(
        self,
        post_data: FacebookPostData,
        existing_fields: list[str] | None = None,
    ) -> AIEnhancedResult:
        """Procesa publicación de Facebook con GPT."""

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

        logger.info(f"Enviando a OpenAI ({self._model})...")

        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=2000,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
        )

        raw_response = response.choices[0].message.content or ""
        tokens_used = response.usage.total_tokens if response.usage else 0

        logger.info(f"OpenAI respondió. Tokens usados: {tokens_used}")

        return self._parse_response(raw_response, tokens_used)

    async def health_check(self) -> bool:
        """Verifica que la API de OpenAI está disponible."""
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                max_tokens=5,
                messages=[{"role": "user", "content": "ping"}],
            )
            return bool(response.choices)
        except Exception as e:
            logger.error(f"OpenAI health check failed: {e}")
            return False

    def _parse_response(self, raw: str, tokens_used: int) -> AIEnhancedResult:
        """Parsea la respuesta JSON de GPT con manejo robusto de errores."""

        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(lines)

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Respuesta de IA no es JSON válido, intentando extracción parcial...")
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
