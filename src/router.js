/* NOX · роутер разделов: hash (#/id) + CSS View Transitions. Контент (#view) меняется, canvas сцены не трогается.
   Страница = ES-модуль { mount(el, ctx) -> cleanup? }. Прямые ссылки #/chat работают сразу (deep link). */
import { ROUTES, byId } from './routes.js';
import { markActive } from './components/nox-nav.js';
import { isReduce } from './worlds.js';

const PAGES = { vedit: () => import('./pages/vedit.js'), flow: () => import('./pages/flow.js'), layers: () => import('./pages/layers.js'), home: () => import('./pages/home.js'), chat: () => import('./pages/chat.js'), settings: () => import('./pages/settings.js'), hold: () => import('./pages/hold.js'), atlas: () => import('./pages/atlas.js'), books: () => import('./pages/books.js'), editor: () => import('./pages/editor.js'), brain: () => import('./pages/brain.js'), draw: () => import('./pages/draw.js'), hubs: () => import('./pages/hubs.js'), section: () => import('./pages/section.js'), real: () => import('./pages/real.js'), photo: () => import('./pages/photo.js'), ai: () => import('./pages/ai.js'), widgets: () => import('./pages/widgets.js'), consilium: () => import('./pages/consilium.js'), code: () => import('./pages/code.js'), graph: () => import('./pages/graph.js'), board: () => import('./pages/board.js'), music: () => import('./pages/music.js'), persona: () => import('./pages/persona.js'), tools: () => import('./pages/tools.js'), docs: () => import('./pages/docs.js'), history: () => import('./pages/history.js'), studio: () => import('./pages/studio.js'), world: () => import('./pages/world.js'), market: () => import('./pages/market.js') };
export function startRouter({ view, scene, live }) {
  let cleanup = null, cur = null, curKey = null, seq = 0;
  const ALIAS = { atelier: 'photo' }; const idFromHash = () => { const k = (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] || 'home'); return ALIAS[k] || k; }; const keyFromHash = () => location.hash.replace(/^#\/?/, '').split('?')[0];
  async function go() {
    const id = idFromHash(); let r = byId(id);
    if (!r) { r = { ...byId('home'), id: 'home' }; history.replaceState(null, '', '#/home'); }
    if (r.action) { document.dispatchEvent(new CustomEvent('nox:' + r.action)); history.replaceState(null, '', '#/' + (cur || 'home')); return; }
    const key = keyFromHash(); if (r.id === cur && key === curKey) return;
    const my = ++seq; const skT = setTimeout(() => { if (my === seq && !view.querySelector('.skel')) { const s = document.createElement('div'); s.className = 'skel'; s.setAttribute('aria-hidden', 'true'); s.innerHTML = '<i></i><i></i><i></i><i></i>'; view.append(s); } }, 140); let mod; try { mod = await PAGES[r.page || 'hold'](); } finally { clearTimeout(skT); }
    const swap = async () => {
      if (my !== seq) return; cleanup?.(); cleanup = null; view.replaceChildren(); /* скелетон снимается вместе с содержимым */ view.scrollTop = 0; cur = r.id; curKey = key;
      const host = document.createElement('div'); host.classList.add('nx-il-height-100'); view.append(host);
      cleanup = (await mod.mount(host, { route: r, scene })) || null;
      markActive(r.id); scene?.setCue?.(r.cue); document.title = `${r.title} · NOX HELION`;
      view.setAttribute('aria-label', r.title); live && (live.textContent = 'Раздел: ' + r.title);
      view.focus({ preventScroll: true }); document.dispatchEvent(new CustomEvent('nox:route-ready', { detail: r.id }));
    };
    const vt = document.startViewTransition && !isReduce() && cur !== null;
    if (vt) { const t = document.startViewTransition(swap); t.ready.catch(() => {}); t.finished.catch(() => {}); await t.updateCallbackDone.catch(() => {}); } else await swap();
  }
  addEventListener('hashchange', go); go();
  return { go, current: () => cur };
}
