<?php
// Meta box para capturar la ficha técnica PDF de la propiedad en el editor de WP

add_action('add_meta_boxes', function(){
  add_meta_box(
    'propiedad_ficha_tecnica',
    __('Ficha Técnica (PDF)', 'rual'),
    'rual_render_ficha_tecnica_meta',
    'propiedad',
    'side',
    'default'
  );
});

function rual_render_ficha_tecnica_meta($post){
  wp_nonce_field('rual_ficha_tecnica', 'rual_ficha_tecnica_nonce');
  $value = get_post_meta($post->ID, 'ficha_tecnica', true);
  
  // Si es un ID de attachment, obtenemos la URL
  $file_url = '';
  $file_name = '';
  if(is_numeric($value)){
    $file_url = wp_get_attachment_url((int)$value);
    $file_name = basename($file_url);
  } elseif(is_string($value) && filter_var($value, FILTER_VALIDATE_URL)){
    $file_url = $value;
    $file_name = basename($file_url);
  }
  
  echo '<div id="ficha-tecnica-container">';
  echo '<p><label for="rual_ficha_tecnica_field">'.esc_html__('Archivo PDF de la ficha técnica', 'rual').'</label></p>';
  echo '<input type="hidden" id="rual_ficha_tecnica_field" name="rual_ficha_tecnica_field" value="'.esc_attr($value).'" />';
  echo '<button type="button" id="upload_ficha_button" class="button">'.esc_html__('Seleccionar PDF', 'rual').'</button>';
  echo '<button type="button" id="remove_ficha_button" class="button" style="margin-left:5px;'.($file_url ? '' : 'display:none;').'">'.esc_html__('Remover', 'rual').'</button>';
  echo '<div id="ficha_preview" style="margin-top:10px;'.($file_url ? '' : 'display:none;').'">';
  if($file_url){
    echo '<p><i class="dashicons dashicons-media-document"></i> <a href="'.esc_url($file_url).'" target="_blank">'.esc_html($file_name).'</a></p>';
  }
  echo '</div>';
  echo '</div>';
  
  // JavaScript para el selector de archivos
  ?>
  <script>
  jQuery(document).ready(function($){
    var file_frame;
    
    $('#upload_ficha_button').on('click', function(e){
      e.preventDefault();
      
      if(file_frame){
        file_frame.open();
        return;
      }
      
      file_frame = wp.media.frames.file_frame = wp.media({
        title: 'Seleccionar Ficha Técnica PDF',
        button: { text: 'Usar este archivo' },
        library: { type: 'application/pdf' },
        multiple: false
      });
      
      file_frame.on('select', function(){
        var attachment = file_frame.state().get('selection').first().toJSON();
        $('#rual_ficha_tecnica_field').val(attachment.id);
        $('#ficha_preview').html('<p><i class="dashicons dashicons-media-document"></i> <a href="'+attachment.url+'" target="_blank">'+attachment.filename+'</a></p>').show();
        $('#remove_ficha_button').show();
      });
      
      file_frame.open();
    });
    
    $('#remove_ficha_button').on('click', function(e){
      e.preventDefault();
      $('#rual_ficha_tecnica_field').val('');
      $('#ficha_preview').hide();
      $(this).hide();
    });
  });
  </script>
  <?php
}

add_action('save_post_propiedad', function($post_id){
  if(!isset($_POST['rual_ficha_tecnica_nonce']) || !wp_verify_nonce($_POST['rual_ficha_tecnica_nonce'], 'rual_ficha_tecnica')) return;
  if(defined('DOING_AUTOSAVE') && DOING_AUTOSAVE) return;
  if(wp_is_post_revision($post_id)) return;
  if(!current_user_can('edit_post', $post_id)) return;

  if(isset($_POST['rual_ficha_tecnica_field'])){
    $value = sanitize_text_field($_POST['rual_ficha_tecnica_field']);
    if($value){
      update_post_meta($post_id, 'ficha_tecnica', $value);
    } else {
      delete_post_meta($post_id, 'ficha_tecnica');
    }
  }
});
