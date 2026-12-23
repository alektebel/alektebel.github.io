'use strict';
/* What lives in the dark of this page. Two strands of DNA run down the margins, and the gaps between
   the pictures hold eyes, claws, jaws, spines and the outlines of animals from the game. None of it
   shows until the pointer comes near: the strand lights up and twists, the eyes open and follow you,
   and it all fades once you move on. It sits behind the page and never under words or pictures.
   With reduced motion, or without a mouse, a few of the same drawings are simply printed there. */
(() => {
  const REACH = 190;                       // px around the pointer that wakes things
  const IN_MS = 170, OUT_MS = 620;
  const RUNG = 13;                         // px between base pairs
  const GRID_X = 66, GRID_Y = 66;           // one possible inhabitant per tile
  const MOST = 26;                         // alive at once
  const CLEAR = 9;                         // empty space kept around words and pictures
  const REST_MS = 4000;                    // the loop sleeps after this long without a move
  const BONE = '239,232,216', GRASS = '143,207,78', DAWN = '243,197,143', EMBER = '229,72,47', SKY = '156,198,224';
  const BASES = { A: GRASS, T: EMBER, C: SKY, G: DAWN }, PAIR = { A: 'T', T: 'A', C: 'G', G: 'C' };

  // Outlines traced from the game's own renders: [path, width, height, eye x, eye y].
  const BODIES = [
    ['M42.8 0L46.7 1.7L46.1 5.2L53 10.5L59.4 9.4L64.6 13.8L68.8 14.4L86.2 16L90 15L96.4 12.7L100 16.6L98.3 18.8L86.7 19.3L75.4 19.9L55 19.3L50.8 22.7L50.6 31.8L43.6 34L38.7 31.5L42.3 29L40.1 27.5L45 25.1L44.2 23.5L30.4 24L28.2 27.9L25.1 29L23.5 32.6L16 34.3L13 32L20.7 29L19.3 27.3L21.5 23.5L14.4 21L0 21L3.9 15.5L10.2 11.6L9.7 8L13 9L14.6 10.8L22.9 7.2L26.8 1.1L30.7 3.3L40.1 2.2Z', 100, 34, 10, 14.5],
    ['M4.2 0L8.9 3.4L20.2 6.4L26.3 2.3L34.6 4.2L29.5 5.6L31.4 9L28 9.8L33.5 12.1L38.6 7.9L40.8 11.3L46.5 5.7L47.8 9.1L50.1 11L56.3 7L56.7 10.2L64.8 13.6L76.4 20.2L86.4 24.2L100 28.6L72 30.4L65 31.8L60.1 36.7L63.9 43.5L63.3 49.7L65.2 53.9L57.1 56.9L49.9 54.1L52.7 51.4L60.7 50.5L59.7 47.8L49.9 46.7L53.3 44.2L57.7 43.7L53.3 39.3L52 32.7L38.6 30.8L37.4 37.6L33.8 44.6L30.1 53.7L20.2 56.1L16.3 54.1L19.5 51.4L28.5 49.3L22.9 46.9L29.5 44.4L31.2 35L27 26.5L21.4 21.2L4 18L2 12.8L6.6 12.4L0 7.2Z', 100, 57, 14, 8.2],
    ['M10.2 0L15.1 .4L23.9 8.4L37.9 18.9L48.4 17.2L65.3 16.8L81.4 20.7L87.7 23.5L100 25.6L82.5 29.1L77.5 31.6L76.5 38.2L70.2 48.8L75.4 56.8L77.9 66L75.1 72.3L67.4 68L74.4 64.6L72.3 59.3L66 55.1L57.5 44.6L61.1 34L49.8 33L48.8 39.6L55.1 50.9L53.7 57.5L48.4 64.9L45.6 76.5L41.4 80.7L35.1 77.9L36.1 73L47 68.8L50.5 52.3L48.4 46.7L42.1 54.7L44.6 41.4L40.4 34.4L29.8 27L18.9 14.7L6.7 11.6L0 5L1.1 1.8Z', 100, 81, 10.5, 4.4],
    ['M1.3 0L4.6 2.6L5.9 6L4.6 7.8L4.9 12.7L10.1 17.3L12.1 31.9L13 38.8L17.6 43L24.4 42.7L31.9 45.6L45.6 44.6L48.9 48L46.9 53.7L41 57L37.8 52.8L25.1 55.4L23.8 61.2L26.1 69L25 80L21.4 95L23.5 99.4L13 99L19.4 94L22 79L22.6 69L20.4 58L12.4 48.5L8.1 37L9.1 26.7L6.5 18.9L-4 16.6L3.3 13.7L2 7.2L0 3.9Z', 49, 100, 2.9, 2.9],
  ].map(b => ({ path: new Path2D(b[0]), w: b[1], h: b[2], ex: b[3], ey: b[4] }));

  const noise = (a, b, c = 0) => {
    let h = Math.imul(a | 0, 374761393) ^ Math.imul(b | 0, 668265263) ^ Math.imul(c + 11, 1274126177);
    h = Math.imul(h ^ (h >>> 13), 1103515245);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  const ink = (rgb, a) => `rgba(${rgb},${Math.max(0, Math.min(1, a)).toFixed(3)})`;
  const ease = p => 1 - (1 - p) ** 3;

  /* ---------- the drawings: each fills a box around 0,0; p is how awake it is, 0 to 1 ---------- */
  const eye = (c, it, p, look, blink) => {
    const w = it.size, open = ease(p) * blink, up = w * .74 * open, down = w * .52 * open;
    const lid = () => { c.beginPath(); c.moveTo(-w, 0); c.quadraticCurveTo(-w * .1, -up * 2, w, -w * .06); c.quadraticCurveTo(w * .1, down * 2, -w, 0); };
    if (open > .06) {
      c.save(); lid(); c.fillStyle = ink(BONE, .08 * p); c.fill(); c.clip();
      const x = look.x * w * .34, y = look.y * w * .2, r = w * .5;
      c.beginPath(); c.arc(x, y, r, 0, 7); c.fillStyle = ink(it.tint, .3 * p); c.fill();
      c.strokeStyle = ink(it.tint, .9 * p); c.stroke();
      c.beginPath();
      if (it.r > .4) c.ellipse(x, y, w * .1, r * .84, 0, 0, 7); else c.arc(x, y, r * .44, 0, 7);
      c.fillStyle = ink(it.tint, p); c.fill();
      c.restore();
    }
    lid(); c.strokeStyle = ink(BONE, .8 * p); c.stroke();
    c.beginPath(); c.moveTo(-w * .7, -up - w * .2); c.quadraticCurveTo(0, -up * 1.35 - w * .34, w * .8, -up * .7 - w * .24);
    c.strokeStyle = ink(BONE, .3 * p); c.stroke();
  };
  const claw = (c, it, p) => {
    const s = it.size;
    for (let i = -1; i <= 1; i++) {
      const out = ease(Math.min(1, Math.max(0, p * 1.5 - (i + 1) * .22)));
      c.save(); c.translate(i * s * .62, Math.abs(i) * s * .16); c.rotate(i * -.2); c.scale(1, .25 + .75 * out);
      c.beginPath(); c.moveTo(-s * .2, -s * .55); c.bezierCurveTo(-s * .3, s * .3, -s * .1, s * .7, s * .26, s * 1.05);
      c.bezierCurveTo(s * .16, s * .5, s * .3, s * .1, s * .2, -s * .55); c.quadraticCurveTo(0, -s * .78, -s * .2, -s * .55);
      c.fillStyle = ink(BONE, .12 * p); c.fill(); c.strokeStyle = ink(BONE, .8 * p); c.stroke(); c.restore();
    }
  };
  const jaw = (c, it, p) => {
    const s = it.size, gape = .06 + ease(p) * .34;
    for (const side of [-1, 1]) {
      c.save(); c.translate(-s, 0); c.rotate(side * gape); c.beginPath(); c.moveTo(0, 0);
      c.quadraticCurveTo(s, side * s * .26, s * 1.95, side * s * .06); c.strokeStyle = ink(EMBER, .75 * p); c.stroke();
      c.beginPath();
      for (let i = 0; i < 6; i++) {
        const x = s * (.62 + i * .23), y = side * s * .125, tall = s * (i === 4 ? .4 : .21) * (side < 0 ? 1 : .85);
        c.moveTo(x - s * .09, y); c.lineTo(x + s * .02, y - side * tall); c.lineTo(x + s * .1, y);
      }
      c.fillStyle = ink(BONE, .16 * p); c.fill(); c.strokeStyle = ink(BONE, .8 * p); c.stroke(); c.restore();
    }
  };
  const spine = (c, it, p) => {
    const s = it.size, n = 9;
    for (let i = 0; i < n; i++) {
      const on = ease(Math.min(1, Math.max(0, p * 2 - i / n))), k = i / (n - 1) * 2 - 1;
      const x = k * s * 1.6, y = -Math.cos(k * 1.5) * s * .5 + s * .3, big = s * (.13 + .1 * Math.cos(k * 1.4));
      c.save(); c.translate(x, y); c.rotate(k * .62);
      c.beginPath(); c.roundRect(-s * .12, -big / 2, s * .24, big, 2); c.fillStyle = ink(BONE, .14 * on * p); c.fill();
      c.moveTo(-s * .06, -big / 2); c.lineTo(s * .07, -big / 2 - s * .62 * on * Math.cos(k * 1.2)); c.lineTo(s * .09, -big / 2);
      c.strokeStyle = ink(i % 3 ? BONE : DAWN, .8 * on * p); c.stroke(); c.restore();
    }
  };
  const helix = (c, it, p, look, blink, spin) => {
    const s = it.size, n = 13;
    c.rotate(it.r * 1.2 - .6);
    for (let i = 0; i < n; i++) pairAt(c, (i - (n - 1) / 2) * s * .28, i, s * .5, i * .55 + spin, p * Math.min(1, (n / 2 - Math.abs(i - (n - 1) / 2)) / 2.4), s * .28, .55, i < n - 1);
  };
  const body = (c, it, p, look, blink) => {
    const b = it.body, k = it.size / Math.max(b.w, b.h), turn = it.r > .5 ? -1 : 1;
    c.scale(k * turn, k); c.translate(-b.w / 2, -b.h / 2 + (1 - ease(p)) * 7); c.lineWidth = 1.3 / k;
    c.fillStyle = ink(it.tint, .13 * p); c.fill(b.path); c.strokeStyle = ink(it.tint, .72 * p); c.stroke(b.path);
    c.beginPath(); c.ellipse(b.ex, b.ey, 1.7 / k, 1.7 / k * blink, 0, 0, 7); c.fillStyle = ink(BONE, p); c.fill();
  };
  // One base pair, drawn across a strand that runs along x.
  const pairAt = (c, along, i, amp, phase, a, gap, twist, more, letters) => {
    const s = Math.sin(phase), z = Math.cos(phase), base = 'ATCG'[Math.floor(noise(i, 7) * 4)];
    c.beginPath(); c.moveTo(along, s * amp); c.lineTo(along, 0); c.strokeStyle = ink(BASES[base], .7 * a); c.stroke();
    c.beginPath(); c.moveTo(along, 0); c.lineTo(along, -s * amp); c.strokeStyle = ink(BASES[PAIR[base]], .7 * a); c.stroke();
    if (more) for (const side of [1, -1]) {
      c.beginPath(); c.moveTo(along, side * s * amp);
      for (let j = 1; j <= 3; j++) c.lineTo(along + gap * j / 3, side * Math.sin(phase + twist * j / 3) * amp);
      c.strokeStyle = ink(BONE, a * (.55 + .35 * side * z)); c.stroke();
    }
    if (letters) for (const side of [1, -1]) {
      c.save(); c.translate(along, side * (amp + 11)); c.rotate(-Math.PI / 2);
      c.fillStyle = ink(BASES[side > 0 ? base : PAIR[base]], a * letters); c.fillText(side > 0 ? base : PAIR[base], 0, 0); c.restore();
    }
  };

  const KINDS = [
    { draw: eye, to: .3, size: r => 11 + r * 8, w: 1.1, h: 1.6 },
    { draw: claw, to: .41, size: r => 13 + r * 5, w: 1.1, h: 1.2 },
    { draw: jaw, to: .51, size: r => 17 + r * 7, w: 1.1, h: .9 },
    { draw: spine, to: .61, size: r => 17 + r * 6, w: 1.8, h: .9 },
    { draw: helix, to: .71, size: r => 17 + r * 5, w: 1.9, h: 1.5 },
    { draw: body, to: 1, size: r => 58 + r * 16, w: .54, h: .54 },
  ];
  const being = (col, row, salt = 0) => {
    const pick = noise(col, row, 3 + salt), r = noise(col, row, 5 + salt), kind = KINDS.find(k => pick < k.to), size = kind.size(r);
    return {
      kind, r, size, hw: size * kind.w, hh: size * kind.h, show: 0, seed: noise(col, row, 9) * 5000,
      tint: [GRASS, DAWN, EMBER, SKY][Math.floor(noise(col, row, 13) * 4)],
      body: BODIES[Math.floor(noise(col, row, 17) * BODIES.length)],
    };
  };
  const paint = (c, it, p, look, blink, spin) => { c.save(); c.lineWidth = 1.3; c.lineJoin = c.lineCap = 'round'; it.kind.draw(c, it, p, look, blink, spin); c.restore(); };

  /* ---------- where nothing may grow, in page coordinates; measured only when the layout changes ---------- */
  const SOLID = 'img,video,button,pre,kbd,figure,li,.kicker,.btn,.arc-scroll,.ledger,.types,.ask,.two,.score,.traits,.bar';
  let blocks = [], stale = true;
  const measure = () => {
    stale = false; blocks = [];
    const sy = scrollY;
    // What has not been revealed yet still sits 18px below its place.
    const keep = (r, el) => { if (r.width > 1 && r.height > 1) blocks.push([r.left - CLEAR, r.top + sy - CLEAR - (el.closest('.reveal:not(.in)') ? 18 : 0), r.right + CLEAR, r.bottom + sy + CLEAR]); };
    document.querySelectorAll(SOLID).forEach(el => keep(el.getBoundingClientRect(), el));
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), range = document.createRange();
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!node.data.trim() || node.parentElement.closest('script,style,.arc-scroll,.types')) continue;
      range.selectNodeContents(node);
      for (const r of range.getClientRects()) keep(r, node.parentElement);
    }
  };
  const blocked = (x, y, hw, hh) => blocks.some(b => x + hw > b[0] && x - hw < b[2] && y + hh > b[1] && y - hh < b[3]);

  const margins = () => {
    const box = document.querySelector('main .wrap'), r = box.getBoundingClientRect(), pad = parseFloat(getComputedStyle(box).paddingLeft);
    const left = r.left + pad, wide = document.documentElement.clientWidth;
    return { wide, left, amp: Math.min(20, left * .16), strands: left >= 64 ? [left * .27, wide - left * .27] : [] };
  };

  const still = matchMedia('(prefers-reduced-motion: reduce)'), mouse = matchMedia('(hover: hover) and (pointer: fine)');
  let stop = null;

  /* ---------- alive: one canvas, one loop, only while something is awake ---------- */
  const alive = () => {
    const canvas = document.createElement('canvas'), c = canvas.getContext('2d');
    canvas.className = 'life'; canvas.setAttribute('aria-hidden', 'true'); document.body.prepend(canvas);
    const off = new AbortController(), on = { signal: off.signal, passive: true };
    const beings = new Map(), barren = new Set(), rungs = [new Map(), new Map()];
    let m, ratio, high, scroll = scrollY, pointer = null, frame = 0, before = 0, moved = 0, spin = 0;

    const size = () => {
      m = margins(); high = innerHeight; ratio = Math.min(devicePixelRatio || 1, 2);
      canvas.width = Math.round(m.wide * ratio); canvas.height = Math.round(high * ratio);
      forget();
    };
    const forget = () => { stale = true; barren.clear(); beings.clear(); rungs.forEach(r => r.clear()); wake(); };

    // The first of a few candidates that fits this tile without touching anything.
    const settle = (col, row) => {
      for (let n = 0; n < 4; n++) {
        const it = being(col, row, n * 30);
        it.x = (col + .3 + noise(col, row, 21 + n) * .4) * GRID_X; it.y = (row + .3 + noise(col, row, 31 + n) * .4) * GRID_Y;
        if (it.x - it.hw > 4 && it.x + it.hw < m.wide - 4 && !blocked(it.x, it.y, it.hw, it.hh) &&
            !m.strands.some(x => Math.abs(it.x - x) < it.hw + m.amp + 18)) return it;
      }
      return null;
    };
    const rouse = () => {
      const px = pointer.x, py = pointer.y + scroll;
      for (let row = Math.floor((py - REACH) / GRID_Y); row <= (py + REACH) / GRID_Y; row++)
        for (let col = Math.floor((px - REACH) / GRID_X); col <= (px + REACH) / GRID_X; col++) {
          const key = row * 512 + col;
          if (row < 0 || col < 0 || beings.has(key) || barren.has(key) || beings.size >= MOST) continue;
          const it = noise(col, row, 1) < .9 && settle(col, row);
          if (!it) { barren.add(key); continue; }
          const crowd = [...beings.values()].some(o => Math.abs(o.x - it.x) < o.hw + it.hw + 8 && Math.abs(o.y - it.y) < o.hh + it.hh + 8);
          if (!crowd && Math.hypot(it.x - px, it.y - py) < REACH) beings.set(key, it);
        }
      m.strands.forEach((x, k) => {
        const near = 1 - Math.abs(px - x) / 300;
        if (near <= 0) return;
        for (let i = Math.floor((py - REACH) / RUNG); i <= (py + REACH) / RUNG; i++) {
          if (i < 0) continue;
          let rung = rungs[k].get(i);
          if (!rung) rungs[k].set(i, rung = { show: 0, free: !blocked(x, i * RUNG + RUNG / 2, m.amp + 14, RUNG / 2) });
          rung.goal = Math.min(1, near * 1.5) * Math.max(0, 1 - Math.abs(i * RUNG - py) / REACH) ** .8;
        }
      });
    };

    const step = now => {
      const dt = Math.min(50, now - before); before = now; spin += dt * .0011;
      if (stale) { measure(); barren.clear(); }
      for (const set of rungs) for (const r of set.values()) r.goal = 0;
      if (pointer) rouse();
      const rise = 1 - Math.exp(-dt / IN_MS), fall = 1 - Math.exp(-dt / OUT_MS);
      c.setTransform(ratio, 0, 0, ratio, 0, 0); c.clearRect(0, 0, m.wide, high);
      c.lineJoin = c.lineCap = 'round';

      rungs.forEach((set, k) => {
        c.save(); c.translate(m.strands[k] || 0, -scroll); c.rotate(Math.PI / 2); c.lineWidth = 1.3;
        c.font = "500 10px 'IBM Plex Mono',monospace"; c.textAlign = 'center'; c.textBaseline = 'middle';
        for (const [i, r] of set) {
          r.show += (r.goal - r.show) * (r.goal > r.show ? rise : fall);
          if (r.show < .02 && !r.goal) { set.delete(i); continue; }
          if (r.free) pairAt(c, i * RUNG, i, m.amp, i * .42 + spin, r.show, RUNG, .42, true, Math.max(0, r.show - .45) * 1.5);
        }
        c.restore();
      });

      for (const [key, it] of beings) {
        const dx = pointer ? pointer.x - it.x : 0, dy = pointer ? pointer.y + scroll - it.y : 0, d = Math.hypot(dx, dy);
        const goal = pointer && d < REACH ? Math.min(1, (1 - d / REACH) * 2.2) : 0;
        it.show += (goal - it.show) * (goal > it.show ? rise : fall);
        if (it.show < .02 && !goal) { beings.delete(key); continue; }
        if (pointer) { const g = Math.min(1, d / 60) / (d || 1); it.look = { x: dx * g, y: dy * g }; }
        const beat = (now + it.seed) % 3900, blink = beat < 190 ? Math.abs(beat / 95 - 1) : 1;
        c.save(); c.translate(it.x, it.y - scroll); paint(c, it, it.show, it.look || { x: 0, y: 0 }, blink, spin); c.restore();
      }
      const awake = beings.size || rungs.some(r => r.size);
      frame = awake && !document.hidden && (!pointer || now - moved < REST_MS) ? requestAnimationFrame(step) : 0;
    };
    const wake = () => { if (frame || document.hidden) return; before = performance.now(); frame = requestAnimationFrame(step); };
    const leave = () => { pointer = null; wake(); };

    document.addEventListener('pointermove', e => {
      if (e.pointerType === 'touch') return;
      pointer = { x: e.clientX, y: e.clientY }; moved = performance.now(); wake();
    }, on);
    document.documentElement.addEventListener('pointerleave', leave, on);
    addEventListener('blur', leave, on);
    addEventListener('scroll', () => { scroll = scrollY; moved = performance.now(); if (pointer || beings.size) wake(); }, on);
    addEventListener('resize', size, on);
    document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(frame); frame = 0; } else wake(); }, on);
    document.addEventListener('transitionend', e => { if (e.target.classList?.contains('reveal')) stale = true; }, on);
    const watch = new ResizeObserver(() => { forget(); }); watch.observe(document.body);
    size();
    return () => { off.abort(); watch.disconnect(); cancelAnimationFrame(frame); canvas.remove(); };
  };

  /* ---------- printed: the same drawings, few and fixed, for touch and for reduced motion ---------- */
  const printed = () => {
    const layer = document.createElement('div'); layer.className = 'life-print'; layer.setAttribute('aria-hidden', 'true'); document.body.prepend(layer);
    let width = 0, timer = 0;
    const seen = still.matches ? null : new IntersectionObserver(list => list.forEach(e => e.target.classList.toggle('in', e.isIntersecting)), { rootMargin: '-12% 0px' });
    const lay = () => {
      measure(); seen?.disconnect(); layer.textContent = ''; width = document.documentElement.clientWidth;
      const tall = document.documentElement.scrollHeight, ratio = Math.min(devicePixelRatio || 1, 2), put = [];
      layer.style.height = `${tall}px`;
      const away = width < 700 ? 230 : 300;
      for (let row = 0; row < tall / 26 && put.length < 70; row++) for (let n = 0; n < 9; n++) {
        const it = being(row, n, 40), x = it.hw + 10 + noise(row, n, 51) * (width - 2 * it.hw - 20), y = row * 26;
        if (y < 60 || y + it.hh > tall - 8 || put.some(q => Math.hypot(q[0] - x, q[1] - y) < away) || blocked(x, y, it.hw, it.hh)) continue;
        put.push([x, y]);
        const w = Math.ceil(it.hw * 2 + 12), h = Math.ceil(it.hh * 2 + 12), el = document.createElement('canvas'), c = el.getContext('2d');
        el.width = w * ratio; el.height = h * ratio; el.style.cssText = `left:${x - w / 2}px;top:${y - h / 2}px;width:${w}px;height:${h}px`;
        c.setTransform(ratio, 0, 0, ratio, w / 2 * ratio, h / 2 * ratio);
        paint(c, it, 1, { x: noise(row, n, 61) * 1.4 - .7, y: .2 }, 1, 0);
        if (seen) seen.observe(el); else el.className = 'in';
        layer.append(el);
        break;
      }
    };
    const later = () => { clearTimeout(timer); timer = setTimeout(lay, 250); };
    let tall = 0;
    const watch = new ResizeObserver(() => { const h = document.body.offsetHeight; if (h !== tall || document.documentElement.clientWidth !== width) { tall = h; later(); } });
    watch.observe(document.body);
    return () => { watch.disconnect(); seen?.disconnect(); clearTimeout(timer); layer.remove(); };
  };

  const start = () => { stop?.(); stop = still.matches || !mouse.matches ? printed() : alive(); };
  still.addEventListener('change', start); mouse.addEventListener('change', start);
  start();
})();
