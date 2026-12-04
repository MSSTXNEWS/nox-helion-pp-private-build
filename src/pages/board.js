/* NOX · Доска (T3): Atlassian pragmatic-drag-and-drop 4 (Apache-2.0, vendor/pdnd, бандл esbuild: element-adapter + closest-edge) вместо Sortable.
   V1: локальная канбан-доска в IndexedDB (Dexie), 3 колонки, карточки создаются пользователем (ничего не выдумано), перетаскивание мышью/пальцем + те же перемещения кнопками «←/→/↑/↓» (клавиатура),
   подсветка места посадки (closest-edge), счётчики, UNDO удаления. V2: пружинная посадка (Motion), фильтр, колонка «Сервер (только чтение)» из /v7/state/act_queue только при LIVE.
   HOLD: POST /v7/act/move (квитанция move, исполняет ACT task_runner) не подключён — перемещения на сервер НЕ уходят и «выполнено на сервере» не показывается. */
import { db, esc, uid, toastUndo, REDUCE, motion } from '../lib/db.js';
import { call } from '../api.js';
import { draggable, dropTargetForElements, monitorForElements, combine, attachClosestEdge, extractClosestEdge } from '../../vendor/pdnd/pdnd.bundle.js';
const COLS = [['todo', 'Очередь'], ['doing', 'В работе'], ['done', 'Готово (локально)']];
export async function mount(el) {
  el.innerHTML = `<div class="page bd"><div class="page-h"><h1>Доска</h1><nox-state status="LIVE" reason="карточки хранятся только в этом браузере (IndexedDB)" source="Dexie · pragmatic-drag-and-drop" compact></nox-state>
    <nox-state status="HOLD" reason="POST /v7/act/move (квитанция move) не подключён: перемещения остаются локальными" source="/v7/act/move" label="move на сервер" compact></nox-state></div>
    <div class="wow-bar"><input id="bdT" class="wow-in" placeholder="Новая карточка…" aria-label="Заголовок карточки" style="flex:1;min-width:180px"><wa-button id="bdAdd" variant="brand">Добавить</wa-button><input id="bdF" class="wow-in" placeholder="Фильтр" aria-label="Фильтр карточек" style="width:160px"></div>
    <div class="bd-tabs" id="bdTabs" role="tablist" aria-label="Колонки доски"></div><div class="bd-cols" id="bdC" tabindex="0" role="region" aria-label="Колонки доски"></div><p id="bdM" class="mono dim" role="status"></p><section class="panel" style="margin-top:14px"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">Очередь сервера (только чтение)</h2><nox-state id="bdS" compact></nox-state><span class="mono dim">GET /v7/state/act_queue</span></div><div id="bdQ"></div></section></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }); const cleanups = [];
  let tab = 0, B = (await db.boards.get('main')) || { id: 'main', cols: COLS.map(([id, t]) => ({ id, title: t, cards: [] })), updatedAt: 0 }, q = '';
  const msg = (t) => ($('#bdM').textContent = t), persist = async () => { B.updatedAt = Date.now(); await db.boards.put(B); };
  const find = (id) => { for (const c of B.cols) { const i = c.cards.findIndex((k) => k.id === id); if (i >= 0) return { c, i, card: c.cards[i] }; } return null; };
  function move(id, toCol, toIdx) { const f = find(id); if (!f) return; const [card] = f.c.cards.splice(f.i, 1); const t = B.cols.find((c) => c.id === toCol); t.cards.splice(Math.max(0, Math.min(toIdx ?? t.cards.length, t.cards.length)), 0, card); persist(); render(id); msg(`«${card.title}» → ${t.title} (локально; на сервер не отправлено — HOLD)`); }
  function render(landed) {
    cleanups.splice(0).forEach((f) => f());
    $('#bdTabs').innerHTML = B.cols.map((c, i) => `<button type="button" role="tab" class="bd-tab" data-i="${i}" aria-selected="${i === tab}">${esc(c.title)} <span class="bd-n">${c.cards.length}</span></button>`).join('');
    $('#bdC').innerHTML = B.cols.map((c) => `<section class="panel bd-col" data-col="${c.id}" aria-label="${esc(c.title)}"><h2>${esc(c.title)} <span class="bd-n">${c.cards.length}</span></h2><div class="bd-cards" data-drop="${c.id}">${c.cards.filter((k) => !q || (k.title + k.note).toLowerCase().includes(q)).map((k) => `<article class="bd-card" data-id="${k.id}" tabindex="0" aria-label="Карточка ${esc(k.title)}"><b>${esc(k.title)}</b>${k.note ? `<p class="dim">${esc(k.note)}</p>` : ''}
      <div class="tl"><wa-button size="s" appearance="plain" data-mv="l" aria-label="Влево" title="Влево">←</wa-button><wa-button size="s" appearance="plain" data-mv="u" aria-label="Выше">↑</wa-button><wa-button size="s" appearance="plain" data-mv="d" aria-label="Ниже">↓</wa-button><wa-button size="s" appearance="plain" data-mv="r" aria-label="Вправо">→</wa-button><wa-button size="s" appearance="plain" data-rm="1" aria-label="Удалить" style="margin-inline-start:auto">✕</wa-button></div></article>`).join('') || '<span class="dim">пусто</span>'}</div></section>`).join('');
    el.querySelectorAll('.bd-col').forEach((colEl) => { const cid = colEl.dataset.col, zone = colEl.querySelector('.bd-cards');
      cleanups.push(dropTargetForElements({ element: zone, getData: () => ({ type: 'col', col: cid }), onDragEnter: () => colEl.setAttribute('data-over', 'true'), onDragLeave: () => colEl.removeAttribute('data-over'), onDrop: () => colEl.removeAttribute('data-over') }));
      colEl.querySelectorAll('.bd-card').forEach((cd) => { const id = cd.dataset.id;
        cleanups.push(combine(draggable({ element: cd, getInitialData: () => ({ type: 'card', id }), onDragStart: () => cd.setAttribute('data-drag', 'true'), onDrop: () => cd.removeAttribute('data-drag') }),
          dropTargetForElements({ element: cd, canDrop: ({ source }) => source.data.id !== id, getData: ({ input, element }) => attachClosestEdge({ type: 'card', id, col: cid }, { input, element, allowedEdges: ['top', 'bottom'] }), onDrag: ({ self }) => { const e = extractClosestEdge(self.data); cd.setAttribute('data-edge', e || ''); }, onDragLeave: () => cd.removeAttribute('data-edge'), onDrop: () => cd.removeAttribute('data-edge') }))); }); });
    if (landed && !REDUCE()) motion().then((M) => { const n = el.querySelector(`.bd-card[data-id="${landed}"]`); n && M?.animate?.(n, { scale: [1.06, 1], y: [-6, 0] }, { type: 'spring', stiffness: 420, damping: 22 }); });
  }
  cleanups.push(monitorForElements({ onDrop: ({ source, location }) => { const t = location.current.dropTargets; if (!t.length) return; const card = t.find((x) => x.data.type === 'card'), col = t.find((x) => x.data.type === 'col'); const id = source.data.id;
    if (card) { const f = find(card.data.id); if (!f) return; const edge = extractClosestEdge(card.data); const src = find(id); let idx = f.i + (edge === 'bottom' ? 1 : 0); if (src && src.c === f.c && src.i < idx) idx--; move(id, f.c.id, idx); } else if (col) move(id, col.data.col); } }));
  // monitor живёт между render(): пересоздаём только элементы, поэтому monitor кладём отдельно
  const mon = cleanups.pop();
  on($('#bdAdd'), 'click', add); on($('#bdT'), 'keydown', (e) => { if (e.key === 'Enter') add(); });
  function add() { const t = $('#bdT').value.trim(); if (!t) return; const card = { id: uid(), title: t, note: '', ts: Date.now() }; B.cols[0].cards.push(card); $('#bdT').value = ''; persist(); render(card.id); msg('добавлено в «Очередь»'); }
  on($('#bdF'), 'input', () => { q = $('#bdF').value.trim().toLowerCase(); render(); });
  on($('#bdC'), 'click', (e) => { const cd = e.target.closest('.bd-card'); if (!cd) return; const id = cd.dataset.id, f = find(id); if (!f) return; const ci = B.cols.indexOf(f.c);
    if (e.target.closest('[data-rm]')) { const bak = { cid: f.c.id, i: f.i, card: f.card }; f.c.cards.splice(f.i, 1); persist(); render(); toastUndo('Карточка удалена.', () => { B.cols.find((c) => c.id === bak.cid).cards.splice(bak.i, 0, bak.card); persist(); render(bak.card.id); }); return; }
    const m = e.target.closest('[data-mv]')?.dataset.mv; if (!m) return;
    if (m === 'l' && ci > 0) move(id, B.cols[ci - 1].id); if (m === 'r' && ci < B.cols.length - 1) move(id, B.cols[ci + 1].id); if (m === 'u' && f.i > 0) move(id, f.c.id, f.i - 1); if (m === 'd' && f.i < f.c.cards.length - 1) move(id, f.c.id, f.i + 1); });
  on($('#bdTabs'), 'click', (e) => { const t = e.target.closest('.bd-tab'); if (!t) return; tab = +t.dataset.i; $('#bdC').children[tab]?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: REDUCE() ? 'auto' : 'smooth' }); $('#bdTabs').querySelectorAll('.bd-tab').forEach((b, i) => b.setAttribute('aria-selected', String(i === tab))); });
  on($('#bdC'), 'scroll', () => { const k = $('#bdC').children[0]; if (!k) return; const i = Math.max(0, Math.min(B.cols.length - 1, Math.round($('#bdC').scrollLeft / (k.offsetWidth + 10)))); if (i !== tab) { tab = i; $('#bdTabs').querySelectorAll('.bd-tab').forEach((b, j) => b.setAttribute('aria-selected', String(j === tab))); } });
  render();
  const r = await call('/v7/state/act_queue'); if (!ac.signal.aborted) { $('#bdS').apply(r.cls); const d = r.cls.status === 'LIVE' ? (r.data?.data ?? r.data) : null, arr = Array.isArray(d) ? d : d?.items || d?.queue;
    $('#bdQ').innerHTML = Array.isArray(arr) ? (arr.length ? `<div class="chips">${arr.slice(0, 30).map((x) => `<span class="cp">${esc(typeof x === 'object' ? JSON.stringify(x).slice(0, 160) : x)}</span>`).join('')}</div>` : '<p class="dim">очередь пуста</p>') : `<p class="hold-note" style="margin:8px 0 0">${esc(r.cls.status)}: ${esc(r.cls.reason || 'формат ответа не распознан — не показываем')}</p>`; }
  return () => { ac.abort(); cleanups.forEach((f) => f()); mon(); };
}
