<?php
/* Plantilla: single-propiedad.php (detalle de Propiedad) - Rediseño tipo Airbnb */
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
$ficha_tecnica = rual_field(array('ficha_tecnica','ficha-tecnica'), $post_id);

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
// Asegurar que la imagen destacada aparezca primero en la galería y sin duplicados (por nombre de archivo)
if (!function_exists('rual_unique_by_basename')) {
  function rual_unique_by_basename($urls){
    $seen = array(); $out = array();
    foreach((array)$urls as $u){
      if(!$u) continue;
      $path = parse_url($u, PHP_URL_PATH);
      $key = $path ? basename($path) : $u;
      if(isset($seen[$key])) continue;
      $seen[$key] = true; $out[] = $u;
    }
    return $out;
  }
}
$gallery = rual_unique_by_basename($gallery);
if($thumbUrl){
  // Inserta destacada al inicio y vuelve a de-duplicar preservando la primera ocurrencia
  array_unshift($gallery, $thumbUrl);
  $gallery = rual_unique_by_basename($gallery);
}
// Fallback si no quedó ninguna imagen
if(empty($gallery) && $thumbUrl){ $gallery = array($thumbUrl); }

// Utilidades
function rual_format_price($raw){
  if($raw === '' || $raw === null) return '';
  $n = preg_replace('/[^0-9.]/','',$raw);
  if($n==='') return esc_html($raw);
  $f = number_format((float)$n, 0, '.', ',');
  return $f;
}
$wa = 'https://wa.me/523333888019';
?>
<head>
  <title><?php echo esc_html($title); ?> | RuAl Inmobiliaria</title>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="<?php echo esc_attr($desc ? wp_strip_all_tags($desc) : 'Propiedad en venta o renta en Jalisco. RuAl Inmobiliaria.'); ?>">
  <link rel="canonical" href="<?php echo esc_url(get_permalink($post_id)); ?>">
  <link rel="icon" type="image/x-icon" href="<?php echo get_stylesheet_directory_uri(); ?>/assets/Rual.ico">
  <!-- Open Graph -->
  <meta property="og:title" content="<?php echo esc_html($title); ?> | RuAl Inmobiliaria">
  <meta property="og:description" content="<?php echo esc_attr($desc ? wp_strip_all_tags($desc) : 'Propiedad en venta o renta en Jalisco. RuAl Inmobiliaria.'); ?>">
  <meta property="og:image" content="<?php echo esc_url($thumbUrl ? $thumbUrl : get_stylesheet_directory_uri().'/assets/Rual2.png'); ?>">
  <meta property="og:type" content="article">
  <meta property="og:url" content="<?php echo esc_url(get_permalink($post_id)); ?>">
  <!-- Twitter Card -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="<?php echo esc_html($title); ?> | RuAl Inmobiliaria">
  <meta name="twitter:description" content="<?php echo esc_attr($desc ? wp_strip_all_tags($desc) : 'Propiedad en venta o renta en Jalisco. RuAl Inmobiliaria.'); ?>">
  <meta name="twitter:image" content="<?php echo esc_url($thumbUrl ? $thumbUrl : get_stylesheet_directory_uri().'/assets/Rual2.png'); ?>">
  <!-- Google tag (gtag.js) -->
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-Q2Y79PW27R"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', 'G-Q2Y79PW27R');
  </script>
</head>
<style>
:root {
  --primary: #1a237e;
  --accent: #ffc107;
  --bg: #fff;
  --soft: #f8fafc;
  --text: #334155;
  --text-light: #64748b;
  --radius: 18px;
  --shadow: 0 2px 12px rgba(26,35,126,0.08);
  --shadow-hover: 0 8px 24px rgba(26,35,126,0.13);
}
body { background: var(--soft); font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }

.property-airbnb-layout {
  display: flex;
  gap: 2.5rem;
  max-width: 1200px;
  margin: 2.5rem auto 2.5rem auto;
  align-items: flex-start;
}
.property-gallery-col {
  flex: 1.1 1 0%;
  min-width: 0;
}
.property-info-col {
  flex: 0 0 420px;
  max-width: 420px;
  background: var(--bg);
  border-radius: var(--radius);
  box-shadow: var(--shadow-hover);
  padding: 2.2rem 2rem 1.5rem 2rem;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  position: sticky;
  top: 2.5rem;
}
@media (max-width: 1024px) {
  .property-airbnb-layout { flex-direction: column; gap: 1.5rem; margin: 1.2rem 0.5rem; }
  .property-info-col { max-width: 100vw; width: 100%; position: static; padding: 1.2rem 0.7rem 1rem 0.7rem; }
}

/* Galería principal y miniaturas */
.property-gallery-main {
  width: 100%;
  aspect-ratio: 4/3;
  border-radius: var(--radius);
  overflow: hidden;
  box-shadow: var(--shadow);
  margin-bottom: 0.7rem;
  position: relative;
  background: #e9e9ef;
  display: flex;
  align-items: center;
  justify-content: center;
}
.property-gallery-main img {
  width: 100%; height: 100%; object-fit: cover; object-position: center;
  transition: opacity 0.3s;
}
.property-gallery-thumbs {
  display: flex; gap: 0.5rem; margin-top: 0.2rem; flex-wrap: wrap;
}
.property-gallery-thumb {
  width: 70px; height: 56px; border-radius: 10px; overflow: hidden; cursor: pointer; border: 2px solid transparent; transition: border 0.2s;
  background: #f3f3f7;
}
.property-gallery-thumb.active, .property-gallery-thumb:hover { border: 2px solid var(--primary); }
.property-gallery-thumb img { width: 100%; height: 100%; object-fit: cover; object-position: center; }
@media (max-width: 700px) {
  .property-gallery-main { aspect-ratio: 16/10; min-height: 180px; }
  .property-gallery-thumb { width: 48px; height: 38px; }
}

/* Badges y ubicación */
.property-badges {
  position: absolute; top: 1.1rem; left: 1.1rem; z-index: 4; display: flex; gap: .5rem; flex-wrap: wrap;
}
.badge-op {
  display: inline-block; font-size: .85rem; font-weight: 600; letter-spacing: .4px; border-radius: 12px;
  padding: .22em .8em; background: rgba(255,255,255,0.92); color: var(--primary); border: 1.2px solid var(--primary);
  box-shadow: 0 2px 8px rgba(26,35,126,0.10); text-transform: uppercase; vertical-align: middle;
  backdrop-filter: blur(2px);
}
.badge-op.renta { color: #fff; background: rgba(255,193,7,0.92); border-color: var(--accent); }
.badge-location {
  display: inline-block; font-size: .85rem; font-weight: 500; border-radius: 12px; padding: .22em .8em;
  background: rgba(255,255,255,0.92); color: var(--primary); border: 1.2px solid rgba(26,35,126,0.13);
  box-shadow: 0 2px 8px rgba(26,35,126,0.10); margin-left: 0;
  max-width: 40vw; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  backdrop-filter: blur(2px);
}
@media (max-width: 700px) {
  .property-badges { top: .7rem; left: .7rem; gap: .3rem; }
  .badge-op, .badge-location { font-size: .75rem; padding: .18em .6em; }
}

.property-title { font-size: 2.1rem; font-weight: 700; color: var(--primary); margin-bottom: .7rem; line-height: 1.18; }
.property-price { font-size: 1.4rem; font-weight: 600; color: var(--accent); margin-bottom: 1.1rem; display: flex; align-items: center; gap: 0.5rem; }
.property-specs { display: flex; flex-wrap: wrap; gap: .7rem; margin-bottom: 1.2rem; }
.spec-item { display: flex; align-items: center; gap: 0.5rem; font-size: 1rem; color: var(--text-light); background: var(--soft); padding: 0.5rem 1.1rem; border-radius: 20px; }
.spec-item i { color: var(--primary); }
.property-actions { display: flex; flex-wrap: wrap; gap: 0.7rem; margin-top: 1.2rem; }
.btn-primary-custom, .btn-outline-custom {
  border-radius: 25px; font-weight: 600; text-decoration: none; display: inline-flex; align-items: center; gap: 0.5rem; transition: all 0.3s;
  font-size: 1.05rem; padding: 0.7rem 1.6rem;
}
.btn-primary-custom { background: var(--accent); color: var(--primary); border: none; }
.btn-primary-custom:hover { background: #ffb300; color: var(--primary); box-shadow: var(--shadow-hover); }
.btn-outline-custom { background: transparent; color: var(--primary); border: 2px solid var(--primary); }
.btn-outline-custom:hover { background: var(--primary); color: white; }

.property-map { margin: 2.5rem auto 1.5rem auto; max-width: 1200px; border-radius: var(--radius); overflow: hidden; box-shadow: var(--shadow); background: var(--bg); }
.property-map iframe { width: 100%; height: 220px; border: none; border-radius: var(--radius); }
.property-map p { margin: 0.5rem 1rem 1rem 1rem; color: var(--text-light); font-size: .98rem; }
.property-description { max-width: 1200px; margin: 2.5rem auto 2.5rem auto; background: var(--bg); border-radius: var(--radius); box-shadow: var(--shadow); padding: 2rem 2rem 1.5rem 2rem; }
.property-description h2 { font-size: 1.3rem; font-weight: 600; color: var(--primary); margin-bottom: 1rem; }
.property-description p { line-height: 1.6; color: var(--text); margin-bottom: 1rem; }
@media (max-width: 700px) {
  .property-description, .property-map { max-width: 98vw; padding: 1.1rem 0.7rem 1rem 0.7rem; }
}
</style>
<main>
  <div class="property-airbnb-layout">
    <!-- Galería principal y miniaturas -->
    <div class="property-gallery-col">
      <?php if(!empty($gallery)): ?>
      <div class="property-gallery-main" id="mainGalleryImg">
        <div class="property-badges">
          <?php if($status==='venta') echo '<span class="badge-op">Venta</span>'; elseif($status==='renta') echo '<span class="badge-op renta">Renta</span>'; ?>
          <?php if($location): ?><a href="https://www.google.com/maps/search/<?php echo urlencode($location); ?>" target="_blank" class="badge-location"><i class="bi bi-geo-alt-fill"></i> <?php echo esc_html($location); ?></a><?php endif; ?>
        </div>
        <img src="<?php echo esc_url($gallery[0]); ?>" alt="<?php echo esc_attr($title); ?>" id="mainGalleryImgTag">
      </div>
      <?php if(count($gallery) > 1): ?>
      <div class="property-gallery-thumbs">
        <?php foreach($gallery as $i => $img): if(!$img) continue; ?>
        <div class="property-gallery-thumb<?php if($i===0) echo ' active'; ?>" data-idx="<?php echo $i; ?>">
          <img src="<?php echo esc_url($img); ?>" alt="thumb">
        </div>
        <?php endforeach; ?>
      </div>
      <?php endif; ?>
      <?php endif; ?>
    </div>
    <!-- Info principal -->
    <div class="property-info-col">
      <div class="property-title"><?php echo esc_html($title); ?></div>
      <?php if($price): ?>
      <div class="property-price"><i class="bi bi-currency-dollar"></i> <?php echo esc_html(rual_format_price($price)); ?></div>
      <?php endif; ?>
      <div class="property-specs">
        <?php if($rec): ?><div class="spec-item"><i class="bi bi-house"></i><?php echo (int)$rec; ?> recámaras</div><?php endif; ?>
        <?php if($ban): ?><div class="spec-item"><i class="bi bi-droplet"></i><?php echo (int)$ban; ?> baños</div><?php endif; ?>
        <?php if($est): ?><div class="spec-item"><i class="bi bi-car-front"></i><?php echo (int)$est; ?> estacionamientos</div><?php endif; ?>
        <?php if($mc): ?><div class="spec-item"><i class="bi bi-bricks"></i><?php echo esc_html($mc); ?> m² construcción</div><?php endif; ?>
        <?php if($mt): ?><div class="spec-item"><i class="bi bi-bounding-box"></i><?php echo esc_html($mt); ?> m² terreno</div><?php endif; ?>
      </div>
      <div class="property-actions">
        <a href="<?php echo esc_url($wa); ?>" class="btn-primary-custom" target="_blank"><i class="bi bi-whatsapp"></i> Contactar por WhatsApp</a>
        <a href="https://inmobiliariarual.com/propiedades/" class="btn-outline-custom"><i class="bi bi-arrow-left"></i> Ver Más Propiedades</a>
        <a href="https://inmobiliariarual.com/contacto/" class="btn-outline-custom"><i class="bi bi-person"></i> Encontrar Asesor</a>
      </div>
    </div>
  </div>

  <!-- Mapa -->
  <?php if($location): ?>
  <section class="property-map">
    <iframe src="https://www.google.com/maps?q=<?php echo urlencode($location); ?>&output=embed" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>
    <p><i class="bi bi-geo-alt"></i> <?php echo esc_html($location); ?></p>
  </section>
  <?php endif; ?>

  <!-- Descripción -->
  <section class="property-description">
    <h2>Descripción</h2>
    <div>
      <?php if($desc){ echo wp_kses_post(wpautop($desc)); } else { echo apply_filters('the_content', get_the_content()); } ?>
    </div>
    <?php if($ficha_tecnica): 
      $ficha_url = '';
      if(is_numeric($ficha_tecnica)){
        $ficha_url = wp_get_attachment_url((int)$ficha_tecnica);
      } elseif(is_string($ficha_tecnica) && filter_var($ficha_tecnica, FILTER_VALIDATE_URL)){
        $ficha_url = $ficha_tecnica;
      } elseif(is_array($ficha_tecnica) && !empty($ficha_tecnica['url'])){
        $ficha_url = $ficha_tecnica['url'];
      }
      if($ficha_url): ?>
    <div class="mt-4 pt-3">
      <a href="<?php echo esc_url($ficha_url); ?>" target="_blank" rel="noopener" class="btn-outline-custom" download>
        <i class="bi bi-file-earmark-pdf"></i> Descargar Ficha Técnica
      </a>
    </div>
    <?php endif; endif; ?>
  </section>
</main>
<script>
// Galería tipo Airbnb: miniaturas cambian la imagen principal
(function(){
  const mainImg = document.getElementById('mainGalleryImgTag');
  const thumbs = document.querySelectorAll('.property-gallery-thumb');
  if(mainImg && thumbs.length) {
    thumbs.forEach((thumb, idx) => {
      thumb.addEventListener('click', function(){
        mainImg.src = thumb.querySelector('img').src;
        document.querySelectorAll('.property-gallery-thumb').forEach(t => t.classList.remove('active'));
        thumb.classList.add('active');
      });
    });
  }
})();
</script>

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

<?php
// Cambios de branding
// Si hay algún texto visible o alt con 'Rual Inmobiliaria', cámbialo a 'RuAl Inmobiliaria'
function rual_change_branding($content) {
  return str_replace('Rual Inmobiliaria', 'RuAl Inmobiliaria', $content);
}
add_filter('the_content', 'rual_change_branding');
add_filter('wp_get_attachment_image_alt', 'rual_change_branding');
