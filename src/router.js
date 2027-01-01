/* NOX · роутер разделов: hash (#/id) + CSS View Transitions. Контент (#view) меняется, canvas сцены не трогается.
   Страница = ES-модуль { mount(el, ctx) -> cleanup? }. Прямые ссылки #/chat работают сразу (deep link). */
import { ROUTES, byId } from './routes.js';
import { markActive } from './components/nox-nav.js';
import { isReduce } from './worlds.js';
import { APPS } from './apps-map.js';
import { screenId } from './nxs/index.js';

export const PAGES = { nxs: () => import('./nxs/index.js'), app: () => import('./pages/app.js'), home: () => import('./pages/home.js'), chat: () => import('./pages/chat.js'), settings: () => import('./pages/settings.js'), hold: () => import('./pages/hold.js'), atlas: () => import('./pages/atlas.js'), books: () => import('./pages/books.js'), editor: () => import('./pages/editor.js'), brain: () => import('./pages/brain.js'), draw: () => import('./pages/draw.js'), hubs: () => import('./pages/hubs.js'), section: () => import('./pages/section.js'), widgets: () => import('./pages/widgets.js'), consilium: () => import('./pages/consilium.js'), code: () => import('./pages/code.js'), graph: () => import('./pages/graph.js'), board: () => import('./pages/board.js'), music: () => import('./pages/music.js'), persona: () => import('./pages/persona.js'), tools: () => import('./pages/tools.js'), docs: () => import('./pages/docs.js'), history: () => import('./pages/history.js'), studio: () => import('./pages/studio.js'), world: () => import('./pages/world.js'), translate: () => import('./studios/translate.js'), services: () => import('./pages/services.js'), 'studios-hub': () => import('./pages/studios-hub.js'), photo: () => import('./studios/photo.js'), architect: () => import('./studios/architect.js'), video: () => import('./studios/video.js'), nx13: () => import('./nx13/page.js'), skel: () => import('./pages/skel.js') };
export function startRouter({ view, scene, live }) {
  let cleanup = null, cur = null, curKey = null, seq = 0;
  /* алиасы путей ТЗ: #/studio/<x> → маршрут <x> (design → studio «Дизайн»); #/studio без хвоста = Дизайн */
  const ALIAS = { writer: 'writer', photo: 'photo', design: 'studio', video: 'video', music: 'music', translate: 'translate', legal: 'legal', architect: 'architect' };
  const idFromHash = () => { const q = location.hash.replace(/^#\/?/, '').split('?')[0].split('/'); return (q[0] === 'studio' && ALIAS[q[1]]) || q[0] || 'home'; }; const keyFromHash = () => location.hash.replace(/^#\/?/, '').split('?')[0];
  async function go() {
    const id = idFromHash();
    /* страницы реестра, для которых есть рабочий раздел, открывают его, а не пустой каркас */
    const READY = { 'k-pg10': 'app-weather', 'k-pg11': 'app-rates', 'k-pg12': 'app-news', 'k-pg13': 'status', 'k-pg14': 'memory', 'k-pg15': 'events', 'k-pg16': 'projects', 'k-pg17': 'app-code', 'k-pg18': 'draw', 'k-pg19': 'app-game2048', 'k-pg20': 'system' };
    const pid = id === 'p' ? location.hash.split('?')[0].split('/')[2] : id;
    if (Object.hasOwn(READY, pid)) { location.replace('#/' + READY[pid]); return; }
    let r = byId(id);
    /* ID страницы из реестра без /p/ (#/k-pg02, #/STD-07) — открываем саму страницу, а не главную */
    if (!r && /^(k|STD|ATL|UNV|LIVE)-[\w-]+$/.test(id)) { location.replace('#/p/' + id); return; }
    if (!r) { r = { ...byId('home'), id: 'home' }; history.replaceState(null, '', '#/home'); }
    if (r.action) { document.dispatchEvent(new CustomEvent('nox:' + r.action)); history.replaceState(null, '', '#/' + (cur || 'home')); return; }
    const key = keyFromHash(); if (r.id === cur && key === curKey) return;
    const my = ++seq; const skT = setTimeout(() => { if (my === seq && !view.querySelector('.skel')) { const s = document.createElement('div'); s.className = 'skel'; s.setAttribute('aria-hidden', 'true'); s.innerHTML = '<i></i><i></i><i></i><i></i>'; view.append(s); } }, 140); let mod; try { mod = /^LIVE-\d\d$/.test(pid) && id === 'p' ? await import('./pages/live/live.js') : await PAGES[screenId(location.hash) ? 'nxs' : Object.hasOwn(APPS, r.id) ? 'app' : (r.page || 'hold')](); } finally { clearTimeout(skT); }
    const swap = async () => {
      if (my !== seq) return; document.querySelectorAll('wa-dialog[open], wa-drawer[open]').forEach((d) => { d.open = false; }); cleanup?.(); cleanup = null; view.replaceChildren(); /* скелетон снимается вместе с содержимым */ view.scrollTop = 0; cur = r.id; curKey = key;
      const host = document.createElement('div'); host.style.cssText = 'height:100%'; view.append(host);
      cleanup = (await mod.mount(host, { route: r, scene })) || null;
      markActive(r.id); scene?.setCue?.(r.cue); document.title = `${host.querySelector('.nxs')?.getAttribute('aria-label') || r.title} · NOX HELION`;
      view.setAttribute('aria-label', r.title); live && (live.textContent = 'Раздел: ' + r.title);
      view.focus({ preventScroll: true }); document.dispatchEvent(new CustomEvent('nox:route-ready', { detail: r.id }));
    };
    const vt = document.startViewTransition && !isReduce() && cur !== null;
    if (vt) { const t = document.startViewTransition(swap); t.ready.catch(() => {}); t.finished.catch(() => {}); await t.updateCallbackDone.catch(() => {}); } else await swap();
  }
  addEventListener('hashchange', go); go();
  return { go, current: () => cur };
}
