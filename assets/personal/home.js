'use strict';
/* Home page: the drifting rows' stop button and the "running now" band.
   Every state in the band is measured here, from the visitor's browser; nothing is assumed to be up. */
(() => {
  const reel = document.querySelector('.reel');
  const stop = reel?.querySelector('.reel-stop');
  stop?.addEventListener('click', () => {
    const paused = reel.classList.toggle('paused');
    stop.setAttribute('aria-label', paused ? 'Start the moving pictures' : 'Stop the moving pictures');
  });

  /* Clips load and play only while they are on screen. The stop button is for the drifting rows. */
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const clips = [...document.querySelectorAll('video[data-src]')];
  const seen = new IntersectionObserver(entries => entries.forEach(({ target, isIntersecting }) => {
    if (!isIntersecting || calm.matches || target.closest('.reel.paused')) return target.pause();
    if (!target.src) target.src = target.dataset.src;
    target.play().catch(() => {});
  }));
  clips.forEach(clip => seen.observe(clip));
  stop?.addEventListener('click', () => clips.forEach(clip => { seen.unobserve(clip); seen.observe(clip); }));

  // The mus chart: worst model first, the simple rule last. A logo lands, its score rolls up, the bar follows.
  // Without this script, or with reduced motion, the finished chart is what you see.
  const bars = document.querySelector('.ordago ol');
  const race = async () => {
    const wait = ms => new Promise(done => setTimeout(done, ms));
    const roll = (el, text) => {
      const start = performance.now(), end = Number(text);
      const step = now => {
        const t = Math.min(1, (now - start) / 480);
        el.textContent = t < 1 ? (end * (1 - (1 - t) ** 3)).toFixed(1) : text;
        if (t < 1) requestAnimationFrame(step);
      };
      el.textContent = '0.0';
      requestAnimationFrame(step);
    };
    const rows = [...bars.children].reverse();
    for (const [i, row] of rows.entries()) {
      const left = rows.length - i; // the closer to the top, the longer the pause before the score
      row.classList.add('logo');
      await wait(left === 1 ? 900 : left <= 4 ? 420 : 130);
      row.classList.add('score');
      const score = row.querySelector('b');
      roll(score, score.textContent);
      await wait(left <= 4 ? 260 : 60);
    }
    await wait(900);
    bars.classList.remove('wait');
  };
  if (bars && !calm.matches) {
    bars.classList.add('wait');
    new IntersectionObserver((entries, observer) => {
      if (!entries.some(e => e.isIntersecting)) return;
      observer.disconnect();
      race();
    }, { threshold: .65 }).observe(bars);
  }

  const band = document.querySelector('.live');
  if (!band) return;
  const make = (tag, className, text) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text) el.textContent = text;
    return el;
  };

  /* ---- A hand of mus ---- */
  const table = band.querySelector('.table');
  const SUITS = ['coins', 'cups', 'swords', 'clubs'], RANKS = [1, 2, 3, 4, 5, 6, 7, 10, 11, 12];
  // At this table the three counts as a king; the two counts one point.
  const describe = ranks => {
    const points = ranks.reduce((sum, r) => sum + (r === 3 || r >= 10 ? 10 : r === 2 ? 1 : r), 0);
    const groups = {};
    ranks.forEach(r => { const v = r === 3 ? 12 : r; groups[v] = (groups[v] || 0) + 1; });
    const same = Object.values(groups).filter(n => n > 1);
    const pairs = same.includes(4) || same.length === 2 ? 'duples' : same.includes(3) ? 'medias' : same.length ? 'a pair' : 'no pairs';
    return `${points >= 31 ? `Juego, ${points}` : `No juego, ${points} points`}, ${pairs}`;
  };
  const deal = hand => {
    const holder = table.querySelector('.hand');
    holder.replaceChildren(...hand.map(([suit, rank], i) => {
      const card = make('div', 'flip'), inner = make('span');
      card.style.cssText = `--i:${i};--r:${(i - 1.5) * 7}deg;--y:${Math.abs(i - 1.5) * 9 - 6}px`;
      for (const name of [`${suit}_${String(rank).padStart(2, '0')}`, 'back']) {
        const img = make('img');
        img.src = `/mus/cards/card_${name}.svg`;
        img.alt = '';
        inner.append(img);
      }
      card.append(inner);
      return card;
    }));
    table.querySelector('.hand-says').textContent = describe(hand.map(c => c[1]));
  };
  const deck = SUITS.flatMap(s => RANKS.map(r => [s, r]));
  const draw = () => {
    const left = [...deck];
    return [0, 1, 2, 3].map(() => left.splice(Math.floor(Math.random() * left.length), 1)[0]).sort((a, b) => (b[1] === 3 ? 12 : b[1]) - (a[1] === 3 ? 12 : a[1]));
  };
  table.querySelector('.deal').addEventListener('click', () => deal(draw()));

  /* ---- Choosing a line plays its scene ---- */
  const items = [...band.querySelectorAll('.live-item')];
  const scenes = [...band.querySelectorAll('.live-stage > *')];
  const choose = item => {
    if (item.classList.contains('on')) return;
    items.forEach(i => i.classList.toggle('on', i === item));
    scenes.forEach(p => p.classList.toggle('on', p.dataset.for === item.dataset.show));
    if (item.dataset.show === 'mus') deal(draw());
  };
  items.forEach(item => {
    item.addEventListener('pointerenter', () => choose(item));
    item.addEventListener('focus', () => choose(item));
  });

  /* ---- Numbers ---- */
  const LOCAL = ['localhost', '127.0.0.1'].includes(location.hostname);
  const API = LOCAL ? '' : 'https://20rv2a9if4.execute-api.eu-west-1.amazonaws.com';
  const count = (el, to) => {
    if (calm.matches) { el.textContent = to; return; }
    const start = performance.now();
    const frame = now => {
      const k = Math.min(1, (now - start) / 700);
      el.textContent = Math.round(to * (1 - (1 - k) ** 3));
      if (k < 1) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  };
  const say = (name, value, unit, down) => {
    const el = band.querySelector(`[data-state="${name}"]`);
    el.classList.toggle('down', !!down);
    el.querySelector('i').textContent = unit;
    if (typeof value === 'number') count(el.querySelector('b'), value);
    else el.querySelector('b').textContent = value;
  };
  const ping = async (name, url, options) => {
    const start = performance.now();
    try {
      const response = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(8000), ...options });
      if (!response.ok && response.type !== 'opaque') throw new Error(response.status);
      say(name, Math.round(performance.now() - start), 'ms from you');
    } catch {
      say(name, 'down', 'right now', true);
    }
  };
  // Each bar is one scheduled check: how long the service took, or orange if it failed.
  const beats = (name, recent) => {
    const top = Math.max(...recent.filter(ms => ms !== null), 1);
    const slots = [...Array(20).fill(undefined), ...recent].slice(-20);
    band.querySelector(`[data-state="${name}"] .beats`).replaceChildren(...slots.map((ms, i) => {
      const bar = make('s', ms === undefined ? 'none' : ms === null ? 'miss' : '');
      if (ms === undefined) return bar;
      bar.style.cssText = `--h:${ms === null ? 1 : (ms / top).toFixed(2)};--i:${i}`;
      return bar;
    }));
  };
  // 99.99 written out, with only the proven nines lit. Screen readers get the sentence instead.
  const nines = (el, lit) => {
    const digits = [0, 1, 2, 3].map(i => {
      const d = make('span', i < lit ? 'nine lit' : 'nine', '9');
      d.style.setProperty('--i', i);
      return d;
    });
    const row = make('span');
    row.setAttribute('aria-hidden', 'true');
    row.append(digits[0], digits[1], make('span', lit > 2 ? 'nine lit' : 'nine', '.'), digits[2], digits[3]);
    el.replaceChildren(row, make('span', 'sr-only', `${lit} ${lit === 1 ? 'nine' : 'nines'} of uptime`));
  };
  const uptime = async () => {
    try {
      const data = await (await fetch(`${API}/status`)).json();
      if (!data.checks) return;
      band.querySelector('.nines').hidden = false;
      nines(band.querySelector('[data-nines]'), data.nines);
      if (data.services.site.median_ms) count(band.querySelector('[data-ms]'), data.services.site.median_ms);
      const since = new Date(data.since).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
      const all = data.checks.toLocaleString('en-GB');
      // The big 99.99 appears once two nines are proven; until then the same figure is said small.
      const small = band.querySelector('[data-up-small]'), proven = data.nines >= 2;
      band.querySelector('[data-nines-box]').hidden = !proven;
      small.hidden = proven;
      small.textContent = `${data.uptime}% up, ${all} checks since ${since}`;
      band.querySelector('[data-nines-note]').textContent = data.nines < 3
        ? `${data.uptime}% up so far (${all} checks since ${since}). Each 9 lights up once it is proven.`
        : `${data.uptime}% up, ${all} checks since ${since}`;
      for (const name of ['mus', 'agent']) {
        beats(name, data.services[name].recent_ms);
        if (data.services[name].nines) nines(band.querySelector(`[data-state="${name}"] [data-own-nines]`), data.services[name].nines);
      }
    } catch { /* no history, so no claim */ }
  };
  const ago = date => {
    const minutes = Math.max(1, Math.round((Date.now() - new Date(date)) / 60000));
    if (minutes < 60) return [minutes, 'min'];
    if (minutes < 1440) return [Math.round(minutes / 60), 'h'];
    return [Math.round(minutes / 1440), minutes < 2160 ? 'day' : 'days'];
  };
  const github = async path => {
    const response = await fetch(`https://api.github.com${path}`);
    if (!response.ok) throw new Error(response.status);
    return response.json();
  };
  const commits = async () => {
    const list = band.querySelector('.commits ol');
    try {
      const [repo] = await github('/users/alektebel/repos?sort=pushed&per_page=1');
      const [n, unit] = ago(repo.pushed_at);
      say('github', n, `${unit} since last push`);
      band.querySelector('.commits > p').textContent = repo.name;
      list.replaceChildren(...(await github(`/repos/${repo.full_name}/commits?per_page=5`)).map((c, i) => {
        const li = make('li');
        li.style.setProperty('--i', i);
        li.append(make('span', '', c.commit.message.split('\n')[0]), make('span', '', `${ago(c.commit.committer.date).join(' ')} ago`));
        return li;
      }));
    } catch {
      if (!list.children.length) list.append(make('li', '', 'GitHub is not answering right now.'));
      if (!band.querySelector('[data-state="github"] b').textContent) say('github', '', 'on GitHub');
    }
  };
  const exercises = async () => {
    try {
      const { tracks } = await (await fetch('/learn/catalog.json')).json();
      say('learn', tracks.reduce((n, track) => n + track.checks.length, 0), 'checks in your browser');
      band.querySelector('.bench > p').textContent = tracks[0].title;
      band.querySelector('.bench ol').replaceChildren(...tracks[0].checks.slice(0, 8).map((check, i) => {
        const li = make('li'), tick = make('span', 'tick');
        li.style.setProperty('--i', i);
        tick.innerHTML = '<svg viewBox="0 0 12 12"><path d="M2 6.500l2.800 2.800L10 3.500"/></svg>';
        li.append(tick, make('span', '', check.title), make('span', '', check.file));
        return li;
      }));
    } catch { say('learn', '', 'runs in your browser'); }
  };

  // Everything starts when the band comes into view, not on every page load.
  new IntersectionObserver((entries, observer) => {
    if (!entries.some(e => e.isIntersecting)) return;
    observer.disconnect();
    deal([['coins', 12], ['cups', 12], ['swords', 3], ['clubs', 1]]);
    // The table's server only accepts the real site's origin, so a local preview can see that it answers but not what.
    ping('mus', 'https://34.253.36.5.sslip.io/', LOCAL ? { mode: 'no-cors' } : {});
    ping('agent', `${API}/health`);
    uptime();
    commits();
    exercises();
  }, { threshold: .15 }).observe(band);
})();
