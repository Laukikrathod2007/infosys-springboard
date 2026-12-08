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
  document.body.classList.remove('in-workspace');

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
  const dashBadges = document.getElementById('dashboard-header-badges');
  if (navLinks) navLinks.classList.add('hidden');
  if (dashBadges) dashBadges.classList.remove('hidden');
  document.body.classList.add('in-workspace');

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
    if (statusBadge) {
      statusBadge.innerHTML = `<i></i>${trained ? 'Trained model loaded · research use' : 'Demo mode · no trained model'}`;
      statusBadge.classList.toggle('warn', !trained);
    }
    wsHealth = health;
  } catch (_) {
    if (statusBadge) { statusBadge.innerHTML = '<i></i>Service unavailable'; statusBadge.classList.add('warn'); }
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
  document.body.classList.remove('in-workspace');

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
  const list = document.getElementById('case-list');
  try {
    const res = await fetch(`${API_BASE}/cases`, { headers: { 'Authorization': `Bearer ${authToken}` } });
    if (res.status === 401) { handleLogout(); return; }
    const cases = await res.json();
    currentCases = cases;
    updateSaaSStatsRibbon(cases);
    renderCasesTable(cases);
    if (selectedCase) {
      const updated = cases.find(c => c.case_uid === selectedCase.case_uid);
      if (updated) selectCase(updated.case_uid, wsTab);
    } else {
      showWorkspaceHome();  // start on the home screen, not an arbitrary case
    }
  } catch (err) {
    console.error('Failed to load cases:', err);
    if (list) list.innerHTML = '<p class="ws-empty ws-error">Could not reach the API server.</p>';
  }
}

function updateSaaSStatsRibbon(cases) {
  const el = document.getElementById('cases-count-badge');
  if (el) el.textContent = cases.length;
}

// ================= WORKSPACE HOME (shown when no case is open) =================
let wsHealth = null;
let wsEval = null;

async function loadWorkspaceFacts() {
  const auth = { headers: { 'Authorization': `Bearer ${authToken}` } };
  const [h, e] = await Promise.allSettled([
    fetch(`${API_BASE}/health`).then(r => r.ok ? r.json() : null),
    fetch(`${API_BASE}/analysis/comparison`, auth).then(r => r.ok ? r.json() : null),
  ]);
  wsHealth = h.status === 'fulfilled' ? h.value : null;
  wsEval = e.status === 'fulfilled' ? e.value : null;
}

function showWorkspaceHome() {
  selectedCase = null;
  wsAnalysis = null;
  document.querySelectorAll('.ws-case').forEach(el => { el.classList.remove('active'); el.setAttribute('aria-selected', 'false'); });
  renderWorkspaceHome();
  if (!wsEval) loadWorkspaceFacts().then(() => { if (!selectedCase) renderWorkspaceHome(); });
}

function relTime(iso) {
  const t = new Date(iso).getTime();
  if (!t) return '';
  const s = Math.max(0, (Date.now() - t) / 1000);
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}

function renderWorkspaceHome() {
  const body = document.getElementById('inspect-body');
  if (!body) return;
  const cases = currentCases || [];
  const by = s => cases.filter(c => c.analysis_status === s).length;
  const done = by('COMPLETED'), failed = by('FAILED');
  const waiting = cases.length - done - failed - by('PROCESSING');
  const name = (currentUser && (currentUser.full_name || currentUser.email)) || 'there';
  const hour = new Date().getHours();
  const greet = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
  const trained = wsHealth ? wsHealth.trained_checkpoint_loaded === true : null;

  // Seven-day intake, from case creation dates.
  const days = [...Array(7)].map((_, i) => { const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - (6 - i)); return d; });
  const counts = days.map(d => cases.filter(c => { const t = new Date(c.created_at); return t >= d && t < new Date(d.getTime() + 864e5); }).length);
  const peak = Math.max(1, ...counts);
  const bars = days.map((d, i) => `
    <div class="wh-bar" title="${counts[i]} case${counts[i] === 1 ? '' : 's'}">
      <i style="height:${Math.max(4, (counts[i] / peak) * 100)}%" class="${counts[i] ? '' : 'zero'}"></i>
      <span>${d.toLocaleDateString(undefined, { weekday: 'short' }).slice(0, 2)}</span>
    </div>`).join('');

  // Status donut.
  const segs = [[done, '#235347'], [waiting, '#C9D8CD'], [failed, '#C8574A']];
  let acc = 0;
  const total = Math.max(1, cases.length);
  const arcs = segs.map(([n, col]) => {
    const len = (n / total) * 100;
    const arc = n ? `<circle r="15.915" cx="18" cy="18" fill="none" stroke="${col}" stroke-width="4" stroke-dasharray="${len} ${100 - len}" stroke-dashoffset="${-acc}" />` : '';
    acc += len;
    return arc;
  }).join('');

  const seg = wsEval && wsEval.models && wsEval.models.find(m => m.model_id === 'attention_unet');
  const les = wsEval && wsEval.lesion_localisation;
  const pct = v => (v == null ? '–' : (v * 100).toFixed(1) + '%');
  const num = v => (v == null ? '–' : Number(v).toFixed(3));

  const recent = [...cases].sort((p, q) => new Date(q.created_at) - new Date(p.created_at)).slice(0, 6);
  const next = cases.find(c => c.analysis_status !== 'COMPLETED');

  body.innerHTML = `
    <header class="wh-hero">
      <div>
        <span class="ws-crumb">Workspace</span>
        <h2>${greet}, ${escapeHtml(name.split(',')[0])}</h2>
        <p>${cases.length ? `${cases.length} case${cases.length === 1 ? '' : 's'} in your workspace. ${waiting ? `${waiting} still need${waiting === 1 ? 's' : ''} an analysis.` : 'Every case has been analysed.'}` : 'No cases yet. Upload an angiogram to start.'}</p>
      </div>
      <div class="wh-hero-actions">
        ${next ? `<button class="btn btn-secondary" onclick="selectCase('${escapeHtml(next.case_uid)}','overview')">Open next unanalysed</button>` : ''}
        <button class="btn btn-primary" onclick="openUploadModal()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 5v14M5 12h14"/></svg> New case</button>
      </div>
    </header>

    <section class="wh-kpis">
      <div class="wh-kpi"><span>Cases</span><b>${cases.length}</b><em>visible to your account</em></div>
      <div class="wh-kpi"><span>Analysed</span><b>${done}</b><em>${cases.length ? Math.round((done / cases.length) * 100) : 0}% of cases</em></div>
      <div class="wh-kpi"><span>Waiting</span><b>${waiting}</b><em>uploaded, not analysed</em></div>
      <div class="wh-kpi ${trained === false ? 'warn' : ''}"><span>Model</span><b>${trained == null ? '…' : trained ? 'Ready' : 'Demo'}</b><em>${trained ? 'trained ARCADE checkpoint' : trained === false ? 'no trained checkpoint' : 'checking'}</em></div>
    </section>

    <section class="wh-grid">
      <div class="wh-card">
        <div class="wh-card-head"><h4>Case intake</h4><span>last 7 days</span></div>
        <div class="wh-bars">${bars}</div>
      </div>
      <div class="wh-card">
        <div class="wh-card-head"><h4>Case status</h4><span>${cases.length} total</span></div>
        <div class="wh-donut">
          <svg viewBox="0 0 36 36" role="img" aria-label="${done} analysed, ${waiting} waiting, ${failed} failed">
            <circle r="15.915" cx="18" cy="18" fill="none" stroke="var(--paper-2)" stroke-width="4"/>${arcs}
            <text x="18" y="19.5" text-anchor="middle">${cases.length ? Math.round((done / cases.length) * 100) : 0}%</text>
          </svg>
          <ul>
            <li><i style="background:#235347"></i>Analysed <b>${done}</b></li>
            <li><i style="background:#C9D8CD"></i>Waiting <b>${waiting}</b></li>
            <li><i style="background:#C8574A"></i>Failed <b>${failed}</b></li>
          </ul>
        </div>
      </div>
      <div class="wh-card wh-model">
        <div class="wh-card-head"><h4>Model performance</h4><span>measured, ARCADE test split</span></div>
        ${seg ? `
        <div class="wh-metric"><div><b>${num(seg.dice_similarity_coefficient)}</b><span>Dice &middot; vessel overlap</span></div><i class="wh-meter"><i style="width:${(seg.dice_similarity_coefficient || 0) * 100}%"></i></i></div>
        ${les ? `<div class="wh-metric"><div><b>${pct(les.recall)}</b><span>lesions found (recall)</span></div><i class="wh-meter"><i style="width:${(les.recall || 0) * 100}%"></i></i></div>
        <div class="wh-metric"><div><b>${pct(les.precision)}</b><span>candidates that were real</span></div><i class="wh-meter amber"><i style="width:${(les.precision || 0) * 100}%"></i></i></div>` : ''}
        <p class="wh-fine">300 unseen images each. ${les ? `Lesion F1 ${num(les.f1)} vs ${num(les.baseline_f1)} for random placement.` : ''}</p>` : '<p class="rv-muted">No evaluation report found.</p>'}
        <button class="wh-link" onclick="openModelComparisonModal()">Full evaluation &rarr;</button>
      </div>
    </section>

    <section class="wh-grid wh-grid-2">
      <div class="wh-card">
        <div class="wh-card-head"><h4>Recent cases</h4><span>newest first</span></div>
        ${recent.length ? `<div class="wh-table">
          ${recent.map(c => `
            <button class="wh-row" onclick="selectCase('${escapeHtml(c.case_uid)}')">
              <span class="wh-row-main"><b>${escapeHtml(c.patient_id)}</b><em>${escapeHtml(c.case_uid)}</em></span>
              <span class="wh-row-mod">${escapeHtml(c.imaging_modality)}</span>
              <span class="ws-st ws-st-${statusKey(c.analysis_status)}">${escapeHtml(statusLabel(c.analysis_status))}</span>
              <span class="wh-row-time">${escapeHtml(relTime(c.created_at))}</span>
            </button>`).join('')}
        </div>` : '<p class="rv-muted">Nothing here yet.</p>'}
      </div>
      <div class="wh-card">
        <div class="wh-card-head"><h4>How a case works</h4><span>about 1 to 3 s on CPU</span></div>
        <ol class="wh-flow">
          <li><b>Upload</b><span>DICOM, PNG, NIfTI or NumPy. DICOM identifiers are removed.</span></li>
          <li><b>Analyse</b><span>Vessel mask, centerline, width profile and uncertainty map.</span></li>
          <li><b>Review</b><span>Up to 5 ranked candidates, each with a zoomed crop and diameter graph.</span></li>
          <li><b>Export</b><span>PDF, CSV or JSON, each with the research-use notice.</span></li>
        </ol>
      </div>
    </section>
    <p class="ws-fine">Research prototype. Not clinically validated. Do not use for patient care.</p>`;
}

function handleCaseSearch(e) {
  const q = e.target.value.toLowerCase().trim();
  renderCasesTable(!q ? currentCases : currentCases.filter(c =>
    [c.case_uid, c.patient_id, c.imaging_modality, c.analysis_status].some(v => v && String(v).toLowerCase().includes(q))));
}

const CASE_STATUS_LABEL = { COMPLETED: 'Analysed', PENDING: 'Not analysed', PROCESSING: 'Running', FAILED: 'Failed', UPLOADED: 'Not analysed' };
const statusLabel = s => CASE_STATUS_LABEL[s] || (s ? s.charAt(0) + s.slice(1).toLowerCase() : 'Unknown');
const statusKey = s => String(s || 'unknown').toLowerCase().replace(/[^a-z0-9_-]/g, '');

function renderCasesTable(cases) {
  const list = document.getElementById('case-list');
  if (!list) return;
  if (!cases.length) {
    list.innerHTML = '<p class="ws-empty">No cases match.</p>';
    return;
  }
  list.innerHTML = cases.map(c => {
    const on = selectedCase && selectedCase.case_uid === c.case_uid;
    return `
      <button class="ws-case${on ? ' active' : ''}" role="option" aria-selected="${on}" data-case-uid="${escapeHtml(c.case_uid)}">
        <span class="ws-case-top"><b>${escapeHtml(c.patient_id)}</b><span class="ws-st ws-st-${statusKey(c.analysis_status)}">${escapeHtml(statusLabel(c.analysis_status))}</span></span>
        <span class="ws-case-sub">${escapeHtml(c.case_uid)} &middot; ${escapeHtml(c.imaging_modality)}${c.created_at ? ` &middot; ${escapeHtml(relTime(c.created_at))}` : ''}</span>
      </button>`;
  }).join('');
  list.onclick = (event) => {
    const item = event.target.closest('[data-case-uid]');
    if (item) selectCase(item.dataset.caseUid);
  };
}

// ================= CASE WORKSPACE (Overview / Review / Report) =================
let wsTab = 'overview';
let wsAnalysis = null;

async function selectCase(caseUid, tab) {
  const c = currentCases.find(item => item.case_uid === caseUid);
  if (!c) return;
  const switching = !selectedCase || selectedCase.case_uid !== caseUid;
  selectedCase = c;
  document.querySelectorAll('.ws-case').forEach(el => {
    const on = el.dataset.caseUid === caseUid;
    el.classList.toggle('active', on);
    el.setAttribute('aria-selected', on);
  });

  wsAnalysis = null;
  try {
    const aRes = await fetch(`${API_BASE}/analysis/case/${encodeURIComponent(c.case_uid)}`, { headers: { 'Authorization': `Bearer ${authToken}` } });
    if (aRes.ok) wsAnalysis = await aRes.json();
  } catch (e) { /* no analysis yet */ }

  wsTab = tab || (switching ? (wsAnalysis ? 'review' : 'overview') : wsTab);
  if (!wsAnalysis && wsTab !== 'overview') wsTab = 'overview';
  renderWorkspace();
}

function renderWorkspace() {
  const body = document.getElementById('inspect-body');
  const c = selectedCase;
  if (!body || !c) return;
  const a = wsAnalysis;
  const uid = escapeHtml(c.case_uid);
  const tabs = [['overview', 'Overview'], ['source', 'Source'], ['review', 'Review'], ['vessels', 'Vessels'],
                ['verdicts', 'Verdicts'], ['history', 'History'], ['report', 'Report']];
  body.innerHTML = `
    <header class="ws-head">
      <div>
        <span class="ws-crumb"><a href="#dashboard" onclick="event.preventDefault(); showWorkspaceHome()">Workspace</a> / ${uid}</span>
        <h2>${escapeHtml(c.patient_id)}</h2>
        <div class="ws-meta">
          <span>${escapeHtml(c.imaging_modality)}</span><span>${escapeHtml(c.anatomical_region)}</span>
          <span>${escapeHtml(c.gender || 'N/A')}, ${escapeHtml(c.age ?? 'N/A')}y</span>
          <span class="ws-st ws-st-${statusKey(c.analysis_status)}">${escapeHtml(statusLabel(c.analysis_status))}</span>
        </div>
      </div>
      <div class="ws-head-actions">
        <button class="btn ${a ? 'btn-secondary' : 'btn-primary'}" id="btn-run-analysis" onclick="runAnalysis('${uid}')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M6 4l14 8-14 8z"/></svg>
          <span>${a ? 'Re-run analysis' : 'Run analysis'}</span>
        </button>
      </div>
    </header>
    <nav class="ws-tabs" role="tablist">
      ${tabs.map(([k, label]) => `<button role="tab" class="ws-tab${wsTab === k ? ' active' : ''}" aria-selected="${wsTab === k}" ${!a && !['overview', 'history'].includes(k) ? 'disabled title="Run the analysis first"' : ''} onclick="switchWsTab('${k}')">${label}</button>`).join('')}
    </nav>
    <div id="analysis-results-slot" class="ws-panel">${renderWsTab(c, a)}</div>`;
  if (a && wsTab === 'review') setTimeout(() => loadRealOverlays(c.case_uid), 30);
  if (a && (wsTab === 'source' || wsTab === 'vessels')) setTimeout(() => loadOverlayInto(c.case_uid), 30);
  if (a && wsTab === 'verdicts') { loadVerdicts(c.case_uid); setTimeout(() => loadLesionCrops(c.case_uid), 30); }
  if (wsTab === 'history') loadHistory(c.case_uid);
  const strip = body.querySelector('.ws-tabs');
  const active = strip && strip.querySelector('.ws-tab.active');
  if (active) moveTabInk(strip, active, false);
}

// Sliding underline under the active tab.
function moveTabInk(strip, tab, animate = true) {
  let ink = strip.querySelector('.ws-ink');
  if (!ink) { ink = document.createElement('span'); ink.className = 'ws-ink'; strip.appendChild(ink); }
  if (!animate) ink.style.transition = 'none';
  ink.style.width = `${tab.offsetWidth - 20}px`;
  ink.style.transform = `translateX(${tab.offsetLeft + 10}px)`;
  if (!animate) requestAnimationFrame(() => { ink.style.transition = ''; });
}

async function authedBlob(url) {
  const res = await fetch(url, { headers: { 'Authorization': `Bearer ${authToken}` } });
  if (!res.ok) throw new Error(String(res.status));
  return URL.createObjectURL(await res.blob());
}

// Fill every <img data-overlay="kind"> in the panel.
async function loadOverlayInto(caseUid) {
  for (const img of document.querySelectorAll('#analysis-results-slot img[data-overlay]')) {
    const kind = img.dataset.overlay;
    if (!['segmentation', 'uncertainty', 'gradcam', 'input'].includes(kind)) continue;
    try { img.src = await authedBlob(`${API_BASE}/analysis/overlay/${encodeURIComponent(caseUid)}/${kind}`); }
    catch (e) { img.closest('.sv-frame')?.classList.add('sv-missing'); }
  }
}

// ---------- Source tab ----------
function renderSourceTab(c, a) {
  const steps = [
    ['Read', c.imaging_modality === 'XA' || /png/i.test(c.file_path || '') ? 'Image decoded as grayscale.' : 'DICOM/NIfTI/NumPy decoded; DICOM uses the cardiac window and spacing if present.'],
    ['Resize', 'Scaled to 256 × 256, the size the model was trained at.'],
    ['Normalise', 'Pixel values scaled to 0–1, exactly as in training.'],
    ['Denoise', 'Light bilateral filter that keeps vessel edges sharp.'],
  ];
  return `
    <div class="sv-pair">
      <figure class="sv-frame"><img data-overlay="input" alt="Model input"><figcaption><b>Model input</b><span>256 × 256 after preprocessing</span></figcaption></figure>
      <figure class="sv-frame"><img data-overlay="segmentation" alt="Segmentation result"><figcaption><b>Model output</b><span>vessel mask, centerline and candidates</span></figcaption></figure>
    </div>
    <section class="ws-block">
      <h4 class="ws-h">Preprocessing applied</h4>
      <ol class="sv-steps">${steps.map(([t, d], i) => `<li style="--i:${i}"><span class="n">${i + 1}</span><div><b>${t}</b><p>${escapeHtml(d)}</p></div></li>`).join('')}</ol>
    </section>
    <dl class="ws-prov">
      <div><dt>Modality</dt><dd>${escapeHtml(c.imaging_modality)}</dd></div>
      <div><dt>Region</dt><dd>${escapeHtml(c.anatomical_region)}</dd></div>
      <div><dt>Uploaded</dt><dd>${escapeHtml(new Date(c.created_at).toLocaleString())}</dd></div>
      <div><dt>Pixel spacing</dt><dd>Not calibrated <span class="rv-muted">(widths are relative)</span></dd></div>
    </dl>
    <p class="ws-fine">Identifiers in DICOM headers are removed at upload. Text burned into the pixels is not removed, so only upload de-identified images.</p>`;
}

// ---------- Vessels tab ----------
let vesselSort = 'length';

function renderVesselsTab(a) {
  const segs = [...(a.vessel_segments_json || [])];
  if (!segs.length) return '<div class="ws-start"><div><h4>No vessel table for this run</h4><p>It was analysed before vessel tables existed. Re-run the analysis to compute it.</p></div></div>';
  const key = { length: s => -s.length, width: s => -s.mean_diameter, narrow: s => s.min_diameter / (s.max_diameter || 1), lesions: s => -s.lesions }[vesselSort];
  segs.sort((p, q) => key(p) - key(q));
  const total = segs.reduce((n, s) => n + s.length, 0);
  const withLesion = segs.filter(s => s.lesions).length;
  const maxLen = Math.max(...segs.map(s => s.length), 1);
  const sortBtn = (k, label) => `<button class="vs-sort${vesselSort === k ? ' active' : ''}" onclick="vesselSort='${k}'; renderWorkspace()">${label}</button>`;
  return `
    <div class="ws-summary">
      <div class="ws-kpi"><span>Segments traced</span><b>${segs.length}</b><em>split at branch points</em></div>
      <div class="ws-kpi"><span>Total length</span><b>${Math.round(total)}</b><em>pixels at 256 × 256</em></div>
      <div class="ws-kpi"><span>Branch points</span><b>${escapeHtml(a.bifurcation_count)}</b><em>junctions found</em></div>
      <div class="ws-kpi"><span>With candidates</span><b>${withLesion}</b><em>segments with a top-5 candidate</em></div>
    </div>
    <div class="vs-wrap">
      <figure class="sv-frame vs-map">
        <img data-overlay="segmentation" alt="Segmentation with centerline">
        <svg class="vs-pin" viewBox="0 0 256 256" aria-hidden="true"><circle id="vs-pin" r="0" cx="0" cy="0"/></svg>
        <figcaption><b>Hover a row</b><span>to find the segment on the image</span></figcaption>
      </figure>
      <div class="vs-table-card">
        <div class="vs-tools"><span>Sort by</span>${sortBtn('length', 'Length')}${sortBtn('width', 'Width')}${sortBtn('narrow', 'Width change')}${sortBtn('lesions', 'Candidates')}</div>
        <div class="vs-table" role="table">
          <div class="vs-row vs-headrow" role="row"><span>Segment</span><span>Length</span><span>Width (min · mean · max)</span><span>Branch</span><span>Cand.</span></div>
          ${segs.map(s => `
            <div class="vs-row" role="row" tabindex="0" onmouseenter="pinSegment(${s.centre.x},${s.centre.y})" onfocus="pinSegment(${s.centre.x},${s.centre.y})" onmouseleave="pinSegment()">
              <span class="vs-id">S${escapeHtml(s.segment_id)}</span>
              <span><i class="vs-len"><i style="width:${(s.length / maxLen) * 100}%"></i></i>${s.length}</span>
              <span class="vs-w"><b>${s.min_diameter}</b> · ${s.mean_diameter} · ${s.max_diameter}</span>
              <span>${s.touches_branch ? '<i class="vs-dot" title="touches a branch point"></i>' : '–'}</span>
              <span>${s.lesions ? `<em class="vs-cand">${s.lesions}</em>` : '–'}</span>
            </div>`).join('')}
        </div>
        <p class="ws-fine">Widths come from the distance transform of the predicted mask, in uncalibrated units. Short segments near branch points are the least reliable.</p>
      </div>
    </div>`;
}

function pinSegment(x, y) {
  const pin = document.getElementById('vs-pin');
  if (!pin) return;
  if (x == null) { pin.setAttribute('r', '0'); return; }
  pin.setAttribute('cx', x); pin.setAttribute('cy', y); pin.setAttribute('r', '9');
}

// ---------- Verdicts tab ----------
let verdictState = null;
const VERDICT_LABEL = { confirmed: 'Confirmed', rejected: 'Not a lesion', unsure: 'Unsure' };

function renderVerdictsTab(a) {
  const ranked = [...(a.stenosis_findings_json || [])].sort((p, q) => (p.rank ?? 999) - (q.rank ?? 999));
  const primary = ranked.filter((f, i) => (f.tier ? f.tier === 'primary' : i < 5));
  if (!primary.length) return '<div class="ws-start"><div><h4>No candidates to review</h4><p>The detector found no narrowing of 25% or more on this image.</p></div></div>';
  return `
    <div class="vd-head">
      <div><h4>Your verdict on each candidate</h4><p>Saved with your name and time. Earlier verdicts are kept. The model output and exports do not change.</p></div>
      <div class="vd-progress" id="vd-progress"><span>Loading…</span></div>
    </div>
    <div class="vd-list">
      ${primary.map((f, i) => {
        const n = (a.stenosis_findings_json || []).indexOf(f) + 1;
        const id = escapeHtml(f.lesion_id);
        return `
        <article class="vd-item" data-lesion-id="${id}" style="--i:${i}">
          <div class="rv-crop"><img data-lesion="${n}" alt="Candidate ${i + 1}"><span class="rv-rank">#${i + 1}</span></div>
          <div class="vd-body">
            <div class="vd-top"><b>${escapeHtml(f.stenosis_percentage)}% narrowing</b><span class="vd-current" data-current="${id}"></span></div>
            <p class="rv-muted">Width ${escapeHtml(f.d_stenosis_mm)} vs ${escapeHtml(f.d_reference_mm)} nearby · spread ${f.local_uncertainty != null ? f.local_uncertainty.toFixed(3) : 'n/a'}</p>
            <div class="vd-actions" role="group" aria-label="Verdict for candidate ${i + 1}">
              <button class="vd-btn ok" data-v="confirmed" onclick="saveVerdict('${id}','confirmed')">Confirm</button>
              <button class="vd-btn no" data-v="rejected" onclick="saveVerdict('${id}','rejected')">Not a lesion</button>
              <button class="vd-btn maybe" data-v="unsure" onclick="saveVerdict('${id}','unsure')">Unsure</button>
            </div>
            <input class="vd-note" maxlength="1000" placeholder="Optional note" data-note="${id}">
          </div>
        </article>`;
      }).join('')}
    </div>
    <section class="ws-block"><h4 class="ws-h">Verdict log</h4><div id="vd-log" class="hx-list"><p class="rv-muted">Loading…</p></div></section>`;
}

async function loadVerdicts(caseUid) {
  try {
    const res = await fetch(`${API_BASE}/review/${encodeURIComponent(caseUid)}/verdicts`, { headers: { 'Authorization': `Bearer ${authToken}` } });
    if (!res.ok) throw new Error(String(res.status));
    verdictState = await res.json();
  } catch (e) { verdictState = null; }
  paintVerdicts();
}

function paintVerdicts() {
  const s = verdictState;
  const items = document.querySelectorAll('.vd-item');
  const prog = document.getElementById('vd-progress');
  const log = document.getElementById('vd-log');
  if (!s) { if (prog) prog.innerHTML = '<span>Could not load verdicts</span>'; return; }
  let reviewed = 0;
  items.forEach(el => {
    const id = el.dataset.lesionId;
    const cur = s.current[id];
    if (cur) reviewed++;
    el.dataset.verdict = cur ? cur.verdict : '';
    el.querySelectorAll('.vd-btn').forEach(b => {
      b.classList.toggle('on', cur && b.dataset.v === cur.verdict);
      b.disabled = !s.can_review;
      if (!s.can_review) b.title = 'Only radiologists and administrators can record verdicts';
    });
    const tag = el.querySelector('.vd-current');
    if (tag) tag.innerHTML = cur ? `<em class="vd-tag vd-${cur.verdict}">${VERDICT_LABEL[cur.verdict]}</em>` : '<em class="vd-tag">Not reviewed</em>';
    const note = el.querySelector('.vd-note');
    if (note) note.disabled = !s.can_review;
  });
  if (prog) {
    const total = items.length;
    prog.innerHTML = `<span><b>${reviewed}</b> of ${total} reviewed</span><i class="wh-meter"><i style="width:${total ? (reviewed / total) * 100 : 0}%"></i></i>`;
  }
  if (log) {
    log.innerHTML = s.history.length ? s.history.map(h => `
      <div class="hx-item"><i class="hx-dot vd-${escapeHtml(h.verdict)}"></i>
        <div><b>${escapeHtml(h.lesion_id)} · ${escapeHtml(VERDICT_LABEL[h.verdict] || h.verdict)}</b>
        <span>${escapeHtml(h.reviewer || 'unknown')} · ${escapeHtml(relTime(h.created_at))}</span>
        ${h.note ? `<p>${escapeHtml(h.note)}</p>` : ''}</div></div>`).join('') : '<p class="rv-muted">No verdicts recorded yet.</p>';
  }
}

async function saveVerdict(lesionId, verdict) {
  if (!selectedCase) return;
  const noteEl = document.querySelector(`.vd-note[data-note="${CSS.escape(lesionId)}"]`);
  const btns = document.querySelectorAll(`.vd-item[data-lesion-id="${CSS.escape(lesionId)}"] .vd-btn`);
  btns.forEach(b => { b.disabled = true; });
  try {
    const res = await fetch(`${API_BASE}/review/${encodeURIComponent(selectedCase.case_uid)}/verdicts`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${authToken}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ lesion_id: lesionId, verdict, note: noteEl ? noteEl.value : null }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Could not save');
    if (noteEl) noteEl.value = '';
    await loadVerdicts(selectedCase.case_uid);
    const item = document.querySelector(`.vd-item[data-lesion-id="${CSS.escape(lesionId)}"]`);
    if (item) { item.classList.remove('vd-saved'); void item.offsetWidth; item.classList.add('vd-saved'); }
  } catch (e) {
    alert(`Verdict not saved: ${e.message}`);
    paintVerdicts();
  }
}

// ---------- History tab ----------
const EVENT_LABEL = {
  CASE_UPLOADED: 'Case uploaded', AI_ANALYSIS_EXECUTED: 'Analysis run', MODEL_COMPARISON_EXECUTED: 'Model comparison run',
  REPORT_EXPORTED_PDF: 'PDF exported', REPORT_EXPORTED_CSV: 'CSV exported', REPORT_EXPORTED_JSON: 'JSON exported',
  LESION_VERDICT_RECORDED: 'Verdict recorded',
};

function renderHistoryTab() {
  return `
    <div class="hx-grid">
      <section class="wh-card"><div class="wh-card-head"><h4>Analysis runs</h4><span>newest first</span></div><div id="hx-runs"><p class="rv-muted">Loading…</p></div></section>
      <section class="wh-card"><div class="wh-card-head"><h4>Activity</h4><span>audit trail</span></div><div id="hx-events" class="hx-list"><p class="rv-muted">Loading…</p></div></section>
    </div>`;
}

async function loadHistory(caseUid) {
  const runsEl = document.getElementById('hx-runs');
  const evEl = document.getElementById('hx-events');
  try {
    const res = await fetch(`${API_BASE}/review/${encodeURIComponent(caseUid)}/history`, { headers: { 'Authorization': `Bearer ${authToken}` } });
    if (!res.ok) throw new Error(String(res.status));
    const h = await res.json();
    if (runsEl) runsEl.innerHTML = h.runs.length ? `
      <div class="hx-runs">
        <div class="hx-run hx-runhead"><span>When</span><span>Candidates</span><span>Max narrowing</span><span>Uncertain</span><span>Time</span></div>
        ${h.runs.map((r, i) => `
          <div class="hx-run${i === 0 ? ' latest' : ''}">
            <span>${escapeHtml(new Date(r.created_at).toLocaleString())}${i === 0 ? ' <em class="hx-latest">latest</em>' : ''}</span>
            <span>${escapeHtml(r.candidates)}</span>
            <span>${escapeHtml(r.max_stenosis_percentage)}%</span>
            <span>${r.uncertain_vessel_fraction != null ? Math.round(r.uncertain_vessel_fraction * 100) + '%' : '–'}</span>
            <span>${escapeHtml(r.execution_time_seconds)}s</span>
          </div>`).join('')}
      </div>
      <p class="ws-fine">Runs on the same image with the same model should match. A difference means the model or settings changed.</p>` : '<p class="rv-muted">No runs yet.</p>';
    if (evEl) evEl.innerHTML = h.events.length ? h.events.map(e => `
      <div class="hx-item"><i class="hx-dot"></i><div><b>${escapeHtml(EVENT_LABEL[e.action] || e.action)}</b>
        <span>${escapeHtml(e.role)} · ${escapeHtml(relTime(e.timestamp))}</span></div></div>`).join('') : '<p class="rv-muted">No recorded activity.</p>';
  } catch (e) {
    if (runsEl) runsEl.innerHTML = '<p class="rv-muted">Could not load history.</p>';
    if (evEl) evEl.innerHTML = '';
  }
}

function switchWsTab(tab) {
  if (!wsAnalysis && !['overview', 'history'].includes(tab)) return;
  wsTab = tab;
  renderWorkspace();
}

function renderWsTab(c, a) {
  if (wsTab === 'history') return renderHistoryTab();
  if (!a) return renderOverviewTab(c, a);
  switch (wsTab) {
    case 'source': return renderSourceTab(c, a);
    case 'review': return renderReviewTab(a);
    case 'vessels': return renderVesselsTab(a);
    case 'verdicts': return renderVerdictsTab(a);
    case 'report': return renderReportTab(c, a);
    default: return renderOverviewTab(c, a);
  }
}

function renderOverviewTab(c, a) {
  const uid = escapeHtml(c.case_uid);
  const steps = [
    ['Prepare', 'Grayscale, resize to 256×256, light denoising. Same steps as training.'],
    ['Segment', 'Attention U-Net marks every vessel pixel. Flipped copies measure uncertainty.'],
    ['Trace', 'Mask thinned to a centerline and split into segments at branch points.'],
    ['Measure', 'Width compared with nearby vessel; drops of 25% or more become candidates.'],
    ['Report', 'Overlays, lesion evidence and PDF / CSV / JSON export.'],
  ];
  const done = !!a;
  const top = a ? (a.stenosis_findings_json || []).filter((f, i) => (f.tier ? f.tier === 'primary' : i < 5)) : [];
  const rel = a && a.reliability_json;
  const summary = a ? `
    <div class="ws-summary">
      <div class="ws-kpi"><span>Candidates to check</span><b>${top.length}</b><em>strongest first, top 5</em></div>
      <div class="ws-kpi"><span>Largest narrowing</span><b>${escapeHtml(a.max_stenosis_percentage)}%</b><em>estimate, not validated</em></div>
      <div class="ws-kpi"><span>Uncertain vessel</span><b>${rel ? Math.round(rel.uncertain_vessel_fraction * 100) + '%' : '–'}</b><em>${rel ? 'pixels that change when flipped' : 're-run to compute'}</em></div>
      <div class="ws-kpi"><span>Run time</span><b>${escapeHtml(a.execution_time_seconds)}s</b><em>CPU, full pipeline</em></div>
    </div>
    <button class="ws-cta" onclick="switchWsTab('review')">Open the review
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M13 6l6 6-6 6"/></svg></button>` : `
    <div class="ws-start">
      <div><h4>This case has not been analysed yet</h4>
      <p>Analysis takes about 1 to 3 seconds on CPU. Nothing is sent outside this server.</p></div>
      <button class="btn btn-primary" onclick="runAnalysis('${uid}')">Run analysis</button>
    </div>`;
  return `
    ${summary}
    <section class="ws-block">
      <h4 class="ws-h">What the pipeline does</h4>
      <ol class="ws-steps">${steps.map(([t, d], i) => `<li class="${done ? 'done' : ''}"><span class="n">${done ? '✓' : i + 1}</span><div><b>${t}</b><p>${d}</p></div></li>`).join('')}</ol>
    </section>
    <p class="ws-fine">Research prototype. Results are not clinically validated and must not be used for patient care.</p>`;
}

function renderReviewTab(a) {
  return `
    <div class="rv-card rv-first">
      <div class="rv-head">
        <div><span class="rv-eyebrow">Model output</span><h5>Real inference on this image</h5></div>
        <div class="rv-tabs" role="tablist" aria-label="Overlay">
          <button role="tab" class="rv-tab active" data-kind="segmentation" onclick="switchOverlay('segmentation')">Segmentation</button>
          <button role="tab" class="rv-tab" data-kind="uncertainty" onclick="switchOverlay('uncertainty')">Uncertainty</button>
          <button role="tab" class="rv-tab" data-kind="gradcam" onclick="switchOverlay('gradcam')">Grad-CAM++</button>
        </div>
      </div>
      <div class="rv-stage">
        <img id="real-overlay-segmentation" class="rv-img" alt="Segmentation overlay">
        <img id="real-overlay-uncertainty" class="rv-img hidden" alt="Uncertainty overlay">
        <img id="real-overlay-gradcam" class="rv-img hidden" alt="Grad-CAM++ overlay">
      </div>
      <p class="rv-legend" id="rv-legend">${OVERLAY_LEGENDS.segmentation}</p>
      ${renderReliability(a.reliability_json)}
    </div>
    ${renderLesionReview(a)}`;
}

function renderReportTab(c, a) {
  const uid = escapeHtml(c.case_uid);
  const formats = [
    ['pdf', 'PDF report', 'Summary, lesion table, overlays and the research-use notice.'],
    ['csv', 'CSV table', 'One row per lesion candidate, for spreadsheets.'],
    ['json', 'JSON data', 'Full structured result, for other tools.'],
  ];
  return `
    <div class="ws-report">
      ${formats.map(([f, t, d]) => `
        <button class="ws-export" onclick="downloadReport('${uid}', '${f}')">
          <span class="ws-export-ext">.${f}</span><b>${t}</b><p>${d}</p>
          <span class="ws-export-go">Download <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 4v12M6 12l6 6 6-6M5 20h14"/></svg></span>
        </button>`).join('')}
    </div>
    <dl class="ws-prov">
      <div><dt>Model</dt><dd><code>${escapeHtml(a.model_version)}</code></dd></div>
      <div><dt>Analysed</dt><dd>${escapeHtml(new Date(a.created_at).toLocaleString())}</dd></div>
      <div><dt>Centerline points</dt><dd>${escapeHtml(a.vessel_points_count)}</dd></div>
      <div><dt>Branch points</dt><dd>${escapeHtml(a.bifurcation_count)}</dd></div>
      <div><dt>CAD-RADS-style label</dt><dd>${escapeHtml(a.cad_rads_grade)} <span class="rv-muted">(heuristic, not validated)</span></dd></div>
    </dl>
    <p class="ws-fine">Every export carries the research-use notice. Evaluation details: <code>MODEL_CARD.md</code>.</p>`;
}

// Kept for compatibility with older callers.
function renderAnalysisFindings(a) { return renderReviewTab(a); }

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

// ================= LESION REVIEW (measured evidence per candidate) =================
const OVERLAY_LEGENDS = {
  segmentation: 'Green: predicted vessel. Red: centerline. Circles: lesion candidates.',
  uncertainty: 'Amber: pixels where the predictions on the original and flipped image disagree. Brighter means less certain. Outline: predicted vessel.',
  gradcam: 'Grad-CAM++: image regions that most influenced the segmentation. Red is strongest.',
};


function switchOverlay(kind) {
  document.querySelectorAll('.rv-tab').forEach(b => {
    const on = b.dataset.kind === kind;
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', on ? 'true' : 'false');
  });
  ['segmentation', 'uncertainty', 'gradcam'].forEach(k => {
    const img = document.getElementById(`real-overlay-${k}`);
    if (img) img.classList.toggle('hidden', k !== kind);
  });
  const legend = document.getElementById('rv-legend');
  if (legend) legend.textContent = OVERLAY_LEGENDS[kind];
}

function renderReliability(r) {
  if (!r || r.mean_vessel_confidence == null) {
    return '<p class="rv-muted">Reliability measures are not stored for this analysis. Re-run it to compute them.</p>';
  }
  const unsure = Math.round(r.uncertain_vessel_fraction * 100);
  const level = unsure <= 15 ? 'steady' : unsure <= 30 ? 'mixed' : 'shaky';
  const label = { steady: 'Stable prediction', mixed: 'Partly uncertain', shaky: 'Review carefully' }[level];
  return `
    <div class="rv-rel rv-rel-${level}">
      <div class="rv-rel-main"><span class="rv-dot"></span><b>${label}</b>
        <span class="rv-muted">${unsure}% of vessel pixels change between the original and flipped image (spread &gt; ${r.uncertain_threshold_std}).</span></div>
      <div class="rv-rel-stats">
        <span>Mean vessel confidence <b>${(r.mean_vessel_confidence * 100).toFixed(1)}%</b></span>
        <span>Mean spread <b>${r.mean_vessel_uncertainty.toFixed(3)}</b></span>
      </div>
    </div>`;
}

function diameterProfileSvg(profile, unit) {
  if (!profile || !profile.diameter || profile.diameter.length < 3) return '<div class="rv-muted">Profile unavailable</div>';
  const W = 260, H = 92, P = 8;
  const d = profile.diameter, ref = profile.reference, n = d.length;
  const max = Math.max(...d, ...ref) * 1.08, min = 0;
  const x = i => P + (i / (n - 1)) * (W - 2 * P);
  const y = v => H - P - ((v - min) / (max - min || 1)) * (H - 2 * P);
  const line = arr => arr.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const area = `${line(d)}L${x(n - 1).toFixed(1)},${H - P}L${x(0).toFixed(1)},${H - P}Z`;
  const lx = x(profile.lesion_offset), ly = y(d[profile.lesion_offset]);
  return `
    <svg class="rv-prof" viewBox="0 0 ${W} ${H}" role="img" aria-label="Measured diameter along the vessel around this candidate">
      <path d="${area}" class="rv-prof-area"/>
      <path d="${line(ref)}" class="rv-prof-ref"/>
      <path d="${line(d)}" class="rv-prof-d"/>
      <line x1="${lx}" x2="${lx}" y1="${P}" y2="${H - P}" class="rv-prof-mark"/>
      <circle cx="${lx}" cy="${ly}" r="3.5" class="rv-prof-dot"/>
    </svg>
    <div class="rv-prof-key"><span><i class="k-d"></i>Measured diameter</span><span><i class="k-r"></i>Local reference</span><span>${unit}</span></div>`;
}

function renderLesionReview(a) {
  const findings = a.stenosis_findings_json || [];
  if (!findings.length) {
    return `<div class="rv-card"><span class="rv-eyebrow">Lesion candidates</span>
      <p class="rv-muted" style="margin-top:6px">No narrowing of 25% or more was found. That is not evidence of a normal artery: the detector finds about 78% of labelled lesions on the ARCADE test split.</p></div>`;
  }
  const ranked = [...findings].sort((p, q) => (p.rank ?? 999) - (q.rank ?? 999) || q.stenosis_percentage - p.stenosis_percentage);
  const primary = ranked.filter((f, i) => (f.tier ? f.tier === 'primary' : i < 5));
  const extra = ranked.filter(f => !primary.includes(f));
  const unit = 'relative units, not calibrated';
  const card = (f, i) => {
    const n = findings.indexOf(f) + 1;
    const conf = f.local_confidence != null ? `${(f.local_confidence * 100).toFixed(0)}%` : 'n/a';
    const unc = f.local_uncertainty != null ? f.local_uncertainty.toFixed(3) : 'n/a';
    const unsure = f.local_uncertainty != null && f.local_uncertainty > 0.1;
    return `
      <article class="rv-lesion">
        <div class="rv-crop"><img data-lesion="${n}" alt="Zoomed view of candidate ${i + 1}"><span class="rv-rank">#${i + 1}</span></div>
        <div class="rv-lesion-body">
          <div class="rv-lesion-top">
            <div><b class="rv-pct">${escapeHtml(f.stenosis_percentage)}%</b><span class="rv-muted"> estimated narrowing</span></div>
            ${unsure ? '<span class="rv-flag">Uncertain edge</span>' : ''}
          </div>
          ${diameterProfileSvg(f.profile, unit)}
          <dl class="rv-facts">
            <div><dt>Diameter</dt><dd>${escapeHtml(f.d_stenosis_mm)} vs ${escapeHtml(f.d_reference_mm)}</dd></div>
            <div><dt>Length</dt><dd>${escapeHtml(f.lesion_length_points ?? 1)} pts</dd></div>
            <div><dt>Vessel conf.</dt><dd>${conf}</dd></div>
            <div><dt>Spread</dt><dd>${unc}</dd></div>
          </dl>
        </div>
      </article>`;
  };
  return `
    <div class="rv-card">
      <div class="rv-head">
        <div><span class="rv-eyebrow">Lesion review</span><h5>${primary.length} candidate${primary.length === 1 ? '' : 's'} to check, strongest first</h5></div>
      </div>
      <p class="rv-muted rv-calib">On 300 ARCADE test images this setting (top 5, &ge;25% narrowing) found <b>78%</b> of labelled lesions, but only <b>about 1 in 5</b> candidates was a real lesion. Treat each one as a place to look, not a finding.</p>
      <div class="rv-lesions">${primary.map(card).join('')}</div>
      ${extra.length ? `<details class="rv-more"><summary>${extra.length} weaker candidate${extra.length === 1 ? '' : 's'} (outside the evaluated top 5)</summary>
        <div class="rv-lesions">${extra.map((f, i) => card(f, primary.length + i)).join('')}</div></details>` : ''}
    </div>`;
}

async function loadLesionCrops(caseUid) {
  for (const img of document.querySelectorAll('img[data-lesion]')) {
    const n = Number(img.dataset.lesion);
    if (!Number.isInteger(n) || n < 1 || n > 20) { img.closest('.rv-crop')?.classList.add('rv-crop-empty'); continue; }
    try {
      const res = await fetch(`${API_BASE}/analysis/overlay/${encodeURIComponent(caseUid)}/lesion-${n}`, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      if (!res.ok) { img.closest('.rv-crop')?.classList.add('rv-crop-empty'); continue; }
      img.src = URL.createObjectURL(await res.blob());
    } catch (e) {
      img.closest('.rv-crop')?.classList.add('rv-crop-empty');
    }
  }
}

async function loadRealOverlays(caseUid) {
  loadLesionCrops(caseUid);
  for (const kind of ['segmentation', 'uncertainty', 'gradcam']) {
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
  if (btn) { btn.disabled = true; btn.innerHTML = '<span class="dot-pulse"></span> Analysing…'; }
  const tabs = document.querySelectorAll('.ws-tab');
  tabs.forEach(t => { t.disabled = true; });

  const steps = ['Prepare image', 'Segment vessels', 'Measure uncertainty', 'Trace centerline', 'Measure narrowing'];
  const slot = document.getElementById('analysis-results-slot');
  if (slot) {
    slot.innerHTML = `
      <div class="ws-running">
        <div class="ws-running-bar"><i></i></div>
        <h4>Running the pipeline</h4>
        <ol class="ws-steps compact">${steps.map((s, i) => `<li id="run-step-${i}"><span class="n">${i + 1}</span><div><b>${s}</b></div></li>`).join('')}</ol>
        <p class="ws-fine">The steps update on a timer for feedback; the analysis itself runs as one request.</p>
      </div>`;
  }
  const timers = steps.map((_, i) => setTimeout(() => {
    for (let k = 0; k < steps.length; k++) {
      const el = document.getElementById(`run-step-${k}`);
      if (el) { el.classList.toggle('done', k < i); el.classList.toggle('now', k === i); }
    }
  }, i * 260));

  try {
    const res = await fetch(`${API_BASE}/analysis/run/${encodeURIComponent(caseUid)}`, {
      method: 'POST', headers: { 'Authorization': `Bearer ${authToken}` }
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Analysis failed');
    timers.forEach(clearTimeout);
    await refreshCasesList();
    await selectCase(caseUid, 'review');
  } catch (err) {
    timers.forEach(clearTimeout);
    alert(`Analysis failed: ${err.message}`);
    selectCase(caseUid, 'overview');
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

const STATUS_LABEL = { measured: 'Measured', not_trained: 'Not trained', not_benchmarked: 'Not benchmarked', not_measured: 'Not measured' };
const fmt = (v) => (v == null ? '–' : Number(v).toFixed(3));

async function loadModelComparisonMatrix() {
  const tbody = document.getElementById('comparison-tbody');
  const badge = document.getElementById('comparison-cohort-badge');
  try {
    const res = await fetch(`${API_BASE}/analysis/comparison`, {
      headers: { 'Authorization': `Bearer ${authToken}` }
    });
    if (!res.ok) throw new Error('Failed to load benchmark data');
    const data = await res.json();

    const ds = data.dataset_summary || {};
    badge.textContent = ds.status === 'measured'
      ? `${ds.dataset_name}, ${ds.split} split, ${ds.images_evaluated} images. Only the Attention U-Net is trained, so the baselines have no accuracy score.`
      : 'No evaluation report found. Run scripts/evaluate_arcade.py to measure the model.';

    tbody.innerHTML = data.models.map(m => {
      return `
        <tr>
          <td>${escapeHtml(m.model_id)}</td>
          <td><strong>${escapeHtml(m.model_name)}</strong></td>
          <td><span style="font-size:0.75rem; color:var(--text-dim);">${escapeHtml(m.category)}</span></td>
          <td>${fmt(m.dice_similarity_coefficient)}</td><td>${fmt(m.intersection_over_union)}</td><td>${m.hausdorff_distance_95_px == null ? '–' : m.hausdorff_distance_95_px.toFixed(1) + ' px'}</td><td>${STATUS_LABEL[m.evaluation_status] || escapeHtml(m.evaluation_status)}</td><td>${m.parameters_count ? (m.parameters_count / 1e6).toFixed(2) + ' M' : '–'}</td>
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
              <span style="color:var(--text-dim);">Weights:</span>
              <strong>${c.model_name.startsWith('Attention') ? (data.model_weights_status === 'trained_arcade' ? 'Trained (ARCADE)' : 'Untrained') : (c.model_name.startsWith('Standard') ? 'Untrained' : 'n/a')}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:0.75rem;">
              <span style="color:var(--text-dim);">Latency:</span>
              <code>${c.latency_ms} ms</code>
            </div>
          </div>
        `).join('')}
      </div>
      <p style="margin-top:10px;color:var(--text-dim);font-size:0.75rem;">${escapeHtml(data.message || 'Speed on this image. Accuracy needs an expert mask and is shown in the table above.')}</p>
    `;

  } catch (err) {
    resultsDiv.innerHTML = `<div style="color:var(--rose); padding:10px;">Live comparison error: ${escapeHtml(err.message)}</div>`;
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>Run Live Side-by-Side</span>`;
  }
}

