"""
Cliente HTTP base para la REST API de WordPress.

Maneja autenticación, retry, rate limiting y logging.
Todos los módulos de WordPress usan este cliente.
"""

from __future__ import annotations

import base64
from typing import Any

import httpx
from loguru import logger

from config.settings import get_settings


class WordPressClient:
    """Cliente base para la REST API de WordPress."""

    MAX_RETRIES = 3
    TIMEOUT = 30

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.wp_api_url
        self._wp_base = settings.wp_base_url
        self._cpt_slug = settings.wp_cpt_slug

        # Application Password auth (base64 encode)
        user, password = settings.wp_auth
        credentials = f"{user}:{password}"
        token = base64.b64encode(credentials.encode()).decode()

        self._headers = {
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    @property
    def cpt_endpoint(self) -> str:
        """Endpoint del Custom Post Type."""
        return f"{self._base_url}/{self._cpt_slug}"

    @property
    def media_endpoint(self) -> str:
        """Endpoint de media."""
        return f"{self._base_url}/media"

    async def get(self, url: str, params: dict | None = None) -> dict | list:
        """GET request con retry."""
        return await self._request("GET", url, params=params)

    async def post(self, url: str, json_data: dict | None = None) -> dict:
        """POST request con retry."""
        return await self._request("POST", url, json_data=json_data)

    async def post_multipart(
        self,
        url: str,
        files: dict,
        data: dict | None = None,
    ) -> dict:
        """POST multipart (para subir archivos)."""
        headers = {k: v for k, v in self._headers.items() if k != "Content-Type"}

        async with httpx.AsyncClient(timeout=60) as client:
            for attempt in range(self.MAX_RETRIES):
                try:
                    response = await client.post(
                        url,
                        headers=headers,
                        files=files,
                        data=data or {},
                    )
                    response.raise_for_status()
                    return response.json()
                except httpx.HTTPStatusError as e:
                    logger.error(
                        f"HTTP {e.response.status_code} en POST multipart {url}: "
                        f"{e.response.text[:500]}"
                    )
                    if attempt < self.MAX_RETRIES - 1 and e.response.status_code >= 500:
                        continue
                    raise
                except httpx.RequestError as e:
                    logger.warning(f"Request error (intento {attempt + 1}): {e}")
                    if attempt < self.MAX_RETRIES - 1:
                        continue
                    raise

        raise RuntimeError("Max retries exceeded")

    async def _request(
        self,
        method: str,
        url: str,
        params: dict | None = None,
        json_data: dict | None = None,
    ) -> Any:
        """Request HTTP genérico con retry y logging."""
        async with httpx.AsyncClient(timeout=self.TIMEOUT) as client:
            for attempt in range(self.MAX_RETRIES):
                try:
                    response = await client.request(
                        method,
                        url,
                        headers=self._headers,
                        params=params,
                        json=json_data,
                    )
                    response.raise_for_status()

                    # Registrar headers de rate limit si vienen
                    remaining = response.headers.get("X-WP-TotalPages")
                    if remaining:
                        logger.debug(f"WP Total Pages: {remaining}")

                    return response.json()

                except httpx.HTTPStatusError as e:
                    status = e.response.status_code
                    body = e.response.text[:500]
                    logger.error(f"HTTP {status} en {method} {url}: {body}")

                    # No reintentar errores de cliente (4xx) excepto 429
                    if 400 <= status < 500 and status != 429:
                        raise

                    if attempt < self.MAX_RETRIES - 1:
                        import asyncio
                        wait = (attempt + 1) * 2
                        logger.info(f"Reintentando en {wait}s...")
                        await asyncio.sleep(wait)
                        continue
                    raise

                except httpx.RequestError as e:
                    logger.warning(f"Request error (intento {attempt + 1}): {e}")
                    if attempt < self.MAX_RETRIES - 1:
                        import asyncio
                        await asyncio.sleep((attempt + 1) * 2)
                        continue
                    raise

        raise RuntimeError(f"Max retries exceeded for {method} {url}")

    async def test_connection(self) -> dict:
        """Prueba la conexión a WordPress y devuelve info básica."""
        try:
            # Intentar leer el CPT schema
            url = f"{self._base_url}/types/{self._cpt_slug}"
            result = await self.get(url)
            logger.info(f"Conexión a WordPress exitosa. CPT: {result.get('name', 'unknown')}")
            return {
                "success": True,
                "cpt_name": result.get("name"),
                "cpt_slug": result.get("slug"),
                "rest_base": result.get("rest_base"),
            }
        except Exception as e:
            logger.error(f"Error conectando a WordPress: {e}")
            return {
                "success": False,
                "error": str(e),
            }
