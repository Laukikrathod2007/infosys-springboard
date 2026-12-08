/**
 * Landing-page motion: scroll reveals, counters, hero preview tilt, scroll progress and card light.
 * Pure progressive enhancement: without JS (or with reduced motion) everything is visible and static.
 */
(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const landing = document.getElementById('landing-section');
  if (!landing) return;

  // Scroll progress bar.
  const bar = document.createElement('div');
  bar.className = 'lp-progress';
  bar.setAttribute('aria-hidden', 'true');
  document.body.appendChild(bar);

  // Reveal: section headers and cards fade up as they enter the viewport.
  const targets = landing.querySelectorAll(
    '.cc-section .cc-center, .cc-card, .cc-stepcard, .cc-problem, .cc-metric, .cc-big, .cc-lesion, .cc-grade, .cc-faq details, .cc-band-inner, .cc-final, .cc-stat'
  );
  const groups = new Map();
  targets.forEach(el => {
    if (el.closest('.cc-hero') && !el.classList.contains('cc-stat')) return;
    el.classList.add('lp-reveal');
    const parent = el.parentElement;
    const i = groups.get(parent) || 0;
    groups.set(parent, i + 1);
    el.style.setProperty('--rd', `${Math.min(i, 6) * 70}ms`);
  });

  const counted = new WeakSet();
  const runCount = el => {
    if (counted.has(el) || reduce) return;
    counted.add(el);
    const target = parseFloat(el.dataset.count);
    const dec = Number(el.dataset.dec || (String(el.dataset.count).split('.')[1] || '').length);
    const suffix = el.dataset.suffix || '';
    const t0 = performance.now(), dur = 1400;
    const tick = now => {
      const k = Math.min(1, (now - t0) / dur);
      const e = 1 - Math.pow(1 - k, 3);
      el.textContent = (target * e).toFixed(dec) + suffix;
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };

  const io = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (!en.isIntersecting) return;
      en.target.classList.add('is-in');
      en.target.querySelectorAll?.('[data-count]').forEach(runCount);
      if (en.target.matches?.('[data-count]')) runCount(en.target);
      io.unobserve(en.target);
    });
  }, { threshold: 0.15, rootMargin: '0px 0px -40px 0px' });
  landing.querySelectorAll('.lp-reveal, #hero-preview').forEach(el => io.observe(el));
  // Safety net: never leave content hidden (e.g. print, odd scroll containers, very tall screens).
  setTimeout(() => {
    landing.querySelectorAll('.lp-reveal:not(.is-in)').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.top < innerHeight && r.bottom > 0) el.classList.add('is-in');
    });
  }, 2500);
  addEventListener('beforeprint', () => landing.querySelectorAll('.lp-reveal').forEach(el => el.classList.add('is-in')));

  // Hero preview: flattens from a tilt as you scroll, like the product rising into view.
  const hp = document.getElementById('hero-preview');
  const win = hp && hp.querySelector('.hp-window');
  let ticking = false;
  const onScroll = () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      const doc = document.documentElement;
      const max = doc.scrollHeight - innerHeight;
      bar.style.setProperty('--p', max > 0 ? (scrollY / max).toFixed(4) : 0);
      if (win && !reduce && innerWidth > 900 && !landing.classList.contains('hidden')) {
        const r = hp.getBoundingClientRect();
        const k = Math.min(1, Math.max(0, 1 - (r.top - 80) / (innerHeight * 0.7)));
        win.style.setProperty('--tilt', `${(10 * (1 - k)).toFixed(2)}deg`);
        win.style.setProperty('--sc', (0.96 + 0.04 * k).toFixed(4));
      }
    });
  };
  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', onScroll);
  onScroll();

  // Loupe: the zoomed image must be offset in pixels of the compare box, so compute it from its size.
  const loupe = document.querySelector('.hp-loupe');
  const box = loupe && loupe.closest('.hp-compare');
  const placeLoupe = () => {
    if (!loupe || !box) return;
    const w = box.clientWidth, h = box.clientHeight;
    loupe.style.setProperty('--lx-px', `${parseFloat(loupe.dataset.lx) * w}px`);
    loupe.style.setProperty('--ly-px', `${parseFloat(loupe.dataset.ly) * h}px`);
    const img = loupe.querySelector('img');
    if (img) { img.style.width = `${w * 4}px`; img.style.height = `${h * 4}px`; }
  };
  placeLoupe();
  addEventListener('resize', placeLoupe);
  if (box && 'ResizeObserver' in window) new ResizeObserver(placeLoupe).observe(box);

  // Gentle auto sweep of the compare slider until the user touches it.
  const cmp = document.getElementById('hp-compare');
  const range = cmp && cmp.querySelector('.hp-range');
  if (cmp && range && !reduce) {
    let stop = false, t0 = null;
    const sweep = now => {
      if (stop) return;
      if (t0 === null) t0 = now;
      const v = 52 + 30 * Math.sin((now - t0) / 1600);
      cmp.style.setProperty('--pos', `${v.toFixed(1)}%`);
      range.value = v;
      requestAnimationFrame(sweep);
    };
    const halt = () => { stop = true; };
    ['pointerdown', 'keydown', 'touchstart'].forEach(ev => range.addEventListener(ev, halt, { once: true }));
    setTimeout(() => requestAnimationFrame(sweep), 1800);
  }

  // Cursor light on cards.
  if (!reduce) {
    landing.addEventListener('pointermove', e => {
      const card = e.target.closest('.cc-card, .cc-stepcard, .cc-metric');
      if (!card) return;
      const r = card.getBoundingClientRect();
      card.style.setProperty('--mx', `${e.clientX - r.left}px`);
      card.style.setProperty('--my', `${e.clientY - r.top}px`);
    });
  }
})();
