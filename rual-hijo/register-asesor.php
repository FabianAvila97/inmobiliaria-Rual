<?php
// Registro de CPT "Asesor" y meta "whatsapp" para uso vía REST

// 1) Custom Post Type: asesor
add_action('init', function(){
  $labels = array(
    'name'               => __('Asesores', 'rual'),
    'singular_name'      => __('Asesor', 'rual'),
    'menu_name'          => __('Asesores', 'rual'),
    'name_admin_bar'     => __('Asesor', 'rual'),
    'add_new'            => __('Añadir nuevo', 'rual'),
    'add_new_item'       => __('Añadir nuevo asesor', 'rual'),
    'new_item'           => __('Nuevo asesor', 'rual'),
    'edit_item'          => __('Editar asesor', 'rual'),
    'view_item'          => __('Ver asesor', 'rual'),
    'all_items'          => __('Todos los asesores', 'rual'),
    'search_items'       => __('Buscar asesores', 'rual'),
    'not_found'          => __('No se encontraron asesores', 'rual'),
    'not_found_in_trash' => __('No hay asesores en la papelera', 'rual'),
  );

  $args = array(
    'labels'             => $labels,
    'public'             => true,
    'show_in_rest'       => true, // imprescindible para REST
    'has_archive'        => false,
    'menu_position'      => 20,
    'menu_icon'          => 'dashicons-businessperson',
    'supports'           => array('title','thumbnail','custom-fields'),
    'rewrite'            => array('slug' => 'asesor'),
    'capability_type'    => 'post',
    'map_meta_cap'       => true,
  );

  register_post_type('asesor', $args);
});

// 2) Sanitizador para WhatsApp (deja solo dígitos)
if (!function_exists('rual_sanitize_whatsapp')) {
  function rual_sanitize_whatsapp($value, $request = null, $param = null){
    return preg_replace('/[^0-9]/', '', (string)$value);
  }
}

// 2b) Sanitizador para Email
if (!function_exists('rual_sanitize_email')) {
  function rual_sanitize_email($value, $request = null, $param = null){
    return sanitize_email((string)$value);
  }
}

// 3) Meta: whatsapp (expuesto en REST)
add_action('init', function(){
  register_post_meta('asesor', 'whatsapp', array(
    'type'              => 'string',
    'single'            => true,
    'show_in_rest'      => true,
    'sanitize_callback' => 'rual_sanitize_whatsapp',
    // Sólo usuarios con permisos podrán escribir este meta desde WP
    'auth_callback'     => function(){ return current_user_can('edit_posts'); },
  ));
  
  // Meta: email (expuesto en REST)
  register_post_meta('asesor', 'email', array(
    'type'              => 'string',
    'single'            => true,
    'show_in_rest'      => true,
    'sanitize_callback' => 'rual_sanitize_email',
    'auth_callback'     => function(){ return current_user_can('edit_posts'); },
  ));
});
