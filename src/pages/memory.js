/* W8-27/28/29: #/memory 2.0 — таблица фактов (закрепить/забыть/исправить), граф, «что NOX знает обо мне», «Запомнить». Серверная часть — HOLD; локальная — Dexie 'nox-mem' с явной пометкой «этот браузер». */
import * as tb from '../kits/tb.js';
import * as facts from '../kits/facts.js';
import { NoxConsent } from '../components/nox-consent.js';
import { call } from '../api.js';
import { db, loadScript } from '../lib/db.js';
import { mdb, remember, serverFacts, LSj, undo10, esc, fmtT, ago } from '../mem/store.js';
import Fuse from '../../vendor/fuse.mjs';
const NA = (why) => `<span class="text-secondary" title="${esc(why)}">н/д</span>`;
const LSKEYS = [['nox.chat.threads', 'Диалоги (список)'], ['nox.notes', 'Заметки'], ['nox.fav', 'Избранное'], ['nox.artifacts', 'Артефакты'], ['nox.journal', 'Журнал действий']];
const TABLES = [[db, 'docs', 'Документы редактора'], [db, 'canvases', 'Холсты'], [db, 'tracks', 'Треки'], [db, 'books', 'Книги'], [db, 'bookmarks', 'Закладки'], [mdb, 'facts', 'Локальные факты Памяти'], [mdb, 'projects', 'Проекты'], [mdb, 'reminders', 'Напоминания']];
export async function inventory() {
  const rows = LSKEYS.map(([k, t]) => ({ id: 'ls:' + k, title: t, n: (LSj(k, []) || []).length, ls: k }));
  for (const [d, n, t] of TABLES) rows.push({ id: 'db:' + n, title: t, n: await d[n].count().catch(() => 0), d, tn: n });
  const b = await db.boards.get('main').catch(() => null); rows.push({ id: 'db:boards', title: 'Карточки доски', n: (b?.cols || []).reduce((s, c) => s + c.cards.length, 0), board: true });
  return rows;
}
export async function erase(row) {
  let snap; const dc = () => dispatchEvent(new CustomEvent('nox:mem-changed'));
  await NoxConsent.ask({ category: 'delete', title: `Стереть локально: ${row.title}`, preview: `Будет удалено записей: ${row.n} — только в ЭТОМ браузере. Сервер NOX не затрагивается.\nОтмена доступна 10 секунд после.`, execute: async () => {
    if (row.ls) { snap = localStorage.getItem(row.ls); localStorage.removeItem(row.ls); } else if (row.board) { snap = await db.boards.get('main'); await db.boards.delete('main'); } else { snap = await row.d[row.tn].toArray(); await row.d[row.tn].clear(); }
    undo10(`Стёрто: ${row.title}`, async () => { if (row.ls) localStorage.setItem(row.ls, snap); else if (row.board) await db.boards.put(snap); else await row.d[row.tn].bulkPut(snap); dc(); }); dc(); return { erased: row.n }; } });
}
export async function exportAll(kind, SF) {
  const inv = await inventory(), out = { exportedAt: new Date().toISOString(), scope: 'этот браузер' + (SF.items ? ' + сервер (факты)' : ''), counts: Object.fromEntries(inv.map((r) => [r.title, r.n])), localFacts: await mdb.facts.toArray(), projects: await mdb.projects.toArray(), reminders: await mdb.reminders.toArray(), notes: LSj('nox.notes', []), favorites: LSj('nox.fav', []), threads: LSj('nox.chat.threads', []).map((t) => ({ id: t.id, title: t.title, project: t.project, ts: t.ts })), serverFacts: SF.items || { status: SF.cls?.status, reason: SF.cls?.reason } };
  const txt = kind === 'json' ? JSON.stringify(out, null, 2) : `# Что NOX знает обо мне\n\nЭкспорт: ${out.exportedAt} · область: ${out.scope}\n\n## Объём\n${inv.map((r) => `- ${r.title}: ${r.n}`).join('\n')}\n\n## Локальные факты\n${out.localFacts.map((f) => `- ${f.text} _(источник: ${f.source}, ${fmtT(f.ts)})_`).join('\n') || '_нет_'}\n\n## Серверные факты\n${Array.isArray(out.serverFacts) ? out.serverFacts.map((f) => `- ${f.text}`).join('\n') : `_${out.serverFacts.status}: ${out.serverFacts.reason}_`}\n\n## Проекты\n${out.projects.map((p) => `- ${p.name}`).join('\n') || '_нет_'}\n`;
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], { type: kind === 'json' ? 'application/json' : 'text/markdown' })); a.download = 'nox-vse-obo-mne.' + (kind === 'json' ? 'json' : 'md'); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
export async function mount(el, ctx) {
  if (matchMedia('(min-width: 900px)').matches) return (await import('./pk/memory.js')).mount(el, ctx);
  const ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }); let cy = null, tab = 'graph', q = '', sort = 'ts', SF = { cls: null, items: null };
  el.innerHTML = '<div class="page"><div class="cb"></div></div>'; const cb = el.querySelector('.cb'); await tb.ready(cb);
  cb.innerHTML = tb.header('Память', 'Память 2.0 · факты · откуда знаю · что NOX знает обо мне') + `<div class="page-body mt-0"><div class="container-xl">
    <div class="mb-3 d-flex flex-wrap gap-2 align-items-center" id="mTabs" role="tablist">${[['graph', 'Граф'], ['table', 'Таблица'], ['know', 'Что NOX знает обо мне'], ['add', 'Запомнить']].map(([k, t]) => `<button type="button" role="tab" class="btn btn-sm" data-tab="${k}">${t}</button>`).join('')}<span class="ms-auto" id="mSrv"><nox-state compact></nox-state></span></div>
    <div id="mBody"></div></div></div>`;
  const B = cb.querySelector('#mBody');
  const load = async () => { SF = await serverFacts(); cb.querySelector('#mSrv nox-state').apply(SF.cls); draw(); };
  const all = async () => { const loc = (await mdb.facts.toArray()).map((f) => ({ ...f, core: null, layer: null })); return [...loc, ...(SF.items || [])]; };
  async function drawTable() {
    let rows = await all(); const pinS = (x) => facts.pinned(x.id) || x.pinned ? 1 : 0;
    if (q) rows = new Fuse(rows, { keys: ['text', 'source'], threshold: .4 }).search(q).map((r) => r.item);
    rows.sort((a, b) => pinS(b) - pinS(a) || (sort === 'text' ? a.text.localeCompare(b.text) : (b.ts || 0) - (a.ts || 0)));
    const hold = SF.items ? '' : `<div class="alert alert-warning py-2">Факты с сервера: нет данных. Показаны факты этого браузера.</div>`;
    const tbl = rows.length ? tb.table(['Факт', 'Где', 'Ядро', 'Слой', 'Откуда знаю', 'Свежесть', 'Действия'], rows.map((x) => { const loc = x.where === 'local', pn = pinS(x);
      const act = loc ? `<span class="btn-list flex-nowrap"><button class="btn btn-sm" data-lpin="${x.id}">${pn ? 'открепить' : 'закрепить'}</button><button class="btn btn-sm" data-edit="${x.id}">исправить</button><button class="btn btn-sm btn-outline-danger" data-del="${x.id}">забыть</button></span>` : facts.actions(x.id) + '<span class="small text-secondary ms-1" title="исправление на сервере — HOLD: нет op:update">исправить: HOLD</span>';
      return [`${pn ? '★ ' : ''}${esc(x.text)}`, tb.badge(loc ? 'NA' : 'LIVE', loc ? 'этот браузер' : 'сервер NOX'), x.core ? esc(x.core) : NA('ядро памяти отдаёт сервер'), x.layer ? esc(x.layer) : NA('слой M0–M7 отдаёт сервер'), x.source ? esc(typeof x.source === 'object' ? (x.source.source ?? x.source.kind ?? JSON.stringify(x.source)) : x.source) + (x.ref ? ` · ${esc(x.ref)}` : '') : NA('provenance не передан'), x.ts ? `${esc(fmtT(x.ts))} (${ago(typeof x.ts === 'number' ? x.ts : Date.parse(x.ts))})` : NA('нет метки времени'), act]; })) : tb.empty('Фактов пока нет', 'Ничего не выдумываем: добавьте факт во вкладке «Запомнить» или дождитесь серверной памяти.');
    B.innerHTML = `${hold}<div class="d-flex gap-2 mb-2 flex-wrap"><input class="form-control form-control-sm" style="max-width:320px" id="mQ" placeholder="Поиск по фактам" aria-label="Поиск по фактам" value="${esc(q)}"><select class="form-select form-select-sm" style="max-width:200px" id="mS" aria-label="Сортировка"><option value="ts">по свежести</option><option value="text">по алфавиту</option></select></div>${tbl}`;
    B.querySelector('#mS').value = sort; B.querySelector('#mQ').addEventListener('input', (e) => { q = e.target.value; clearTimeout(drawTable.t); drawTable.t = setTimeout(() => { drawTable().then(() => { const i = B.querySelector('#mQ'); i.focus(); i.setSelectionRange(q.length, q.length); }); }, 200); });
    B.querySelector('#mS').addEventListener('change', (e) => { sort = e.target.value; drawTable(); });
  }
  async function drawGraph() {
    const rows = await all(); /* ref05: круглое поле облака по центру, список узлов слева; без фактов узлы не рисуются */
    const frame = (inner) => `<div class="m05"><aside class="m05-list" aria-label="Узлы">${rows.length ? rows.slice(0, 40).map((x) => `<div>${esc(x.text.slice(0, 48))}</div>`).join('') : '<div>Узлов нет</div>'}</aside><div class="m05-f">${inner}</div></div>`;
    if (!rows.length) { B.innerHTML = frame('<svg viewBox="-110 -110 220 220" aria-hidden="true"><g fill="none" stroke="#e0a04a" stroke-opacity=".35"><circle r="100"/><circle r="72" stroke-dasharray="2 5"/><circle r="40"/><path d="M-108 0H108M0-108V108" stroke-opacity=".15"/></g></svg><p><b>Нет данных</b><br>Граф «факт ↔ источник» не рисуется без реальных фактов.</p>'); return; }
    B.innerHTML = frame('<div id="mG"></div>') + '<div class="small text-secondary mt-2">Узлы — только реальные факты и их источники. Размер — закреплён/нет, прозрачность ребра — свежесть. Связи «факт↔диалог» появятся с серверным provenance.</div>';
    await loadScript('./vendor/cytoscape/cytoscape.min.js'); const els = [], seen = new Set(), now = Date.now();
    rows.forEach((x) => { els.push({ data: { id: 'f' + x.id, label: x.text.slice(0, 28), k: 'f', pin: facts.pinned(x.id) || x.pinned ? 1 : 0 } }); const s = x.source ? String(typeof x.source === 'object' ? (x.source.source ?? x.source.kind ?? 'источник') : x.source) : null;
      if (s) { if (!seen.has(s)) { seen.add(s); els.push({ data: { id: 's' + s, label: s.slice(0, 24), k: 's' } }); } const t = typeof x.ts === 'number' ? x.ts : Date.parse(x.ts) || now; els.push({ data: { id: 'e' + x.id, source: 'f' + x.id, target: 's' + s, op: Math.max(.25, 1 - (now - t) / 6048e5) } }); } });
    /* Cytoscape в headless-режиме (только раскладка) + SVG-рендер: не плодим canvas (лимит ≤2 на странице) */
    cy = window.cytoscape({ headless: true, styleEnabled: false, elements: els }); cy.layout({ name: 'cose', animate: false, boundingBox: { x1: 0, y1: 0, w: 800, h: 420 } }).run();
    const P = {}; cy.nodes().forEach((n) => { P[n.id()] = n.position(); }); const xs = Object.values(P).map((q) => q.x), ys = Object.values(P).map((q) => q.y), x0 = Math.min(...xs) - 60, y0 = Math.min(...ys) - 30, W = Math.max(...xs) - x0 + 60, H = Math.max(...ys) - y0 + 40;
    B.querySelector('#mG').innerHTML = `<svg viewBox="${x0} ${y0} ${W || 100} ${H || 100}" width="100%" height="100%" role="img" aria-label="Граф фактов и источников">${els.filter((e) => e.data.source).map((e) => `<line x1="${P[e.data.source].x}" y1="${P[e.data.source].y}" x2="${P[e.data.target].x}" y2="${P[e.data.target].y}" stroke="#888" stroke-opacity="${e.data.op}" stroke-width="1.5"/>`).join('')}${els.filter((e) => !e.data.source).map((e) => { const q = P[e.data.id], f = e.data.k === 'f'; return `<g><${f ? 'circle' : 'rect'} ${f ? `cx="${q.x}" cy="${q.y}" r="${e.data.pin ? 12 : 8}"` : `x="${q.x - 10}" y="${q.y - 7}" width="20" height="14" rx="3"`} fill="${f ? '#7aa2ff' : '#e0a040'}"/><text x="${q.x}" y="${q.y + 24}" font-size="10" fill="#ddd" text-anchor="middle">${esc(e.data.label)}</text></g>`; }).join('')}</svg>`;
  }
  async function drawKnow() {
    const inv = await inventory(), sf = SF.items ? SF.items.length : null;
    B.innerHTML = `<div class="row row-cards"><div class="col-lg-7">${tb.card('Этот браузер', 'локально · IndexedDB / localStorage', tb.table(['Категория', 'Записей', ''], inv.map((r) => [esc(r.title), String(r.n), r.n ? `<button class="btn btn-sm btn-outline-danger" data-erase="${r.id}">стереть локально</button>` : NA('пусто')])), { actions: tb.badge('NA', 'этот браузер') })}</div>
      <div class="col-lg-5">${tb.card('Сервер NOX', 'POST /memory/api op:list', sf != null ? `<p>Фактов на сервере: <b>${sf}</b></p>` : `<p>Серверная память: <b>${esc(SF.cls?.status || '…')}</b>. ${esc(SF.cls?.reason || '')}</p><p class="small text-secondary mb-0">Забыть категорию на сервере — HOLD: нет op:forget_category. Подписи «этот браузер» и «сервер NOX» не смешиваются.</p>`, { actions: tb.badge(sf != null ? 'LIVE' : 'HOLD', sf != null ? 'сервер' : 'HOLD') })}
      <div class="mt-3">${tb.card('Экспорт «всё обо мне»', 'JSON + Markdown', '<p class="small text-secondary">Локальные данные этого браузера' + (sf != null ? ' и серверные факты' : '; серверная часть — HOLD') + '.</p><div class="btn-list"><button class="btn btn-sm" data-exp="json">JSON</button><button class="btn btn-sm" data-exp="md">Markdown</button></div>')}</div></div></div>`;
  }
  function drawAdd() {
    B.innerHTML = tb.card('Запомнить', 'LINK-21 · consent · квитанция только от сервера', `<div class="mb-2"><label class="form-label" for="aT">Факт</label><textarea class="form-control" id="aT" rows="3" placeholder="Например: предпочитаю краткие ответы"></textarea></div><div class="mb-2"><label class="form-label" for="aS">Откуда (провенанс)</label><input class="form-control" id="aS" value="вручную"></div>
      <div class="mb-2" role="radiogroup" aria-label="Куда"><label class="form-check"><input class="form-check-input" type="radio" name="aW" value="server" checked><span class="form-check-label">На сервер NOX (POST /memory/api op:add) — сейчас ${esc(SF.cls?.status || '…')}${SF.cls?.status === 'LIVE' ? '' : ': запись не пройдёт, локальной копии НЕ будет'}</span></label><label class="form-check"><input class="form-check-input" type="radio" name="aW" value="local"><span class="form-check-label">Только в этом браузере (локально, не серверная память)</span></label></div><button class="btn btn-primary" id="aGo">Запомнить</button> <span id="aM" class="small text-secondary" role="status"></span>`);
    B.querySelector('#aGo').addEventListener('click', async () => { const m = B.querySelector('#aM'); try { const r = await remember({ text: B.querySelector('#aT').value, source: B.querySelector('#aS').value, target: B.querySelector('input[name=aW]:checked').value }); m.textContent = r.ok ? (r.where === 'local' ? 'Запомнено локально (этот браузер).' : 'Записано на сервере.') : (r.reason || 'Не записано (HOLD или отмена).'); if (r.ok) B.querySelector('#aT').value = ''; } catch (e) { m.textContent = 'Не записано: ' + e.message; } });
  }
  function draw() { cb.querySelectorAll('[data-tab]').forEach((b) => { b.className = 'btn btn-sm ' + (b.dataset.tab === tab ? 'btn-primary' : ''); b.setAttribute('aria-selected', b.dataset.tab === tab); }); cy?.destroy(); cy = null; ({ table: drawTable, graph: drawGraph, know: drawKnow, add: drawAdd })[tab](); }
  on(cb, 'click', async (e) => {
    const t = e.target.closest('[data-tab]'); if (t) { tab = t.dataset.tab; draw(); return; }
    const p = e.target.closest("[data-lpin]"), d = e.target.closest('[data-del]'), ed = e.target.closest('[data-edit]'), er = e.target.closest('[data-erase]'), ex = e.target.closest('[data-exp]');
    if (p) { const f = await mdb.facts.get(p.dataset.lpin), was = f.pinned; await mdb.facts.update(f.id, { pinned: was ? 0 : 1 }); undo10(was ? 'Откреплён' : 'Закреплён (локально)', async () => { await mdb.facts.update(f.id, { pinned: was }); draw(); }); draw(); }
    if (d) { const f = await mdb.facts.get(d.dataset.del); await mdb.facts.delete(f.id); undo10('Локальный факт забыт', async () => { await mdb.facts.put(f); draw(); }); draw(); }
    if (ed) { const f = await mdb.facts.get(ed.dataset.edit), v = prompt('Исправить факт', f.text); if (v && v.trim() && v !== f.text) { await mdb.facts.update(f.id, { text: v.trim(), ts: Date.now() }); undo10('Факт исправлен', async () => { await mdb.facts.put(f); draw(); }); draw(); } }
    if (er) { const inv = await inventory(); const row = inv.find((r) => r.id === er.dataset.erase); if (row) { await erase(row); drawKnow(); } }
    if (ex) exportAll(ex.dataset.exp, SF);
  });
  facts.bind(cb, () => draw()); on(window, 'nox:mem-changed', () => draw());
  draw(); load();
  return () => { ac.abort(); cy?.destroy(); };
}
