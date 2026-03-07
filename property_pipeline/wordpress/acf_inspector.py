"""
Inspector dinámico de campos ACF del CPT propiedades.

NO asume qué campos existen — los descubre consultando WordPress.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from loguru import logger

from models.schemas import ACFFieldInfo, ACFSchema
from wordpress.client import WordPressClient


class ACFInspector:
    """Inspecciona dinámicamente los campos ACF/meta del CPT propiedad."""

    # Schema verificado en vivo contra WP Admin (post 711)
    # Fuente: Playwright inspection de admin/post.php?post=711&action=edit
    # Nota: gallery_urls existe en admin pero NO se usa (la galería va en post_content como bloque Gutenberg)
    KNOWN_FIELD_MAP: dict[str, list[str]] = {
        # — Campos de precio y estado —
        "price":               ["price", "precio"],
        "status":              ["status", "estatus"],           # "venta" | "renta"
        # — Tipo de inmueble —
        "tipo":                ["tipo", "type"],                # "casa"|"departamento"|"terreno"|"bodega"|"local"|"rancho"|"terraza"
        # — Ubicación —
        "location":            ["location", "ubicacion", "ubicación"],
        "municipio":           ["municipio"],                   # listbox: Zapopan|Guadalajara|Tlaquepaque|Tlajomulco de Zuñiga|Tonala|Chapala
        "lat":                 ["lat", "latitude"],
        "lng":                 ["lng", "longitude"],
        # — Características —
        "recamaras":           ["recamaras"],
        "banos":               ["baños", "banos"],
        "estacionamientos":    ["estacionamientos"],
        "metros_construccion": ["metros_construccion", "metros-construccion"],
        "metros_terreno":      ["metros_terreno", "metros-terreno"],
        # — Contenido —
        "description":         ["description", "descripcion", "descripción"],
        "specs":               ["specs", "detalles", "caracteristicas"],
        # — Flags y extras —
        "featured":            ["featured", "destacada"],       # checkbox
        "orden":               ["orden", "order"],              # int, menor = primero
        # — Medios (se gestionan por ID, no URL) —
        # "ficha_tecnica" se sube por Media Library y se guarda el ID del adjunto
        "ficha_tecnica":       ["ficha_tecnica", "ficha-tecnica"],
        # gallery_urls NO se usa — las imágenes van en post_content como bloque Gutenberg Gallery
    }

    def __init__(self, client: WordPressClient | None = None) -> None:
        self._client = client or WordPressClient()
        self._cached_schema: ACFSchema | None = None

    async def inspect(self, force_refresh: bool = False) -> ACFSchema:
        """
        Inspecciona el esquema real del CPT propiedad.

        Estrategia en cascada:
        1. ACF REST API (si disponible)
        2. Introspección por muestra (leer una propiedad existente)
        3. Esquema basado en código PHP conocido

        Returns:
            ACFSchema con los campos detectados.
        """
        if self._cached_schema and not force_refresh:
            return self._cached_schema

        # Intentar Nivel 1: ACF REST API
        schema = await self._inspect_via_acf_rest()
        if schema and schema.fields:
            self._cached_schema = schema
            return schema

        # Intentar Nivel 2: Introspección por muestra
        schema = await self._inspect_via_sample()
        if schema and schema.fields:
            self._cached_schema = schema
            return schema

        # Nivel 3: Esquema basado en código PHP
        logger.warning("Usando esquema basado en código PHP (no verificado contra WP)")
        schema = self._build_from_known_fields()
        self._cached_schema = schema
        return schema

    async def _inspect_via_acf_rest(self) -> ACFSchema | None:
        """Intenta obtener campos vía ACF REST API plugin."""
        try:
            # ACF Pro expone: /wp-json/acf/v3/propiedades
            url = f"{self._client._wp_base}/wp-json/acf/v3/propiedades"
            data = await self._client.get(url, params={"per_page": 1})

            if isinstance(data, list) and data:
                # Analizar los campos del primer item
                item = data[0]
                acf_data = item.get("acf", {})
                fields = []
                for key, value in acf_data.items():
                    field_type = self._infer_type(value)
                    fields.append(ACFFieldInfo(
                        field_name=key,
                        field_type=field_type,
                        required=False,
                        meta_keys=[key],
                    ))

                logger.info(f"ACF REST API: detectados {len(fields)} campos")
                return ACFSchema(
                    cpt_slug="propiedad",
                    fields=fields,
                    inspection_method="acf_rest",
                )

        except Exception as e:
            logger.debug(f"ACF REST API no disponible: {e}")

        return None

    async def _inspect_via_sample(self) -> ACFSchema | None:
        """Inspecciona campos leyendo una propiedad existente vía REST estándar."""
        try:
            url = self._client.cpt_endpoint
            data = await self._client.get(url, params={"per_page": 1, "status": "publish,draft"})

            if not isinstance(data, list) or not data:
                logger.info("No hay propiedades existentes para inspeccionar")
                return None

            item = data[0]
            fields: list[ACFFieldInfo] = []

            # Detectar campos REST que están registrados (register_rest_field)
            for api_key, meta_keys in self.KNOWN_FIELD_MAP.items():
                if api_key in item:
                    value = item[api_key]
                    field_type = self._infer_type(value)
                    fields.append(ACFFieldInfo(
                        field_name=api_key,
                        field_type=field_type,
                        required=False,
                        meta_keys=meta_keys,
                    ))

            # Revisar meta fields adicionales
            meta = item.get("meta", {})
            if isinstance(meta, dict):
                for key, value in meta.items():
                    if key not in [f.field_name for f in fields]:
                        fields.append(ACFFieldInfo(
                            field_name=key,
                            field_type=self._infer_type(value),
                            required=False,
                            meta_keys=[key],
                        ))

            logger.info(f"Introspección por muestra: detectados {len(fields)} campos")
            return ACFSchema(
                cpt_slug="propiedad",
                fields=fields,
                inspection_method="sample_introspection",
            )

        except Exception as e:
            logger.warning(f"Error en introspección por muestra: {e}")
            return None

    def _build_from_known_fields(self) -> ACFSchema:
        """Construye esquema desde los campos conocidos del código PHP."""
        fields = []
        type_hints = {
            "price": "text",
            "location": "text",
            "status": "text",
            "specs": "textarea",
            "description": "textarea",
            "tipo": "select",
            "recamaras": "number",
            "banos": "number",
            "estacionamientos": "number",
            "metros_construccion": "text",
            "metros_terreno": "text",
            "ficha_tecnica": "file",
            "featured": "true_false",
            "lat": "text",
            "lng": "text",
            "orden": "number",
        }

        for api_key, meta_keys in self.KNOWN_FIELD_MAP.items():
            fields.append(ACFFieldInfo(
                field_name=api_key,
                field_type=type_hints.get(api_key, "text"),
                required=False,
                meta_keys=meta_keys,
            ))

        return ACFSchema(
            cpt_slug="propiedad",
            fields=fields,
            inspection_method="known_php_fields",
        )

    def _infer_type(self, value: Any) -> str:
        """Infiere el tipo de campo ACF a partir de un valor."""
        if isinstance(value, bool):
            return "true_false"
        if isinstance(value, int):
            return "number"
        if isinstance(value, float):
            return "number"
        if isinstance(value, list):
            return "gallery" if value and isinstance(value[0], (str, dict)) else "repeater"
        if isinstance(value, dict):
            return "group"
        if isinstance(value, str):
            if len(value) > 200:
                return "textarea"
            return "text"
        return "text"

    def map_extracted_data(
        self,
        extracted: dict[str, Any],
        schema: ACFSchema,
    ) -> dict[str, Any]:
        """
        Mapea datos extraídos a campos ACF existentes.

        Solo incluye campos que existen en el esquema.
        Si un campo extraído no tiene correspondencia, se omite con warning.

        Args:
            extracted: Diccionario de datos extraídos (e.g., {"precio": "2850000"}).
            schema: Esquema ACF real del CPT.

        Returns:
            Diccionario mapeado listo para enviar a WP.
        """
        available_fields = {f.field_name for f in schema.fields}
        available_meta_keys: dict[str, str] = {}
        for f in schema.fields:
            for mk in f.meta_keys:
                available_meta_keys[mk] = f.field_name

        mapped: dict[str, Any] = {}
        unmapped: list[str] = []

        # Mapping de nombres extraídos a meta_keys de WP
        EXTRACT_TO_META = {
            "precio": "price",
            "tipo": "tipo",
            "recamaras": "recamaras",
            "banos": "banos",
            "estacionamientos": "estacionamientos",
            "metros_construccion": "metros_construccion",
            "metros_terreno": "metros_terreno",
            "ubicacion": "location",
            "colonia": "location",  # fallback a location si no hay campo colonia
        }

        for extract_key, value in extracted.items():
            if value is None or value == "" or value == "desconocido":
                continue

            # Buscar en el mapping directo
            meta_key = EXTRACT_TO_META.get(extract_key, extract_key)

            if meta_key in available_fields:
                mapped[meta_key] = value
            elif meta_key in available_meta_keys:
                mapped[available_meta_keys[meta_key]] = value
            else:
                # Buscar en meta_keys alternativos
                found = False
                for field in schema.fields:
                    if extract_key in field.meta_keys:
                        mapped[field.field_name] = value
                        found = True
                        break
                if not found:
                    unmapped.append(extract_key)

        if unmapped:
            logger.warning(
                f"Campos extraídos sin correspondencia en ACF: {unmapped}. "
                "Estos campos NO se escribirán en WordPress."
            )

        logger.info(f"Campos mapeados: {list(mapped.keys())}")
        return mapped
