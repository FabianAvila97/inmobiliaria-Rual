/* ═══════════════════════════════════════════════
   Property Pipeline — Dashboard Logic
   ═══════════════════════════════════════════════ */

const API = '/api';

// Estado global
let state = {
  localImages: [],
  featuredIndex: 0,
  structuredData: {},
  facebookUrl: '',
};

// ─── Helpers ────────────────────────────────────

function $(id) { return document.getElementById(id); }

function show(id) { $(id).style.display = ''; }
function hide(id) { $(id).style.display = 'none'; }

function setBadge(text, type = '') {
  const badge = $('statusBadge');
  badge.textContent = text;
  badge.className = 'badge' + (type ? ' ' + type : '');
}

function setProgress(pct, text) {
  $('progressFill').style.width = (pct * 100) + '%';
  $('progressText').textContent = text;
}

function showError(msg) {
  const box = $('errorBox');
  box.textContent = msg;
  show('errorBox');
}

function hideError() { hide('errorBox'); }

// ─── Step 1: Process URL ────────────────────────

async function processUrl() {
  const url = $('fbUrl').value.trim();
  if (!url) {
    showError('Ingresa una URL de Facebook');
    return;
  }
  if (!url.includes('facebook.com') && !url.includes('fb.com')) {
    showError('La URL debe ser de Facebook (facebook.com)');
    return;
  }

  hideError();
  hide('step2');
  hide('step3');
  show('progressContainer');

  const btn = $('btnProcess');
  btn.disabled = true;
  setBadge('Procesando...', 'processing');

  setProgress(0.1, 'Conectando con Facebook...');

  // Poll status mientras se procesa
  const pollInterval = setInterval(async () => {
    try {
      const res = await fetch(`${API}/status`);
      const data = await res.json();
      setProgress(data.progress, data.message);
    } catch (e) { /* ignore */ }
  }, 1500);

  try {
    const res = await fetch(`${API}/scrape`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ facebook_url: url }),
    });

    clearInterval(pollInterval);

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Error procesando la URL');
    }

    const data = await res.json();
    setProgress(1.0, '¡Procesado!');
    setBadge('Preview listo');

    // Guardar estado
    state.localImages = data.local_images || [];
    state.structuredData = data.structured_data || {};
    state.facebookUrl = url;

    // Rellenar preview
    populatePreview(data);
    show('step2');

  } catch (err) {
    clearInterval(pollInterval);
    showError(err.message);
    setBadge('Error', 'error');
    setProgress(0, 'Error');
  } finally {
    btn.disabled = false;
  }
}

// ─── Step 2: Preview ────────────────────────────

function populatePreview(data) {
  // Título
  $('editTitle').value = data.title || '';
  updateCharCount('editTitle', 'titleCount');

  // Descripción
  $('editDescription').value = data.description || '';

  // Meta
  $('editMeta').value = data.meta_description || '';
  updateCharCount('editMeta', 'metaCount');

  // Campos estructurados
  renderStructuredFields(data.structured_data);

  // Galería
  renderGallery(data.local_images);

  // Info
  const info = [];
  if (data.ai_provider) info.push(`IA: ${data.ai_provider} (${data.ai_model})`);
  if (data.tokens_used) info.push(`Tokens: ${data.tokens_used.toLocaleString()}`);
  if (data.confidence) info.push(`Confianza scraping: ${data.confidence}`);
  if (data.duration_seconds) info.push(`Tiempo: ${data.duration_seconds}s`);
  $('infoBar').innerHTML = `<i class="bi bi-info-circle"></i> ${info.join(' · ')}`;
}

const FIELD_LABELS = {
  precio: { label: 'Precio', icon: 'bi-currency-dollar', type: 'text' },
  tipo: { label: 'Tipo', icon: 'bi-tag', type: 'select', options: ['venta', 'renta', 'traspaso', 'desconocido'] },
  recamaras: { label: 'Recámaras', icon: 'bi-door-open', type: 'number' },
  banos: { label: 'Baños', icon: 'bi-droplet', type: 'number' },
  estacionamientos: { label: 'Estacionamientos', icon: 'bi-car-front', type: 'number' },
  metros_construccion: { label: 'm² Construcción', icon: 'bi-rulers', type: 'text' },
  metros_terreno: { label: 'm² Terreno', icon: 'bi-bounding-box', type: 'text' },
  ubicacion: { label: 'Ubicación', icon: 'bi-geo-alt', type: 'text' },
  colonia: { label: 'Colonia', icon: 'bi-pin-map', type: 'text' },
};

function renderStructuredFields(data) {
  const container = $('structuredFields');
  container.innerHTML = '';

  for (const [key, config] of Object.entries(FIELD_LABELS)) {
    const value = data[key] ?? '';
    const group = document.createElement('div');
    group.className = 'form-group';

    let inputHTML;
    if (config.type === 'select') {
      const options = config.options.map(o =>
        `<option value="${o}" ${o === value ? 'selected' : ''}>${o}</option>`
      ).join('');
      inputHTML = `<select id="field_${key}" data-field="${key}">${options}</select>`;
    } else {
      inputHTML = `<input type="${config.type}" id="field_${key}" data-field="${key}" value="${value || ''}">`;
    }

    group.innerHTML = `
      <label for="field_${key}">
        <i class="bi ${config.icon}"></i> ${config.label}
      </label>
      ${inputHTML}
    `;
    container.appendChild(group);
  }
}

function renderGallery(images) {
  const gallery = $('gallery');
  gallery.innerHTML = '';
  $('imgCount').textContent = images.length;
  state.featuredIndex = 0;

  images.forEach((imgPath, idx) => {
    // Convertir path local a URL servida
    const parts = imgPath.split('/assets/');
    const assetPath = parts.length > 1 ? parts[1] : imgPath;
    const imgUrl = `/assets/${assetPath}`;

    const item = document.createElement('div');
    item.className = 'gallery-item' + (idx === 0 ? ' featured' : '');
    item.onclick = () => selectFeatured(idx);
    item.innerHTML = `
      <img src="${imgUrl}" alt="Imagen ${idx + 1}" loading="lazy">
      ${idx === 0 ? '<span class="featured-badge">⭐ Destacada</span>' : ''}
    `;
    gallery.appendChild(item);
  });
}

function selectFeatured(idx) {
  state.featuredIndex = idx;
  const items = document.querySelectorAll('.gallery-item');
  items.forEach((item, i) => {
    item.className = 'gallery-item' + (i === idx ? ' featured' : '');
    const badge = item.querySelector('.featured-badge');
    if (badge) badge.remove();
    if (i === idx) {
      const span = document.createElement('span');
      span.className = 'featured-badge';
      span.textContent = '⭐ Destacada';
      item.appendChild(span);
    }
  });
}

// ─── Step 3: Create Draft ───────────────────────

async function createDraft() {
  const btn = $('btnPublish');
  btn.disabled = true;
  setBadge('Publicando...', 'processing');

  // Recolectar datos editados
  const structuredData = {};
  for (const key of Object.keys(FIELD_LABELS)) {
    const el = document.getElementById(`field_${key}`);
    if (el) {
      let val = el.value;
      if (FIELD_LABELS[key].type === 'number' && val) val = parseInt(val, 10);
      if (val !== '' && val !== null && val !== undefined) {
        structuredData[key] = val;
      }
    }
  }

  const payload = {
    title: $('editTitle').value,
    description: $('editDescription').value,
    meta_description: $('editMeta').value,
    structured_data: structuredData,
    local_images: state.localImages,
    featured_image_index: state.featuredIndex,
    facebook_url: state.facebookUrl,
  };

  try {
    const res = await fetch(`${API}/publish`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Error creando el draft');
    }

    const data = await res.json();

    if (data.dry_run) {
      setBadge('Dry Run');
      showError('Modo Dry Run activo. No se creó nada en WordPress. Desactiva DRY_RUN=false en .env');
      btn.disabled = false;
      return;
    }

    // Mostrar resultado
    const links = $('resultLinks');
    links.innerHTML = '';
    if (data.edit_url) {
      links.innerHTML += `<a href="${data.edit_url}" target="_blank"><i class="bi bi-pencil-square"></i> Editar en WordPress</a>`;
    }
    if (data.preview_url) {
      links.innerHTML += `<a href="${data.preview_url}" target="_blank"><i class="bi bi-eye"></i> Vista previa</a>`;
    }
    if (data.post_id) {
      links.innerHTML += `<span style="color:#64748b;font-size:0.8rem;">Post ID: ${data.post_id}</span>`;
    }

    hide('step2');
    show('step3');
    setBadge('Draft creado', '');

  } catch (err) {
    showError(err.message);
    setBadge('Error', 'error');
  } finally {
    btn.disabled = false;
  }
}

// ─── Utils ──────────────────────────────────────

function resetPipeline() {
  $('fbUrl').value = '';
  hide('step2');
  hide('step3');
  hide('progressContainer');
  hideError();
  setBadge('Listo');
  state = { localImages: [], featuredIndex: 0, structuredData: {}, facebookUrl: '' };
}

function updateCharCount(inputId, countId) {
  const len = $(inputId).value.length;
  $(countId).textContent = len;
}

// Event listeners
document.addEventListener('DOMContentLoaded', () => {
  $('editTitle')?.addEventListener('input', () => updateCharCount('editTitle', 'titleCount'));
  $('editMeta')?.addEventListener('input', () => updateCharCount('editMeta', 'metaCount'));

  // Enter en el input de URL
  $('fbUrl')?.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') processUrl();
  });
});
