<!DOCTYPE html>
<html <?php language_attributes(); ?> >
<head>
  <meta charset="<?php bloginfo('charset'); ?>">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <?php wp_head(); ?>
  <style>
    .site-header {
      background: rgba(248, 250, 252, 0.95);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid rgba(0, 0, 0, 0.1);
      transition: background 0.3s ease;
      box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .site-header:hover {
      background: rgba(248, 250, 252, 0.98);
    }

    /* Responsive para móvil - mejorado como propiedades.html */
    @media (max-width: 768px) {
      .site-header .container {
        padding: 0.75rem 1rem;
      }
      .site-header .logo {
        height: 40px;
        width: auto;
      }
      .site-header .fw-semibold {
        font-size: 1rem;
      }
      .site-header .btn {
        font-size: 0.75rem;
        padding: 0.375rem 0.75rem;
        min-width: 70px;
      }
      .site-header nav {
        gap: 0.5rem;
      }
      .site-header nav .btn:last-child {
        padding: 0.375rem 0.5rem;
        min-width: 45px;
      }
    }
  </style>
</head>
<body <?php body_class('bg-white'); ?>>
<?php wp_body_open(); ?>
<header class="site-header">
  <div class="container px-4 px-md-5 py-3 d-flex align-items-center justify-content-between">
    <a href="https://inmobiliariarual.com" class="d-flex align-items-center gap-2 text-decoration-none">
      <?php if (function_exists('the_custom_logo') && has_custom_logo()) {
        the_custom_logo();
      } else { ?>
        <img src="https://inmobiliariarual.com/assets/Rual2.png" alt="RuAl Inmobiliaria" class="logo" height="48" width="160" loading="eager">
      <?php } ?>
      <span class="fw-semibold text-azul-rey d-none d-sm-inline" style="letter-spacing:-.5px;">RuAl Inmobiliaria</span>
    </a>
    <nav class="d-flex align-items-center gap-2">
      <a href="https://inmobiliariarual.com/propiedades/" class="btn btn-outline-azul-rey btn-sm">Propiedades</a>
      <a href="https://inmobiliariarual.com/contacto/" class="btn btn-outline-azul-rey btn-sm">Contacto</a>
      <a href="https://wa.me/523313089360" class="btn btn-accent btn-sm d-none d-md-inline-flex" target="_blank" rel="noopener"><i class="bi bi-whatsapp me-1"></i>WhatsApp</a>
      <a href="https://wa.me/523313089360" class="btn btn-accent btn-sm d-md-none" target="_blank" rel="noopener"><i class="bi bi-whatsapp"></i></a>
    </nav>
  </div>
</header>
