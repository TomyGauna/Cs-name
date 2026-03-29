// ── Fingerprint ──────────────────────────────────────────────────────────────
async function getFingerprint() {
  const cached = localStorage.getItem('cs2_fp');
  if (cached && cached.length === 64) return cached;

  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  ctx.font = '14px Arial';
  ctx.fillText('cs2argentina🇦🇷', 2, 14);
  const canvasStr = canvas.toDataURL();

  const raw = [
    navigator.userAgent,
    navigator.language,
    Intl.DateTimeFormat().resolvedOptions().timeZone,
    `${screen.width}x${screen.height}x${screen.colorDepth}`,
    canvasStr,
  ].join('||');

  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw));
  const fp = Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
  localStorage.setItem('cs2_fp', fp);
  return fp;
}

// ── State ─────────────────────────────────────────────────────────────────────
let state = {
  maps: [],
  selectedMap: null,
  positions: [],
  activePosition: null,
  fingerprint: null,
};

// ── DOM refs ──────────────────────────────────────────────────────────────────
const mapSelector   = document.getElementById('map-selector');
const mapWrapper    = document.getElementById('map-wrapper');
const mapImg        = document.getElementById('map-img');
const hotspotLayer  = document.getElementById('hotspot-layer');
const dismissOverlay = document.getElementById('dismiss-overlay');
const calloutPanel  = document.getElementById('callout-panel');
const topCalloutName = document.getElementById('top-callout-name');
const calloutList   = document.getElementById('callout-list');
const backBtn       = document.getElementById('back-btn');
const suggestInput  = document.getElementById('suggest-input');
const suggestBtn    = document.getElementById('suggest-btn');
const suggestError  = document.getElementById('suggest-error');
const mapLoading    = document.getElementById('map-loading');

// ── Zoom ──────────────────────────────────────────────────────────────────────
function applyZoom(position) {
  if (!position) {
    mapWrapper.style.transform = 'scale(1) translate(0%, 0%)';
    return;
  }
  const { zoom_x, zoom_y, zoom_scale } = position;
  const tx = (50 - zoom_x) / zoom_scale;
  const ty = (50 - zoom_y) / zoom_scale;
  mapWrapper.style.transform = `scale(${zoom_scale}) translate(${tx}%, ${ty}%)`;
}

// ── Render hotspots ───────────────────────────────────────────────────────────
function renderHotspots() {
  hotspotLayer.innerHTML = '';
  state.positions.forEach(pos => {
    const btn = document.createElement('button');
    btn.className = 'hotspot' + (state.activePosition?.id === pos.id ? ' active' : '');
    btn.style.left = `${pos.x}%`;
    btn.style.top  = `${pos.y}%`;
    btn.setAttribute('aria-label', pos.top_callout?.name || pos.id);
    btn.title = pos.top_callout?.name || pos.id;
    btn.innerHTML = '<span class="hotspot-ring"></span><span class="hotspot-dot"></span>';
    btn.addEventListener('click', e => {
      e.stopPropagation();
      selectPosition(pos);
    });
    hotspotLayer.appendChild(btn);
  });
}

// ── Select position ───────────────────────────────────────────────────────────
function selectPosition(pos) {
  state.activePosition = pos;
  applyZoom(pos);
  hotspotLayer.classList.add('is-zoomed');
  dismissOverlay.classList.remove('hidden');
  renderHotspots();
  renderPanel(pos);
}

function deselectPosition() {
  state.activePosition = null;
  applyZoom(null);
  hotspotLayer.classList.remove('is-zoomed');
  dismissOverlay.classList.add('hidden');
  renderHotspots();
  calloutPanel.classList.remove('visible');
  suggestError.classList.add('hidden');
  suggestInput.value = '';
}

// ── Render callout panel ──────────────────────────────────────────────────────
function renderPanel(pos) {
  topCalloutName.textContent = pos.top_callout?.name || '(sin votos)';

  calloutList.innerHTML = '';
  pos.callouts.forEach(c => {
    const row = document.createElement('div');
    row.className = 'callout-row';
    row.dataset.calloutId = c.id;
    row.innerHTML = `
      <span class="callout-row-name">${escapeHtml(c.name)}</span>
      <div class="callout-row-right">
        <span class="vote-count">${c.votes} voto${c.votes !== 1 ? 's' : ''}</span>
        <button class="vote-btn ${c.user_voted ? 'voted' : ''}" data-id="${c.id}" aria-label="Votar ${escapeHtml(c.name)}">
          ${c.user_voted ? '★' : '☆'}
        </button>
      </div>
    `;
    calloutList.appendChild(row);
  });

  calloutList.querySelectorAll('.vote-btn').forEach(btn => {
    btn.addEventListener('click', () => castVote(Number(btn.dataset.id)));
  });

  calloutPanel.classList.add('visible');
}

// ── Vote ──────────────────────────────────────────────────────────────────────
async function castVote(calloutId) {
  try {
    const res = await fetch(`/api/callouts/${calloutId}/vote/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fingerprint: state.fingerprint }),
    });
    if (!res.ok) return;
    // Reload positions for this map (simple re-fetch)
    await loadPositions(state.selectedMap);
    // Re-render panel with updated data
    const updated = state.positions.find(p => p.id === state.activePosition.id);
    if (updated) {
      state.activePosition = updated;
      renderPanel(updated);
      renderHotspots();
    }
  } catch (err) {
    console.error('Error votando:', err);
  }
}

// ── Suggest ───────────────────────────────────────────────────────────────────
async function suggestCallout() {
  const name = suggestInput.value.trim();
  suggestError.classList.add('hidden');

  if (!name) {
    showSuggestError('Escribí un nombre primero.');
    return;
  }
  if (name.length > 100) {
    showSuggestError('El nombre no puede tener más de 100 caracteres.');
    return;
  }

  try {
    const res = await fetch(`/api/positions/${state.activePosition.id}/callouts/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, fingerprint: state.fingerprint }),
    });
    const data = await res.json();
    if (!res.ok) {
      showSuggestError(data.error || 'Error al sugerir.');
      return;
    }
    suggestInput.value = '';
    // Reload and re-render
    await loadPositions(state.selectedMap);
    const updated = state.positions.find(p => p.id === state.activePosition.id);
    if (updated) {
      state.activePosition = updated;
      renderPanel(updated);
      renderHotspots();
    }
  } catch (err) {
    showSuggestError('Error de conexión.');
  }
}

function showSuggestError(msg) {
  suggestError.textContent = msg;
  suggestError.classList.remove('hidden');
}

// ── Map selector ──────────────────────────────────────────────────────────────
function renderMapSelector() {
  mapSelector.innerHTML = '';
  state.maps.forEach(m => {
    const btn = document.createElement('button');
    btn.textContent = m.display_name;
    btn.className = `px-3 py-1 rounded text-sm font-semibold border transition-colors ${
      state.selectedMap === m.id
        ? 'bg-yellow-500 border-yellow-500 text-black'
        : 'border-zinc-700 text-zinc-400 hover:border-yellow-500 hover:text-zinc-100'
    }`;
    btn.addEventListener('click', () => {
      if (state.selectedMap !== m.id) selectMap(m.id);
    });
    mapSelector.appendChild(btn);
  });
}

// ── Load data ─────────────────────────────────────────────────────────────────
async function loadPositions(mapName) {
  const res = await fetch(`/api/maps/${mapName}/positions/?fp=${state.fingerprint}`);
  state.positions = await res.json();
}

async function selectMap(mapId) {
  deselectPosition();
  state.selectedMap = mapId;
  renderMapSelector();

  mapLoading.style.display = 'flex';
  const mapMeta = state.maps.find(m => m.id === mapId);
  mapImg.src = mapMeta.image;
  mapImg.onload = () => { mapLoading.style.display = 'none'; };
  mapImg.onerror = () => { mapLoading.textContent = 'No se pudo cargar la imagen del mapa.'; };

  await loadPositions(mapId);
  renderHotspots();
}

// ── Bootstrap ─────────────────────────────────────────────────────────────────
async function init() {
  state.fingerprint = await getFingerprint();

  const res = await fetch('/api/maps/');
  state.maps = await res.json();

  renderMapSelector();

  backBtn.addEventListener('click', deselectPosition);
  dismissOverlay.addEventListener('click', deselectPosition);
  suggestBtn.addEventListener('click', suggestCallout);
  suggestInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') suggestCallout();
  });

  if (state.maps.length > 0) {
    await selectMap(state.maps[0].id);
  }
}

// ── Util ──────────────────────────────────────────────────────────────────────
function escapeHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

init().catch(console.error);
