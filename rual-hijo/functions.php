<?php
// functions.php del tema hijo Rual Inmobiliaria
add_action('wp_enqueue_scripts','rual_child_enqueue');
function rual_child_enqueue(){
  // Bootstrap 5 (bundle incluye Popper)
  wp_enqueue_style('bootstrap-css', 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css', array(), '5.3.2');
  // Parent theme stylesheet (dependiente de Bootstrap para que los estilos base puedan sobreescribirse)
  wp_enqueue_style('parent-style', get_template_directory_uri() . '/style.css', array('bootstrap-css'));
  // Child theme stylesheet
  wp_enqueue_style('rual-child-style', get_stylesheet_directory_uri() . '/style.css', array('parent-style'));
  // Bootstrap JS bundle (carga en footer)
  wp_enqueue_script('bootstrap-js', 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js', array(), '5.3.2', true);
}

add_action('after_setup_theme','rual_child_setup');
function rual_child_setup(){
  // Permitir imagen destacada y título gestionado por WP
  add_theme_support('post-thumbnails');
  add_theme_support('title-tag');
}

// Incluir snippets que ya están en el repo
if(file_exists(get_stylesheet_directory() . '/register-propiedad.php')){
  require_once get_stylesheet_directory() . '/register-propiedad.php';
}
?>
