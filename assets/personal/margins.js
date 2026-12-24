'use strict';
/* The page margins are written in digits: pi in hexadecimal on the left, e in binary on the right.
   They stay invisible until the pointer passes; warm cells flicker through symbols and settle on
   their real digit. Past the edge of the content they turn pale and seep into the gaps around
   the words and pictures instead of stopping at a wall. Digits ahead of the pointer light up where a small forecast,
   learnt from this visit's own mouse movements, expects it to go. Nothing leaves the page. Mouse only, and off when the visitor asks for reduced motion. */
(() => {
  const DIGITS = 4096;              // hex digits of each constant before the text repeats
  const CELL_W = 11, CELL_H = 17;
  const REACH = 92, HEAT_REACH = 34; // px around the pointer
  const REVEAL_MS = 650, HEAT_MS = 480, AHEAD_MS = 170;
  const SEEP = 260;                 // how far they run in among the text
  const CLEAR = 5;                  // clear space around words and pictures
  const MIN_WIDTH = 30;
  const SYMBOLS = '∑∫∂√∞∇πλφ∈∀∃≈≠⊂∏';
  const LIGHT = { cool: '19,34,74', hot: '47,85,212', pale: '96,132,232', boost: 1.1 };
  const DARK = { cool: '180,189,219', hot: '143,176,255', pale: '143,176,255', boost: 1.6 };

  const still = matchMedia('(prefers-reduced-motion: reduce)');
  if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;

  // Machin: pi = 16 atan(1/5) - 4 atan(1/239), in fixed point with a few guard digits.
  const piHex = () => {
    const one = 1n << BigInt(4 * (DIGITS + 8));
    const atanInverse = x => {
      const square = x * x;
      let power = one / x, sum = power, n = 1n, sign = -1n;
      while (power) { power /= square; n += 2n; sum += sign * (power / n); sign = -sign; }
      return sum;
    };
    return (16n * atanInverse(5n) - 4n * atanInverse(239n)).toString(16).slice(0, DIGITS).toUpperCase();
  };
  const eBinary = () => {
    const one = 1n << BigInt(4 * DIGITS + 32);
    let term = one, sum = one, n = 1n;
    while (term) { term /= n; sum += term; n += 1n; }
    return sum.toString(2).slice(0, 4 * DIGITS);
  };

  /* Forecast: Nadaraya-Watson regression with a Gaussian kernel.
     A state is the current speed plus the previous velocity seen from the current heading (so it
     holds acceleration and turn). Every state is stored with where the pointer really was 80 to
     400 ms later. A prediction averages those outcomes, weighted by how similar their states are
     to the present one; their spread is the uncertainty. A gliding stop acts as the prior. */
  const makeForecast = () => {
    const HORIZONS = [80, 160, 240, 320, 400];
    const LAG = 48, SPACING = 14, MEMORY = 600, BANDWIDTH = .3, PRIOR = 1.5, GLIDE = 170;
    const trail = [], memory = [];
    let pending = [], slot = 0;

    const at = t => {
      for (let i = trail.length - 1; i > 0; i--) {
        const a = trail[i - 1], b = trail[i];
        if (t < a.t) continue;
        // Mice send nothing while still: across a long gap the pointer was resting at `a`.
        const k = b.t - a.t > 60 ? (t >= b.t ? 1 : 0) : Math.min(1, (t - a.t) / (b.t - a.t));
        return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k };
      }
      return trail[0];
    };

    const add = (t, x, y) => {
      const end = trail.at(-1);
      if (end && t - end.t < SPACING) return null;
      trail.push({ t, x, y });
      while (trail.length > 2 && trail[1].t < t - 700) trail.shift();

      pending = pending.filter(item => {
        while (item.next.length < HORIZONS.length && item.t + HORIZONS[item.next.length] <= t) {
          const p = at(item.t + HORIZONS[item.next.length]);
          const dx = (p.x - item.x) / item.speed, dy = (p.y - item.y) / item.speed;
          item.next.push([dx * item.ux + dy * item.uy, dy * item.ux - dx * item.uy]);
        }
        if (item.next.length < HORIZONS.length) return true;
        memory[slot++ % MEMORY] = item;
        return false;
      });

      const a = at(t - LAG), b = at(t - 2 * LAG);
      const vx = (x - a.x) / LAG, vy = (y - a.y) / LAG, speed = Math.hypot(vx, vy);
      if (speed < .06) return null;
      const ux = vx / speed, uy = vy / speed;
      const px = (a.x - b.x) / LAG / speed, py = (a.y - b.y) / LAG / speed;
      const state = [Math.log(speed) * .5, Math.min(3, px * ux + py * uy), py * ux - px * uy];
      const item = { t, x, y, speed, ux, uy, state, next: [] };
      pending.push(item);

      const weights = memory.map(m => {
        let d = 0;
        for (let i = 0; i < 3; i++) d += (m.state[i] - state[i]) ** 2;
        return Math.exp(-d / (2 * BANDWIDTH ** 2));
      });
      return HORIZONS.map((h, k) => {
        const glide = GLIDE * (1 - Math.exp(-h / GLIDE));
        let total = PRIOR, along = PRIOR * glide, across = 0;
        memory.forEach((m, i) => {
          total += weights[i]; along += weights[i] * m.next[k][0]; across += weights[i] * m.next[k][1];
        });
        along /= total; across /= total;
        let spread = PRIOR * ((glide - along) ** 2 + across ** 2 + (.35 * glide) ** 2);
        memory.forEach((m, i) => {
          spread += weights[i] * ((m.next[k][0] - along) ** 2 + (m.next[k][1] - across) ** 2);
        });
        return {
          x: x + speed * (along * ux - across * uy),
          y: y + speed * (along * uy + across * ux),
          sigma: speed * Math.sqrt(spread / total / 2),
        };
      });
    };
    return { add, memory };
  };
  // end of forecast

  const box = document.querySelector('[data-margin-box]') || document.querySelector('main > section, .wrap') || document.querySelector('main');
  if (!box) return;
  const sides = [0, 1].map(() => {
    const canvas = document.createElement('canvas');
    canvas.setAttribute('aria-hidden', 'true');
    canvas.style.cssText = 'position:fixed;top:0;z-index:5;pointer-events:none;display:none';
    document.body.append(canvas);
    return { canvas, ctx: canvas.getContext('2d'), x: 0, width: 0, cols: 0, cells: new Map() };
  });

  const forecast = makeForecast();
  let seep = 0, blocks = [], blocksAt = -1e9, blocksScroll = -1;
  let texts = null, height = 0, ratio = 1, pointer = null, last = null, frame = 0, before = 0;

  const measure = () => {
    const rect = box.getBoundingClientRect(), style = getComputedStyle(box);
    const pageWidth = document.documentElement.clientWidth;
    const left = rect.left + parseFloat(style.paddingLeft);
    const right = rect.right - parseFloat(style.paddingRight);
    height = innerHeight;
    ratio = Math.min(devicePixelRatio || 1, 2);
    seep = Math.min(SEEP, (right - left) / 3);
    const start = Math.floor((right - seep) / CELL_W) * CELL_W;
    [[0, left + seep, left], [start, pageWidth - start, pageWidth - right]].forEach(([x, width, margin], i) => {
      const side = sides[i];
      const shown = margin >= MIN_WIDTH;
      side.edge = i ? right - x : left;
      side.x = x;
      side.width = shown ? width : 0;
      side.cols = Math.floor(side.width / CELL_W);
      side.cells.clear();
      side.canvas.style.display = shown ? 'block' : 'none';
      side.canvas.style.left = `${x}px`;
      side.canvas.style.width = `${side.width}px`;
      side.canvas.style.height = `${height}px`;
      side.canvas.width = Math.round(side.width * ratio);
      side.canvas.height = Math.round(height * ratio);
    });
  };

  // 1 in the margin, easing to 0 once a point is `seep` px inside the content.
  const strength = (side, x) => {
    const inside = side === sides[0] ? x - side.edge : side.edge - x;
    if (inside <= 0) return 1;
    return Math.max(0, 1 - inside / seep) ** 1.6;
  };

  // Everything the digits must flow around, in viewport coordinates.
  const findBlocks = now => {
    if (scrollY === blocksScroll && now - blocksAt < 400) return;
    blocksAt = now;
    blocksScroll = scrollY;
    blocks = [];
    const keep = rect => {
      if (rect.width < 1 || rect.bottom < 0 || rect.top > height) return;
      if (sides.some(s => s.width && rect.right > s.x && rect.left < s.x + s.width)) blocks.push(rect);
    };
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (!node.data.trim()) continue;
      const box = node.parentElement.getBoundingClientRect();
      if (box.bottom < 0 || box.top > height) continue;
      range.selectNodeContents(node);
      for (const rect of range.getClientRects()) keep(rect);
    }
    document.querySelectorAll('img, video, svg, button, input, pre, iframe, a[style*="background"], .reel, .live-stage, .orb-panel').forEach(el => keep(el.getBoundingClientRect()));
  };
  const blocked = (x, y) => blocks.some(b =>
    x + CELL_W / 2 > b.left - CLEAR && x - CELL_W / 2 < b.right + CLEAR &&
    y + 6 > b.top && y - 6 < b.bottom);

  const touch = (side, x, y, heat) => {
    const power = strength(side, x);
    const c0 = Math.max(0, Math.floor((x - REACH) / CELL_W));
    const c1 = Math.min(side.cols - 1, Math.floor((x + REACH) / CELL_W));
    const r0 = Math.max(0, Math.floor((y - REACH) / CELL_H));
    const r1 = Math.floor((y + REACH) / CELL_H);
    for (let row = r0; row <= r1; row++) for (let col = c0; col <= c1; col++) {
      const d = Math.hypot((col + .5) * CELL_W - x, (row + .5) * CELL_H - y);
      if (d > REACH) continue;
      const key = row * 1024 + col;
      let cell = side.cells.get(key);
      if (!cell) side.cells.set(key, cell = { row, col, show: 0, heat: 0, ahead: 0, seed: Math.random() });
      cell.show = Math.max(cell.show, power * (1 - d / REACH) ** 1.4);
      if (heat && d < HEAT_REACH) cell.heat = Math.min(1, cell.heat + power * heat * (1 - d / HEAT_REACH));
    }
  };

  // Light the cells ahead by predicted density: tight when sure, wide and faint when not.
  const anticipate = steps => {
    steps.forEach((step, k) => {
      const sigma = Math.min(90, Math.max(13, step.sigma));
      const peak = .85 * (1 - k * .11) * Math.min(1, 34 / sigma);
      const reach = sigma * 2.2;
      for (const side of sides) {
        if (!side.width) continue;
        const x = step.x - side.x, y = step.y + scrollY;
        const c0 = Math.max(0, Math.floor((x - reach) / CELL_W)), c1 = Math.min(side.cols - 1, Math.floor((x + reach) / CELL_W));
        const r0 = Math.max(0, Math.floor((y - reach) / CELL_H)), r1 = Math.floor((y + reach) / CELL_H);
        for (let row = r0; row <= r1; row++) for (let col = c0; col <= c1; col++) {
          const dx = (col + .5) * CELL_W - x, dy = (row + .5) * CELL_H - y;
          const p = peak * Math.exp(-(dx * dx + dy * dy) / (2 * sigma * sigma));
          if (p < .05) continue;
          const key = row * 1024 + col;
          let cell = side.cells.get(key);
          if (!cell) side.cells.set(key, cell = { row, col, show: 0, heat: 0, ahead: 0, seed: Math.random() });
          cell.ahead = Math.max(cell.ahead, p);
        }
      }
    });
  };

  const draw = now => {
    const dark = [...document.querySelectorAll('[data-dark]')].map(el => el.getBoundingClientRect());
    findBlocks(now);
    sides.forEach((side, i) => {
      const { ctx, cells, cols } = side;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.clearRect(0, 0, side.width, height);
      ctx.font = "500 12px 'IBM Plex Mono', monospace";
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      for (const { row, col, show, heat, ahead, seed } of cells.values()) {
        const y = (row + .5) * CELL_H - scrollY;
        if (y < -CELL_H || y > height + CELL_H) continue;
        const x = (col + .5) * CELL_W, force = strength(side, x);
        if (force < 1 && blocked(side.x + x, y)) continue;
        const tone = dark.some(r => y > r.top && y < r.bottom) ? DARK : LIGHT;
        const hot = heat > .12, next = ahead > .06 && ahead > show * .5;
        const text = texts[i];
        const glyph = heat > .45
          ? SYMBOLS[Math.floor(seed * 97 + now / 90) % SYMBOLS.length]
          : text[(row * cols + col) % text.length];
        ctx.fillStyle = `rgba(${force < 1 || (next && !hot) ? tone.pale : hot ? tone.hot : tone.cool},${force * Math.min(1, show * (.3 + seed * .4) * tone.boost + heat * .8 + ahead * (.45 + seed * .4))})`;
        ctx.fillText(glyph, x, y);
      }
    });
  };

  const step = now => {
    const elapsed = Math.min(64, now - before);
    before = now;
    const showDecay = Math.exp(-elapsed / REVEAL_MS), heatDecay = Math.exp(-elapsed / HEAT_MS), aheadDecay = Math.exp(-elapsed / AHEAD_MS);
    let busy = false;
    for (const side of sides) for (const [key, cell] of side.cells) {
      cell.show *= showDecay;
      cell.heat *= heatDecay;
      cell.ahead *= aheadDecay;
      if (cell.show < .03 && cell.heat < .03 && cell.ahead < .03) side.cells.delete(key);
    }
    if (pointer) touch(pointer.side, pointer.x, pointer.y + scrollY, 0);
    draw(now);
    // At rest under the pointer nothing changes, so stop until the next move or scroll.
    for (const side of sides) for (const cell of side.cells.values()) {
      if (cell.heat > .03 || cell.ahead > .03 || !pointer) { busy = true; break; }
    }
    frame = busy || now - lastMove < 1500 ? requestAnimationFrame(step) : 0;
  };
  let lastMove = 0;
  const wake = () => {
    if (frame || !texts) return;
    before = performance.now();
    frame = requestAnimationFrame(step);
  };
  const leave = () => { pointer = last = null; wake(); };

  document.addEventListener('pointermove', event => {
    if (event.pointerType === 'touch' || still.matches) return;
    const steps = forecast.add(event.timeStamp, event.clientX, event.clientY);
    if (steps) { anticipate(steps); if (texts && sides.some(s => s.cells.size)) wake(); }
    const side = sides.find(s => s.width && event.clientX >= s.x && event.clientX < s.x + s.width);
    if (!side) { if (pointer) leave(); return; }
    texts ||= [piHex(), eBinary()];
    const x = event.clientX - side.x, y = event.clientY + scrollY;
    const from = last && last.side === side ? last : { x, y };
    const hops = Math.min(40, Math.max(1, Math.ceil(Math.hypot(x - from.x, y - from.y) / 12)));
    for (let i = 1; i <= hops; i++) {
      touch(side, from.x + (x - from.x) * i / hops, from.y + (y - from.y) * i / hops, .3);
    }
    pointer = { side, x, y: event.clientY };
    last = { side, x, y };
    lastMove = performance.now();
    wake();
  }, { passive: true });
  document.documentElement.addEventListener('pointerleave', leave);
  addEventListener('blur', leave);
  addEventListener('scroll', () => { lastMove = performance.now(); if (sides.some(s => s.cells.size)) wake(); }, { passive: true });
  addEventListener('resize', measure);
  new ResizeObserver(measure).observe(box);
  measure();
  // Work the digits out while the page is idle, so the first pass of the mouse is instant.
  (window.requestIdleCallback || (f => setTimeout(f, 600)))(() => { texts ||= [piHex(), eBinary()]; });
})();
