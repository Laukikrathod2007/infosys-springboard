/**
 * Pip v2: a physics-driven guide who lives on the landing page.
 *
 * Nothing is a canned keyframe: position, squash-and-stretch, legs, arms and eyes are computed every
 * frame. Pip picks a new spot for each section (sitting on a card, standing bottom-left or
 * bottom-right, peeking from an edge) and gets there in a different way each time: walking, running,
 * cycling, driving, skating, jumping, flying, parachuting, or falling out of the sky.
 * He trips sometimes, falls off cards when you scroll them away, follows the cursor with his eyes,
 * falls asleep when ignored, and can be picked up and thrown.
 *
 * Reduced motion: Pip stands still at the bottom right and only his tips change.
 */
(() => {
  'use strict';
  const landing = document.getElementById('landing-section');
  if (!landing) return;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const STORE = 'cc_pip_hidden';

  // One line per section. Facts must match measured results on the page.
  // act: the gesture Pip makes while saying the line; at: what he points at.
  const TIPS = [
    { sel: '#hero', act: 'wave', text: "Hi, I'm Pip. Drag the slider in the preview to compare the raw X-ray with what the model sees." },
    { sel: '#showcase', act: 'point', at: '#showcase .sc-frame', text: 'Keep scrolling: this is one real test angiogram, read by the model step by step.' },
    { sel: '#how', act: 'cheer', text: 'Five steps: prepare, segment, trace, measure, report. About 0.8 s on a laptop CPU.' },
    { sel: '#problem', act: 'point', at: '#problem .cc-title', text: 'Narrowings hide in thin, overlapping vessels. That is why the model shows where it is unsure.' },
    { sel: '#interactive-demo', act: 'point', at: '#interactive-demo .cc-title', text: 'This sandbox is a labelled simulation. Move the slider and watch the grade change.' },
    { sel: '#results', act: 'shrug', text: 'Honest numbers: it finds 78% of lesions, but only about 1 in 5 flags is real.' },
    { sel: '#architecture', act: 'proud', text: 'FastAPI, PyTorch and Docker. It runs as a non-root user on a read-only filesystem.' },
    { sel: '#cad-rads', act: 'shrug', text: 'The CAD-RADS label is a heuristic. ARCADE has no reference grades to check it against.' },
    { sel: '#faq', act: 'scratch', text: 'Questions? Most answers are here. The model card has the rest.' },
  ];
  const QUIPS = {
    poke: ['Hey! That tickles.', 'Still beating!', 'Gentle, I am mostly muscle.', 'Boop received.'],
    thrown: ['Wheee!', 'I did not consent to cardio.', 'Again! No, wait.', 'My aorta!'],
    fell: ['I meant to do that.', 'Who moved the card?', 'Ow. Nothing narrowed, I think.'],
    wake: ['I was not asleep.', 'Huh? Oh, hello.'],
  };
  const PERCH = '.cc-card, .cc-stepcard, .cc-metric, .cc-big, .cc-lesion, .cc-grade, .cc-problem, .cc-band-inner, .cc-final, .sc-frame, .hp-window, .cc-faq details';
  const VB = { x: -10, y: -40, w: 160, h: 180 };     // SVG viewBox; Pip's feet are at (70, 120)
  const LINE = '#5C1419';

  // ---------- SVG ----------
  const SVG = `
<svg viewBox="${VB.x} ${VB.y} ${VB.w} ${VB.h}" aria-hidden="true">
  <defs>
    <radialGradient id="pip-skin" cx=".36" cy=".3" r=".78">
      <stop offset="0" stop-color="#FFA493"/><stop offset=".45" stop-color="#EE5A50"/><stop offset="1" stop-color="#A51F2B"/>
    </radialGradient>
    <linearGradient id="pip-car" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3E7A63"/><stop offset="1" stop-color="#163832"/></linearGradient>
    <clipPath id="pip-eyeL"><ellipse cx="62" cy="71" rx="5.6" ry="6.8"/></clipPath>
    <clipPath id="pip-eyeR"><ellipse cx="78" cy="71" rx="5.6" ry="6.8"/></clipPath>
  </defs>
  <ellipse data-k="shadow" cx="70" cy="122" rx="26" ry="4.5" fill="#0B2B26" opacity=".22"/>
  <g data-k="flip">
    <g data-k="lines" stroke="#DAF1DE" stroke-width="2.4" stroke-linecap="round" opacity="0">
      <path d="M8 74 H26"/><path d="M2 86 H22"/><path d="M10 98 H28"/>
    </g>
    <g data-k="chute">
      <path d="M18 2 Q70 -46 122 2 Q109 -6 96 2 Q83 -7 70 2 Q57 -7 44 2 Q31 -6 18 2Z" fill="#DAF1DE" stroke="#235347" stroke-width="2"/>
      <path d="M44 2 Q57 -28 70 -32 M96 2 Q83 -28 70 -32" fill="none" stroke="#8EB69B" stroke-width="1.5"/>
      <path data-k="cords" fill="none" stroke="#235347" stroke-width="1.1" opacity=".75"/>
    </g>
    <g data-k="bike">
      <g data-k="bw1"><circle cx="30" cy="108" r="12" fill="none" stroke="#163832" stroke-width="3"/><path d="M30 96 V120 M18 108 H42" stroke="#8EB69B" stroke-width="1.4"/></g>
      <g data-k="bw2"><circle cx="110" cy="108" r="12" fill="none" stroke="#163832" stroke-width="3"/><path d="M110 96 V120 M98 108 H122" stroke="#8EB69B" stroke-width="1.4"/></g>
      <path d="M30 108 L58 90 L94 90 L110 108 M58 90 L70 110 L94 90 M58 90 L54 82 M94 90 L100 78 L108 78" fill="none" stroke="#3E7A63" stroke-width="3.2" stroke-linejoin="round" stroke-linecap="round"/>
      <path d="M48 81 H60" stroke="#0B2B26" stroke-width="3.4" stroke-linecap="round"/>
    </g>
    <g data-k="body">
      <g data-k="wings">
        <path data-k="wl" d="M48 80 C 24 60, 4 70, 12 86 C 18 96, 34 94, 48 88Z" fill="#fff" stroke="${LINE}" stroke-width="1.6"/>
        <path data-k="wr" d="M92 80 C 116 60, 136 70, 128 86 C 122 96, 106 94, 92 88Z" fill="#fff" stroke="${LINE}" stroke-width="1.6"/>
      </g>
      <path d="M61 49 C 58 36, 66 29, 75 31 C 82 33, 84 39, 81 45" fill="none" stroke="#8E1B24" stroke-width="9" stroke-linecap="round"/>
      <path d="M61 49 C 58 36, 66 29, 75 31 C 82 33, 84 39, 81 45" fill="none" stroke="#E9524D" stroke-width="6" stroke-linecap="round"/>
      <path d="M84 50 C 87 42, 92 40, 96 43" fill="none" stroke="#8E1B24" stroke-width="6" stroke-linecap="round"/>
      <path d="M84 50 C 87 42, 92 40, 96 43" fill="none" stroke="#D9605A" stroke-width="3.6" stroke-linecap="round"/>
      <g data-k="heart">
        <path d="M70 104 C 52 94, 37 82, 37 65 C 37 53, 46 45, 57 45 C 63 45, 68 48, 70 53 C 72 48, 77 45, 83 45 C 94 45, 103 53, 103 65 C 103 82, 88 94, 70 104Z" fill="url(#pip-skin)" stroke="${LINE}" stroke-width="2.4"/>
        <g fill="none" stroke="#FFD2C9" stroke-width="1.5" stroke-linecap="round" opacity=".55">
          <path d="M69 54 C 66 64, 60 77, 57 91"/><path d="M71 54 C 79 62, 88 71, 92 83"/><path d="M63 69 C 56 70, 50 75, 46 82"/>
        </g>
        <ellipse cx="51" cy="57" rx="7" ry="3.6" fill="#fff" opacity=".42" transform="rotate(-32 51 57)"/>
      </g>
      <circle cx="54" cy="82" r="3.4" fill="#FF8FA3" opacity=".65"/><circle cx="86" cy="82" r="3.4" fill="#FF8FA3" opacity=".65"/>
      <g>
        <ellipse cx="62" cy="71" rx="5.6" ry="6.8" fill="#fff" stroke="${LINE}" stroke-width="1.4"/>
        <ellipse cx="78" cy="71" rx="5.6" ry="6.8" fill="#fff" stroke="${LINE}" stroke-width="1.4"/>
        <circle data-k="pl" cx="62" cy="71" r="3" fill="#1B0B0C"/><circle data-k="pr" cx="78" cy="71" r="3" fill="#1B0B0C"/>
        <circle data-k="gl" cx="63" cy="69.5" r="1.1" fill="#fff"/><circle data-k="gr" cx="79" cy="69.5" r="1.1" fill="#fff"/>
        <rect data-k="lidL" x="55" y="63.8" width="14" height="0" fill="#E2504B" clip-path="url(#pip-eyeL)"/>
        <rect data-k="lidR" x="71" y="63.8" width="14" height="0" fill="#E2504B" clip-path="url(#pip-eyeR)"/>
      </g>
      <path data-k="bL" d="M57 61 Q62 58 67 61" fill="none" stroke="${LINE}" stroke-width="2.2" stroke-linecap="round"/>
      <path data-k="bR" d="M73 61 Q78 58 83 61" fill="none" stroke="${LINE}" stroke-width="2.2" stroke-linecap="round"/>
      <path data-k="mouth" d="M63 85 Q70 91 77 85" fill="none" stroke="${LINE}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
      <path data-k="helmet" d="M44 52 Q70 24 96 52 Q70 44 44 52Z" fill="#F2C14E" stroke="#0B2B26" stroke-width="2"/>
    </g>
    <g data-k="limbs" fill="none" stroke="${LINE}" stroke-linecap="round" stroke-linejoin="round">
      <path data-k="legL" stroke-width="3.6"/><path data-k="legR" stroke-width="3.6"/>
    </g>
    <ellipse data-k="shoeL" rx="6.4" ry="3.6" fill="#235347" stroke="#0B2B26" stroke-width="1.4"/>
    <ellipse data-k="shoeR" rx="6.4" ry="3.6" fill="#235347" stroke="#0B2B26" stroke-width="1.4"/>
    <g data-k="skate">
      <rect x="38" y="116" width="64" height="5" rx="2.5" fill="#C98A2B" stroke="#7A4E14" stroke-width="1"/>
      <circle cx="48" cy="124" r="3.2" fill="#0B2B26"/><circle cx="92" cy="124" r="3.2" fill="#0B2B26"/>
    </g>
    <g data-k="car">
      <path d="M6 108 Q6 93 22 91 L40 86 Q70 80 100 86 L118 91 Q134 93 134 108 Q134 113 128 113 L12 113 Q6 113 6 108Z" fill="url(#pip-car)" stroke="#0B2B26" stroke-width="2"/>
      <path d="M40 86 Q70 80 100 86" fill="none" stroke="#DAF1DE" stroke-width="2" opacity=".6"/>
      <rect x="124" y="97" width="7" height="5" rx="1.5" fill="#F2C14E"/><rect x="7" y="98" width="5" height="4" rx="1" fill="#F27059"/>
      <path d="M96 88 L104 80" stroke="#0B2B26" stroke-width="2.4" stroke-linecap="round"/><circle cx="104" cy="80" r="4" fill="none" stroke="#0B2B26" stroke-width="2"/>
      <g data-k="cw1"><circle cx="34" cy="112" r="10" fill="#1D2321" stroke="#8EB69B" stroke-width="3"/><path d="M34 104 V120" stroke="#8EB69B" stroke-width="1.6"/></g>
      <g data-k="cw2"><circle cx="106" cy="112" r="10" fill="#1D2321" stroke="#8EB69B" stroke-width="3"/><path d="M106 104 V120" stroke="#8EB69B" stroke-width="1.6"/></g>
    </g>
    <g data-k="arms" fill="none" stroke="${LINE}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">
      <path data-k="armL"/><path data-k="armR"/>
    </g>
    <circle data-k="handL" r="3.8" fill="#fff" stroke="${LINE}" stroke-width="1.6"/>
    <circle data-k="handR" r="3.8" fill="#fff" stroke="${LINE}" stroke-width="1.6"/>
  </g>
  <g data-k="fx">
    <g data-k="stars" fill="#F2C14E" stroke="#7A4E14" stroke-width=".8">
      <path d="M0 -5 L1.5 -1.5 L5 0 L1.5 1.5 L0 5 L-1.5 1.5 L-5 0 L-1.5 -1.5Z"/>
      <path d="M0 -5 L1.5 -1.5 L5 0 L1.5 1.5 L0 5 L-1.5 1.5 L-5 0 L-1.5 -1.5Z"/>
      <path d="M0 -5 L1.5 -1.5 L5 0 L1.5 1.5 L0 5 L-1.5 1.5 L-5 0 L-1.5 -1.5Z"/>
    </g>
    <g data-k="zzz" fill="#235347" font-family="Georgia, serif" font-weight="700"><text x="96" y="40" font-size="12">z</text><text x="104" y="28" font-size="15">z</text><text x="114" y="14" font-size="19">Z</text></g>
    <path data-k="sweat" d="M100 52 Q104 59 100 62 Q96 59 100 52Z" fill="#9FD3F5" stroke="#2C6E91" stroke-width="1"/>
    <g data-k="dust"></g>
  </g>
</svg>`;

  // ---------- DOM ----------
  const layer = document.createElement('div');
  layer.className = 'pip2';
  layer.innerHTML = `
    <div class="pip2-bubble" role="status" aria-live="polite"><div class="pip2-card">
      <p class="pip2-text"></p>
      <div class="pip2-actions"><button type="button" class="pip2-next">Show me next</button><button type="button" class="pip2-hide">Hide</button></div>
    </div></div>
    <div class="pip2-char" role="button" tabindex="0" aria-label="Pip the guide. Press Enter to poke him, or drag him around.">${SVG}</div>`;
  const summon = document.createElement('button');
  summon.type = 'button';
  summon.className = 'pip2-summon';
  summon.setAttribute('aria-label', 'Bring back Pip the guide');
  summon.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21C5 16 3 11.5 5 8.5 6.6 6 10 6.2 12 9c2-2.8 5.4-3 7-.5 2 3 0 7.5-7 12.5z" fill="currentColor"/></svg>';
  document.body.append(layer, summon);

  const charEl = layer.querySelector('.pip2-char');
  const bubble = layer.querySelector('.pip2-bubble');
  const textEl = layer.querySelector('.pip2-text');
  const nextBtn = layer.querySelector('.pip2-next');
  const $ = k => charEl.querySelector(`[data-k="${k}"]`);
  const R = {};
  ['shadow', 'flip', 'lines', 'chute', 'cords', 'bike', 'bw1', 'bw2', 'body', 'wings', 'wl', 'wr', 'heart', 'pl', 'pr', 'gl', 'gr', 'lidL', 'lidR',
    'bL', 'bR', 'mouth', 'helmet', 'legL', 'legR', 'shoeL', 'shoeR', 'skate', 'car', 'cw1', 'cw2', 'armL', 'armR', 'handL', 'handR',
    'fx', 'stars', 'zzz', 'sweat', 'dust'].forEach(k => { R[k] = $(k); });
  const dustDots = Array.from({ length: 14 }, () => {
    const c = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    c.setAttribute('fill', '#C9D8CD'); c.setAttribute('r', '0');
    R.dust.appendChild(c);
    return c;
  });

  // ---------- State ----------
  const P = {
    x: -300, y: 0, vx: 0, vy: 0, face: 1, tilt: 0, sq: 0, sqV: 0, mode: 'stand', style: 'walk', dist: 0, speed: 0,
    prop: null, emotion: 'happy', perch: null, blink: 0, look: null, arm: 'idle', t: 0, dizzy: 0, sleep: false,
    flap: 0, chute: 1, tap: false, talking: false, hidden: false, held: false, lean: 0,
  };
  const mouse = { x: innerWidth / 2, y: innerHeight / 2 };
  const parts = [];
  let DT = 1 / 60, cur = null, curKind = null, pending = null, tipIdx = 0, spoken = false;
  let lastInteract = performance.now(), nextIdle = 4, nextBlink = 2, lastEntrance = '', lastSide = 1;

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const rand = (a, b) => a + Math.random() * (b - a);
  const pickOne = a => a[Math.floor(Math.random() * a.length)];
  const size = () => (innerWidth < 640 ? 86 : 120);
  const kScale = () => size() / VB.w;
  const floorY = () => innerHeight - 10;
  const kick = a => { P.sq = a; P.sqV = 0; };

  // ---------- Targets (a perch on a card, or a spot on the floor) ----------
  const floorSpot = x => ({ ledge: false, get: () => ({ x: clamp(x, 40, innerWidth - 40), y: floorY() }) });
  const perchOK = p => p && p.y > 80 && p.y < innerHeight - 60 && p.x > 30 && p.x < innerWidth - 30;
  const ledgeSpot = (el, fx) => {
    const raw = () => { const r = el.getBoundingClientRect(); return { x: r.left + fx * r.width, y: r.top + 1 }; };
    const spec = { ledge: true, el };
    spec.get = () => {
      if (spec.ledge) {
        const p = raw();
        if (perchOK(p)) return p;
        spec.ledge = false;           // the card scrolled away mid-trip: aim for the floor instead
        spec.fallback = clamp(p.x, 60, innerWidth - 60);
      }
      return { x: spec.fallback ?? P.x, y: floorY() };
    };
    return spec;
  };
  const pickLedge = sec => {
    if (!sec || innerWidth < 760) return null;
    const cands = [...sec.querySelectorAll(PERCH)].filter(el => {
      const r = el.getBoundingClientRect();
      return r.width >= 200 && r.top > 110 && r.top < innerHeight * 0.62;
    });
    return cands.length ? pickOne(cands) : null;
  };

  // ---------- Generators: every behaviour is a coroutine that yields once per frame ----------
  function* wait(s) { for (let t = 0; t < s; t += DT) yield; }
  function* seq(...gens) { for (const g of gens) if (g) yield* g; }

  function puff(n, spread = 1) {
    for (let i = 0; i < n; i++) parts.push({ x: 70 + rand(-14, 14) * spread, y: 119, vx: rand(-40, 40) * spread, vy: rand(-55, -15), life: rand(0.35, 0.6), age: 0, r: rand(2, 4.5) });
  }

  function* walkTo(tx, style, exiting = false) {
    P.mode = 'walk'; P.style = style; P.perch = null;
    P.prop = { bike: 'bike', car: 'car', skate: 'skate' }[style] || null;
    P.arm = style === 'run' ? 'run' : style === 'car' ? 'car' : style === 'bike' ? 'bike' : 'idle';
    P.emotion = style === 'walk' ? 'happy' : 'grin';
    const vmax = { walk: 120, run: 340, bike: 430, car: 580, skate: 360 }[style];
    const acc = vmax * 2.4;
    let v = Math.abs(P.speed) || 0, tripped = false;
    while (Math.abs(tx - P.x) > 1.5) {
      const d = Math.abs(tx - P.x), dir = Math.sign(tx - P.x);
      P.face = dir;
      v = d <= (v * v) / (2 * acc) ? Math.max(40, v - acc * DT) : Math.min(vmax, v + acc * DT);
      const step = Math.min(d, v * DT);
      P.x += dir * step; P.dist += step; P.speed = v; P.y = floorY();
      if (style === 'run' && !tripped && d > 260 && v > 250 && Math.random() < DT * 0.35) {
        tripped = true; yield* trip(); v = 80; P.mode = 'walk'; P.arm = 'run';
      }
      if (style === 'car' && Math.random() < DT * 0.4) P.arm = P.arm === 'car' ? 'carwave' : 'car';
      yield;
    }
    P.speed = 0;
    if (exiting) return;
    if (P.prop) {
      P.tilt = style === 'car' ? -6 : 4; kick(0.16);
      yield* wait(0.22);
      P.tilt = 0;
      yield* hop(0, 34);           // jump off the vehicle; it vanishes in a puff, cartoon rules
      P.prop = null; puff(12, 1.6);
    } else kick(0.1);
    P.mode = 'stand'; P.arm = 'idle'; P.emotion = 'happy';
  }

  function* hop(dx, h) {
    const sx = P.x, sy = P.y, dur = 0.42;
    P.mode = 'air'; P.arm = 'up'; P.sq = -0.14;
    for (let t = 0; t < dur; t += DT) { const u = t / dur; P.x = sx + dx * u; P.y = sy - h * 4 * u * (1 - u); yield; }
    P.x = sx + dx; P.y = sy; kick(0.22); puff(4);
  }

  function* jumpTo(spec) {
    P.mode = 'stand'; P.arm = 'idle'; P.perch = null;
    for (let t = 0; t < 0.16; t += DT) { P.sq = Math.min(0.24, P.sq + DT * 2); yield; }   // crouch
    const sx = P.x, sy = P.y, t0 = spec.get();
    const dist = Math.hypot(t0.x - sx, t0.y - sy);
    const dur = 0.45 + dist / 1500, apex = Math.max(55, (sy - t0.y) * 0.32 + 75);
    P.mode = 'air'; P.arm = 'up'; P.emotion = 'grin'; P.sq = -0.18;
    P.face = Math.sign(t0.x - sx) || P.face;
    for (let t = 0; t < dur; t += DT) {
      const u = Math.min(1, t / dur), g = spec.get();
      P.x = sx + (g.x - sx) * u; P.y = sy + (g.y - sy) * u - apex * 4 * u * (1 - u);
      P.vy = u < 0.5 ? -1 : 1; P.tilt = (u - 0.5) * 14;
      yield;
    }
    yield* land(spec, 0.28);
  }

  function* land(spec, impact) {
    const g = spec.get();
    P.x = g.x; P.y = g.y; P.tilt = 0; P.vx = 0; P.vy = 0;
    P.mode = spec.ledge ? 'sit' : 'stand'; P.perch = spec.ledge ? spec : null;
    P.arm = 'idle'; P.emotion = 'happy'; P.prop = P.prop === 'wings' || P.prop === 'chute' ? P.prop : null;
    kick(impact); puff(spec.ledge ? 3 : 6);
    yield* wait(0.12);
  }

  function* fly(spec, fromOff) {
    P.prop = 'wings'; P.mode = 'fly'; P.arm = 'up'; P.emotion = 'grin'; P.perch = null;
    if (fromOff) { const side = Math.random() < 0.5 ? -1 : 1; P.x = side < 0 ? -90 : innerWidth + 90; P.y = rand(90, innerHeight * 0.4); }
    let vx = fromOff ? 0 : P.vx, vy = -160;
    for (let t = 0; t < 7; t += DT) {
      const g = spec.get(), dx = g.x - P.x, dy = g.y - 2 - P.y, d = Math.hypot(dx, dy);
      if (d < 5) break;
      const vm = Math.min(600, d * 3 + 50);
      vx += (dx / d * vm - vx) * Math.min(1, DT * 3.6);
      vy += (dy / d * vm - vy) * Math.min(1, DT * 3.6);
      P.x += vx * DT; P.y += vy * DT + Math.sin(P.t * 10) * 0.7;
      if (Math.abs(vx) > 15) P.face = Math.sign(vx);
      P.tilt = clamp(Math.abs(vx) * 0.03, 0, 18); P.speed = Math.hypot(vx, vy);
      yield;
    }
    P.speed = 0;
    yield* land(spec, 0.2);
    for (let t = 0; t < 0.35; t += DT) yield;        // wings settle, then fold away
    P.prop = null;
  }

  function* parachute(spec) {
    const g0 = spec.get();
    P.x = clamp(g0.x + rand(-140, 140), 60, innerWidth - 60); P.y = -40;
    P.prop = 'chute'; P.chute = 1; P.mode = 'air'; P.arm = 'chute'; P.emotion = 'happy'; P.perch = null;
    while (true) {
      const g = spec.get();
      P.y += 160 * DT;
      P.x += (g.x - P.x) * Math.min(1, DT * 1.4) + Math.sin(P.t * 2.6) * 34 * DT;
      P.tilt = Math.sin(P.t * 2.6) * 9;
      if (P.y >= g.y) break;
      yield;
    }
    yield* land(spec, 0.24);
    for (let t = 0; t < 0.45; t += DT) { P.chute = 1 - t / 0.45; yield; }
    P.prop = null; P.chute = 1;
  }

  function* fallFromSky(spec) {
    const g0 = spec.get();
    P.x = g0.x; P.y = -110; P.vy = 0; P.mode = 'air'; P.arm = 'up'; P.emotion = 'o'; P.perch = null;
    let spin = 0;
    while (true) {
      const g = spec.get();
      P.vy += 2300 * DT; P.y += P.vy * DT; P.x += (g.x - P.x) * Math.min(1, DT * 6);
      spin += 760 * DT; P.tilt = spin;
      if (P.y >= g.y) break;
      yield;
    }
    yield* faceplant(spec);
  }

  function* faceplant(spec) {
    const g = spec.get();
    P.x = g.x; P.y = g.y; P.vy = 0; P.tilt = 90; P.mode = 'lie'; P.prop = null;
    kick(0.38); puff(10, 1.4); P.dizzy = 1.5; P.emotion = 'dizzy';
    yield* wait(1.1);
    for (let t = 0; t < 0.4; t += DT) { P.tilt = 90 * (1 - t / 0.4); yield; }
    P.tilt = 0; P.mode = spec.ledge ? 'sit' : 'stand'; P.perch = spec.ledge ? spec : null; P.emotion = 'grin'; kick(0.12);
  }

  function* trip() {
    P.emotion = 'o'; P.mode = 'lie'; P.arm = 'up';
    const dir = P.face, v0 = P.speed;
    for (let t = 0; t < 0.24; t += DT) { P.tilt = 90 * Math.min(1, t / 0.18); P.x += dir * v0 * DT * (1 - t / 0.24); yield; }
    kick(0.32); puff(8, 1.3); P.dizzy = 1.2; P.emotion = 'dizzy'; P.speed = 0;
    yield* wait(0.95);
    for (let t = 0; t < 0.35; t += DT) { P.tilt = 90 * (1 - t / 0.35); yield; }
    P.tilt = 0; P.emotion = 'worried';
    yield* wait(0.25);
  }

  function* peekIn(side, spec) {
    P.y = floorY(); P.x = side < 0 ? -40 : innerWidth + 40; P.face = side < 0 ? 1 : -1;
    P.mode = 'stand'; P.arm = 'idle'; P.emotion = 'o'; P.prop = null; P.perch = null;
    const edge = side < 0 ? 22 : innerWidth - 22;
    for (let t = 0; t < 0.5; t += DT) { P.x += (edge - P.x) * Math.min(1, DT * 6); P.lean = 16 * Math.min(1, t / 0.3); yield; }
    P.look = { x: innerWidth / 2 - 200 * P.face, y: innerHeight / 2 }; yield* wait(0.45);
    P.look = { x: innerWidth / 2 + 200 * P.face, y: innerHeight / 3 }; yield* wait(0.45);
    P.look = null; P.emotion = 'grin'; P.lean = 0; kick(0.1);
    yield* wait(0.2);
    yield* travelOnFloor(spec.ledge ? spec.get().x : spec.get().x);
    if (spec.ledge) yield* jumpOrFly(spec);
  }

  function* travelOnFloor(tx) {
    const d = Math.abs(tx - P.x);
    const style = d < 200 ? 'walk' : d < 420 ? pickOne(['walk', 'run']) : pickOne(['run', 'run', 'bike', 'car', 'skate']);
    yield* walkTo(tx, style);
  }

  function* jumpOrFly(spec) {
    const g = spec.get();
    if (!spec.ledge) return;
    if (Math.abs(g.x - P.x) < 380 && P.y - g.y < 330) yield* jumpTo(spec);
    else yield* fly(spec, false);
  }

  function* hopDown() {
    if (P.mode !== 'sit') return;
    const x = clamp(P.x + P.face * rand(40, 90), 50, innerWidth - 50);
    yield* jumpTo(floorSpot(x));
  }

  function* ballistic() {
    P.mode = 'air'; P.arm = 'up'; P.perch = null; P.prop = null;
    let bounces = 0, maxImpact = 0;
    while (true) {
      P.vy += 2400 * DT; P.x += P.vx * DT; P.y += P.vy * DT;
      P.tilt = clamp(P.tilt + P.vx * DT * 0.6, -200, 200);
      const half = size() * 0.32;
      if (P.x < half) { P.x = half; P.vx = Math.abs(P.vx) * 0.5; kick(0.2); }
      if (P.x > innerWidth - half) { P.x = innerWidth - half; P.vx = -Math.abs(P.vx) * 0.5; kick(0.2); }
      if (P.y < 40 && P.vy < 0) { P.y = 40; P.vy *= -0.3; }
      if (P.y >= floorY()) {
        P.y = floorY();
        const imp = P.vy; maxImpact = Math.max(maxImpact, imp);
        if (imp > 450 && bounces < 3) { P.vy = -imp * 0.34; P.vx *= 0.6; bounces++; kick(Math.min(0.42, imp / 3200)); puff(5); }
        else { P.vy = 0; P.vx = 0; break; }
      }
      yield;
    }
    if (maxImpact > 1300) yield* faceplant(floorSpot(P.x));
    else { for (let t = 0; t < 0.25; t += DT) { P.tilt *= 0.8; yield; } P.tilt = 0; P.mode = 'stand'; P.arm = 'idle'; kick(0.16); }
  }

  // ---------- Exits: leave the screen so the next entrance can be a different stunt ----------
  function* flyOff() {
    P.prop = 'wings'; P.mode = 'fly'; P.arm = 'up'; P.emotion = 'grin'; P.perch = null;
    const dir = P.x < innerWidth / 2 ? -1 : 1;
    P.face = dir;
    let vx = 0, vy = -80;
    for (let t = 0; t < 3; t += DT) {
      vx += dir * 950 * DT; vy -= 650 * DT;
      P.x += vx * DT; P.y += vy * DT;
      P.tilt = clamp(Math.abs(vx) * 0.03, 0, 20); P.speed = Math.hypot(vx, vy);
      if (P.y < -170 || P.x < -220 || P.x > innerWidth + 220) break;
      yield;
    }
  }

  function* superJumpOff() {
    P.mode = 'stand'; P.arm = 'idle'; P.emotion = 'grin'; P.perch = null;
    for (let t = 0; t < 0.22; t += DT) { P.sq = Math.min(0.3, P.sq + DT * 2.4); yield; }   // deep crouch
    P.mode = 'air'; P.arm = 'up'; P.sq = -0.32; puff(10, 1.5);
    let vy = -1700;
    while (P.y > -220) { P.y += vy * DT; vy *= 0.995; yield; }
  }

  function* exitStage() {
    if (P.mode === 'sit') yield* hopDown();
    const kind = pickOne(['run', 'car', 'bike', 'skate', 'fly', 'jump']);
    if (kind === 'fly') yield* flyOff();
    else if (kind === 'jump') yield* superJumpOff();
    else yield* walkTo(P.x < innerWidth / 2 ? -170 : innerWidth + 170, kind, true);
    P.prop = null; P.tilt = 0; P.speed = 0; P.mode = 'stand'; P.y = floorY();
  }

  // ---------- Gestures while talking ----------
  function* gesture(tip) {
    const act = tip.act === 'point' && !(tip.at && document.querySelector(tip.at)) ? 'wave' : tip.act;
    switch (act) {
      case 'point': {
        P.pointEl = document.querySelector(tip.at);
        const r = P.pointEl.getBoundingClientRect();
        P.face = Math.sign(r.left + r.width / 2 - P.x) || P.face;
        P.arm = 'point'; P.emotion = 'grin';
        yield* wait(1.9);
        P.pointEl = null; P.look = null;
        break;
      }
      case 'shrug': P.arm = 'shrug'; P.emotion = 'worried'; kick(-0.1); yield* wait(1.5); break;
      case 'proud': P.arm = 'proud'; P.emotion = 'grin'; kick(-0.06); yield* wait(1.9); break;
      case 'cheer': P.arm = 'cheer'; P.emotion = 'grin'; kick(0.14); yield* wait(1.4); break;
      case 'scratch': P.arm = 'scratch'; P.emotion = 'worried'; yield* wait(1.7); break;
      default: P.arm = 'wave'; P.emotion = 'grin'; yield* wait(1.3);
    }
    P.arm = 'idle'; P.emotion = 'happy';
  }

  // ---------- Planning: where to go for a section, and how ----------
  function entrance(spec, side) {
    const kinds = ['car', 'bike', 'skate', 'run', 'parachute', 'fall', 'peek', 'fly'].filter(k => k !== lastEntrance);
    const kind = pickOne(kinds);
    lastEntrance = kind;
    if (kind === 'parachute') return parachute(spec);
    if (kind === 'fall') return fallFromSky(spec);
    if (kind === 'fly') return fly(spec, true);
    if (kind === 'peek') return peekIn(spec.get().x < innerWidth / 2 ? -1 : 1, spec);
    // Drive or run in from the opposite side and cross the screen.
    const fromLeft = spec.get().x > innerWidth / 2;
    return (function* () {
      P.x = fromLeft ? -120 : innerWidth + 120; P.y = floorY(); P.speed = 0;
      yield* walkTo(spec.get().x, kind);
      if (spec.ledge) yield* jumpOrFly(spec);
    })();
  }

  function plan(idx) {
    pending = null; spoken = false; hideBubble();
    const sec = document.querySelector(TIPS[idx].sel);
    lastSide = Math.random() < 0.7 ? -lastSide : lastSide;          // usually switch sides
    const ledge = Math.random() < 0.62 ? pickLedge(sec) : null;
    const spec = ledge
      ? ledgeSpot(ledge, lastSide < 0 ? rand(0.1, 0.24) : rand(0.76, 0.9))
      : floorSpot(lastSide < 0 ? rand(70, 130) : innerWidth - rand(70, 130));
    const onScreen = !P.hidden && P.x > -20 && P.x < innerWidth + 20;
    let travel;
    if (!onScreen) travel = entrance(spec, lastSide);
    else if (Math.random() < 0.38) travel = (function* () { yield* exitStage(); yield* entrance(spec, lastSide); })();
    else travel = (function* () {
      if (P.mode === 'sit') yield* hopDown();
      if (spec.ledge) {
        const g = spec.get();
        if (Math.abs(g.x - P.x) > 380 && Math.random() < 0.5) yield* travelOnFloor(g.x);
        yield* jumpOrFly(spec);
      } else if (Math.random() < 0.15) {
        yield* fly(spec, false);
      } else yield* travelOnFloor(spec.get().x);
    })();
    start(seq(travel, arrive()), 'travel');
  }

  function* arrive() {
    curKind = 'talk';                                  // the bubble may show from here on
    P.face = P.x < innerWidth / 2 ? 1 : -1;            // turn to face into the page
    const tip = TIPS[tipIdx];
    say(tip.text);
    yield* gesture(tip);
  }

  function start(gen, kind) { cur = gen; curKind = kind; }

  // ---------- Idle life ----------
  function idleAction() {
    if (P.mode !== 'stand' && P.mode !== 'sit') return null;
    if (performance.now() - lastInteract > 30000) return sleep();
    const acts = [
      function* () { P.arm = 'wave'; yield* wait(1.1); P.arm = 'idle'; },
      function* () { P.look = { x: P.x - 400, y: P.y - 140 }; yield* wait(0.7); P.look = { x: P.x + 400, y: P.y - 200 }; yield* wait(0.7); P.look = null; },
      function* () { P.arm = 'scratch'; P.emotion = 'worried'; yield* wait(1.3); P.arm = 'idle'; P.emotion = 'happy'; },
      function* () { P.arm = 'pulse'; P.emotion = 'happy'; yield* wait(1.6); P.arm = 'idle'; },
      function* () { if (P.mode === 'stand') { P.tap = true; P.emotion = 'sleepy'; yield* wait(1.5); P.tap = false; P.emotion = 'happy'; } },
      function* () { if (P.mode === 'stand') yield* hop(0, 26); },
      function* () { P.emotion = 'o'; P.arm = 'up'; yield* wait(0.35); P.emotion = 'sleepy'; yield* wait(0.6); P.arm = 'idle'; P.emotion = 'happy'; },   // yawn
    ];
    return pickOne(acts)();
  }

  function* sleep() {
    P.sleep = true; P.emotion = 'sleepy'; hideBubble();
    while (P.sleep) yield;
  }

  function wake() {
    if (!P.sleep) return;
    P.sleep = false; P.emotion = 'o'; kick(0.25);
    start((function* () { yield* wait(0.3); P.emotion = 'happy'; say(pickOne(QUIPS.wake)); yield* wait(2.4); say(TIPS[tipIdx].text); })(), 'react');
  }

  // ---------- Speech ----------
  let typer = null;
  function say(text) {
    clearInterval(typer);
    spoken = true;
    textEl.textContent = '';
    const last = tipIdx === TIPS.length - 1;
    nextBtn.textContent = last ? 'Back to top' : 'Show me next';
    if (reduce) { textEl.textContent = text; return; }
    P.talking = true;
    let i = 0;
    typer = setInterval(() => {
      textEl.textContent = text.slice(0, ++i);
      if (i >= text.length) { clearInterval(typer); P.talking = false; }
    }, 17);
  }
  function hideBubble() { bubble.classList.remove('on'); }

  // ---------- Rendering ----------
  const MOUTH = {
    happy: ['M63 85 Q70 91 77 85', false], grin: ['M61 84 Q70 96 79 84 Q70 88 61 84Z', true],
    o: ['M66.5 86.5 A3.5 4 0 1 0 73.5 86.5 A3.5 4 0 1 0 66.5 86.5Z', true], worried: ['M63 89 Q70 83.5 77 89', false],
    sleepy: ['M65 87 Q70 88.5 75 87', false], dizzy: ['M61 87 Q64.5 83.5 68 87 Q71.5 90.5 75 87 Q77 85 79 86.5', false],
  };
  const BROW = { happy: [0, 0], grin: [-1, 0], o: [-3.2, 0], worried: [-1.5, 12], sleepy: [1.4, -4], dizzy: [-1, -10] };
  const LID = { happy: 0, grin: 0.18, o: 0, worried: 0.05, sleepy: 0.72, dizzy: 0.1 };

  let bodyM = { bob: 0, tilt: 0, sx: 1, sy: 1 };
  const T = (px, py) => {           // apply the body transform to an SVG point
    const a = bodyM.tilt * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
    const x = (px - 70) * bodyM.sx, y = (py - 120) * bodyM.sy;
    return [70 + x * c - y * s, 120 + x * s + y * c + bodyM.bob];
  };
  const limb = (a, b, bend) => {
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1;
    const k = bend * Math.max(0, 22 - L) * 0.55 + bend * 2;
    return `M${a[0].toFixed(1)} ${a[1].toFixed(1)} Q${(mx + dy / L * k).toFixed(1)} ${(my - dx / L * k).toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
  };
  const show = (el, on) => { el.style.display = on ? '' : 'none'; };

  function render() {
    const W = size(), H = W * VB.h / VB.w, k = W / VB.w;
    const offY = P.mode === 'sit' ? (120 - 101) * k : 0;
    charEl.style.width = `${W}px`; charEl.style.height = `${H}px`;
    charEl.style.transform = `translate3d(${(P.x - (70 - VB.x) * k).toFixed(1)}px,${(P.y + offY - (120 - VB.y) * k).toFixed(1)}px,0)`;
    R.flip.setAttribute('transform', P.face < 0 ? 'translate(140 0) scale(-1 1)' : '');

    const walking = P.mode === 'walk' && !P.prop;
    const ph = P.dist * (P.style === 'run' ? 0.075 : 0.11);
    let bob = 0, extra = 1, lean = P.lean;
    if (walking) { bob = -Math.abs(Math.sin(ph)) * (P.style === 'run' ? 4.2 : 2.4); lean += P.style === 'run' ? 9 : 2; }
    if (P.prop === 'car') { extra = 0.62; bob -= 26 + Math.sin(P.t * 22) * (P.speed > 30 ? 0.8 : 0); }
    else if (P.prop === 'bike') { extra = 0.8; bob -= 16; lean += 6; }
    else if (P.prop === 'skate') { bob -= 6; lean += P.speed > 30 ? 5 : 0; }
    const breath = Math.sin(P.t * 2.3) * 0.014;
    bodyM = { bob, tilt: P.tilt + lean, sx: (1 + P.sq) * extra, sy: (1 - P.sq + breath) * extra };
    R.body.setAttribute('transform', `translate(0 ${bob.toFixed(2)}) translate(70 120) rotate(${bodyM.tilt.toFixed(2)}) scale(${bodyM.sx.toFixed(3)} ${bodyM.sy.toFixed(3)}) translate(-70 -120)`);

    // Heartbeat: lub-dub on the heart itself.
    const bp = (P.t * (P.arm === 'pulse' ? 1.9 : 1.15)) % 1;
    const beat = bp < 0.1 ? Math.sin(bp / 0.1 * Math.PI) : bp > 0.16 && bp < 0.26 ? 0.55 * Math.sin((bp - 0.16) / 0.1 * Math.PI) : 0;
    R.heart.setAttribute('transform', `translate(70 76) scale(${(1 + beat * 0.04).toFixed(3)}) translate(-70 -76)`);

    // Legs
    const hL = T(64, 99), hR = T(76, 99);
    let fL, fR, bend = 1;
    if (P.mode === 'sit') { fL = [hL[0] - 1 + 3 * Math.sin(P.t * 3.1), hL[1] + 19]; fR = [hR[0] + 2 + 3 * Math.sin(P.t * 3.1 + 1.7), hR[1] + 19]; bend = 1.2; }
    else if (P.mode === 'lie') { fL = T(62, 121); fR = T(78, 121); bend = 0.2; }
    else if (P.prop === 'bike') { const a = P.dist * 0.09, c = [70, 111], r = 6.5; fL = [c[0] + r * Math.cos(a), c[1] + r * Math.sin(a)]; fR = [c[0] - r * Math.cos(a), c[1] - r * Math.sin(a)]; bend = 1.4; }
    else if (P.prop === 'skate') { fL = [58, 116]; fR = [82 - (P.speed > 60 ? 9 * Math.max(0, Math.sin(P.t * 7)) : 0), 116]; }
    else if (P.held) { const sw = Math.sin(P.t * 7) * 3 - P.vx * 0.006; fL = [hL[0] - 2 + sw, hL[1] + 19]; fR = [hR[0] + 2 + sw, hR[1] + 19]; bend = 0.5; }
    else if (P.mode === 'air' || P.mode === 'fly') { fL = [hL[0] - 3, hL[1] + 15]; fR = [hR[0] + 4, hR[1] + 13]; bend = 1.6; }
    else if (walking) {
      const st = P.style === 'run' ? 12 : 7.5, lift = P.style === 'run' ? 8 : 4.8;
      fL = [64 + st * Math.sin(ph), 120 - lift * Math.max(0, Math.cos(ph))];
      fR = [76 + st * Math.sin(ph + Math.PI), 120 - lift * Math.max(0, Math.cos(ph + Math.PI))];
    } else { fL = [62, 120]; fR = [78 - (P.tap ? 0 : 0), 120 - (P.tap ? 3 * Math.max(0, Math.sin(P.t * 14)) : 0)]; }
    const legsOn = P.prop !== 'car';
    show(R.legL, legsOn); show(R.legR, legsOn); show(R.shoeL, legsOn); show(R.shoeR, legsOn);
    if (legsOn) {
      R.legL.setAttribute('d', limb(hL, fL, bend)); R.legR.setAttribute('d', limb(hR, fR, bend));
      const ang = P.mode === 'lie' ? bodyM.tilt : 0;
      R.shoeL.setAttribute('transform', `translate(${(fL[0] + 2).toFixed(1)} ${fL[1].toFixed(1)}) rotate(${ang})`);
      R.shoeR.setAttribute('transform', `translate(${(fR[0] + 2).toFixed(1)} ${fR[1].toFixed(1)}) rotate(${ang})`);
    }

    // Arms
    const sL = T(43, 79), sR = T(97, 79);
    const sway = Math.sin(P.t * 2.3) * 1.5;
    let aL = T(36, 93 + sway), aR = T(104, 93 - sway);
    switch (P.arm) {
      case 'run': aL = T(38 + 9 * Math.sin(ph + Math.PI), 86); aR = T(102 + 9 * Math.sin(ph), 86); break;
      case 'wave': aR = T(110 + 4 * Math.sin(P.t * 16), 54); break;
      case 'up': aL = T(32, 54 + Math.sin(P.t * 12) * 2); aR = T(108, 54 - Math.sin(P.t * 12) * 2); break;
      case 'chute': aL = T(38, 50); aR = T(102, 50); break;
      case 'car': aL = [92, 86]; aR = [98, 88]; break;
      case 'carwave': aL = [94, 86]; aR = T(108 + 4 * Math.sin(P.t * 16), 52); break;
      case 'bike': aL = [104, 79]; aR = [108, 80]; break;
      case 'scratch': aR = T(92 + Math.sin(P.t * 20) * 2, 50); break;
      case 'pulse': aR = T(66, 80); aL = T(64, 84); break;
      case 'shrug': aL = T(30, 70 - Math.abs(Math.sin(P.t * 3)) * 3); aR = T(110, 70 - Math.abs(Math.sin(P.t * 3)) * 3); break;
      case 'proud': aL = T(47, 95); aR = T(93, 95); break;
      case 'cheer': aR = T(106, 50 + 5 * Math.sin(P.t * 14)); break;
      case 'point': {
        if (!P.pointEl) break;
        const r = P.pointEl.getBoundingClientRect();
        const tx = r.left + r.width / 2, ty = r.top + Math.min(r.height / 2, 120);
        const dx = (tx - P.x) * P.face, dy = ty - (P.y + offY - 60 * k), n = Math.hypot(dx, dy) || 1;
        aR = T(97 + dx / n * 27, 79 + dy / n * 27);
        P.look = { x: tx, y: ty };
        break;
      }
      default: break;
    }
    const elbow = P.arm === 'proud' ? 2.4 : 0.9;     // hands on hips push the elbows out
    R.armL.setAttribute('d', limb(sL, aL, -elbow)); R.armR.setAttribute('d', limb(sR, aR, elbow));
    R.handL.setAttribute('cx', aL[0].toFixed(1)); R.handL.setAttribute('cy', aL[1].toFixed(1));
    R.handR.setAttribute('cx', aR[0].toFixed(1)); R.handR.setAttribute('cy', aR[1].toFixed(1));

    // Props
    show(R.car, P.prop === 'car'); show(R.bike, P.prop === 'bike'); show(R.skate, P.prop === 'skate');
    show(R.wings, P.prop === 'wings'); show(R.chute, P.prop === 'chute');
    show(R.helmet, P.prop === 'bike' || P.prop === 'skate');
    if (P.prop === 'car') { const a = (P.dist / 10) * 57.3; R.cw1.setAttribute('transform', `rotate(${a % 360} 34 112)`); R.cw2.setAttribute('transform', `rotate(${a % 360} 106 112)`); }
    if (P.prop === 'bike') { const a = (P.dist / 12) * 57.3; R.bw1.setAttribute('transform', `rotate(${a % 360} 30 108)`); R.bw2.setAttribute('transform', `rotate(${a % 360} 110 108)`); }
    if (P.prop === 'wings') {
      P.flap += DT * (P.mode === 'fly' ? 26 : 9);
      const f = Math.sin(P.flap) * 26;
      R.wl.setAttribute('transform', `rotate(${f} 48 82)`); R.wr.setAttribute('transform', `rotate(${-f} 92 82)`);
    }
    if (P.prop === 'chute') {
      R.chute.setAttribute('transform', `translate(70 2) scale(${(0.3 + 0.7 * P.chute).toFixed(3)} ${P.chute.toFixed(3)}) translate(-70 -2)`);
      R.cords.setAttribute('d', `M20 2 L${aL[0].toFixed(1)} ${aL[1].toFixed(1)} M46 2 L${aL[0].toFixed(1)} ${aL[1].toFixed(1)} M94 2 L${aR[0].toFixed(1)} ${aR[1].toFixed(1)} M120 2 L${aR[0].toFixed(1)} ${aR[1].toFixed(1)}`);
    }
    R.lines.setAttribute('opacity', P.speed > 280 ? Math.min(0.8, (P.speed - 280) / 300).toFixed(2) : '0');

    // Face
    const emo = P.emotion;
    const [md, filled] = P.talking && Math.floor(P.t / 0.09) % 2 ? MOUTH.o : MOUTH[emo] || MOUTH.happy;
    R.mouth.setAttribute('d', md); R.mouth.setAttribute('fill', filled ? LINE : 'none');
    const [by, ba] = BROW[emo] || BROW.happy;
    R.bL.setAttribute('transform', `translate(0 ${by}) rotate(${ba} 62 61)`); R.bR.setAttribute('transform', `translate(0 ${by}) rotate(${-ba} 78 61)`);
    let ox, oy;
    if (P.dizzy > 0) { ox = 2.3 * Math.cos(P.t * 13); oy = 2.3 * Math.sin(P.t * 13); }
    else {
      const tgt = P.look || mouse, hx = P.x, hy = P.y + offY - 55 * k;
      const dx = tgt.x - hx, dy = tgt.y - hy, n = Math.hypot(dx, dy) || 1, m = Math.min(1, n / 60) * 2.3;
      ox = dx / n * m * P.face; oy = dy / n * m;
    }
    R.pl.setAttribute('cx', (62 + ox).toFixed(2)); R.pl.setAttribute('cy', (71 + oy).toFixed(2));
    R.pr.setAttribute('cx', (78 + ox).toFixed(2)); R.pr.setAttribute('cy', (71 + oy).toFixed(2));
    R.gl.setAttribute('cx', (63 + ox * 0.6).toFixed(2)); R.gr.setAttribute('cx', (79 + ox * 0.6).toFixed(2));
    const closed = Math.max(P.blink, P.sleep ? 1 : LID[emo] || 0);
    const lh = (14 * closed).toFixed(2);
    R.lidL.setAttribute('height', lh); R.lidR.setAttribute('height', lh);

    // Effects (not mirrored)
    show(R.stars, P.dizzy > 0); show(R.zzz, P.sleep); show(R.sweat, emo === 'worried');
    const head = T(70, 44);
    const hx2 = P.face < 0 ? 140 - head[0] : head[0];
    if (P.dizzy > 0) {
      [...R.stars.children].forEach((s, i) => {
        const a = P.t * 6 + i * 2.09;
        s.setAttribute('transform', `translate(${(hx2 + Math.cos(a) * 20).toFixed(1)} ${(head[1] - 2 + Math.sin(a) * 6).toFixed(1)}) rotate(${(P.t * 300) % 360})`);
      });
    }
    if (P.sleep) R.zzz.setAttribute('opacity', (0.55 + 0.45 * Math.sin(P.t * 3)).toFixed(2));
    parts.forEach((p, i) => { if (dustDots[i]) { dustDots[i].setAttribute('cx', p.x.toFixed(1)); dustDots[i].setAttribute('cy', p.y.toFixed(1)); dustDots[i].setAttribute('r', (p.r * (1 + p.age / p.life)).toFixed(2)); dustDots[i].setAttribute('opacity', (1 - p.age / p.life).toFixed(2)); } });
    for (let i = parts.length; i < dustDots.length; i++) dustDots[i].setAttribute('r', '0');

    const air = P.mode === 'sit' ? 0 : clamp((floorY() - P.y) / 260, 0, 1);
    R.shadow.setAttribute('opacity', (0.22 * (1 - air)).toFixed(3));
    R.shadow.setAttribute('rx', (26 * (1 + P.sq) * (1 - air * 0.5)).toFixed(1));
    R.shadow.setAttribute('cy', P.prop === 'car' ? '123' : '122');

    placeBubble(k, offY);
  }

  const bub = { x: 0, y: 0, live: false };
  function placeBubble(k, offY) {
    const want = spoken && !P.hidden && !P.held && !P.sleep && (curKind !== 'travel' || !cur) && (P.mode === 'stand' || P.mode === 'sit');
    bubble.classList.toggle('on', want);
    if (!want) { bub.live = false; return; }
    const bw = bubble.offsetWidth || 260, bh = bubble.offsetHeight || 90;
    const headTop = P.y + offY - 86 * k;
    const right = P.x < innerWidth / 2;
    const tx = clamp(right ? P.x + 34 * k : P.x - 34 * k - bw, 8, innerWidth - bw - 8);
    const ty = clamp(headTop - bh * 0.55, 72, innerHeight - bh - 12);
    if (!bub.live) { bub.x = tx; bub.y = ty; bub.live = true; }       // appear in place, then glide
    else { const a = 1 - Math.exp(-DT * 14); bub.x += (tx - bub.x) * a; bub.y += (ty - bub.y) * a; }
    bubble.dataset.side = right ? 'right' : 'left';
    bubble.style.transform = `translate3d(${bub.x.toFixed(1)}px,${bub.y.toFixed(1)}px,0)`;
  }

  // ---------- Main loop ----------
  let last = performance.now(), raf = 0;
  const active = () => !landing.classList.contains('hidden') && !document.hidden;
  function frame(now) {
    raf = requestAnimationFrame(frame);
    DT = Math.min(0.05, (now - last) / 1000); last = now;
    if (!active() || P.hidden) return;
    P.t += DT;
    // Squash spring and timers
    P.sqV += (-300 * P.sq - 15 * P.sqV) * DT; P.sq += P.sqV * DT;
    if (P.dizzy > 0) P.dizzy = Math.max(0, P.dizzy - DT);
    if (P.t > nextBlink) { P.blink = Math.min(1, P.blink + DT * 14); if (P.blink >= 1) nextBlink = P.t + 0.08; }
    else if (P.blink > 0) { P.blink = Math.max(0, P.blink - DT * 12); if (P.blink === 0) nextBlink = P.t + rand(2, 5.5); }
    for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; p.age += DT; p.x += p.vx * DT; p.y += p.vy * DT; p.vy += 60 * DT; if (p.age > p.life) parts.splice(i, 1); }

    if (P.held) heldStep();
    else {
      // Perched on a card: ride along with it; if it scrolls away, fall off.
      if (P.mode === 'sit' && P.perch && (!cur || curKind === 'idle')) {
        const g = P.perch.get();
        if (!P.perch.ledge) {
          P.perch = null; P.mode = 'air'; P.vx = P.face * 60; P.vy = -260; P.emotion = 'o';
          start(seq(ballistic(), (function* () { say(pickOne(QUIPS.fell)); yield* wait(2.4); say(TIPS[tipIdx].text); })()), 'react');
        } else { P.x = g.x; P.y = g.y; }
      } else if (P.mode === 'stand' && !cur) P.y = floorY();
      if (cur) {
        const r = cur.next();
        if (r.done) {
          cur = null; curKind = null;
          if (pending !== null) plan(pending);
          else if (!spoken && P.mode !== 'air') say(TIPS[tipIdx].text);
          nextIdle = P.t + rand(3.5, 7);
        }
      } else if (P.t > nextIdle) {
        const g = idleAction();
        if (g) start(g, 'idle');
        nextIdle = P.t + rand(4, 8);
      }
    }
    render();
  }

  // ---------- Drag and throw ----------
  const drag = { on: false, id: 0, ox: 0, oy: 0, px: 0, py: 0, sx: 0, sy: 0, t0: 0, hist: [] };
  function heldStep() {
    const tx = drag.px + drag.ox, ty = drag.py + drag.oy;
    const nx = P.x + (tx - P.x) * Math.min(1, DT * 22), ny = P.y + (ty - P.y) * Math.min(1, DT * 22);
    P.vx = (nx - P.x) / DT; P.vy = (ny - P.y) / DT; P.x = nx; P.y = ny;
    P.tilt += (clamp(-P.vx * 0.03, -35, 35) - P.tilt) * Math.min(1, DT * 8);
  }
  charEl.addEventListener('pointerdown', e => {
    if (reduce || P.hidden) return;
    lastInteract = performance.now(); wake();
    drag.on = true; drag.id = e.pointerId; drag.px = e.clientX; drag.py = e.clientY; drag.sx = e.clientX; drag.sy = e.clientY;
    drag.t0 = performance.now(); drag.hist = [[e.clientX, e.clientY, drag.t0]];
    drag.ox = P.x - e.clientX; drag.oy = P.y + (P.mode === 'sit' ? (120 - 101) * kScale() : 0) - e.clientY;
    charEl.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  charEl.addEventListener('pointermove', e => {
    if (!drag.on || e.pointerId !== drag.id) return;
    drag.px = e.clientX; drag.py = e.clientY;
    const now = performance.now();
    drag.hist.push([e.clientX, e.clientY, now]);
    while (drag.hist.length > 2 && now - drag.hist[0][2] > 90) drag.hist.shift();
    if (!P.held && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) > 6) {
      P.held = true; cur = null; curKind = null; P.perch = null; P.prop = null; P.mode = 'air'; P.arm = 'up';
      P.emotion = pickOne(['o', 'grin']); hideBubble(); kick(-0.18);
    }
  });
  const release = e => {
    if (!drag.on || e.pointerId !== drag.id) return;
    drag.on = false;
    if (!P.held) { poke(); return; }
    P.held = false;
    const h = drag.hist, a = h[0], b = h[h.length - 1], dt = Math.max(16, b[2] - a[2]) / 1000;
    P.vx = clamp((b[0] - a[0]) / dt, -2600, 2600); P.vy = clamp((b[1] - a[1]) / dt, -2600, 2600);
    P.emotion = Math.hypot(P.vx, P.vy) > 900 ? 'o' : 'grin';
    start(seq(ballistic(), (function* () { P.face = P.x < innerWidth / 2 ? 1 : -1; say(pickOne(QUIPS.thrown)); yield* wait(2.6); say(TIPS[tipIdx].text); })()), 'react');
  };
  charEl.addEventListener('pointerup', release);
  charEl.addEventListener('pointercancel', release);
  charEl.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); poke(); } });

  function poke() {
    lastInteract = performance.now();
    if (P.sleep) { wake(); return; }
    if (curKind === 'travel') return;
    kick(0.3); P.emotion = 'grin';
    start((function* () {
      if (P.mode === 'stand' && !reduce) yield* hop(0, 30);
      say(pickOne(QUIPS.poke)); yield* wait(2.4); P.emotion = 'happy'; say(TIPS[tipIdx].text);
    })(), 'react');
  }

  // ---------- Sections, buttons, visibility ----------
  const sections = TIPS.map(t => document.querySelector(t.sel));
  const onSection = idx => {
    lastInteract = performance.now();
    if (P.sleep) { P.sleep = false; P.emotion = 'o'; }
    if (idx === tipIdx && (spoken || cur)) return;
    tipIdx = idx;
    if (P.hidden) return;
    if (reduce) { say(TIPS[idx].text); bubble.classList.add('on'); return; }
    if (!cur || curKind === 'idle' || curKind === 'react' || curKind === 'talk') plan(idx); else pending = idx;
  };
  const io = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.isIntersecting) { const i = sections.indexOf(e.target); if (i >= 0) onSection(i); } });
  }, { rootMargin: '-45% 0px -45% 0px', threshold: 0 });

  nextBtn.addEventListener('click', () => {
    const n = tipIdx === TIPS.length - 1 ? 0 : tipIdx + 1;
    const el = sections[n];
    if (n === 0) scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
    else if (el) el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
  });
  layer.querySelector('.pip2-hide').addEventListener('click', () => {
    localStorage.setItem(STORE, '1'); hideBubble();
    if (reduce) { P.hidden = true; layer.classList.add('gone'); summon.classList.add('visible'); return; }
    start((function* () {
      yield* hopDown();
      P.emotion = 'grin';
      yield* walkTo(P.x < innerWidth / 2 ? -140 : innerWidth + 140, 'run');
      P.hidden = true; layer.classList.add('gone'); summon.classList.add('visible');
    })(), 'travel');
  });
  summon.addEventListener('click', () => {
    localStorage.removeItem(STORE);
    P.hidden = false; P.x = -300; layer.classList.remove('gone'); summon.classList.remove('visible');
    plan(tipIdx);
  });

  const syncView = () => {
    const on = !landing.classList.contains('hidden');
    layer.classList.toggle('off', !on); summon.classList.toggle('off', !on);
  };
  new MutationObserver(syncView).observe(landing, { attributes: true, attributeFilter: ['class'] });
  syncView();

  addEventListener('pointermove', e => { mouse.x = e.clientX; mouse.y = e.clientY; lastInteract = performance.now(); if (P.sleep && !drag.on) wake(); }, { passive: true });
  addEventListener('scroll', () => { lastInteract = performance.now(); }, { passive: true });
  addEventListener('resize', () => { P.x = clamp(P.x, -300, innerWidth + 300); if (P.mode === 'stand') P.y = floorY(); });

  // Debug/test hook (read-only snapshot).
  window.__pip = () => ({ x: Math.round(P.x), y: Math.round(P.y), mode: P.mode, prop: P.prop, face: P.face, emotion: P.emotion, arm: P.arm, tip: tipIdx, kind: curKind, perched: !!(P.perch && P.perch.ledge), hidden: P.hidden, bubble: bubble.classList.contains('on'), lastEntrance });

  // ---------- Start ----------
  if (localStorage.getItem(STORE) === '1') { P.hidden = true; layer.classList.add('gone'); summon.classList.add('visible'); }
  if (reduce) {
    P.x = innerWidth - 90; P.y = floorY(); P.face = -1; render();
    setTimeout(() => { sections.forEach(s => s && io.observe(s)); if (!P.hidden) { say(TIPS[0].text); bubble.classList.add('on'); } }, 600);
    return;
  }
  P.y = floorY();
  raf = requestAnimationFrame(frame);
  setTimeout(() => {
    sections.forEach(s => s && io.observe(s));
    if (!P.hidden && !cur) plan(0);
  }, 1200);
})();
