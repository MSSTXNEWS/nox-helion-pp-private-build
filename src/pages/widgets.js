/* ВИДЖЕТЫ (B11): сетка GridStack 14 (готовая, vendor/gridstack). Содержимое — только реальные источники; нет данных → «н/д»/HOLD.
   Раскладка хранится локально (nox.widgets.layout). */
import { ws as workspace } from '../kits/ws.js';
import { studioSkin } from '../lib/studio-skin.js';
import { call } from '../api.js';
import { db } from '../lib/db.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const KEY = 'nox.widgets.layout', DEF = ['clock', 'tasks', 'focus', 'notes'];
const CAT = {
  health: { t: 'Тело (health)', w: 3, h: 2, body: () => '<nox-state src="/v7/health" every="20000" label="/v7/health"></nox-state>' },
  mood: { t: 'Настроение', w: 3, h: 2, body: () => '<nox-state src="/v7/state/mood_ui" every="30000" label="mood_ui"></nox-state>' },
  presence: { t: 'Присутствие', w: 3, h: 2, body: () => '<nox-state src="/presence/state" every="30000" label="presence"></nox-state>' },
  queue: { t: 'Очередь задач', w: 3, h: 2, body: () => '<nox-state src="/v7/state/act_queue" every="30000" label="act_queue"></nox-state>' },
  scene: { t: 'Сцена', w: 3, h: 2, body: (c) => `<div class="mono" data-live="scene">${c.scene?.ok ? '' : 'сцена недоступна'}</div>` },
  tasks: { t: 'Задачи с доски', w: 3, h: 2, body: () => '<div class="u-fs22" data-live="tasks">…</div><div class="dim" data-live="tasks-n">карточки доски (локально)</div>' },
  focus: { t: 'Фокус-таймер', w: 3, h: 2, body: () => '<div class="mono u-fs22" data-live="focus">25:00</div><wa-button size="s" data-focus>Старт / сброс</wa-button>' },
  notes: { t: 'Последние заметки', w: 3, h: 2, body: () => '<ul class="dim" data-live="notes"></ul>' },
  clock: { t: 'Время (локально)', w: 3, h: 2, body: () => '<div class="mono u-fs22" data-live="clock"></div>' }
};
let gsP;
const loadGs = () => gsP ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = './vendor/gridstack/gridstack-all.js'; s.onload = () => ok(window.GridStack); s.onerror = () => no(new Error('GridStack не загрузился')); document.head.append(s); });
export async function mount(el, ctx) { 
  if (matchMedia('(min-width: 900px)').matches) {
    if (!document.getElementById('pkNoHud')) document.head.insertAdjacentHTML('beforeend', '<style id="pkNoHud">@media (min-width:900px){#view>.r2-p-widgets{display:none!important}}</style>');
    return (await import('./pk/widgets.js')).mount(el, ctx);
  }
  if (!document.getElementById('gsCss')) { const l = document.createElement('link'); l.id = 'gsCss'; l.rel = 'stylesheet'; l.href = './vendor/gridstack/gridstack.min.css'; document.head.append(l); }
  const W = await workspace(el, { title: 'Виджеты', badges: '<span class="tag-local" id="ws" title="раскладка хранится только в этом браузере">локально · GridStack</span>',
    sideTitle: 'Добавить виджет', side: `<div class="ws-list">${Object.entries(CAT).map(([k, v]) => `<button type="button" class="ws-item" data-add="${k}">${esc(v.t)}</button>`).join('')}</div>`,
    canvas: '<p class="ws-note">Перетаскивайте и меняйте размер. Раскладка хранится только в этом браузере.</p><div class="grid-stack u-h240" id="gs" role="group" aria-label="Виджеты: перетаскивание мышью; расположение хранится в этом браузере"></div>',
    inspTitle: 'Раскладка', insp: '<wa-button size="s" data-reset>Сбросить раскладку</wa-button><p class="ws-note">GridStack 14: 12 колонок, без перекрытий.</p>' });
  let GS; try { GS = await loadGs(); } catch (e) { el.querySelector('#ws').textContent = 'FAIL · GridStack: ' + e.message; return; }
  const grid = GS.init({ column: 12, cellHeight: 70, margin: 8, float: false, animate: !matchMedia('(prefers-reduced-motion: reduce)').matches }, el.querySelector('#gs'));
  const mk = (k, pos = {}) => {
    const it = document.createElement('div'); it.className = 'grid-stack-item'; it.setAttribute('gs-id', k + '-' + Math.random().toString(36).slice(2, 6));
    it.setAttribute('gs-w', pos.w ?? CAT[k].w); it.setAttribute('gs-h', pos.h ?? CAT[k].h); if (pos.x != null) it.setAttribute('gs-x', pos.x); if (pos.y != null) it.setAttribute('gs-y', pos.y);
    it.innerHTML = `<div class="grid-stack-item-content"><div class="panel u-fill" role="region" aria-label="Виджет: ${esc(CAT[k].t)}" tabindex="0" data-k="${k}"><b>${esc(CAT[k].t)}</b><div class="u-mt8">${CAT[k].body(ctx)}</div></div></div>`;
    grid.el.append(it); return grid.makeWidget(it);
  };
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(grid.save(false).map((n) => ({ k: String(n.id).split('-')[0], x: n.x, y: n.y, w: n.w, h: n.h })))); } catch { /* нет хранилища */ } };
  let lay; try { lay = JSON.parse(localStorage.getItem(KEY)); } catch { /* пусто */ }
  (Array.isArray(lay) && lay.length ? lay : DEF.map((k, i) => ({ k, x: (i % 4) * 3, y: 0 }))).forEach((n) => CAT[n.k] && mk(n.k, n));
  grid.on('change added removed', save);
  const ac = new AbortController();
  el.addEventListener('click', (e) => { const a = e.target.closest('[data-add]'); if (a) mk(a.dataset.add); if (e.target.closest('[data-reset]')) { localStorage.removeItem(KEY); grid.removeAll(); DEF.forEach((k, i) => mk(k, { x: i * 3, y: 0 })); save(); } }, { signal: ac.signal });
  let fEnd = 0; el.addEventListener('click', (e) => { if (e.target.closest('[data-focus]')) fEnd = fEnd ? 0 : Date.now() + 25 * 6e4; }, { signal: ac.signal });
  const tick = () => { const fe = el.querySelector('[data-live=focus]'); if (fe) { const m = fEnd ? Math.max(0, fEnd - Date.now()) : 25 * 6e4; fe.textContent = `${String(Math.floor(m / 6e4)).padStart(2, '0')}:${String(Math.floor(m / 1e3) % 60).padStart(2, '0')}`; }
    try { const nl = el.querySelector('[data-live=notes]'); if (nl) { const a = JSON.parse(localStorage.getItem('nox.notes') || '[]').slice(0, 3); nl.innerHTML = a.length ? a.map((n) => `<li>${esc(String(n.t || 'Без названия').slice(0, 40))}</li>`).join('') : '<li>заметок пока нет</li>'; } } catch { /* пусто */ }
    db.boards.get('main').then((B) => { const q = el.querySelector('[data-live=tasks]'); if (!q) return; const c = B?.cols || []; q.textContent = c.reduce((s, x) => s + (x.id === 'done' ? 0 : x.cards.length), 0) + ' в работе'; el.querySelector('[data-live=tasks-n]').textContent = c.length ? c.map((x) => `${x.title}: ${x.cards.length}`).join(' · ') : 'доска пока пуста'; }).catch(() => {});
     el.querySelectorAll('[data-live=clock]').forEach((n) => (n.textContent = new Date().toLocaleTimeString('ru-RU'))); const s = ctx.scene; if (s?.ok) el.querySelectorAll('[data-live=scene]').forEach((n) => (n.textContent = `${s.level} · ${s.fps || '—'} к/с · ${s.cue}`)); };
  tick(); const t = setInterval(tick, 1000);
  return () => { clearInterval(t); ac.abort(); grid.destroy(false); };
}
