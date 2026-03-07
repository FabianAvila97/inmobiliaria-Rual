"""
Modelos Pydantic para todo el pipeline.

Define las estructuras de datos que fluyen entre módulos.
Cada módulo recibe y devuelve estos modelos — nunca diccionarios sueltos.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field, HttpUrl


# ═══════════════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════════════

class StatusPropiedad(str, Enum):
    """Valor del campo 'status' en WP (venta / renta)."""
    VENTA = "venta"
    RENTA = "renta"
    DESCONOCIDO = "desconocido"


# Alias para compatibilidad con código previo
TipoPropiedad = StatusPropiedad


class TipoInmueble(str, Enum):
    """Opciones reales del combobox 'Tipo' en WP Admin."""
    CASA = "casa"
    DEPARTAMENTO = "departamento"
    TERRENO = "terreno"
    BODEGA = "bodega"
    LOCAL = "local"
    RANCHO = "rancho"
    TERRAZA = "terraza"
    DESCONOCIDO = "desconocido"


class Municipio(str, Enum):
    """Opciones reales del listbox 'Municipio' en WP Admin."""
    ZAPOPAN = "Zapopan"
    GUADALAJARA = "Guadalajara"
    TLAQUEPAQUE = "Tlaquepaque"
    TLAJOMULCO = "Tlajomulco de Zuñiga"
    TONALA = "Tonala"
    CHAPALA = "Chapala"
    DESCONOCIDO = ""


class PipelineStage(str, Enum):
    SCRAPING = "scraping"
    DOWNLOADING = "downloading"
    AI_ENHANCEMENT = "ai_enhancement"
    EXTRACTION = "extraction"
    ACF_INSPECTION = "acf_inspection"
    PREVIEW = "preview"
    BACKUP = "backup"
    PUBLISHING = "publishing"
    DONE = "done"
    ERROR = "error"


# ═══════════════════════════════════════════════════
# Facebook
# ═══════════════════════════════════════════════════

class FacebookPostData(BaseModel):
    """Datos crudos extraídos de una publicación de Facebook."""

    url: str
    text: str = ""
    image_urls: list[str] = Field(default_factory=list)
    author_name: str = ""
    post_date: str = ""
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    confidence: str = "medium"  # high, medium, low


# ═══════════════════════════════════════════════════
# AI
# ═══════════════════════════════════════════════════

class StructuredPropertyData(BaseModel):
    """Datos estructurados extraídos por IA + regex.

    Campos verificados contra WP Admin (post 711, marzo 2026).
    """

    # Precio y estado
    precio: Optional[str] = None                                   # → meta: price
    status: StatusPropiedad = StatusPropiedad.DESCONOCIDO          # → meta: status  ("venta"|"renta")

    # Tipo de inmueble
    tipo_inmueble: TipoInmueble = TipoInmueble.DESCONOCIDO         # → meta: tipo

    # Ubicación
    ubicacion: Optional[str] = None                                # → meta: location  (dirección completa)
    municipio: Municipio = Municipio.DESCONOCIDO                   # → meta: municipio  (listbox)
    lat: Optional[str] = None                                      # → meta: lat
    lng: Optional[str] = None                                      # → meta: lng

    # Características
    recamaras: Optional[int] = None                                # → meta: recamaras
    banos: Optional[float] = None                                  # → meta: banos  (acepta 4.5)
    estacionamientos: Optional[int] = None                         # → meta: estacionamientos
    metros_construccion: Optional[str] = None                      # → meta: metros_construccion
    metros_terreno: Optional[str] = None                           # → meta: metros_terreno

    # Contenido
    descripcion: Optional[str] = None                              # → meta: description

    # Flags
    destacada: bool = False                                        # → meta: featured
    orden: Optional[int] = None                                    # → meta: orden

    # Galería: IDs de adjuntos WP (se llenan tras subir imágenes)
    gallery_attachment_ids: list[int] = Field(default_factory=list)
    featured_image_id: Optional[int] = None                        # → featured_media

    # Extras no mapeados
    extras: dict[str, Any] = Field(default_factory=dict)


class AIEnhancedResult(BaseModel):
    """Resultado completo del procesamiento de IA."""

    title: str
    description: str
    meta_description: str
    structured_data: StructuredPropertyData
    raw_ai_response: str = ""
    provider_used: str = ""
    model_used: str = ""
    tokens_used: int = 0


# ═══════════════════════════════════════════════════
# ACF / WordPress
# ═══════════════════════════════════════════════════

class ACFFieldInfo(BaseModel):
    """Información de un campo ACF individual."""

    field_name: str
    field_key: str = ""
    field_type: str = "text"
    required: bool = False
    choices: list[str] = Field(default_factory=list)
    default_value: Any = None
    meta_keys: list[str] = Field(default_factory=list)


class ACFSchema(BaseModel):
    """Esquema completo de campos ACF para el CPT."""

    cpt_slug: str
    fields: list[ACFFieldInfo] = Field(default_factory=list)
    inspected_at: datetime = Field(default_factory=datetime.utcnow)
    inspection_method: str = ""  # "acf_rest", "sample_introspection", "custom_endpoint"


class MediaUploadResult(BaseModel):
    """Resultado de la subida de un archivo media a WP."""

    media_id: int
    source_url: str
    filename: str
    wp_url: str = ""


class PropertyDraft(BaseModel):
    """Datos completos para crear un draft en WordPress."""

    title: str
    content: str
    excerpt: str = ""
    status: str = "draft"
    slug: str = ""
    featured_media_id: int = 0
    meta_fields: dict[str, Any] = Field(default_factory=dict)
    gallery_media_ids: list[int] = Field(default_factory=list)
    acf_fields: dict[str, Any] = Field(default_factory=dict)


# ═══════════════════════════════════════════════════
# Pipeline
# ═══════════════════════════════════════════════════

class PipelineStatus(BaseModel):
    """Estado actual del pipeline."""

    stage: PipelineStage = PipelineStage.SCRAPING
    progress: float = 0.0  # 0.0 a 1.0
    message: str = ""
    errors: list[str] = Field(default_factory=list)


class PipelineResult(BaseModel):
    """Resultado final del pipeline completo."""

    success: bool
    facebook_url: str
    wp_post_id: Optional[int] = None
    wp_edit_url: Optional[str] = None
    wp_preview_url: Optional[str] = None

    facebook_data: Optional[FacebookPostData] = None
    ai_result: Optional[AIEnhancedResult] = None
    acf_schema: Optional[ACFSchema] = None
    uploaded_media: list[MediaUploadResult] = Field(default_factory=list)
    local_images: list[str] = Field(default_factory=list)

    backup_file: Optional[str] = None
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    duration_seconds: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    dry_run: bool = False


# ═══════════════════════════════════════════════════
# Backup
# ═══════════════════════════════════════════════════

class BackupRecord(BaseModel):
    """Registro de un backup realizado."""

    filepath: str
    total_posts: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    size_bytes: int = 0
    checksum: str = ""


# ═══════════════════════════════════════════════════
# API Request/Response
# ═══════════════════════════════════════════════════

class ScrapeRequest(BaseModel):
    """Request para iniciar el pipeline."""

    facebook_url: str = Field(..., description="URL pública de una publicación de Facebook")


class PreviewUpdateRequest(BaseModel):
    """Request para actualizar el preview antes de publicar."""

    title: str
    description: str
    meta_description: str = ""
    structured_data: dict[str, Any] = Field(default_factory=dict)
    featured_image_index: int = 0
    image_order: list[int] = Field(default_factory=list)


class PublishRequest(BaseModel):
    """Request para crear el draft en WordPress."""

    title: str
    description: str
    meta_description: str = ""
    structured_data: dict[str, Any] = Field(default_factory=dict)
    local_images: list[str] = Field(default_factory=list)
    featured_image_index: int = 0
    facebook_url: str = ""
