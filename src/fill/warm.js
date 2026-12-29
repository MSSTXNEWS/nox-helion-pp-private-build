/* NOX · прогревы: модули разделов и картинки подгружаются заранее (в простое и при наведении), хранилище закрепляется.
   Приёмы quicklink / instant.page, переложенные на hash-роутер. */
import { PAGES } from '../router.js';
import { byId } from '../routes.js';
import { APPS } from '../apps-map.js';
const idle = window.requestIdleCallback || ((f) => setTimeout(() => f({ timeRemaining: () => 8 }), 200));
const saver = () => navigator.connection?.saveData || /2g/.test(navigator.connection?.effectiveType || '');
const done = new Set();
export function warm(hash) {
  const id = String(hash).replace(/^.*#\/?/, '').split(/[/?]/)[0]; const r = byId(id);
  if (!r || done.has(id) || r.action) return; done.add(id);
  const load = PAGES[Object.hasOwn(APPS, r.id) ? 'app' : (r.page || 'hold')];
  load?.().catch(() => done.delete(id));
}
const onHint = (e) => { const a = e.target.closest?.('a[href*="#/"]'); if (a) warm(a.getAttribute('href')); };
for (const ev of ['pointerover', 'touchstart', 'focusin']) addEventListener(ev, onHint, { capture: true, passive: true });
const P = new URL('../../vendor/pics/', import.meta.url).href;
const queue = ['chat', 'studios-hub', 'board', 'memory', 'music', 'settings'];
const pics = ['chat', 'home', 'studios', 'board', 'memory', 'music'];
function step() { if (saver()) return; const id = queue.shift(); if (id) warm('#/' + id); const p = pics.shift(); if (p) { const i = new Image(); i.decoding = 'async'; i.src = P + p + '.webp'; } if (queue.length || pics.length) idle(step); }
addEventListener('load', () => idle(step), { once: true }); if (document.readyState === 'complete') idle(step);
navigator.storage?.persist?.().catch(() => {});
