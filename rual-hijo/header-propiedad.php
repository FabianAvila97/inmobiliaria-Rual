<!DOCTYPE html>
<html <?php language_attributes(); ?> >
<head>
  <meta charset="<?php bloginfo('charset'); ?>">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <?php wp_head(); ?>
</head>
<body <?php body_class('bg-white'); ?>>
<?php wp_body_open(); ?>
<header class="p-4 bg-white shadow-sm">
  <div class="container d-flex align-items-center justify-content-between">
    <?php $front = function_exists('rual_front_base') ? rual_front_base() : home_url('/'); ?>
    <a href="<?php echo esc_url($front . '/index.html'); ?>" class="d-flex align-items-center gap-3 text-decoration-none">
      <?php if (function_exists('the_custom_logo') && has_custom_logo()) { the_custom_logo(); } else { ?>
        <span class="fw-bold text-azul-rey fs-4"><?php bloginfo('name'); ?></span>
      <?php } ?>
    </a>
    <nav class="d-flex gap-2">
      <a href="<?php echo esc_url($front . '/renta.html'); ?>" class="btn btn-outline-azul-rey fw-semibold">Renta</a>
      <a href="<?php echo esc_url($front . '/venta.html'); ?>" class="btn btn-outline-azul-rey fw-semibold">Venta</a>
      <a href="<?php echo esc_url($front . '/contacto.html'); ?>" class="btn btn-outline-azul-rey fw-semibold">Contacto</a>
    </nav>
  </div>
</header>
