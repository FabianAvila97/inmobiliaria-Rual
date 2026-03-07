"""
RUAL Property Pipeline — Web UI
Corre local en http://localhost:8000
Uso: .venv/bin/python -m uvicorn app:app --reload
"""
from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Optional

import openpyxl
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Reusar toda la lógica de run_pipeline
from run_pipeline import (
    TYPE_FIELDS,
    create_wp_draft,
    download_images,
    extract_fields,
    extract_with_gemini,
    scrape_fb,
    upload_image_to_wp,
)

# ──────────────────────────────────────────────────────────────────────────────
# Setup
# ──────────────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="RUAL Pipeline")
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ──────────────────────────────────────────────────────────────────────────────
# Estado en memoria (simple dict — solo uso local, una sesión a la vez)
# ──────────────────────────────────────────────────────────────────────────────
# queue: list de propiedades pendientes
# jobs:  dict id → resultado del scrape
# publish_tasks: dict task_id → estado de publicación en curso
queue: list[dict] = []
jobs:  dict[str, dict] = {}
publish_tasks: dict[str, dict] = {}


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────
def _apply_tipo_override(fields: dict, tipo_xlsx: str) -> dict:
    """Si el xlsx ya trae el tipo, lo usa como fuente de verdad (más confiable que detección)."""
    tipo_map = {
        "casa":         "casa",
        "departamento": "departamento",
        "depto":        "departamento",
        "terreno":      "terreno",
        "bodega":       "bodega",
        "local":        "local",
        "rancho":       "rancho",
        "terraza":      "terraza",
    }
    normalized = tipo_map.get(tipo_xlsx.strip().lower(), "")
    if normalized:
        fields = dict(fields)
        fields["tipo"] = normalized
        # Re-aplicar filtro de campos según tipo
        applicable = TYPE_FIELDS.get(normalized, {})
        for field, applies in applicable.items():
            if applies is False:
                fields[field] = None
        # Reconstruir título con el tipo corregido
        tipo_cap   = normalized.capitalize()
        status_cap = (fields.get("status") or "").capitalize() or None
        location   = fields.get("location", "")
        colonia    = fields.get("colonia")
        municipio  = fields.get("municipio")
        if colonia and municipio and colonia.lower() != municipio.lower():
            lugar = f"{colonia}, {municipio}"
        elif municipio:
            lugar = municipio
        elif colonia:
            lugar = colonia
        else:
            lugar = location.split(",")[0].strip()
        if status_cap and lugar:
            fields["title"] = f"{tipo_cap} en {status_cap} en {lugar}"
        elif lugar:
            fields["title"] = f"{tipo_cap} en {lugar}"
        else:
            fields["title"] = tipo_cap
    return fields


async def _run_scrape(job_id: str, fb_url: str, location: str, tipo_xlsx: str) -> None:
    """Corre el scrape en background y guarda resultado en jobs[job_id]."""
    jobs[job_id]["status"]   = "running"
    jobs[job_id]["progress"] = "🔍 Scrapeando Facebook..."
    try:
        text, image_urls = await scrape_fb(fb_url)
        jobs[job_id]["progress"] = "🤖 Extrayendo campos (Gemini)..."
        fields = await extract_with_gemini(text, location)
        if fields is None:
            jobs[job_id]["progress"] = "📋 Extrayendo campos (regex)..."
            fields = extract_fields(text, location)
        if tipo_xlsx:
            fields = _apply_tipo_override(fields, tipo_xlsx)
        jobs[job_id].update({
            "status":     "done",
            "progress":   f"✅ {len(image_urls)} imágenes listas",
            "fields":     fields,
            "image_urls": image_urls,
            "text":       text,
        })
        # Marcar en la cola para que la UI muestre el botón "Revisar"
        item = next((q for q in queue if q["id"] == job_id), None)
        if item:
            item["state"] = "ready"
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"]  = str(e)
        item = next((q for q in queue if q["id"] == job_id), None)
        if item:
            item["state"] = "error"


# ──────────────────────────────────────────────────────────────────────────────
# Rutas
# ──────────────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload")
async def upload_xlsx(file: UploadFile = File(...)):
    """Lee el .xlsx y llena la cola."""
    global queue
    content = await file.read()
    tmp = BASE_DIR / "tmp_upload.xlsx"
    tmp.write_bytes(content)

    wb = openpyxl.load_workbook(tmp, read_only=True)
    ws = wb.active

    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue  # saltar encabezado
        if not row or not any(row):
            continue
        tipo_col      = str(row[0] or "").strip()
        url_col       = str(row[1] or "").strip()
        ubicacion_col = str(row[2] or "").strip()
        if not url_col:
            continue
        rows.append({
            "id":       str(uuid.uuid4())[:8],
            "tipo":     tipo_col,
            "url":      url_col,
            "ubicacion": ubicacion_col,
            "state":    "pending",   # pending | scraping | ready | published
        })

    queue = rows
    tmp.unlink(missing_ok=True)
    return RedirectResponse("/queue", status_code=303)


@app.get("/queue", response_class=HTMLResponse)
async def show_queue(request: Request):
    from run_pipeline import WP_BASE
    return templates.TemplateResponse("queue.html", {
        "request":  request,
        "queue":    queue,
        "wp_base":  WP_BASE,
    })


@app.post("/scrape/{job_id}")
async def start_scrape(job_id: str, background_tasks: BackgroundTasks):
    """Lanza el scrape en background para un item de la cola."""
    item = next((q for q in queue if q["id"] == job_id), None)
    if not item:
        raise HTTPException(404, "Item no encontrado")

    item["state"] = "scraping"
    jobs[job_id]  = {"status": "running", "fields": {}, "image_urls": [], "text": ""}

    background_tasks.add_task(
        asyncio.get_event_loop().run_until_complete if False else _run_scrape_sync,
        job_id, item["url"], item["ubicacion"], item["tipo"],
    )
    return JSONResponse({"ok": True})


def _run_scrape_sync(job_id: str, fb_url: str, location: str, tipo_xlsx: str):
    """Wrapper síncrono para lanzar el coroutine desde BackgroundTasks."""
    asyncio.run(_run_scrape(job_id, fb_url, location, tipo_xlsx))


@app.get("/status/{job_id}")
async def scrape_status(job_id: str):
    """Polling: devuelve el estado del job."""
    job = jobs.get(job_id)
    if not job:
        return JSONResponse({"status": "not_started"})
    return JSONResponse({
        "status":   job["status"],
        "progress": job.get("progress", ""),
        "error":    job.get("error", ""),
    })


@app.get("/review/{job_id}", response_class=HTMLResponse)
async def review(request: Request, job_id: str):
    """Pantalla de revisión: campos editables + grid de imágenes."""
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        raise HTTPException(400, "Scrape no completado aún")

    from run_pipeline import WP_BASE
    item = next((q for q in queue if q["id"] == job_id), {})
    return templates.TemplateResponse("review.html", {
        "request":    request,
        "job_id":     job_id,
        "item":       item,
        "fields":     job["fields"],
        "image_urls": job["image_urls"],
        "raw_text":   job.get("text", ""),
        "tipos":      list(TYPE_FIELDS.keys()),
        "wp_base":    WP_BASE,
    })


# ──────────────────────────────────────────────────────────────────────────────
async def _run_publish(
    task_id: str,
    job_id: str,
    form_dict: dict[str, str],
    image_urls: list[str],
) -> None:
    """Descarga imágenes, las sube a WP y crea el draft. Actualiza publish_tasks[task_id]."""

    def _progress(msg: str, pct: int = -1) -> None:
        publish_tasks[task_id]["progress"] = msg
        if pct >= 0:
            publish_tasks[task_id]["pct"] = pct

    try:
        publish_tasks[task_id]["status"] = "running"
        job = jobs.get(job_id, {})

        # Reconstruir fields desde job + overrides del form
        fields: dict = dict(job.get("fields", {}))
        fields["title"]               = form_dict.get("title")               or fields.get("title", "")
        fields["price"]               = form_dict.get("price")               or fields.get("price")
        fields["status"]              = form_dict.get("status_op")           or fields.get("status")
        fields["tipo"]                = form_dict.get("tipo")                or fields.get("tipo")
        fields["municipio"]           = form_dict.get("municipio")           or fields.get("municipio")
        fields["colonia"]             = form_dict.get("colonia")             or fields.get("colonia")
        fields["location"]            = form_dict.get("location")            or fields.get("location")
        fields["description"]         = form_dict.get("description")         or fields.get("description")
        fields["recamaras"]           = form_dict.get("recamaras")           or fields.get("recamaras")
        fields["banos"]               = form_dict.get("banos")               or fields.get("banos")
        fields["estacionamientos"]    = form_dict.get("estacionamientos")    or fields.get("estacionamientos")
        fields["metros_construccion"] = form_dict.get("metros_construccion") or fields.get("metros_construccion")
        fields["metros_terreno"]      = form_dict.get("metros_terreno")      or fields.get("metros_terreno")
        for k in list(fields.keys()):
            if fields[k] == "":
                fields[k] = None

        featured_idx = int(form_dict.get("featured_idx") or -1)

        # ── Descargar imágenes ──────────────────────────────────────
        import re
        n_total = len(image_urls)
        _progress(f"⬇️ Descargando {n_total} imágenes...", 5)
        slug_folder = re.sub(r"[^\w-]", "-", (fields["title"] or "prop")[:40].lower()).strip("-")
        tmp_dir = ASSETS_DIR / slug_folder
        local_paths = await download_images(image_urls, tmp_dir)
        n = len(local_paths)

        # ── Subir a WP ──────────────────────────────────────────
        featured_media_id = 0
        gallery_media_ids: list[tuple[int, str]] = []
        _progress(f"⬆️ Subiendo imagen 0/{n}...", 10)
        for i, path in enumerate(local_paths):
            pct = 10 + int((i / max(n, 1)) * 70)
            _progress(f"⬆️ Subiendo imagen {i + 1}/{n}...", pct)
            try:
                mid, url = await upload_image_to_wp(path, title=f"{fields['title']} — {i + 1}")
                if i == featured_idx:
                    featured_media_id = mid
                else:
                    gallery_media_ids.append((mid, url))
            except Exception as e:
                print(f"  ⚠️  Error subiendo {path.name}: {e}")

        # ── Crear draft ─────────────────────────────────────────
        _progress("📝 Creando draft en WordPress...", 85)
        _dbg = {k: v for k, v in fields.items() if v is not None and v != ""}
        print(f"  📋 Campos a publicar: {_dbg}")
        print(f"  🖼  featured_media_id={featured_media_id}  galería={len(gallery_media_ids)} imgs")
        post = await create_wp_draft(
            fields=fields,
            lat="",
            lng="",
            featured_media_id=featured_media_id,
            gallery_media_ids=gallery_media_ids,
        )

        # Marcar en cola
        item = next((q for q in queue if q["id"] == job_id), None)
        if item:
            item["state"]      = "published"
            item["wp_post_id"] = post["id"]

        from run_pipeline import WP_BASE
        edit_link = f"{WP_BASE}/wp-admin/post.php?post={post['id']}&action=edit"
        _progress(f"✅ Draft creado (post #{post['id']})", 100)
        publish_tasks[task_id].update({
            "status":    "done",
            "post_id":   post["id"],
            "edit_link": edit_link,
        })

    except Exception as e:
        print(f"  ❌ Error en _run_publish: {e}")
        publish_tasks[task_id].update({
            "status":   "error",
            "progress": f"❌ Error: {str(e)}",
            "pct":      0,
            "error":    str(e),
        })


def _run_publish_sync(
    task_id: str,
    job_id: str,
    form_dict: dict[str, str],
    image_urls: list[str],
) -> None:
    """Wrapper síncrono para lanzar _run_publish desde BackgroundTasks."""
    asyncio.run(_run_publish(task_id, job_id, form_dict, image_urls))


@app.post("/publish/{job_id}")
async def publish(request: Request, job_id: str, background_tasks: BackgroundTasks):
    """Inicia publicación en background y devuelve task_id para polling de progreso."""
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        raise HTTPException(400, "Job no listo")

    form = await request.form()
    # Extraer todo el form en dict serializable antes de pasar al background task
    form_dict: dict[str, str] = {
        "title":               str(form.get("title",               "")),
        "status_op":           str(form.get("status_op",           "")),
        "tipo":                str(form.get("tipo",                "")),
        "price":               str(form.get("price",               "")),
        "colonia":             str(form.get("colonia",             "")),
        "municipio":           str(form.get("municipio",           "")),
        "location":            str(form.get("location",            "")),
        "description":         str(form.get("description",         "")),
        "recamaras":           str(form.get("recamaras",           "")),
        "banos":               str(form.get("banos",               "")),
        "estacionamientos":    str(form.get("estacionamientos",    "")),
        "metros_construccion": str(form.get("metros_construccion", "")),
        "metros_terreno":      str(form.get("metros_terreno",      "")),
        "featured_idx":        str(form.get("featured_idx",        "-1")),
    }

    task_id = str(uuid.uuid4())[:8]
    publish_tasks[task_id] = {
        "status":    "pending",
        "progress":  "Iniciando...",
        "pct":       0,
        "post_id":   None,
        "edit_link": None,
        "error":     None,
    }
    background_tasks.add_task(_run_publish_sync, task_id, job_id, form_dict, job["image_urls"])
    return JSONResponse({"task_id": task_id})


@app.get("/publish_progress/{task_id}")
async def publish_progress_poll(task_id: str):
    """Polling de progreso de publicación."""
    task = publish_tasks.get(task_id)
    if not task:
        return JSONResponse({"status": "not_found", "progress": "No encontrado", "pct": 0})
    return JSONResponse(task)
