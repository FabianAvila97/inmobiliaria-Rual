"""
Sanitización de texto extraído de Facebook.

Limpia HTML residual, emojis excesivos, y normaliza encoding.
"""

from __future__ import annotations

import re
import unicodedata


class TextSanitizer:
    """Limpia y normaliza texto de publicaciones de Facebook."""

    @staticmethod
    def sanitize(text: str) -> str:
        """
        Limpia texto crudo de Facebook.

        - Remueve HTML residual
        - Normaliza espacios y saltos de línea
        - Reduce emojis excesivos
        - Normaliza encoding Unicode
        """
        if not text:
            return ""

        # Normalizar Unicode
        text = unicodedata.normalize("NFKC", text)

        # Remover tags HTML residuales
        text = re.sub(r"<[^>]+>", " ", text)

        # Remover URLs de Facebook internos
        text = re.sub(r"https?://l\.facebook\.com/\S+", "", text)

        # Decodificar entidades HTML comunes
        replacements = {
            "&amp;": "&",
            "&lt;": "<",
            "&gt;": ">",
            "&quot;": '"',
            "&#39;": "'",
            "&nbsp;": " ",
        }
        for old, new in replacements.items():
            text = text.replace(old, new)

        # Reducir emojis repetidos (máximo 2 consecutivos)
        text = re.sub(r"([\U00010000-\U0010ffff])\1{2,}", r"\1\1", text)

        # Normalizar saltos de línea
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Normalizar espacios
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r" \n", "\n", text)
        text = re.sub(r"\n ", "\n", text)

        return text.strip()

    @staticmethod
    def extract_phone_numbers(text: str) -> list[str]:
        """Extrae números de teléfono del texto (para filtrarlos o usarlos)."""
        patterns = [
            r"\b\d{2}[\s-]?\d{4}[\s-]?\d{4}\b",  # MX: 33 1234 5678
            r"\b\d{3}[\s-]?\d{3}[\s-]?\d{4}\b",  # US: 123-456-7890
            r"\+?\d{1,3}[\s-]?\(?\d{2,3}\)?[\s-]?\d{3,4}[\s-]?\d{4}\b",  # Internacional
        ]
        numbers = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            numbers.extend(matches)
        return numbers
