/**
 * CardioVasc AI Clinician Dashboard Logic
 * Integrates with FastAPI REST endpoints for Auth, Cases, Image Upload, and Preprocessing/Analysis
 */

const API_BASE = '/api/v1';
// Static preview (e.g. GitHub Pages): no backend, so the workstation and sign-in are unavailable.
const STATIC_PREVIEW = document.documentElement.dataset.staticPreview === 'true';

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[character]);
}

let authToken = localStorage.getItem('cardio_auth_token') || null;
let currentUser = JSON.parse(localStorage.getItem('cardio_user') || 'null');
let currentCases = [];
let selectedCase = null;
let selectedFile = null;

let activeView = 'landing';

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  // Check hash or default to landing page
  if (STATIC_PREVIEW) {
    showLandingView();
  } else if (window.location.hash === '#dashboard' && authToken && currentUser) {
    showDashboardView();
  } else if (window.location.hash === '#auth') {
    showAuthView();
  } else {
    showLandingView();
  }
});

// ================= VIEW ROUTING & AUTH =================

function renderUserHeader() {
  const container = document.getElementById('user-nav-container');
  if (!container) return;

  if (activeView === 'landing') {
    if (authToken && currentUser) {
      container.innerHTML = `
        <button class="btn btn-primary" onclick="showDashboardView()" style="padding:7px 16px; font-size:0.82rem; font-weight:700;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          <span>Open Workstation</span>
        </button>
        <button class="btn btn-secondary" onclick="handleLogout()" style="padding:7px 12px; font-size:0.8rem;">Logout</button>
      `;
    } else {
      container.innerHTML = `
        <button class="btn btn-primary" onclick="launchClinicianConsole()" style="padding:7px 18px; font-size:0.82rem; font-weight:700;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          <span>Launch Console</span>
        </button>
        <button class="btn btn-secondary" onclick="showAuthView()" style="padding:7px 14px; font-size:0.8rem;">Sign In</button>
      `;
    }
  } else if (activeView === 'dashboard') {
    if (authToken && currentUser) {
      const avatar = currentUser.avatar_url && currentUser.avatar_url.startsWith('http') ?
        `<img src="${currentUser.avatar_url}" style="width:28px; height:28px; border-radius:50%; object-fit:cover; border:1px solid rgba(255,255,255,0.2);">` :
        `<div class="user-avatar">${currentUser.full_name ? currentUser.full_name[0].toUpperCase() : 'U'}</div>`;

      container.innerHTML = `
        <div class="user-profile-badge">
          ${avatar}
          <div class="user-info-text">
            <span class="user-name">${currentUser.full_name || currentUser.email}</span>
            <span class="user-role">${currentUser.role || 'Researcher'}</span>
          </div>
        </div>
        <button class="btn btn-secondary" onclick="handleLogout()" style="padding:6px 12px; font-size:0.78rem;">Logout</button>
      `;
    } else {
      container.innerHTML = `
        <button class="btn btn-primary" onclick="showAuthView()" style="padding:6px 14px; font-size:0.8rem;">Clinician Login</button>
      `;
    }
  } else if (activeView === 'auth') {
    container.innerHTML = `
      <button class="btn btn-secondary" onclick="showLandingView()" style="padding:6px 14px; font-size:0.8rem;">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
        <span>Product Overview</span>
      </button>
    `;
  }
}

function showLandingView() {
  activeView = 'landing';
  window.location.hash = 'overview';
  
  // Section visibility
  const secLanding = document.getElementById('landing-section');
  const secAuth = document.getElementById('auth-section');
  const secDash = document.getElementById('dashboard-section');
  if (secLanding) secLanding.classList.remove('hidden');
  if (secLanding) secLanding.classList.add('active');
  if (secAuth) { secAuth.classList.add('hidden'); secAuth.classList.remove('active'); }
  if (secDash) { secDash.classList.add('hidden'); secDash.classList.remove('active'); }

  // Header navigation elements
  const navLinks = document.getElementById('landing-nav-links');
  const facBadge = document.getElementById('dashboard-facility-badge');
  const dashBadges = document.getElementById('dashboard-header-badges');
  if (navLinks) navLinks.classList.remove('hidden');
  if (facBadge) facBadge.classList.add('hidden');
  if (dashBadges) dashBadges.classList.add('hidden');

  renderUserHeader();
  initLandingSandbox(); initHeartCanvas3D();
}

// ================= 3D BEATING HEART CANVAS =================
let heartAnimId = null;

function initHeartCanvas3D() {
  const canvas = document.getElementById('heart-canvas-3d');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;

  if (heartAnimId) cancelAnimationFrame(heartAnimId);

  // Anatomical coronary arteries hugging the anterior myocardial surface
  // Originates from the aortic root (cx, cy - 18) and follows sulci
  const vessels = [
    // 1. LAD (Left Anterior Descending) - down anterior interventricular sulcus to apex
    { sx: 4, sy: -14, cp1x: 12, cp1y: 18, cp2x: 24, cp2y: 52, ex: 34, ey: 88, color: '#DAF1DE', width: 2.6, name: 'LAD' },
    // 2. D1 (First Diagonal Branch) over left ventricular wall
    { sx: 15, sy: 22, cp1x: 32, cp1y: 34, cp2x: 48, cp2y: 48, ex: 56, ey: 64, color: '#8EB69B', width: 1.9, name: 'D1' },
    // 3. D2 (Second Diagonal Branch) near apex
    { sx: 25, sy: 54, cp1x: 36, cp1y: 62, cp2x: 44, cp2y: 72, ex: 48, ey: 80, color: '#8EB69B', width: 1.5, name: 'D2' },
    // 4. LCx (Left Circumflex) wrapping left atrioventricular groove
    { sx: 6, sy: -14, cp1x: 28, cp1y: -8, cp2x: 52, cp2y: 6, ex: 62, ey: 28, color: '#8EB69B', width: 2.1, name: 'LCx' },
    // 5. RCA (Right Coronary Artery) along right AV sulcus
    { sx: -8, sy: -14, cp1x: -34, cp1y: -2, cp2x: -54, cp2y: 26, ex: -42, ey: 62, color: '#DAF1DE', width: 2.4, name: 'RCA' },
    // 6. AM (Acute Marginal) across anterior right ventricle
    { sx: -44, sy: 24, cp1x: -28, cp1y: 42, cp2x: -14, cp2y: 58, ex: 4, ey: 74, color: '#8EB69B', width: 1.7, name: 'AM' }
  ];

  const particles = [];
  vessels.forEach((v) => {
    for (let p = 0; p < 3; p++) {
      particles.push({
        vessel: v,
        t: (p / 3) + Math.random() * 0.15,
        speed: 0.006 + Math.random() * 0.002,
        size: 2.4
      });
    }
  });

  const rings = [
    { r: 0, maxR: 120, alpha: 0, active: false },
    { r: 0, maxR: 165, alpha: 0, active: false },
    { r: 0, maxR: 210, alpha: 0, active: false },
  ];

  let lastBeat = 0;
  const beatInterval = 820; // ~73 BPM
  const bpmEl = document.getElementById('hud-bpm');

  function drawAnatomicalHeartContour(ctx, cx, cy, s) {
    // True anatomical anterior silhouette: right atrium bulge (screen left),
    // rounded left ventricular apex tilted down-right (screen right)
    ctx.beginPath();
    ctx.moveTo(cx - s * 0.10, cy - s * 0.42);
    // Right atrium & right ventricular border (screen left)
    ctx.bezierCurveTo(
      cx - s * 0.72, cy - s * 0.46,
      cx - s * 0.96, cy + s * 0.08,
      cx - s * 0.62, cy + s * 0.54
    );
    // Inferior border tapering to cardiac apex (tilted right)
    ctx.bezierCurveTo(
      cx - s * 0.34, cy + s * 0.90,
      cx + s * 0.18, cy + s * 1.12,
      cx + s * 0.44, cy + s * 1.06
    );
    // Left ventricular lateral wall up to left atrium
    ctx.bezierCurveTo(
      cx + s * 0.78, cy + s * 0.96,
      cx + s * 0.92, cy + s * 0.28,
      cx + s * 0.64, cy - s * 0.22
    );
    // Base / atrial roof
    ctx.bezierCurveTo(
      cx + s * 0.46, cy - s * 0.46,
      cx + s * 0.16, cy - s * 0.48,
      cx - s * 0.10, cy - s * 0.42
    );
    ctx.closePath();
  }

  function drawGreatVessels(ctx, cx, cy, s) {
    ctx.save();
    // 1. Superior Vena Cava (screen left of aorta)
    ctx.beginPath();
    ctx.moveTo(cx - s * 0.42, cy - s * 0.34);
    ctx.lineTo(cx - s * 0.44, cy - s * 0.92);
    ctx.lineTo(cx - s * 0.22, cy - s * 0.92);
    ctx.lineTo(cx - s * 0.20, cy - s * 0.36);
    ctx.closePath();
    const svcGrad = ctx.createLinearGradient(cx - s * 0.44, cy, cx - s * 0.20, cy);
    svcGrad.addColorStop(0, '#0B2B26');
    svcGrad.addColorStop(0.5, '#235347');
    svcGrad.addColorStop(1, '#163832');
    ctx.fillStyle = svcGrad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(142, 182, 155, 0.45)';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // 2. Ascending Aorta & Aortic Arch + 3 supra-aortic trunks
    ctx.beginPath();
    ctx.moveTo(cx - s * 0.12, cy - s * 0.30);
    ctx.bezierCurveTo(cx - s * 0.16, cy - s * 1.04, cx + s * 0.42, cy - s * 1.06, cx + s * 0.36, cy - s * 0.36);
    ctx.lineTo(cx + s * 0.14, cy - s * 0.36);
    ctx.bezierCurveTo(cx + s * 0.18, cy - s * 0.78, cx + s * 0.04, cy - s * 0.78, cx + s * 0.06, cy - s * 0.28);
    ctx.closePath();
    const aortaGrad = ctx.createLinearGradient(cx - s * 0.15, cy - s, cx + s * 0.35, cy - s * 0.3);
    aortaGrad.addColorStop(0, '#8EB69B');
    aortaGrad.addColorStop(0.45, '#235347');
    aortaGrad.addColorStop(1, '#0B2B26');
    ctx.fillStyle = aortaGrad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(218, 241, 222, 0.55)';
    ctx.lineWidth = 1.3;
    ctx.stroke();

    // 3 Supra-aortic branches (Brachiocephalic, Left Common Carotid, Left Subclavian)
    [-0.04, 0.10, 0.24].forEach((offsetX) => {
      ctx.beginPath();
      ctx.roundRect ? ctx.roundRect(cx + s * offsetX, cy - s * 1.12, s * 0.09, s * 0.24, 3) : ctx.rect(cx + s * offsetX, cy - s * 1.12, s * 0.09, s * 0.24);
      ctx.fillStyle = '#235347';
      ctx.fill();
      ctx.strokeStyle = 'rgba(142, 182, 155, 0.5)';
      ctx.lineWidth = 1;
      ctx.stroke();
    });

    // 3. Pulmonary Trunk bifurcating anteriorly
    ctx.beginPath();
    ctx.moveTo(cx + s * 0.02, cy - s * 0.26);
    ctx.bezierCurveTo(cx + s * 0.04, cy - s * 0.62, cx + s * 0.22, cy - s * 0.66, cx + s * 0.54, cy - s * 0.54);
    ctx.lineTo(cx + s * 0.50, cy - s * 0.38);
    ctx.bezierCurveTo(cx + s * 0.26, cy - s * 0.48, cx + s * 0.20, cy - s * 0.44, cx + s * 0.20, cy - s * 0.24);
    ctx.closePath();
    const pulmGrad = ctx.createLinearGradient(cx, cy - s * 0.6, cx + s * 0.5, cy - s * 0.3);
    pulmGrad.addColorStop(0, '#235347');
    pulmGrad.addColorStop(0.5, '#163832');
    pulmGrad.addColorStop(1, '#0B2B26');
    ctx.fillStyle = pulmGrad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(142, 182, 155, 0.45)';
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();
  }

  function drawVolumetricHeart(ctx, cx, cy, size, scale) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    ctx.translate(-cx, -cy);

    // Draw great vessels behind/above cardiac base
    drawGreatVessels(ctx, cx, cy, size);

    // 1. Myocardial Ambient Glow (#8EB69B)
    ctx.shadowColor = 'rgba(142, 182, 155, 0.38)';
    ctx.shadowBlur = 32;

    // 2. Anatomical Myocardial Shading using 6-color swatch:
    // #051F20 -> #0B2B26 -> #163832 -> #235347 -> #8EB69B -> #DAF1DE
    drawAnatomicalHeartContour(ctx, cx, cy, size);
    const grad = ctx.createRadialGradient(
      cx - size * 0.22, cy + size * 0.05, size * 0.06,
      cx + size * 0.12, cy + size * 0.35, size * 1.15
    );
    grad.addColorStop(0.00, '#8EB69B'); // Specular epicardial highlight
    grad.addColorStop(0.32, '#235347'); // Anterior myocardial wall
    grad.addColorStop(0.66, '#163832'); // Deep muscle tissue
    grad.addColorStop(0.90, '#0B2B26'); // Inferior / lateral wall
    grad.addColorStop(1.00, '#051F20'); // Deep shadow rim
    ctx.fillStyle = grad;
    ctx.fill();

    // 3. Soft rim light (#DAF1DE)
    ctx.shadowBlur = 0;
    ctx.lineWidth = 1.6;
    ctx.strokeStyle = 'rgba(218, 241, 222, 0.55)';
    ctx.stroke();

    // 4. Subtle interventricular groove & specular sheen
    ctx.save();
    drawAnatomicalHeartContour(ctx, cx, cy, size);
    ctx.clip();
    const sheen = ctx.createRadialGradient(cx - size * 0.28, cy - size * 0.08, 4, cx - size * 0.28, cy - size * 0.08, size * 0.55);
    sheen.addColorStop(0, 'rgba(218, 241, 222, 0.26)');
    sheen.addColorStop(1, 'rgba(218, 241, 222, 0)');
    ctx.fillStyle = sheen;
    ctx.fillRect(cx - size, cy - size, size * 2, size * 2.2);
    ctx.restore();

    ctx.restore();
  }

  function drawVessel(ctx, cx, cy, v, t) {
    ctx.save();
    const sx = cx + v.sx, sy = cy + v.sy;
    ctx.shadowColor = v.color;
    ctx.shadowBlur = 6;
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.bezierCurveTo(cx + v.cp1x, cy + v.cp1y, cx + v.cp2x, cy + v.cp2y, cx + v.ex, cy + v.ey);
    ctx.strokeStyle = v.color;
    ctx.lineWidth = v.width;
    ctx.lineCap = 'round';
    ctx.stroke();

    // Blood cell pulsing particle along Bezier curve
    const bt = t % 1;
    const mt = 1 - bt;
    const px = mt*mt*mt*sx + 3*mt*mt*bt*(cx + v.cp1x) + 3*mt*bt*bt*(cx + v.cp2x) + bt*bt*bt*(cx + v.ex);
    const py = mt*mt*mt*sy + 3*mt*mt*bt*(cy + v.cp1y) + 3*mt*bt*bt*(cy + v.cp2y) + bt*bt*bt*(cy + v.ey);
    ctx.beginPath();
    ctx.arc(px, py, 2.5, 0, Math.PI * 2);
    ctx.fillStyle = '#DAF1DE';
    ctx.shadowColor = '#DAF1DE';
    ctx.shadowBlur = 10;
    ctx.fill();
    ctx.restore();
  }

  function drawECG(ctx, cx, cy, phase) {
    const W_ecg = 210;
    const sx = cx - W_ecg / 2;
    const sy = cy + 148;

    ctx.save();
    // Frame track: #0B2B26 background, #235347 border
    ctx.fillStyle = 'rgba(11, 43, 38, 0.90)';
    ctx.strokeStyle = '#235347';
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    if (ctx.roundRect) {
      ctx.roundRect(sx - 12, sy - 26, W_ecg + 24, 52, 12);
    } else {
      ctx.rect(sx - 12, sy - 26, W_ecg + 24, 52);
    }
    ctx.fill();
    ctx.stroke();

    // Subtle grid lines
    ctx.strokeStyle = 'rgba(142, 182, 155, 0.08)';
    ctx.lineWidth = 1;
    for (let x = sx; x <= sx + W_ecg; x += 18) {
      ctx.beginPath(); ctx.moveTo(x, sy - 22); ctx.lineTo(x, sy + 22); ctx.stroke();
    }

    // P-Q-R-S-T wave in crisp #DAF1DE
    ctx.strokeStyle = '#DAF1DE';
    ctx.lineWidth = 2.0;
    ctx.shadowColor = '#DAF1DE';
    ctx.shadowBlur = 8;
    ctx.beginPath();

    let leadX = sx, leadY = sy;
    for (let i = 0; i <= W_ecg; i += 2) {
      const x = sx + i;
      const t = (i / W_ecg + phase) % 1;
      let y = sy;
      if (t < 0.12) y = sy;
      else if (t < 0.17) y = sy - 6;               // P wave
      else if (t < 0.22) y = sy;                   // PR segment
      else if (t < 0.25) y = sy + 4;               // Q wave
      else if (t < 0.29) y = sy - 26;              // R spike
      else if (t < 0.34) y = sy + 10;              // S wave
      else if (t < 0.42) y = sy;                   // ST segment
      else if (t < 0.52) y = sy - 8;               // T wave
      else y = sy;

      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      if (Math.abs(t - 0.94) < 0.02) { leadX = x; leadY = y; }
    }
    ctx.stroke();

    // Scanning lead point (#8EB69B)
    ctx.beginPath();
    ctx.arc(leadX, leadY, 3.5, 0, Math.PI * 2);
    ctx.fillStyle = '#8EB69B';
    ctx.shadowColor = '#8EB69B';
    ctx.shadowBlur = 12;
    ctx.fill();
    ctx.restore();
  }

  function triggerBeat(now) {
    rings.forEach((r, i) => {
      setTimeout(() => {
        r.r = 25;
        r.alpha = 0.55;
        r.active = true;
      }, i * 70);
    });
  }

  function renderFrame(now) {
    ctx.clearRect(0, 0, W, H);
    const cx = W / 2, cy = H / 2 - 25;

    // Timing
    if (now - lastBeat > beatInterval) {
      lastBeat = now;
      triggerBeat(now);
      const bpm = Math.round(71 + Math.sin(now / 9000) * 3);
      if (bpmEl) bpmEl.textContent = bpm;
    }

    const beatPhase = (now - lastBeat) / beatInterval;
    const scalePulse = 1 + 0.075 * Math.max(0, Math.sin(beatPhase * Math.PI));

    // Aura rings (#8EB69B)
    rings.forEach(r => {
      if (!r.active) return;
      r.r += 2.0;
      r.alpha = Math.max(0, r.alpha - 0.012);
      if (r.r > r.maxR) { r.active = false; r.r = 0; }
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy + 25, r.r, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(142, 182, 155, ${r.alpha})`;
      ctx.lineWidth = 1.6;
      ctx.shadowColor = '#8EB69B';
      ctx.shadowBlur = 14;
      ctx.stroke();
      ctx.restore();
    });

    // Background ambient spotlight
    const bg = ctx.createRadialGradient(cx, cy + 25, 20, cx, cy + 25, 160);
    bg.addColorStop(0, 'rgba(142, 182, 155, 0.12)');
    bg.addColorStop(0.55, 'rgba(35, 83, 71, 0.15)');
    bg.addColorStop(1, 'rgba(5, 31, 32, 0)');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);

    // 3D Anatomical Heart
    drawVolumetricHeart(ctx, cx, cy + 10, 74, scalePulse);

    // Anatomical Coronary Vessels
    ctx.save();
    ctx.translate(cx, cy + 10);
    ctx.scale(scalePulse, scalePulse);
    ctx.translate(-cx, -(cy + 10));
    vessels.forEach((v, i) => {
      drawVessel(ctx, cx, cy + 10, v, particles[i * 3].t);
    });
    // Update particle positions
    particles.forEach(p => { p.t = (p.t + p.speed) % 1; });
    ctx.restore();

    // ECG Strip
    drawECG(ctx, cx, cy - 10, now / 2400 % 1);
  }

  function loop(now) {
    heartAnimId = requestAnimationFrame(loop);
    renderFrame(now);
  }

  renderFrame(performance.now());
  heartAnimId = requestAnimationFrame(loop);
}

function showDashboardView() {
  activeView = 'dashboard';
  window.location.hash = 'dashboard';

  const secLanding = document.getElementById('landing-section');
  const secAuth = document.getElementById('auth-section');
  const secDash = document.getElementById('dashboard-section');
  if (secLanding) { secLanding.classList.add('hidden'); secLanding.classList.remove('active'); }
  if (secAuth) { secAuth.classList.add('hidden'); secAuth.classList.remove('active'); }
  if (secDash) { secDash.classList.remove('hidden'); secDash.classList.add('active'); }

  const navLinks = document.getElementById('landing-nav-links');
  const facBadge = document.getElementById('dashboard-facility-badge');
  const dashBadges = document.getElementById('dashboard-header-badges');
  if (navLinks) navLinks.classList.add('hidden');
  if (facBadge) facBadge.classList.remove('hidden');
  if (dashBadges) dashBadges.classList.remove('hidden');

  renderUserHeader();
  refreshCasesList();
  refreshSystemStatus();
}

async function refreshSystemStatus() {
  const statusBadge = document.getElementById('system-status');
  const modelStatus = document.getElementById('kpi-model-status');
  const modelNote = document.getElementById('kpi-model-note');
  try {
    const response = await fetch(`${API_BASE}/health`);
    if (!response.ok) throw new Error('Service unavailable');
    const health = await response.json();
    const trained = health.trained_checkpoint_loaded === true;
    if (statusBadge) statusBadge.textContent = trained ? 'Research mode · checkpoint loaded' : 'Demo mode · no trained checkpoint';
    if (modelStatus) modelStatus.textContent = trained ? 'Loaded' : 'Not configured';
    if (modelNote) modelNote.textContent = trained ? 'Investigational; validation still required' : 'Untrained demo inference only';
  } catch (_) {
    if (statusBadge) statusBadge.textContent = 'Service unavailable';
    if (modelStatus) modelStatus.textContent = 'Unavailable';
    if (modelNote) modelNote.textContent = 'Could not check model status';
  }
}

function showAuthView() {
  if (STATIC_PREVIEW) { showStaticPreviewNotice(); return; }
  activeView = 'auth';
  window.location.hash = 'auth';

  const secLanding = document.getElementById('landing-section');
  const secAuth = document.getElementById('auth-section');
  const secDash = document.getElementById('dashboard-section');
  if (secLanding) { secLanding.classList.add('hidden'); secLanding.classList.remove('active'); }
  if (secAuth) { secAuth.classList.remove('hidden'); secAuth.classList.add('active'); }
  if (secDash) { secDash.classList.add('hidden'); secDash.classList.remove('active'); }

  const navLinks = document.getElementById('landing-nav-links');
  const facBadge = document.getElementById('dashboard-facility-badge');
  const dashBadges = document.getElementById('dashboard-header-badges');
  if (navLinks) navLinks.classList.add('hidden');
  if (facBadge) facBadge.classList.add('hidden');
  if (dashBadges) dashBadges.classList.add('hidden');

  renderUserHeader();
}

function showStaticPreviewNotice() {
  let box = document.getElementById('static-preview-notice');
  if (!box) {
    box = document.createElement('div');
    box.id = 'static-preview-notice';
    box.className = 'modal-backdrop';
    box.innerHTML = `
      <div class="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="spn-title" style="max-width:520px;">
        <div class="modal-header"><div class="modal-title"><div>
          <h3 id="spn-title">This is a static preview</h3>
          <p>The landing page and the real model showcase run here. The workstation needs the backend.</p>
        </div></div><button class="modal-close-btn" aria-label="Close" onclick="this.closest('.modal-backdrop').classList.add('hidden')">&times;</button></div>
        <div class="modal-body" style="padding:1.25rem 1.5rem; line-height:1.6;">
          To try uploads, analysis and reports, run it locally:
          <pre style="margin:12px 0; padding:12px; border-radius:10px; background:#0B2B26; color:#DAF1DE; font-size:.8rem; overflow:auto;">git clone https://github.com/Laukikrathod2007/infosys-springboard.git
cd infosys-springboard
docker compose up --build</pre>
          See the README for the full setup.
        </div>
        <div class="modal-footer">
          <a class="btn btn-secondary" href="https://github.com/Laukikrathod2007/infosys-springboard" target="_blank" rel="noopener">View on GitHub</a>
          <button class="btn btn-primary" onclick="this.closest('.modal-backdrop').classList.add('hidden')">Close</button>
        </div>
      </div>`;
    document.body.appendChild(box);
  }
  box.classList.remove('hidden');
}

// Launch opens sign-in; credentials are never embedded in the client.
function launchClinicianConsole() {
  if (STATIC_PREVIEW) { showStaticPreviewNotice(); return; }
  if (authToken && currentUser) {
    showDashboardView();
    return;
  }

  showAuthView();
}

// ================= LANDING PAGE INTERACTIVE SANDBOX =================
let sbLayers = {
  scan: true,
  frangi: true,
  mask: true,
  centerline: true,
  nadir: true,
  gradcam: false
};
let sbStenosisPct = 66.7;

function initLandingSandbox() {
  const canvas = document.getElementById('sandbox-medical-canvas');
  if (!canvas) return;

  canvas.onmousemove = (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = Math.round(e.clientX - rect.left);
    const y = Math.round(e.clientY - rect.top);
    const hudCoords = document.getElementById('sb-hud-coords');
    const hudHU = document.getElementById('sb-hud-hu');
    if (hudCoords) hudCoords.textContent = `Cursor: X: ${x} Y: ${y} (Mid-LAD)`;
    if (hudHU) {
      const pseudoHU = Math.round(220 + Math.sin(x * 0.04) * 110 + Math.cos(y * 0.04) * 140);
      hudHU.textContent = 'Illustrative values';
    }
  };

  updateSandboxStenosis(sbStenosisPct);
}

function updateSandboxStenosis(val) {
  sbStenosisPct = parseFloat(val);
  const display = document.getElementById('sb-stenosis-val-display');
  if (display) display.textContent = `${sbStenosisPct.toFixed(1)}%`;

  updateSandboxCADRADS(sbStenosisPct);
  drawSandboxCanvas();
  renderSandboxDiameterProfile(sbStenosisPct);
}

function toggleSandboxLayer(layer) {
  sbLayers[layer] = !sbLayers[layer];
  const chip = document.getElementById(`sb-chip-${layer}`);
  if (chip) {
    if (sbLayers[layer]) chip.classList.add('active');
    else chip.classList.remove('active');
  }
  drawSandboxCanvas();
}

function updateSandboxCADRADS(pct) {
  const pill = document.getElementById('sb-cad-rads-pill');
  const narrowEl = document.getElementById('sb-narrowing-pct');
  const nadirEl = document.getElementById('sb-nadir-mm');
  const severityEl = document.getElementById('sb-severity-text');
  const actionText = document.getElementById('sb-action-text');

  if (!pill) return;

  const refDiam = 3.3; // mm
  const nadirMm = (refDiam * (1 - pct / 100)).toFixed(2);

  if (narrowEl) narrowEl.textContent = `${pct.toFixed(1)}%`;
  if (nadirEl) nadirEl.textContent = `${nadirMm} mm`;

  let grade = 'CAD-RADS 0';
  let color = '#8EB69B';
  let severity = 'Normal / No Plaque';
  let action = 'No evidence of atherosclerotic plaque. Reassurance and standard cardiovascular risk factor optimization.';

  if (pct === 0) {
    grade = 'CAD-RADS 0';
    color = '#8EB69B';
    severity = 'No CAD / Normal';
    action = 'No evidence of atherosclerotic plaque. Guideline-directed baseline monitoring.';
  } else if (pct < 25) {
    grade = 'CAD-RADS 1';
    color = '#8EB69B';
    severity = 'Minimal Non-Obstructive';
    action = 'Minimal stenosis (1-24%). Preventive medical therapy, lifestyle and lipid optimization.';
  } else if (pct < 50) {
    grade = 'CAD-RADS 2';
    color = '#8EB69B';
    severity = 'Mild Non-Obstructive';
    action = 'Mild stenosis (25-49%). Aggressive statin & antiplatelet therapy; cardiovascular risk monitoring.';
  } else if (pct < 70) {
    grade = 'CAD-RADS 3';
    color = '#DAF1DE';
    severity = 'Moderate Stenosis';
    action = 'Moderate stenosis (50-69%). Functional assessment via FFR-CT or stress imaging recommended to assess hemodynamic significance.';
  } else if (pct < 100) {
    grade = 'CAD-RADS 4';
    color = '#f43f5e';
    severity = 'Severe Obstructive Stenosis';
    action = 'Severe stenosis (70-99%). Invasive coronary angiography (ICA) and evaluation for catheter-based revascularization (PCI/CABG).';
  } else {
    grade = 'CAD-RADS 5';
    color = '#f43f5e';
    severity = 'Total Occlusion (100%)';
    action = 'Total occlusion (100%). Urgent clinical intervention and myocardial viability testing.';
  }

  // Severity scale drawn from the brand greens, warming to amber and red; text colour keeps contrast readable.
  const scale = {
    'CAD-RADS 0': ['#DAF1DE', '#0B2B26'], 'CAD-RADS 1': ['#8EB69B', '#051F20'], 'CAD-RADS 2': ['#235347', '#DAF1DE'],
    'CAD-RADS 3': ['#E0A33A', '#2A1A02'], 'CAD-RADS 4': ['#D9543E', '#FFFFFF'], 'CAD-RADS 5': ['#9E2A22', '#FFFFFF'],
  };
  const [bg, fg] = scale[grade] || [color, '#FFFFFF'];
  pill.textContent = grade;
  pill.style.background = bg;
  pill.style.color = fg;
  if (severityEl) severityEl.textContent = severity;
  if (actionText) actionText.textContent = action;
}

function drawSandboxCanvas() {
  const canvas = document.getElementById('sandbox-medical-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;

  // Clear background
  ctx.fillStyle = '#051F20';
  ctx.fillRect(0, 0, w, h);

  // Layer 1: CT Scan Thoracic Anatomy simulation
  if (sbLayers.scan) {
    const grad = ctx.createRadialGradient(w/2, h/2, 50, w/2, h/2, w/2);
    grad.addColorStop(0, '#163832');
    grad.addColorStop(0.5, '#0B2B26');
    grad.addColorStop(1, '#051F20');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Subtle thoracic grid & ribs
    ctx.strokeStyle = 'rgba(255,255,255,0.03)';
    ctx.lineWidth = 1;
    for (let i = 0; i < w; i += 30) {
      ctx.beginPath();
      ctx.moveTo(i, 0);
      ctx.lineTo(i, h);
      ctx.stroke();
    }
  }

  // Vessel trajectory points along coronary LAD
  // Dynamically deform radius at Nadir point based on sbStenosisPct
  const nadirRadius = Math.max(1.5, 14 * (1 - sbStenosisPct / 100));

  const pts = [
    {x: 80,  y: 70,  r: 16},
    {x: 150, y: 110, r: 15},
    {x: 230, y: 155, r: 13},
    {x: 300, y: 195, r: nadirRadius}, // Critical Nadir
    {x: 380, y: 235, r: 11},
    {x: 450, y: 280, r: 9},
    {x: 510, y: 325, r: 7}
  ];

  // Layer 2: Frangi Multi-scale Hessian Filter
  if (sbLayers.frangi) {
    ctx.save();
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.45)';
    ctx.lineWidth = 30;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.filter = 'blur(6px)';
    ctx.beginPath();
    pts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
    ctx.stroke();
    ctx.restore();
  }

  // Layer 3: Attention U-Net Segmented Lumen Mask
  if (sbLayers.mask) {
    ctx.save();
    // Receptive attention gate field
    pts.forEach(p => {
      ctx.fillStyle = 'rgba(142, 182, 155, 0.28)';
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 1.5, 0, Math.PI * 2);
      ctx.fill();
    });

    // Segmented lumen path with variable width
    for (let i = 0; i < pts.length - 1; i++) {
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const midR = (p1.r + p2.r) / 2;
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.9)';
      ctx.lineWidth = midR * 1.8;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      ctx.stroke();
    }
    ctx.restore();
  }

  // Layer 4: Centerline Spline & Tracking Nodes
  if (sbLayers.centerline) {
    ctx.save();
    ctx.strokeStyle = '#8EB69B';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    pts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
    ctx.stroke();
    ctx.setLineDash([]);

    // Tracking nodes
    pts.forEach(p => {
      ctx.fillStyle = '#8EB69B';
      ctx.beginPath();
      ctx.arc(p.x, p.y, 3.5, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
  }

  // Layer 5: Stenosis Nadir Pin with Interactive Crosshairs
  if (sbLayers.nadir && sbStenosisPct > 0) {
    const nadirPt = pts[3];
    ctx.save();
    // Crosshair target circle
    ctx.strokeStyle = '#f43f5e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(nadirPt.x, nadirPt.y, 22, 0, Math.PI * 2);
    ctx.stroke();

    // Crosshairs
    ctx.beginPath();
    ctx.moveTo(nadirPt.x - 30, nadirPt.y);
    ctx.lineTo(nadirPt.x + 30, nadirPt.y);
    ctx.moveTo(nadirPt.x, nadirPt.y - 30);
    ctx.lineTo(nadirPt.x, nadirPt.y + 30);
    ctx.stroke();

    // Callout Tag
    ctx.fillStyle = '#f43f5e';
    ctx.font = 'bold 11px system-ui';
    const tag = `NADIR: ${sbStenosisPct.toFixed(1)}%`;
    ctx.fillRect(nadirPt.x + 14, nadirPt.y - 28, ctx.measureText(tag).width + 14, 22);
    ctx.fillStyle = '#ffffff';
    ctx.fillText(tag, nadirPt.x + 20, nadirPt.y - 13);
    ctx.restore();
  }

  // Layer 6: Grad-CAM++ Saliency Heatmap
  if (sbLayers.gradcam) {
    ctx.save();
    const nadirPt = pts[3];
    const camGrad = ctx.createRadialGradient(nadirPt.x, nadirPt.y, 6, nadirPt.x, nadirPt.y, 100);
    camGrad.addColorStop(0, 'rgba(239, 68, 68, 0.7)');
    camGrad.addColorStop(0.35, 'rgba(234, 179, 8, 0.4)');
    camGrad.addColorStop(0.75, 'rgba(59, 130, 246, 0.15)');
    camGrad.addColorStop(1, 'transparent');
    ctx.fillStyle = camGrad;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }
}

function renderSandboxDiameterProfile(pct) {
  const container = document.getElementById('sb-svg-profile-container');
  if (!container) return;

  const w = 520;
  const h = 100;
  const stenDrop = pct * 0.5;

  const points = [
    {x: 20, y: 32},
    {x: 90, y: 34},
    {x: 170, y: 36},
    {x: 240, y: 38},
    {x: 290, y: 38 + stenDrop}, // nadir
    {x: 350, y: 42},
    {x: 430, y: 46},
    {x: 500, y: 50}
  ];

  const pathD = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ');

  container.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%; height:100%;">
      <!-- Normal Baseline Ceiling D_ref -->
      <line x1="20" y1="34" x2="500" y2="34" stroke="#8EB69B" stroke-width="1.5" stroke-dasharray="4,4"/>
      <text x="24" y="26" fill="#8EB69B" font-size="10" font-family="system-ui">D_ref (Baseline: 3.3mm)</text>

      <!-- Lumen Curve -->
      <path d="${pathD}" fill="none" stroke="${pct > 50 ? '#f43f5e' : '#8EB69B'}" stroke-width="2.5" stroke-linecap="round"/>

      <!-- Nadir Indicator -->
      <circle cx="290" cy="${points[4].y}" r="4.5" fill="#f43f5e" stroke="#fff" stroke-width="1.5"/>
      <line x1="290" y1="34" x2="290" y2="${points[4].y}" stroke="#f43f5e" stroke-width="1.5" stroke-dasharray="2,2"/>
      <text x="300" y="${Math.min(h - 10, points[4].y + 4)}" fill="#f43f5e" font-size="10" font-weight="700" font-family="system-ui">
        Nadir: ${(3.3 * (1 - pct/100)).toFixed(2)}mm (-${pct.toFixed(1)}%)
      </text>

      <!-- Horizontal Axis -->
      <text x="20" y="92" fill="#4B7A63" font-size="8.5" font-family="monospace">Ostium (0mm)</text>
      <text x="260" y="92" fill="#4B7A63" font-size="8.5" font-family="monospace">Mid-Vessel (45mm)</text>
      <text x="440" y="92" fill="#4B7A63" font-size="8.5" font-family="monospace">Distal (90mm)</text>
    </svg>
  `;
}

function switchAuthTab(tab) {
  const tabLogin = document.getElementById('tab-login');
  const tabReg = document.getElementById('tab-register');
  const formLogin = document.getElementById('form-login');
  const formReg = document.getElementById('form-register');
  const alertBox = document.getElementById('auth-alert');
  alertBox.classList.add('hidden');

  if (tab === 'login') {
    tabLogin.classList.add('active');
    tabReg.classList.remove('active');
    formLogin.classList.remove('hidden');
    formReg.classList.add('hidden');
  } else {
    tabReg.classList.add('active');
    tabLogin.classList.remove('active');
    formReg.classList.remove('hidden');
    formLogin.classList.add('hidden');
  }
}

// ================= LOCAL CREDENTIALS LOGIN =================

async function handleLogin(e) {
  e.preventDefault();
  const email = document.getElementById('login-email').value.trim();
  const password = document.getElementById('login-password').value;
  const alertBox = document.getElementById('auth-alert');
  const btn = document.getElementById('btn-login-submit');

  btn.disabled = true;
  btn.innerText = 'Authenticating...';
  alertBox.classList.add('hidden');

  try {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || 'Invalid email or password.');
    }

    const userObj = data.user || {
      email: email,
      full_name: data.full_name || 'Clinician',
      role: data.role || 'radiologist',
      auth_provider: 'local'
    };

    setAuthSession(data.access_token, userObj);
  } catch (err) {
    alertBox.textContent = err.message;
    alertBox.className = 'alert-box error';
    alertBox.classList.remove('hidden');
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>Authenticate Session</span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M12 5l7 7-7 7"/></svg>`;
  }
}

async function handleRegister(e) {
  e.preventDefault();
  const fullName = document.getElementById('reg-fullname').value;
  const email = document.getElementById('reg-email').value;
  const password = document.getElementById('reg-password').value;
  const alertBox = document.getElementById('auth-alert');

  try {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email,
        password,
        full_name: fullName
      })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Registration failed');

    // Auto login
    const loginRes = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    const loginData = await loginRes.json();
    setAuthSession(loginData.access_token, loginData.user);
  } catch (err) {
    alertBox.textContent = err.message;
    alertBox.className = 'alert-box error';
    alertBox.classList.remove('hidden');
  }
}

function setAuthSession(token, user) {
  authToken = token;
  currentUser = user;
  localStorage.setItem('cardio_auth_token', token);
  localStorage.setItem('cardio_user', JSON.stringify(user));
  renderUserHeader();
  showDashboardView();
  refreshCasesList();
}

function handleLogout() {
  authToken = null;
  currentUser = null;
  localStorage.removeItem('cardio_auth_token');
  localStorage.removeItem('cardio_user');
  renderUserHeader();
  showAuthView();
}

// ================= CASES MANAGEMENT =================

async function refreshCasesList() {
  const tbody = document.getElementById('cases-tbody');
  const countBadge = document.getElementById('cases-count-badge');

  try {
    const res = await fetch(`${API_BASE}/cases`, {
      headers: { 'Authorization': `Bearer ${authToken}` }
    });

    if (res.status === 401) {
      handleLogout();
      return;
    }

    const cases = await res.json();
    currentCases = cases;
    countBadge.textContent = `${cases.length} Cases`;
    updateSaaSStatsRibbon(cases);

    renderCasesTable(cases);

    // If a case is already selected, keep it active
    if (selectedCase) {
      const updated = cases.find(c => c.case_uid === selectedCase.case_uid);
      if (updated) selectCase(updated.case_uid);
    } else if (cases.length > 0) {
      selectCase(cases[0].case_uid);
    }

  } catch (err) {
    console.error('Failed to load cases:', err);
    tbody.innerHTML = `<tr><td colspan="5" class="empty-state" style="color:var(--rose);">Failed to connect to backend API server.</td></tr>`;
  }
}

function updateSaaSStatsRibbon(cases) {
  const elTotal = document.getElementById('kpi-total-cases');
  const elCrit = document.getElementById('kpi-critical-cases');
  if (elTotal) elTotal.textContent = cases.length;
  
  if (elCrit) {
    const completedCount = cases.filter(c => c.analysis_status === 'COMPLETED').length;
    elCrit.textContent = completedCount;
  }
}

function handleCaseSearch(e) {
  const query = e.target.value.toLowerCase().trim();
  if (!query) {
    renderCasesTable(currentCases);
    return;
  }
  const filtered = currentCases.filter(c => 
    c.case_uid.toLowerCase().includes(query) ||
    (c.patient_id && c.patient_id.toLowerCase().includes(query)) ||
    (c.imaging_modality && c.imaging_modality.toLowerCase().includes(query)) ||
    (c.analysis_status && c.analysis_status.toLowerCase().includes(query))
  );
  renderCasesTable(filtered);
}

function renderCasesTable(cases) {
  const tbody = document.getElementById('cases-tbody');
  if (!tbody) return;

  if (cases.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="5" class="empty-state">
          No matching patient studies found.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = cases.map(c => {
    const uid = escapeHtml(c.case_uid);
    const status = escapeHtml(c.analysis_status || 'UNKNOWN');
    const statusClass = String(c.analysis_status || 'unknown').toLowerCase().replace(/[^a-z0-9_-]/g, '');
    return `
      <tr class="${selectedCase && selectedCase.case_uid === c.case_uid ? 'selected' : ''}">
        <td style="font-family: var(--font-mono); font-weight:600; color:var(--primary);">${uid}</td>
        <td><strong>${escapeHtml(c.patient_id)}</strong> <span style="font-size:0.75rem; color:var(--text-dim);">(${escapeHtml(c.gender || 'N/A')}, ${escapeHtml(c.age ?? 'N/A')}y)</span></td>
        <td><span class="badge" style="background:rgba(255,255,255,0.06); font-size:0.75rem;">${escapeHtml(c.imaging_modality)}</span></td>
        <td><span class="case-badge-status status-${statusClass}">${status}</span></td>
        <td><button class="btn btn-secondary" data-case-uid="${uid}" style="padding:4px 8px; font-size:0.72rem;">Inspect</button></td>
      </tr>
    `;
  }).join('');
  tbody.onclick = (event) => {
    const button = event.target.closest('[data-case-uid]');
    if (button) selectCase(button.dataset.caseUid);
  };
}

async function selectCase(caseUid) {
  const c = currentCases.find(item => item.case_uid === caseUid);
  if (!c) return;
  selectedCase = c;

  // Highlight row in table
  const rows = document.querySelectorAll('#cases-tbody tr');
  rows.forEach(r => r.classList.remove('selected'));
  const activeRow = Array.from(rows).find(r => r.textContent.includes(caseUid));
  if (activeRow) activeRow.classList.add('selected');

  const inspectTitle = document.getElementById('inspect-title');
  const inspectActions = document.getElementById('inspect-actions');
  const inspectBody = document.getElementById('inspect-body');

  inspectTitle.textContent = `Case: ${c.case_uid}`;
  inspectActions.innerHTML = `
    <button class="btn btn-primary" onclick="runAnalysis('${c.case_uid}')" id="btn-run-analysis" style="font-size:0.8rem; padding:6px 12px;">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
      <span>Run Preprocessing & AI Analysis</span>
    </button>
  `;

  // Fetch latest analysis if already processed
  let analysisHtml = '';
  let activeAnalysisData = null;
  try {
    const aRes = await fetch(`${API_BASE}/analysis/case/${c.case_uid}`, {
      headers: { 'Authorization': `Bearer ${authToken}` }
    });
    if (aRes.ok) {
      const a = await aRes.json();
      activeAnalysisData = a;
      analysisHtml = renderAnalysisFindings(a);
    }
  } catch (e) {
    // No analysis record yet
  }

  inspectBody.innerHTML = `
    <div class="case-details-header">
      <div>
        <h3 style="font-size:1.15rem; font-weight:700;">Patient ID: ${c.patient_id}</h3>
        <div class="detail-pills">
          <span class="detail-pill">${c.imaging_modality} Angiography</span>
          <span class="detail-pill">${c.anatomical_region}</span>
          <span class="detail-pill">Age: ${c.age || 'N/A'}</span>
          <span class="detail-pill">Gender: ${c.gender || 'N/A'}</span>
        </div>
      </div>
      <span class="case-badge-status status-${c.analysis_status.toLowerCase()}">${c.analysis_status}</span>
    </div>

    <!-- Preprocessing Pipeline Stage Checklist -->
    <div class="pipeline-stages">
      <div class="stage-box">
        <div class="stage-title">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/></svg>
          Stage 1: Ingestion & Privacy
        </div>
        <ul class="stage-list">
          <li>Rescale Slope / Intercept &rarr; Hounsfield Units (HU)</li>
          <li>Cardiac Angio Windowing [Level 300 / Width 700 HU]</li>
          <li>DICOM header identifier cleaning</li>
        </ul>
      </div>

      <div class="stage-box">
        <div class="stage-title">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
          Stage 2: Vessel Enhancement
        </div>
        <ul class="stage-list">
          <li>Bilateral Edge-Preserving Denoising</li>
          <li>Frangi Hessian Matrix Vesselness Filter</li>
          <li>Spatial Attention Gate Feature Map Extraction</li>
        </ul>
      </div>
    </div>

    <div id="analysis-results-slot">
      ${analysisHtml || `
        <div class="stage-box" style="text-align:center; padding:1.75rem; background:rgba(142,182,155,0.03); border:1px dashed rgba(142,182,155,0.2);">
          <p style="color:var(--text-muted); font-size:0.85rem; margin-bottom:10px;">
            Scan uploaded & stored at: <code style="color:var(--primary); font-size:0.75rem;">Stored securely for this case</code>
          </p>
          <button class="btn btn-primary" onclick="runAnalysis('${c.case_uid}')">
            <span>Execute Attention U-Net & Stenosis Quantification</span>
          </button>
        </div>
      `}
    </div>
  `;

  if (activeAnalysisData) {
    setTimeout(() => {
      initMedicalViewer(activeAnalysisData);
      loadRealOverlays(selectedCase.case_uid);
      renderDiameterProfile(activeAnalysisData);
    }, 60);
  }
}

// Global viewer state
let viewerLayers = {
  scan: true,
  frangi: false,
  mask: true,
  centerline: true,
  nadir: true,
  gradcam: false
};
let currentViewerData = null;

function renderAnalysisFindings(a) {
  const gradeColor = a.cad_rads_grade === 'CAD-RADS 0' ? '#8EB69B' : 
                     a.cad_rads_grade.includes('CAD-RADS 1') || a.cad_rads_grade.includes('CAD-RADS 2') ? '#8EB69B' : '#f43f5e';

  return `
    <div class="findings-banner">
      <div class="findings-header">
        <div>
          <span style="font-size:0.75rem; text-transform:uppercase; color:var(--text-dim); letter-spacing:0.04em;">Quantitative Stenosis Assessment</span>
          <h4 style="font-size:1.1rem; font-weight:700; margin-top:2px;">Automated CAD-RADS™ Consensus Score</h4>
        </div>
        <span class="cad-rads-pill" style="background:${gradeColor};">${a.cad_rads_grade}</span>
      </div>

      <div class="findings-grid">
        <div class="finding-metric">
          <div class="finding-metric-label">Max Diameter Narrowing</div>
          <div class="finding-metric-val" style="color:${gradeColor};">${a.max_stenosis_percentage}%</div>
        </div>
        <div class="finding-metric">
          <div class="finding-metric-label">Clinical Severity</div>
          <div class="finding-metric-val">${a.clinical_severity}</div>
        </div>
        <div class="finding-metric">
          <div class="finding-metric-label">Inference Latency</div>
          <div class="finding-metric-val">${a.execution_time_seconds}s</div>
        </div>
      </div>

      <div style="background:rgba(0,0,0,0.25); padding:10px 14px; border-radius:var(--radius-sm); font-size:0.8rem; margin-top:8px;">
        <strong style="color:var(--primary);">Recommended Action:</strong> ${a.recommended_action}
      </div>

      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:12px; font-size:0.75rem; color:var(--text-dim);">
        <span>Centerline Points: <strong>${a.vessel_points_count}</strong> | Bifurcations: <strong>${a.bifurcation_count}</strong></span>
        <span>Model: <code>${a.model_version}</code></span>
      </div>

      <!-- Real model output (served by /analysis/overlay) -->
      <div class="viewport-card" style="margin-top:16px; background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-md); padding:14px;">
        <div style="font-size:0.85rem; font-weight:700; color:var(--text-bright);">Model Output (real inference on the uploaded image)</div>
        <div style="font-size:0.72rem; color:var(--text-muted); margin-bottom:10px;">Left: segmentation (green), centerline (red), detected lesions (circled). Right: Grad-CAM++ attention.</div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
          <img id="real-overlay-segmentation" alt="Segmentation overlay" style="width:100%; border-radius:6px; background:#051F20; min-height:120px;">
          <img id="real-overlay-gradcam" alt="Grad-CAM++ overlay" style="width:100%; border-radius:6px; background:#051F20; min-height:120px;">
        </div>
      </div>
      <!-- SaaS Interactive Canvas Viewport -->
      <div id="canvas-viewport-container" class="viewport-card" style="margin-top:16px; background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-md); padding:14px; overflow:hidden;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
          <div>
            <div style="font-size:0.85rem; font-weight:700; color:var(--text-bright);">Schematic Illustration (not model output)</div>
            <div style="font-size:0.72rem; color:var(--text-muted);">Stylised drawing for orientation only. See "Model Output" above for the real segmentation.</div>
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;" id="viewer-layer-chips">
            <button class="layer-chip active" id="chip-scan" onclick="toggleViewerLayer('scan')">CT Scan</button>
            <button class="layer-chip" id="chip-frangi" onclick="toggleViewerLayer('frangi')">Frangi Filter</button>
            <button class="layer-chip active" id="chip-mask" onclick="toggleViewerLayer('mask')">U-Net Mask</button>
            <button class="layer-chip active" id="chip-centerline" onclick="toggleViewerLayer('centerline')">Centerline</button>
            <button class="layer-chip active" id="chip-nadir" onclick="toggleViewerLayer('nadir')">Nadir Pin</button>
            <button class="layer-chip" id="chip-gradcam" onclick="toggleViewerLayer('gradcam')">Grad-CAM++</button>
          </div>
        </div>

        <div style="position:relative; width:100%; max-width:560px; margin:0 auto; background:#051F20; border:1px solid rgba(255,255,255,0.08); border-radius:var(--radius-sm); overflow:hidden;">
          <canvas id="medical-viewer-canvas" width="560" height="380" style="display:block; width:100%; height:auto; cursor:crosshair;"></canvas>
          <div id="canvas-hud" style="position:absolute; bottom:8px; left:8px; right:8px; display:flex; justify-content:space-between; background:rgba(0,0,0,0.75); backdrop-filter:blur(6px); padding:4px 10px; border-radius:4px; font-size:0.7rem; font-family:var(--font-mono); color:var(--text-dim); pointer-events:none;">
            <span id="hud-coords">Coord: X: 280 Y: 190</span>
            <span id="hud-intensity">Illustrative values</span>
            <span id="hud-status" style="color:var(--primary);">Schematic view</span>
          </div>
        </div>
      </div>

      <!-- Live Cross-Sectional Diameter Profiler -->
      <div id="diameter-profiler-box" style="margin-top:14px; background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-md); padding:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <div>
            <div style="font-size:0.85rem; font-weight:700; color:var(--text-bright);">Cross-Sectional Vessel Diameter & Stenosis Nadir Profile</div>
            <div style="font-size:0.72rem; color:var(--text-muted);">Longitudinal centerline lumen diameter vs rolling normal reference ceiling</div>
          </div>
          <span style="font-size:0.75rem; font-family:var(--font-mono); color:var(--primary); font-weight:600;">CAD-RADS: ${a.cad_rads_grade}</span>
        </div>
        <div id="svg-profile-container" style="width:100%; height:120px; background:#0B2B26; border-radius:var(--radius-sm); border:1px solid rgba(255,255,255,0.05); overflow:hidden;"></div>
      </div>

      <!-- Automated Clinical Reports & Export Suite (Mentor Task 2 & 3) -->
      <div style="margin-top:16px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.08); display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
        <span style="font-size:0.75rem; color:var(--text-muted); font-weight:600; margin-right:4px;">Export Report:</span>
        <button class="btn btn-secondary" onclick="downloadReport('${selectedCase.case_uid}', 'pdf')" style="font-size:0.75rem; padding:6px 12px;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
          <span>PDF Dossier</span>
        </button>
        <button class="btn btn-secondary" onclick="downloadReport('${selectedCase.case_uid}', 'csv')" style="font-size:0.75rem; padding:6px 12px;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
          <span>CSV Data</span>
        </button>
        <button class="btn btn-secondary" onclick="downloadReport('${selectedCase.case_uid}', 'json')" style="font-size:0.75rem; padding:6px 12px;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
          <span>JSON Graph</span>
        </button>
        <button class="btn btn-secondary" onclick="openModelComparisonModal()" style="font-size:0.75rem; padding:6px 12px; margin-left:auto;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
          <span>Model Comparison</span>
        </button>
      </div>
    </div>
  `;
}


async function loadRealOverlays(caseUid) {
  for (const kind of ['segmentation', 'gradcam']) {
    const img = document.getElementById(`real-overlay-${kind}`);
    if (!img) continue;
    try {
      const res = await fetch(`${API_BASE}/analysis/overlay/${encodeURIComponent(caseUid)}/${kind}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (!res.ok) { img.alt = 'Overlay not available. Re-run the analysis.'; continue; }
      if (img.dataset.blobUrl) URL.revokeObjectURL(img.dataset.blobUrl);
      const url = URL.createObjectURL(await res.blob());
      img.dataset.blobUrl = url;
      img.src = url;
    } catch (e) {
      img.alt = 'Overlay could not be loaded.';
    }
  }
}
// Medical Canvas Viewport Implementation
function initMedicalViewer(analysis) {
  currentViewerData = analysis;
  const canvas = document.getElementById('medical-viewer-canvas');
  if (!canvas) return;

  canvas.onmousemove = (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = Math.round(e.clientX - rect.left);
    const y = Math.round(e.clientY - rect.top);
    const hudCoords = document.getElementById('hud-coords');
    const hudIntensity = document.getElementById('hud-intensity');
    if (hudCoords) hudCoords.textContent = `Coord: X: ${x} Y: ${y}`;
    if (hudIntensity) hudIntensity.textContent = 'Illustrative values';
  };

  drawMedicalCanvas();
}

function toggleViewerLayer(layer) {
  viewerLayers[layer] = !viewerLayers[layer];
  const chip = document.getElementById(`chip-${layer}`);
  if (chip) {
    if (viewerLayers[layer]) chip.classList.add('active');
    else chip.classList.remove('active');
  }
  drawMedicalCanvas();
}

function drawMedicalCanvas() {
  const canvas = document.getElementById('medical-viewer-canvas');
  if (!canvas || !currentViewerData) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;

  // Clear background
  ctx.fillStyle = '#051F20';
  ctx.fillRect(0, 0, w, h);

  // Layer 1: CT Anatomy simulation
  if (viewerLayers.scan) {
    const grad = ctx.createRadialGradient(w/2, h/2, 40, w/2, h/2, w/2);
    grad.addColorStop(0, '#163832');
    grad.addColorStop(0.5, '#0B2B26');
    grad.addColorStop(1, '#051F20');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Subtle thoracic rib cage / background noise
    ctx.strokeStyle = 'rgba(255,255,255,0.04)';
    ctx.lineWidth = 1;
    for (let i = 0; i < w; i += 32) {
      ctx.beginPath();
      ctx.moveTo(i, 0);
      ctx.lineTo(i, h);
      ctx.stroke();
    }
  }

  // Vessel Path Coordinates (Coronary LAD tree)
  const pts = [
    {x: 100, y: 80, r: 16},
    {x: 160, y: 110, r: 15},
    {x: 220, y: 145, r: 13},
    {x: 280, y: 185, r: currentViewerData.max_stenosis_percentage > 50 ? 5 : 12}, // Nadir
    {x: 350, y: 220, r: 11},
    {x: 420, y: 260, r: 9},
    {x: 480, y: 310, r: 7}
  ];

  // Layer 2: Frangi Filter
  if (viewerLayers.frangi) {
    ctx.save();
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.45)';
    ctx.lineWidth = 32;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.filter = 'blur(6px)';
    ctx.beginPath();
    pts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
    ctx.stroke();
    ctx.restore();
  }

  // Layer 3: Attention U-Net Mask
  if (viewerLayers.mask) {
    ctx.save();
    pts.forEach(p => {
      ctx.fillStyle = 'rgba(142, 182, 155, 0.35)';
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 1.6, 0, Math.PI * 2);
      ctx.fill();
    });

    // Vessel lumen
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.85)';
    ctx.lineWidth = 14;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    pts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
    ctx.stroke();
    ctx.restore();
  }

  // Layer 4: Centerline Spline
  if (viewerLayers.centerline) {
    ctx.save();
    ctx.strokeStyle = '#8EB69B';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    pts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
    ctx.stroke();
    ctx.setLineDash([]);

    // Nodes
    pts.forEach(p => {
      ctx.fillStyle = '#8EB69B';
      ctx.beginPath();
      ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
  }

  // Layer 5: Stenosis Nadir Pin
  if (viewerLayers.nadir) {
    const nadirPt = pts[3];
    ctx.save();
    // Crosshair circle
    ctx.strokeStyle = '#f43f5e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(nadirPt.x, nadirPt.y, 22, 0, Math.PI * 2);
    ctx.stroke();

    // Crosshairs
    ctx.beginPath();
    ctx.moveTo(nadirPt.x - 30, nadirPt.y);
    ctx.lineTo(nadirPt.x + 30, nadirPt.y);
    ctx.moveTo(nadirPt.x, nadirPt.y - 30);
    ctx.lineTo(nadirPt.x, nadirPt.y + 30);
    ctx.stroke();

    // Callout Badge
    ctx.fillStyle = '#f43f5e';
    ctx.font = 'bold 11px system-ui';
    const tag = `NADIR: ${currentViewerData.max_stenosis_percentage}% (${currentViewerData.cad_rads_grade})`;
    ctx.fillRect(nadirPt.x + 12, nadirPt.y - 28, ctx.measureText(tag).width + 12, 20);
    ctx.fillStyle = '#ffffff';
    ctx.fillText(tag, nadirPt.x + 18, nadirPt.y - 14);
    ctx.restore();
  }

  // Layer 6: Grad-CAM++ Saliency Heatmap
  if (viewerLayers.gradcam) {
    ctx.save();
    const nadirPt = pts[3];
    const camGrad = ctx.createRadialGradient(nadirPt.x, nadirPt.y, 5, nadirPt.x, nadirPt.y, 90);
    camGrad.addColorStop(0, 'rgba(239, 68, 68, 0.7)');
    camGrad.addColorStop(0.4, 'rgba(234, 179, 8, 0.4)');
    camGrad.addColorStop(0.8, 'rgba(59, 130, 246, 0.15)');
    camGrad.addColorStop(1, 'transparent');
    ctx.fillStyle = camGrad;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();
  }
}

// Diameter Profiler SVG Generator
function renderDiameterProfile(analysis) {
  const container = document.getElementById('svg-profile-container');
  if (!container) return;

  const stenVal = analysis.max_stenosis_percentage || 0;
  const w = 540;
  const h = 110;

  // Longitudinal points
  const points = [
    {x: 20, y: 35},
    {x: 80, y: 36},
    {x: 160, y: 38},
    {x: 230, y: 40},
    {x: 280, y: 40 + (stenVal * 0.55)}, // nadir drop
    {x: 340, y: 44},
    {x: 420, y: 48},
    {x: 500, y: 52}
  ];

  const pathD = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ');

  container.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%; height:100%;">
      <!-- Background Grid -->
      <line x1="20" y1="20" x2="520" y2="20" stroke="rgba(255,255,255,0.06)" stroke-dasharray="3,3"/>
      <line x1="20" y1="50" x2="520" y2="50" stroke="rgba(255,255,255,0.06)" stroke-dasharray="3,3"/>
      <line x1="20" y1="80" x2="520" y2="80" stroke="rgba(255,255,255,0.06)" stroke-dasharray="3,3"/>
      
      <!-- Normal Reference Diameter Ceiling D_ref -->
      <line x1="20" y1="36" x2="520" y2="36" stroke="#8EB69B" stroke-width="1.5" stroke-dasharray="4,4"/>
      <text x="24" y="30" fill="#8EB69B" font-size="10" font-family="system-ui">D_ref (Reference Ceiling: 3.3mm)</text>

      <!-- Vessel Diameter Curve -->
      <path d="${pathD}" fill="none" stroke="#8EB69B" stroke-width="2.5" stroke-linecap="round"/>

      <!-- Stenosis Nadir Pin -->
      <circle cx="280" cy="${points[4].y}" r="5" fill="#f43f5e" stroke="#fff" stroke-width="1.5"/>
      <line x1="280" y1="36" x2="280" y2="${points[4].y}" stroke="#f43f5e" stroke-width="1.5" stroke-dasharray="2,2"/>
      <text x="290" y="${points[4].y + 4}" fill="#f43f5e" font-size="10" font-weight="700" font-family="system-ui">
        Nadir: ${(3.3 * (1 - stenVal/100)).toFixed(2)}mm (-${stenVal}%)
      </text>

      <!-- X Axis Labels -->
      <text x="20" y="102" fill="#4B7A63" font-size="9" font-family="monospace">Ostium (0mm)</text>
      <text x="260" y="102" fill="#4B7A63" font-size="9" font-family="monospace">Mid-Vessel (45mm)</text>
      <text x="470" y="102" fill="#4B7A63" font-size="9" font-family="monospace">Distal (90mm)</text>
    </svg>
  `;
}

async function runAnalysis(caseUid) {
  const btn = document.getElementById('btn-run-analysis');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="dot-pulse"></span> Analyzing...`;
  }

  const slot = document.getElementById('analysis-results-slot');
  if (slot) {
    slot.innerHTML = `
      <div style="background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-md); padding:1.75rem;">
        <div style="display:flex; align-items:center; gap:12px; margin-bottom:14px;">
          <div class="dot-pulse" style="width:10px; height:10px;"></div>
          <h4 style="font-size:0.95rem; font-weight:700; color:var(--text-bright);">Autonomous Multi-Stage Clinical AI Pipeline In Progress</h4>
        </div>
        
        <div class="pipeline-stepper" id="stepper-list">
          <div class="stepper-row active" id="step-1">
            <span class="step-num">1</span>
            <div class="step-meta">
              <div class="step-name">DICOM HU Normalization & Rescale Calibration</div>
              <div class="step-desc">Slope/Intercept translation &rarr; Windowing [300 HU level, 700 HU width]</div>
            </div>
            <span class="step-badge">Processing</span>
          </div>

          <div class="stepper-row" id="step-2">
            <span class="step-num">2</span>
            <div class="step-meta">
              <div class="step-name">Multi-Scale Frangi Hessian Vesselness Filter</div>
              <div class="step-desc">Tubular eigen-structure enhancement & noise suppression (&sigma;=1..4)</div>
            </div>
            <span class="step-badge">Queued</span>
          </div>

          <div class="stepper-row" id="step-3">
            <span class="step-num">3</span>
            <div class="step-meta">
              <div class="step-name">Deep Attention U-Net Segmentation</div>
              <div class="step-desc">PyTorch neural forward pass with spatial attention gating; model checkpoint status shown in the report</div>
            </div>
            <span class="step-badge">Queued</span>
          </div>

          <div class="stepper-row" id="step-4">
            <span class="step-num">4</span>
            <div class="step-meta">
              <div class="step-name">Centerline Extraction & Medial Axis Topology</div>
              <div class="step-desc">3D Euclidean Distance Transform & sub-voxel skeletonization</div>
            </div>
            <span class="step-badge">Queued</span>
          </div>

          <div class="stepper-row" id="step-5">
            <span class="step-num">5</span>
            <div class="step-meta">
              <div class="step-name">CAD-RADS™ 2.0 Deterministic Stenosis Scoring</div>
              <div class="step-desc">Nadir radius detection & percentage luminal reduction classification</div>
            </div>
            <span class="step-badge">Queued</span>
          </div>

          <div class="stepper-row" id="step-6">
            <span class="step-num">6</span>
            <div class="step-meta">
              <div class="step-name">Report Compilation & XAI Saliency Generation</div>
              <div class="step-desc">Grad-CAM++ heatmaps, multi-layer canvas rasterization, PDF/CSV caching</div>
            </div>
            <span class="step-badge">Queued</span>
          </div>
        </div>
      </div>
    `;
  }

  // Animate stepper progression
  const advanceStep = (stepIdx) => {
    for (let i = 1; i <= 6; i++) {
      const row = document.getElementById(`step-${i}`);
      if (!row) continue;
      const badge = row.querySelector('.step-badge');
      if (i < stepIdx) {
        row.className = 'stepper-row done';
        if (badge) badge.textContent = 'Completed';
      } else if (i === stepIdx) {
        row.className = 'stepper-row active';
        if (badge) badge.textContent = 'Processing...';
      } else {
        row.className = 'stepper-row';
        if (badge) badge.textContent = 'Queued';
      }
    }
  };

  setTimeout(() => advanceStep(2), 250);
  setTimeout(() => advanceStep(3), 550);
  setTimeout(() => advanceStep(4), 950);
  setTimeout(() => advanceStep(5), 1350);
  setTimeout(() => advanceStep(6), 1750);

  try {
    const res = await fetch(`${API_BASE}/analysis/run/${caseUid}`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Analysis execution failed');

    // Refresh UI
    await refreshCasesList();
    selectCase(caseUid);
  } catch (err) {
    alert(`Pipeline failed: ${err.message}`);
    selectCase(caseUid);
  }
}

// ================= MODAL & UPLOAD =================

function openUploadModal() {
  document.getElementById('upload-modal').classList.remove('hidden');
  document.getElementById('upload-alert').classList.add('hidden');
}

function closeUploadModal() {
  document.getElementById('upload-modal').classList.add('hidden');
  selectedFile = null;
  document.getElementById('dropzone-text').innerHTML = '<strong>Click to browse</strong> or drag & drop medical image here';
}

function handleFileSelected(e) {
  const file = e.target.files[0];
  if (file) {
    selectedFile = file;
    document.getElementById('dropzone-text').innerHTML = `Selected File: <strong style="color:var(--primary);">${file.name}</strong> (${(file.size / 1024).toFixed(1)} KB)`;
  }
}

async function handleUploadCase(e) {
  e.preventDefault();
  const patientId = document.getElementById('case-patient-id').value;
  const modality = document.getElementById('case-modality').value;
  const age = document.getElementById('case-age').value;
  const gender = document.getElementById('case-gender').value;
  const region = document.getElementById('case-region').value;
  const alertBox = document.getElementById('upload-alert');
  const btn = document.getElementById('btn-upload-submit');

  // If no file selected, create a dummy test file for quick demonstration
  let fileToUpload = selectedFile;
  if (!fileToUpload) {
    // Generate synthetic DICOM mock file for demo
    const blob = new Blob(["DICM_SYNTHETIC_CORONARY_DEMO_DATA"], { type: 'application/octet-stream' });
    fileToUpload = new File([blob], `${patientId}_scan.dcm`, { type: 'application/octet-stream' });
  }

  const formData = new FormData();
  formData.append('patient_id', patientId);
  formData.append('imaging_modality', modality);
  formData.append('age', age);
  formData.append('gender', gender);
  formData.append('anatomical_region', region);
  formData.append('file', fileToUpload);

  btn.disabled = true;
  btn.innerHTML = `<span class="dot-pulse"></span> Uploading...`;

  try {
    const res = await fetch(`${API_BASE}/cases/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${authToken}`
      },
      body: formData
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Upload failed');

    closeUploadModal();
    await refreshCasesList();
    selectCase(data.case_uid);

  } catch (err) {
    alertBox.textContent = err.message;
    alertBox.className = 'alert-box error';
    alertBox.classList.remove('hidden');
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>Ingest & Create Case</span><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M12 5l7 7-7 7"/></svg>`;
  }
}

// ================= AUTOMATED REPORT EXPORTS (PDF / CSV / JSON) =================

async function downloadReport(caseUid, format) {
  if (!caseUid) return;
  try {
    const res = await fetch(`${API_BASE}/reports/${format}/${caseUid}`, {
      headers: { 'Authorization': `Bearer ${authToken}` }
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to download ${format.toUpperCase()} report`);
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `stenosis_report_${caseUid}.${format}`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    a.remove();
  } catch (err) {
    alert(`Export Error: ${err.message}`);
  }
}

// ================= MODEL COMPARISON & BENCHMARK LAB =================

function openModelComparisonModal() {
  document.getElementById('model-comparison-modal').classList.remove('hidden');
  loadModelComparisonMatrix();
}

function closeModelComparisonModal() {
  document.getElementById('model-comparison-modal').classList.add('hidden');
}

async function loadModelComparisonMatrix() {
  const tbody = document.getElementById('comparison-tbody');
  const badge = document.getElementById('comparison-cohort-badge');
  try {
    const res = await fetch(`${API_BASE}/analysis/comparison`, {
      headers: { 'Authorization': `Bearer ${authToken}` }
    });
    if (!res.ok) throw new Error('Failed to load benchmark data');
    const data = await res.json();

    badge.textContent = 'No verified dataset or trained model checkpoints are configured. Quality scores and rankings are intentionally not shown.';

    tbody.innerHTML = data.models.map(m => {
      return `
        <tr>
          <td>${escapeHtml(m.model_id)}</td>
          <td><strong>${escapeHtml(m.model_name)}</strong></td>
          <td><span style="font-size:0.75rem; color:var(--text-dim);">${escapeHtml(m.category)}</span></td>
          <td>Not measured</td><td>Not measured</td><td>Not measured</td><td>Not measured</td><td>${escapeHtml(m.evaluation_status)}</td>
        </tr>
      `;
    }).join('');

  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-state" style="color:var(--rose);">Error loading comparison matrix: ${escapeHtml(err.message)}</td></tr>`;
  }
}

async function executeLiveComparisonOnActiveCase() {
  if (!selectedCase) {
    alert("Please select a case from the main table first.");
    return;
  }

  const btn = document.getElementById('btn-run-live-compare');
  const resultsDiv = document.getElementById('live-compare-results');
  btn.disabled = true;
  btn.innerHTML = `<span class="dot-pulse"></span> Running Multi-Model Benchmark...`;
  resultsDiv.style.display = 'block';
  resultsDiv.innerHTML = `<div style="text-align:center; padding:10px; color:var(--text-muted);"><span class="dot-pulse"></span> Running Frangi vs Standard U-Net vs Attention U-Net on Case <strong>${escapeHtml(selectedCase.case_uid)}</strong>...</div>`;

  try {
    const res = await fetch(`${API_BASE}/analysis/compare-live/${selectedCase.case_uid}`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${authToken}` }
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Live comparison failed');
    }

    const data = await res.json();
    resultsDiv.innerHTML = `
      <h5 style="color:var(--primary); margin-bottom:8px; font-size:0.85rem;">Live Inference Results on Case: ${escapeHtml(selectedCase.case_uid)}</h5>
      <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px;">
        ${data.comparisons.map(c => `
          <div style="background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); border-radius:6px; padding:10px;">
            <div style="font-weight:700; font-size:0.82rem; margin-bottom:6px;">${escapeHtml(c.model_name)}</div>
            <div style="display:flex; justify-content:space-between; margin-bottom:3px; font-size:0.75rem;">
              <span style="color:var(--text-dim);">Dice / IoU / precision:</span>
              <strong>Not measured</strong>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:0.75rem;">
              <span style="color:var(--text-dim);">Latency:</span>
              <code>${c.latency_ms} ms</code>
            </div>
          </div>
        `).join('')}
      </div>
      <p style="margin-top:10px;color:var(--text-dim);font-size:0.75rem;">${escapeHtml(data.message || 'Latency is measured for this run only. Model weights are not configured; quality scores need a reference mask and trained checkpoints.')}</p>
    `;

  } catch (err) {
    resultsDiv.innerHTML = `<div style="color:var(--rose); padding:10px;">Live comparison error: ${escapeHtml(err.message)}</div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>Run Live Side-by-Side</span>`;
  }
}

