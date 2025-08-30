# Guía de migración: De WP Studio/local a WordPress en Hostinger (2025-08-29)

Esta guía te lleva paso a paso para migrar tu sitio WordPress (WP Studio/local) al hosting de Hostinger, asegurando que tu inmobiliaria quede centralizada, rápida y segura.

---

## 1. Pre-requisitos
- Acceso a tu WP Studio (o instalación local) como administrador.
- Acceso al panel de Hostinger (hPanel) y dominio apuntado/listo.
- Acceso a tu correo (para recibir confirmaciones de Hostinger).
- Plugin recomendado: **All-in-One WP Migration** (gratis) o **Duplicator** (alternativa).

---

## 2. Respaldar y exportar tu WordPress actual

### A) Instala el plugin All-in-One WP Migration
1. Entra a tu WP Studio (https://tusitio.wpstudio.site/wp-admin o local).
2. Ve a **Plugins > Añadir nuevo**.
3. Busca "All-in-One WP Migration" e instálalo.
4. Actívalo.

### B) Exporta tu sitio
1. Ve a **All-in-One WP Migration > Exportar**.
2. Elige **Exportar a archivo**.
3. Espera a que termine y descarga el archivo `.wpress` generado.

---

## 3. Prepara tu hosting en Hostinger

### A) Instala WordPress en Hostinger
1. Entra a tu hPanel de Hostinger.
2. Ve a **Sitios web > Crear o migrar sitio**.
3. Elige **Instalar WordPress** y sigue el asistente (usuario, contraseña, dominio).
4. Espera a que termine y accede a tu nuevo WP-Admin (https://tudominio.com/wp-admin).

### B) Instala el plugin All-in-One WP Migration en Hostinger
1. Ve a **Plugins > Añadir nuevo**.
2. Busca "All-in-One WP Migration" e instálalo.
3. Actívalo.

---

## 4. Importa tu sitio en Hostinger
1. Ve a **All-in-One WP Migration > Importar**.
2. Sube el archivo `.wpress` que descargaste.
3. Espera a que termine (puede tardar según el tamaño del sitio).
4. Si te pide actualizar los enlaces permanentes, hazlo en **Ajustes > Enlaces permanentes > Guardar cambios**.
5. Revisa que todo funcione: páginas, imágenes, plugins, usuarios.

---

## 5. Ajustes post-migración

### A) Cambia la base URL de la API en tu frontend
- Edita `assets/js/api-config.js` y pon la URL de tu nuevo WordPress, por ejemplo:
  ```js
  window.RUAL_API_BASE = 'https://tudominio.com';
  ```
- Haz deploy de tu frontend si es necesario.

### B) Revisa imágenes y enlaces
- Asegúrate de que todas las imágenes cargan (si alguna apunta a localhost, corrígela en la base de datos o vuelve a subirla).

### C) Instala y activa plugins clave
- **Advanced Custom Fields (ACF)**
- **UpdraftPlus** (backups)
- **Yoast SEO** o **RankMath**
- **WP Super Cache** o **LiteSpeed Cache**
- **Smush** o **ShortPixel** (optimización de imágenes)

### D) Seguridad y rendimiento
- Activa SSL en Hostinger (hPanel > SSL > Activar en tu dominio).
- Activa backups automáticos (hPanel > Backups).
- Activa CDN gratis si lo deseas (hPanel > CDN).

### E) CORS (si tu frontend está en otro dominio)
- Añade cabecera `Access-Control-Allow-Origin` en tu tema hijo o usa plugin de CORS.

---

## 6. Pruebas finales
- Accede a tu sitio desde varios dispositivos y verifica:
  - URLs de propiedades y páginas cargan bien.
  - Imágenes y galerías se ven correctamente.
  - El frontend consume la API de tu nuevo dominio.
  - WhatsApp, filtros y carrousels funcionan.
- Haz pruebas de contacto y formularios.

---

## 7. Checklist de migración
- [ ] Exportaste el sitio desde WP Studio/local
- [ ] Instalaste WordPress en Hostinger
- [ ] Importaste el backup con All-in-One WP Migration
- [ ] Cambiaste la base URL de la API en el frontend
- [ ] Probaste imágenes, enlaces y funcionalidades
- [ ] Activaste SSL y backups
- [ ] Instalaste plugins clave (ACF, SEO, caché, imágenes)
- [ ] Configuraste CORS si aplica

---

## 8. Notas y tips
- Si tu backup pesa más de 512MB, puedes usar el plugin "All-in-One WP Migration File Extension" para aumentar el límite de subida temporalmente.
- Si tienes problemas con imágenes rotas, usa el plugin "Better Search Replace" para cambiar rutas antiguas por las nuevas.
- Si necesitas migrar solo contenido (sin plugins/temas), puedes usar la herramienta de exportar/importar de WordPress nativa.
- Hostinger ofrece migración gratuita: puedes pedirla desde el hPanel si prefieres que ellos lo hagan.

---

¿Necesitas pasos para migrar solo la base de datos, o tienes plugins/campos personalizados especiales? Avísame para personalizar la guía.
