<?php
/**
 * Script de diagnóstico para verificar el estado de las propiedades destacadas
 * 
 * INSTRUCCIONES:
 * 1. Sube este archivo al tema: /wp-content/themes/rual-hijo/
 * 2. Accede a: https://inmobiliariarual.com/wp/wp-content/themes/rual-hijo/diagnostico-featured.php
 * 3. Pégame los resultados que aparezcan
 */

// Cargar WordPress
require_once('../../../wp-load.php');

// Verificar que el usuario esté logueado como administrador
if (!current_user_can('manage_options')) {
    die('❌ Debes estar logueado como administrador para ver este diagnóstico.');
}

echo '<h1>🔍 Diagnóstico de Propiedades Destacadas</h1>';
echo '<style>body{font-family:Arial,sans-serif;max-width:1000px;margin:20px auto;padding:20px;} table{width:100%;border-collapse:collapse;margin:20px 0;} th,td{border:1px solid #ddd;padding:8px;text-align:left;} th{background:#1a237e;color:white;} tr:nth-child(even){background:#f2f2f2;} .yes{color:green;font-weight:bold;} .no{color:red;font-weight:bold;}</style>';

// Obtener todas las propiedades
$args = array(
    'post_type' => 'propiedad',
    'posts_per_page' => -1,
    'post_status' => 'publish',
    'orderby' => 'ID',
    'order' => 'DESC'
);

$propiedades = get_posts($args);

echo '<h2>📊 Total de propiedades: ' . count($propiedades) . '</h2>';

if (empty($propiedades)) {
    echo '<p>❌ No se encontraron propiedades publicadas.</p>';
    exit;
}

echo '<table>';
echo '<thead><tr><th>ID</th><th>Título</th><th>Meta "featured"</th><th>Meta "destacada"</th><th>¿Es destacada?</th></tr></thead>';
echo '<tbody>';

$destacadas_count = 0;

foreach ($propiedades as $prop) {
    $id = $prop->ID;
    $title = $prop->post_title;
    
    // Obtener valores de meta
    $featured = get_post_meta($id, 'featured', true);
    $destacada = get_post_meta($id, 'destacada', true);
    
    // Función rual_is_truthy simulada
    function is_truthy($v) {
        if (is_bool($v)) return $v;
        $s = strtolower(trim((string)$v));
        return in_array($s, array('1','true','on','yes','si','sí'));
    }
    
    // Determinar si es destacada
    $es_destacada = is_truthy($featured) || is_truthy($destacada);
    
    if ($es_destacada) {
        $destacadas_count++;
    }
    
    echo '<tr>';
    echo '<td>' . $id . '</td>';
    echo '<td>' . esc_html($title) . '</td>';
    echo '<td>' . ($featured ? esc_html($featured) : '<em>vacío</em>') . '</td>';
    echo '<td>' . ($destacada ? esc_html($destacada) : '<em>vacío</em>') . '</td>';
    echo '<td class="' . ($es_destacada ? 'yes' : 'no') . '">' . ($es_destacada ? 'SÍ ✅' : 'NO ❌') . '</td>';
    echo '</tr>';
}

echo '</tbody>';
echo '</table>';

echo '<h2>✨ Total de propiedades destacadas: ' . $destacadas_count . '</h2>';

echo '<hr>';
echo '<h2>🧪 Prueba del REST API</h2>';
echo '<p>Llamando a: <code>/wp-json/rual/v1/propiedades?featured=1</code></p>';

// Simular llamada al REST API
$rest_url = home_url('/wp-json/rual/v1/propiedades?featured=1');
$response = wp_remote_get($rest_url);

if (is_wp_error($response)) {
    echo '<p>❌ Error al llamar al API: ' . $response->get_error_message() . '</p>';
} else {
    $body = wp_remote_retrieve_body($response);
    $data = json_decode($body, true);
    
    if (isset($data['items'])) {
        $items = $data['items'];
    } else if (is_array($data)) {
        $items = $data;
    } else {
        $items = array();
    }
    
    echo '<p><strong>Propiedades devueltas por el API:</strong> ' . count($items) . '</p>';
    
    if (!empty($items)) {
        echo '<table>';
        echo '<thead><tr><th>ID</th><th>Título</th><th>featured (API)</th></tr></thead>';
        echo '<tbody>';
        
        foreach ($items as $item) {
            $featured_api = isset($item['featured']) ? ($item['featured'] ? 'true' : 'false') : 'undefined';
            echo '<tr>';
            echo '<td>' . $item['id'] . '</td>';
            echo '<td>' . esc_html($item['title']) . '</td>';
            echo '<td class="' . ($item['featured'] ? 'yes' : 'no') . '">' . $featured_api . '</td>';
            echo '</tr>';
        }
        
        echo '</tbody>';
        echo '</table>';
    }
}

echo '<hr>';
echo '<p><small>💡 Si ves propiedades con "featured" = 1 en la tabla de arriba pero el API no las devuelve, hay un problema con el filtro del query.<br>';
echo 'Si NO ves ninguna propiedad con "featured" = 1, el checkbox no está guardando correctamente.</small></p>';
