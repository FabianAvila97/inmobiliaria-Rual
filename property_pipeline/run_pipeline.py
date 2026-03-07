"""
Pipeline semi-automático: Facebook → WordPress Draft

Uso:
  .venv/bin/python run_pipeline.py '<URL_FACEBOOK>' '<UBICACION>'

Ejemplo:
  .venv/bin/python run_pipeline.py \\
    'https://www.facebook.com/permalink.php?story_fbid=...' \\
    'Bugambilias 2da sección, Zapopan, Jalisco'

Flujo:
  1. Scrape texto + imágenes del carrusel de FB
  2. Geocodificar ubicación (Nominatim / OpenStreetMap) → lat, lng
  3. Extraer campos del texto (precio, recámaras, baños, etc.)
  4. Mostrar grid de imágenes en browser → tú eliges la featured
  5. Descargar imágenes a disco
  6. Subir imágenes a WP Media Library
  7. Crear draft con todos los campos
  8. Imprimir link al draft para revisión final
"""
from __future__ import annotations

import asyncio
import base64
import json
import re
import sys
import tempfile
import webbrowser
from pathlib import Path

import httpx
from playwright.async_api import async_playwright

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN (lee de .env)
# ──────────────────────────────────────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import get_settings

_settings = get_settings()
WP_BASE     = _settings.wp_base_url.rstrip("/")
WP_API      = f"{WP_BASE}/wp-json/wp/v2"
WP_CPT_URL  = f"{WP_API}/{_settings.wp_cpt_slug}"
WP_MEDIA    = f"{WP_API}/media"
_user, _pwd = _settings.wp_auth
_TOKEN      = base64.b64encode(f"{_user}:{_pwd}".encode()).decode()
WP_HEADERS  = {
    "Authorization": f"Basic {_TOKEN}",
    "Content-Type": "application/json",
}


# ──────────────────────────────────────────────────────────────────────────────
# 1. SCRAPER DE FACEBOOK (mismo motor que test_facebook.py)
# ──────────────────────────────────────────────────────────────────────────────
UI_NOISE = [
    "Iniciar sesión", "¿Olvidaste la cuenta?", "Crear cuenta nueva",
    "Log in", "Sign up", "Publicación de ", "Asesoría inmobiliaria RUAL",
    "Me gusta", "Comentar", "Compartir", "Ver más", "Ver menos",
    "Todas las reacciones:", "veces compartido", "· ", "·",
]
MESES = r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)"

# Campos aplicables por tipo de propiedad.
# False = no aplica para ese tipo → se devuelve None aunque se detecte algo en el texto.
TYPE_FIELDS: dict[str, dict[str, bool]] = {
    "terreno":      {"recamaras": False, "banos": False, "estacionamientos": False, "metros_construccion": False, "metros_terreno": True},
    "rancho":       {"recamaras": False, "banos": False, "estacionamientos": False, "metros_construccion": False, "metros_terreno": True},
    "bodega":       {"recamaras": False, "banos": True,  "estacionamientos": True,  "metros_construccion": True,  "metros_terreno": False},
    "local":        {"recamaras": False, "banos": True,  "estacionamientos": True,  "metros_construccion": True,  "metros_terreno": False},
    "departamento": {"recamaras": True,  "banos": True,  "estacionamientos": True,  "metros_construccion": True,  "metros_terreno": False},
    "casa":         {"recamaras": True,  "banos": True,  "estacionamientos": True,  "metros_construccion": True,  "metros_terreno": True},
    "terraza":      {"recamaras": True,  "banos": True,  "estacionamientos": True,  "metros_construccion": True,  "metros_terreno": False},
}


def normalize_description(fb_text: str) -> str:
    """
    Limpia el texto de Facebook para usarlo como descripción en WordPress.
    Se preserva el contenido real de la publicación (NO se reescribe con IA):
    el texto viene tal cual del post, con UI-noise ya eliminado por clean_text().
    Lo único que se hace aquí es quitar '·' sueltos y normalizar saltos de línea.
    """
    lines = [l.strip() for l in fb_text.splitlines() if l.strip() and l.strip() != "·"]
    return "\n".join(lines)


def clean_text(raw: str) -> str:
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    out = []
    for line in lines:
        if any(line.startswith(n) or line == n for n in UI_NOISE):
            continue
        if re.match(r"^\d{1,2} de " + MESES, line, re.I):
            continue
        if re.match(r"^\+?\d+$", line):
            continue
        if line in ("Me gusta", "Comentar", "Compartir", "Más relevantes"):
            break
        # Parar también en inicio de sección de comentarios
        if re.match(r"^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+ [A-ZÁÉÍÓÚÑ][a-z]{1,4}\b", line) and len(line) < 25:
            # nombre corto tipo "Mitzi Delg Car" — inicio de comentarios
            if any(c in line for c in ["Car", "Mtz", "Hdz", "Gtz", "Flr"]):
                break
        out.append(line)
    return "\n".join(out).strip()


def path_of(u: str) -> str:
    return u.split("?")[0]


async def scrape_fb(url: str) -> tuple[str, list[str]]:
    """Devuelve (texto_limpio, lista_urls_imagenes)."""
    print("\n🔍 Scrapeando Facebook...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            locale="es-MX",
            viewport={"width": 1280, "height": 900},
        )
        page = await ctx.new_page()
        await page.route("**/*.{woff,woff2,ttf,mp4,webm}", lambda r: r.abort())

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  ⚠️  {e}")

        await page.wait_for_timeout(4000)
        for pct in [0.3, 0.6, 1.0]:
            await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {pct})")
            await page.wait_for_timeout(800)

        # Texto antes de navegar al visor
        raw = await page.evaluate("document.body.innerText")
        text = clean_text(raw)

        # Encontrar enlace al visor de fotos
        photo_viewer_url = await page.evaluate("""
            () => {
                const anchors = Array.from(document.querySelectorAll('a[href*="/photo/"]'));
                const a = anchors.find(el => el.href.includes('set=pcb') || el.href.includes('fbid='));
                return a ? a.href : null;
            }
        """)

        images: list[str] = []

        if photo_viewer_url:
            print("  📸 Cargando visor de fotos...", flush=True)
            await page.goto(photo_viewer_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)
            await page.bring_to_front()
            await page.evaluate("window.focus()")
            try:
                await page.locator('img[src*="scontent"]').first.click(timeout=3000)
                await page.wait_for_timeout(600)
            except Exception:
                pass

            print("  📸 Navegando carrusel — cada imagen tarda ~2s...", flush=True)

            seen: set[str] = set()
            loop_count = 0
            no_src = 0
            SPINNER = ["⠋", "⠙", "⠸", "⠴", "⠦", "⠇"]

            for step in range(150):
                # Botón Next por aria-label
                nav_ok = await page.evaluate("""
                    () => {
                        const pats = ['next', 'siguiente', 'forward', 'foto siguiente', 'next photo'];
                        for (const p of pats) {
                            const el = document.querySelector(`[aria-label*="${p}" i]`);
                            if (el && el.offsetParent !== null) { el.click(); return true; }
                        }
                        return false;
                    }
                """)
                if not nav_ok:
                    await page.evaluate("""
                        () => document.dispatchEvent(new KeyboardEvent('keydown', {
                            key: 'ArrowRight', code: 'ArrowRight',
                            keyCode: 39, which: 39, bubbles: true, cancelable: true
                        }))
                    """)
                await page.wait_for_timeout(1800)

                src = await page.evaluate("""
                    () => {
                        const og = document.querySelector('meta[property="og:image"]');
                        if (og && og.content && og.content.includes('scontent')) return og.content;
                        const imgs = Array.from(document.querySelectorAll('img[src*="scontent"]'))
                            .filter(i => i.src.includes('fbcdn') &&
                                !i.src.includes('s32x32') && !i.src.includes('s50x50') &&
                                !i.src.includes('s60x60') && !i.src.includes('p60x60') &&
                                i.offsetWidth > 200);
                        if (!imgs.length) return null;
                        imgs.sort((a, b) => (b.offsetWidth * b.offsetHeight) - (a.offsetWidth * a.offsetHeight));
                        return imgs[0].src;
                    }
                """)

                spin = SPINNER[step % len(SPINNER)]

                if src:
                    no_src = 0
                    p = path_of(src)
                    if p in seen:
                        loop_count += 1
                        print(
                            f"  {spin} {len(images)} imgs encontradas  "
                            f"(verificando fin: {loop_count}/3)          ",
                            end="\r", flush=True,
                        )
                        if loop_count >= 3:
                            break
                    else:
                        loop_count = 0
                        seen.add(p)
                        images.append(src)
                        print(
                            f"  ✔ {len(images):3d} img  (paso {step + 1})                    ",
                            end="\r", flush=True,
                        )
                else:
                    no_src += 1
                    print(
                        f"  {spin} paso {step + 1}  — sin imagen aún ({no_src}/6)          ",
                        end="\r", flush=True,
                    )
                    if no_src >= 6:
                        break

            print()  # salto de línea tras el \r
        else:
            print("  ℹ️  Post de imagen única")

        await browser.close()
        print(f"  ✅ {len(text)} chars de texto  |  {len(images)} imágenes del carrusel")
        return text, images


# ──────────────────────────────────────────────────────────────────────────────
# 2. GEOCODIFICACIÓN (Nominatim / OpenStreetMap — gratuito, sin API key)
# ──────────────────────────────────────────────────────────────────────────────
async def geocode(location: str) -> tuple[str, str]:
    """Devuelve (lat, lng) como strings, o ('', '') si no encuentra."""
    print(f"\n🌍 Geocodificando: {location}")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"format": "json", "q": location, "limit": 1},
                headers={"User-Agent": "RualInmobiliaria/1.0 (contact@inmobiliariarual.com)"},
            )
            data = r.json()
        if data:
            lat, lng = str(data[0]["lat"]), str(data[0]["lon"])
            print(f"  ✅ {lat}, {lng}  ({data[0].get('display_name', '')[:60]})")
            return lat, lng
    except Exception as e:
        print(f"  ⚠️  Error geocodificando: {e}")
    print("  ⚠️  No se encontraron coordenadas — puedes agregarlas manualmente en WP")
    return "", ""


# ──────────────────────────────────────────────────────────────────────────────
# 3. EXTRACCIÓN DE CAMPOS DEL TEXTO
# ──────────────────────────────────────────────────────────────────────────────
def extract_fields(text: str, location: str) -> dict:
    """
    Extrae campos estructurados del texto del post de Facebook.
    - Regex con separadores opcionales (:, =, espacio)
    - Word boundaries para evitar falsos positivos ("departamentos" en descripción de uso ≠ tipo)
    - Type-aware: los campos no aplicables al tipo quedan en None
    - Campos no encontrados → None (no se manda basura a WP)
    """
    t = text.lower()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    first_block = " ".join(lines[:4]).lower()  # primeras 4 líneas — donde suele estar el tipo

    # ── Tipo de inmueble ──
    # Se busca el tipo cuya palabra aparece MÁS A LA IZQUIERDA en la línea/bloque.
    # Esto resuelve "Casa habitación en Jardines de la Paz con bodega" → casa (pos 0)
    # vs "Bodega en venta" → bodega (pos 0), y
    # "Terreno para desarrollo de departamentos" → terreno (pos 0).
    tipo = ""
    tipos_ordered = [
        (r"\bterraza\b",           "terraza"),
        (r"\bdepartamentos?\b",    "departamento"),
        (r"\bbodegas?\b",          "bodega"),
        (r"\blocal\s+comercial\b", "local"),
        (r"\blocal\b",             "local"),
        (r"\branchos?\b",          "rancho"),
        (r"\bterreno\b",           "terreno"),
        (r"\bcasa\b",              "casa"),
        (r"\bresidencia\b",        "casa"),
    ]

    def _earliest_match(haystack: str) -> str:
        """Devuelve el valor del tipo cuyo patrón aparece antes en la cadena."""
        best_pos, best_val = len(haystack) + 1, ""
        for pattern, value in tipos_ordered:
            m = re.search(pattern, haystack)
            if m and m.start() < best_pos:
                best_pos, best_val = m.start(), value
        return best_val

    first_line = lines[0].lower() if lines else ""
    tipo = _earliest_match(first_line)                          # 1) Primera línea
    if not tipo:
        tipo = _earliest_match(" ".join(lines[:4]).lower())     # 2) Primeras 4 líneas
    if not tipo:
        tipo = _earliest_match(t)                               # 3) Texto completo


    # ── Status: venta / renta ──
    status = ""
    if re.search(r"\ben\s+venta\b|\bse\s+vende\b|\bventa\b", t):
        status = "venta"
    elif re.search(r"\ben\s+renta\b|\bse\s+renta\b|\brenta\b", t):
        status = "renta"
    # Sin mención explícita pero hay precio → inferir venta
    if not status and re.search(r"\$\s*[\d,]+", text):
        status = "venta"

    # ── Precio (ignorar líneas de precio-por-metro) ──
    price_raw = ""
    skip_price_re = re.compile(r"x\s*metro|por\s*metro|metro\s*cuadrado|m[²2]\s*[:=]", re.I)
    for line in lines:
        if skip_price_re.search(line):
            continue
        m = re.search(r"\$\s*([\d,\.]+)\s*(pesos|mdp|millones?|mxn)?", line, re.I)
        if m:
            raw_num = m.group(1)
            suffix  = (m.group(2) or "").lower()
            if "millon" in suffix or "mdp" in suffix:
                try:
                    price_raw = str(int(float(raw_num.replace(",", "").replace(".", "")) * 1_000_000))
                except Exception:
                    price_raw = raw_num.replace(",", "").replace(".", "")
            else:
                # Quitar separadores de miles (comas seguidas de exactamente 3 dígitos)
                cleaned = re.sub(r",(?=\d{3}(?:[,\.]|$))", "", raw_num)
                price_raw = cleaned.replace(",", "").replace(".", "")
            try:
                if int(price_raw) < 10_000:   # precio real estate siempre > 10k
                    price_raw = ""
                    continue
            except ValueError:
                price_raw = ""
                continue
            break  # primer precio válido

    # ── Recámaras ──
    recamaras = None
    m = re.search(r"(\d+)\s*rec[aá]maras?", t, re.I)
    if m:
        recamaras = m.group(1)

    # ── Baños ──
    banos = None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*ba[ñn]os?", t, re.I)
    if m:
        banos = m.group(1).replace(",", ".")

    # ── Estacionamientos ──
    estacionamientos = None
    m = re.search(r"(\d+)\s*(?:estacionamientos?|cajones?(?:\s*de\s*auto)?)", t, re.I)
    if m:
        estacionamientos = m.group(1)

    # ── Metros construcción ──
    metros_construccion = None
    for pat in [
        r"construcci[oó]n\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*m",
        r"(\d+(?:[.,]\d+)?)\s*m[t]?[²2]\s*(?:de\s*)?construcci[oó]n",
        r"(\d+(?:[.,]\d+)?)\s*metros?\s*(?:de\s*)?construcci[oó]n",
        r"(\d+(?:[.,]\d+)?)\s*m[t]?[²2]\s*construidos?",
    ]:
        m = re.search(pat, t, re.I)
        if m:
            metros_construccion = m.group(1).replace(",", ".")
            break

    # ── Metros terreno / superficie ──
    metros_terreno = None
    for pat in [
        r"superficie\s*[:=]?\s*(?:aproximada\s*)?(?:de\s*)?(\d+(?:[.,]\d+)?)\s*m",
        r"(\d+(?:[.,]\d+)?)\s*m[t]?[²2]\s*(?:de\s*)?terreno",
        r"terreno\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*m",
        r"(\d+(?:[.,]\d+)?)\s*metros?\s*(?:de\s*)?terreno",
        r"lote\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*m",
    ]:
        m = re.search(pat, t, re.I)
        if m:
            metros_terreno = m.group(1).replace(",", ".")
            break

    # ── Municipio ──
    municipio = None
    municipios_map = [
        (r"\bzapopan\b",          "Zapopan"),
        (r"\bguadalajara\b",      "Guadalajara"),
        (r"\btlaquepaque\b",      "Tlaquepaque"),
        (r"\btlajomulco\b",       "Tlajomulco de Zuñiga"),
        (r"\btonalá?\b",          "Tonala"),
        (r"\bchapala\b",          "Chapala"),
        (r"\bixtlahuac[aá]n\b",   "Ixtlahuacan"),
        (r"\bel\s+salto\b",       "El Salto"),
        (r"\btesist[aá]n\b",      "Zapopan"),     # Tesistán es delegación de Zapopan
        (r"\bsan\s+agust[ií]n\b", "Tlajomulco de Zuñiga"),
    ]
    combined = (text + " " + location).lower()
    for pattern, value in municipios_map:
        if re.search(pattern, combined, re.I):
            municipio = value
            break

    # ── Filtro por tipo: campos no aplicables → None ──
    applicable = TYPE_FIELDS.get(tipo, {})
    if applicable.get("recamaras")        is False: recamaras = None
    if applicable.get("banos")            is False: banos = None
    if applicable.get("estacionamientos") is False: estacionamientos = None
    if applicable.get("metros_construccion") is False: metros_construccion = None
    if applicable.get("metros_terreno")   is False: metros_terreno = None

    # ── Colonia (extraída del campo location o del texto) ──
    # Formato esperado de location: "Colonia X, Municipio, Estado"
    colonia = None
    loc_parts = [p.strip() for p in location.split(",")]
    if len(loc_parts) >= 2:
        colonia = loc_parts[0]  # primera parte antes de la primera coma

    # ── Título dinámico: "<Tipo> en <Operación> en <Colonia>, <Municipio>" ──
    tipo_cap    = tipo.capitalize()    if tipo    else "Propiedad"
    status_cap  = status.capitalize()  if status  else None
    municipio_s = municipio            if municipio else None

    if colonia and municipio_s and colonia.lower() != municipio_s.lower():
        lugar = f"{colonia}, {municipio_s}"
    elif municipio_s:
        lugar = municipio_s
    elif colonia:
        lugar = colonia
    else:
        lugar = location.split(",")[0].strip() if location else ""

    if status_cap and lugar:
        title = f"{tipo_cap} en {status_cap} en {lugar}"
    elif lugar:
        title = f"{tipo_cap} en {lugar}"
    else:
        title = tipo_cap

    return {
        "title":               title,
        "description":         normalize_description(text),
        "price":               price_raw or None,
        "status":              status or None,
        "tipo":                tipo or None,
        "location":            location,
        "colonia":             colonia,
        "municipio":           municipio,
        "recamaras":           recamaras,
        "banos":               banos,
        "estacionamientos":    estacionamientos,
        "metros_construccion": metros_construccion,
        "metros_terreno":      metros_terreno,
    }


# ──────────────────────────────────────────────────────────────────────────────
# 3b. EXTRACCIÓN PRINCIPAL CON GEMINI
# ──────────────────────────────────────────────────────────────────────────────
_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _gemini_url() -> str:
    return f"{_GEMINI_BASE}/{_settings.gemini_model}:generateContent"


async def extract_with_gemini(text: str, location: str) -> dict | None:
    """
    Motor PRINCIPAL de extracción usando Gemini 2.0 Flash.

    En una sola llamada hace dos cosas:
      1. Extrae todos los campos estructurados de la propiedad.
      2. Redacta una descripción profesional (no el texto crudo de FB).

    Devuelve None si la API key no está configurada o si la llamada falla;
    en ese caso el caller debe usar extract_fields() (regex) como fallback.
    """
    api_key = _settings.gemini_api_key
    if not api_key:
        return None

    tipo_opciones = " | ".join(TYPE_FIELDS.keys())

    prompt = (
        "Eres un asistente experto en bienes raíces en México (Jalisco).\n"
        "A partir del texto de una publicación de Facebook sobre una propiedad, "
        "realiza DOS tareas:\n\n"
        "TAREA 1 – Extrae los campos estructurados.\n"
        "TAREA 2 – Redacta una descripción profesional y atractiva en español "
        "(3-5 oraciones). Usa lenguaje formal y elegante. "
        "INCLUYE los datos reales del texto: precio, recámaras, baños, superficie, etc. "
        "NUNCA inventes datos que no estén en el texto original. "
        "No incluyas teléfonos ni WhatsApp.\n\n"
        f"Ubicación de referencia (hint): {location}\n\n"
        "Devuelve ÚNICAMENTE un JSON válido con estas claves exactas:\n"
        "{\n"
        f'  "tipo": uno de [{tipo_opciones}] o null,\n'
        '  "status": "venta" o "renta" o null,\n'
        '  "price": número entero en pesos MXN (sin $, sin comas) o null,\n'
        '  "recamaras": número entero o null,\n'
        '  "banos": número decimal — ej. 2.5 para "2 baños y medio" — o null,\n'
        '  "estacionamientos": número entero o null,\n'
        '  "metros_construccion": número decimal o null,\n'
        '  "metros_terreno": número decimal o null,\n'
        '  "municipio": municipio de Jalisco (Zapopan, Guadalajara…) o null,\n'
        '  "colonia": nombre de colonia o fraccionamiento o null,\n'
        '  "description": "descripción profesional (3-5 oraciones) con datos reales del texto — precio, características disponibles, etc."\n'
        "}\n\n"
        "Reglas:\n"
        "- Usa null (sin comillas) para datos ausentes.\n"
        "- Para price: '4.5 millones' → 4500000 | '$2,800,000' → 2800000\n"
        "- description: obligatoria. Redacta con los datos REALES del texto (precio, habitaciones, superficie, etc.). NUNCA inventes datos ausentes. Sin teléfonos ni WhatsApp ni llamadas a la acción.\n\n"
        f"Texto del post de Facebook:\n{text[:4500]}\n\n"
        "Responde SOLO con el JSON. Sin markdown, sin texto adicional."
    )

    try:
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(
                _gemini_url(),
                params={"key": api_key},
                json=body,
            )
            r.raise_for_status()

        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        ai: dict = json.loads(raw)

        # ── Normalizar tipo ──
        tipo = str(ai.get("tipo") or "").strip().lower() or None
        applicable = TYPE_FIELDS.get(tipo or "", {})

        def _field(key: str) -> str | None:
            """Devuelve el valor de Gemini como string, respetando TYPE_FIELDS."""
            if applicable.get(key) is False:
                return None
            v = ai.get(key)
            return str(v) if v is not None else None

        # ── Ubicación ──
        colonia   = str(ai.get("colonia") or "").strip() or None
        municipio = str(ai.get("municipio") or "").strip() or None
        # Si la colonia viene del xlsx (location param), usarla como hint
        if not colonia and location:
            parts = [p.strip() for p in location.split(",")]
            if len(parts) >= 2:
                colonia = parts[0]

        # ── Título dinámico ──
        status   = str(ai.get("status") or "").strip().lower() or None
        tipo_cap = tipo.capitalize() if tipo else "Propiedad"
        st_cap   = status.capitalize() if status else ""
        if colonia and municipio and colonia.lower() != municipio.lower():
            lugar = f"{colonia}, {municipio}"
        elif municipio:
            lugar = municipio
        elif colonia:
            lugar = colonia
        else:
            lugar = location.split(",")[0].strip() if location else ""

        if st_cap and lugar:
            title = f"{tipo_cap} en {st_cap} en {lugar}"
        elif lugar:
            title = f"{tipo_cap} en {lugar}"
        else:
            title = tipo_cap

        # ── Precio ──
        price_raw = ai.get("price")
        try:
            price = str(int(float(str(price_raw)))) if price_raw is not None else None
        except (ValueError, TypeError):
            price = None

        # ── Descripción (redactada por Gemini, no el texto crudo de FB) ──
        description = str(ai.get("description") or "").strip() or normalize_description(text)

        fields = {
            "title":               title,
            "description":         description,
            "price":               price,
            "status":              status,
            "tipo":                tipo,
            "location":            location,
            "colonia":             colonia,
            "municipio":           municipio,
            "recamaras":           _field("recamaras"),
            "banos":               _field("banos"),
            "estacionamientos":    _field("estacionamientos"),
            "metros_construccion": _field("metros_construccion"),
            "metros_terreno":      _field("metros_terreno"),
        }

        found = [k for k, v in fields.items() if v is not None and k not in ("title", "location")]
        print(f"  🤖 Gemini extrajo: {found}")
        return fields

    except Exception as e:
        print(f"  ⚠️  Gemini falló ({e}) — usando regex como fallback")
        return None


# ──────────────────────────────────────────────────────────────────────────────
def pick_featured_image(images: list[str]) -> int:
    """
    Abre un grid HTML con todas las imágenes en el browser.
    El usuario escribe el número de la que quiere como portada.
    Devuelve el índice (0-based), o -1 si se omite.
    """
    # Generar HTML con grid de imágenes numeradas
    cards = ""
    for i, url in enumerate(images):
        cards += f"""
        <div class="card">
          <div class="num">{i + 1}</div>
          <img src="{url}" loading="lazy" />
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Elige la imagen portada</title>
<style>
  body {{ font-family: sans-serif; background: #111; color: #eee; padding: 20px; }}
  h2 {{ text-align: center; margin-bottom: 20px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }}
  .card {{ position: relative; background: #222; border-radius: 8px; overflow: hidden; }}
  .card img {{ width: 100%; height: 200px; object-fit: cover; display: block; }}
  .num {{
    position: absolute; top: 8px; left: 8px;
    background: rgba(0,0,0,.75); color: #fff;
    font-size: 22px; font-weight: bold;
    padding: 2px 10px; border-radius: 6px;
  }}
</style>
</head>
<body>
<h2>🏠 Elige la imagen PORTADA — escribe el número en la terminal</h2>
<div class="grid">{cards}</div>
</body>
</html>"""

    # Escribir en archivo temporal
    tmp = tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8")
    tmp.write(html)
    tmp.close()

    webbrowser.open(f"file://{tmp.name}")
    print(f"\n🌐 Grilla de imágenes abierta en tu browser ({len(images)} fotos)")
    print("   Mira las fotos y elige cuál será la PORTADA del card.\n")

    while True:
        raw = input(f"  Número de la imagen portada (1-{len(images)}) o Enter para omitir: ").strip()
        if raw == "":
            print("  ⚠️  Sin featured image — podrás asignarla manualmente en WP")
            return -1
        if raw.isdigit() and 1 <= int(raw) <= len(images):
            return int(raw) - 1
        print(f"  ❌ Ingresa un número entre 1 y {len(images)}")


# ──────────────────────────────────────────────────────────────────────────────
# 5. DESCARGA DE IMÁGENES
# ──────────────────────────────────────────────────────────────────────────────
async def download_images(urls: list[str], folder: Path) -> list[Path]:
    """Descarga imágenes de FB CDN a una carpeta local."""
    folder.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 Chrome/121.0.0.0 Safari/537.36",
        "Referer": "https://www.facebook.com/",
    }

    async with httpx.AsyncClient(timeout=30, headers=headers) as client:
        for i, url in enumerate(urls):
            dest = folder / f"img_{i + 1:03d}.jpg"
            try:
                r = await client.get(url)
                r.raise_for_status()
                dest.write_bytes(r.content)
                paths.append(dest)
                print(f"  ↓ {i + 1}/{len(urls)}  ({len(r.content) // 1024} KB)", end="\r")
            except Exception as e:
                print(f"\n  ⚠️  Error descargando imagen {i + 1}: {e}")

    print(f"\n  ✅ {len(paths)} imágenes descargadas")
    return paths


# ──────────────────────────────────────────────────────────────────────────────
# 6. SUBIDA DE IMÁGENES A WORDPRESS
# ──────────────────────────────────────────────────────────────────────────────
async def upload_image_to_wp(path: Path, title: str = "") -> tuple[int, str]:
    """
    Sube una imagen a WP Media Library usando cuerpo binario.
    (más compatible que multipart/form-data con la REST API de WP).
    Devuelve (media_id, source_url).
    """
    import mimetypes
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    content = path.read_bytes()

    upload_headers = {
        "Authorization":       f"Basic {_TOKEN}",
        "Content-Disposition": f'attachment; filename="{path.name}"',
        "Content-Type":        mime,
    }

    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(WP_MEDIA, headers=upload_headers, content=content)
        if r.status_code == 401:
            raise httpx.HTTPStatusError(
                "401 Unauthorized — verifica el App Password en WP Admin → Usuarios → Tu perfil",
                request=r.request, response=r,
            )
        r.raise_for_status()
        try:
            data = r.json()
        except Exception:
            # PHP a veces imprime warnings (ej. exif_read_data) ANTES del JSON.
            # Buscamos el primer '{' y parseamos desde ahí.
            raw_text = r.text
            json_start = raw_text.find('{')
            if json_start >= 0:
                try:
                    data = json.loads(raw_text[json_start:])
                    print(f"  ⚠️  PHP warnings al subir {path.name} (ignoradas — imagen sí subida)")
                except Exception:
                    raise ValueError(
                        f"WP retornó respuesta no-JSON (HTTP {r.status_code}): {raw_text[:300]}"
                    )
            else:
                raise ValueError(
                    f"WP retornó respuesta no-JSON (HTTP {r.status_code}): {r.text[:300]}"
                )
        media_id   = data["id"]
        source_url = data.get("source_url", "")

    # Actualizar título del attachment (separado — el binario no lo admite en el mismo request)
    if title:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                await client.patch(
                    f"{WP_MEDIA}/{media_id}",
                    headers=WP_HEADERS,
                    json={"title": title, "alt_text": title},
                )
        except Exception:
            pass  # título es cosmético, no bloquea

    return media_id, source_url


# ──────────────────────────────────────────────────────────────────────────────
# 7. CREACIÓN DEL DRAFT EN WORDPRESS
# ──────────────────────────────────────────────────────────────────────────────
async def create_wp_draft(
    fields: dict,
    lat: str,
    lng: str,
    featured_media_id: int,
    gallery_media_ids: list[tuple[int, str]],
) -> dict:
    """Crea el draft en WP con todos los campos. Devuelve el post creado."""

    # Contenido: galería Gutenberg con los IDs y URLs de los attachments
    gallery_block = ""
    if gallery_media_ids:
        ids_str = ",".join(str(mid) for mid, _ in gallery_media_ids)
        img_blocks = "\n".join(
            f'<!-- wp:image {{"id":{mid}}} -->\n'
            f'<figure class="wp-block-image size-large">'
            f'<img class="wp-image-{mid}" src="{url}" alt="" /></figure>\n'
            f'<!-- /wp:image -->'
            for mid, url in gallery_media_ids
        )
        gallery_block = (
            f'\n\n<!-- wp:gallery {{"ids":[{ids_str}],"linkTo":"none"}} -->\n'
            f'<figure class="wp-block-gallery has-nested-images columns-default is-cropped">\n'
            f'{img_blocks}\n'
            f'</figure>\n'
            f'<!-- /wp:gallery -->'
        )

    # ── PASO 1: Crear el draft con solo los campos core de WP ──────────────
    core_payload: dict = {
        "title":   fields["title"],
        "content": gallery_block,
        "status":  "draft",
    }
    if featured_media_id > 0:
        core_payload["featured_media"] = featured_media_id

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(WP_CPT_URL, headers=WP_HEADERS, json=core_payload)
        r.raise_for_status()
        post = r.json()

    post_id = post["id"]

    # ── PASO 2: PATCH con todos los campos custom (price, location, description, etc.) ──
    # Se hace en un request separado para garantizar que los update_callbacks de
    # register_rest_field se ejecuten sobre un post ya existente, sin conflictos
    # con la lógica interna de WP al crear posts.
    custom_fields: dict = {
        "price":               fields.get("price"),
        "location":            fields.get("location"),
        "description":         fields.get("description"),
        "tipo":                fields.get("tipo"),
        "municipio":           fields.get("municipio"),
        "recamaras":           fields.get("recamaras"),
        "banos":               fields.get("banos"),
        "estacionamientos":    fields.get("estacionamientos"),
        "metros_construccion": fields.get("metros_construccion"),
        "metros_terreno":      fields.get("metros_terreno"),
        "lat":                 lat if lat else None,
        "lng":                 lng if lng else None,
    }
    patch_payload = {k: v for k, v in custom_fields.items() if v is not None and v != ""}

    if patch_payload:
        print(f"  → PATCH campos: {list(patch_payload.keys())}")
        async with httpx.AsyncClient(timeout=30) as client:
            rp = await client.patch(
                f"{WP_CPT_URL}/{post_id}",
                headers=WP_HEADERS,
                json=patch_payload,
            )
            if rp.status_code >= 400:
                print(f"  ⚠️  PATCH falló HTTP {rp.status_code}: {rp.text[:200]}")
            else:
                # Verificar qué campos quedaron guardados
                saved = rp.json()
                missing = [k for k in patch_payload if not saved.get(k)]
                if missing:
                    print(f"  ⚠️  Campos no confirmados en respuesta: {missing}")
                else:
                    print(f"  ✅  Todos los campos custom guardados")
                # Debug: mostrar valores que devolvió WP para confirmar
                for k in ("price", "location", "description"):
                    v = saved.get(k)
                    snippet = (str(v)[:70] + "\u2026") if v and len(str(v)) > 70 else str(v)
                    print(f"  \U0001f50d WP/{k}: {repr(snippet)}")

    # ── Verificación independiente: GET directo a la DB ────────────────────
    # Confirma que los valores realmente quedaron guardados en post_meta.
    # Si aparecen vacíos aquí, el problema está en PHP/WP, no en el pipeline.
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            rg = await client.get(f"{WP_CPT_URL}/{post_id}", headers=WP_HEADERS)
        if rg.status_code == 200:
            verify = rg.json()
            ok_keys, empty_keys = [], []
            for k in ("price", "location", "description", "tipo", "recamaras", "municipio"):
                v = verify.get(k)
                (ok_keys if v else empty_keys).append(k)
            if ok_keys:
                print(f"  \u2714 GET confirm\u00f3 guardados: {ok_keys}")
            if empty_keys:
                print(f"  \u2718 GET vac\u00edo para:       {empty_keys}  \u2190 revisar metabox en WP admin")
    except Exception as e_get:
        print(f"  \u26a0\ufe0f  No se pudo verificar GET: {e_get}")

    # ── PASO 3: Guardar status venta/renta (colisiona con campo core de WP) ──
    if fields.get("status") in ("venta", "renta"):
        try:
            meta_url = f"{WP_BASE}/wp-json/rual/v1/propiedad/{post_id}/meta"
            async with httpx.AsyncClient(timeout=15) as client:
                r2 = await client.post(
                    meta_url,
                    headers=WP_HEADERS,
                    json={"status": fields["status"]},
                )
            if r2.status_code < 400:
                print(f"  ✅ Status '{fields['status']}' guardado")
            else:
                print(f"  ⚠️  No se pudo guardar 'status'. Cámbialo manualmente en WP.")
                print(f"      (Sube rual-hijo/register-propiedad.php al servidor si no lo has hecho)")
        except Exception as e_meta:
            print(f"  ⚠️  Status no guardado: {e_meta}")

    return post


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────
async def main(fb_url: str, location: str) -> None:
    print("=" * 60)
    print("  🏠 RUAL — Property Pipeline")
    print("=" * 60)

    # ── PASO 1: Scrape FB ──────────────────────────────────
    text, image_urls = await scrape_fb(fb_url)

    if not text and not image_urls:
        print("❌ No se pudo extraer contenido del post. Verifica la URL.")
        return

    # ── PASO 2: Geocodificar ──────────────────────────────
    lat, lng = await geocode(location)

    # ── PASO 3: Extraer campos ────────────────────────────
    print("\n📋 Extrayendo campos del texto (Gemini)...")
    fields = await extract_with_gemini(text, location)
    if fields is None:
        print("  ↩  Usando extracción regex...")
        fields = extract_fields(text, location)

    _tipo = fields.get('tipo') or ''
    _app = TYPE_FIELDS.get(_tipo, {})

    def _fval(key: str, v) -> str:
        """Formatea un campo: valor / '(no detectado)' / '(N/A)'"""
        if v is not None and v != "": return str(v)
        if _app.get(key) is False:    return "(N/A para este tipo)"
        return "(no detectado)"

    print(f"""
  Título:      {fields['title'][:70]}
  Status:      {fields.get('status') or '(no detectado)'}
  Tipo:        {fields.get('tipo')   or '(no detectado)'}
  Precio:      {fields.get('price')  or '(no detectado)'}
  Municipio:   {_fval('municipio',           fields.get('municipio'))}
  Recámaras:   {_fval('recamaras',           fields.get('recamaras'))}
  Baños:       {_fval('banos',               fields.get('banos'))}
  Estac.:      {_fval('estacionamientos',    fields.get('estacionamientos'))}
  M² Constr.:  {_fval('metros_construccion', fields.get('metros_construccion'))}
  M² Terreno:  {_fval('metros_terreno',      fields.get('metros_terreno'))}
  Lat/Lng:     {lat or '(no geocodificado)'} / {lng or '—'}

  📝 Descripción: {'Gemini (reescrita)' if fields.get('description') and len(fields['description']) < 600 else 'FB text (fallback)'}
    """)

    # Confirmar o editar campos antes de continuar
    print("─" * 60)
    print("  ¿Los campos se ven correctos?")
    print("  (podrás editarlos en el draft de WP antes de publicar)")
    confirm = input("  Continuar? [s/n]: ").strip().lower()
    if confirm not in ("s", "si", "sí", "y", "yes", ""):
        print("  Cancelado.")
        return

    # ── PASO 4: Elegir featured image ─────────────────────
    featured_idx = -1
    if image_urls:
        featured_idx = pick_featured_image(image_urls)
    else:
        print("\n⚠️  No hay imágenes para elegir.")

    # ── PASO 5: Descargar imágenes ────────────────────────
    if image_urls:
        slug_folder = re.sub(r"[^\w-]", "-", fields["title"][:40].lower()).strip("-")
        tmp_dir = Path(__file__).parent / "assets" / slug_folder
        print(f"\n⬇️  Descargando {len(image_urls)} imágenes...")
        local_paths = await download_images(image_urls, tmp_dir)
    else:
        local_paths = []

    # ── PASO 6: Subir imágenes a WP ───────────────────────
    featured_media_id = 0
    gallery_media_ids: list[tuple[int, str]] = []

    if local_paths:
        print(f"\n⬆️  Subiendo imágenes a WordPress...")
        for i, path in enumerate(local_paths):
            is_featured = (i == featured_idx)
            label = "PORTADA" if is_featured else f"galería {i + 1}"
            print(f"  ↑ {label}: {path.name}", end="  ", flush=True)
            try:
                mid, url = await upload_image_to_wp(path, title=f"{fields['title']} — {i + 1}")
                print(f"ID={mid}")
                if is_featured:
                    featured_media_id = mid
                else:
                    gallery_media_ids.append((mid, url))
            except Exception as e:
                print(f"⚠️  {e}")

    # ── PASO 7: Crear draft ───────────────────────────────
    print("\n📝 Creando draft en WordPress...")
    try:
        post = await create_wp_draft(
            fields=fields,
            lat=lat,
            lng=lng,
            featured_media_id=featured_media_id,
            gallery_media_ids=gallery_media_ids,
        )
        post_id   = post["id"]
        edit_link = f"{WP_BASE}/wp-admin/post.php?post={post_id}&action=edit"

        print("\n" + "=" * 60)
        print(f"  ✅ Draft creado — ID {post_id}")
        print(f"  🔗 {edit_link}")
        print("=" * 60)
        print("\n  Abriendo draft en el browser...")
        webbrowser.open(edit_link)

    except httpx.HTTPStatusError as e:
        print(f"\n❌ Error creando draft: {e.response.status_code}")
        print(e.response.text[:400])


if __name__ == "__main__":
    print("=" * 60)
    print("  🏠  RUAL — Property Pipeline")
    print("=" * 60)

    # ── Input 1: URL de Facebook ──
    if len(sys.argv) >= 2:
        fb_url = sys.argv[1]
        print(f"  URL FB:    {fb_url[:70]}...")
    else:
        print("\n  Pega la URL del post de Facebook y presiona Enter:")
        fb_url = input("  URL → ").strip()
        if not fb_url:
            print("  ❌ URL requerida.")
            sys.exit(1)

    # ── Input 2: Ubicación precisa ──
    if len(sys.argv) >= 3:
        location = sys.argv[2]
        print(f"  Ubicación: {location}")
    else:
        print("\n  Escribe la ubicación precisa de la propiedad")
        print("  (ej: 'Calle Bugambilias 123, Zapopan, Jalisco')")
        location = input("  Ubicación → ").strip()
        if not location:
            print("  ❌ Ubicación requerida.")
            sys.exit(1)

    print()
    asyncio.run(main(fb_url, location))
