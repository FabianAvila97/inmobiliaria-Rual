<?php
/* Plantilla de ejemplo: single-propiedad.php
   Colócala en wp-content/themes/tu-tema-hijo/single-propiedad.php
   Requiere que el theme cargue Bootstrap o añadir los includes en header/footer del tema.
*/
get_header();
if(!have_posts()) { echo '<main class="container py-5"><p>Propiedad no encontrada.</p></main>'; get_footer(); exit; }
the_post();
$post_id = get_the_ID();
$title = get_the_title();
$price = (function_exists('get_field')) ? get_field('price',$post_id) : get_post_meta($post_id,'price',true);
$location = (function_exists('get_field')) ? get_field('location',$post_id) : get_post_meta($post_id,'location',true);
$status = (function_exists('get_field')) ? get_field('status',$post_id) : get_post_meta($post_id,'status',true);
$contact = (function_exists('get_field')) ? get_field('contact_whatsapp',$post_id) : get_post_meta($post_id,'contact_whatsapp',true);

if(function_exists('rual_get_gallery_urls')){
  $gallery = rual_get_gallery_urls($post_id);
} else {
  $gallery = array();
  $attachments = get_attached_media('image', $post_id);
  foreach($attachments as $att) $gallery[] = wp_get_attachment_image_url($att->ID,'full');
}
?>
<main class="container py-4">
  <div class="row g-4">
    <div class="col-lg-8">
      <h1 class="fw-bold text-azul-rey"><?php echo esc_html($title); ?></h1>
      <?php if($price): ?><p class="fs-4 text-warning fw-semibold"><?php echo esc_html($price); ?></p><?php endif; ?>
      <?php if($location): ?><p class="text-secondary"><?php echo esc_html($location); ?></p><?php endif; ?>

      <?php if(!empty($gallery)): ?>
        <div id="carouselProp" class="carousel slide mb-3" data-bs-ride="carousel">
          <div class="carousel-inner">
            <?php foreach($gallery as $i => $img): ?>
              <div class="carousel-item <?php if($i===0) echo 'active'; ?>">
                <img src="<?php echo esc_url($img); ?>" class="d-block w-100" style="height:60vh;object-fit:cover;" alt="<?php echo esc_attr($title.' - '.($i+1)); ?>">
              </div>
            <?php endforeach; ?>
          </div>
          <button class="carousel-control-prev" type="button" data-bs-target="#carouselProp" data-bs-slide="prev">
            <span class="carousel-control-prev-icon" aria-hidden="true"></span>
            <span class="visually-hidden">Anterior</span>
          </button>
          <button class="carousel-control-next" type="button" data-bs-target="#carouselProp" data-bs-slide="next">
            <span class="carousel-control-next-icon" aria-hidden="true"></span>
            <span class="visually-hidden">Siguiente</span>
          </button>
        </div>
      <?php endif; ?>

      <section class="mb-4">
        <h2 class="fs-5 fw-semibold text-azul-rey">Descripción</h2>
        <div><?php the_content(); ?></div>
      </section>
    </div>

    <aside class="col-lg-4">
      <div class="card p-3 card-bg-light">
        <?php if($contact): ?>
          <a href="<?php echo esc_url($contact); ?>" class="btn btn-warning w-100 mb-2" target="_blank" rel="noopener">Contactar por WhatsApp</a>
        <?php endif; ?>
        <?php if($price): ?><p class="mb-1"><strong>Precio:</strong> <?php echo esc_html($price); ?></p><?php endif; ?>
        <?php if($status): ?><p class="mb-1"><strong>Estatus:</strong> <?php echo esc_html($status); ?></p><?php endif; ?>
        <a href="/propiedades" class="btn btn-outline-azul-rey w-100 mt-2">Volver a propiedades</a>
      </div>
    </aside>
  </div>
</main>

<?php
$ld = array(
  "@context" => "https://schema.org",
  "@type" => "OfferCatalog",
  "name" => $title,
  "itemListElement" => array(
    array(
      "@type" => "Product",
      "name" => $title,
      "image" => $gallery,
      "offers" => array("@type"=>"Offer", "price"=> $price ? preg_replace('/[^0-9.]/','',$price) : "")
    )
  )
);
?>
<script type="application/ld+json"><?php echo wp_json_encode($ld); ?></script>

<?php get_footer(); ?>
