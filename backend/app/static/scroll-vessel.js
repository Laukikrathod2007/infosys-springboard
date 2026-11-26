// Scroll-linked "artery": one path that winds down the whole landing page and draws itself
// as the user scrolls, with a glowing marker at its tip, plus a progress rail at the top.
// Pure SVG + requestAnimationFrame; disabled for reduced motion and narrow screens.
(function () {
  const landing = document.getElementById('landing-section');
  if (!landing) return;

  const rail = document.createElement('div');
  rail.className = 'cc-scroll-rail';
  rail.innerHTML = '<i></i>';
  document.body.appendChild(rail);

  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'cc-vessel');
  svg.setAttribute('aria-hidden', 'true');
  svg.innerHTML =
    '<defs><linearGradient id="cc-vessel-grad" x1="0" y1="0" x2="0" y2="1">' +
    '<stop offset="0" stop-color="#8EB69B"/><stop offset=".5" stop-color="#235347"/><stop offset="1" stop-color="#0B2B26"/>' +
    '</linearGradient></defs><path class="base"/><path class="flow"/><circle r="6"/>';
  landing.prepend(svg);

  const base = svg.querySelector('.base');
  const flow = svg.querySelector('.flow');
  const dot = svg.querySelector('circle');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let length = 0;
  let ticking = false;

  // Build a path that weaves between the left and right gutters, passing each section.
  function build() {
    const w = landing.clientWidth;
    const h = landing.scrollHeight;
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.style.height = `${h}px`;
    const wrap = Math.min(1160, w - 48);
    const leftX = Math.max(18, (w - wrap) / 2 - 34);
    const rightX = Math.min(w - 18, (w + wrap) / 2 + 34);
    const marks = [...landing.querySelectorAll('.cc-section, .cc-band, .cc-final')]
      .map((el) => el.offsetTop + 40)
      .filter((y) => y > 0 && y < h);
    const start = Math.min(h * 0.05, 520);
    const points = [[w / 2, start], ...marks.map((y, i) => [i % 2 ? rightX : leftX, y]), [w / 2, h - 60]];
    let d = `M ${points[0][0]} ${points[0][1]}`;
    for (let i = 1; i < points.length; i++) {
      const [x0, y0] = points[i - 1];
      const [x1, y1] = points[i];
      const my = (y0 + y1) / 2;
      d += ` C ${x0} ${my}, ${x1} ${my}, ${x1} ${y1}`;
    }
    base.setAttribute('d', d);
    flow.setAttribute('d', d);
    length = flow.getTotalLength();
    flow.style.strokeDasharray = `${length}`;
    update();
  }

  function progress() {
    const max = document.documentElement.scrollHeight - window.innerHeight;
    return max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
  }

  function update() {
    ticking = false;
    const p = progress();
    rail.style.setProperty('--p', p.toFixed(4));
    if (!length || landing.classList.contains('hidden')) return;
    // Lead the tip slightly ahead of the viewport centre so the line meets you as you read.
    const view = (window.scrollY + window.innerHeight * 0.55 - landing.offsetTop) / landing.scrollHeight;
    const t = reduced ? 1 : Math.min(1, Math.max(0, view));
    flow.style.strokeDashoffset = `${length * (1 - t)}`;
    const pt = flow.getPointAtLength(length * t);
    dot.setAttribute('cx', pt.x);
    dot.setAttribute('cy', pt.y);
  }

  const onScroll = () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } };
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', () => requestAnimationFrame(build));
  window.addEventListener('load', build);
  if ('ResizeObserver' in window) new ResizeObserver(() => requestAnimationFrame(build)).observe(landing);
  build();
})();
