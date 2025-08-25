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

## Estado actual del repositorio (acciones realizadas)

Hecho por el asistente (archivos añadidos al repo):

- `wp-snippets/register-propiedad.php` — snippet PHP que registra el CPT `propiedad`, expone campos y la galería vía REST.
- `wp-snippets/single-propiedad.php` — plantilla de ejemplo para `single-propiedad.php` en un tema hijo.
- `propiedades/property-casa2.html` — plantilla HTML estática de ejemplo creada para pruebas locales.
- `README-WP.md` — resumen rápido y acciones prácticas que debes realizar en WP.

Estas piezas permiten probar localmente y en staging cómo se verá una página detalle y cómo exponer datos desde WP.

## Pasos que ya realicé (resumen)

1. Creé la plantilla estática de detalle `propiedades/property-casa2.html` y la lógica JS para cargar galerías desde `../galeria-<slug>/` o desde un bloque JSON.
2. Añadí snippets PHP en `wp-snippets/`:
   - `register-propiedad.php` para registrar CPT y exponer campos y galería via REST.
   - `single-propiedad.php` como plantilla de ejemplo para el theme hijo.
3. Actualicé `index.html` para que los enlaces y `data-detail` apunten a `propiedades/property-casaX.html`.

## Tareas que faltan (qué debes hacer en WordPress)

1. Preparar hosting y WordPress (si no está hecho).
2. Crear/activar tema hijo y copiar los snippets al tema hijo:
   - Copiar `wp-snippets/register-propiedad.php` dentro de `functions.php` o `require_once`.
   - Copiar `wp-snippets/single-propiedad.php` al directorio del tema hijo.
3. Instalar plugins: ACF y (opcional) ACF to REST API, Yoast/RankMath, optimizadores de imagen, backups, cache.
4. Crear grupo de campos ACF para el CPT `propiedad` (price, location, specs, gallery, status, contact_whatsapp).
5. Crear varias propiedades de prueba en WP para validar rutas y REST.
6. (Opcional) Configurar webhook para rebuild del frontend si usas SSG/Netlify.

## Próximos pasos que puedo ejecutar por ti

Si me das acceso al admin de WordPress (usuario administrador temporal) o acceso al hosting/FTP, puedo:

- Instalar y configurar ACF y plugins recomendados.
- Copiar los snippets al tema hijo y crear `single-propiedad.php` automáticamente.
- Crear 3-5 propiedades de prueba (con galerías) para validar la integración.
- Configurar un webhook para Netlify/Vercel y un script de despliegue simple.

Seguridad: crea un usuario administrador temporal con credenciales seguras y lo borro cuando termine. Nunca compartas credenciales aquí sin canal seguro.
