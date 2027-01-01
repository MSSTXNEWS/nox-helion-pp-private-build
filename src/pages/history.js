/* NOX · История, закладки, «продолжить просмотр» (3.3.7: chat-history, bookmarks-continue-watching, media-watch-history, archive-import).
   Всё локально (Dexie v3: bookmarks, watch + чтение уже имеющихся локальных данных: чаты, заметки, документы, книги, треки, схемы, холсты). Поиск — Fuse.js 7.
   Экспорт/импорт — только формат nox_history (строгая проверка полей, ссылки только http/https); сторонние архивы (чужие форматы) НЕ импортируются — HOLD, нет разрешённых источников.
   Серверное хранилище тредов чата сюда не подмешивается (только то, что лежит в этом браузере). */
import { need } from '../lib/need.js';
import * as tb from '../kits/tb.js';
import Fuse from '../../vendor/fuse.mjs';
import { db, esc, uid, toastUndo, loadScript } from '../lib/db.js';
const J = (k) => { try { return JSON.parse(localStorage.getItem(k) || '[]'); } catch { return []; } };
const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const okUrl = (u) => { try { return ['http:', 'https:'].includes(new URL(u).protocol); } catch { return false; } };

/* Импорт стандартных форматов (локально, без сети): Netscape-HTML (экспорт закладок Chrome/Firefox/Safari/Edge), Firefox JSON-бэкап, OPML, CSV/TSV (Papaparse 5, vendor), список ссылок .txt.
   Только закладки (url+title); только http(s); не более 5000 записей и 5 МБ; HTML разбирается DOMParser (скрипты не исполняются). */
const MAXN = 5000;
const clean = (u, t) => { u = String(u || '').trim(); if (!okUrl(u)) return null; let h = ''; try { h = new URL(u).host; } catch { return null; } return { url: u, title: String(t || '').trim().slice(0, 200) || h }; };
function fromNetscape(txt) { const d = new DOMParser().parseFromString(txt, 'text/html'); return [...d.querySelectorAll('a[href]')].map((a) => clean(a.getAttribute('href'), a.textContent)); }
function fromFirefox(o) { const out = []; (function w(n) { if (!n || out.length > MAXN) return; if (n.uri && n.type !== 'text/x-moz-place-separator') out.push(clean(n.uri, n.title)); (n.children || []).forEach(w); })(o); return out; }
function fromOpml(txt) { const d = new DOMParser().parseFromString(txt, 'text/xml'); return [...d.querySelectorAll('outline')].map((o) => clean(o.getAttribute('htmlUrl') || o.getAttribute('url') || o.getAttribute('xmlUrl'), o.getAttribute('title') || o.getAttribute('text'))); }
async function fromCsv(txt) { await loadScript('./vendor/papaparse/papaparse.min.js'); const r = window.Papa.parse(txt, { header: true, skipEmptyLines: true, transformHeader: (h) => h.trim().toLowerCase() }), f = r.meta.fields || [], uk = f.find((x) => ['url', 'uri', 'link', 'href', 'address', 'ссылка'].includes(x)), tk = f.find((x) => ['title', 'name', 'название', 'description'].includes(x));
  if (!uk) { const r2 = window.Papa.parse(txt, { skipEmptyLines: true }); return r2.data.map((row) => clean(row.find((c) => okUrl(String(c).trim())), row.find((c) => c && !okUrl(String(c).trim())))); } return r.data.map((row) => clean(row[uk], tk && row[tk])); }
export async function parseArchive(name, txt) {
  if (txt.length > 5e6) throw new Error('файл больше 5 МБ');
  const t = txt.replace(/^﻿/, '').trimStart(); let kind, rows;
  if (t[0] === '{' || t[0] === '[') { const o = JSON.parse(t); if (o?.nox_history === 1) return { kind: 'nox_history', o };
    if (o?.root === 'placesRoot' || o?.type === 'text/x-moz-place-container') { kind = 'Firefox JSON'; rows = fromFirefox(o); } else throw new Error('JSON неизвестного формата (ожидается nox_history или бэкап закладок Firefox)'); }
  else if (/<!DOCTYPE\s+NETSCAPE-Bookmark-file|<DL>/i.test(t.slice(0, 2000))) { kind = 'Netscape HTML (браузерные закладки)'; rows = fromNetscape(t); }
  else if (/<opml[\s>]/i.test(t.slice(0, 2000))) { kind = 'OPML'; rows = fromOpml(t); }
  else if (/\.(csv|tsv)$/i.test(name) || /^[^\n]*[,;\t][^\n]*\n/.test(t)) { kind = 'CSV/TSV'; rows = await fromCsv(t); }
  else if (/^https?:\/\//im.test(t)) { kind = 'список ссылок'; rows = t.split(/\r?\n/).map((l) => clean(l.split(/\s+/)[0], l.split(/\s+/).slice(1).join(' '))); }
  else throw new Error('формат не распознан (поддержано: nox_history, Netscape HTML, Firefox JSON, OPML, CSV/TSV, список ссылок)');
  const seen = new Set(), items = []; for (const r of rows) if (r && !seen.has(r.url) && items.length < MAXN) { seen.add(r.url); items.push(r); } return { kind, items, skipped: rows.length - items.length }; }
export async function mount(el) {
  await tb.ready(el);
  el.innerHTML = tb.reskin(`<div class="page"><div class="page-h"><h1>История и закладки</h1><nox-state status="LIVE" reason="только то, что хранится в этом браузере" source="Dexie · localStorage"></nox-state></div>
  <section class="panel"><h2 style="font-size:17px">Продолжить просмотр</h2><div id="hsW"></div></section>
  <section class="panel" style="margin-top:14px"><h2 style="font-size:17px">Лента по датам</h2><div id="hsL" class="hs-tl"></div><p class="dim" id="hsLn" role="status"></p></section>
  <section class="panel" style="margin-top:14px"><h2 style="font-size:17px">Закладки</h2><div class="wow-bar"><wa-input id="hsU" label="Ссылка" placeholder="https://…" style="flex:1;min-width:220px" aria-label="Ссылка"></wa-input><wa-input id="hsT" label="Название" placeholder="Название" style="min-width:160px" aria-label="Название"></wa-input><wa-button id="hsAdd" variant="brand">Добавить</wa-button></div><ul id="hsB" class="hs-tiles"></ul></section>
  <section class="panel" style="margin-top:14px"><h2 style="font-size:17px">Поиск по всему локальному</h2><wa-input id="hsQ" label="Поиск" placeholder="Чаты, заметки, документы, книги, треки, схемы, закладки…" clearable aria-label="Поиск"></wa-input><ol id="hsR" style="margin:8px 0 0;padding-left:20px"></ol></section>
  <section class="panel" style="margin-top:14px"><h2 style="font-size:17px">Экспорт / импорт</h2><div class="wow-bar"><wa-button id="hsExp">Экспорт JSON</wa-button><wa-button id="hsImp" appearance="outlined">Импорт файла…</wa-button><input type="file" id="hsF" accept=".json,.html,.htm,.opml,.xml,.csv,.tsv,.txt,application/json,text/html,text/csv,text/plain" hidden aria-label="Файл импорта"></div><p class="mono dim" id="hsM" role="status" aria-live="polite"></p>
   <nox-state status="LIVE" reason="импорт: nox_history, закладки браузера (Netscape HTML), Firefox JSON, OPML, CSV/TSV, список ссылок. HOLD: архивы чатов (ChatGPT/Telegram) и истории просмотров — нет утверждённых парсеров" source="inventory 3.3.7 · Papaparse"></nox-state></section></div>`);
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#hsM').textContent = t);
  async function paint() {
    const W = await db.watch.orderBy('ts').reverse().toArray();
    $('#hsW').innerHTML = W.length ? `<ul class="hs-shelf">${W.map((w) => `<li><i style="--p:${w.dur ? Math.round(w.pos / w.dur * 100) : 0}%"></i><b>${esc(w.title)}</b><span class="dim mono">${fmt(w.pos)} / ${fmt(w.dur || 0)}${w.dur ? ` · ${Math.round(w.pos / w.dur * 100)}%` : ''}</span><span class="sp"></span>${w.url ? `<wa-button size="s" data-open="${esc(w.key)}">Продолжить</wa-button>` : '<span class="dim">локальный файл: откройте его снова в Кинотеатре — позиция вернётся</span>'}<wa-button size="s" appearance="outlined" data-wdel="${esc(w.key)}">Удалить</wa-button></li>`).join('')}</ul>` : '<p class="dim">Пока ничего не смотрели: позиция сохраняется, когда вы смотрите видео в Кинотеатре.</p>';
    const B = await db.bookmarks.orderBy('addedAt').reverse().toArray();
    $('#hsB').innerHTML = B.length ? B.map((b) => `<li><a href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">${esc(b.title)}</a><span class="dim mono">${esc(new URL(b.url).host)}</span><span class="sp"></span><wa-button size="s" appearance="outlined" data-bdel="${b.id}">Удалить</wa-button></li>`).join('') : '<li class="dim">закладок нет</li>';
    await timeline();
  }
  /* лента по датам — vis-timeline: только записи с настоящей датой из этого браузера */
  let tl = null, ds = null;
  async function timeline() {
    if (!document.getElementById('vis-css')) for (const [id, h] of [['vis-css', '../../vendor/vis-timeline/vis-timeline-graph2d.min.css'], ['hs-css', './pk/history.css']]) { const l = document.createElement('link'); l.id = id; l.rel = 'stylesheet'; l.href = new URL(h, import.meta.url).href; document.head.append(l); }
    await loadScript('./vendor/vis-timeline/vis-timeline-graph2d.min.js'); if (ac.signal.aborted) return;
    const rows = (await corpus()).filter((x) => x.ts), now = Date.now();
    const items = rows.slice(0, 600).map((x, id) => ({ id, group: x.k, start: new Date(x.ts), content: esc(String(x.t).slice(0, 40)), title: esc(String(x.t).slice(0, 200)), type: 'box' }));
    const groups = [...new Set(items.map((i) => i.group))].map((g) => ({ id: g, content: g }));
    if (!groups.length) groups.push({ id: '—', content: 'записи' });
    $('#hsLn').textContent = items.length ? `записей на ленте: ${items.length}` : 'Нет данных';
    if (tl) { tl.setGroups(groups); tl.setItems(items); return; }
    tl = new window.vis.Timeline($('#hsL'), items, groups, { locale: 'ru', height: 260, stack: true, verticalScroll: true, orientation: 'top', start: new Date(now - 13 * 864e5), end: new Date(now + 864e5), zoomMin: 36e5, zoomMax: 5 * 365 * 864e5 });
    ac.signal.addEventListener('abort', () => tl.destroy());
  }
  async function corpus() {
    const [docs, books, tracks, graphs, canv, B, W] = await Promise.all([db.docs.toArray(), db.books.toArray(), db.tracks.toArray(), db.graphs.toArray(), db.canvases.toArray(), db.bookmarks.toArray(), db.watch.toArray()]);
    return [...J('nox.chat.threads').map((x) => ({ k: 'чат', t: x.title, ts: x.ts, to: '#/chat' })), ...J('nox.notes').map((x) => ({ k: 'заметка', t: x.t, ts: x.ts, to: '#/notes' })), ...docs.map((x) => ({ k: 'документ', t: x.title, ts: x.updatedAt, to: '#/editor' })),
      ...books.map((x) => ({ k: 'книга', t: x.title, ts: x.addedAt, to: '#/books' })), ...tracks.map((x) => ({ k: 'трек', t: x.title, ts: x.addedAt, to: '#/music' })), ...graphs.map((x) => ({ k: 'схема', t: x.title, ts: x.updatedAt, to: '#/constructor' })), ...canv.map((x) => ({ k: 'холст', t: x.title, ts: x.updatedAt, to: '#/draw' })),
      ...B.map((x) => ({ k: 'закладка', t: x.title + ' ' + x.url, ts: x.addedAt, to: x.url, ext: true })), ...W.map((x) => ({ k: 'просмотр', t: x.title, ts: x.ts, to: '#/cinema' }))].filter((x) => x.t);
  }
  async function search() { const q = ($('#hsQ').value || '').trim(), ul = $('#hsR'); ul.innerHTML = ''; if (q.length < 2) return; const f = new Fuse(await corpus(), { keys: ['t'], threshold: .35, ignoreLocation: true }), r = f.search(q, { limit: 30 });
    ul.innerHTML = r.length ? r.map(({ item: i }) => `<li><a href="${esc(i.to)}" ${i.ext ? 'target="_blank" rel="noopener noreferrer"' : ''}><b>${esc(String(i.t).slice(0, 90))}</b></a> <span class="dim">· ${i.k}${i.ts ? ' · ' + new Date(i.ts).toLocaleDateString('ru') : ''}</span></li>`).join('') : '<li class="dim">ничего не найдено</li>'; }
  on($('#hsAdd'), 'click', async () => { const u = ($('#hsU').value || '').trim(); if (!okUrl(u)) return need($('#hsU'), 'Введите ссылку, начинающуюся с http:// или https://'), msg('FAIL: нужна ссылка http(s)://…'); await db.bookmarks.put({ id: uid(), url: u, title: ($('#hsT').value || '').trim() || new URL(u).host, addedAt: Date.now() }); $('#hsU').value = $('#hsT').value = ''; msg('добавлено'); paint(); });
  on(el, 'click', async (e) => { const o = e.target.closest('[data-open]'), wd = e.target.closest('[data-wdel]'), bd = e.target.closest('[data-bdel]');
    if (o) { sessionStorage.setItem('nox.cinema.open', o.dataset.open); location.hash = '#/cinema'; }
    if (wd) { const w = await db.watch.get(wd.dataset.wdel); await db.watch.delete(w.key); paint(); toastUndo('Запись просмотра удалена', async () => { await db.watch.put(w); paint(); }); }
    if (bd) { const b = await db.bookmarks.get(bd.dataset.bdel); await db.bookmarks.delete(b.id); paint(); toastUndo('Закладка удалена', async () => { await db.bookmarks.put(b); paint(); }); } });
  on($('#hsQ'), 'input', search);
  on($('#hsExp'), 'click', async () => { const o = { nox_history: 1, exportedAt: new Date().toISOString(), bookmarks: await db.bookmarks.toArray(), watch: await db.watch.toArray(), index: (await corpus()).map(({ k, t, ts }) => ({ k, t, ts })) }; const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(o, null, 2)], { type: 'application/json' })); a.download = 'nox-history.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); msg('экспортировано'); });
  on($('#hsImp'), 'click', () => $('#hsF').click());
  on($('#hsF'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const r = await parseArchive(f.name, await f.text()); let nb = 0, nw = 0;
    if (r.kind === 'nox_history') { const o = r.o;
      for (const b of Array.isArray(o.bookmarks) ? o.bookmarks : []) if (typeof b?.url === 'string' && okUrl(b.url) && typeof b.title === 'string') { await db.bookmarks.put({ id: String(b.id || uid()).slice(0, 64), url: b.url, title: b.title.slice(0, 200), addedAt: Number(b.addedAt) || Date.now() }); nb++; }
      for (const w of Array.isArray(o.watch) ? o.watch : []) if (typeof w?.key === 'string' && typeof w.title === 'string' && Number.isFinite(w.pos) && w.pos >= 0) { await db.watch.put({ key: w.key.slice(0, 500), title: w.title.slice(0, 200), url: okUrl(w.url) ? w.url : '', pos: w.pos, dur: Number.isFinite(w.dur) ? w.dur : 0, ts: Number(w.ts) || Date.now() }); nw++; }
      msg(`nox_history: закладок ${nb}, просмотров ${nw}`); }
    else { const have = new Set((await db.bookmarks.toArray()).map((b) => b.url)); for (const i of r.items) if (!have.has(i.url)) { await db.bookmarks.put({ id: uid(), url: i.url, title: i.title, addedAt: Date.now() }); nb++; }
      msg(`${r.kind}: добавлено закладок ${nb}, уже были/дубли ${r.items.length - nb + r.skipped}`); }
    paint(); } catch (err) { msg('FAIL: ' + err.message); } });
  await paint(); return () => ac.abort();
}
