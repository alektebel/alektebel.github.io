'use strict';
/* Blog index: list every post from posts.json. Post pages need no script. */
(() => {
  if (document.body.dataset.page !== 'index') return;
  const main = document.querySelector('main');
  if (!main) return;
  const esc = value => String(value).replace(/[&<>"']/g, ch => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[ch]));
  const list = document.createElement('ul');
  list.className = 'post-list';
  const anchor = document.getElementById('preview') || main.lastElementChild;
  anchor.replaceWith(list);
  fetch('/blog/posts.json', { cache: 'no-cache' })
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(data => {
      const posts = (data.posts || data).slice().sort((a, b) => (b.date || '').localeCompare(a.date || ''));
      list.innerHTML = posts.map(p => `
        <li><a href="/blog/${esc(p.slug)}.html">
          <span class="t">${esc(p.title)}</span>
          <span class="d">${esc(p.dateLabel || p.date || '')}</span>
          ${p.excerpt ? `<span class="x">${esc(p.excerpt)}</span>` : ''}
        </a></li>`).join('');
    })
    .catch(() => {
      list.innerHTML = '<li>Could not load the post list.</li>';
    });
})();
