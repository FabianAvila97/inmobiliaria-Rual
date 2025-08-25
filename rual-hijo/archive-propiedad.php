<?php
/**
 * Archive template for Propiedad CPT
 * Archivo: rual-hijo/archive-propiedad.php
 */
get_header();
?>
<div class="container my-5">
  <h1 class="mb-4">Propiedades</h1>
  <?php if(have_posts()): ?>
    <div class="row row-cols-1 row-cols-md-2 g-4">
      <?php while(have_posts()): the_post(); ?>
        <div class="col">
          <div class="card h-100">
            <?php if(has_post_thumbnail()): ?>
              <a href="<?php the_permalink(); ?>">
                <?php the_post_thumbnail('large', ['class'=>'card-img-top img-fluid']); ?>
              </a>
            <?php endif; ?>
            <div class="card-body">
              <h5 class="card-title"><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h5>
              <p class="card-text text-muted small"><?php echo wp_trim_words(get_the_excerpt() ?: get_the_content(), 25); ?></p>
            </div>
            <div class="card-footer bg-white border-0">
              <a href="<?php the_permalink(); ?>" class="btn btn-primary btn-sm">Ver propiedad</a>
            </div>
          </div>
        </div>
      <?php endwhile; ?>
    </div>

    <nav class="mt-4" aria-label="Paginación de propiedades">
      <?php
        echo paginate_links(array(
          'prev_text' => '&laquo; Anterior',
          'next_text' => 'Siguiente &raquo;',
        ));
      ?>
    </nav>

  <?php else: ?>
    <div class="alert alert-info">No se encontraron propiedades.</div>
  <?php endif; ?>
</div>
<?php
get_footer();
?>
