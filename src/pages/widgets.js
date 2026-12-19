/* ВИДЖЕТЫ (B11): сетка GridStack 14 (готовая, vendor/gridstack). Содержимое — только реальные источники; нет данных → «н/д»/HOLD.
   Раскладка хранится локально (nox.widgets.layout). */
import { call } from '../api.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const KEY = 'nox.widgets.layout';
const CAT = {
  health: { t: 'Тело (health)', w: 3, h: 2, body: () => '<nox-state src="/v7/health" every="20000" label="/v7/health"></nox-state>' },
  mood: { t: 'Настроение', w: 3, h: 2, body: () => '<nox-state src="/v7/state/mood_ui" every="30000" label="mood_ui"></nox-state>' },
  presence: { t: 'Присутствие', w: 3, h: 2, body: () => '<nox-state src="/presence/state" every="30000" label="presence"></nox-state>' },
  queue: { t: 'Очередь задач', w: 3, h: 2, body: () => '<nox-state src="/v7/state/act_queue" every="30000" label="act_queue"></nox-state>' },
  scene: { t: 'Сцена', w: 3, h: 2, body: (c) => `<div class="mono" data-live="scene">${c.scene?.ok ? '' : 'сцена недоступна'}</div>` },
  clock: { t: 'Время (локально)', w: 3, h: 2, body: () => '<div class="mono nx-il-font-size-22px" data-live="clock"></div>' }
};
let gsP;
const loadGs = () => gsP ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = './vendor/gridstack/gridstack-all.js'; s.onload = () => ok(window.GridStack); s.onerror = () => no(new Error('GridStack не загрузился')); document.head.append(s); });
export async function mount(el, ctx) {
  if (!document.getElementById('gsCss')) { const l = document.createElement('link'); l.id = 'gsCss'; l.rel = 'stylesheet'; l.href = './vendor/gridstack/gridstack.min.css'; document.head.append(l); }
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Виджеты</h1><nox-state id="ws" status="NA" label="GridStack"></nox-state></div>
    <p class="dim">Перетаскивайте и меняйте размер. Раскладка хранится только в этом браузере.</p>
    <p><span class="dim">Добавить:</span> ${Object.entries(CAT).map(([k, v]) => `<wa-button size="s" appearance="outlined" data-add="${k}">${esc(v.t)}</wa-button>`).join(' ')} <wa-button size="s" data-reset>Сбросить</wa-button></p>
    <div class="grid-stack panel nx-il-min-height-240px" id="gs"></div></div>`;
  let GS; try { GS = await loadGs(); } catch (e) { el.querySelector('#ws').apply({ status: 'FAIL', reason: e.message, source: 'vendor/gridstack' }); return; }
  el.querySelector('#ws').apply({ status: 'LIVE', source: 'GridStack ' + (GS.version || '14'), ts: Date.now() });
  const grid = GS.init({ column: 12, cellHeight: 70, margin: 8, float: false, animate: !matchMedia('(prefers-reduced-motion: reduce)').matches }, el.querySelector('#gs'));
  const mk = (k, pos = {}) => {
    const it = document.createElement('div'); it.className = 'grid-stack-item'; it.setAttribute('gs-id', k + '-' + Math.random().toString(36).slice(2, 6));
    it.setAttribute('gs-w', pos.w ?? CAT[k].w); it.setAttribute('gs-h', pos.h ?? CAT[k].h); if (pos.x != null) it.setAttribute('gs-x', pos.x); if (pos.y != null) it.setAttribute('gs-y', pos.y);
    it.innerHTML = `<div class="grid-stack-item-content"><div class="panel nx-il-height-100 nx-il-overflow-auto" data-k="${k}"><b>${esc(CAT[k].t)}</b><div class="nx-il-margin-top-6px">${CAT[k].body(ctx)}</div></div></div>`;
    grid.el.append(it); return grid.makeWidget(it);
  };
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(grid.save(false).map((n) => ({ k: String(n.id).split('-')[0], x: n.x, y: n.y, w: n.w, h: n.h })))); } catch { /* нет хранилища */ } };
  let lay; try { lay = JSON.parse(localStorage.getItem(KEY)); } catch { /* пусто */ }
  (Array.isArray(lay) && lay.length ? lay : ['health', 'mood', 'scene', 'clock'].map((k, i) => ({ k, x: (i % 4) * 3, y: 0 }))).forEach((n) => CAT[n.k] && mk(n.k, n));
  grid.on('change added removed', save);
  const ac = new AbortController();
  el.addEventListener('click', (e) => { const a = e.target.closest('[data-add]'); if (a) mk(a.dataset.add); if (e.target.closest('[data-reset]')) { localStorage.removeItem(KEY); grid.removeAll(); ['health', 'mood', 'scene', 'clock'].forEach((k, i) => mk(k, { x: i * 3, y: 0 })); save(); } }, { signal: ac.signal });
  const tick = () => { el.querySelectorAll('[data-live=clock]').forEach((n) => (n.textContent = new Date().toLocaleTimeString('ru-RU'))); const s = ctx.scene; if (s?.ok) el.querySelectorAll('[data-live=scene]').forEach((n) => (n.textContent = `${s.level} · ${s.fps || '—'} к/с · ${s.cue}`)); };
  tick(); const t = setInterval(tick, 1000);
  return () => { clearInterval(t); ac.abort(); grid.destroy(false); };
}
