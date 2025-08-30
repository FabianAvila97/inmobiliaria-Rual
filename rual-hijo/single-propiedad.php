<?php
/* Plantilla: single-propiedad.php (detalle de Propiedad) */
get_header('propiedad');
if(!have_posts()) { echo '<main class="container py-5"><p>Propiedad no encontrada.</p></main>'; get_footer('propiedad'); exit; }

the_post();
$post_id = get_the_ID();
$title = get_the_title();

// Campos ACF/meta con fallback de claves en ES/EN
function rual_field($keys, $post_id){
  foreach((array)$keys as $k){
    if(function_exists('get_field')){ $v = get_field($k,$post_id); if($v!==null && $v!=='') return $v; }
    $m = get_post_meta($post_id,$k,true); if($m!=='' && $m!==null) return $m;
  }
  return '';
}
$price = rual_field(array('price','precio'), $post_id);
$location = rual_field(array('location','ubicacion','ubicación'), $post_id);
$status = rual_field(array('status','estatus'), $post_id);
$rec = (int) rual_field(array('recamaras'), $post_id);
$ban = (int) rual_field(array('baños','banos'), $post_id);
$est = (int) rual_field(array('estacionamientos'), $post_id);
$mc = rual_field(array('metros-construccion','metros_construccion'), $post_id);
$mt = rual_field(array('metros-terreno','metros_terreno'), $post_id);
$tipo = rual_field(array('tipo','type'), $post_id);
$desc = rual_field(array('description','descripcion','descripción'), $post_id);

// Galería
if(function_exists('rual_get_gallery_urls')){
  $gallery = rual_get_gallery_urls($post_id);
} else {
  $gallery = array();
  $attachments = get_attached_media('image', $post_id);
  foreach($attachments as $att){ $gallery[] = wp_get_attachment_image_url($att->ID,'full'); }
}
$thumb = get_post_thumbnail_id($post_id);
$thumbUrl = $thumb ? wp_get_attachment_image_url($thumb,'full') : '';
if(empty($gallery) && $thumbUrl){ $gallery = array($thumbUrl); }

// Utilidades
function rual_format_price($raw){
  if($raw === '' || $raw === null) return '';
  $n = preg_replace('/[^0-9.]/','',$raw);
  if($n==='') return esc_html($raw);
  $f = number_format((float)$n, 0, '.', ',');
  return $f;
}
$wa = 'https://wa.me/523313089360';

?>
<main class="container py-4">
  <div class="row g-4">
    <div class="col-lg-8">
      <?php if(!empty($gallery)): ?>
      <div id="carouselProp" class="carousel slide mb-3" data-bs-ride="carousel">
        <div class="carousel-inner">
          <?php foreach($gallery as $i => $img): if(!$img) continue; ?>
            <div class="carousel-item <?php if($i===0) echo 'active'; ?>">
              <img src="<?php echo esc_url($img); ?>" class="d-block w-100" style="height:70vh;object-fit:cover;" alt="<?php echo esc_attr($title.' - '.($i+1)); ?>">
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
      <?php else: ?>
        <h1 class="fw-bold text-azul-rey"><?php echo esc_html($title); ?></h1>
      <?php endif; ?>

      <section class="mb-4">
        <h2 class="fs-5 fw-semibold text-azul-rey">Descripción</h2>
        <div>
          <?php
            if($desc){
              echo wp_kses_post( wpautop($desc) );
            } else {
              echo apply_filters('the_content', get_the_content());
            }
          ?>
        </div>
      </section>
    </div>

    <aside class="col-lg-4">
      <div class="card p-3 card-bg-light border border-primary">
        <h1 class="fw-bold text-azul-rey fs-4 mb-2"><?php echo esc_html($title); ?></h1>
        <?php if($price): ?>
          <p class="text-warning fw-semibold fs-4 mb-2"><i class="bi bi-currency-dollar me-1"></i><?php echo esc_html(rual_format_price($price)); ?></p>
        <?php endif; ?>

        <div class="text-secondary small mb-2">
          <?php if($rec): ?><span class="me-2"><i class="bi bi-house me-1"></i><?php echo (int)$rec; ?> rec</span><?php endif; ?>
          <?php if($ban): ?><span class="me-2"><i class="bi bi-droplet me-1"></i><?php echo (int)$ban; ?> baños</span><?php endif; ?>
          <?php if($est): ?><span class="me-2"><i class="bi bi-car-front me-1"></i><?php echo (int)$est; ?> estac.</span><?php endif; ?>
        </div>
        <div class="text-secondary small mb-3">
          <?php if($mc): ?><span class="me-2"><i class="bi bi-bricks me-1"></i><?php echo esc_html($mc); ?> m² const.</span><?php endif; ?>
          <?php if($mt): ?><span class="me-2"><i class="bi bi-bounding-box me-1"></i><?php echo esc_html($mt); ?> m² terr.</span><?php endif; ?>
        </div>

        <?php if($location): ?>
          <div class="mb-3">
            <div class="ratio ratio-16x9 border border-primary rounded" style="overflow:hidden;">
              <iframe
                src="https://www.google.com/maps?q=<?php echo urlencode($location); ?>&output=embed"
                style="border:0;"
                loading="lazy"
                referrerpolicy="no-referrer-when-downgrade"
                allowfullscreen
                aria-label="Mapa de ubicación"></iframe>
            </div>
            <p class="text-secondary small mt-1 mb-0"><i class="bi bi-geo-alt me-1"></i><?php echo esc_html($location); ?></p>
          </div>
        <?php endif; ?>

        <?php if($status): ?><p class="mb-2"><strong>Estatus:</strong> <?php echo esc_html($status); ?></p><?php endif; ?>

        <div class="d-grid gap-2">
          <a href="<?php echo esc_url($wa); ?>" target="_blank" rel="noopener" class="btn btn-warning text-primary fw-bold"><i class="bi bi-whatsapp me-1"></i>WhatsApp</a>
          <a href="/propiedades" class="btn btn-outline-azul-rey">Volver a propiedades</a>
        </div>
      </div>
    </aside>
  </div>
</main>

<?php
$ld = array(
  "@context" => "https://schema.org",
  "@type" => "Offer",
  "name" => $title,
  "image" => !empty($gallery) ? $gallery : ($thumbUrl ? array($thumbUrl) : array()),
  "offers" => array("@type"=>"Offer", "price"=> $price ? preg_replace('/[^0-9.]/','',$price) : "")
);
?>
<script type="application/ld+json"><?php echo wp_json_encode($ld); ?></script>

<?php get_footer('propiedad'); ?>
