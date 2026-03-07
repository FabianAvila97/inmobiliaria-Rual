"""
Publicador de drafts en WordPress.

NUNCA publica automáticamente — solo crea drafts.
Flujo: Backup → Subir media → Crear draft → Asignar campos → Validar.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

from config.settings import get_settings
from models.schemas import (
    PropertyDraft,
    MediaUploadResult,
    PipelineResult,
    ACFSchema,
)
from wordpress.client import WordPressClient
from wordpress.media import MediaUploader
from wordpress.backup import BackupManager
from wordpress.acf_inspector import ACFInspector


class DraftPublisher:
    """Crea drafts de propiedades en WordPress de forma segura."""

    def __init__(self) -> None:
        self._client = WordPressClient()
        self._media = MediaUploader(self._client)
        self._backup = BackupManager(self._client)
        self._acf = ACFInspector(self._client)
        self._settings = get_settings()

    async def publish_draft(
        self,
        draft: PropertyDraft,
        local_images: list[str],
        featured_image_index: int = 0,
        skip_backup: bool = False,
    ) -> dict:
        """
        Crea un draft completo en WordPress.

        Flujo seguro:
        1. Backup de propiedades actuales
        2. Subir imágenes a Media Library
        3. Crear post como draft
        4. Asignar featured image
        5. Escribir campos meta/ACF
        6. Validar el draft creado

        Args:
            draft: Datos del draft a crear.
            local_images: Paths locales de las imágenes.
            featured_image_index: Índice de la imagen que será featured.
            skip_backup: Omitir backup (solo para testing).

        Returns:
            Diccionario con el resultado de la operación.
        """
        # ── Verificar modo dry-run ──
        if self._settings.dry_run:
            logger.info("🏜️ MODO DRY-RUN: No se escribirá en WordPress")
            return {
                "success": True,
                "dry_run": True,
                "draft": draft.model_dump(),
                "message": "Dry run — no se creó nada en WordPress",
            }

        # ── PASO 1: Backup ──
        backup_file = None
        if not skip_backup:
            try:
                record = await self._backup.create_backup(reason="pre_draft_creation")
                backup_file = record.filepath
                logger.info(f"✅ Backup creado: {record.filepath}")
            except Exception as e:
                logger.error(f"⚠️ Error creando backup: {e}")
                # NO proceder sin backup (seguridad)
                return {
                    "success": False,
                    "error": f"No se pudo crear backup: {e}. Operación cancelada por seguridad.",
                    "backup_file": None,
                }

        # ── PASO 2: Subir imágenes ──
        uploaded_media: list[MediaUploadResult] = []
        featured_media_id = 0

        if local_images:
            logger.info(f"Subiendo {len(local_images)} imágenes...")
            uploaded_media = await self._media.upload_batch(
                filepaths=local_images,
                title_prefix=draft.title,
            )

            if uploaded_media and 0 <= featured_image_index < len(uploaded_media):
                featured_media_id = uploaded_media[featured_image_index].media_id
            elif uploaded_media:
                featured_media_id = uploaded_media[0].media_id

            logger.info(
                f"✅ {len(uploaded_media)} imágenes subidas. "
                f"Featured: ID {featured_media_id}"
            )

        # ── PASO 3: Crear post draft ──
        post_data: dict[str, Any] = {
            "title": draft.title,
            "content": draft.content,
            "excerpt": draft.excerpt or draft.meta_description if hasattr(draft, "meta_description") else "",
            "status": "draft",  # SIEMPRE draft
        }

        if draft.slug:
            post_data["slug"] = draft.slug

        if featured_media_id:
            post_data["featured_media"] = featured_media_id

        logger.info("Creando draft en WordPress...")
        result = await self._client.post(
            url=self._client.cpt_endpoint,
            json_data=post_data,
        )

        post_id = result.get("id")
        if not post_id:
            return {
                "success": False,
                "error": "WordPress no devolvió un ID de post",
                "response": result,
                "backup_file": backup_file,
            }

        logger.info(f"✅ Draft creado: ID {post_id}")

        # ── PASO 4: Escribir campos meta ──
        if draft.meta_fields:
            await self._write_meta_fields(post_id, draft.meta_fields)

        # ── PASO 5: Escribir galería ──
        if len(uploaded_media) > 1:
            gallery_ids = [m.media_id for m in uploaded_media]
            await self._write_gallery(post_id, gallery_ids)

        # ── PASO 6: Validación post-creación ──
        validation = await self._validate_draft(post_id)

        # Construir URLs
        wp_base = self._settings.wp_base_url
        edit_url = f"{wp_base}/wp-admin/post.php?post={post_id}&action=edit"
        preview_url = result.get("link", f"{wp_base}/?p={post_id}&preview=true")

        return {
            "success": True,
            "post_id": post_id,
            "edit_url": edit_url,
            "preview_url": preview_url,
            "uploaded_media": [m.model_dump() for m in uploaded_media],
            "featured_media_id": featured_media_id,
            "backup_file": backup_file,
            "validation": validation,
            "dry_run": False,
        }

    async def _write_meta_fields(self, post_id: int, meta_fields: dict[str, Any]) -> None:
        """Escribe campos meta en el post, uno por uno para aislamiento de errores."""
        # Inspeccionar schema para saber qué campos son válidos
        schema = await self._acf.inspect()
        mapped = self._acf.map_extracted_data(meta_fields, schema)

        if not mapped:
            logger.info("No hay campos meta para escribir")
            return

        # Escribir via update del post con meta
        try:
            update_data = {"meta": mapped}
            await self._client.post(
                url=f"{self._client.cpt_endpoint}/{post_id}",
                json_data=update_data,
            )
            logger.info(f"✅ Meta fields escritos: {list(mapped.keys())}")
        except Exception as e:
            logger.error(f"Error escribiendo meta fields: {e}")
            # Intentar uno por uno como fallback
            for key, value in mapped.items():
                try:
                    await self._client.post(
                        url=f"{self._client.cpt_endpoint}/{post_id}",
                        json_data={"meta": {key: value}},
                    )
                except Exception as e2:
                    logger.warning(f"No se pudo escribir meta '{key}': {e2}")

    async def _write_gallery(self, post_id: int, media_ids: list[int]) -> None:
        """Escribe la galería de imágenes."""
        try:
            # ACF gallery field espera array de IDs
            await self._client.post(
                url=f"{self._client.cpt_endpoint}/{post_id}",
                json_data={"meta": {"gallery": media_ids}},
            )
            logger.info(f"✅ Galería asignada: {len(media_ids)} imágenes")
        except Exception as e:
            logger.warning(f"Error asignando galería via meta: {e}")
            # Fallback: intentar con gallery_urls
            try:
                from wordpress.client import WordPressClient
                # Obtener URLs de los media IDs
                urls = []
                for mid in media_ids:
                    data = await self._client.get(f"{self._client.media_endpoint}/{mid}")
                    url = data.get("source_url", "")
                    if url:
                        urls.append(url)
                if urls:
                    await self._client.post(
                        url=f"{self._client.cpt_endpoint}/{post_id}",
                        json_data={"meta": {"gallery_urls": ",".join(urls)}},
                    )
                    logger.info("✅ Galería asignada via gallery_urls")
            except Exception as e2:
                logger.error(f"Error asignando galería (fallback): {e2}")

    async def _validate_draft(self, post_id: int) -> dict:
        """Valida que el draft se creó correctamente."""
        try:
            data = await self._client.get(f"{self._client.cpt_endpoint}/{post_id}")
            return {
                "valid": True,
                "status": data.get("status"),
                "title": data.get("title", {}).get("rendered", ""),
                "has_featured_image": bool(data.get("featured_media")),
            }
        except Exception as e:
            return {
                "valid": False,
                "error": str(e),
            }
