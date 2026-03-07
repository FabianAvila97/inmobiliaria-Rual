"""
Descargador de imágenes con validación.

Descarga imágenes de Facebook a storage local organizado por slug.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
from loguru import logger
from PIL import Image
from python_slugify import slugify

from config.settings import get_settings


class ImageDownloader:
    """Descarga y organiza imágenes de propiedades."""

    MIN_IMAGE_SIZE = 5_000  # 5KB mínimo (filtrar thumbnails/iconos)
    MAX_IMAGE_SIZE = 20_000_000  # 20MB máximo
    VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    TIMEOUT = 30

    async def download_all(
        self,
        image_urls: list[str],
        slug: str,
    ) -> list[str]:
        """
        Descarga todas las imágenes a assets/{slug}/.

        Args:
            image_urls: Lista de URLs de imágenes.
            slug: Nombre slugificado para la carpeta.

        Returns:
            Lista de paths locales de las imágenes descargadas.
        """
        if not image_urls:
            return []

        slug = slugify(slug) or "propiedad"
        settings = get_settings()
        dest_dir = settings.assets_dir / slug
        dest_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Descargando {len(image_urls)} imágenes a {dest_dir}")

        tasks = [
            self._download_one(url, dest_dir, slug, idx)
            for idx, url in enumerate(image_urls)
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        downloaded: list[str] = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.warning(f"Error descargando imagen {i}: {result}")
            elif result:
                downloaded.append(result)

        logger.info(f"Descargadas exitosamente: {len(downloaded)}/{len(image_urls)}")
        return downloaded

    async def _download_one(
        self,
        url: str,
        dest_dir: Path,
        slug: str,
        index: int,
    ) -> str | None:
        """Descarga una imagen individual con validación."""
        filename = f"{slug}_{index + 1:03d}.jpg"
        filepath = dest_dir / filename

        try:
            async with httpx.AsyncClient(
                timeout=self.TIMEOUT,
                follow_redirects=True,
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                content = response.content

                # Validar tamaño
                if len(content) < self.MIN_IMAGE_SIZE:
                    logger.debug(f"Imagen {index} muy pequeña ({len(content)} bytes), omitida")
                    return None

                if len(content) > self.MAX_IMAGE_SIZE:
                    logger.warning(f"Imagen {index} muy grande ({len(content)} bytes), omitida")
                    return None

                # Escribir archivo
                filepath.write_bytes(content)

                # Validar que es una imagen real con PIL
                try:
                    with Image.open(filepath) as img:
                        img.verify()
                    # Re-abrir para obtener dimensiones (verify() cierra el stream)
                    with Image.open(filepath) as img:
                        w, h = img.size
                        if w < 100 or h < 100:
                            logger.debug(f"Imagen {index} muy pequeña ({w}x{h}px), eliminada")
                            filepath.unlink(missing_ok=True)
                            return None
                except Exception as e:
                    logger.warning(f"Imagen {index} no es válida: {e}")
                    filepath.unlink(missing_ok=True)
                    return None

                logger.debug(f"Descargada: {filename} ({len(content):,} bytes)")
                return str(filepath)

        except httpx.HTTPError as e:
            logger.warning(f"HTTP error descargando imagen {index}: {e}")
            return None
        except Exception as e:
            logger.warning(f"Error inesperado descargando imagen {index}: {e}")
            filepath.unlink(missing_ok=True)
            return None
