"""
Módulo de backup de propiedades antes de cualquier operación.

Implementa la Opción Recomendada: Backup vía REST API + verificación.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from loguru import logger

from config.settings import get_settings
from models.schemas import BackupRecord
from wordpress.client import WordPressClient


class BackupManager:
    """Gestiona backups de propiedades antes de operaciones de escritura."""

    def __init__(self, client: WordPressClient | None = None) -> None:
        self._client = client or WordPressClient()
        self._settings = get_settings()

    async def create_backup(self, reason: str = "pre_operation") -> BackupRecord:
        """
        Crea un backup completo de todas las propiedades vía REST API.

        Args:
            reason: Razón del backup (se incluye en el nombre del archivo).

        Returns:
            BackupRecord con la información del backup creado.
        """
        logger.info(f"Iniciando backup ({reason})...")

        # Descargar todas las propiedades (paginado)
        all_posts = await self._fetch_all_properties()

        # Generar nombre de archivo
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{reason}.json"
        filepath = self._settings.backups_dir / filename

        # Construir el objeto de backup
        backup_data = {
            "meta": {
                "created_at": datetime.utcnow().isoformat(),
                "reason": reason,
                "total_posts": len(all_posts),
                "wp_url": self._settings.wp_base_url,
                "cpt": self._settings.wp_cpt_slug,
            },
            "posts": all_posts,
        }

        # Escribir archivo
        json_str = json.dumps(backup_data, ensure_ascii=False, indent=2)
        filepath.write_text(json_str, encoding="utf-8")

        # Calcular checksum
        checksum = hashlib.sha256(json_str.encode()).hexdigest()

        # Verificar integridad
        verify_data = json.loads(filepath.read_text(encoding="utf-8"))
        verify_count = len(verify_data.get("posts", []))
        if verify_count != len(all_posts):
            raise RuntimeError(
                f"Verificación de backup falló: escritos {len(all_posts)}, "
                f"leídos {verify_count}"
            )

        record = BackupRecord(
            filepath=str(filepath),
            total_posts=len(all_posts),
            size_bytes=filepath.stat().st_size,
            checksum=checksum,
        )

        logger.info(
            f"Backup creado: {filename} — "
            f"{record.total_posts} posts, "
            f"{record.size_bytes:,} bytes, "
            f"SHA256: {checksum[:16]}..."
        )

        return record

    async def _fetch_all_properties(self) -> list[dict]:
        """Descarga todas las propiedades paginando la REST API."""
        all_posts: list[dict] = []
        page = 1
        per_page = 100

        while True:
            try:
                url = self._client.cpt_endpoint
                params = {
                    "per_page": per_page,
                    "page": page,
                    "status": "publish,draft,pending,private",
                    "_fields": (
                        "id,title,slug,status,date,modified,content,"
                        "excerpt,featured_media,meta"
                    ),
                }

                data = await self._client.get(url, params=params)

                if not isinstance(data, list) or not data:
                    break

                all_posts.extend(data)
                logger.debug(f"Backup page {page}: {len(data)} posts")

                if len(data) < per_page:
                    break

                page += 1

            except Exception as e:
                logger.error(f"Error en página {page} del backup: {e}")
                if page == 1:
                    raise  # Si falla la primera página, no hay backup posible
                break  # Si falla una página posterior, guardar lo que tengamos

        return all_posts

    async def list_backups(self) -> list[BackupRecord]:
        """Lista todos los backups existentes."""
        backup_dir = self._settings.backups_dir
        records: list[BackupRecord] = []

        for fp in sorted(backup_dir.glob("*.json"), reverse=True):
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
                meta = data.get("meta", {})
                records.append(BackupRecord(
                    filepath=str(fp),
                    total_posts=meta.get("total_posts", 0),
                    created_at=datetime.fromisoformat(meta.get("created_at", "")),
                    size_bytes=fp.stat().st_size,
                ))
            except Exception as e:
                logger.warning(f"Error leyendo backup {fp.name}: {e}")
                continue

        return records

    async def verify_backup(self, filepath: str) -> dict:
        """Verifica la integridad de un archivo de backup."""
        path = Path(filepath)
        if not path.exists():
            return {"valid": False, "error": "Archivo no encontrado"}

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            meta = data.get("meta", {})
            posts = data.get("posts", [])
            expected_count = meta.get("total_posts", 0)

            return {
                "valid": len(posts) == expected_count,
                "expected_posts": expected_count,
                "actual_posts": len(posts),
                "created_at": meta.get("created_at"),
                "reason": meta.get("reason"),
                "size_bytes": path.stat().st_size,
            }
        except Exception as e:
            return {"valid": False, "error": str(e)}
