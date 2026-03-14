/* ═══════════════════════════════════════════════════════════════
   Miyraa BI  —  Shared Application JS
   API endpoints:  API_BASE + /api/<path>
   e.g. http://localhost:5000/api/dashboard/overview
═══════════════════════════════════════════════════════════════ */

// ── Auth guard ──────────────────────────────────────────────
(function() {
  const page = window.location.pathname.split('/').pop();
  if (page === 'login.html' || page === '') return;
  const token = localStorage.getItem('miyraa_admin_token');
  const exp   = parseInt(localStorage.getItem('miyraa_token_exp') || '0');
  if (!token || Date.now() > exp) {
    localStorage.removeItem('miyraa_admin_token');
    window.location.href = 'login.html';
  }
})();

// ── API helper — always prefixes /api/ ──────────────────────
const _BASE = (typeof API_BASE !== 'undefined' ? API_BASE : 'http://localhost:5000');

async function apiFetch(path) {
  const url = _BASE + '/api' + path;          // e.g. /api/dashboard/overview
  const res = await fetch(url, {
    headers: {
      'Authorization': `Bearer ${localStorage.getItem('miyraa_admin_token') || ''}`,
      'Content-Type':  'application/json',
    }
  });
  if (res.status === 401 || res.status === 403) {
    localStorage.removeItem('miyraa_admin_token');
    window.location.href = 'login.html';
    throw new Error('Unauthorized');
  }
  if (!res.ok) throw new Error(`HTTP ${res.status} — ${url}`);
  const json = await res.json();
  // unwrap {ok:true, data:{...}} envelope
  return json.data !== undefined ? json.data : json;
}

function signOut() {
  localStorage.removeItem('miyraa_admin_token');
  localStorage.removeItem('miyraa_token_exp');
  try { if (typeof firebase !== 'undefined') firebase.auth().signOut(); } catch(_) {}
  window.location.href = 'login.html';
}

// ── Sidebar active state ────────────────────────────────────
(function() {
  const page = window.location.pathname.split('/').pop().replace('.html','');
  document.querySelectorAll('.nav-item[data-p]').forEach(el => {
    if (el.dataset.p === page) el.classList.add('active');
  });
  const ae = localStorage.getItem('miyraa_admin_email') || 'Admin';
  const el = document.getElementById('adminEmail');
  const ai = document.getElementById('adminInitial');
  if (el) el.textContent = ae;
  if (ai) ai.textContent = ae[0].toUpperCase();
})();

// ── Format helpers ──────────────────────────────────────────
function fmt(n) {
  if (n == null || n === '') return '—';
  n = Number(n); if (isNaN(n)) return '—';
  if (n >= 1e9) return (n/1e9).toFixed(1)+'B';
  if (n >= 1e6) return (n/1e6).toFixed(1)+'M';
  if (n >= 1e3) return (n/1e3).toFixed(1)+'K';
  return n.toLocaleString();
}
function fmtC(n) {
  if (n == null) return '—'; n = Number(n);
  if (n >= 1e6) return '$'+(n/1e6).toFixed(2)+'M';
  if (n >= 1e3) return '$'+(n/1e3).toFixed(1)+'K';
  return '$'+n.toFixed(2);
}
function fmtDur(s) {
  s = Math.round(s||0);
  if (s < 60)   return s+'s';
  if (s < 3600) return Math.floor(s/60)+'m '+Math.floor(s%60)+'s';
  return Math.floor(s/3600)+'h '+Math.floor((s%3600)/60)+'m';
}

// ── UI helpers ──────────────────────────────────────────────
function pill(type) {
  const cls = {personal:'personal',creator:'creator',business:'business',brand:'brand',
               organization:'organization',government:'government',
               active:'active',paused:'paused',ended:'ended',draft:'draft'}[type]||'draft';
  return `<span class="pill pill-${cls}">${type||'—'}</span>`;
}
function rankNum(i) {
  const cl = i===0?'rank-1':i===1?'rank-2':i===2?'rank-3':'';
  return `<span class="rank-num ${cl}">${i+1}</span>`;
}
function progBar(pct, color='var(--primary)') {
  return `<div class="prog-wrap" style="width:70px"><div class="prog-fill" style="width:${Math.min(pct||0,100)}%;background:${color}"></div></div>`;
}
function verBadge(v) {
  return v?`<svg width="13" height="13" viewBox="0 0 20 20" fill="none" style="vertical-align:middle;margin-left:3px"><circle cx="10" cy="10" r="10" fill="#0D9488"/><path d="M6 10l2.5 2.5L14 7" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>`:'';
}

function toggleSidebar() {
  document.getElementById('sidebar')?.classList.toggle('collapsed');
  document.getElementById('topbar')?.classList.toggle('expanded');
  document.getElementById('mainContent')?.classList.toggle('expanded');
}

// ── Chart defaults ──────────────────────────────────────────
const PALETTE     = ['#7C3AED','#0D9488','#2563EB','#D97706','#E11D48','#DB2777','#059669','#EA580C','#C084FC','#14B8A6'];
const ACCT_COLORS = {personal:'#2563EB',creator:'#DB2777',business:'#0D9488',brand:'#D97706',organization:'#059669',government:'#E11D48'};

if (typeof Chart !== 'undefined') {
  Chart.defaults.color        = '#78716C';
  Chart.defaults.font.family  = "'Inter',sans-serif";
  Chart.defaults.font.size    = 11;
  Chart.defaults.plugins.tooltip.backgroundColor = '#1C1917';
  Chart.defaults.plugins.tooltip.padding         = 10;
  Chart.defaults.plugins.tooltip.titleFont = {family:"'Outfit',sans-serif",weight:'700',size:12};
  Chart.defaults.plugins.legend.display   = false;
}
function cdBase() {
  return {responsive:true, maintainAspectRatio:false, plugins:{legend:{display:false}}};
}
function makeGradient(ctx, hex, h=220) {
  const g = ctx.createLinearGradient(0,0,0,h);
  g.addColorStop(0,hex+'40'); g.addColorStop(1,hex+'00');
  return g;
}
function destroyChart(charts, id) {
  if (charts[id]) { charts[id].destroy(); delete charts[id]; }
}

// ── Realtime polling ────────────────────────────────────────
let _rtTimer = null;
function startRealtime(cb, ms=10000) {
  stopRealtime();
  async function poll() {
    try { cb(await apiFetch('/realtime/metrics')); } catch(_) {}
  }
  poll(); _rtTimer = setInterval(poll, ms);
}
function stopRealtime() { if (_rtTimer) { clearInterval(_rtTimer); _rtTimer=null; } }

// ── Realtime pills (topbar) ─────────────────────────────────
function initRTPills() {
  startRealtime(function(d) {
    const el = document.getElementById('rtPills');
    if (!el) return;
    el.innerHTML = `
      <div class="kpi-pill"><span class="kpi-pill-label">Active</span><span class="kpi-pill-value" style="color:var(--green)">${fmt(d.active_24h)}</span></div>
      <div class="kpi-pill-divider"></div>
      <div class="kpi-pill"><span class="kpi-pill-label">Live Calls</span><span class="kpi-pill-value" style="color:var(--teal)">${fmt(d.live_calls)}</span></div>
      <div class="kpi-pill-divider"></div>
      <div class="kpi-pill"><span class="kpi-pill-label">Emotions/h</span><span class="kpi-pill-value" style="color:var(--primary)">${fmt(d.emotions_1h)}</span></div>`;
  }, 10000);
}

// ── Export ──────────────────────────────────────────────────
function exportData(dataset, format='csv') {
  const token = localStorage.getItem('miyraa_admin_token') || '';
  const url   = `${_BASE}/api/export/${dataset}?format=${format}`;
  fetch(url, {headers:{Authorization:`Bearer ${token}`}})
    .then(r => { if (!r.ok) throw new Error('Export failed'); return r.blob(); })
    .then(blob => {
      const ext = format==='excel'?'xlsx':'csv';
      const a   = document.createElement('a');
      a.href    = URL.createObjectURL(blob);
      a.download= `miyraa_${dataset}_${new Date().toISOString().slice(0,10)}.${ext}`;
      a.click(); URL.revokeObjectURL(a.href);
    })
    .catch(e => alert('Export error: '+e.message));
}

// ── Alert badge ─────────────────────────────────────────────
async function loadAlertsBadge() {
  try {
    const d = await apiFetch('/safety/alerts');
    const c = d.count || 0;
    const el = document.getElementById('alertsBadge');
    if (el && c > 0) { el.textContent = c; el.style.display = 'flex'; }
  } catch(_) {}
}

// ── KPI card builder ────────────────────────────────────────
function buildKpiCard(c) {
  return `<div class="kpi-card fade-in" style="--kpi-color:${c.color}">
    <div class="kpi-top">
      <div class="kpi-icon" style="background:${c.bg}">${c.icon}</div>
      ${c.trend ? `<div class="kpi-trend ${c.up===false?'trend-down':'trend-up'}">${c.trend}</div>` : '<div></div>'}
    </div>
    <div class="kpi-value" style="color:${c.color}">${c.value}</div>
    <div class="kpi-label">${c.label}</div>
    <div class="kpi-sub">${c.sub||''}</div>
  </div>`;
}

// ── Init all shared page features ───────────────────────────
window.addEventListener('DOMContentLoaded', function() {
  try { firebase.initializeApp(FIREBASE_CONFIG); } catch(_) {}
  initRTPills();
  loadAlertsBadge();
  const btn = document.getElementById('refreshBtn');
  if (btn) btn.addEventListener('click', function() {
    if (typeof loadAll === 'function') loadAll();
  });
});
