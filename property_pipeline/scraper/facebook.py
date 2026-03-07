"""
Scraper de publicaciones públicas de Facebook usando Playwright.

Estrategia: múltiples niveles de selectores con fallback.
Facebook cambia su DOM frecuentemente — los selectores están organizados
por prioridad para facilitar mantenimiento.
"""

from __future__ import annotations

import asyncio
import random
import re
from datetime import datetime

from loguru import logger
from playwright.async_api import async_playwright, Page, Browser

from models.schemas import FacebookPostData


class FacebookScraper:
    """Scraper de publicaciones públicas de Facebook."""

    # ── Selectores organizados por prioridad ──────────────
    # Nivel 1: Selectores semánticos/aria (más estables)
    # Nivel 2: Selectores por atributo data-*
    # Nivel 3: Selectores por clase CSS (menos estables)

    POST_TEXT_SELECTORS = [
        # Nivel 1 — Semánticos
        '[data-ad-preview="message"]',
        '[data-testid="post_message"]',
        # Nivel 2 — Atributos data
        'div[data-ad-comet-preview="message"]',
        # Nivel 3 — Selectores por estructura
        'div[dir="auto"][style*="text-align"]',
        'div.x1iorvi4[dir="auto"]',
        'div.xdj266r[dir="auto"]',
        # Nivel 4 — Fallback amplio
        'div[dir="auto"]',
    ]

    IMAGE_SELECTORS = [
        # Nivel 1 — Imágenes dentro del post
        'div[role="article"] img[src*="scontent"]',
        'img[src*="fbcdn.net"]',
        # Nivel 2 — Imágenes en galería
        'div[role="article"] a[href*="/photo"] img',
        'div[role="article"] img[alt]',
        # Nivel 3 — Fallback
        'img[src*="scontent"][width]',
    ]

    CLOSE_LOGIN_SELECTORS = [
        'div[role="dialog"] div[aria-label="Close"]',
        'div[role="dialog"] div[aria-label="Cerrar"]',
        'div[role="banner"] ~ div[role="dialog"] [aria-label*="lose"]',
        '[data-testid="royal_close_button"]',
    ]

    def __init__(self, headless: bool = True) -> None:
        self._headless = headless
        self._browser: Browser | None = None

    async def scrape(self, url: str) -> FacebookPostData:
        """
        Extrae texto e imágenes de una publicación pública de Facebook.

        Args:
            url: URL completa de la publicación de Facebook.

        Returns:
            FacebookPostData con el contenido extraído.

        Raises:
            ValueError: Si la URL no parece ser de Facebook.
            RuntimeError: Si no se puede extraer contenido.
        """
        self._validate_url(url)
        logger.info(f"Iniciando scraping de: {url}")

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=self._headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
            )

            context = await browser.new_context(
                viewport={"width": 1280, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
                locale="es-MX",
            )

            page = await context.new_page()

            try:
                # Navegar a la URL
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)

                # Esperar a que cargue el contenido principal
                await page.wait_for_timeout(random.randint(2000, 4000))

                # Cerrar diálogos de login si aparecen
                await self._close_login_dialog(page)

                # Scroll para cargar imágenes lazy
                await self._scroll_for_images(page)

                # Extraer texto
                text, text_confidence = await self._extract_text(page)

                # Extraer URLs de imágenes
                image_urls = await self._extract_images(page)

                # Determinar confianza general
                confidence = "high" if text and len(image_urls) > 0 else (
                    "medium" if text or image_urls else "low"
                )

                result = FacebookPostData(
                    url=url,
                    text=text,
                    image_urls=image_urls,
                    scraped_at=datetime.utcnow(),
                    confidence=confidence,
                )

                logger.info(
                    f"Scraping completado: {len(text)} chars, "
                    f"{len(image_urls)} imágenes, confianza: {confidence}"
                )
                return result

            except Exception as e:
                logger.error(f"Error durante scraping: {e}")
                raise RuntimeError(f"Error al hacer scraping de Facebook: {e}") from e

            finally:
                await context.close()
                await browser.close()

    def _validate_url(self, url: str) -> None:
        """Valida que la URL sea de Facebook."""
        patterns = [
            r"https?://(www\.)?facebook\.com/",
            r"https?://(www\.)?fb\.com/",
            r"https?://m\.facebook\.com/",
            r"https?://web\.facebook\.com/",
        ]
        if not any(re.match(p, url) for p in patterns):
            raise ValueError(
                f"URL no parece ser de Facebook: {url}. "
                "Debe comenzar con https://www.facebook.com/ o similar."
            )

    async def _close_login_dialog(self, page: Page) -> None:
        """Intenta cerrar el diálogo de login de Facebook."""
        for selector in self.CLOSE_LOGIN_SELECTORS:
            try:
                el = page.locator(selector).first
                if await el.is_visible(timeout=1000):
                    await el.click()
                    logger.debug(f"Cerrado diálogo con selector: {selector}")
                    await page.wait_for_timeout(500)
                    return
            except Exception:
                continue

        logger.debug("No se encontró diálogo de login para cerrar")

    async def _scroll_for_images(self, page: Page) -> None:
        """Hace scroll para cargar imágenes lazy-loaded."""
        for _ in range(3):
            await page.evaluate("window.scrollBy(0, 600)")
            await page.wait_for_timeout(random.randint(500, 1000))
        # Volver arriba
        await page.evaluate("window.scrollTo(0, 0)")
        await page.wait_for_timeout(500)

    async def _extract_text(self, page: Page) -> tuple[str, str]:
        """
        Extrae el texto de la publicación.

        Returns:
            Tupla (texto, nivel_de_confianza)
        """
        for i, selector in enumerate(self.POST_TEXT_SELECTORS):
            try:
                elements = page.locator(selector)
                count = await elements.count()

                if count == 0:
                    continue

                # Recolectar texto de todos los elementos que coincidan
                texts: list[str] = []
                for j in range(min(count, 5)):  # Máximo 5 elementos
                    el = elements.nth(j)
                    if await el.is_visible(timeout=1000):
                        text = await el.inner_text(timeout=2000)
                        if text and len(text.strip()) > 20:
                            texts.append(text.strip())

                if texts:
                    # Tomar el texto más largo (probablemente el post real)
                    best = max(texts, key=len)
                    confidence = "high" if i < 2 else ("medium" if i < 4 else "low")
                    logger.debug(
                        f"Texto encontrado con selector[{i}]: {selector} "
                        f"({len(best)} chars, confianza: {confidence})"
                    )
                    return best, confidence

            except Exception as e:
                logger.debug(f"Selector[{i}] falló: {selector} — {e}")
                continue

        logger.warning("No se pudo extraer texto con ningún selector")
        return "", "low"

    async def _extract_images(self, page: Page) -> list[str]:
        """Extrae URLs de imágenes del post."""
        all_urls: set[str] = set()

        for i, selector in enumerate(self.IMAGE_SELECTORS):
            try:
                elements = page.locator(selector)
                count = await elements.count()

                for j in range(count):
                    el = elements.nth(j)
                    src = await el.get_attribute("src", timeout=1000)
                    if src and self._is_valid_image_url(src):
                        all_urls.add(src)

            except Exception as e:
                logger.debug(f"Image selector[{i}] falló: {e}")
                continue

        # Filtrar y ordenar
        filtered = [
            url for url in all_urls
            if not self._is_icon_or_avatar(url)
        ]

        logger.info(f"Imágenes extraídas: {len(filtered)} (de {len(all_urls)} candidatas)")
        return sorted(filtered)

    def _is_valid_image_url(self, url: str) -> bool:
        """Verifica si una URL parece ser una imagen válida de FB."""
        if not url or len(url) < 20:
            return False
        # Debe ser de CDN de Facebook
        return any(domain in url for domain in [
            "scontent", "fbcdn.net", "fbsbx.com", "xx.fbcdn"
        ])

    def _is_icon_or_avatar(self, url: str) -> bool:
        """Filtra iconos, avatares y emojis (imágenes pequeñas)."""
        small_indicators = [
            "/s32x32/", "/s48x48/", "/s60x60/", "/s100x100/",
            "/cp0/", "/emoji/", "/rsrc/",
            "static.xx.fbcdn.net",
        ]
        return any(ind in url for ind in small_indicators)
