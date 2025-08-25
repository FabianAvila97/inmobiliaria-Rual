Rual Inmobiliaria — Instrucciones rápidas para integrar con WordPress

Resumen
Esta guía describe qué archivos generé en el repo y los pasos prácticos para conectar tu frontend con WordPress como backend (CPT "propiedad"). Está pensada para copiar/pegar en el admin o en los archivos del tema hijo.

Archivos agregados al repo
- wp-snippets/register-propiedad.php  — registra el CPT `propiedad` y expone `gallery`, `featured_image_url` y campos personalizados a la REST API.
- wp-snippets/single-propiedad.php   — plantilla de ejemplo para un theme hijo (renderiza galería, precio, descripción y JSON-LD).
- propiedades/property-casa2.html    — plantilla HTML de detalle de propiedad (estática) para pruebas locales.
- WORDPRESS_SETUP.md                 — guía paso a paso (estatus actualizado) — archivo principal de referencia.

Qué debes hacer en WordPress (pasos inmediatos)
1. Crear un tema hijo: si no lo tienes, crea uno para no modificar el tema padre.
2. Copiar snippets:
   - Copia `wp-snippets/register-propiedad.php` dentro de `functions.php` del tema hijo, o `require_once` desde él.
   - Copia `wp-snippets/single-propiedad.php` al directorio del tema hijo como `single-propiedad.php`.
3. Instalar plugins recomendados desde el admin: Advanced Custom Fields (ACF), ACF to REST API (opcional), Yoast/Rank Math, Smush/ShortPixel, UpdraftPlus.
4. Crear grupo de campos ACF asignado al post type `propiedad` (campos: price, location, specs, gallery, status, contact_whatsapp).
5. Crear una propiedad de prueba en WP y verificar:
   - URL pública: https://tu-dominio/propiedades/{slug}
   - REST: https://tu-dominio/wp-json/wp/v2/propiedad (debería incluir `gallery` y `featured_image_url`)

Notas rápidas para desarrollo local
- Si pruebas localmente con un frontend separado (ej. `index.html`) usa ngrok o expón el WP de prueba para que el frontend pueda consultar la REST API.
- Para SSG + deploy automático (Netlify/Vercel) configura un webhook en WordPress (plugin Webhooks o mediante código) que dispare un rebuild cuando publiques/actualices propiedades.

Si quieres que implemente los pasos en WP por ti
Puedo generar instrucciones exactas para copiar/pegar, o crear el tema hijo de ejemplo (archivos listos), o preparar el webhook + script de despliegue para Netlify/Vercel.

Contacto
Si quieres que haga la instalación/puesta en marcha (creación de CPT en WP, plantillas, ACF fields y pruebas), dime acceso FTP/hosting o acceso al admin de WordPress (recomendado: crear usuario de administrador temporal) y procedo con los pasos.
