'use strict';
/* The floating sphere: Diego's agent, in a corner of the page.
   It guesses an opening line from what the browser already says (the link you came by,
   whether you were here before). The guess is made here and stays here: it is never sent anywhere.
   Suggested questions are answered from this file, at once; only typed questions reach the model. */
(() => {
  const API = ['localhost', '127.0.0.1'].includes(location.hostname) ? '' : 'https://20rv2a9if4.execute-api.eu-west-1.amazonaws.com';
  const CONTACT = document.querySelector('a[href^="mailto:"]')?.getAttribute('href').slice(7) || '';
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const es = document.documentElement.lang === 'es';   // it speaks the language of the page
  const t = (en, spanish) => (es ? spanish : en);
  const site = path => new URL(path, 'https://diegoatencia.dev').href;

  /* ---- What the visitor may want ---- */
  const WANTS = {
    hire: {
      ask: t("I'm hiring", 'Busco contratar'),
      say: t(
        `The short version: Diego owns, end to end, the data pipeline behind a large bank's loan-loss provisions, at PwC since 2023. Outside work it is agents, benchmarks and reinforcement learning.\n\nCV: ${site('/cv.html')}\nWrite to Diego: ${CONTACT}\n\nWhat is the role about? I can tell you which part of the work fits it.`,
        `En corto: Diego lleva de principio a fin los datos que hay detrás de las provisiones de un gran banco, en PwC desde 2023. Fuera del trabajo: agentes, benchmarks y aprendizaje por refuerzo.\n\nCV: ${site('/cv.html')}\nEscríbele: ${CONTACT}\n\n¿De qué va el puesto? Te digo qué parte de su trabajo encaja.`),
    },
    meet: {
      ask: t('I want to meet Diego', 'Quiero hablar con Diego'),
      say: t(
        `Pick a free time here, for a 30-minute video call: ${site('/meet/')}\n\nDiego confirms each one personally.`,
        `Elige aquí una hora libre para una videollamada de 30 minutos: ${site('/meet/')}\n\nDiego confirma cada una personalmente.`),
    },
    found: {
      ask: t('Does AI recommend my company?', '¿La IA recomienda mi empresa?'),
      say: t(
        `Diego measures exactly that. The Fade Test describes your company without its name and sees when AI recognizes it and when it recommends it: ${site('/fade-test/')}\n\nWhat does your company do?`,
        `Diego mide justo eso. The Fade Test describe tu empresa sin decir el nombre y mira cuándo la IA la reconoce y cuándo la recomienda: ${site('/fade-test/')}\n\n¿A qué se dedica tu empresa?`),
    },
    play: {
      ask: t('Show me something fun', 'Enséñame algo divertido'),
      say: t(
        `Sit down at a mus table with three language models: ${site('/mus/')}\n\nOr watch a red raider steal an egg in Primigenia, an evolution game: ${site('/primigenia/')}`,
        `Siéntate a jugar al mus con tres modelos de lenguaje: ${site('/mus/')}\n\nO mira cómo roban un huevo en Primigenia, un juego de evolución: ${site('/primigenia/')}`),
    },
    code: {
      ask: t('I want to see the code', 'Quiero ver el código'),
      say: t(
        `It is on GitHub: https://github.com/alektebel\n\nGood places to start are mus-benchmark, primigenia (a C core with a Godot game on top) and boe2lean (Spanish law in Lean 4). What are you into?`,
        `Está en GitHub: https://github.com/alektebel\n\nPara empezar: mus-benchmark, primigenia (núcleo en C y juego en Godot) y boe2lean (leyes españolas en Lean 4). ¿Qué te interesa?`),
    },
  };

  /* ---- Opening line, from the context the browser already gives ---- */
  const recall = key => { try { return localStorage.getItem(key); } catch { return null; } };
  const keep = (key, value) => { try { localStorage.setItem(key, value); } catch { /* private mode */ } };
  const context = () => {
    let from = '';
    try { from = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, '') : ''; } catch { /* odd referrer */ }
    const source = (new URLSearchParams(location.search).get('utm_source') || '').toLowerCase();
    const came = (...names) => names.some(n => from === n || from.endsWith('.' + n) || source.includes(n.split('.')[0]));
    const link = t('Guessed from the link you came by. It stays in your browser.', 'Deducido del enlace por el que has llegado. No sale de tu navegador.');
    if (came('linkedin.com', 'lnkd.in')) return { line: t('Here from LinkedIn? If you are hiring, I can give you the short version.', '¿Vienes de LinkedIn? Si buscas contratar, te lo cuento en corto.'), order: ['hire', 'meet', 'found', 'code', 'play'], why: link };
    if (came('github.com')) return { line: t('Coming from the code? Ask me how any of it works.', '¿Vienes del código? Pregúntame cómo funciona.'), order: ['code', 'play', 'hire', 'meet', 'found'], why: link };
    if (came('chatgpt.com', 'claude.ai', 'perplexity.ai', 'gemini.google.com', 'copilot.microsoft.com')) return { line: t('An AI assistant sent you here? I can check what it told you about Diego.', '¿Te ha mandado aquí una IA? Puedo comprobar lo que te ha dicho de Diego.'), order: ['found', 'hire', 'meet', 'play', 'code'], why: link };
    if (came('news.ycombinator.com', 'reddit.com', 'x.com', 't.co', 'twitter.com')) return { line: t('Short on time? Start with the fun part.', '¿Con prisa? Empieza por lo divertido.'), order: ['play', 'code', 'found', 'hire', 'meet'], why: link };
    if (location.pathname.startsWith('/cv')) return { line: t('Reading the CV? Tell me the role and I will find the part that fits.', '¿Leyendo el CV? Dime el puesto y busco la parte que encaja.'), order: ['hire', 'meet', 'code', 'found', 'play'], why: '' };
    if (recall('orb-seen')) return { line: t('Good to see you again. What are you looking for this time?', 'Me alegro de verte otra vez. ¿Qué buscas hoy?'), order: ['play', 'code', 'hire', 'meet', 'found'], why: t('This browser remembers that you were here before. Nothing else.', 'Este navegador recuerda que ya habías venido. Nada más.') };
    return { line: t('What are you looking for? I know my way around here.', '¿Qué buscas? Me conozco bien este sitio.'), order: ['hire', 'meet', 'found', 'play', 'code'], why: '' };
  };
  const MEET = false;   // true once Google is connected
  const now = context();
  if (!MEET) now.order = now.order.filter(key => key !== 'meet');
  keep('orb-seen', '1');

  /* ---- The sphere ---- */
  const mood = { busy: false, x: 0, y: 0 };
  addEventListener('pointermove', e => { mood.x = e.clientX; mood.y = e.clientY; }, { passive: true });
  // Magnetic ink: dark liquid with soft spikes. Drawn on the graphics card; without one, the dotted sphere below.
  const INK = `precision highp float;
uniform vec2 look; uniform float size, t, e;
float ink(vec3 p){
  vec3 q = p - vec3(look*.06, 0.); float r = length(q), s = 0.; vec3 n = q/max(r, .001);
  for (int i = 0; i < 18; i++){
    float f = float(i), y = 1. - (2.*f + 1.)/18., a = f*2.39996 + t*.22, c = sqrt(1. - y*y);
    s += pow(max(dot(n, vec3(cos(a)*c, y, sin(a)*c)), 0.), 26.)*(.55 + .45*sin(t*1.7 + f*1.9));
  }
  return r - .64 - s*(.17 + .13*e);
}
void main(){
  vec2 uv = (gl_FragCoord.xy/size*2. - 1.)*1.0;
  vec3 o = vec3(uv, 1.7), d = vec3(0., 0., -1.);
  float s = 0., m = 9.; bool hit = false;
  if (length(uv) < 1.02) for (int i = 0; i < 64; i++){ float h = ink(o + d*s); m = min(m, h); if (h < .002){ hit = true; break; } s += h*.5; if (s > 2.6) break; }
  float edge = hit ? 1. : 1. - smoothstep(0., 3./size, m);
  if (edge <= 0.){ gl_FragColor = vec4(0.); return; }
  vec3 p = o + d*min(s, 1.7); vec2 k = vec2(.004, 0.);
  vec3 n = normalize(vec3(ink(p+k.xyy)-ink(p-k.xyy), ink(p+k.yxy)-ink(p-k.yxy), ink(p+k.yyx)-ink(p-k.yyx)));
  vec3 r = reflect(d, n); float rim = pow(1. - clamp(n.z, 0., 1.), 2.);
  vec3 col = mix(vec3(.02, .03, .09), vec3(.10, .19, .52), smoothstep(-.6, .9, r.y));
  col += vec3(.30, .45, 1.)*rim*.75;
  col += vec3(1., .45, .36)*pow(max(dot(n, normalize(vec3(.75, -.6, .25))), 0.), 4.)*.55;
  col = mix(col, vec3(1.), smoothstep(.86, .97, dot(r, normalize(vec3(-.5, .75, .6)))));
  gl_FragColor = vec4(clamp(col, 0., 1.)*edge, edge);
}`;
  const liquid = (canvas, real) => {
    // Tried on a spare canvas first: a canvas that has had a graphics context cannot go back to plain drawing.
    if (!real) { const spare = liquid(document.createElement('canvas'), true); return spare ? liquid(canvas, true) : false; }
    const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, failIfMajorPerformanceCaveat: true });
    if (!gl) return false;
    const program = gl.createProgram();
    for (const [type, code] of [[gl.VERTEX_SHADER, 'attribute vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }'], [gl.FRAGMENT_SHADER, INK]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, code);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
    }
    gl.bindAttribLocation(program, 0, 'p');
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) { console.warn('orb', gl.getProgramInfoLog(program)); return false; }
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const at = name => gl.getUniformLocation(program, name), look = at('look'), size = at('size'), t = at('t'), e = at('e');
    if (!canvas.className) { gl.getExtension('WEBGL_lose_context')?.loseContext(); return true; }
    let clock = 2, energy = 0, last = 0, x = 0, y = 0, slow = 0, frames = 0;
    const paint = time => {
      const box = canvas.getBoundingClientRect(), px = Math.round(canvas.clientWidth * (slow > 12 ? .6 : Math.min(devicePixelRatio || 1, 2)));
      if (!px) return;
      if (canvas.width !== px) canvas.width = canvas.height = px;
      const step = Math.min(50, time - last) / 1000;
      last = time;
      energy += ((mood.busy ? 1 : 0) - energy) * Math.min(1, step * 4);
      clock += step * (1 + energy * 4);
      // It leans towards the pointer; before there is one, towards the page.
      const dx = (mood.x || box.left - 200) - box.left - box.width / 2, dy = (mood.y || box.top - 120) - box.top - box.height / 2, d = Math.hypot(dx, dy) + 60;
      x += (dx / d - x) * Math.min(1, step * 6);
      y += (-dy / d - y) * Math.min(1, step * 6);
      gl.viewport(0, 0, px, px);
      gl.uniform2f(look, x, y); gl.uniform1f(size, px); gl.uniform1f(t, clock); gl.uniform1f(e, energy);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const loop = time => {
      if (canvas.offsetParent !== null || canvas.closest('.orb:not([hidden]), .orb-panel:not([hidden])')) {
        // No real graphics card: after a dozen late frames, draw it smaller and less often.
        if (last && slow <= 12 && time - last > 40 && time - last < 400) slow++;
        if (slow <= 12 || ++frames % 5 === 0) paint(time);
      }
      if (!calm.matches || mood.busy) requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    return () => requestAnimationFrame(paint);
  };
  const sphere = (canvas, count) => {
    const alive = liquid(canvas);
    if (alive) return alive;
    const ctx = canvas.getContext('2d');
    // Evenly spread points: a Fibonacci lattice.
    const points = Array.from({ length: count }, (_, i) => {
      const y = 1 - (2 * i + 1) / count, r = Math.sqrt(1 - y * y), a = i * Math.PI * (3 - Math.sqrt(5));
      return [Math.cos(a) * r, y, Math.sin(a) * r];
    });
    let turn = 0, energy = 0, last = 0, lookX = 0, lookY = 0;
    const paint = time => {
      const box = canvas.getBoundingClientRect();
      const ratio = Math.min(devicePixelRatio || 1, 2), size = Math.round(canvas.clientWidth * ratio);
      if (!size) return;
      if (canvas.width !== size) canvas.width = canvas.height = size;
      const step = Math.min(50, time - last) / 1000;
      last = time;
      energy += ((mood.busy ? 1 : 0) - energy) * Math.min(1, step * 4);
      turn += step * (.35 + energy * 2.2);
      // It leans a little towards the pointer.
      const dx = mood.x - box.left - box.width / 2, dy = mood.y - box.top - box.height / 2, d = Math.hypot(dx, dy) + 200;
      lookX += (dx / d * .7 - lookX) * Math.min(1, step * 5);
      lookY += (dy / d * .7 - lookY) * Math.min(1, step * 5);
      const c = size / 2, R = c * .8;
      const skin = ctx.createRadialGradient(c * (.75 + lookX * .5), c * (.62 + lookY * .5), 0, c, c, c);
      skin.addColorStop(0, '#4a6ddf');
      skin.addColorStop(.55, '#1f3787');
      skin.addColorStop(1, '#0c1738');
      ctx.clearRect(0, 0, size, size);
      ctx.fillStyle = skin;
      ctx.beginPath();
      ctx.arc(c, c, c - ratio, 0, 7);
      ctx.fill();
      ctx.strokeStyle = '#a9bbf2';
      ctx.lineWidth = ratio;
      ctx.stroke();
      const cy = Math.cos(turn + lookX), sy = Math.sin(turn + lookX), cx = Math.cos(lookY - .35), sx = Math.sin(lookY - .35);
      for (const [px, py, pz] of points) {
        const x = px * cy + pz * sy, z0 = pz * cy - px * sy;
        const y = py * cx - z0 * sx, z = py * sx + z0 * cx;
        const wave = 1 + (.02 + energy * .09) * Math.sin(time / 260 + py * 7);
        const near = (z + 1) / 2;
        ctx.fillStyle = `rgba(226,234,255,${.1 + near * near * .9})`;
        ctx.beginPath();
        ctx.arc(c + x * R * wave, c + y * R * wave, ratio * (.45 + near * .95) * (canvas.clientWidth / 76), 0, 7);
        ctx.fill();
      }
    };
    const loop = time => {
      if (canvas.isConnected && canvas.offsetParent !== null || canvas.closest('.orb:not([hidden]), .orb-panel:not([hidden])')) paint(time);
      if (!calm.matches || mood.busy) requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    return () => requestAnimationFrame(paint);
  };

  /* ---- Elements ---- */
  const make = (tag, className, text) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text) el.textContent = text;
    return el;
  };
  const cross = label => {
    const b = make('button', 'orb-x');
    b.type = 'button';
    b.setAttribute('aria-label', label);
    b.innerHTML = '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M2 2l10 10M12 2L2 12"/></svg>';
    return b;
  };
  const orb = make('button', 'orb');
  orb.type = 'button';
  orb.setAttribute('aria-label', t("Talk with Diego's agent", 'Habla con el agente de Diego'));
  orb.setAttribute('aria-expanded', 'false');
  const face = orb.appendChild(make('canvas', 'orb-face'));
  document.body.append(orb);
  const redraw = [sphere(face, 170)];

  let panel, log, input, send, hello, greeted = false;
  const history = [];

  // Addresses in an answer become links; everything else stays plain text.
  const write = (el, text) => {
    let at = 0;
    for (const m of text.matchAll(/https?:\/\/[^\s<>"')]+[^\s<>"').,;:!?]|[\w.+-]+@[\w-]+\.[\w.-]*\w/g)) {
      el.append(text.slice(at, m.index));
      const a = make('a', '', m[0].replace(/^https?:\/\/(diegoatencia\.dev(?=\/.))?/, ''));
      const ours = m[0].startsWith('https://diegoatencia.dev/');
      a.href = m[0].includes('://') ? (ours ? m[0].slice('https://diegoatencia.dev'.length) : m[0]) : `mailto:${m[0]}`;
      if (a.protocol.startsWith('http') && !ours) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
      el.append(a);
      at = m.index + m[0].length;
    }
    el.append(text.slice(at));
  };
  const add = (who, text) => {
    const p = make('p', who);
    write(p, text);
    log.append(p);
    log.scrollTop = log.scrollHeight;
    return p;
  };
  const chips = (order, onPick) => {
    const row = make('div', 'orb-chips');
    order.forEach(key => {
      const b = make('button', '', WANTS[key].ask);
      b.type = 'button';
      b.addEventListener('click', () => onPick(key));
      row.append(b);
    });
    return row;
  };

  const close = () => {
    panel.hidden = true;
    orb.hidden = false;
    orb.setAttribute('aria-expanded', 'false');
    orb.focus();
  };
  const open = () => {
    hello?.remove();
    greeted = true;
    if (!panel) {
      panel = make('section', 'orb-panel');
      panel.setAttribute('role', 'dialog');
      panel.setAttribute('aria-label', t("Chat with Diego's agent", 'Chat con el agente de Diego'));
      const top = make('header', 'orb-top');
      const words = make('div');
      words.append(make('h2', '', t("Diego's agent", 'El agente de Diego')), make('p', '', t('Not Diego, but it knows the work', 'No es Diego, pero conoce su trabajo')));
      const x = cross(t('Close', 'Cerrar'));
      x.addEventListener('click', close);
      const small = make('canvas', 'orb-face');
      top.append(small, words, x);
      log = make('div', 'orb-log');
      log.setAttribute('role', 'log');
      log.tabIndex = 0;
      const form = make('form', 'orb-form');
      input = make('input');
      input.maxLength = 500;
      input.autocomplete = 'off';
      input.placeholder = t('Type a question', 'Escribe una pregunta');
      input.setAttribute('aria-label', input.placeholder);
      send = make('button', '', t('Send', 'Enviar'));
      form.append(input, send);
      form.addEventListener('submit', e => { e.preventDefault(); question(input.value); });
      const foot = make('p', 'orb-foot', t('Written by an AI model. It can be wrong.', 'Escribe un modelo de IA. Puede equivocarse.'));
      panel.append(top, log, form, foot);
      panel.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
      document.body.append(panel);
      redraw.push(sphere(small, 110));
      add('bot', now.line);
      if (now.why) add('why', now.why);
      const row = log.appendChild(chips(now.order, key => { row.remove(); pick(key); }));
    }
    panel.hidden = false;
    orb.hidden = true;
    orb.setAttribute('aria-expanded', 'true');
    // On a phone, focusing would open the keyboard over the conversation.
    if (matchMedia('(hover: hover)').matches) input.focus(); else log.focus();
  };

  const pick = key => {
    open();
    log.querySelector('.orb-chips')?.remove();
    add('you', WANTS[key].ask);
    add('bot', WANTS[key].say);
    history.push({ role: 'user', content: WANTS[key].ask }, { role: 'assistant', content: WANTS[key].say });
  };

  const question = async text => {
    text = text.trim();
    if (!text) return;
    open();
    if (send.disabled) return;
    log.querySelector('.orb-chips')?.remove();
    input.value = '';
    add('you', text);
    send.disabled = mood.busy = true;
    redraw.forEach(draw => draw());
    const waiting = add('bot', t('Looking through the site…', 'Buscando en el sitio…'));
    try {
      const response = await fetch(`${API}/ask`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: AbortSignal.timeout(30000),
        body: JSON.stringify({ question: text, history: history.slice(-8) }),
      });
      const data = await response.json();
      if ([400, 403, 429].includes(response.status) && data.error) { waiting.replaceChildren(); write(waiting, data.error); return; }
      if (!response.ok || !data.answer) throw new Error(response.status);
      waiting.replaceChildren();
      write(waiting, data.answer);
      history.push({ role: 'user', content: text }, { role: 'assistant', content: data.answer });
    } catch {
      waiting.replaceChildren();
      write(waiting, t(`I can't answer right now. Diego reads email: ${CONTACT}`, `Ahora mismo no puedo contestar. Diego lee el correo: ${CONTACT}`));
      if (!input.value) input.value = text;
    } finally {
      send.disabled = mood.busy = false;
      log.scrollTop = log.scrollHeight;
    }
  };

  orb.addEventListener('click', open);

  /* ---- The question in the hero ---- */
  const seek = document.querySelector('[data-ask]');
  if (seek) {
    const field = seek.querySelector('input');
    if (es) {
      seek.querySelector('label').textContent = '¿Qué estás buscando?';
      field.placeholder = 'Pregunta por mi trabajo o dime qué necesitas';
      seek.querySelector('button').textContent = 'Preguntar';
      seek.lang = 'es';
    }
    now.order.forEach((key, i) => {
      const b = make('button', i > 2 ? 'chip extra' : 'chip', WANTS[key].ask);
      b.type = 'button';
      b.addEventListener('click', () => pick(key));
      seek.querySelector('[data-chips]').append(b);
    });
    seek.addEventListener('submit', e => { e.preventDefault(); question(field.value); field.value = ''; });
  }

  /* ---- Speak first, once per visit, and only when the hero is not already asking ---- */
  const speak = () => {
    let told = false;
    try { told = !!sessionStorage.getItem('orb-told'); sessionStorage.setItem('orb-told', '1'); } catch { /* private mode */ }
    if (greeted || told) return;
    greeted = true;
    hello = make('div', 'orb-hello');
    hello.setAttribute('role', 'status');
    const x = cross(t('Dismiss', 'Descartar'));
    x.addEventListener('click', () => hello.remove());
    hello.append(make('p', '', now.line), x, chips(now.order.slice(0, 2), pick));
    document.body.append(hello);
  };
  // On a small screen the message would cover the page; the sphere is enough.
  if (matchMedia('(max-width:700px)').matches) return;
  if (seek) {
    new IntersectionObserver(([e], observer) => {
      if (e.isIntersecting || e.boundingClientRect.top > 0) return;
      observer.disconnect();
      setTimeout(speak, 1200);
    }).observe(seek);
  } else setTimeout(speak, 9000);
})();
