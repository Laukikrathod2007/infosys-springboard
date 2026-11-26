// Scroll-driven showcase of REAL model output.
// A pinned viewer plays one ARCADE test angiogram through the actual pipeline as the user scrolls:
// raw scan -> probability -> segmentation (wipe) -> centerline + lesion (camera pushes in) ->
// Grad-CAM++ -> comparison with the expert mask. Frames come from scripts/build_showcase.py.
(function () {
  const root = document.getElementById('showcase');
  if (!root) return;
  const stageEl = root.querySelector('.sc-stage');
  const camera = root.querySelector('.sc-camera');
  const layers = [...root.querySelectorAll('.sc-layer')];
  const steps = [...root.querySelectorAll('.sc-step')];
  const bar = root.querySelector('.sc-progress i');
  const tabs = root.querySelector('.sc-cases');
  const hud = {
    stage: root.querySelector('[data-hud="stage"]'),
    dice: root.querySelector('[data-hud="dice"]'),
    points: root.querySelector('[data-hud="points"]'),
    lesions: root.querySelector('[data-hud="lesions"]'),
    grade: root.querySelector('[data-hud="grade"]'),
  };
  const reticle = root.querySelector('.sc-reticle');
  const STAGES = ['raw', 'prob', 'mask', 'trace', 'cam', 'compare'];
  const NAMES = ['Raw angiogram', 'Model probability', 'Vessel segmentation', 'Centerline & lesion', 'Grad-CAM++ attention', 'Versus expert mask'];
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let manifest = null;
  let current = null;
  let ticking = false;

  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const ease = (t) => 1 - Math.pow(1 - t, 3);

  function loadCase(c) {
    current = c;
    layers.forEach((img, i) => {
      img.src = `/static/showcase/${c.id}_${i + 1}_${STAGES[i]}.webp`;
      img.alt = `${NAMES[i]}, ARCADE test case`;
    });
    hud.dice.textContent = c.dice.toFixed(3);
    hud.points.textContent = c.centerline_points;
    hud.lesions.textContent = c.lesions;
    hud.grade.textContent = c.cad_rads.replace('CAD-RADS ', '');
    root.querySelector('[data-hud="stenosis"]').textContent = `${c.max_stenosis.toFixed(1)}%`;
    if (c.lesion_xy) {
      reticle.style.left = `${c.lesion_xy[0] * 100}%`;
      reticle.style.top = `${c.lesion_xy[1] * 100}%`;
    }
    [...tabs.children].forEach((b) => b.classList.toggle('is-active', b.dataset.id === c.id));
    update();
  }

  function update() {
    ticking = false;
    if (!current) return;
    const r = stageEl.getBoundingClientRect();
    const span = stageEl.offsetHeight - window.innerHeight;
    const p = reduced ? 1 : clamp(-r.top / Math.max(1, span));
    bar.style.transform = `scaleX(${p})`;

    // Six stages share the scroll; each fades in over the first 35% of its slot.
    const pos = p * STAGES.length;
    const active = Math.min(STAGES.length - 1, Math.floor(pos));
    layers.forEach((img, i) => {
      let o = i === 0 ? 1 : clamp((pos - i) / 0.35);
      if (i === 2) { // segmentation sweeps in top-to-bottom like a scanner
        const w = ease(clamp((pos - 2) / 0.8));
        img.style.clipPath = `inset(0 0 ${100 - w * 100}% 0)`;
        o = w > 0 ? 1 : 0;
      }
      img.style.opacity = o.toFixed(3);
    });
    root.style.setProperty('--scan', `${clamp((pos - 2) / 0.8) * 100}%`);
    root.classList.toggle('is-scanning', pos > 2 && pos < 2.85);

    // Camera: push in on the worst lesion during the trace stage, ease back out after.
    const zIn = ease(clamp((pos - 3) / 0.6));
    const zOut = ease(clamp((pos - 4.1) / 0.6));
    const z = 1 + 0.55 * zIn * (1 - zOut);
    const [lx, ly] = current.lesion_xy || [0.5, 0.5];
    camera.style.transformOrigin = `${lx * 100}% ${ly * 100}%`;
    camera.style.transform = `scale(${z.toFixed(4)})`;
    reticle.style.opacity = (zIn * (1 - zOut)).toFixed(3);

    steps.forEach((s, i) => s.classList.toggle('is-active', i === active));
    hud.stage.textContent = `${String(active + 1).padStart(2, '0')} / 06  ${NAMES[active]}`;
    root.dataset.stage = STAGES[active];
  }

  const onScroll = () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } };

  fetch('/static/showcase/manifest.json')
    .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
    .then((m) => {
      manifest = m;
      tabs.innerHTML = m.cases.map((c, i) =>
        `<button type="button" data-id="${c.id}">Case ${i + 1}<span>Dice ${c.dice.toFixed(2)}</span></button>`).join('');
      tabs.addEventListener('click', (e) => {
        const b = e.target.closest('button');
        if (b) loadCase(manifest.cases.find((c) => c.id === b.dataset.id));
      });
      loadCase(m.cases[0]);
      // Preload the other cases so switching is instant.
      m.cases.slice(1).forEach((c) => STAGES.forEach((s, i) => { new Image().src = `/static/showcase/${c.id}_${i + 1}_${s}.webp`; }));
    })
    .catch(() => root.classList.add('sc-unavailable'));

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
})();
