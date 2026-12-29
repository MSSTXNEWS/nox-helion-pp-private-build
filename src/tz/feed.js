/* PG15 / ref22: «События» — ленты колонками из реальных источников этого браузера и /v7/state/notify.
   Слева фильтры, по центру колонки, справа квитанция выбранного события с переходом к источнику. */
import { call } from '../api.js';
import { esc, list, at } from './kit.js';

const COLS = [['journal', 'Действия', 'events'], ['server', 'Сервер', 'status'], ['files', 'Файлы', 'downloads'], ['tasks', 'Задачи', 'board'], ['notes', 'Заметки', 'notes']];
const PER = [['', 'за всё время'], ['1', 'сегодня'], ['7', '7 дней']];

export async function mount(b, sig, tb) {
  await tb.ready(b);
  const data = {}, why = {}; let per = '', q = '', off = new Set(), sel = null;
  data.journal = list('nox.journal').map((x) => ({ ts: at(x), title: x.title || x.action || x.cat || 'запись', sub: x.ok === false ? 'не выполнено' : x.ok ? 'выполнено' : '', raw: x, href: 'journal' }));
  data.notes = list('nox.notes').map((x) => ({ ts: at(x), title: String(x.t || '').slice(0, 120), sub: 'заметка', raw: { ts: x.ts, t: x.t }, href: 'notes' }));
  try { const { db } = await import('../lib/db.js'), B = await db.boards.get('main'); data.tasks = (B?.cols || []).flatMap((c) => c.cards.map((k) => ({ ts: k.ts || 0, title: k.title, sub: c.title, raw: k, href: 'board' }))); } catch { data.tasks = []; why.tasks = 'хранилище Доски не открылось'; }
  try { const { pdb1 } = await import('../p1b/db.js'); data.files = (await pdb1.files.toArray()).map((f) => ({ ts: f.ts, title: f.name, sub: 'sha ' + String(f.sha || 'н/д').slice(0, 10), raw: { name: f.name, size: f.size, sha: f.sha, ts: f.ts }, href: 'downloads' })); } catch { data.files = []; why.files = 'журнал файлов не открылся'; }
  data.server = []; why.server = 'запрос…';
  if (sig.aborted) return;
  b.innerHTML = tb.header('События', 'ленты по источникам', '') + `<div class="page-body mt-0"><div class="container-xl"><div class="tz-ev">
    <aside class="panel tz-rail" aria-label="Фильтры"><details open><summary>Фильтры</summary><input type="search" id="evQ" placeholder="Поиск" aria-label="Поиск по событиям"><h2>Период</h2><div class="tz-col">${PER.map(([k, t]) => `<button type="button" data-per="${k}" aria-pressed="${k === ''}">${t}</button>`).join('')}</div><h2>Ленты</h2><div class="tz-col">${COLS.map(([k, t]) => `<button type="button" data-col="${k}" aria-pressed="true">${t}</button>`).join('')}</div><a href="#/journal">Журнал таблицей →</a></details></aside>
    <div class="tz-ev-cols"></div><aside class="panel tz-dock" aria-label="Квитанция" aria-live="polite"></aside></div></div></div>`;
  const host = b.querySelector('.tz-ev-cols'), dock = b.querySelector('.tz-dock');
  if (matchMedia('(max-width:760px)').matches) b.querySelector('.tz-rail details').open = false;
  const rows = (k) => { const min = per === '1' ? new Date().setHours(0, 0, 0, 0) : per ? Date.now() - per * 864e5 : 0; return data[k].filter((x) => (!min || x.ts >= min) && (!q || String(x.title).toLowerCase().includes(q))).sort((a, c) => c.ts - a.ts).slice(0, 40); };
  const draw = () => {
    host.innerHTML = COLS.filter(([k]) => !off.has(k)).map(([k, t]) => { const r = rows(k); return `<section class="panel tz-ev-col"><h2>${t} <span class="dim">${why[k] ? '—' : r.length}</span></h2>${r.length ? r.map((x, i) => `<button type="button" class="tz-ev-i" data-k="${k}" data-i="${i}"><time>${x.ts ? new Date(x.ts).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : 'без даты'}</time><b>${esc(x.title)}</b><small>${esc(x.sub)}</small></button>`).join('') : `<p class="dim">${esc(why[k] ? 'Нет данных: ' + why[k] : 'Пока пусто')}</p>`}</section>`; }).join('') || '<p class="dim">Все ленты выключены.</p>';
    dock.innerHTML = `<h2>Квитанция</h2>${sel ? `<p><b>${esc(sel.title)}</b></p><p class="dim">${sel.ts ? new Date(sel.ts).toLocaleString('ru-RU') : 'без даты'}</p><p class="small">${sel.raw?.receipt ? 'Квитанция: ' + esc(sel.raw.receipt) : 'Серверной квитанции нет: запись локальная.'}</p><pre>${esc(JSON.stringify(sel.raw, null, 1).slice(0, 700))}</pre><a href="#/${sel.href}">Открыть источник →</a>` : '<p class="dim">Нажмите событие в ленте.</p>'}`;
  };
  b.addEventListener('click', (e) => { const p = e.target.closest('[data-per]'), c = e.target.closest('[data-col]'), i = e.target.closest('[data-k]');
    if (p) { per = p.dataset.per; p.parentElement.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === p))); }
    else if (c) { const k = c.dataset.col; off.has(k) ? off.delete(k) : off.add(k); c.setAttribute('aria-pressed', String(!off.has(k))); }
    else if (i) sel = rows(i.dataset.k)[+i.dataset.i]; else return;
    draw(); if (i && matchMedia('(max-width:1100px)').matches) dock.scrollIntoView({ block: 'nearest' }); }, { signal: sig });
  b.querySelector('#evQ').addEventListener('input', (e) => { q = e.target.value.trim().toLowerCase(); draw(); }, { signal: sig });
  draw();
  const r = await call('/v7/state/notify'); if (sig.aborted) return;
  const d = r.cls.status === 'LIVE' ? (r.data?.data ?? r.data) : null, arr = Array.isArray(d) ? d : d?.items || d?.notifications;
  if (Array.isArray(arr)) { delete why.server; data.server = arr.map((x) => ({ ts: at(x), title: x.title || x.text || 'уведомление', sub: x.kind || 'сервер', raw: x, href: 'status' })); } else why.server = r.cls.reason || 'сервер уведомлений не подключён';
  draw();
}
