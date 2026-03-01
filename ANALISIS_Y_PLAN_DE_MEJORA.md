# 🔍 Análisis Completo y Plan de Mejora — RuAl Inmobiliaria

> **Fecha:** Febrero 2026  
> **Sitio:** https://inmobiliariarual.com  
> **Arquitectura:** Headless WordPress (backend API) + Frontend estático (HTML/CSS/JS)

---

## PARTE 1: HALLAZGOS Y PUNTOS CRÍTICOS

### 🔴 CRÍTICOS (Resolver de inmediato)

#### 1. El formulario de contacto NO envía datos
**Archivo:** `contacto.html` (línea ~162)  
El formulario solo valida los campos y muestra "¡Mensaje enviado!" pero **nunca envía nada** — ni por email, ni a la API, ni a ningún lado. Es un `preventDefault()` que hace `f.reset()` y ya.
```
Impacto: Estás perdiendo leads/clientes. Ningún mensaje de contacto llega a nadie.
```

#### 2. Número de WhatsApp inconsistente
- `index.html`, `propiedades.html`, `contacto.html` → usan `523333888019`
- `header-propiedad.php` → usa `523313089360`
- `api-config.js` → define `RUAL_WA = '523313089360'` pero nunca se usa en el front estático
- El front estático tiene el número **hardcodeado** en múltiples lugares en lugar de usar `window.RUAL_WA`
```
Impacto: Algunos mensajes de WhatsApp llegan a un número diferente. Inconsistencia de marca.
```

#### 3. `api-config.js` tiene código muerto y lógica contradictoria
El archivo ejecuta toda una lógica para calcular `base` con puertos y localhost, pero al final la sobreescribe con:
```js
window.RUAL_API_BASE = window.RUAL_API_BASE || 'https://inmobiliariarual.com/wp';
```
Todo el código previo (líneas 1-30) es **completamente ignorado** porque `RUAL_API_BASE` nunca está definido antes. Es código de desarrollo local que quedó en producción.

#### 4. Structured Data (Schema.org) incorrecto en `single-propiedad.php`
```json
{
  "@type": "Offer",          // ← Debería ser "RealEstateListing" o "Product"
  "offers": { "@type": "Offer" } // ← Offer dentro de Offer es inválido
}
```
Google no va a generar rich snippets con este schema. Necesita ser `RealEstateListing` con las propiedades correctas.

#### 5. Script de Bootstrap cargado en `<head>` ANTES del CSS en `index.html`
```html
<head>
  <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>  <!-- ← Primera línea del head -->
  <link href="https://fonts.googleapis.com/css2?family=Inter...">
```
Esto **bloquea el render** de toda la página. El JS de Bootstrap se carga síncronamente antes que cualquier CSS, y además se carga de nuevo al final del body. **Bootstrap se carga 2 veces** en `index.html`.

#### 6. Archivo de diagnóstico expuesto (`diagnostico-featured.php`)
Este archivo hace `require_once('../../../wp-load.php')` y expone información sensible de la base de datos. Aunque tiene verificación de admin, el simple hecho de que esté accesible es un riesgo de seguridad. **Debe eliminarse de producción.**

---

### 🟡 IMPORTANTES (Resolver pronto)

#### 7. CSS inline masivo y duplicado en cada página
Cada archivo HTML tiene ~200-300 líneas de CSS idéntico (variables, cards, header, footer, etc.) duplicado entre `index.html`, `propiedades.html` y `contacto.html`. También `single-propiedad.php` tiene su propio bloque `<style>` masivo.
```
Impacto: Mantenimiento difícil, inconsistencias de estilo entre páginas, mayor peso de descarga.
Solución: Extraer a un archivo CSS compartido.
```

#### 8. Header y Footer duplicados en cada HTML
El header (nav) y footer son copiar-pegar entre las 3 páginas. Cualquier cambio (logo, links, teléfono) requiere editar 3+ archivos.
```
Solución: Crear componentes reutilizables (partials) mediante JS o un mini build system.
```

#### 9. Funciones JS duplicadas entre páginas
Las funciones `normalize()`, `esc()`, `fmtPrice()`, `isFeatured()`, `buildCarousel()`, `initCarousels()`, `fetchWithTimeout()` están **copiadas casi idénticas** en `index.html` y `propiedades.html`.
```
Solución: Extraer a un archivo JS compartido (ej: rual-utils.js).
```

#### 10. `single-propiedad.php` — `<head>` duplicado
El archivo usa `get_header('propiedad')` que ya genera un `<head>` completo, pero luego agrega OTRO bloque `<head>` manual con metas, estilos y GA. Esto produce un HTML **inválido con dos `<head>`**.
```html
<!-- header-propiedad.php ya genera: -->
<head>...</head>
<!-- Luego single-propiedad.php agrega: -->
<head>
  <title>...</title>
  <meta name="description"...>
  <!-- Bloque de 150 líneas de CSS -->
</head>
```

#### 11. No hay manejo de errores de red visible al usuario
Si el API de WordPress está caído, las propiedades simplemente no cargan y solo aparece "Cargando...". El retry funciona pero si falla 3 veces muestra un error genérico sin opciones claras.

#### 12. Año del copyright hardcodeado como 2025
En los 3 archivos HTML el footer dice `© 2025`. En `footer-propiedad.php` se usa `date('Y')` correctamente, pero en el front estático no.

#### 13. El texto "Headless WP + Front estático" visible en el footer
```
Impacto: Expone la arquitectura interna al público. Los usuarios no necesitan saber esto.
```

#### 14. Links mixtos entre URLs relativas y absolutas
- Algunos links usan `href="/"` (relativo)
- Otros usan `href="https://inmobiliariarual.com/propiedades/"` (absoluto hardcodeado)
- Otros usan `href="/index.html#destacadas"` (relativo con extensión)
```
Impacto: Si migras el dominio o usas staging, los links absolutos se rompen.
```

---

### 🟢 MEJORAS (Para optimizar)

#### 15. Rendimiento — Imágenes sin optimizar
- Las imágenes del hero y assets NO tienen formatos modernos (WebP/AVIF)
- No hay `srcset` para servir diferentes tamaños según el dispositivo
- La imagen hero (`pexels-heyho-8134848.jpg`) tiene `loading="lazy"` pero debería ser `loading="eager"` por ser LCP (Largest Contentful Paint)

#### 16. Sin Service Worker / PWA básico
Para una inmobiliaria, una PWA básica permitiría:
- Caché offline de propiedades visitadas
- Notificaciones push de nuevas propiedades
- Instalación en pantalla de inicio del móvil

#### 17. SEO — Falta sitemap.xml y robots.txt para el front estático
El sitio estático no tiene `sitemap.xml` propio ni `robots.txt`. Google puede estar indexando las páginas de WP en lugar del front estático.

#### 18. Accesibilidad (a11y) incompleta
- Faltan `aria-label` en muchos botones de solo ícono
- Los carouseles no tienen roles ARIA completos
- El contraste del texto amarillo (`#ffc107`) sobre blanco **no cumple WCAG AA** (ratio ~1.87:1, mínimo es 4.5:1)
- El formulario de contacto no tiene `aria-describedby` para errores

#### 19. Seguridad — CSP demasiado simple
Solo tiene `upgrade-insecure-requests` en `index.html`. Falta una política de seguridad de contenido real:
- `script-src` para limitar scripts
- `style-src` para limitar estilos
- `img-src` para limitar orígenes de imágenes
- `frame-src` para limitar iframes (Google Maps)

#### 20. CORS configurado pero insuficiente
El `functions.php` permite CORS solo desde `inmobiliariarual.com` y `www.inmobiliariarual.com`, lo cual es correcto, pero:
- No maneja subpaths
- Si el front corre en otro dominio (staging), no funciona
- Debería ser configurable desde el admin, no hardcodeado

#### 21. Backend — Meta queries sin índice
Los filtros de precio, recámaras, baños, etc. usan `meta_query` que en WordPress son **notoriamente lentos** en tablas grandes. Mientras tengas pocas propiedades funciona, pero no escala.

#### 22. Backend — Sin caché de API
Las respuestas del REST API no se cachean. Cada request hace queries a la BD. Con un transient cache de 5-10 minutos, podrías reducir la carga drásticamente.

#### 23. Backend — `permission_callback` demasiado abierto
```php
'permission_callback' => '__return_true',
```
El endpoint es público (correcto para lectura), pero no hay rate limiting. Un bot podría hacer miles de requests sin control.

#### 24. El mapa se refresca cada 5 minutos innecesariamente
```js
setInterval(window.RualMap.refreshMapMarkers, 5 * 60 * 1000);
```
Las propiedades no cambian cada 5 minutos. Esto genera requests innecesarios al API.

#### 25. `rual_field()` definida 2 veces
`single-propiedad.php` define su propia función `rual_field()` que hace lo mismo que `rual_get_meta_first()` de `register-propiedad.php`. Duplicación de lógica.

#### 26. Filtros branding añadidos DESPUÉS de `get_footer()`
Al final de `single-propiedad.php`:
```php
<?php get_footer('propiedad'); ?>
<?php
function rual_change_branding($content) { ... }
add_filter('the_content', 'rual_change_branding');
```
Este código se ejecuta **después** del footer, por lo que los filtros **nunca se aplican** porque el contenido ya fue renderizado.

---

## PARTE 2: PLAN DE MEJORA (Priorizado)

### 📋 Fase 1 — Correcciones Críticas (Semana 1-2)

| # | Tarea | Archivos | Esfuerzo |
|---|-------|----------|----------|
| 1 | **Implementar envío real del formulario de contacto** — Conectar a un endpoint WP REST o servicio como Formspree/EmailJS | `contacto.html`, nuevo endpoint PHP | 4-6h |
| 2 | **Unificar número de WhatsApp** — Usar `window.RUAL_WA` en todo el front en lugar de números hardcodeados | `index.html`, `propiedades.html`, `contacto.html`, `header-propiedad.php` | 1-2h |
| 3 | **Limpiar `api-config.js`** — Eliminar código muerto de desarrollo local | `api-config.js` | 30min |
| 4 | **Eliminar la doble carga de Bootstrap JS** en `index.html` | `index.html` | 15min |
| 5 | **Eliminar `diagnostico-featured.php`** de producción | `rual-hijo/diagnostico-featured.php` | 5min |
| 6 | **Corregir el `<head>` duplicado** en `single-propiedad.php` — Mover metas y estilos al header template | `single-propiedad.php`, `header-propiedad.php` | 2h |
| 7 | **Corregir Schema.org** — Usar `RealEstateListing` con propiedades válidas | `single-propiedad.php` | 1h |

### 📋 Fase 2 — Refactorización y DRY (Semana 3-4)

| # | Tarea | Archivos | Esfuerzo |
|---|-------|----------|----------|
| 8 | **Extraer CSS compartido** a `css/rual-styles.css` | Todos los HTML + crear CSS externo | 4-6h |
| 9 | **Extraer JS compartido** a `js/rual-utils.js` (normalize, esc, fmtPrice, buildCarousel, etc.) | Todos los HTML + crear JS externo | 3-4h |
| 10 | **Crear Header/Footer como componentes JS** que se inyecten dinámicamente o usar un mini templating | Todos los HTML | 3-4h |
| 11 | **Unificar `rual_field()` / `rual_get_meta_first()`** — Eliminar duplicados PHP | `single-propiedad.php`, `register-propiedad.php` | 1h |
| 12 | **Mover filtro de branding** antes del render | `single-propiedad.php` → `functions.php` | 30min |
| 13 | **Actualizar copyright** a dinámico en el front (JS: `new Date().getFullYear()`) | Todos los HTML footers | 30min |
| 14 | **Eliminar texto técnico** del footer ("Headless WP + Front estático") | Todos los footers | 15min |

### 📋 Fase 3 — SEO y Rendimiento (Semana 5-6)

| # | Tarea | Archivos | Esfuerzo |
|---|-------|----------|----------|
| 15 | **Crear `sitemap.xml`** estático para el front (o generarlo con script) | Nuevo archivo | 1-2h |
| 16 | **Crear `robots.txt`** adecuado | Nuevo archivo | 30min |
| 17 | **Optimizar imágenes** — Convertir a WebP, agregar `srcset`, corregir `loading` del hero | Assets + HTML | 3-4h |
| 18 | **Agregar caché a las respuestas del API** con WordPress Transients (5-10 min TTL) | `register-propiedad.php` | 2-3h |
| 19 | **Eliminar refresh automático** del mapa cada 5 min, o subir a 30 min | `propiedades.html` | 15min |
| 20 | **Mejorar Schema.org** — Agregar `LocalBusiness` al home y `BreadcrumbList` a todas las páginas | `index.html`, `propiedades.html` | 2h |

### 📋 Fase 4 — Seguridad y Producción (Semana 7-8)

| # | Tarea | Archivos | Esfuerzo |
|---|-------|----------|----------|
| 21 | **Implementar CSP completa** con headers en lugar de meta tag | `.htaccess` o `functions.php` | 2h |
| 22 | **Agregar rate limiting** al endpoint REST (limitar requests por IP) | `register-propiedad.php` o plugin WP | 2-3h |
| 23 | **Hacer CORS configurable** desde el admin en vez de hardcodeado | `functions.php` | 1-2h |
| 24 | **Agregar security headers**: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` | `.htaccess` o `functions.php` | 1h |
| 25 | **Auditar permisos de archivos** en Hostinger y asegurar que wp-config.php no sea accesible | Hostinger config | 1h |

### 📋 Fase 5 — Accesibilidad y UX (Semana 9-10)

| # | Tarea | Archivos | Esfuerzo |
|---|-------|----------|----------|
| 26 | **Corregir contraste de colores** — El amarillo `#ffc107` sobre blanco no cumple WCAG | CSS variables | 2h |
| 27 | **Agregar `aria-label`** a botones de solo ícono (WhatsApp, carruseles) | Todos los HTML + PHP | 2h |
| 28 | **Mejorar navegación por teclado** — Focus states, skip links | CSS + HTML | 2-3h |
| 29 | **Agregar estados de error accesibles** al formulario de contacto | `contacto.html` | 1-2h |
| 30 | **Agregar página 404 personalizada** | Nuevo archivo HTML + WP config | 2h |

---

## PARTE 3: MÉTRICAS DE ÉXITO

| Métrica | Actual (estimado) | Meta |
|---------|-------------------|------|
| Lighthouse Performance | ~60-70 | >90 |
| Lighthouse SEO | ~75-80 | >95 |
| Lighthouse Accessibility | ~65-75 | >90 |
| Time to First Byte (TTFB) | ~800ms | <400ms |
| Largest Contentful Paint (LCP) | ~3-4s | <2.5s |
| Formulario de contacto funcional | ❌ | ✅ |
| Schema.org válido | ❌ | ✅ |
| HTML válido (W3C) | ❌ | ✅ |

---

## RESUMEN EJECUTIVO

**Lo que está bien hecho:**
- ✅ La arquitectura headless es inteligente para una empresa pequeña
- ✅ El diseño visual es profesional y moderno
- ✅ Los filtros de propiedades son completos y funcionales
- ✅ El lazy loading del mapa con IntersectionObserver es excelente
- ✅ La galería tipo Airbnb en el detalle se ve muy bien
- ✅ Los carruseles con swipe móvil están bien implementados
- ✅ CORS restringido a dominio propio (buena práctica)
- ✅ Sanitización de inputs en PHP (nonce, sanitize_text_field, etc.)
- ✅ Fallback ES/EN para meta keys es una solución inteligente

**Lo que necesita atención urgente:**
- 🔴 El formulario de contacto no funciona (pierdes clientes)
- 🔴 WhatsApp apunta a números diferentes según la página
- 🔴 Bootstrap cargado 2 veces en index.html (performance)
- 🔴 HTML inválido por `<head>` duplicado en detalle de propiedad
- 🔴 Schema.org inválido (no genera rich snippets)

**Lo que más impacto positivo tendría:**
1. Arreglar el formulario de contacto = capturar leads reales
2. Extraer CSS/JS compartido = mantenimiento 3x más fácil
3. Cache de API + optimización de imágenes = sitio 2x más rápido
4. Schema.org correcto + sitemap = mejor posicionamiento en Google
