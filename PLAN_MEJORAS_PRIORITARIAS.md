# 🚀 Plan de Mejoras Prioritarias — RuAl Inmobiliaria

**Fecha:** 17 de febrero de 2026  
**Estado:** Listo para implementar

---

## 1. 📱 Unificar Número de WhatsApp

### Problema
Hay dos números diferentes en el código:
- Frontend estático: `523333888019`
- Backend PHP (header-propiedad.php): `523313089360`
- api-config.js define `RUAL_WA = '523313089360'` pero NO se usa en el front

### Decisión requerida
**¿Cuál es el número correcto?** Por favor confirma cuál quieres usar en todo el sitio:
- [ ] `523333888019` 
- [ ] `523313089360`
- [ ] Otro: ______________

### Archivos a modificar (una vez confirmado el número)
1. `index.html` - 3 ocurrencias
2. `propiedades.html` - 2 ocurrencias
3. `contacto.html` - 3 ocurrencias
4. `rual-hijo/header-propiedad.php` - 1 ocurrencia
5. `rual-hijo/single-propiedad.php` - 1 ocurrencia
6. `assets/js/api-config.js` - Actualizar `window.RUAL_WA`

### Estrategia
Usar `window.RUAL_WA` desde `api-config.js` en lugar de números hardcodeados.

**Tiempo estimado:** 30-45 minutos

---

## 2. 🎨 Corregir Carga de Bootstrap en index.html

### Problema
```html
<head>
  <script src=".../bootstrap.bundle.min.js"></script>  ← Línea 4 del head, BLOQUEA render
  ...
  <!-- 300 líneas después -->
  <script src=".../bootstrap.bundle.min.js"></script>  ← Línea ~598, al final del body
</head>
```
Bootstrap se carga **2 veces** y la primera vez **bloquea el renderizado** del CSS.

### Solución
1. Eliminar el `<script>` de Bootstrap del `<head>` (línea ~4)
2. Mantener SOLO el del final del `<body>` con `defer` o sin él (ya está al final)

### Archivo a modificar
- `index.html` línea 4

**Tiempo estimado:** 5 minutos

---

## 3. 🖼️ Optimizar Imágenes (PRIORIDAD ALTA)

### Problema actual
- Imágenes en formato JPEG/PNG pesado
- Sin `srcset` para responsive
- Sin WebP/AVIF
- Imagen hero tiene `loading="lazy"` cuando debería ser `eager` (es LCP)
- Galería de propiedades carga todas las imágenes completas sin optimización

### Plan de implementación

#### Fase 1: Optimizar imágenes existentes (Inmediato)
1. **Comprimir imágenes actuales** en `/assets/`
   - `pexels-heyho-8134848.jpg` (hero) → Reducir calidad a 80-85%, convertir a WebP
   - `architecture-2287327_1920.jpg`
   - `ai-generated-8583991_1920.jpg`
   - Otras imágenes de fondo/decorativas

2. **Generar versiones WebP**
   ```bash
   # Herramientas recomendadas:
   - Squoosh (https://squoosh.app/) - Online, gratuito
   - ImageMagick: convert imagen.jpg -quality 85 imagen.webp
   - Photoshop Export As → WebP
   ```

3. **Crear versiones responsive** para el hero (3 tamaños)
   - Mobile: 800px de ancho
   - Tablet: 1200px de ancho  
   - Desktop: 1920px de ancho

#### Fase 2: Actualizar HTML (después de tener las imágenes)

**index.html - Hero (línea ~334):**
```html
<!-- ANTES -->
<img src="./assets/pexels-heyho-8134848.jpg" alt="Hero" loading="lazy" width="1920" height="1080">

<!-- DESPUÉS -->
<picture>
  <source 
    srcset="./assets/hero-800.webp 800w,
            ./assets/hero-1200.webp 1200w,
            ./assets/hero-1920.webp 1920w"
    type="image/webp"
    sizes="100vw">
  <source 
    srcset="./assets/hero-800.jpg 800w,
            ./assets/hero-1200.jpg 1200w,
            ./assets/hero-1920.jpg 1920w"
    type="image/jpeg"
    sizes="100vw">
  <img 
    src="./assets/pexels-heyho-8134848.jpg" 
    alt="Encuentra tu próximo hogar en Jalisco" 
    loading="eager"
    fetchpriority="high"
    width="1920" 
    height="1080">
</picture>
```

**Logo (todos los archivos):**
```html
<!-- ANTES -->
<img src="/assets/Rual2.png" alt="RuAl Inmobiliaria" class="logo" height="48" width="160" loading="eager">

<!-- DESPUÉS -->
<img src="/assets/Rual2.webp" alt="RuAl Inmobiliaria" class="logo" height="48" width="160" loading="eager" decoding="async">
```

#### Fase 3: Lazy loading inteligente para galería de propiedades

**En las funciones `buildCarousel()` de index.html y propiedades.html:**
```javascript
// ANTES
<img src="${normalize(u)}" alt="${esc(title)}" loading="lazy">

// DESPUÉS
<img 
  src="${normalize(u)}" 
  alt="${esc(title)}" 
  loading="lazy"
  decoding="async"
  width="400"
  height="300">
```

#### Fase 4: Preload para recursos críticos

**Agregar al `<head>` de index.html:**
```html
<link rel="preload" as="image" href="./assets/hero-1920.webp" type="image/webp" fetchpriority="high">
<link rel="preload" as="image" href="./assets/Rual2.webp" type="image/webp">
```

### Checklist de imágenes a optimizar

**Assets estáticos:**
- [ ] `/assets/Rual2.png` → WebP (logo)
- [ ] `/assets/Rual.ico` → OK (favicon)
- [ ] `/assets/pexels-heyho-8134848.jpg` → WebP + responsive
- [ ] `/assets/architecture-2287327_1920.jpg` → WebP + responsive
- [ ] `/assets/ai-generated-8583991_1920.jpg` → WebP
- [ ] `/assets/contrato.jpg` → WebP
- [ ] `/assets/llaves.jpg` → WebP
- [ ] `/assets/salman-saqib-z6UAWpQAhXs-unsplash.jpg` → WebP

**Imágenes de propiedades (WordPress):**
- Configurar plugin de optimización automática en WP
- Opciones recomendadas:
  - **Imagify** (freemium, bueno para WebP)
  - **ShortPixel** (freemium, optimización agresiva)
  - **EWWW Image Optimizer** (gratuito, básico)

### Archivos a modificar
- `index.html` (hero + logos)
- `propiedades.html` (logos)
- `contacto.html` (logos)
- `rual-hijo/header-propiedad.php` (logos)
- Crear nuevos archivos de imagen optimizados en `/assets/`

**Tiempo estimado:** 
- Optimización de imágenes: 2-3 horas
- Actualización de HTML: 1-2 horas
- **Total: 3-5 horas**

---

## 4. 🗺️ Crear sitemap.xml y robots.txt

### sitemap.xml

**Crear archivo:** `/sitemap.xml`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  
  <!-- Página principal -->
  <url>
    <loc>https://inmobiliariarual.com/</loc>
    <lastmod>2026-02-17</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
  
  <!-- Catálogo de propiedades -->
  <url>
    <loc>https://inmobiliariarual.com/propiedades/</loc>
    <lastmod>2026-02-17</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
  </url>
  
  <!-- Página de contacto -->
  <url>
    <loc>https://inmobiliariarual.com/contacto/</loc>
    <lastmod>2026-02-17</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
  
  <!-- Propiedades individuales - WordPress genera esto automáticamente -->
  <!-- Para incluir propiedades del WP, usa un plugin como Yoast SEO o genera dinámicamente -->
  
</urlset>
```

**Nota:** Para incluir URLs dinámicas de propiedades, tienes 2 opciones:

**Opción A - Sitemap estático (más simple):**
Solo incluir las 3 páginas principales y dejar que Google descubra las propiedades desde el catálogo.

**Opción B - Sitemap dinámico (recomendado):**
Crear un endpoint PHP en WordPress que genere el sitemap completo:

**Crear archivo:** `rual-hijo/sitemap-propiedades.php`
```php
<?php
header('Content-Type: application/xml; charset=utf-8');
echo '<?xml version="1.0" encoding="UTF-8"?>';
?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <!-- Páginas estáticas -->
  <url>
    <loc>https://inmobiliariarual.com/</loc>
    <lastmod><?php echo date('Y-m-d'); ?></lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://inmobiliariarual.com/propiedades/</loc>
    <lastmod><?php echo date('Y-m-d'); ?></lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
  </url>
  <url>
    <loc>https://inmobiliariarual.com/contacto/</loc>
    <lastmod><?php echo date('Y-m-d'); ?></lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
  
  <?php
  // Propiedades dinámicas desde WordPress
  require_once(__DIR__ . '/../../../wp-load.php');
  
  $args = array(
    'post_type' => 'propiedad',
    'post_status' => 'publish',
    'posts_per_page' => -1,
    'orderby' => 'modified',
    'order' => 'DESC'
  );
  
  $propiedades = get_posts($args);
  
  foreach($propiedades as $prop):
    $slug = $prop->post_name;
    $modified = get_post_modified_time('Y-m-d', false, $prop->ID);
  ?>
  <url>
    <loc>https://inmobiliariarual.com/wp/propiedades/<?php echo esc_html($slug); ?>/</loc>
    <lastmod><?php echo $modified; ?></lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.7</priority>
  </url>
  <?php endforeach; ?>
</urlset>
```

Luego en tu servidor, crear un rewrite o symlink para que `https://inmobiliariarual.com/sitemap.xml` apunte a este archivo PHP.

### robots.txt

**Crear archivo:** `/robots.txt`

```
# RuAl Inmobiliaria - Robots.txt
User-agent: *
Allow: /
Allow: /propiedades/
Allow: /contacto/
Allow: /assets/

# Bloquear acceso al backend WordPress (solo accesible vía API)
Disallow: /wp/wp-admin/
Disallow: /wp/wp-includes/
Disallow: /wp/wp-content/plugins/
Disallow: /wp/wp-content/themes/
Allow: /wp/wp-content/uploads/

# Bloquear archivos innecesarios
Disallow: *.php$
Disallow: /cgi-bin/
Disallow: /*.json$

# Sitemap
Sitemap: https://inmobiliariarual.com/sitemap.xml

# Rastreadores específicos
User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

# Bloquear bots malos
User-agent: AhrefsBot
Disallow: /

User-agent: SemrushBot
Disallow: /

User-agent: MJ12bot
Disallow: /

User-agent: DotBot
Disallow: /
```

### Validación
Después de subir los archivos:
1. Verificar en: `https://inmobiliariarual.com/robots.txt`
2. Verificar en: `https://inmobiliariarual.com/sitemap.xml`
3. Subir sitemap a Google Search Console
4. Subir sitemap a Bing Webmaster Tools

**Tiempo estimado:** 1-2 horas

---

## 5. 🗺️ Cambiar Refresco del Mapa de 5min a 1 hora

### Problema
```javascript
setInterval(window.RualMap.refreshMapMarkers, 5 * 60 * 1000); // 5 minutos
```
Las propiedades no cambian cada 5 minutos. Esto genera requests innecesarios al API de WordPress.

### Solución

**Archivo:** `propiedades.html` (línea ~445 aprox)

**Buscar:**
```javascript
setInterval(window.RualMap.refreshMapMarkers, 5 * 60 * 1000); // 5 minutes for testing
```

**Reemplazar por:**
```javascript
setInterval(window.RualMap.refreshMapMarkers, 60 * 60 * 1000); // 1 hora (3600000 ms)
```

**Alternativa recomendada:** Refrescar solo cuando el usuario regresa a la pestaña después de un tiempo

```javascript
// Refrescar solo si la página ha estado inactiva por más de 30 minutos
let lastRefresh = Date.now();
document.addEventListener('visibilitychange', function() {
  if (!document.hidden) {
    const timeSinceRefresh = Date.now() - lastRefresh;
    // 30 minutos = 1800000 ms
    if (timeSinceRefresh > 1800000) {
      window.RualMap.refreshMapMarkers();
      lastRefresh = Date.now();
    }
  }
});
```

**Tiempo estimado:** 10 minutos

---

## 📊 Resumen de Esfuerzo

| Tarea | Prioridad | Tiempo | Impacto |
|-------|-----------|--------|---------|
| WhatsApp unificado | Media | 45min | Alto (consistencia) |
| Bootstrap duplicado | Alta | 5min | Alto (performance) |
| Imágenes optimizadas | **MUY ALTA** | 3-5h | **Muy Alto (UX + SEO)** |
| sitemap.xml + robots.txt | Media | 1-2h | Alto (SEO) |
| Refresco del mapa | Baja | 10min | Bajo (servidor) |
| **TOTAL** | | **5-8h** | |

---

## 🎯 Orden Recomendado de Implementación

### Día 1 (2-3 horas)
1. ✅ Corregir Bootstrap duplicado (5 min)
2. ✅ Cambiar refresco del mapa (10 min)
3. ✅ Decidir número de WhatsApp correcto
4. ✅ Unificar WhatsApp (45 min)
5. ✅ Crear robots.txt y sitemap.xml básico (1-2h)

### Día 2-3 (3-5 horas)
6. ✅ Optimizar todas las imágenes de /assets/
   - Comprimir y convertir a WebP
   - Crear versiones responsive del hero
7. ✅ Actualizar HTML para usar imágenes optimizadas
8. ✅ Agregar preload de recursos críticos
9. ✅ Instalar plugin de optimización en WordPress

### Testing
- Verificar tiempos de carga con Lighthouse
- Probar en móvil real
- Verificar que todos los links de WhatsApp funcionen
- Validar sitemap.xml en Google Search Console

---

## 📝 Notas Importantes

**Para imágenes:**
- Mantén los archivos originales como backup
- Nombra las versiones optimizadas claramente (ej: `hero-1920.webp`, `hero-1200.webp`)
- WebP tiene soporte del 96% de navegadores (IE11 es el único sin soporte, pero es irrelevante en 2026)

**Para sitemap:**
- Actualizar manualmente la fecha `<lastmod>` cada vez que cambies contenido
- O mejor: usar la versión dinámica PHP que se actualiza automáticamente

**Para WhatsApp:**
- Verifica que el número incluya código de país (52 para México)
- Formato recomendado: `52` + 10 dígitos sin espacios = `523313089360`
