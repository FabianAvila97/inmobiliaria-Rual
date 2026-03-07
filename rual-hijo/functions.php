<?php
// functions.php del tema hijo Rual Inmobiliaria
add_action('wp_enqueue_scripts','rual_child_enqueue');
function rual_child_enqueue(){
  // Bootstrap 5 (bundle incluye Popper)
  wp_enqueue_style('bootstrap-css', 'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css', array(), '5.3.2');
  // Bootstrap Icons
  wp_enqueue_style('bootstrap-icons', 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css', array('bootstrap-css'), '1.11.3');
  // Parent theme stylesheet (dependiente de Bootstrap para que los estilos base puedan sobreescribirse)
  wp_enqueue_style('parent-style', get_template_directory_uri() . '/style.css', array('bootstrap-icons'));
  // Child theme stylesheet
  wp_enqueue_style('rual-child-style', get_stylesheet_directory_uri() . '/style.css', array('parent-style'), null);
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
// Nuevo: Registrar CPT Asesor + meta whatsapp
if(file_exists(get_stylesheet_directory() . '/register-asesor.php')){
  require_once get_stylesheet_directory() . '/register-asesor.php';
}
// Nuevo: Meta box en admin para WhatsApp del asesor
if(file_exists(get_stylesheet_directory() . '/admin-asesor-meta.php')){
  require_once get_stylesheet_directory() . '/admin-asesor-meta.php';
}
// Nuevo: Meta box en admin para ficha técnica PDF de propiedades
if(file_exists(get_stylesheet_directory() . '/admin-ficha-tecnica-meta.php')){
  require_once get_stylesheet_directory() . '/admin-ficha-tecnica-meta.php';
}

// Personalizador: URL base del front (headless)
add_action('customize_register', function($wp_customize){
  $wp_customize->add_section('rual_headless', array(
    'title' => __('Rual Headless', 'rual'),
    'priority' => 30,
  ));
  $wp_customize->add_setting('rual_front_base', array(
    'default' => home_url('/'),
    'transport' => 'refresh',
    'sanitize_callback' => 'esc_url_raw',
  ));
  $wp_customize->add_control('rual_front_base', array(
    'type' => 'url',
    'section' => 'rual_headless',
    'label' => __('URL base del front (index.html)', 'rual'),
    'description' => __('Ejemplo: https://tusitio-estatico.com', 'rual'),
  ));
});

if(!function_exists('rual_front_base')){
  function rual_front_base(){
    $url = get_theme_mod('rual_front_base');
    if(!$url){ $url = home_url('/'); }
    if(function_exists('untrailingslashit')){ return untrailingslashit($url); }
    return rtrim($url, '/');
  }
}

// Forzar habilitación de Application Passwords (puede estar desactivado en HTTP o por plugins)
add_filter( 'wp_is_application_passwords_available', '__return_true' );

// Añadir cabeceras CORS seguras para la REST API (permitir solo orígenes autorizados)
add_action('rest_api_init', function() {
  add_filter('rest_pre_serve_request', function($value) {
    if ( isset($_SERVER['HTTP_ORIGIN']) ) {
      $origin = esc_url_raw( wp_unslash( $_SERVER['HTTP_ORIGIN'] ) );
      $allowed = array(
        'https://inmobiliariarual.com',
        'https://www.inmobiliariarual.com',
        'http://localhost:8000',
        'http://127.0.0.1:8000',
      );
      if ( in_array( $origin, $allowed, true ) ) {
        header( "Access-Control-Allow-Origin: {$origin}" );
        header( 'Access-Control-Allow-Credentials: true' );
        header( 'Access-Control-Allow-Methods: GET, POST, OPTIONS' );
        header( 'Access-Control-Allow-Headers: Authorization, Content-Type, X-WP-Nonce' );
      }
    }
    // Responder rápidamente OPTIONS para preflight
    if ( 'OPTIONS' === $_SERVER['REQUEST_METHOD'] ) {
      status_header(200);
      exit;
    }
    return $value;
  }, 15 );
});
?>
