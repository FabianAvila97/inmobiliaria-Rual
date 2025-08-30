<?php
// Copiar de wp-snippets/register-propiedad.php para que el tema hijo lo incluya directamente
add_action('init', function(){
  $labels = array(
    'name' => 'Propiedades',
    'singular_name' => 'Propiedad',
    'add_new_item' => 'Agregar Propiedad',
    'edit_item' => 'Editar Propiedad',
  );
  $args = array(
    'labels' => $labels,
    'public' => true,
    'has_archive' => true,
    'rewrite' => array('slug' => 'propiedades'),
    'supports' => array('title','editor','thumbnail','excerpt','author'),
    'show_in_rest' => true,
  );
  register_post_type('propiedad', $args);
});

function rual_get_gallery_urls($post_id){
  if(function_exists('get_field')){
    $g = get_field('gallery', $post_id);
    if($g && is_array($g)){
      $urls = array();
      foreach($g as $item){
        if(is_array($item) && !empty($item['ID'])){
          $urls[] = wp_get_attachment_image_url($item['ID'],'full');
        } elseif(is_numeric($item)){
          $urls[] = wp_get_attachment_image_url((int)$item,'full');
        } elseif(is_string($item) && $item){
          $urls[] = $item;
        }
      }
      if(!empty($urls)) return $urls;
    }

    // Alternativa gratuita: campo de texto "gallery_urls" con URLs o IDs separadas por comas o saltos de línea
    $txt = get_field('gallery_urls', $post_id);
    if(!$txt){ $txt = get_post_meta($post_id, 'gallery_urls', true); }
    if($txt){
      $parts = preg_split('/[\n,]+/', (string)$txt);
      $urls = array();
      foreach($parts as $p){
        $p = trim($p);
        if($p==='') continue;
        if(preg_match('#^https?://#i', $p)){
          $urls[] = esc_url_raw($p);
        } elseif(ctype_digit($p)){
          $url = wp_get_attachment_image_url((int)$p,'full');
          if($url) $urls[] = $url;
        }
      }
      if(!empty($urls)) return $urls;
    }
  }

  // Fallback: si usaron el bloque Galería de Gutenberg en el contenido
  if(function_exists('get_post_gallery_images')){
    $gallery_from_block = get_post_gallery_images($post_id);
    if(!empty($gallery_from_block)) return $gallery_from_block;
  }

  $attachments = get_attached_media('image', $post_id);
  if($attachments){
    $urls = array();
    foreach($attachments as $att){
      $urls[] = wp_get_attachment_image_url($att->ID,'full');
    }
    if(!empty($urls)) return $urls;
  }
  return array();
}

// Helpers para leer meta/ACF con claves alternativas (ES/EN) y evaluar booleanos
function rual_get_meta_first($post_id, $keys){
  foreach((array)$keys as $key){
    if(function_exists('get_field')){
      $v = get_field($key, $post_id);
      if($v !== null && $v !== '') return $v;
    }
    $meta = get_post_meta($post_id, $key, true);
    if($meta !== '' && $meta !== null) return $meta;
  }
  return '';
}
function rual_is_truthy($v){
  if(is_bool($v)) return $v;
  $s = strtolower(trim((string)$v));
  return in_array($s, array('1','true','on','yes','si','sí'));
}

add_action('rest_api_init', function(){
  // incluir 'featured' y exponer con fallback de claves
  $fields_map = array(
    'price' => array('price','precio'),
    'location' => array('location','ubicacion','ubicación'),
    'status' => array('status','estatus'),
    // Eliminado contact_whatsapp: ahora botón fijo en front
    'specs' => array('specs','detalles','caracteristicas','características'),
    'description' => array('description','descripcion','descripción'),
    // Nuevos campos
    'tipo' => array('tipo','type'),
    'recamaras' => array('recamaras'),
    'banos' => array('baños','banos'),
    'estacionamientos' => array('estacionamientos'),
    'metros_construccion' => array('metros-construccion','metros_construccion'),
    'metros_terreno' => array('metros-terreno','metros_terreno'),
  );

  foreach($fields_map as $api_key => $keys){
    register_rest_field('propiedad', $api_key, array(
      'get_callback' => function($object) use ($keys){
        $post_id = $object['id'];
        return rual_get_meta_first($post_id, $keys);
      },
      'schema' => null,
    ));
  }

  // featured como booleano
  register_rest_field('propiedad', 'featured', array(
    'get_callback' => function($object){
      $post_id = $object['id'];
      $v = rual_get_meta_first($post_id, array('featured','destacada'));
      return (bool) rual_is_truthy($v);
    },
    'schema' => null,
  ));

  register_rest_field('propiedad', 'gallery', array(
    'get_callback' => function($object){
      return rual_get_gallery_urls($object['id']);
    },
    'schema' => null,
  ));

  register_rest_field('propiedad', 'featured_image_url', array(
    'get_callback' => function($object){
      $thumb_id = get_post_thumbnail_id($object['id']);
      return $thumb_id ? wp_get_attachment_image_url($thumb_id,'full') : '';
    }
  ));
});

// Endpoint personalizado: filtros extendidos
add_action('rest_api_init', function(){
  register_rest_route('rual/v1', '/propiedades', array(
    'methods' => WP_REST_Server::READABLE,
    'permission_callback' => '__return_true',
    'callback' => 'rual_rest_get_propiedades',
    'args' => array(
      'status' => array('type'=>'string','required'=>false),
      'featured' => array('type'=>'string','required'=>false),
      'per_page' => array('type'=>'integer','required'=>false,'default'=>12),
      'page' => array('type'=>'integer','required'=>false,'default'=>1),
      'search' => array('type'=>'string','required'=>false),
      // Nuevos filtros
      'min_price' => array('type'=>'integer','required'=>false),
      'max_price' => array('type'=>'integer','required'=>false),
      'recamaras' => array('type'=>'integer','required'=>false),
      'banos' => array('type'=>'integer','required'=>false),
      'tipo' => array('type'=>'string','required'=>false),
    ),
  ));
});

function rual_rest_get_propiedades( WP_REST_Request $request ){
  $per_page = isset($request['per_page']) ? (int)$request['per_page'] : 12;
  $per_page = max(1, min(100, $per_page));
  $paged = isset($request['page']) ? max(1, (int)$request['page']) : 1;

  $args = array(
    'post_type' => 'propiedad',
    'post_status' => 'publish',
    'posts_per_page' => $per_page,
    'paged' => $paged,
  );
  if(!empty($request['search'])){ $args['s'] = sanitize_text_field($request['search']); }

  $meta_query = array('relation' => 'AND');
  if(!empty($request['status'])){
    $meta_query[] = array(
      'key' => 'status',
      'value' => sanitize_text_field($request['status']),
      'compare' => '=',
    );
  }
  if(!empty($request['featured']) && rual_is_truthy($request['featured'])){
    $truthy = array('1','true','on','yes','si','sí');
    $meta_query[] = array(
      'relation' => 'OR',
      array('key' => 'featured', 'value' => $truthy, 'compare' => 'IN'),
      array('key' => 'destacada', 'value' => $truthy, 'compare' => 'IN'),
    );
  }
  // Filtros nuevos
  if(isset($request['min_price']) && $request['min_price'] !== null && $request['min_price'] !== ''){
    $meta_query[] = array(
      'key' => 'precio',
      'value' => (int)$request['min_price'],
      'type' => 'NUMERIC',
      'compare' => '>=',
    );
  }
  if(isset($request['max_price']) && $request['max_price'] !== null && $request['max_price'] !== ''){
    $meta_query[] = array(
      'key' => 'precio',
      'value' => (int)$request['max_price'],
      'type' => 'NUMERIC',
      'compare' => '<=',
    );
  }
  if(isset($request['recamaras']) && $request['recamaras'] !== null && $request['recamaras'] !== ''){
    $meta_query[] = array(
      'key' => 'recamaras',
      'value' => (int)$request['recamaras'],
      'type' => 'NUMERIC',
      'compare' => '>=',
    );
  }
  if(isset($request['banos']) && $request['banos'] !== null && $request['banos'] !== ''){
    $banosVal = (int)$request['banos'];
    $meta_query[] = array(
      'relation' => 'OR',
      array('key' => 'baños', 'value' => $banosVal, 'type' => 'NUMERIC', 'compare' => '>='),
      array('key' => 'banos', 'value' => $banosVal, 'type' => 'NUMERIC', 'compare' => '>='),
    );
  }
  if(!empty($request['tipo'])){
    $meta_query[] = array(
      'key' => 'tipo',
      'value' => sanitize_text_field($request['tipo']),
      'compare' => '=',
    );
  }
  if(count($meta_query) > 1){ $args['meta_query'] = $meta_query; }

  $q = new WP_Query($args);
  $items = array();
  while($q->have_posts()){
    $q->the_post();
    $id = get_the_ID();
    $thumb_id = get_post_thumbnail_id($id);
    $desc = rual_get_meta_first($id, array('description','descripcion','descripción'));
    $excerpt = $desc ?: wp_trim_words( wp_strip_all_tags( get_the_excerpt() ?: get_the_content() ), 25 );
    $status_raw = rual_get_meta_first($id, array('status','estatus'));
    $status_norm = is_string($status_raw) ? strtolower($status_raw) : $status_raw;

    $items[] = array(
      'id' => $id,
      'title' => get_the_title(),
      'slug' => get_post_field('post_name', $id),
      'link' => get_permalink($id),
      'excerpt' => $excerpt,
      'featured_image_url' => $thumb_id ? wp_get_attachment_image_url($thumb_id,'full') : '',
      'gallery' => rual_get_gallery_urls($id),
      'price' => rual_get_meta_first($id, array('price','precio')),
      'location' => rual_get_meta_first($id, array('location','ubicacion','ubicación')),
      'status' => $status_norm,
      // sin contact_whatsapp (botón fijo en front)
      'featured' => (bool) rual_is_truthy( rual_get_meta_first($id, array('featured','destacada')) ),
      'description' => $desc,
      // nuevos campos
      'tipo' => rual_get_meta_first($id, array('tipo','type')),
      'recamaras' => (int) rual_get_meta_first($id, array('recamaras')),
      'banos' => (int) rual_get_meta_first($id, array('baños','banos')),
      'estacionamientos' => (int) rual_get_meta_first($id, array('estacionamientos')),
      'metros_construccion' => rual_get_meta_first($id, array('metros-construccion','metros_construccion')),
      'metros_terreno' => rual_get_meta_first($id, array('metros-terreno','metros_terreno')),
    );
  }
  wp_reset_postdata();

  return rest_ensure_response(array(
    'total' => (int)$q->found_posts,
    'totalPages' => (int)$q->max_num_pages,
    'page' => $paged,
    'perPage' => $per_page,
    'items' => $items,
  ));
}
