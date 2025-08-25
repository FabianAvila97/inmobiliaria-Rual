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
