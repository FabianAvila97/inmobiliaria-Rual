<?php
/**
 * Snippet: register-propiedad.php
 * Copiar dentro de functions.php de tu tema hijo o incluir con require_once.
 * Registra CPT 'propiedad' y expone campos útiles vía REST.
 */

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

// Devuelve array de URLs de imágenes: prioridad ACF gallery, luego Gutenberg gallery, luego attachments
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

// Exponer campos personalizados y gallery en REST
add_action('rest_api_init', function(){
  $simple_fields = array('price','location','status','contact_whatsapp','specs');
  foreach($simple_fields as $field){
    register_rest_field('propiedad', $field, array(
      'get_callback' => function($object) use ($field){
        $post_id = $object['id'];
        if(function_exists('get_field')){
          $v = get_field($field, $post_id);
          if($v !== null) return $v;
        }
        $meta = get_post_meta($post_id, $field, true);
        return $meta ?: '';
      },
      'schema' => null,
    ));
  }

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
