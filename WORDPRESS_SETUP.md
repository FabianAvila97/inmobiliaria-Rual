Guía práctica: cómo usar WordPress como backend para las páginas de detalle de propiedades

Objetivo
- Configurar WordPress para gestionar propiedades (crear/editar/eliminar) y exponerlas a tu frontend (estático o SPA) en la ruta /propiedades/{slug}.

Resumen rápido (pasos clave)
1. Conseguir hosting + dominio + SSL.
2. Instalar WordPress (hosting con instalador o manualmente).
3. Crear un Custom Post Type (CPT) "propiedad" y campos personalizados (galería, precio, ubicación, etc.) con ACF o código.
4. Implementar plantilla single-propiedad.php en tu tema para render HTML (si el frontend lo sirve WP) o exponer los datos vía REST/GraphQL para un frontend separado.
5. Probar: crear varias propiedades en WP y visitar /propiedades/{slug} o consumir la REST API.

Detalle paso a paso

A) Preparación del hosting
- Recomendado: proveedor que soporte WordPress (SiteGround, Bluehost, Cloudways, DigitalOcean + managed WP o similar).
- Asegúrate de tener: PHP >= 8.0, MySQL/MariaDB, espacio suficiente y SSL (Let's Encrypt).
- Alternativa local para pruebas: LocalWP, XAMPP, MAMP o Docker.

B) Instalación de WordPress
1. Si tu hosting ofrece "One click install" úsalo.
2. Si instalas manual:
   - Sube los archivos de WordPress, crea base de datos y usuario, edita wp-config.php, ejecuta el instalador en el navegador.
3. Accede al admin: https://tudominio.com/wp-admin

C) Plugins recomendados (instala desde Plugins → Añadir nuevo)
- Advanced Custom Fields (ACF) — para campos personalizados (galería, precio, etc.).
- Custom Post Type UI (opcional) — crea CPT sin código.
- Yoast SEO o Rank Math — SEO.
- WPForms o Contact Form 7 — formularios.
- Smush / ShortPixel — optimización de imágenes.
- Really Simple SSL — si tienes problemas con HTTPS.
- UpdraftPlus — backups.
- WP Super Cache o WP Rocket — caching.
- WPGraphQL (opcional) — si quieres GraphQL en vez de REST.

D) Crear el Custom Post Type "propiedad"
Opción A (sin código): usar Custom Post Type UI para crear un CPT con slug "propiedad" y archive en /propiedades/.
Opción B (con código): añadir al functions.php del tema hijo (recomendado crear tema hijo):

<?php
add_action('init', function(){
  $labels = array('name' => 'Propiedades', 'singular_name' => 'Propiedad');
  $args = array(
    'labels' => $labels,
    'public' => true,
    'has_archive' => true,
    'rewrite' => array('slug' => 'propiedades'),
    'supports' => array('title','editor','thumbnail','excerpt'),
    'show_in_rest' => true,
  );
  register_post_type('propiedad', $args);
});
?>

- Después de añadir el CPT, ve a Ajustes → Enlaces permanentes y dale guardar para forzar flush.

E) Campos personalizados (ACF)
Campos mínimos sugeridos para el CPT "propiedad":
- price (texto)
- location (texto)
- specs (texto o repeatable)
- gallery (Galería de ACF) o un campo repetible con URLs
- status (select: venta/renta)
- contact_whatsapp (URL)
- featured_image (usando la imagen destacada del Post)

Crea un grupo de campos y asígnalo al post type "propiedad".

F) Plantilla de tema (si WordPress sirve la página)
- Crea en tu tema hijo: single-propiedad.php
- Ejemplo mínimo (usa Bootstrap para estilo):

<?php get_header(); ?>
<main class="container py-4">
  <?php if(have_posts()) while(have_posts()): the_post(); ?>
    <h1><?php the_title(); ?></h1>
    <p class="text-warning"><?php the_field('price'); ?></p>
    <p><?php the_field('location'); ?></p>
    <?php $gallery = get_field('gallery'); if($gallery){ ?>
      <div id="carouselProp" class="carousel slide">
        <div class="carousel-inner">
          <?php foreach($gallery as $i=>$img){ ?>
            <div class="carousel-item <?php if($i==0) echo 'active'; ?>">
              <img src="<?php echo esc_url($img['url']); ?>" class="d-block w-100" alt="">
            </div>
          <?php } ?>
        </div>
        <button class="carousel-control-prev" data-bs-target="#carouselProp" data-bs-slide="prev"></button>
        <button class="carousel-control-next" data-bs-target="#carouselProp" data-bs-slide="next"></button>
      </div>
    <?php } ?>
    <div><?php the_content(); ?></div>
  <?php endwhile; ?>
</main>
<?php get_footer(); ?>

Notas:
- La plantilla debe incluir marcado estructurado (JSON-LD) para SEO (schema: Offer/Product/House) — puedes agregarlo en el head con datos de ACF.
- Asegúrate que la URL final quede como https://tudominio.com/propiedades/{post-slug}

G) Exponer datos para frontend separado (Headless)
- WordPress REST: el CPT con 'show_in_rest'=>true estará disponible en:
  /wp-json/wp/v2/propiedad
- Ejemplo: https://tudominio.com/wp-json/wp/v2/propiedad?per_page=10
- Si quieres campos ACF dentro del REST, instala el plugin "ACF to REST API" o registra campos manualmente.
- Alternativa: usar WPGraphQL para consultas con GraphQL.

H) Workflow sugerido para frontend (integración y pruebas)
1. Crear una propiedad en WP (menú Propiedades → Añadir nueva). Rellenar título, galería ACF, precio, ubicacion, publicar.
2. Visitar la URL pública /propiedades/{slug} — si usas plantilla en WP, confirmas que muestra correctamente.
3. Si tu frontend consume la REST API:
   - Crea una llamada fetch a /wp-json/wp/v2/propiedad?slug={slug} y muestra datos en la plantilla frontend.
   - Para la galería, obtén las URLs de los attachments en la respuesta REST (usa ACF to REST API para incluir la galería).
4. Para pruebas locales con frontend separado, usa ngrok o configura hosts y apunta el front a la URL de pruebas.

I) Escalabilidad — cuántas propiedades y costes
- WordPress puede manejar miles de posts; el límite real depende del hosting y optimización.
- Costes:
  - Hosting compartido económico: desde $3-15 USD/mes (funciona para ~ pocos cientos de visitas/día y < 1000 posts si está optimizado).
  - VPS/Managed WP: más caro pero escala mejor ($20+/mes).
  - Si usas SSG + CDN (Netlify/Vercel + Cloudflare) el coste aumenta por builds y tráfico, pero la entrega es ultra rápida.
- Recomendación: empezar con hosting WordPress gestionado o Cloud VPS y escalar según tráfico.

J) Automatización de creación de páginas / URLs
- No necesitas crear manualmente archivos HTML cuando uses WordPress. Cada propiedad (post) tendrá su propia URL generada automáticamente.
- Si deseas que el frontend estático tenga archivos en /propiedades/*, lo normal es usar un SSG y disparar un build cada vez que crees/actualices una propiedad (webhook desde WordPress → Netlify/Vercel).
- Webhook flow:
  1. En WordPress, al publicar/editar un post, enviar un POST a tu servicio de CI/CD.
  2. El servicio reconstruye el sitio y publica nuevas páginas estáticas.

K) Seguridad, backups y performance
- Backups automáticos (UpdraftPlus) y offsite (S3/Dropbox).
- Optimizar imágenes al subir (ShortPixel/Smush) y servir desde CDN.
- Caching en servidor + plugin de cache.
- Hacer pruebas de carga si esperas muchas visitas.

L) Checklist final antes de pasar a producción
- [ ] SSL activo en dominio.
- [ ] Permalinks correctos (Ajustes → Enlaces permanentes).
- [ ] CPT creado y fields configurados con ACF.
- [ ] Template single-propiedad.php probado con datos reales.
- [ ] REST/GraphQL funcionando (si frontend externo).
- [ ] Optimización de imágenes y plugins de cache instalados.
- [ ] Backups automáticos configurados.

M) Si quieres que yo haga esto por ti (archivos / ejemplos)
Puedo:
- Generar un snippet completo para functions.php que registre el CPT y registre REST fields.
- Generar un ejemplo de single-propiedad.php con JSON-LD y galería Bootstrap listo para copiar al tema hijo.
- Configurar ejemplo de webhook y script de despliegue para Netlify/Vercel.

Dime cuál de los ejemplos quieres que genere inmediatamente (CPT code / plantilla PHP / webhook README) y lo creo en el repo.

---

Estado y bitácora (2025-08-26)

Resumen de lo que ya funciona (local)
- Backend (WordPress):
  - Tema hijo “rual-hijo” activo con CPT `propiedad` (slug de archivo: `register-propiedad.php`).
  - Endpoint personalizado REST: `/wp-json/rual/v1/propiedades` con filtros `status`, `featured`, `search`, `per_page`, `page`.
  - Campos expuestos en el payload con mapeo ES/EN: `price` (precio), `location` (ubicacion), `status`, `contact_whatsapp` (whatsapp), `description` (descripcion), `featured` (bool), `featured_image_url`, `gallery`.
  - Filtro de destacadas robusto: `featured=1` devuelve sólo posts con meta `destacada` (o `featured`) marcada en un valor verdadero ("1", "true", "on", "yes", "si", "sí").
  - Normalización de `status` a minúsculas (venta/renta). Galería resuelta desde ACF Gallery, Galería de Gutenberg o adjuntos.
- Frontend (VS Code):
  - `index.html`: carrusel “Propiedades Destacadas” que consume `/rual/v1/propiedades?featured=1&per_page=9&page=1`. Muestra título, precio, ubicación, descripción y botón de WhatsApp.
  - `renta.html` y `venta.html`: grids dinámicos que consumen `/rual/v1/propiedades?status=renta|venta` con búsqueda y paginación. Muestran título, precio, ubicación, descripción y WhatsApp.
  - Estilos Bootstrap 5, branding “azul rey”, botón flotante de WhatsApp.

Validado
- Las tarjetas ya muestran `precio`, `ubicacion`, `whatsapp`, `descripcion` y la imagen destacada, además del título y enlace.
- El filtro de `status` funciona en renta/venta. El filtro de `featured` funciona para la Home.

URLs de prueba (local)
- Destacadas: `http://localhost:8881/wp-json/rual/v1/propiedades?featured=1&per_page=9&page=1`
- Renta: `http://localhost:8881/wp-json/rual/v1/propiedades?status=renta&per_page=9&page=1`
- Venta: `http://localhost:8881/wp-json/rual/v1/propiedades?status=venta&per_page=9&page=1`

Campos ACF en uso (nombres exactos)
- `precio` (texto)
- `ubicacion` (texto)
- `whatsapp` (texto o número con lada, sin espacios para wa.me)
- `descripcion` (texto/textarea)
- `destacada` (True/False)
- `status` (venta/renta)
- Galería: `gallery` (ACF Gallery) — opcional; también funciona con bloque Galería o adjuntos.

Pendiente / próximos pasos
- Migración a hosting (Bluehost u otro):
  - Usar All‑in‑One WP Migration o Duplicator para mover archivos + base de datos desde WordPress Studio al hosting.
  - Alternativa manual: copiar `wp-content`, exportar/importar DB, ajustar `wp-config.php`, guardar Enlaces permanentes.
- Frontend en producción:
  - Cambiar las URLs de la API en HTML/JS de `http://localhost:8881` a `https://tu-dominio-wp`.
  - Opcional: centralizar la base URL de la API en un solo archivo/config para no editar varias páginas.
- CORS:
  - En el tema hijo, añadir cabeceras `Access-Control-Allow-Origin` para permitir el origen del frontend (si front y WP están en dominios distintos).
- ACF JSON (opcional, recomendado):
  - Exportar los Field Groups a `rual-hijo/acf-json/` para auto‑sync de campos entre entornos.
- SEO y performance:
  - Instalar/ajustar SEO (Yoast/RankMath), caché, optimización de imágenes, backups.
- Mejoras opcionales de UI:
  - Skeleton loaders, formateo de precio, facetas por ubicación, thumbnails en single, etc.

Guía rápida de migración (resumen)
1) Respaldar sitio en WP Studio (plugin de migración o manual).
2) Instalar WordPress en el hosting con SSL.
3) Importar sitio (plugin) o copiar `wp-content` + importar DB y ajustar `wp-config.php`.
4) Activar tema hijo `rual-hijo`, instalar ACF y reimportar los Field Groups si hace falta.
5) Guardar Enlaces Permanentes.
6) Actualizar las URLs de la API en el frontend y probar endpoints.
7) Configurar CORS si frontend y backend están en dominios distintos.

Mantenimiento
- La gestión de propiedades sigue siendo por WP‑Admin (crear/editar, marcar `destacada`, capturar `precio`, `ubicacion`, `whatsapp`, `descripcion`, subir imágenes).
- El frontend consumirá automáticamente los cambios vía REST.

Nota
- Si necesitas, puedo añadir un archivo de configuración para la base URL de la API y acf-json al tema hijo para facilitar sincronización en ambientes.
