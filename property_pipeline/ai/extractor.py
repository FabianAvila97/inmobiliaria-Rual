"""
Extractor de datos estructurados usando regex + IA.

Primera pasada con regex (rápido, sin costo), luego IA para lo que regex no captura.
"""

from __future__ import annotations

import re
from typing import Any

from loguru import logger
from models.schemas import StructuredPropertyData, TipoPropiedad


class StructuredExtractor:
    """Extrae datos inmobiliarios de texto usando patrones regex."""

    # Patrones de precio mexicano
    PRICE_PATTERNS = [
        # $2,850,000 o $2.850.000
        r'\$\s*([\d]{1,3}(?:[,.][\d]{3})*(?:\.\d{2})?)',
        # 2,850,000 MXN o 2850000 pesos
        r'([\d]{1,3}(?:[,.][\d]{3})+)\s*(?:MXN|pesos|mxn)',
        # 2.8 mdp, 2.8 millones
        r'([\d]+\.?\d*)\s*(?:mdp|millones?(?:\s*de\s*pesos)?)',
        # $28,500/mes (renta)
        r'\$\s*([\d]{1,3}(?:[,.][\d]{3})*)\s*/?\s*(?:mes|mensual)',
        # Solo número grande que parece precio
        r'(?:precio|costo|valor)[\s:]*\$?\s*([\d]{1,3}(?:[,.][\d]{3})*)',
    ]

    ROOMS_PATTERNS = [
        r'(\d+)\s*(?:rec[aá]maras?|habitaciones?|cuartos?|dormitorios?|rec\b)',
        r'(?:rec[aá]maras?|habitaciones?)\s*[:=]?\s*(\d+)',
    ]

    BATH_PATTERNS = [
        r'(\d+\.?\d*)\s*(?:ba[ñn]os?|wc|sanitarios?)',
        r'(?:ba[ñn]os?)\s*[:=]?\s*(\d+\.?\d*)',
    ]

    PARKING_PATTERNS = [
        r'(\d+)\s*(?:estacionamientos?|cajones?|garages?|cocheras?|parking)',
        r'(?:estacionamientos?|cocheras?)\s*[:=]?\s*(\d+)',
    ]

    M2_CONSTRUCTION_PATTERNS = [
        r'(\d+\.?\d*)\s*(?:m[2²]|metros?)\s*(?:de\s*)?(?:construcci[oó]n|const\.?|construidos?)',
        r'(?:construcci[oó]n|const\.?)\s*[:=]?\s*(\d+\.?\d*)\s*(?:m[2²]|metros?)?',
    ]

    M2_TERRAIN_PATTERNS = [
        r'(\d+\.?\d*)\s*(?:m[2²]|metros?)\s*(?:de\s*)?(?:terreno|lote|tierra)',
        r'(?:terreno|lote)\s*[:=]?\s*(\d+\.?\d*)\s*(?:m[2²]|metros?)?',
    ]

    TIPO_VENTA_KEYWORDS = [
        r'\b(?:venta|vendo|se\s+vende|en\s+venta|oportunidad\s+de\s+compra)\b',
    ]

    TIPO_RENTA_KEYWORDS = [
        r'\b(?:renta|rento|se\s+renta|en\s+renta|alquiler|arriendo)\b',
    ]

    COLONIA_PATTERNS = [
        r'(?:col(?:onia)?\.?\s+|fracc(?:ionamiento)?\.?\s+|residencial\s+)([A-ZÁ-Ú][a-záéíóúñ]+(?:\s+[A-ZÁ-Ú]?[a-záéíóúñ]+)*)',
        r'(?:en\s+)([A-ZÁ-Ú][a-záéíóúñ]+(?:\s+[A-ZÁ-Ú]?[a-záéíóúñ]+){0,3})(?:\s*,\s*(?:Guadalajara|Zapopan|Tlaquepaque|Tonalá|Jalisco))',
    ]

    def extract(self, text: str) -> StructuredPropertyData:
        """
        Extrae datos estructurados de texto libre.

        Args:
            text: Texto crudo de la publicación.

        Returns:
            StructuredPropertyData con los campos detectados.
        """
        if not text:
            return StructuredPropertyData()

        text_lower = text.lower()

        data = StructuredPropertyData(
            precio=self._extract_price(text),
            tipo=self._extract_tipo(text_lower),
            recamaras=self._extract_int(text_lower, self.ROOMS_PATTERNS),
            banos=self._extract_int(text_lower, self.BATH_PATTERNS),
            estacionamientos=self._extract_int(text_lower, self.PARKING_PATTERNS),
            metros_construccion=self._extract_measurement(text_lower, self.M2_CONSTRUCTION_PATTERNS),
            metros_terreno=self._extract_measurement(text_lower, self.M2_TERRAIN_PATTERNS),
            colonia=self._extract_colonia(text),
        )

        logger.debug(f"Regex extrajo: {data.model_dump(exclude_none=True)}")
        return data

    def _extract_price(self, text: str) -> str | None:
        """Extrae y normaliza precio."""
        for pattern in self.PRICE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                raw = match.group(1)
                # Detectar si es MDP
                if re.search(r'mdp|millones', text[match.start():match.end() + 20], re.IGNORECASE):
                    try:
                        num = float(raw) * 1_000_000
                        return str(int(num))
                    except ValueError:
                        pass
                # Limpiar formato
                cleaned = raw.replace(",", "").replace(".", "")
                if cleaned.isdigit() and int(cleaned) > 1000:
                    return cleaned
        return None

    def _extract_tipo(self, text_lower: str) -> TipoPropiedad:
        """Detecta tipo de operación."""
        has_venta = any(re.search(p, text_lower) for p in self.TIPO_VENTA_KEYWORDS)
        has_renta = any(re.search(p, text_lower) for p in self.TIPO_RENTA_KEYWORDS)

        if has_venta and not has_renta:
            return TipoPropiedad.VENTA
        elif has_renta and not has_venta:
            return TipoPropiedad.RENTA
        elif has_venta and has_renta:
            # Si dice ambos, probablemente venta (renta a veces aparece como "no renta")
            return TipoPropiedad.VENTA
        return TipoPropiedad.DESCONOCIDO

    def _extract_int(self, text: str, patterns: list[str]) -> int | None:
        """Extrae un entero usando una lista de patrones."""
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                for group in match.groups():
                    if group:
                        try:
                            return int(float(group))
                        except ValueError:
                            continue
        return None

    def _extract_measurement(self, text: str, patterns: list[str]) -> str | None:
        """Extrae una medida en m²."""
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                for group in match.groups():
                    if group:
                        return group
        return None

    def _extract_colonia(self, text: str) -> str | None:
        """Extrae nombre de colonia/fraccionamiento."""
        for pattern in self.COLONIA_PATTERNS:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return None

    def merge_with_ai(
        self,
        regex_data: StructuredPropertyData,
        ai_data: StructuredPropertyData,
    ) -> StructuredPropertyData:
        """
        Fusiona datos de regex y de IA.
        Regex tiene prioridad para datos numéricos claros.
        IA tiene prioridad para datos contextuales.
        """
        merged = StructuredPropertyData(
            precio=regex_data.precio or ai_data.precio,
            tipo=regex_data.tipo if regex_data.tipo != TipoPropiedad.DESCONOCIDO else ai_data.tipo,
            recamaras=regex_data.recamaras if regex_data.recamaras is not None else ai_data.recamaras,
            banos=regex_data.banos if regex_data.banos is not None else ai_data.banos,
            estacionamientos=regex_data.estacionamientos if regex_data.estacionamientos is not None else ai_data.estacionamientos,
            metros_construccion=regex_data.metros_construccion or ai_data.metros_construccion,
            metros_terreno=regex_data.metros_terreno or ai_data.metros_terreno,
            ubicacion=ai_data.ubicacion or regex_data.ubicacion,
            colonia=regex_data.colonia or ai_data.colonia,
        )
        return merged
