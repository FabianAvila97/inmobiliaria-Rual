Rual Inmobiliaria —

Este es un proyecto de una pagina web para una inmobiliaria en Mexico enfocada en propieades en la Zona Metropolitana de Gudalajara

RuAl es una empresa pequeña-mediana con al rededor de 8 años de experiencia en el ramo inmobiliario.

Este proyecto fue creado CASI en su totalidad con ayuda de la inteligencia artificial.

Diseño tecnico:

 Diseño Técnico del Proyecto - Inmobiliaria RuAl
Basándome en los archivos revisados, aquí está el diseño técnico completo:

🏗️ ARQUITECTURA GENERAL
Headless CMS con WordPress como backend y frontend estático moderno:

┌─────────────────┐      REST API       ┌──────────────────┐
│   Frontend      │ ◄──────────────────► │    WordPress     │
│   Estático      │     JSON/HTTP       │    Backend       │
│  (HTML puro)    │                     │   (Hostinger)    │
└─────────────────┘                     └──────────────────┘

 FRONTEND (Estático)
Tecnologías:
HTML5 puro (sin frameworks JS como React/Vue)
CSS3 moderno con variables CSS y diseño responsivo
Bootstrap 5.3.2 (grid system + componentes UI)
Bootstrap Icons 1.11.3 (iconografía)
Vanilla JavaScript (ES6+) para lógica e interactividad
Google Fonts - Inter (tipografía moderna)
Páginas principales:
index.html - Home con propiedades destacadas
propiedades.html - Catálogo completo con filtros
contacto.html - Formulario + grid de asesores
Características del Frontend:
✅ Estático y rápido - sin servidor Node/PHP
✅ SEO optimizado - meta tags Open Graph, Twitter Cards
✅ Google Analytics integrado (G-Q2Y79PW27R)
✅ Responsivo - mobile-first con breakpoints Bootstrap
✅ Carruseles de imágenes con swipe en móvil (Bootstrap Carousel)
✅ Lazy loading de mapas (Leaflet + OpenStreetMap)
✅ Fetch API para consumir WordPress REST API
✅ Sistema de paginación client-side
✅ Filtros avanzados (precio, tipo, recámaras, baños)

BACKEND (WordPress)
Stack:
WordPress 6.x (CMS headless)
PHP 7.4+ (lenguaje servidor)
MySQL (base de datos)
Hostinger (hosting compartido)
Tema hijo personalizado (rual-hijo)
Custom Post Types (CPTs):
propiedad - Inmuebles (casas, departamentos, terrenos)
asesor - Agentes inmobiliarios
REST API Personalizada:
Endpoint principal:

GET /wp-json/rual/v1/propiedades
Parámetros soportados:

status (venta/renta)
featured (destacadas)
per_page (12 por defecto, max 100)
page (paginación)
search (búsqueda texto)
min_price / max_price
recamaras (# habitaciones)
banos (# baños)
tipo (casa/departamento/terreno)

Endpoint asesores:
GET /wp-json/wp/v2/asesor

Custom Fields (Meta):
Para Propiedades:

price / precio - Precio
location / ubicacion - Ubicación
status - venta/renta
featured - destacada (bool)
recamaras - # habitaciones
banos / baños - # baños
estacionamiento
terreno - m² terreno
construccion - m² construcción
tipo - casa/departamento/terreno
specs - especificaciones JSON
gallery / gallery_urls - galería de imágenes
lat / lng - coordenadas mapa
orden / order - orden de aparición
ficha_tecnica - PDF ficha técnica
Para Asesores:

whatsapp - número contacto
email - correo electrónico
phone - teléfono
Archivos PHP clave:
Archivo	Función
functions.php	Configuración tema, enqueue scripts/styles
register-propiedad.php	Registro CPT propiedades + REST API
register-asesor.php	Registro CPT asesores + REST API
single-propiedad.php	Template detalle propiedad (estilo Airbnb)
archive-propiedad.php	Listado propiedades
admin-asesor-meta.php	Meta box admin para WhatsApp asesor
admin-ficha-tecnica-meta.php	Meta box admin para PDF ficha técnica
Características Backend:
✅ REST API habilitada (show_in_rest => true)
✅ Custom endpoints con filtros avanzados
✅ Normalización de datos (URLs, imágenes)
✅ Fallback multilenguaje (claves ES/EN)
✅ Meta queries optimizadas para filtrado
✅ Ordenamiento personalizado por campo orden
✅ Sanitización de datos (WhatsApp, email, precios)
✅ Soporte ACF (Advanced Custom Fields) con fallback a meta nativa

 MAPAS
Leaflet.js (librería de mapas open source)
OpenStreetMap (tiles de mapas)
Lazy loading con IntersectionObserver
Marcadores personalizados por propiedad
Popups con info de inmueble

 RESPONSIVE DESIGN
Breakpoints Bootstrap:

xs < 576px (móvil)
sm ≥ 576px
md ≥ 768px (tablet)
lg ≥ 992px (desktop)
xl ≥ 1200px
Carruseles:

Móvil: solo indicadores (puntos), swipe táctil
Desktop: flechas centradas + hover

🎨 SISTEMA DE DISEÑO
:root {
  --color-primary: #1a237e;  /* Azul rey */
  --color-accent: #ffc107;   /* Amarillo */
  --color-bg: #ffffff;       /* Fondo */
  --color-soft: #f5f7fb;     /* Gris suave */
  --shadow-sm: 0 2px 4px rgba(0,0,0,.06);
  --shadow-md: 0 6px 18px -4px rgba(15,23,42,.15);
}

 SEGURIDAD & SEO
✅ HTTPS forzado
✅ Sanitización entrada datos (PHP)
✅ Permission callbacks en REST API
✅ Canonical URLs
✅ Meta descriptions
✅ Structured data (Open Graph)
✅ Favicon optimizado
📊 ANALÍTICAS
Google Analytics 4 (G-Q2Y79PW27R)
Google Tag Manager integrado

✨ VENTAJAS DE ESTA ARQUITECTURA
✅ Velocidad - frontend estático ultra-rápido
✅ SEO - HTML renderizado, no SPA
✅ Escalabilidad - frontend en CDN, backend en Hostinger
✅ Flexibilidad - WordPress solo como CMS/API
✅ Costos - sin infraestructura Node.js/hosting caro
✅ Mantenimiento - editores usan WordPress UI familiar
