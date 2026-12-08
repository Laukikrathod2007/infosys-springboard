/**
 * Scroll-driven depth for the landing page. One rAF loop reads scroll position once per frame and
 * writes CSS custom properties; all motion is transform/opacity (no layout thrash).
 *
 * Effects:
 *  - hero layers (aurora, vessel tree, copy, preview) move at different depths and fade out
 *  - big outlined words drift behind each section at their own speed
 *  - images ease-zoom and drift inside their frames
 *  - card grids get a slight lag per column and a skew that follows scroll velocity
 *  - section titles reveal word by word through a mask
 *  - the "Why it matters" cards become a pinned horizontal track (desktop)
 *  - the dark band's light spot follows scroll; the final CTA rises out of a zoom
 * Reduced motion, small screens or no IntersectionObserver: nothing moves, everything is visible.
 */
(() => {
  const landing = document.getElementById('landing-section');
  if (!landing) return;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const wide = () => innerWidth >= 980;
  if (reduce) { document.documentElement.classList.add('px-static'); return; }
  document.documentElement.classList.add('px-on');

  const q = (s, r = landing) => [...r.querySelectorAll(s)];
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  // ---- 1. Split section titles into words for the mask reveal ----
  q('.cc-section .cc-title, .cc-band h2, .cc-final .cc-title').forEach(h => {
    if (h.dataset.split) return;
    h.dataset.split = '1';
    const walk = node => {
      [...node.childNodes].forEach(n => {
        if (n.nodeType === 3) {
          const frag = document.createDocumentFragment();
          n.textContent.split(/(\s+)/).forEach(part => {
            if (!part) return;
            if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
            const w = document.createElement('span'); w.className = 'px-w';
            const i = document.createElement('span'); i.className = 'px-wi'; i.textContent = part;
            w.appendChild(i); frag.appendChild(w);
          });
          n.replaceWith(frag);
        } else if (n.nodeType === 1 && n.tagName !== 'BR') walk(n);
      });
    };
    walk(h);
    q('.px-wi', h).forEach((el, i) => el.style.setProperty('--wd', `${i * 55}ms`));
  });
  const titleIO = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('px-in'); titleIO.unobserve(e.target); }
  }), { threshold: 0.4 });
  q('[data-split]').forEach(h => titleIO.observe(h));

  // ---- 2. Giant background words behind sections ----
  const WORDS = { how: 'Pipeline', problem: 'Evidence', 'interactive-demo': 'Simulate', results: 'Measured', 'cad-rads': 'Grade', faq: 'Answers' };
  Object.entries(WORDS).forEach(([id, word], i) => {
    const sec = document.getElementById(id);
    if (!sec) return;
    const w = document.createElement('div');
    w.className = 'px-ghost'; w.setAttribute('aria-hidden', 'true'); w.textContent = word;
    w.dataset.dir = i % 2 ? '-1' : '1';
    sec.classList.add('px-host');
    sec.prepend(w);
  });

  // ---- 3. Horizontal pinned track for the problem cards ----
  const prob = document.getElementById('problem');
  const track = prob && prob.querySelector('.cc-problems');
  let pin = null;
  if (track) {
    const wrap = document.createElement('div'); wrap.className = 'px-pin';
    const sticky = document.createElement('div'); sticky.className = 'px-pin-sticky';
    track.parentNode.insertBefore(wrap, track);
    sticky.appendChild(track); wrap.appendChild(sticky);
    const head = prob.querySelector('.cc-center');
    if (head) sticky.prepend(head);
    const bar = document.createElement('div'); bar.className = 'px-pin-bar'; bar.innerHTML = '<i></i>';
    sticky.appendChild(bar);
    pin = { wrap, sticky, track, bar: bar.firstChild };
  }
  const sizePin = () => {
    if (!pin) return;
    if (!wide()) { pin.wrap.style.height = ''; pin.track.style.transform = ''; pin.wrap.classList.remove('px-pin-on'); return; }
    pin.wrap.classList.add('px-pin-on');
    const dist = Math.max(0, pin.track.scrollWidth - pin.sticky.clientWidth + 48);
    pin.dist = dist;
    pin.wrap.style.height = `${pin.sticky.offsetHeight + dist}px`;
  };

  // ---- Element registries ----
  const hero = {
    bg: landing.querySelector('.hx-bg'), tree: landing.querySelector('.hx-tree'),
    auroras: q('.hx-aurora'), copy: q('.cc-hero > .hx-pill, .cc-hero > .cc-display, .cc-hero > .cc-lead, .cc-hero > .cc-cta-row, .cc-hero > .hx-proof'),
    preview: landing.querySelector('#hero-preview'), floats: q('.hp-float'),
  };
  const images = q('.cc-problem-art img, .sc-camera, .cc-mask-demo svg').map(el => ({ el, box: el.closest('.cc-problem-art, .sc-frame, .cc-mask-demo') || el.parentElement }));
  images.forEach(i => i.el.classList.add('px-img'));
  const groups = q('.cc-bento, .cc-steps, .cc-grades, .cc-metrics, .cc-evidence').map(g => ({ g, kids: [...g.children] }));
  groups.forEach(({ kids }) => kids.forEach(k => k.classList.add('px-lag')));
  const ghosts = q('.px-ghost');
  const band = landing.querySelector('.cc-band-inner');
  const final = landing.querySelector('.cc-final');
  const statsRow = landing.querySelector('.cc-stats');
  const marquee = landing.querySelector('.cc-marquee-track');

  // Progress of an element through the viewport: 0 when its top hits the bottom, 1 when its bottom leaves the top.
  const prog = r => clamp((innerHeight - r.top) / (innerHeight + r.height), 0, 1);

  let lastY = scrollY, vel = 0, ticking = false;
  const frame = () => {
    ticking = false;
    if (landing.classList.contains('hidden')) return;
    const y = scrollY, vh = innerHeight;
    const dv = y - lastY; lastY = y;
    vel += (dv - vel) * 0.18;
    const skew = clamp(vel * 0.045, -3, 3);
    document.documentElement.style.setProperty('--px-skew', `${skew.toFixed(3)}deg`);

    // Hero depth (only while near the top)
    if (y < vh * 1.6) {
      const h = Math.min(1, y / vh);
      if (hero.tree) { hero.tree.style.translate = `0 ${(y * 0.35).toFixed(1)}px`; hero.tree.style.scale = (1 + h * 0.08).toFixed(3); }
      hero.auroras.forEach((a, i) => { a.style.translate = `0 ${(y * (0.15 + i * 0.12)).toFixed(1)}px`; });
      hero.copy.forEach((el, i) => {
        // `translate` composes with the entrance animation, which owns `transform`.
        el.style.translate = `0 ${(y * (0.18 + i * 0.05)).toFixed(1)}px`;
        // Fade through a variable: the entrance animation also animates opacity.
        el.style.setProperty('--px-fade', (1 - clamp((y - 40 - i * 20) / (vh * 0.55), 0, 1)).toFixed(3));
      });
      hero.floats.forEach((f, i) => { f.style.translate = `0 ${(-y * (0.12 + i * 0.07)).toFixed(1)}px`; });
    }

    // Images drift and settle in their frames
    images.forEach(({ el, box }) => {
      const r = box.getBoundingClientRect();
      if (r.bottom < -100 || r.top > vh + 100) return;
      const p = prog(r);
      el.style.setProperty('--px-iy', `${((p - 0.5) * -14).toFixed(2)}%`);
      el.style.setProperty('--px-is', (1.14 - Math.min(p, 0.55) * 0.18).toFixed(3));
    });

    // Card grids: each column trails a little
    groups.forEach(({ g, kids }) => {
      const r = g.getBoundingClientRect();
      if (r.bottom < -200 || r.top > vh + 200 || !wide()) { kids.forEach(k => k.style.removeProperty('--px-ly')); return; }
      const p = prog(r);
      kids.forEach((k, i) => k.style.setProperty('--px-ly', `${((0.5 - p) * (i % 3) * 38).toFixed(1)}px`));
    });

    // Giant words slide across
    ghosts.forEach(w => {
      const r = w.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > vh) return;
      const p = prog(r);
      w.style.transform = `translate3d(${((p - 0.5) * 40 * Number(w.dataset.dir)).toFixed(2)}vw,0,0)`;
    });

    // Stats row and marquee drift against each other
    if (statsRow) { const r = statsRow.getBoundingClientRect(); if (r.top < vh && r.bottom > 0) statsRow.style.translate = `0 ${((prog(r) - 0.5) * -30).toFixed(1)}px`; }
    if (marquee) { const r = marquee.getBoundingClientRect(); if (r.top < vh && r.bottom > 0) marquee.style.translate = `${((prog(r) - 0.5) * -80).toFixed(1)}px 0`; }

    // Pinned horizontal track
    if (pin && wide() && pin.dist) {
      const r = pin.wrap.getBoundingClientRect();
      const p = clamp(-r.top / (pin.wrap.offsetHeight - pin.sticky.offsetHeight || 1), 0, 1);
      pin.track.style.transform = `translate3d(${(-p * pin.dist).toFixed(1)}px,0,0)`;
      pin.bar.style.transform = `scaleX(${p.toFixed(4)})`;
      pin.track.querySelectorAll('.cc-problem').forEach((c, i, all) => {
        const center = (i + 0.5) / all.length;
        const d = Math.abs(p - center + 0.12);
        c.style.setProperty('--px-pc', (1 - clamp(d * 1.6, 0, 0.5)).toFixed(3));
      });
    }

    // Dark band: the light spot travels with scroll
    if (band) {
      const r = band.getBoundingClientRect();
      if (r.top < vh && r.bottom > 0) {
        const p = prog(r);
        band.style.setProperty('--px-lx', `${(15 + p * 70).toFixed(1)}%`);
        band.style.setProperty('--px-ly', `${(80 - p * 60).toFixed(1)}%`);
        band.style.setProperty('--px-br', (0.94 + Math.min(p, 0.5) * 0.12).toFixed(3));
      }
    }

    // Final CTA rises out of a zoom
    if (final) {
      const r = final.getBoundingClientRect();
      const p = clamp((vh - r.top) / (vh * 0.8), 0, 1);
      final.style.setProperty('--px-fs', (0.9 + p * 0.1).toFixed(4));
      final.style.setProperty('--px-fo', Math.min(1, 0.25 + p).toFixed(3));
      final.style.setProperty('--px-fr', `${((1 - p) * 40).toFixed(1)}px`);
    }

    if (Math.abs(vel) > 0.05) request();
  };
  const request = () => { if (!ticking) { ticking = true; requestAnimationFrame(frame); } };

  // Hand opacity from the entrance animation to the scroll fade once the entrance is done.
  const heroEl = landing.querySelector('.cc-hero');
  if (heroEl) setTimeout(() => heroEl.classList.add('px-settled'), 1600);

  addEventListener('scroll', request, { passive: true });
  addEventListener('resize', () => { sizePin(); request(); });
  addEventListener('load', () => { sizePin(); request(); });
  new MutationObserver(() => { if (!landing.classList.contains('hidden')) { sizePin(); request(); } })
    .observe(landing, { attributes: true, attributeFilter: ['class'] });
  sizePin();
  request();
})();
