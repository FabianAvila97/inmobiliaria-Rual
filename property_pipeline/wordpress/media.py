"""
Módulo de subida de media a WordPress.

Sube imágenes a la Media Library de WP y devuelve los IDs de attachment.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path

from loguru import logger

from models.schemas import MediaUploadResult
from wordpress.client import WordPressClient


class MediaUploader:
    """Sube archivos media a WordPress."""

    def __init__(self, client: WordPressClient | None = None) -> None:
        self._client = client or WordPressClient()

    async def upload_image(
        self,
        filepath: str,
        title: str = "",
        alt_text: str = "",
        caption: str = "",
    ) -> MediaUploadResult:
        """
        Sube una imagen a la WordPress Media Library.

        Args:
            filepath: Path local del archivo.
            title: Título para el attachment.
            alt_text: Texto alternativo.
            caption: Caption/descripción.

        Returns:
            MediaUploadResult con el ID y URL del media subido.
        """
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {filepath}")

        filename = path.name
        mime_type = mimetypes.guess_type(filename)[0] or "image/jpeg"

        logger.info(f"Subiendo imagen: {filename} ({mime_type})")

        with open(filepath, "rb") as f:
            files = {
                "file": (filename, f, mime_type),
            }
            data = {}
            if title:
                data["title"] = title
            if alt_text:
                data["alt_text"] = alt_text
            if caption:
                data["caption"] = caption

            result = await self._client.post_multipart(
                url=self._client.media_endpoint,
                files=files,
                data=data,
            )

        media_id = result.get("id", 0)
        source_url = result.get("source_url", "")

        logger.info(f"Imagen subida: ID={media_id}, URL={source_url}")

        return MediaUploadResult(
            media_id=media_id,
            source_url=source_url,
            filename=filename,
            wp_url=source_url,
        )

    async def upload_batch(
        self,
        filepaths: list[str],
        title_prefix: str = "",
    ) -> list[MediaUploadResult]:
        """
        Sube múltiples imágenes secuencialmente.

        Args:
            filepaths: Lista de paths locales.
            title_prefix: Prefijo para los títulos (e.g., nombre de propiedad).

        Returns:
            Lista de MediaUploadResult.
        """
        results: list[MediaUploadResult] = []

        for i, fp in enumerate(filepaths):
            try:
                title = f"{title_prefix} — Imagen {i + 1}" if title_prefix else ""
                result = await self.upload_image(
                    filepath=fp,
                    title=title,
                    alt_text=f"{title_prefix} foto {i + 1}",
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Error subiendo imagen {i + 1} ({fp}): {e}")
                # Continuar con las demás
                continue

        logger.info(f"Batch upload: {len(results)}/{len(filepaths)} exitosas")
        return results
