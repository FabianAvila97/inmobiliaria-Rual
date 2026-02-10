// Centraliza la URL base de la API de WordPress y el número de WhatsApp
// Cambia solo estas líneas al migrar a producción
(function(){
  const currentHost = window.location.hostname;
  const currentProto = window.location.protocol;
  const DEFAULT_PORT = '8881'; // ajusta si tu WP corre en otro puerto

  // Base inicial (si no está definida, usamos el host actual con el puerto de WP)
  let base = window.RUAL_API_BASE || `${currentProto}//${currentHost}:${DEFAULT_PORT}`;

  // Si la base apunta a localhost, pero estamos accediendo desde otra IP/host (móvil en la red),
  // reemplazamos el hostname por el actual para que sea alcanzable desde el móvil.
  try{
    const u = new URL(base);
    const isLocalBase = /^(localhost|127\.0\.0\.1)$/i.test(u.hostname);
    const isCurrentLocal = /^(localhost|127\.0\.0\.1)$/i.test(currentHost);
    if(isLocalBase && !isCurrentLocal){
      u.hostname = currentHost; // mantiene protocolo y puerto original de base
      base = u.toString();
    }
  }catch(e){
    // Fallback simple si base no era una URL válida
    if(base.includes('localhost') && !/^(localhost|127\.0\.0\.1)$/i.test(currentHost)){
      base = base.replace('localhost', currentHost);
    }
  }

  // Normaliza sin slash final
  // Default to WordPress installation under /wp
  window.RUAL_API_BASE = window.RUAL_API_BASE || 'https://inmobiliariarual.com/wp';
  // Número fijo de WhatsApp en formato wa.me (sin espacios, con lada)
  window.RUAL_WA = window.RUAL_WA || '523313089360';
})();
