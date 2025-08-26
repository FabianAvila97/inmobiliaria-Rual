// Centraliza la URL base de la API de WordPress y el número de WhatsApp
// Cambia solo estas líneas al migrar a producción
(function(){
  // API Base
  window.RUAL_API_BASE = window.RUAL_API_BASE || 'http://localhost:8881';
  // Número fijo de WhatsApp en formato wa.me (sin espacios, con lada)
  window.RUAL_WA = window.RUAL_WA || '523313089360';
})();
