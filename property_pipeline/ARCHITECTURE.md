# 🏗 Property Pipeline — Documento de Arquitectura Técnica

**Versión:** 1.0.0  
**Fecha:** 1 de marzo de 2026  
**Autor:** Arquitecto de Software Senior  
**Proyecto:** RuAl Inmobiliaria — Herramienta interna de publicación automatizada

---

## 📋 ÍNDICE

1. [Resumen Ejecutivo](#1-resumen-ejecutivo)
2. [Respuestas a Preguntas Críticas](#2-respuestas-a-preguntas-críticas)
3. [Arquitectura General](#3-arquitectura-general)
4. [Diagrama de Flujo](#4-diagrama-de-flujo)
5. [Estructura de Carpetas](#5-estructura-de-carpetas)
6. [Módulos del Sistema](#6-módulos-del-sistema)
7. [Estrategia de Backup y Seguridad](#7-estrategia-de-backup-y-seguridad)
8. [Evaluación de MCPs](#8-evaluación-de-mcps)
9. [Dependencias](#9-dependencias)
10. [Riesgos Técnicos y Legales](#10-riesgos-técnicos-y-legales)
11. [Roadmap por Fases](#11-roadmap-por-fases)
12. [Tiempo Estimado](#12-tiempo-estimado)
13. [Orden Recomendado de Desarrollo](#13-orden-recomendado-de-desarrollo)

---

## 1. RESUMEN EJECUTIVO

Property Pipeline es una herramienta interna que automatiza parcialmente la publicación de
propiedades inmobiliarias desde publicaciones públicas de Facebook hacia WordPress (CPT `propiedad`).

**Flujo principal:**
```
Facebook URL → Scraping → IA (mejora texto) → Extracción estructurada → Preview editable → Draft en WP
```

**Stack tecnológico:**
- **Backend:** Python 3.11+ / FastAPI
- **Scraping:** Playwright (headless Chromium)
- **IA:** Anthropic Claude API (primario) / OpenAI API (intercambiable)
- **WordPress:** REST API v2 + Application Passwords
- **Dashboard:** HTML/CSS/JS vanilla (servido por FastAPI)
- **Base de datos local:** SQLite (registro de operaciones)

---

## 2. RESPUESTAS A PREGUNTAS CRÍTICAS

### 🔥 2.1 — Modelo de IA: OpenAI vs Anthropic

**Pregunta: ¿Puedo usar la API de OpenAI sin pagar ChatGPT Pro?**

**Respuesta técnica:**
- La API de OpenAI y la suscripción a ChatGPT Pro son **productos completamente independientes**.
- Tener ChatGPT Pro **NO** te da créditos de API.
- Para usar la API de OpenAI necesitas:
  1. Crear una cuenta en https://platform.openai.com
  2. Agregar un método de pago
  3. Comprar créditos (mínimo ~$5 USD)
  4. Los costos se cobran por token consumido
- **Costos estimados para este caso de uso:**
  - GPT-4o-mini: ~$0.15 por cada 1M tokens de entrada, ~$0.60 por 1M de salida
  - Por propiedad procesada: ~$0.002-0.005 USD (extremadamente barato)

**Decisión de diseño:**
- El sistema está diseñado con **Anthropic Claude como proveedor primario** (ya tienes membresía).
- La arquitectura usa un **patrón Strategy/Factory** que permite intercambiar entre Anthropic y OpenAI
  sin cambiar ningún código de negocio.
- Solo se cambia la variable de entorno `AI_PROVIDER=anthropic` o `AI_PROVIDER=openai`.

**Nota sobre Anthropic API:**
- La membresía de Anthropic (claude.ai) también es independiente de la API.
- Para usar la API necesitas ir a https://console.anthropic.com y crear una API key.
- Los primeros $5 USD de crédito generalmente se incluyen al crear la cuenta de API.
- Claude 3.5 Haiku es el modelo más costo-efectivo para extracción: ~$0.25/1M tokens entrada.

### 🧠 2.2 — Campos ACF: Inspección dinámica

**Diseño implementado:**
- El módulo `wordpress/acf_inspector.py` consulta dinámicamente el esquema real del CPT.
- **NO asume campos** — inspecciona `/wp-json/wp/v2/propiedades?per_page=1` y los field groups de ACF.
- Genera un mapa JSON con: field_name, field_type, required, choices.
- El sistema solo escribe en campos que existen.
- Si un campo no existe, lo reporta y lo omite sin error.

**Campos actualmente detectados en tu código PHP:**

| Campo REST       | Meta keys (fallback)                | Tipo     |
|-----------------|-------------------------------------|----------|
| price           | price, precio                       | string   |
| location        | location, ubicacion, ubicación      | string   |
| status          | status, estatus                     | string   |
| specs           | specs, detalles, caracteristicas    | string   |
| description     | description, descripcion            | string   |
| tipo            | tipo, type                          | string   |
| recamaras       | recamaras                           | integer  |
| banos           | baños, banos                        | integer  |
| estacionamientos| estacionamientos                    | integer  |
| metros_construccion | metros-construccion, metros_construccion | string |
| metros_terreno  | metros-terreno, metros_terreno      | string   |
| ficha_tecnica   | ficha_tecnica, ficha-tecnica        | string   |
| featured        | featured, destacada                 | boolean  |
| gallery         | gallery (ACF gallery field)         | array    |
| lat             | lat, latitude                       | string   |
| lng             | lng, longitude                      | string   |
| orden           | orden, order                        | integer  |

### 🚨 2.3 — Backup antes de cualquier operación

**Respuesta: SÍ, absolutamente.**

Ver sección 7 para las 3 opciones diseñadas + recomendación.

---

## 3. ARQUITECTURA GENERAL

```
┌─────────────────────────────────────────────────────────────────┐
│                        MINI DASHBOARD                           │
│                   (HTML/CSS/JS — Puerto 8000)                   │
│                                                                 │
│  ┌──────────┐  ┌────────────┐  ┌──────────┐  ┌──────────────┐ │
│  │ Input URL│  │  Preview   │  │  Editor  │  │ Crear Draft  │ │
│  └────┬─────┘  └─────▲──────┘  └─────▲────┘  └──────┬───────┘ │
└───────┼──────────────┼────────────────┼──────────────┼─────────┘
        │              │                │              │
        ▼              │                │              ▼
┌───────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                            │
│                                                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ /scrape  │  │ /preview │  │ /update  │  │ /publish     │  │
│  └────┬─────┘  └──────────┘  └──────────┘  └──────┬───────┘  │
│       │                                            │          │
│  ┌────▼─────────────────────────────────────┐     │          │
│  │           PIPELINE ORCHESTRATOR           │     │          │
│  │                                           │     │          │
│  │  1. Facebook Scraper (Playwright)         │     │          │
│  │  2. Image Downloader                      │     │          │
│  │  3. AI Provider (Anthropic/OpenAI)        │     │          │
│  │  4. Structured Data Extractor             │     │          │
│  │  5. ACF Field Mapper                      │     │          │
│  └───────────────────────────────────────────┘     │          │
│                                                     │          │
│  ┌──────────────────────────────────────────────────▼────────┐│
│  │              WORDPRESS MODULE                              ││
│  │                                                            ││
│  │  ┌────────┐  ┌────────┐  ┌─────────┐  ┌───────────────┐  ││
│  │  │ Backup │→ │ Media  │→ │  Draft  │→ │ ACF Mapping   │  ││
│  │  │        │  │ Upload │  │ Create  │  │               │  ││
│  │  └────────┘  └────────┘  └─────────┘  └───────────────┘  ││
│  └───────────────────────────────────────────────────────────┘│
└───────────────────────────────────────────────────────────────┘
        │                                            │
        ▼                                            ▼
  ┌───────────┐                            ┌──────────────────┐
  │ Facebook  │                            │   WordPress      │
  │ (público) │                            │   REST API       │
  │           │                            │   Hostinger      │
  └───────────┘                            └──────────────────┘
```

### Principios de diseño:

1. **Modular:** Cada componente es independiente y testeable
2. **Desacoplado:** Proveedores de IA intercambiables vía Factory Pattern
3. **Seguro:** Backup obligatorio antes de escribir, solo drafts
4. **Idempotente:** Reprocesar la misma URL no duplica contenido
5. **Observable:** Logging completo de cada operación
6. **Escalable:** Preparado para multi-usuario (FASE 3+)

---

## 4. DIAGRAMA DE FLUJO

```
Usuario ingresa URL de Facebook
            │
            ▼
    ┌───────────────┐
    │ Validar URL   │──→ Error: URL no válida
    │ (es FB?)      │
    └───────┬───────┘
            │ ✓
            ▼
    ┌───────────────┐
    │ BACKUP        │──→ Guardar snapshot de propiedades actuales
    │ (automático)  │    en /backups/{timestamp}.json
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │ SCRAPING      │──→ Playwright abre URL
    │ Facebook      │    Extrae: texto + imágenes
    └───────┬───────┘
            │
            ├──→ Descarga imágenes a /assets/{slug}/
            │
            ▼
    ┌───────────────┐
    │ IA: Mejora    │──→ Anthropic/OpenAI
    │ de texto      │    - Título optimizado
    └───────┬───────┘    - Descripción profesional
            │            - Meta description SEO
            ▼
    ┌───────────────┐
    │ EXTRACCIÓN    │──→ JSON estructurado:
    │ estructurada  │    {precio, m2, recámaras, baños,
    └───────┬───────┘     colonia, tipo, etc.}
            │
            ▼
    ┌───────────────┐
    │ INSPECCIÓN    │──→ Consultar ACF schema real
    │ ACF dinámica  │    Mapear datos → campos existentes
    └───────┬───────┘
            │
            ▼
    ┌───────────────┐
    │ PREVIEW       │──→ Dashboard muestra:
    │ editable      │    - Título (editable)
    └───────┬───────┘    - Descripción (editable)
            │            - Imágenes (reordenables)
            │            - Campos ACF (editables)
            │            - Meta SEO (editable)
            ▼
    ┌───────────────┐
    │ PUBLICACIÓN   │──→ Solo como DRAFT
    │ WP Draft      │    1. Subir imágenes a Media Library
    └───────┬───────┘    2. Crear post draft
            │            3. Asignar featured_media
            │            4. Escribir campos ACF
            ▼            5. Asignar galería
    ┌───────────────┐
    │ CONFIRMACIÓN  │──→ Devolver:
    │               │    - URL del draft en WP Admin
    └───────────────┘    - ID del post creado
                         - Log de operaciones
```

---

## 5. ESTRUCTURA DE CARPETAS

```
property_pipeline/
│
├── ARCHITECTURE.md              ← Este documento
├── README.md                    ← Guía de uso rápido
├── requirements.txt             ← Dependencias Python
├── .env.example                 ← Template de variables de entorno
├── pyproject.toml               ← Configuración del proyecto
├── main.py                      ← Entry point FastAPI
│
├── config/
│   ├── __init__.py
│   └── settings.py              ← Pydantic Settings (env vars)
│
├── ai/
│   ├── __init__.py
│   ├── base.py                  ← ABC: AIProvider interface
│   ├── anthropic_provider.py    ← Implementación Anthropic Claude
│   ├── openai_provider.py       ← Implementación OpenAI
│   ├── factory.py               ← Factory para crear provider
│   ├── prompts.py               ← Templates de prompts
│   └── extractor.py             ← Extracción de datos estructurados
│
├── scraper/
│   ├── __init__.py
│   ├── facebook.py              ← Scraper principal de Facebook
│   ├── image_downloader.py      ← Descarga y almacenamiento de imágenes
│   └── sanitizer.py             ← Sanitización de texto
│
├── wordpress/
│   ├── __init__.py
│   ├── client.py                ← Cliente REST API de WordPress
│   ├── media.py                 ← Subida de archivos media
│   ├── acf_inspector.py         ← Inspector dinámico de campos ACF
│   ├── backup.py                ← Módulo de backup
│   └── publisher.py             ← Publicador de drafts
│
├── models/
│   ├── __init__.py
│   └── schemas.py               ← Modelos Pydantic (request/response)
│
├── pipeline/
│   ├── __init__.py
│   └── orchestrator.py          ← Orquestador del pipeline completo
│
├── api/
│   ├── __init__.py
│   └── routes.py                ← Endpoints de la API FastAPI
│
├── dashboard/
│   ├── index.html               ← Interfaz web del dashboard
│   ├── styles.css               ← Estilos del dashboard
│   └── app.js                   ← Lógica del dashboard
│
├── assets/                      ← Imágenes descargadas (por propiedad)
│   └── .gitkeep
│
├── backups/                     ← Backups automáticos
│   └── .gitkeep
│
├── logs/                        ← Archivos de log
│   └── .gitkeep
│
└── tests/
    ├── __init__.py
    ├── conftest.py              ← Fixtures de pytest
    ├── test_ai.py
    ├── test_scraper.py
    └── test_wordpress.py
```

---

## 6. MÓDULOS DEL SISTEMA

### 6.1 — Scraper de Facebook

**Tecnología:** Playwright (headless Chromium)

**Justificación de Playwright sobre alternativas:**
| Criterio | Playwright | Selenium | Puppeteer | requests/BS4 |
|----------|-----------|----------|-----------|---------------|
| JS rendering | ✅ Nativo | ✅ Lento | ✅ Nativo | ❌ No |
| Facebook JS-heavy | ✅ Excelente | ⚠️ Frágil | ✅ Bueno | ❌ Imposible |
| Auto-wait | ✅ Nativo | ❌ Manual | ⚠️ Parcial | N/A |
| Headless | ✅ Default | ⚠️ Config | ✅ Default | N/A |
| Python support | ✅ Oficial | ✅ Oficial | ❌ Node | ✅ |
| Velocidad | ⚡ Rápido | 🐌 Lento | ⚡ Rápido | ⚡⚡ |

**Estrategia de scraping:**

1. Navegar a la URL pública de Facebook
2. Esperar carga de contenido dinámico (auto-wait de Playwright)
3. Extraer texto del post usando selectores resilientes
4. Extraer URLs de imágenes del post
5. Manejar lazy loading de imágenes (scroll + wait)
6. Fallback: Si los selectores principales fallan, usar `aria-*` y `role` como alternativas

**Manejo de cambios de DOM:**
- Selectores primarios + 3 niveles de fallback
- Logging de selectores que fallan para ajuste rápido
- El scraper reporta confianza (alta/media/baja) según qué selectores funcionaron

**Descarga de imágenes:**
- Imágenes se guardan en: `property_pipeline/assets/{slug}/`
- Formato: `{slug}_001.jpg`, `{slug}_002.jpg`, etc.
- Se verifica integridad (tamaño mínimo, formato válido)

### 6.2 — Módulo de IA

**Patrón:** Strategy + Factory

```python
# Uso:
provider = AIProviderFactory.create("anthropic")  # o "openai"
result = await provider.enhance_property(raw_text, images_context)
```

**Salida del módulo IA:**
```json
{
  "title": "Casa de 3 recámaras en Col. Providencia — Ideal para familias",
  "description": "Amplia residencia de 180 m² de construcción...",
  "meta_description": "Casa en venta en Col. Providencia, Guadalajara. 3 recámaras...",
  "structured_data": {
    "precio": 2850000,
    "tipo": "venta",
    "recamaras": 3,
    "banos": 2,
    "estacionamientos": 2,
    "metros_construccion": "180",
    "metros_terreno": "250",
    "ubicacion": "Col. Providencia, Guadalajara, Jalisco"
  }
}
```

**Modelos recomendados:**
- **Anthropic:** Claude 3.5 Haiku (rápido, económico) o Claude 3.5 Sonnet (mejor calidad)
- **OpenAI:** GPT-4o-mini (económico) o GPT-4o (mejor calidad)

### 6.3 — Extractor Estructurado

Combina:
1. **Regex patterns** para detectar datos obvios (precios, m², etc.)
2. **IA** para datos que requieren comprensión contextual
3. **Validación** con reglas de negocio específicas de México

Patrones detectados:
- Precio: `$2,850,000`, `2.8 mdp`, `$28,500/mes`
- m²: `180 m2`, `180m²`, `180 metros`
- Habitaciones: `3 recámaras`, `3 rec`, `3 hab`
- Baños: `2 baños`, `2 wc`, `2.5 baños`
- Colonia: detección por contexto (después de "Col.", "Fracc.", "en")
- Tipo: venta/renta (detección por keywords)

### 6.4 — Integración WordPress

**Autenticación:** Application Passwords (nativo WP 5.6+)

```
WordPress Admin → Users → Edit Profile → Application Passwords
→ Crear "PropertyPipeline" → Guardar password generado
```

**Endpoints utilizados:**
- `GET /wp-json/wp/v2/propiedad` — Leer propiedades (backup)
- `POST /wp-json/wp/v2/propiedad` — Crear draft
- `POST /wp-json/wp/v2/media` — Subir imágenes
- `GET /wp-json/wp/v2/types/propiedad` — Inspeccionar CPT schema
- `GET /wp-json/acf/v3/propiedades/{id}` — Leer campos ACF (si plugin ACF REST activo)

### 6.5 — Inspector ACF Dinámico

**Estrategia de inspección (3 niveles):**

1. **Nivel 1 — ACF REST API** (si ACF PRO o plugin REST disponible):
   - `GET /wp-json/acf/v3/propiedades/{id}`
   - Devuelve todos los campos con tipos

2. **Nivel 2 — Introspección por muestra:**
   - Obtener una propiedad existente vía REST
   - Analizar qué campos meta existen
   - Inferir tipos por los valores

3. **Nivel 3 — Endpoint personalizado (requiere snippet PHP):**
   - Instalar un mu-plugin mínimo que expone la estructura de ACF
   - Más seguro y completo

### 6.6 — Mini Dashboard

**Características:**
- Input para URL de Facebook
- Botón "Procesar"
- Progress bar con etapas
- Preview con:
  - Título (editable)
  - Descripción (editable, rich text básico)
  - Galería de imágenes (arrastrar para reordenar, seleccionar featured)
  - Campos ACF detectados (editables)
  - Meta SEO (editable)
- Botón "Crear Draft en WordPress"
- Confirmación con link al draft

---

## 7. ESTRATEGIA DE BACKUP Y SEGURIDAD

### Opción 1: Backup vía Export JSON (REST API)

```python
# Descarga TODAS las propiedades actuales como JSON
GET /wp-json/wp/v2/propiedad?per_page=100&status=publish,draft
# Guarda en: backups/{timestamp}_propiedades.json
```

**Ventajas:**
- No requiere acceso al servidor
- Funciona remotamente
- Incluye campos ACF si están expuestos
- Portable y legible

**Desventajas:**
- No incluye archivos media (solo URLs)
- Paginación necesaria si >100 propiedades
- No captura revisiones de WP

**Velocidad:** ~2-5 segundos

### Opción 2: Backup vía WP-CLI

```bash
wp export --post_type=propiedad --dir=/backups/
wp db export propiedades_$(date +%Y%m%d_%H%M%S).sql --tables=wp_posts,wp_postmeta
```

**Ventajas:**
- Export completo incluyendo revisiones
- Formato WXR (importable directo)
- Incluye metadatos completos

**Desventajas:**
- Requiere acceso SSH al servidor
- Hostinger puede limitar WP-CLI
- Más complejo de automatizar remotamente

### Opción 3: Backup de Base de Datos Parcial

```sql
-- Solo tablas relevantes
mysqldump -u USER -p DB_NAME wp_posts wp_postmeta
  --where="post_type='propiedad'"
  > backup_propiedades.sql
```

**Ventajas:**
- Backup más completo posible
- Restauración exacta
- Incluye absolutamente todo

**Desventajas:**
- Requiere acceso MySQL directo
- Riesgo si se ejecuta mal
- Hostinger puede restringir acceso directo

### ✅ OPCIÓN RECOMENDADA: Híbrida (Opción 1 + verificación)

**Justificación:**
1. No requiere SSH ni acceso a BD
2. Funciona 100% vía REST API (ya configurada)
3. Suficiente para el caso de uso (crear drafts)
4. Verificable y auditable

**Flujo de seguridad implementado:**

```
PASO 1: BACKUP AUTOMÁTICO
├── Descargar todas las propiedades via REST API
├── Guardar JSON en backups/{timestamp}_pre_operation.json
├── Verificar integridad (count, checksums)
└── Registrar en log

PASO 2: CREAR DRAFT
├── El post se crea SIEMPRE como draft (status: 'draft')
├── NUNCA se crea como 'publish'
├── Se registra el ID del post creado
└── Se genera URL del draft en WP Admin

PASO 3: VALIDACIÓN POST-CREACIÓN
├── Leer el draft creado vía REST
├── Comparar campos enviados vs campos guardados
├── Verificar que imágenes se subieron correctamente
└── Reportar discrepancias

PASO 4: PUBLICACIÓN MANUAL
├── El usuario va al WP Admin
├── Revisa el draft manualmente
├── Solo el usuario puede hacer click en "Publicar"
└── El sistema NUNCA publica automáticamente
```

**Protecciones adicionales:**
- Rate limiting: máximo 5 drafts por hora
- Dedup: verificar que la URL de Facebook no se procesó antes
- Dry run: modo simulación que no escribe en WP
- Rollback: endpoint para eliminar el último draft creado

---

## 8. EVALUACIÓN DE MCPs

### ✅ Playwright MCP — **RECOMENDADO**
**Uso:** Scraping de Facebook, navegación JS-heavy
**Justificación:** Esencial. Facebook es una SPA que requiere renderizado JS completo.
Ya lo tienes disponible como `mcp_microsoft_pla_*`.

### ✅ Filesystem MCP — **ÚTIL**
**Uso:** Gestión de archivos descargados, backups, logs
**Justificación:** Moderadamente útil. Python maneja filesystem nativo, pero el MCP
permite inspeccionar y depurar archivos desde el IDE sin salir del flujo.

### ⚠️ WordPress MCP — **EVALUAR**
**Uso:** Interacción directa con WP sin código custom
**Justificación:** No existe un MCP maduro de WordPress todavía. Nuestro módulo
`wordpress/client.py` cubre todo lo necesario vía REST API directa.
Si en el futuro aparece uno oficial, se podría integrar.

### ✅ Browser Automation MCP (Playwright) — **YA INCLUIDO**
**Uso:** Es el mismo que Playwright MCP.
**Justificación:** Para debugging, puedes usar el MCP de Playwright directamente
desde Copilot para testear selectores de Facebook antes de codificarlos.

### ✅ Testing MCP — **RECOMENDADO PARA DESARROLLO**
**Uso:** Ejecutar tests desde el IDE
**Justificación:** Pytest se puede ejecutar desde terminal, pero un MCP de testing
permitiría integración más fluida. Usar la extensión de Python Testing de VS Code.

### 🆕 Context7 (get-library-docs) — **YA DISPONIBLE**
**Uso:** Consultar documentación de FastAPI, Playwright, Anthropic, etc.
**Justificación:** Ya lo tienes. Útil para consultar APIs actualizadas durante desarrollo.

### 📊 Firecrawl MCP — **ALTERNATIVA DE RESPALDO**
**Uso:** Si Playwright tiene problemas con Facebook, Firecrawl puede ser un fallback
**Justificación:** Firecrawl maneja proxies, JavaScript, y anti-bot. Es más costoso
pero más resiliente para scraping a largo plazo.

---

## 9. DEPENDENCIAS

### Python (requirements.txt)

```
# Core
fastapi==0.115.*
uvicorn[standard]==0.34.*
pydantic==2.*
pydantic-settings==2.*
python-dotenv==1.*
python-multipart==0.0.*

# AI Providers
anthropic==0.42.*
openai==1.59.*

# Scraping
playwright==1.49.*

# WordPress / HTTP
httpx==0.28.*
aiofiles==24.*
Pillow==11.*

# Utilities
python-slugify==8.*
loguru==0.7.*

# Testing
pytest==8.*
pytest-asyncio==0.24.*
pytest-httpx==0.34.*

# Database (local tracking)
aiosqlite==0.20.*
```

### Sistema
- Python 3.11+
- Node.js (para Playwright browsers)
- Chromium (instalado por Playwright)

---

## 10. RIESGOS TÉCNICOS Y LEGALES

### Riesgos Técnicos

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Facebook cambia DOM | 🔴 Alta | 🟡 Medio | Selectores multinivel, logging de fallos, actualización ágil |
| Facebook bloquea scraping | 🟡 Media | 🔴 Alto | User-agent rotación, delays aleatorios, modo headful como fallback |
| Rate limiting de WP API | 🟢 Baja | 🟡 Medio | Throttling interno, retry con backoff |
| ACF fields cambian | 🟢 Baja | 🟡 Medio | Inspección dinámica (no hardcoded) |
| API de IA no disponible | 🟢 Baja | 🟡 Medio | Fallback al otro proveedor, cache de últimas respuestas |
| Imágenes de Facebook caducan | 🟡 Media | 🟡 Medio | Descarga inmediata, no guardar solo URLs |
| Corrupción de datos en WP | 🟢 Baja | 🔴 Alto | Backup pre-operación, solo drafts, validación post-creación |

### Riesgos Legales del Scraping

| Aspecto | Evaluación | Notas |
|---------|-----------|-------|
| Términos de Servicio de Facebook | ⚠️ **Gris** | Los ToS prohíben scraping automatizado. Uso interno y bajo volumen reduce riesgo. |
| GDPR/Privacidad | ✅ **Bajo riesgo** | Publicaciones son públicas. No se extraen datos personales de usuarios. |
| Propiedad intelectual | ⚠️ **Medio** | Las fotos pertenecen al publicador original. Al republicar, se debe considerar uso justo. |
| Ley mexicana (LFPDPPP) | ✅ **Bajo riesgo** | No se procesan datos personales. Solo información pública de propiedades. |

**Recomendaciones legales:**
1. **Uso estrictamente interno** — no vender ni distribuir los datos extraídos
2. **Volumen bajo** — no hacer scraping masivo (solo URLs individuales bajo demanda)
3. **Atribución** — considerar mencionar "Publicado originalmente en Facebook" cuando sea apropiado
4. **Sin almacenamiento de datos personales** — si el post tiene nombre/teléfono del publicador, eliminarlo
5. **Consentimiento implícito** — si las publicaciones son de colegas inmobiliarios, considerar un acuerdo verbal

---

## 11. ROADMAP POR FASES

### FASE 1 — MVP (2-3 semanas)
**Objetivo:** Pipeline funcional de punta a punta

- [x] Estructura de proyecto
- [ ] Configuración de entorno (.env, settings)
- [ ] Scraper básico de Facebook (Playwright)
- [ ] Módulo de IA con Anthropic (texto + extracción)
- [ ] Cliente WordPress REST API
- [ ] Subida de media
- [ ] Creación de draft con campos básicos
- [ ] Dashboard mínimo (input → proceso → preview → crear draft)
- [ ] Backup JSON antes de operaciones
- [ ] Tests unitarios básicos

**Entregable:** Herramienta local que procesa 1 URL y crea 1 draft

### FASE 2 — Hardening (1-2 semanas)
**Objetivo:** Robustez y confiabilidad

- [ ] Selectores Facebook resilientes (múltiples fallback)
- [ ] Manejo de errores completo (retry, timeout, graceful degradation)
- [ ] Validación post-publicación
- [ ] Logging estructurado
- [ ] Rate limiting
- [ ] Deduplicación de URLs procesadas
- [ ] Inspector ACF dinámico completo
- [ ] Tests de integración
- [ ] Modo dry-run
- [ ] Documentación de uso

**Entregable:** Herramienta estable para uso diario

### FASE 3 — Escalabilidad (2-3 semanas)
**Objetivo:** Preparar para múltiples usuarios

- [ ] Base de datos SQLite/PostgreSQL para tracking
- [ ] Cola de tareas (procesamiento async)
- [ ] Historial de operaciones
- [ ] Múltiples proveedores de IA en paralelo
- [ ] Cache de resultados de IA
- [ ] API keys por usuario
- [ ] Dashboard mejorado con historial
- [ ] Procesamiento batch de múltiples URLs
- [ ] Webhooks para notificaciones

**Entregable:** Herramienta multi-usuario básica

### FASE 4 — SaaS (4-6 semanas)
**Objetivo:** Producto comercializable

- [ ] Autenticación/autorización (JWT, OAuth)
- [ ] Multi-tenancy (cada cliente su WP)
- [ ] Dashboard profesional (React/Vue)
- [ ] Sistema de billing
- [ ] Onboarding automatizado
- [ ] Métricas y analytics
- [ ] CDN para imágenes
- [ ] Deployment containerizado (Docker)
- [ ] CI/CD pipeline
- [ ] Documentación API pública

**Entregable:** SaaS desplegable

---

## 12. TIEMPO ESTIMADO

| Fase | Duración | Esfuerzo | Acumulado |
|------|----------|----------|-----------|
| FASE 1 — MVP | 2-3 semanas | 40-60 hrs | 40-60 hrs |
| FASE 2 — Hardening | 1-2 semanas | 20-30 hrs | 60-90 hrs |
| FASE 3 — Escalabilidad | 2-3 semanas | 40-50 hrs | 100-140 hrs |
| FASE 4 — SaaS | 4-6 semanas | 80-120 hrs | 180-260 hrs |

**Nota:** Tiempos para un desarrollador full-stack senior trabajando ~15-20 hrs/semana.

---

## 13. ORDEN RECOMENDADO DE DESARROLLO

### Semana 1
1. ✅ Configuración del proyecto (estructura, deps, .env)
2. WordPress Client + Backup (confirmar que puedes leer/escribir vía REST)
3. Inspector ACF (mapear campos reales)

### Semana 2
4. Scraper Facebook básico (extraer texto + URLs de imágenes)
5. Image downloader (descargar y organizar)
6. Módulo IA con Anthropic (mejorar texto)

### Semana 3
7. Extractor estructurado (regex + IA)
8. Publisher (crear draft con todo: media, ACF, gallery)
9. Orchestrator (unir todo el pipeline)

### Semana 4
10. Dashboard mínimo funcional
11. Tests de integración
12. Documentación y pruebas end-to-end

---

## 🔐 NOTA DE SEGURIDAD

**⚠️ IMPORTANTE:** El archivo `wp-config.php` en este repositorio contiene
credenciales de base de datos en texto plano. Esto debe ser remediado:

1. Agregar `wp-config.php` al `.gitignore`
2. Rotar las credenciales de BD si fueron expuestas en Git
3. Las credenciales del Property Pipeline se manejan exclusivamente vía `.env`
   (que también está en `.gitignore`)
