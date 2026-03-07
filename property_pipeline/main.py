"""
Property Pipeline — Entry Point.

Servidor FastAPI que sirve la API y el dashboard.
"""

from __future__ import annotations

import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from loguru import logger

from api.routes import router
from config.settings import get_settings

# Configurar logging
settings = get_settings()
logger.remove()
logger.add(
    sys.stderr,
    level=settings.log_level,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
)
logger.add(
    str(settings.logs_dir / "pipeline.log"),
    rotation="10 MB",
    retention="30 days",
    level="DEBUG",
)

# Crear app FastAPI
app = FastAPI(
    title="Property Pipeline",
    description="Herramienta interna para publicar propiedades desde Facebook a WordPress",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, restringir a dominios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar rutas de API
app.include_router(router)

# Servir archivos estáticos del dashboard
dashboard_dir = Path(__file__).parent / "dashboard"
if dashboard_dir.exists():
    app.mount("/static", StaticFiles(directory=str(dashboard_dir)), name="dashboard_static")

# Servir imágenes descargadas
assets_dir = settings.assets_dir
app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/")
async def serve_dashboard():
    """Sirve el dashboard principal."""
    index_file = dashboard_dir / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "Property Pipeline API activa. Dashboard no encontrado."}


@app.on_event("startup")
async def startup():
    logger.info("=" * 60)
    logger.info("🏠 Property Pipeline iniciado")
    logger.info(f"   AI Provider: {settings.ai_provider.value}")
    logger.info(f"   WP URL: {settings.wp_base_url}")
    logger.info(f"   Dry Run: {settings.dry_run}")
    logger.info(f"   Dashboard: http://{settings.host}:{settings.port}")
    logger.info("=" * 60)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=settings.log_level.lower(),
    )
