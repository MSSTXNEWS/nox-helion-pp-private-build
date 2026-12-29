/* NOX · Избранное (T10): закреплённые разделы nox.fav (массив id маршрутов, формат прежний).
   Готовое: Atlassian pragmatic-drag-and-drop (vendor/pdnd, Apache-2.0) — перетаскивание порядка мышью/пальцем; те же перемещения кнопками ↑↓ (клавиатура/a11y).
   Поиск по разделам, группы «Нижняя панель / Верхняя / Палитра», «Открыть», «убрать», очистка с UNDO. Сервер не нужен. */
import { draggable, dropTargetForElements, monitorForElements, combine, attachClosestEdge, extractClosestEdge } from '../../vendor/pdnd/pdnd.bundle.js';
import { ROUTES } from '../routes.js';
import { esc, toastUndo } from '../lib/db.js';
import { useC1 } from './c1.js';
const LS = { g(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const AREA = { dock: 'Нижняя панель', top: 'Верхняя панель', palette: 'Палитра и «Ещё»', logo: 'Прочее' };
export function mount(b, sig, tb) {
  useC1(); let q = '', clean = [];
  const get = () => LS.g('nox.fav', []).filter((id) => ROUTES.some((r) => r.id === id)), put = (a) => LS.s('nox.fav', a);
  b.innerHTML = tb.header('Избранное', 'T10 · локально (nox.fav)') + `<div class="page-body mt-0"><div class="container-xl"><div class="c1-grid" style="grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr))">
    <section class="c1-sec"><div class="c1-bar"><h2 style="margin:0">Закреплённые разделы</h2><span class="grow"></span><button type="button" class="c1-btn" id="fvClr">Очистить</button></div><p class="c1-dim">Порядок: перетащите за ручку ⠿ или кнопками ↑ ↓.</p><ul class="c1-list" id="fvP"></ul></section>
    <section class="c1-sec"><h2>Добавить</h2><input id="fvQ" class="c1-in" style="width:100%" type="search" placeholder="Найти раздел" aria-label="Найти раздел"><div id="fvA" style="margin-top:10px"></div></section></div><p id="fvM" class="c1-dim" role="status" aria-live="polite"></p></div></div>`;
  const $ = (s) => b.querySelector(s), msg = (t) => { $('#fvM').textContent = t; };
  const draw = () => { clean.splice(0).forEach((f) => f());
    const f = get(); $('#fvP').innerHTML = f.map((id, i) => { const r = ROUTES.find((x) => x.id === id); return `<li class="c1-item c1-bar" data-id="${id}" style="flex-wrap:nowrap"><span class="fv-h" aria-hidden="true" style="cursor:grab;touch-action:none;padding:0 6px">⠿</span><a href="#/${r.id}" class="grow" style="min-width:0;overflow-wrap:anywhere">${esc(r.title)}</a><button type="button" class="c1-btn" data-up="${i}" aria-label="Выше: ${esc(r.title)}">↑</button><button type="button" class="c1-btn" data-dn="${i}" aria-label="Ниже: ${esc(r.title)}">↓</button><button type="button" class="c1-btn" data-rm="${id}" aria-label="Убрать: ${esc(r.title)}">✕</button></li>`; }).join('') || '<li>' + tb.empty('Пусто', 'Закрепите разделы кнопкой «★» справа') + '</li>';
    const by = {}; ROUTES.filter((r) => r.id !== 'home' && r.id !== 'search' && r.id !== 'p' && !f.includes(r.id) && (!q || (r.title + ' ' + r.label).toLowerCase().includes(q))).forEach((r) => (by[r.area || 'logo'] ||= []).push(r));
    $('#fvA').innerHTML = Object.keys(AREA).filter((a) => by[a]).map((a) => `<h3 class="c1-dim" style="margin:10px 0 6px">${AREA[a]}</h3><div class="c1-bar">${by[a].map((r) => `<button type="button" class="c1-chip" data-add="${r.id}">★ ${esc(r.label)}</button>`).join('')}</div>`).join('') || `<p class="c1-dim">${q ? 'ничего не найдено' : 'все разделы уже закреплены'}</p>`;
    $('#fvP').querySelectorAll('li[data-id]').forEach((li) => { const id = li.dataset.id;
      clean.push(combine(draggable({ element: li, dragHandle: li.querySelector('.fv-h'), getInitialData: () => ({ id }) }), dropTargetForElements({ element: li, getData: ({ input, element }) => attachClosestEdge({ id }, { input, element, allowedEdges: ['top', 'bottom'] }), onDragEnter: ({ self }) => { li.dataset.edge = extractClosestEdge(self.data); }, onDrag: ({ self }) => { li.dataset.edge = extractClosestEdge(self.data); }, onDragLeave: () => delete li.dataset.edge, onDrop: () => delete li.dataset.edge }))); }); };
  const apply = (fn, text) => { const a = get(); fn(a); put(a); (window.noxFx ? window.noxFx.flip(b, draw) : draw()); if (text) msg(text); };
  clean.push(monitorForElements({ onDrop: ({ source, location }) => { const t = location.current.dropTargets[0]; if (!t) return; const from = source.data.id, to = t.data.id; if (from === to) return; const edge = extractClosestEdge(t.data);
    apply((a) => { a.splice(a.indexOf(from), 1); let i = a.indexOf(to); if (edge === 'bottom') i++; a.splice(i, 0, from); }, 'порядок изменён'); } }));
  const mon = clean.pop();
  /* Каскад 2: палец. pdnd = нативный HTML5 DnD, на тач-экране он не стартует мгновенно, поэтому ручка ⠿ ведёт строку pointer-событиями (touch/pen); мышь остаётся на pdnd */
  let tp = null; const rows = () => [...$('#fvP').querySelectorAll('li[data-id]')], over = (y) => rows().find((r) => { const q = r.getBoundingClientRect(); return y >= q.top && y <= q.bottom; });
  $('#fvP').addEventListener('pointerdown', (e) => { if (e.pointerType === 'mouse' || !e.target.closest('.fv-h')) return; const li = e.target.closest('li[data-id]'); tp = { id: li.dataset.id, li }; li.classList.add('c1-drag'); e.target.setPointerCapture?.(e.pointerId); e.preventDefault(); }, { signal: sig });
  $('#fvP').addEventListener('pointermove', (e) => { if (!tp) return; const r = over(e.clientY); rows().forEach((x) => x.classList.remove('c1-over')); if (r && r !== tp.li) r.classList.add('c1-over'); }, { signal: sig });
  const tpEnd = (e, cancel) => { if (!tp) return; const { id, li } = tp; tp = null; li.classList.remove('c1-drag'); rows().forEach((x) => x.classList.remove('c1-over')); const r = cancel ? null : over(e.clientY); if (!r || r.dataset.id === id) return; const q = r.getBoundingClientRect(), after = e.clientY > q.top + q.height / 2, to = r.dataset.id;
    apply((a) => { a.splice(a.indexOf(id), 1); let i = a.indexOf(to); if (after) i++; a.splice(i, 0, id); }, 'порядок изменён'); };
  $('#fvP').addEventListener('pointerup', (e) => tpEnd(e), { signal: sig }); $('#fvP').addEventListener('pointercancel', (e) => tpEnd(e, true), { signal: sig });
  b.addEventListener('click', (e) => { const t = e.target.closest('[data-add],[data-rm],[data-up],[data-dn]'); if (!t) return; const d = t.dataset;
    if (d.add) apply((a) => a.push(d.add), 'закреплено'); else if (d.rm) apply((a) => a.splice(a.indexOf(d.rm), 1), 'убрано');
    else if (d.up != null && +d.up > 0) apply((a) => { [a[+d.up - 1], a[+d.up]] = [a[+d.up], a[+d.up - 1]]; }); else if (d.dn != null) apply((a) => { const i = +d.dn; if (i < a.length - 1) [a[i + 1], a[i]] = [a[i], a[i + 1]]; }); }, { signal: sig });
  $('#fvQ').addEventListener('input', (e) => { q = e.target.value.trim().toLowerCase(); draw(); }, { signal: sig });
  $('#fvClr').addEventListener('click', () => { const bak = get(); if (!bak.length) return msg('закреплённых нет'); put([]); draw(); toastUndo('Избранное очищено', () => { put(bak); draw(); }); }, { signal: sig });
  sig.addEventListener('abort', () => { clean.forEach((f) => f()); mon(); });
  draw();
}
