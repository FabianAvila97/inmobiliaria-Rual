"""
Orquestador del pipeline completo.

Coordina todos los módulos en secuencia:
Scraping → Descarga → IA → Extracción → Preview → Publicación.
"""

from __future__ import annotations

import time
from datetime import datetime

from loguru import logger
from python_slugify import slugify

from ai.extractor import StructuredExtractor
from ai.factory import AIProviderFactory
from config.settings import get_settings
from models.schemas import (
    AIEnhancedResult,
    FacebookPostData,
    PipelineResult,
    PipelineStage,
    PipelineStatus,
    PropertyDraft,
    PublishRequest,
)
from scraper.facebook import FacebookScraper
from scraper.image_downloader import ImageDownloader
from scraper.sanitizer import TextSanitizer
from wordpress.acf_inspector import ACFInspector
from wordpress.backup import BackupManager
from wordpress.client import WordPressClient
from wordpress.publisher import DraftPublisher


class PipelineOrchestrator:
    """Orquesta todo el flujo de Facebook → WordPress."""

    def __init__(self) -> None:
        self._scraper = FacebookScraper(headless=True)
        self._downloader = ImageDownloader()
        self._sanitizer = TextSanitizer()
        self._extractor = StructuredExtractor()
        self._settings = get_settings()

        # Estado para el dashboard
        self._status = PipelineStatus()
        self._last_fb_data: FacebookPostData | None = None
        self._last_ai_result: AIEnhancedResult | None = None
        self._last_local_images: list[str] = []

    @property
    def status(self) -> PipelineStatus:
        return self._status

    def _update_status(self, stage: PipelineStage, progress: float, message: str) -> None:
        self._status = PipelineStatus(stage=stage, progress=progress, message=message)
        logger.info(f"[{stage.value}] {message} ({progress:.0%})")

    async def process_url(self, facebook_url: str) -> dict:
        """
        FASE 1: Scraping + IA.
        Procesa la URL y devuelve datos para preview (NO publica aún).

        Returns:
            Diccionario con datos procesados para mostrar en el dashboard.
        """
        start = time.time()
        errors: list[str] = []

        try:
            # ── Scraping ──
            self._update_status(PipelineStage.SCRAPING, 0.1, "Extrayendo publicación de Facebook...")
            fb_data = await self._scraper.scrape(facebook_url)

            # Sanitizar texto
            fb_data.text = self._sanitizer.sanitize(fb_data.text)

            if not fb_data.text and not fb_data.image_urls:
                raise RuntimeError(
                    "No se pudo extraer contenido de la publicación. "
                    "Verifica que la URL sea pública y accesible."
                )

            self._last_fb_data = fb_data

            # ── Descarga de imágenes ──
            self._update_status(PipelineStage.DOWNLOADING, 0.3, "Descargando imágenes...")
            slug = slugify(facebook_url.split("/")[-1] or "propiedad")[:50]
            local_images = await self._downloader.download_all(fb_data.image_urls, slug)
            self._last_local_images = local_images

            # ── IA: Mejora de texto ──
            self._update_status(PipelineStage.AI_ENHANCEMENT, 0.5, "Procesando con IA...")

            # Obtener campos ACF para contexto
            try:
                acf_inspector = ACFInspector()
                acf_schema = await acf_inspector.inspect()
                existing_fields = [f.field_name for f in acf_schema.fields]
            except Exception as e:
                logger.warning(f"No se pudo inspeccionar ACF: {e}")
                existing_fields = None

            # Crear proveedor de IA
            ai_provider = AIProviderFactory.create()
            ai_result = await ai_provider.enhance_property(fb_data, existing_fields)
            self._last_ai_result = ai_result

            # ── Extracción regex (complementaria) ──
            self._update_status(PipelineStage.EXTRACTION, 0.7, "Extrayendo datos estructurados...")
            regex_data = self._extractor.extract(fb_data.text)

            # Fusionar regex + IA
            merged_data = self._extractor.merge_with_ai(regex_data, ai_result.structured_data)
            ai_result.structured_data = merged_data

            self._update_status(PipelineStage.PREVIEW, 0.9, "Preview listo")

            duration = time.time() - start

            return {
                "success": True,
                "facebook_url": facebook_url,
                "title": ai_result.title,
                "description": ai_result.description,
                "meta_description": ai_result.meta_description,
                "structured_data": merged_data.model_dump(),
                "local_images": local_images,
                "image_count": len(local_images),
                "raw_text": fb_data.text[:500],
                "confidence": fb_data.confidence,
                "ai_provider": ai_result.provider_used,
                "ai_model": ai_result.model_used,
                "tokens_used": ai_result.tokens_used,
                "duration_seconds": round(duration, 2),
                "errors": errors,
            }

        except Exception as e:
            self._update_status(PipelineStage.ERROR, 0.0, str(e))
            logger.error(f"Pipeline error: {e}")
            return {
                "success": False,
                "facebook_url": facebook_url,
                "error": str(e),
                "errors": [str(e)],
                "duration_seconds": round(time.time() - start, 2),
            }

    async def create_draft(self, request: PublishRequest) -> dict:
        """
        FASE 2: Crear draft en WordPress con los datos (posiblemente editados).

        Args:
            request: Datos finales (editados por el usuario en el dashboard).

        Returns:
            Resultado de la publicación.
        """
        try:
            self._update_status(PipelineStage.BACKUP, 0.1, "Creando backup de seguridad...")

            # Preparar draft
            draft = PropertyDraft(
                title=request.title,
                content=request.description,
                excerpt=request.meta_description,
                status="draft",
                slug=slugify(request.title)[:60],
                meta_fields=request.structured_data,
            )

            # Publicar
            publisher = DraftPublisher()
            result = await publisher.publish_draft(
                draft=draft,
                local_images=request.local_images,
                featured_image_index=request.featured_image_index,
            )

            if result.get("success"):
                self._update_status(PipelineStage.DONE, 1.0, "Draft creado exitosamente")
            else:
                self._update_status(
                    PipelineStage.ERROR, 0.0,
                    result.get("error", "Error desconocido")
                )

            return result

        except Exception as e:
            self._update_status(PipelineStage.ERROR, 0.0, str(e))
            logger.error(f"Error creando draft: {e}")
            return {
                "success": False,
                "error": str(e),
            }
