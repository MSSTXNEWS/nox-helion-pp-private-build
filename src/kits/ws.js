/* NOX · «app workspace» из готовых блоков Flowbite 5 (sidebar-separator + card-form + tabs-pills + badges): sidebar | полотно | инспектор.
   Адаптер раскладки: ws(el,{title,badges,head,side,sideTitle,canvas,insp,inspTitle,fill,cols}) → {U,root,side,canvas,insp,h}. Классы — из блоков (kits/fb.js). */
import { fb } from './fb.js';
let css;
export async function ws(el, o) {
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('./ws.css', import.meta.url).href; document.head.append(css); }
  el.innerHTML = '<div class="ws-kit"><div class="ws-root"></div></div>'; const U = await fb(el.firstElementChild), r = el.querySelector('.ws-root'), t = (h, x) => (x ? `<h2 class="ws-t">${x}</h2>` : '') + h;
  r.dataset.fill = o.fill ? '1' : ''; r.dataset.cols = (o.side != null ? 's' : '') + (o.insp != null ? 'i' : ''); if (o.sideW) r.style.setProperty('--ws-s', o.sideW); if (o.inspW) r.style.setProperty('--ws-i', o.inspW);
  r.innerHTML = `<header class="${U.card} ws-h"><h1 class="ws-ti">${o.title}</h1>${o.badges || ''}<span class="ws-hx">${o.head || ''}<wa-button size="s" appearance="outlined" data-lib title="Библиотека артефактов (общая для студий)">Библиотека</wa-button></span></header>
    ${o.side != null ? `<aside class="${U.side.replace('border-e', 'border')} ws-s" aria-label="${o.sideTitle || 'Список'}">${t(o.side, o.sideTitle)}</aside>` : ''}
    <section class="${U.card} ws-c" aria-label="Полотно">${o.canvas || ''}</section>
    ${o.insp != null ? `<aside class="${U.card} ws-i" aria-label="${o.inspTitle || 'Инспектор'}">${t(o.insp, o.inspTitle)}</aside>` : ''}`;
  r.querySelector('[data-lib]').addEventListener('click', () => import('../lib/artifacts.js').then((m) => m.openLibrary()));
  const q = (s) => r.querySelector(s); return { U, root: r, h: q('.ws-h'), side: q('.ws-s'), canvas: q('.ws-c'), insp: q('.ws-i') };
}
