<?php
// Meta box para capturar el WhatsApp del asesor en el editor de WP

add_action('add_meta_boxes', function(){
  add_meta_box(
    'asesor_whatsapp',
    __('WhatsApp del asesor', 'rual'),
    'rual_render_asesor_whatsapp_meta',
    'asesor',
    'side',
    'default'
  );
  
  add_meta_box(
    'asesor_email',
    __('Email del asesor', 'rual'),
    'rual_render_asesor_email_meta',
    'asesor',
    'side',
    'default'
  );
});

function rual_render_asesor_whatsapp_meta($post){
  wp_nonce_field('rual_asesor_whatsapp', 'rual_asesor_whatsapp_nonce');
  $value = get_post_meta($post->ID, 'whatsapp', true);
  echo '<p><label for="rual_asesor_whatsapp_field">'.esc_html__('Número de WhatsApp (solo dígitos)', 'rual').'</label></p>';
  echo '<input type="text" id="rual_asesor_whatsapp_field" name="rual_asesor_whatsapp_field" value="'.esc_attr($value).'" class="widefat" placeholder="523313089360" />';
  echo '<p class="description">'.esc_html__('Ejemplo: 523313089360. Si escribes 10 dígitos, el sitio asumirá México (+52).', 'rual').'</p>';
}

function rual_render_asesor_email_meta($post){
  wp_nonce_field('rual_asesor_email', 'rual_asesor_email_nonce');
  $value = get_post_meta($post->ID, 'email', true);
  echo '<p><label for="rual_asesor_email_field">'.esc_html__('Correo electrónico', 'rual').'</label></p>';
  echo '<input type="email" id="rual_asesor_email_field" name="rual_asesor_email_field" value="'.esc_attr($value).'" class="widefat" placeholder="asesor@inmobiliariarual.com" />';
  echo '<p class="description">'.esc_html__('Email del asesor (opcional).', 'rual').'</p>';
}

add_action('save_post_asesor', function($post_id){
  if(!isset($_POST['rual_asesor_whatsapp_nonce']) || !wp_verify_nonce($_POST['rual_asesor_whatsapp_nonce'], 'rual_asesor_whatsapp')) return;
  if(defined('DOING_AUTOSAVE') && DOING_AUTOSAVE) return;
  if(wp_is_post_revision($post_id)) return;
  if(!current_user_can('edit_post', $post_id)) return;

  if(isset($_POST['rual_asesor_whatsapp_field'])){
    $raw = wp_unslash($_POST['rual_asesor_whatsapp_field']);
    $san = preg_replace('/[^0-9]/', '', (string)$raw);
    update_post_meta($post_id, 'whatsapp', $san);
  }
  
  // Guardar email
  if(isset($_POST['rual_asesor_email_nonce']) && wp_verify_nonce($_POST['rual_asesor_email_nonce'], 'rual_asesor_email')){
    if(isset($_POST['rual_asesor_email_field'])){
      $raw_email = wp_unslash($_POST['rual_asesor_email_field']);
      $san_email = sanitize_email((string)$raw_email);
      update_post_meta($post_id, 'email', $san_email);
    }
  }
});
