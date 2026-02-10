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
    'ficha_tecnica' => array('ficha_tecnica','ficha-tecnica'),
    'orden' => array('orden','order'),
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

  // new: expose lat/lng (if present in postmeta)
  register_rest_field('propiedad', 'lat', array(
    'get_callback' => function($object){ return rual_get_meta_first($object['id'], array('lat','latitude')); },
    'schema' => null,
  ));
  register_rest_field('propiedad', 'lng', array(
    'get_callback' => function($object){ return rual_get_meta_first($object['id'], array('lng','longitude')); },
    'schema' => null,
  ));
  
  // Campo orden personalizado para controlar el orden de las propiedades
  register_rest_field('propiedad', 'orden', array(
    'get_callback' => function($object){
      $orden = rual_get_meta_first($object['id'], array('orden','order'));
      return $orden ? (int)$orden : 9999; // Si no tiene orden, va al final
    },
    'schema' => null,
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
    'orderby' => array(
      'meta_value_num' => 'ASC',
      'date' => 'DESC'
    ),
  );
  if(!empty($request['search'])){ $args['s'] = sanitize_text_field($request['search']); }

  // Construir meta_query principal con relación AND
  $meta_query = array('relation' => 'AND');
  
  // Meta query para ordenamiento (necesario para orderby meta_value_num)
  $meta_query[] = array(
    'relation' => 'OR',
    array(
      'key' => 'orden',
      'compare' => 'EXISTS'
    ),
    array(
      'key' => 'orden',
      'compare' => 'NOT EXISTS'
    )
  );
  
  // Filtro de featured/destacada
  if(!empty($request['featured']) && rual_is_truthy($request['featured'])){
    $meta_query[] = array(
      'relation' => 'OR',
      array('key' => 'featured', 'value' => '1', 'compare' => '='),
      array('key' => 'featured', 'value' => 1, 'compare' => '=', 'type' => 'NUMERIC'),
      array('key' => 'destacada', 'value' => '1', 'compare' => '='),
      array('key' => 'destacada', 'value' => 1, 'compare' => '=', 'type' => 'NUMERIC'),
    );
  }
  
  // Filtro de status
  if(!empty($request['status'])){
    $meta_query[] = array(
      'key' => 'status',
      'value' => sanitize_text_field($request['status']),
      'compare' => '=',
    );
  }
  
  // Filtros de precio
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
  
  // Filtro de recámaras
  if(isset($request['recamaras']) && $request['recamaras'] !== null && $request['recamaras'] !== ''){
    $meta_query[] = array(
      'key' => 'recamaras',
      'value' => (int)$request['recamaras'],
      'type' => 'NUMERIC',
      'compare' => '>=',
    );
  }
  
  // Filtro de baños
  if(isset($request['banos']) && $request['banos'] !== null && $request['banos'] !== ''){
    $banosVal = (int)$request['banos'];
    $meta_query[] = array(
      'relation' => 'OR',
      array('key' => 'baños', 'value' => $banosVal, 'type' => 'NUMERIC', 'compare' => '>='),
      array('key' => 'banos', 'value' => $banosVal, 'type' => 'NUMERIC', 'compare' => '>='),
    );
  }
  
  // Filtro de tipo
  if(!empty($request['tipo'])){
    $meta_query[] = array(
      'key' => 'tipo',
      'value' => sanitize_text_field($request['tipo']),
      'compare' => '=',
    );
  }
  
  // Aplicar meta_query al args
  $args['meta_query'] = $meta_query;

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
      'ficha_tecnica' => rual_get_meta_first($id, array('ficha_tecnica','ficha-tecnica')),
      // Include saved coordinates so custom endpoint consumers (frontend map) can access them
      'lat' => rual_get_meta_first($id, array('lat','latitude')),
      'lng' => rual_get_meta_first($id, array('lng','longitude')),
      'orden' => (int) rual_get_meta_first($id, array('orden','order')) ?: 9999,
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

// Optional: geocode location on save (uses Nominatim ONLY if option 'rual_allow_nominatim' is enabled). This avoids unexpected external calls.
add_action('save_post_propiedad', function($post_id, $post, $update){
  // Respect autosave and revisions
  if( defined('DOING_AUTOSAVE') && DOING_AUTOSAVE ) return;
  if(wp_is_post_revision($post_id)) return;

  // Only run if option enabled
  if(!get_option('rual_allow_nominatim', false)) return;

  $loc = rual_get_meta_first($post_id, array('location','ubicacion','ubicación'));
  if(!$loc) return;
  $latmeta = rual_get_meta_first($post_id, array('lat','latitude'));
  $lngmeta = rual_get_meta_first($post_id, array('lng','longitude'));
  if($latmeta && $lngmeta) return; // already have coordinates

  // Use Nominatim (OpenStreetMap) for single geocode. Respect rate limits.
  $url = 'https://nominatim.openstreetmap.org/search?format=json&q=' . rawurlencode($loc) . '&limit=1&addressdetails=0';
  $args = array('timeout'=>10, 'headers'=>array('User-Agent'=>'Rual-Inmobiliaria/1.0 (+https://inmobiliariarual.com)'));
  $res = wp_remote_get($url, $args);
  if(is_wp_error($res)) return;
  $code = wp_remote_retrieve_response_code($res);
  if($code !== 200) return;
  $body = wp_remote_retrieve_body($res);
  $data = json_decode($body, true);
  if(!$data || !is_array($data) || empty($data[0])) return;
  $lat = isset($data[0]['lat']) ? $data[0]['lat'] : '';
  $lon = isset($data[0]['lon']) ? $data[0]['lon'] : '';
  if($lat && $lon){
    update_post_meta($post_id, 'lat', $lat);
    update_post_meta($post_id, 'lng', $lon);
  }
}, 10, 3);

// Admin settings page to toggle rual_allow_nominatim option (simple UI under Settings -> Rual Map)
add_action('admin_menu', function(){
  add_options_page('Rual Map Settings', 'Rual Map', 'manage_options', 'rual-map-settings', 'rual_map_settings_page');
});
add_action('admin_init', function(){
  register_setting('rual_settings', 'rual_allow_nominatim', array('type'=>'boolean', 'sanitize_callback'=>'rual_sanitize_bool'));
});
function rual_sanitize_bool($v){ return $v ? 1 : 0; }
function rual_map_settings_page(){
  if(!current_user_can('manage_options')) return;
  ?>
  <div class="wrap">
    <h1>Rual Map Settings</h1>
    <form method="post" action="options.php">
      <?php settings_fields('rual_settings'); ?>
      <table class="form-table">
        <tr>
          <th scope="row">Permitir geocoding automático (Nominatim)</th>
          <td>
            <label><input type="checkbox" name="rual_allow_nominatim" value="1" <?php checked(1, get_option('rual_allow_nominatim', 0)); ?>> Activar geocoding al guardar propiedades</label>
            <p class="description">Nominatim es un servicio gratuito con límites de uso. Activa solo si estás de acuerdo con sus términos.</p>
          </td>
        </tr>
      </table>
      <?php submit_button(); ?>
    </form>
  </div>
  <?php
}

add_action('add_meta_boxes', function(){
  add_meta_box('propiedad_coords', 'Coordenadas (Lat/Lng)', 'propiedad_coords_metabox', 'propiedad', 'side', 'default');
  add_meta_box('propiedad_orden', 'Orden de Visualización', 'propiedad_orden_metabox', 'propiedad', 'side', 'high');
});
function propiedad_coords_metabox($post){
  $lat = get_post_meta($post->ID, 'lat', true);
  $lng = get_post_meta($post->ID, 'lng', true);
  ?>
  <p><label>Latitud: <input type="text" name="prop_lat" value="<?php echo esc_attr($lat); ?>" /></label></p>
  <p><label>Longitud: <input type="text" name="prop_lng" value="<?php echo esc_attr($lng); ?>" /></label></p>
  <p class="description">Ingresa las coordenadas manualmente (ej. desde Google Maps). Si dejas vacío, el mapa no mostrará marcador para esta propiedad.</p>
  <?php
}

function propiedad_orden_metabox($post){
  $orden = get_post_meta($post->ID, 'orden', true);
  ?>
  <p><label>Número de Orden: <input type="number" name="prop_orden" value="<?php echo esc_attr($orden); ?>" min="1" max="9999" style="width: 100px;" /></label></p>
  <p class="description">
    <strong>¿Cómo funciona?</strong><br>
    • Número más bajo = aparece primero<br>
    • Ejemplo: 1, 2, 3, 4...<br>
    • Si dejas vacío, aparecerá al final<br>
    • Propiedades nuevas automáticamente van al final
  </p>
  <?php
}
add_action('save_post_propiedad', function($post_id){
  if(isset($_POST['prop_lat'])) update_post_meta($post_id, 'lat', sanitize_text_field($_POST['prop_lat']));
  if(isset($_POST['prop_lng'])) update_post_meta($post_id, 'lng', sanitize_text_field($_POST['prop_lng']));
  if(isset($_POST['prop_orden'])) {
    $orden = intval($_POST['prop_orden']);
    if($orden > 0) {
      update_post_meta($post_id, 'orden', $orden);
    } else {
      delete_post_meta($post_id, 'orden'); // Si es 0 o negativo, elimina el campo
    }
  }
}, 10, 1);
