/* NOX · D-art: фоны шапок (mesh-градиенты + генеративный SVG), иллюстрации пустых состояний, скелетоны, плавные появления, тосты, юзабилити-правки.
   Подключается из shell.js одной строкой. Только токены темы («Свет» = синтез-М, «Кино» = тёмная схема). */
import { emptyArt, headerArt } from './illustrations.js';
import { reveal, slideIn } from './motion.js';
const link = document.createElement('link'); link.rel = 'stylesheet'; link.href = new URL('./ui.css', import.meta.url).href; document.head.append(link);
const view = document.querySelector('#view'); if (view) {
  let seen = new WeakSet(), route = '';
  const skel = () => { if (view.querySelector('.page, nox-chat, [class*=page]')) return; view.dataset.artLoading = '1'; };
  const decorate = () => {
    const key = location.hash || '#/home';
    if (key !== route) { route = key; seen = new WeakSet(); view.dataset.artRoute = key.replace(/^#\/?/, '').split(/[/?]/)[0]; }
    for (const h of view.querySelectorAll('.page-h:not([data-art]),.page-header:not([data-art])')) { h.dataset.art = '1'; h.insertAdjacentHTML('afterbegin', headerArt(route)); }
    for (const e of view.querySelectorAll('.ws-empty:not([data-art]),.empty:not([data-art])')) { e.dataset.art = '1'; if (!e.querySelector('.art-ill') && !e.closest('.ws-chat,nox-chat')) { const i = e.querySelector('.ws-empty-i,.empty-img'); (i || e).insertAdjacentHTML(i ? 'beforebegin' : 'afterbegin', emptyArt(route + (e.querySelector('h2,.empty-title')?.textContent || ''), /HOLD|404|сервер|н\/д|не подключ/i.test(e.textContent))); i?.classList.add('art-hide'); } }
    const fresh = [...view.querySelectorAll('.page > *, .cb .panel, .cb .card, .cb .col-lg-6, .cb .col-lg-7, .cb .col-lg-5')].filter((n) => !seen.has(n) && !n.closest('nox-chat,.rz-art,canvas') && n.getBoundingClientRect().top < innerHeight * 1.2);
    if (fresh.length) { fresh.forEach((n) => seen.add(n)); reveal(fresh.slice(0, 14)); }
    if (view.firstElementChild) delete view.dataset.artLoading;
  };
  let t = 0; new MutationObserver(() => { cancelAnimationFrame(t); t = requestAnimationFrame(decorate); }).observe(view, { childList: true, subtree: true });
  addEventListener('hashchange', () => { view.dataset.artLoading = '1'; setTimeout(() => { if (view.firstElementChild?.classList.length || view.children.length > 1) delete view.dataset.artLoading; }, 1800); setTimeout(() => delete view.dataset.artLoading, 2500); });
  decorate();
}
/* тосты: плавное появление для любых всплывающих .toast / nox-notify */
new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach((n) => { if (n.nodeType === 1 && n.matches?.('.toast, .nox-toast, [role=status].toast')) slideIn(n); }))).observe(document.body, { childList: true, subtree: true });
/* юзабилити: клавиша «/» фокусирует палитру команд? — не вмешиваемся; только a11y-мелочи */
document.addEventListener('keydown', (e) => { if (e.key === 'Tab') document.documentElement.dataset.artKb = '1'; }, { once: true });
addEventListener('pointerdown', () => delete document.documentElement.dataset.artKb, { passive: true });
