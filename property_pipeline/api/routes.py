"""
Endpoints de la API FastAPI.

Todos los endpoints del Property Pipeline.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from loguru import logger

from config.settings import get_settings
from models.schemas import PublishRequest, ScrapeRequest
from pipeline.orchestrator import PipelineOrchestrator
from wordpress.acf_inspector import ACFInspector
from wordpress.backup import BackupManager
from wordpress.client import WordPressClient

router = APIRouter(prefix="/api", tags=["pipeline"])

# Instancia singleton del orquestador (por request en producción usaríamos DI)
_orchestrator = PipelineOrchestrator()


# ═══════════════════════════════════════════════════
# Pipeline
# ═══════════════════════════════════════════════════

@router.post("/scrape")
async def scrape_facebook(request: ScrapeRequest):
    """
    Paso 1: Procesar URL de Facebook.
    Extrae contenido, descarga imágenes, mejora con IA.
    Devuelve preview para edición.
    """
    logger.info(f"Recibida URL: {request.facebook_url}")
    result = await _orchestrator.process_url(request.facebook_url)

    if not result.get("success"):
        raise HTTPException(
            status_code=422,
            detail=result.get("error", "Error procesando la URL"),
        )

    return result


@router.post("/publish")
async def publish_draft(request: PublishRequest):
    """
    Paso 2: Crear draft en WordPress.
    Recibe datos editados por el usuario y crea el draft.
    """
    logger.info(f"Creando draft: {request.title}")
    result = await _orchestrator.create_draft(request)

    if not result.get("success"):
        raise HTTPException(
            status_code=500,
            detail=result.get("error", "Error creando el draft"),
        )

    return result


@router.get("/status")
async def get_pipeline_status():
    """Estado actual del pipeline."""
    status = _orchestrator.status
    return {
        "stage": status.stage.value,
        "progress": status.progress,
        "message": status.message,
        "errors": status.errors,
    }


# ═══════════════════════════════════════════════════
# WordPress
# ═══════════════════════════════════════════════════

@router.get("/wp/test")
async def test_wordpress_connection():
    """Prueba la conexión a WordPress."""
    client = WordPressClient()
    return await client.test_connection()


@router.get("/wp/acf-schema")
async def get_acf_schema():
    """Inspecciona y devuelve el esquema ACF del CPT propiedad."""
    inspector = ACFInspector()
    schema = await inspector.inspect(force_refresh=True)
    return {
        "cpt_slug": schema.cpt_slug,
        "inspection_method": schema.inspection_method,
        "inspected_at": schema.inspected_at.isoformat(),
        "fields": [f.model_dump() for f in schema.fields],
    }


# ═══════════════════════════════════════════════════
# Backups
# ═══════════════════════════════════════════════════

@router.post("/backup")
async def create_backup():
    """Crea un backup manual de todas las propiedades."""
    backup_mgr = BackupManager()
    record = await backup_mgr.create_backup(reason="manual")
    return record.model_dump()


@router.get("/backups")
async def list_backups():
    """Lista todos los backups existentes."""
    backup_mgr = BackupManager()
    records = await backup_mgr.list_backups()
    return [r.model_dump() for r in records]


# ═══════════════════════════════════════════════════
# Health
# ═══════════════════════════════════════════════════

@router.get("/health")
async def health_check():
    """Health check del sistema."""
    settings = get_settings()
    return {
        "status": "ok",
        "ai_provider": settings.ai_provider.value,
        "dry_run": settings.dry_run,
        "wp_url": settings.wp_base_url,
    }
