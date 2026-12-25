'use strict';
const ASK_ENDPOINT = ['localhost', '127.0.0.1'].includes(location.hostname) ? '/ask' : 'https://20rv2a9if4.execute-api.eu-west-1.amazonaws.com/ask';
for (const form of document.querySelectorAll('.ask-form')) {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const input = form.querySelector('input');
    const button = form.querySelector('button');
    const status = form.querySelector('.ask-status');
    const answer = form.querySelector('.ask-answer');
    const question = input.value.trim();
    if (!question || button.disabled) return;
    button.disabled = true;
    button.textContent = 'thinking…';
    status.hidden = false;
    status.textContent = 'Consulting the archive…';
    answer.hidden = true;
    try {
      const response = await fetch(ASK_ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) });
      if (!response.ok) throw new Error('Backend unavailable');
      const data = await response.json();
      if (!data?.answer?.trim()) throw new Error('Empty answer');
      answer.textContent = data.answer.trim();
    } catch {
      answer.textContent = 'That did not go through. Ask me directly: dratencia@gmail.com';
    } finally {
      answer.hidden = false;
      status.hidden = true;
      button.disabled = false;
      button.textContent = 'ask';
    }
  });
}

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
document.querySelectorAll('.barrapp-visual video').forEach(video => {
  const sync = () => {
    if (reducedMotion.matches) video.pause();
    else video.play().catch(() => {});
  };
  reducedMotion.addEventListener('change', sync);
  sync();
});

// The project row: it moves along as the page scrolls past it, without pinning the page. Arrows and swipes work too.
const projectWindow = document.querySelector('.project-window');
const projectArrows = document.querySelectorAll('.project-arrows button');
if (projectWindow && projectArrows.length) {
  const refresh = () => {
    const end = projectWindow.scrollWidth - projectWindow.clientWidth;
    projectArrows[0].parentElement.hidden = end < 2;
    projectArrows[0].disabled = projectWindow.scrollLeft < 2;
    projectArrows[1].disabled = projectWindow.scrollLeft > end - 2;
  };
  projectArrows.forEach((button, i) => button.addEventListener('click', () => projectWindow.scrollBy({
    left: (i ? 1 : -1) * Math.max(300, projectWindow.clientWidth * .8), behavior: reducedMotion.matches ? 'auto' : 'smooth',
  })));
  projectWindow.addEventListener('scroll', refresh, { passive: true });
  new ResizeObserver(refresh).observe(projectWindow);
  refresh();

  // 0 until the whole row is in view, 1 when it is leaving at the top.
  const passed = () => {
    const box = projectWindow.getBoundingClientRect();
    const from = innerHeight - box.height, to = -box.height * .5;
    return Math.min(1, Math.max(0, (from - box.top) / Math.max(1, from - to)));
  };
  let before = passed(), queued = false;
  window.addEventListener('scroll', () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      const now = passed(), step = now - before;
      before = now;
      // Phones keep a plain row to swipe. Only the change is added, so it never undoes an arrow or a swipe.
      if (step && innerWidth >= 700 && !reducedMotion.matches) projectWindow.scrollLeft += step * (projectWindow.scrollWidth - projectWindow.clientWidth);
    });
  }, { passive: true });
  window.addEventListener('resize', () => { before = passed(); });
}
