/* NOX · расширения Резонанса (канон WEB V29.3 №01–18, 05–12, 14–16, 58). Всё локально, на готовом из vendor/ (не CDN):
   KaTeX 0.16 (MIT), Mermaid 11 (MIT), highlight.js 11 (BSD-3) — грузятся лениво, только когда в ответе есть формула/диаграмма/код.
   Ответ не меняется: обогащается только отрисовка (исходный текст остаётся в m.content и в экспорте). Ошибка рендера → показан исходник и причина. */
import { icon } from './icons.js';
import { enhanceCards } from './cards.js';
import { addOpenButtons } from './artifact-panel.js';
import './icons-extra.js';
import { onWorld } from './worlds.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const BASE = new URL('../vendor/', import.meta.url).href;
const LSJ = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const LSW = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } };

/* ---------- тост и журнал действий (WEB 29): запись в nox.journal в формате nox-consent ---------- */
export async function toast(text, variant = 'neutral') {
  let t = document.querySelector('wa-toast#nox-toast'); if (!t) { t = document.createElement('wa-toast'); t.id = 'nox-toast'; t.placement = 'bottom-center'; document.body.append(t); await customElements.whenDefined('wa-toast'); }
  t.create?.(String(text), { variant, duration: 4000 })?.catch?.(() => {}); const l = document.getElementById('live'); if (l) l.textContent = text;
}
export function journal(chat, title, ok, receipt, object) {
  try { const a = LSJ('nox.journal', []); a.push({ ts: Date.now(), cat: 'chat', title, ok, receipt: receipt ?? null, initiator: 'владелец', object: object || chat.cid }); LSW('nox.journal', a.slice(-200)); document.dispatchEvent(new CustomEvent('nox:journal')); } catch { /* журнал недоступен */ }
}

/* ---------- ленивые загрузчики ---------- */
const once = new Map();
const lazy = (key, fn) => { if (!once.has(key)) once.set(key, fn().catch((e) => { once.delete(key); throw e; })); return once.get(key); };
const INL = () => window.__noxLib || {};   /* одиночный preview-файл подкладывает сюда встроенные библиотеки; в боевой сборке пусто */
const loadScript = (src) => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('не загрузился ' + src)); document.head.append(s); });
const loadCss = (href) => new Promise((ok) => { if (document.querySelector(`link[href="${href}"]`)) return ok(); const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; l.onload = ok; l.onerror = ok; document.head.append(l); });
export const loadKatex = () => lazy('katex', async () => { await loadCss(BASE + 'katex/katex.min.css'); await loadScript(BASE + 'katex/katex.min.js'); return window.katex; });
let mmSeq = 0;
/* цвет любого CSS-значения (в т.ч. oklch) → #rrggbb через canvas: Mermaid (khroma) oklch не понимает */
const _cv = document.createElement('canvas'); _cv.width = _cv.height = 1; const _cx = _cv.getContext('2d', { willReadFrequently: true });
const hexOf = (css) => { _cx.clearRect(0, 0, 1, 1); _cx.fillStyle = '#000'; _cx.fillStyle = css; _cx.fillRect(0, 0, 1, 1); const d = _cx.getImageData(0, 0, 1, 1).data; return '#' + [d[0], d[1], d[2]].map((x) => x.toString(16).padStart(2, '0')).join(''); };
/* тема Mermaid из токенов чата (мир + схема + цвет) — одна и та же палитра у карточек, графиков и диаграмм */
export function mermaidTheme() {
  const host = document.querySelector('nox-chat') || document.documentElement; const cs = getComputedStyle(host); const g = (n) => cs.getPropertyValue(n).trim();
  const probe = document.createElement('i'); probe.style.cssText = 'position:fixed;visibility:hidden'; host.append(probe);
  const col = (n, d) => { probe.style.color = ''; probe.style.color = `var(${n})`; const v = getComputedStyle(probe).color; return hexOf(v || d); };
  const v = { text: col('--rz-text', '#eee'), dim: col('--rz-dim', '#aaa'), card: col('--rz-card2', '#222'), acc: col('--nox-accent', '#f90'), acc2: col('--nox-accent-2', '#fa6'), line: col('--rz-line2', '#555'), c: [1, 2, 3, 4, 5, 6].map((i) => col('--rz-c' + i, '#888')) };
  probe.remove(); const light = document.documentElement.dataset.noxScheme === 'light';
  const tv = { darkMode: !light, background: 'transparent', fontFamily: 'inherit', primaryColor: v.card, primaryBorderColor: v.acc, primaryTextColor: v.text, secondaryColor: v.card, secondaryBorderColor: v.acc2, secondaryTextColor: v.text, tertiaryColor: v.card, tertiaryBorderColor: v.line, tertiaryTextColor: v.text,
    lineColor: v.dim, textColor: v.text, mainBkg: v.card, nodeBorder: v.acc, clusterBkg: 'transparent', clusterBorder: v.line, edgeLabelBackground: 'transparent', titleColor: v.text, noteBkgColor: v.card, noteTextColor: v.text, pieStrokeColor: light ? '#ffffff' : '#00000066', pieOuterStrokeColor: 'transparent', pieTitleTextColor: v.text, pieSectionTextColor: light ? '#14110e' : '#14110e', pieLegendTextColor: v.text };
  v.c.forEach((c, i) => { tv['pie' + (i + 1)] = c; tv['cScale' + i] = c; });
  return { startOnLoad: false, securityLevel: 'strict', theme: 'base', themeVariables: tv, fontFamily: 'inherit' };
}
export const loadMermaid = () => lazy('mermaid', async () => { if (!window.mermaid) { if (INL().mermaid) window.mermaid = INL().mermaid; else await loadScript(BASE + 'mermaid/mermaid.min.js'); } window.mermaid.initialize(mermaidTheme()); return window.mermaid; });
/* смена схемы/мира/цвета: переинициализировать тему и перерисовать уже построенные диаграммы из их исходника */
export async function rethemeMermaid() {
  const hosts = [...document.querySelectorAll('.mermaid-host:not(.mm-fail)')]; if (!hosts.length || !window.mermaid) return;
  window.mermaid.initialize(mermaidTheme());
  for (const h of hosts) { const src = h.querySelector('.mm-src code')?.textContent; const out = h.querySelector('.mm-svg'); if (!src || !out) continue;
    try { const id = 'mm' + (++mmSeq) + Date.now().toString(36); const { svg } = await window.mermaid.render(id, src); out.innerHTML = svg; const sv = out.querySelector('svg'); if (sv) { sv.removeAttribute('height'); sv.style.maxWidth = '100%'; sv.style.height = 'auto'; } document.getElementById('d' + id)?.remove(); } catch { /* оставить прежнюю */ } }
}
document.addEventListener('nox:scheme', () => setTimeout(rethemeMermaid, 60)); onWorld(() => setTimeout(rethemeMermaid, 1300));
export const loadHljs = () => lazy('hljs', async () => { if (INL().hljs) return INL().hljs; await loadCss(BASE + 'hljs/theme.css'); return (await import(BASE + 'hljs/hljs.mjs')).default; });

/* ---------- формулы (WEB 10): $$…$$, \[…\], \(…\), $…$ (только если внутри явная математика) ---------- */
const MATH_RE = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|(?<![\\$\w])\$(?=\S)([^$\n]+?)(?<=\S)\$(?![\w$])/g;
const looksMath = (t) => /[\\^_{}=]/.test(t);
async function renderMath(root) {
  const nodes = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (n.parentElement.closest('pre,code,.katex,.mermaid-host,script,style') ? NodeFilter.FILTER_REJECT : /[$\\]/.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT) });
  for (let n; (n = w.nextNode());) nodes.push(n);
  const todo = nodes.filter((n) => { MATH_RE.lastIndex = 0; for (let m; (m = MATH_RE.exec(n.nodeValue));) if (m[4] === undefined || looksMath(m[4])) return true; return false; });
  if (!todo.length) return 0;
  let katex; try { katex = await loadKatex(); } catch (e) { root.dataset.mathError = String(e.message); return 0; }
  let cnt = 0;
  for (const n of todo) {
    const src = n.nodeValue, frag = document.createDocumentFragment(); let last = 0; MATH_RE.lastIndex = 0;
    for (let m; (m = MATH_RE.exec(src));) {
      const tex = m[1] ?? m[2] ?? m[3] ?? m[4], display = m[1] !== undefined || m[2] !== undefined;
      if (m[4] !== undefined && !looksMath(tex)) continue;
      frag.append(src.slice(last, m.index)); const sp = document.createElement(display ? 'div' : 'span'); sp.className = 'math' + (display ? ' math-d' : ''); sp.dataset.tex = tex;
      try { katex.render(tex, sp, { throwOnError: true, displayMode: display, trust: false, output: 'htmlAndMathml' }); cnt++; } catch (e) { sp.className += ' math-err'; sp.textContent = m[0]; sp.title = 'формула не разобрана: ' + String(e.message).slice(0, 120); }
      frag.append(sp); last = m.index + m[0].length;
    }
    frag.append(src.slice(last)); n.replaceWith(frag);
  }
  return cnt;
}

/* ---------- код (WEB 11): подсветка, копирование, перенос строк, сворачивание длинного ---------- */
const HL_LIMIT = 120000;
async function renderCode(root) {
  const pres = [...root.querySelectorAll('pre')].filter((p) => !p.closest('.code-box') && !p.classList.contains('mm-src') && p.querySelector('code')); if (!pres.length) return;
  let hljs = null; try { hljs = await loadHljs(); } catch { /* без подсветки */ }
  for (const pre of pres) {
    const code = pre.querySelector('code'), lang = ((code.className.match(/language-([\w+-]+)/) || [])[1] || '').toLowerCase(), text = code.textContent;
    if (lang === 'mermaid' || lang === 'echarts' || lang === 'chart') continue;
    const lines = text.replace(/\n$/, '').split('\n').length;
    const hl = (src) => { const r = lang && hljs.getLanguage(lang) ? hljs.highlight(src, { language: lang, ignoreIllegals: true }) : hljs.highlightAuto(src); code.innerHTML = r.value; code.classList.add('hljs'); code.dataset.lang = r.language || lang; return r; };
    /* длинный блок (>28 строк, свёрнут): подсвечиваются первые 40 строк, остальное — при «Развернуть» (экономия DOM и времени на больших ответах) */
    const PART = 40; let full = lines <= 28 || lines <= PART;
    if (hljs && text.length < HL_LIMIT) { try { if (full) hl(text); else { const cut = text.split('\n').slice(0, PART).join('\n'), r = hl(cut); code.append(document.createTextNode(text.slice(cut.length))); code.dataset.partial = '1'; } } catch { /* оставляем как есть */ } }
    const box = document.createElement('div'); box.className = 'code-box'; if (lines > 28) box.classList.add('folded');
    box.innerHTML = `<div class="code-h"><span class="code-l mono">${esc(code.dataset.lang || lang || 'текст')} · ${lines} стр.</span><span class="code-a">
      <button type="button" class="cb-btn" data-a="wrap" aria-pressed="false">Перенос</button>${lines > 28 ? '<button type="button" class="cb-btn" data-a="fold" aria-pressed="true">Развернуть</button>' : ''}<button type="button" class="cb-btn" data-a="copy">Копировать</button></span></div>`;
    pre.replaceWith(box); box.append(pre);
    box.querySelector('.code-a').addEventListener('click', async (e) => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.a === 'copy') { let ok = true; try { await navigator.clipboard.writeText(text); } catch { ok = false; const ta = document.createElement('textarea'); ta.value = text; document.body.append(ta); ta.select(); try { ok = document.execCommand('copy'); } catch { ok = false; } ta.remove(); } b.textContent = ok ? 'Скопировано' : 'Не удалось'; setTimeout(() => (b.textContent = 'Копировать'), 1500); }
      else if (b.dataset.a === 'wrap') { const on = box.classList.toggle('wrapped'); b.setAttribute('aria-pressed', String(on)); }
      else if (b.dataset.a === 'fold') { const f = box.classList.toggle('folded'); b.setAttribute('aria-pressed', String(f)); b.textContent = f ? 'Развернуть' : 'Свернуть'; if (!f && hljs && code.dataset.partial && text.length < HL_LIMIT) { delete code.dataset.partial; setTimeout(() => { try { hl(text); } catch { /* */ } }, 0); } }
    });
  }
}

/* ---------- диаграммы Mermaid (WEB 09) ---------- */

async function renderMermaid(root) {
  const blocks = [...root.querySelectorAll('pre > code.language-mermaid')]; if (!blocks.length) return;
  let mm = null, err = ''; try { mm = await loadMermaid(); } catch (e) { err = String(e.message); }
  for (const code of blocks) {
    const src = code.textContent, pre = code.parentElement, host = document.createElement('figure'); host.className = 'mermaid-host';
    host.innerHTML = '<div class="mm-svg" role="img" aria-label="Диаграмма Mermaid"></div><figcaption class="mm-cap"><button type="button" class="cb-btn" data-a="src" aria-pressed="false">Исходник</button><button type="button" class="cb-btn" data-a="svg">Скачать SVG</button><span class="mm-st dim"></span></figcaption><pre class="mm-src" hidden><code></code></pre>';
    host.querySelector('.mm-src code').textContent = src; const out = host.querySelector('.mm-svg'), st = host.querySelector('.mm-st');
    try { if (!mm) throw new Error(err || 'Mermaid недоступен'); const id = 'mm' + (++mmSeq) + Date.now().toString(36); const { svg } = await mm.render(id, src); out.innerHTML = svg; const s = out.querySelector('svg'); if (s) { s.removeAttribute('height'); s.style.maxWidth = '100%'; s.style.height = 'auto'; } st.textContent = 'диаграмма построена локально'; document.getElementById('d' + id)?.remove(); }
    catch (e) { host.classList.add('mm-fail'); host.querySelector('.mm-src').hidden = false; out.hidden = true; st.textContent = 'диаграмма не построена: ' + String(e.message || e).split('\n')[0].slice(0, 140) + ' — показан исходник'; }
    host.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.a === 'src') { const h = host.querySelector('.mm-src'); h.hidden = !h.hidden; b.setAttribute('aria-pressed', String(!h.hidden)); }
      else if (b.dataset.a === 'svg') { const s = out.querySelector('svg'); if (!s) return; const blob = new Blob([new XMLSerializer().serializeToString(s)], { type: 'image/svg+xml' }); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'diagram.svg'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
    });
    pre.replaceWith(host);
  }
}

/* ---------- интерактивные таблицы (WEB 08): сортировка по заголовку, фильтр, CSV ---------- */
const num = (s) => { const t = String(s).replace(/\s| /g, '').replace(',', '.').replace(/%$/, ''); return t !== '' && /^[-+]?\d+(\.\d+)?$/.test(t) ? parseFloat(t) : null; };
function renderTables(root) {
  root.querySelectorAll('table').forEach((tb) => {
    if (tb.closest('.tbl-box') || !tb.tHead && !tb.querySelector('th')) return;
    const box = document.createElement('div'); box.className = 'tbl-box'; tb.replaceWith(box);
    box.innerHTML = '<div class="tbl-h"><input type="search" class="tbl-q" placeholder="Фильтр строк" aria-label="Фильтр строк таблицы"><button type="button" class="cb-btn" data-a="csv">CSV</button></div><div class="tbl-w"></div>'; box.querySelector('.tbl-w').append(tb);
    const body = tb.tBodies[0] || tb, rows = () => [...body.rows].filter((r) => !r.querySelector('th') || body !== tb), heads = [...(tb.tHead?.rows[0] || tb.rows[0]).cells];
    heads.forEach((th, i) => { th.tabIndex = 0; th.setAttribute('role', 'columnheader'); th.setAttribute('aria-sort', 'none'); th.classList.add('sortable');
      const sort = () => { const cur = th.getAttribute('aria-sort'), dir = cur === 'ascending' ? -1 : 1; heads.forEach((h) => h.setAttribute('aria-sort', 'none')); th.setAttribute('aria-sort', dir === 1 ? 'ascending' : 'descending');
        const rs = rows(); rs.sort((a, b) => { const x = a.cells[i]?.textContent.trim() ?? '', y = b.cells[i]?.textContent.trim() ?? '', nx = num(x), ny = num(y); return (nx !== null && ny !== null ? nx - ny : x.localeCompare(y, 'ru', { numeric: true })) * dir; }); rs.forEach((r) => body.append(r)); };
      th.addEventListener('click', sort); th.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sort(); } }); });
    box.querySelector('.tbl-q').addEventListener('input', (e) => { const q = e.target.value.toLowerCase(); rows().forEach((r) => { r.hidden = !!q && !r.textContent.toLowerCase().includes(q); }); });
    box.querySelector('[data-a=csv]').addEventListener('click', () => { const q = (c) => '"' + c.textContent.trim().replace(/"/g, '""') + '"'; const lines = [heads.map(q).join(','), ...rows().filter((r) => !r.hidden).map((r) => [...r.cells].map(q).join(','))]; const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + lines.join('\n')], { type: 'text/csv' })); a.download = 'table.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); });
  });
}

/* ---------- вложенные цитаты в сообщении пользователя (WEB 14) ---------- */
export function userHtml(text) {
  const out = []; let depth = 0;
  for (const raw of String(text ?? '').split('\n')) {
    const m = raw.match(/^((?:>\s?)+)(.*)$/), d = m ? (m[1].match(/>/g) || []).length : 0, body = m ? m[2] : raw;
    while (depth < d) { out.push('<blockquote>'); depth++; } while (depth > d) { out.push('</blockquote>'); depth--; }
    out.push(esc(body) + (d ? '<br>' : '<br>'));
  }
  while (depth > 0) { out.push('</blockquote>'); depth--; }
  return out.join('').replace(/(<br>)+$/, '');
}

/* ---------- панель действий под ответом (WEB 02) ---------- */
const ACTS = [
  ['discuss', 'users-group', 'Открыть обсуждение (детали хода)'],
  ['copy', 'copy', 'Копировать ответ'], ['quote', 'messages', 'Цитировать в ввод'], ['pin', 'pin', 'Закрепить'], ['branch', 'route', 'Продолжить отсюда (новая ветка)'],
  ['edit', 'pencil', 'Править (в новой ветке)'], ['regen', 'refresh', 'Ответить заново (новая ветка)'], ['note', 'notes', 'Сохранить в заметки'], ['card', 'download', 'Карточка PNG'], ['cmp', 'scale', 'Сравнить с другим ответом']
];
export function actionBar(m, i, chat) {
  const bar = document.createElement('div'); bar.className = 'acts'; bar.setAttribute('role', 'toolbar'); bar.setAttribute('aria-label', 'Действия с сообщением');
  const list = m.role === 'user' ? ACTS.filter((a) => ['copy', 'quote', 'pin', 'branch', 'edit'].includes(a[0])) : ACTS.filter((a) => a[0] !== 'edit');
  bar.innerHTML = list.map(([id, ic, label]) => `<button type="button" class="act" data-act="${id}" title="${label}" aria-label="${label}" ${id === 'pin' ? `aria-pressed="${!!m.pin}"` : ''}>${icon(ic, 16)}</button>`).join('');
  bar.addEventListener('click', (e) => { const b = e.target.closest('[data-act]'); if (b) runAct(b.dataset.act, m, i, chat, b); });
  return bar;
}
async function runAct(id, m, i, chat, btn) {
  const flash = (t) => toast(t); const obj = `${chat.cid}#${i}`;
  if (id === 'copy') { let ok = true; try { await navigator.clipboard.writeText(m.content); } catch { ok = false; } flash(ok ? 'Скопировано' : 'Копирование не разрешено браузером'); journal(chat, 'Копирование сообщения', ok, ok ? 'буфер' : 'отказ браузера', obj); }
  else if (id === 'quote') { chat.quote(m.content); journal(chat, 'Цитата в ввод', true, 'локально', obj); }
  else if (id === 'pin') { chat.pin(i); journal(chat, m.pin ? 'Сообщение закреплено' : 'Закрепление снято', true, 'локально', obj); }
  else if (id === 'branch') { const id2 = chat.branch(i); flash(id2 ? 'Создана ветка диалога с этого сообщения' : 'Сначала дождитесь конца ответа'); journal(chat, 'Продолжить с сообщения', !!id2, id2 ? 'ветка ' + id2.slice(0, 6) : 'отклонено: идёт ответ', obj); }
  else if (id === 'edit') chat.editMsg(i);
  else if (id === 'regen') { const id2 = chat.regen(i); flash(id2 ? 'Новая ветка: ответ генерируется заново' : 'Сначала дождитесь конца ответа'); journal(chat, 'Ответить заново', !!id2, id2 ? 'ветка ' + id2.slice(0, 6) : 'отклонено', obj); }
  else if (id === 'note') { const mid = `${chat.cid}:${m.turn_id || m.ts}:${i}`, n = LSJ('nox.notes', []); const dup = n.find((x) => x.mid === mid);
    if (dup) { dup.ts = Date.now(); LSW('nox.notes', n); flash('Уже сохранено в «Заметки» — повтор не создал копию'); journal(chat, 'Сохранить в заметки', true, 'повтор: копия не создана', obj); }
    else { n.unshift({ t: m.content, ts: Date.now(), src: 'chat:' + chat.cid.slice(0, 6), mid }); LSW('nox.notes', n); flash('Сохранено в «Заметки» (этот браузер)'); journal(chat, 'Сохранить в заметки', true, 'заметка ' + mid.slice(-8), obj); } }
  else if (id === 'card') { await cardPng(m, chat); flash('Карточка сохранена как PNG'); journal(chat, 'Экспорт карточки PNG', true, 'файл', obj); }
  else if (id === 'cmp') compareSelect(m, i, chat, btn);
  else if (id === 'discuss') { openDiscussion(m, i, chat); journal(chat, 'Открыть обсуждение хода', true, 'панель деталей', obj); }
}

/* ---------- «Открыть обсуждение»: развёрнутые детали хода — кадры meta/level/done, советники, свод (канон B04/CONSILIUM, WEB 02).
   Данные берутся ТОЛЬКО из реальных кадров /api/turn, сохранённых на сообщении (m.turn). Чего сервер не передал — честный HOLD. ---------- */
function openDiscussion(m, i, chat) {
  const t = m.turn || {}, meta = t.meta || {}, done = t.done || {}, lvl = t.level || {};
  const row = (k, v) => v == null || v === '' ? '' : `<div class="dsc-r"><span class="dsc-k mono">${esc(k)}</span><span class="dsc-v mono">${esc(String(v))}</span></div>`;
  const level = done.level || lvl.level || meta.level;
  const kadry = [
    row('ступень', `${t.depth || '—'} (mode=${t.mode || '—'})`),
    row('turn_id', m.turn_id || meta.turn_id || done.turn_id),
    row('уровень (level)', level),
    row('backend', done.backend || lvl.backend),
    row('fallback', (done.fallback ?? lvl.fallback) === undefined ? '' : String(done.fallback ?? lvl.fallback)),
    row('status', done.status || (t.error && t.error.status)),
    row('via', m.via)
  ].join('');
  const haveKadry = /dsc-r/.test(kadry);
  const advisors = Array.isArray(t.advisors) ? t.advisors : null;
  const advBlock = advisors && advisors.length
    ? `<ul class="dsc-adv">${advisors.map((a) => `<li><b>${esc(a.name || a.id || String(a))}</b>${a.role ? ` <span class="dim">· ${esc(a.role)}</span>` : ''}${a.text || a.answer ? `<div class="dsc-at">${esc((a.text || a.answer).slice(0, 600))}</div>` : ''}</li>`).join('')}</ul>`
    : `<nox-state status="HOLD" reason="сервер не передал советников в кадрах этого хода (CR-043); при mode=council ответы советников приходят в разделе «Консилиум»" source="/api/turn meta.advisors" compact></nox-state>`;
  const svod = t.summary
    ? `<div class="dsc-svod md">${md(String(t.summary))}</div>`
    : `<nox-state status="HOLD" reason="свод консилиума не передан в кадре done этого хода; запустите задачу в разделе «Консилиум» для живого свода" source="/api/turn done.summary" compact></nox-state>`;
  const err = t.error ? `<nox-state status="${esc(t.error.status)}" reason="${esc(t.error.reason || '')}" source="${esc(t.error.source || '/api/turn')}" compact></nox-state>` : '';
  const d = document.createElement('wa-dialog'); d.label = 'Обсуждение хода'; d.className = 'cmp-dlg dsc-dlg'; d.lightDismiss = true;
  d.innerHTML = `
    <div class="dsc">
      ${err ? `<section class="dsc-s"><h3>Состояние хода</h3>${err}</section>` : ''}
      <section class="dsc-s"><h3>Кадры хода</h3>${haveKadry ? `<div class="dsc-grid">${kadry}</div>` : '<nox-state status="NA" reason="кадры хода не сохранены (ход не состоялся)" compact></nox-state>'}</section>
      <section class="dsc-s"><h3>Советники</h3>${advBlock}</section>
      <section class="dsc-s"><h3>Свод</h3>${svod}</section>
      <div class="dsc-foot"><wa-button size="s" appearance="outlined" id="dscCns"><span slot="start">${icon('users-group', 16)}</span>Открыть раздел «Консилиум»</wa-button></div>
    </div>`;
  document.body.append(d); d.addEventListener('wa-after-hide', () => d.remove());
  d.querySelector('#dscCns')?.addEventListener('click', () => { d.open = false; location.hash = '#/consilium'; });
  requestAnimationFrame(() => { d.open = true; });
}

/* ---------- карточка-изображение (WEB 58): чистый canvas, без библиотек ---------- */
async function cardPng(m, chat) {
  const W = 1080, P = 56, fs = 28, lh = 42, cv = document.createElement('canvas'), ctx = cv.getContext('2d'), css = getComputedStyle(document.documentElement);
  const plain = String(m.content).replace(/```[\s\S]*?```/g, (b) => b.replace(/```\w*\n?/g, '')).replace(/[*_`#>]/g, '');
  ctx.font = `${fs}px sans-serif`; const lines = [];
  for (const para of plain.split('\n')) { let line = ''; for (const wd of para.split(/\s+/)) { const t = line ? line + ' ' + wd : wd; if (ctx.measureText(t).width > W - 2 * P && line) { lines.push(line); line = wd; } else line = t; } lines.push(line); }
  const cut = lines.slice(0, 40); cv.width = W; cv.height = P * 2 + 90 + cut.length * lh;
  ctx.fillStyle = '#0d0809'; ctx.fillRect(0, 0, W, cv.height); ctx.fillStyle = css.getPropertyValue('--nox-accent') || '#ff7a3a';
  try { ctx.fillStyle = getComputedStyle(document.querySelector('.tb-logo') || document.body).color; } catch { /* */ }
  ctx.font = '600 22px sans-serif'; ctx.fillStyle = '#ff9d66'; ctx.fillText('NOX HELION · ' + (m.role === 'user' ? 'вы' : 'ответ') + ' · ' + new Date(m.ts || Date.now()).toLocaleString('ru-RU'), P, P + 10);
  ctx.font = `${fs}px sans-serif`; ctx.fillStyle = '#f2ecea'; cut.forEach((l, k) => ctx.fillText(l, P, P + 70 + k * lh)); if (lines.length > 40) { ctx.fillStyle = '#9a8f8c'; ctx.fillText('… (обрезано, полный текст — в диалоге)', P, P + 70 + 40 * lh); cv.height += 0; }
  const blob = await new Promise((r) => cv.toBlob(r, 'image/png')); const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `nox-${chat.cid.slice(0, 6)}.png`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

/* ---------- сравнение двух ответов (WEB 06): пословный diff (LCS), без сети ---------- */
export function wordDiff(a, b) {
  const x = String(a).split(/(\s+)/).filter((t) => t !== ''), y = String(b).split(/(\s+)/).filter((t) => t !== ''); const n = x.length, m = y.length;
  if (n * m > 4e6) return [{ t: 'del', s: a }, { t: 'ins', s: b }];
  const L = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1)); for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = x[i] === y[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = []; const push = (t, s) => { const l = out[out.length - 1]; if (l && l.t === t) l.s += s; else out.push({ t, s }); };
  let i = 0, j = 0; while (i < n && j < m) { if (x[i] === y[j]) { push('eq', x[i]); i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) push('del', x[i++]); else push('ins', y[j++]); }
  while (i < n) push('del', x[i++]); while (j < m) push('ins', y[j++]); return out;
}
let cmpA = null;
function compareSelect(m, i, chat, btn) {
  if (m.role !== 'assistant') return;
  if (!cmpA) { cmpA = { m, i, btn }; btn.classList.add('on'); toast('Ответ A выбран. Нажмите «Сравнить» на втором ответе.'); return; }
  if (cmpA.i === i) { cmpA.btn.classList.remove('on'); cmpA = null; toast('Выбор сравнения снят'); return; }
  const A = cmpA; cmpA.btn.classList.remove('on'); cmpA = null;
  const d = document.createElement('wa-dialog'); d.label = 'Сравнение двух ответов'; d.className = 'cmp-dlg'; d.lightDismiss = true;
  const parts = wordDiff(A.m.content, m.content), same = parts.filter((p) => p.t === 'eq').reduce((s, p) => s + p.s.length, 0), tot = Math.max(1, Math.max(A.m.content.length, m.content.length));
  d.innerHTML = `<div class="cmp-sum mono">совпадает ≈ ${Math.round((same / tot) * 100)}% текста · красное — только в ответе A (#${A.i + 1}), зелёное — только в ответе B (#${i + 1})</div><div class="cmp-body">${parts.map((p) => p.t === 'eq' ? esc(p.s) : `<${p.t} class="cmp-${p.t}">${esc(p.s)}</${p.t}>`).join('')}</div>`;
  document.body.append(d); d.addEventListener('wa-after-hide', () => d.remove()); requestAnimationFrame(() => { d.open = true; });
}

/* ---------- обогащение готового сообщения ---------- */
export async function enhanceMessage(el, m) {
  const bub = el.querySelector('.bub.md'); if (!bub || m.pending) return;
  renderTables(bub); await renderMermaid(bub); await renderCode(bub); await renderMath(bub); await enhanceCards(bub); addOpenButtons(bub);
  bub.dataset.enhanced = '1';
}

/* ---------- живой индикатор ожидания/генерации (WEB 01) ---------- */
let ticker = 0;
export function liveIndicator(m) {
  if (!ticker) ticker = setInterval(() => { document.querySelectorAll('.wait[data-t0]').forEach((e) => { const s = (Date.now() - +e.dataset.t0) / 1000; e.textContent = s.toFixed(1) + ' с' + (e.dataset.chars ? ' · ' + e.dataset.chars + ' симв.' : ''); }); }, 200);
  return `<span class="wait mono" data-t0="${m.ts || Date.now()}" data-chars="${(m.content || '').length || ''}" role="timer" aria-label="Время ожидания ответа">0.0 с</span>`;
}

/* ---------- панель инструментов ленты: выделение → спросить NOX (WEB 07), поиск по диалогу (WEB 12), черновики (WEB 05) ---------- */
export function installChatTools(chat) {
  const feed = chat.querySelector('#feed'), head = chat.querySelector('.chat-h'), foot = chat.querySelector('.in-foot'), inp = chat.querySelector('#inp');
  // выделение → «Спросить NOX»
  const pop = document.createElement('div'); pop.className = 'sel-pop'; pop.hidden = true; pop.innerHTML = '<button type="button" data-s="ask">Спросить NOX</button><button type="button" data-s="quote">Цитата</button>'; chat.append(pop);
  let selText = '';
  const hide = () => { pop.hidden = true; };
  const check = () => { const s = getSelection(); const t = s && !s.isCollapsed ? s.toString().trim() : ''; if (!t || t.length < 3 || !feed.contains(s.anchorNode) || !feed.contains(s.focusNode)) return hide(); selText = t;
    const r = s.getRangeAt(0).getBoundingClientRect(), host = chat.getBoundingClientRect(); pop.hidden = false; pop.style.left = Math.max(8, Math.min(host.width - 190, r.left - host.left + r.width / 2 - 90)) + 'px'; pop.style.top = Math.max(4, r.top - host.top - 40) + 'px'; };
  feed.addEventListener('mouseup', () => setTimeout(check, 0)); feed.addEventListener('keyup', (e) => { if (e.shiftKey) check(); }); feed.addEventListener('scroll', hide, { passive: true });
  document.addEventListener('selectionchange', () => { const s = getSelection(); if (!s || s.isCollapsed) hide(); });
  pop.addEventListener('mousedown', (e) => e.preventDefault());
  pop.addEventListener('click', (e) => { const b = e.target.closest('[data-s]'); if (!b) return; chat.quote(selText, b.dataset.s === 'ask' ? 'Поясни этот фрагмент: ' : ''); getSelection().removeAllRanges(); hide(); });

  // поиск по открытому диалогу: CSS Custom Highlight API (DOM не меняется)
  const bar = document.createElement('div'); bar.className = 'fnd'; bar.hidden = true; bar.setAttribute('role', 'search');
  bar.innerHTML = '<input type="search" class="fnd-q" placeholder="Найти в диалоге" aria-label="Найти в диалоге"><span class="fnd-n mono" aria-live="polite">0/0</span><button type="button" class="cb-btn" data-f="prev" aria-label="Предыдущее">↑</button><button type="button" class="cb-btn" data-f="next" aria-label="Следующее">↓</button><button type="button" class="cb-btn" data-f="x" aria-label="Закрыть поиск">×</button>';
  head.after(bar); const q = bar.querySelector('.fnd-q'), cnt = bar.querySelector('.fnd-n'); let ranges = [], cur = 0;
  const paint = () => { if (!window.CSS?.highlights) return; CSS.highlights.delete('nox-find'); CSS.highlights.delete('nox-find-cur'); if (!ranges.length) return; CSS.highlights.set('nox-find', new Highlight(...ranges)); CSS.highlights.set('nox-find-cur', new Highlight(ranges[cur])); };
  const run = () => { ranges = []; cur = 0; const t = q.value.trim().toLowerCase();
    if (t) { const w = document.createTreeWalker(feed, NodeFilter.SHOW_TEXT); for (let n; (n = w.nextNode());) { const v = n.nodeValue.toLowerCase(); for (let p = v.indexOf(t); p >= 0; p = v.indexOf(t, p + t.length)) { const r = document.createRange(); r.setStart(n, p); r.setEnd(n, p + t.length); ranges.push(r); } } }
    cnt.textContent = ranges.length ? `1/${ranges.length}` : '0/0'; paint(); go(0); };
  const go = (d) => { if (!ranges.length) return; cur = (cur + d + ranges.length) % ranges.length; cnt.textContent = `${cur + 1}/${ranges.length}`; paint(); ranges[cur].startContainer.parentElement?.scrollIntoView({ block: 'center', behavior: 'auto' }); };
  q.addEventListener('input', run); q.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); go(e.shiftKey ? -1 : 1); } else if (e.key === 'Escape') close(); });
  bar.addEventListener('click', (e) => { const b = e.target.closest('[data-f]'); if (!b) return; if (b.dataset.f === 'x') close(); else go(b.dataset.f === 'next' ? 1 : -1); });
  const open = () => { bar.hidden = false; q.focus(); q.select(); }; const close = () => { bar.hidden = true; q.value = ''; ranges = []; paint(); inp.focus(); };
  const fb = document.createElement('button'); fb.type = 'button'; fb.className = 'cb-btn'; fb.id = 'chFind'; fb.setAttribute('aria-label', 'Поиск по диалогу'); fb.innerHTML = icon('search', 16) + '<span>Найти</span>'; fb.addEventListener('click', () => (bar.hidden ? open() : close()));
  head.querySelector('.chat-st')?.prepend(fb);
  chat.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f' && chat.contains(document.activeElement)) { e.preventDefault(); open(); } });
  chat.refreshFind = () => { if (!bar.hidden && q.value) run(); };

  // история локальных черновиков (WEB 05)
  const dr = document.createElement('details'); dr.className = 'drafts'; dr.innerHTML = '<summary>Черновики</summary><div class="dr-list" role="list"></div>'; foot.prepend(dr);
  const list = dr.querySelector('.dr-list'); let t = 0;
  const draw = () => { const a = LSJ('nox.chat.drafts', []); list.innerHTML = a.length ? a.map((d, k) => `<div class="dr" role="listitem"><button type="button" class="dr-use" data-k="${k}" title="Вставить в ввод">${esc(d.t.slice(0, 90))}</button><button type="button" class="dr-del" data-d="${k}" aria-label="Удалить черновик">×</button></div>`).join('') : '<div class="dim">Пока пусто. Черновики сохраняются локально, когда вы делаете паузу в наборе.</div>'; };
  draw();
  inp.addEventListener('input', () => { clearTimeout(t); const v = inp.value.trim(); if (v.length < 12 || v.startsWith('/')) return; t = setTimeout(() => { let a = LSJ('nox.chat.drafts', []); a = a.filter((d) => !(v.startsWith(d.t) || d.t.startsWith(v))); a.unshift({ t: v, ts: Date.now() }); LSW('nox.chat.drafts', a.slice(0, 10)); draw(); }, 1200); });
  list.addEventListener('click', (e) => { const a = LSJ('nox.chat.drafts', []); const u = e.target.closest('.dr-use'), d = e.target.closest('.dr-del');
    if (u) { inp.value = a[+u.dataset.k].t; inp.dispatchEvent(new Event('input')); inp.focus(); dr.open = false; } else if (d) { a.splice(+d.dataset.d, 1); LSW('nox.chat.drafts', a); draw(); } });
  installVoice(chat);
  chat.clearDraftOnSend = (text) => { clearTimeout(t); const a = LSJ("nox.chat.drafts", []).filter((d) => d.t !== String(text).trim() && !String(text).trim().startsWith(d.t)); LSW('nox.chat.drafts', a); draw(); };
}

/* ---------- голосовое сообщение с волной (WEB 04, 52): MediaRecorder → декодирование → пики/паузы по самому файлу → Dexie.voice ---------- */
const fmtT = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
export async function analyzeAudio(blob) {
  const ac = new (window.AudioContext || window.webkitAudioContext)(); try {
    const buf = await ac.decodeAudioData(await blob.arrayBuffer()), ch = buf.getChannelData(0), N = 120, per = Math.max(1, Math.floor(ch.length / N)), peaks = [];
    for (let i = 0; i < N; i++) { let m = 0; for (let j = i * per; j < Math.min(ch.length, (i + 1) * per); j += 8) m = Math.max(m, Math.abs(ch[j])); peaks.push(m); }
    const mx = Math.max(...peaks, 1e-6), thr = mx * 0.06, step = buf.duration / N, pauses = []; let st = -1;
    peaks.forEach((p, i) => { if (p < thr) { if (st < 0) st = i; } else if (st >= 0) { if ((i - st) * step >= .3) pauses.push([st * step, i * step]); st = -1; } }); if (st >= 0 && (N - st) * step >= .3) pauses.push([st * step, buf.duration]);
    return { duration: buf.duration, peaks: peaks.map((p) => p / mx), pauses };
  } finally { ac.close?.(); }
}
function drawWave(cv, a) { const c = cv.getContext('2d'), W = cv.width, H = cv.height; c.clearRect(0, 0, W, H); c.fillStyle = 'rgba(255,255,255,.07)'; a.pauses.forEach(([s, e]) => c.fillRect(s / a.duration * W, 0, (e - s) / a.duration * W, H)); c.fillStyle = '#ff9d66'; const w = W / a.peaks.length; a.peaks.forEach((p, i) => { const h = Math.max(2, p * (H - 6)); c.fillRect(i * w + 1, (H - h) / 2, Math.max(1, w - 2), h); }); }
export function installVoice(chat) {
  const foot = chat.querySelector('.in-foot'); if (!foot || foot.querySelector('#vcBtn')) return;
  const box = document.createElement('div'); box.className = 'vc'; box.innerHTML = `<button type="button" class="cb-btn" id="vcBtn" aria-pressed="false">${icon('microphone', 16)}<span>Записать</span></button><span class="vc-t mono" id="vcT" role="timer" aria-live="off"></span>
    <div class="vc-p" id="vcP" hidden><canvas id="vcW" width="480" height="56" role="img" aria-label="Волна записи"></canvas><audio id="vcA" controls></audio><div class="vc-i mono" id="vcI"></div>
      <div class="vc-b"><button type="button" class="cb-btn" id="vcSave">Сохранить</button><button type="button" class="cb-btn" id="vcDrop">Отменить</button><button type="button" class="cb-btn" id="vcSend" disabled title="Распознавание речи (STT) на сервере недоступно">Отправить (HOLD)</button></div></div>`;
  foot.append(box); const $ = (s) => box.querySelector(s); let rec = null, chunks = [], t0 = 0, tick = 0, cur = null, stream = null;
  const stopTracks = () => stream?.getTracks().forEach((t) => t.stop());
  $('#vcBtn').addEventListener('click', async () => {
    if (rec && rec.state === 'recording') { rec.stop(); return; }
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { toast('Запись недоступна: браузер не даёт доступ к микрофону/MediaRecorder', 'warning'); return; }
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) { toast('Микрофон недоступен: ' + (e.name || e.message), 'warning'); return; }
    chunks = []; rec = new MediaRecorder(stream); rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    rec.onstop = async () => { clearInterval(tick); stopTracks(); $('#vcBtn').setAttribute('aria-pressed', 'false'); $('#vcBtn span').textContent = 'Записать'; const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' }); $('#vcT').textContent = '';
      try { const a = await analyzeAudio(blob); cur = { blob, ...a }; drawWave($('#vcW'), a); $('#vcA').src = URL.createObjectURL(blob); $('#vcI').textContent = `длительность ${a.duration.toFixed(1)} с · пауз ≥0,3 с: ${a.pauses.length}${a.pauses.length ? ' (' + a.pauses.map(([s, e]) => s.toFixed(1) + '–' + e.toFixed(1)).join(', ') + ' с)' : ''}`; $('#vcP').hidden = false; }
      catch (e) { toast('Запись не прочитана: ' + (e.message || e), 'warning'); } };
    rec.start(); t0 = Date.now(); $('#vcBtn').setAttribute('aria-pressed', 'true'); $('#vcBtn span').textContent = 'Стоп'; tick = setInterval(() => { $('#vcT').textContent = fmtT((Date.now() - t0) / 1000); }, 250);
  });
  $('#vcDrop').addEventListener('click', () => { cur = null; $('#vcP').hidden = true; $('#vcA').removeAttribute('src'); toast('Запись отменена, ничего не сохранено'); journal(chat, 'Голосовая запись отменена', true, 'не сохранена'); });
  $('#vcSave').addEventListener('click', async () => { if (!cur) return; const { db, uid } = await import('./lib/db.js'); const id = uid(); await db.voice.put({ id, ts: Date.now(), cid: chat.cid, blob: cur.blob, duration: cur.duration, pauses: cur.pauses, mime: cur.blob.type }); toast('Голосовое сообщение сохранено локально (' + cur.duration.toFixed(1) + ' с)'); journal(chat, 'Голосовое сообщение сохранено', true, 'voice:' + id.slice(0, 8)); document.dispatchEvent(new CustomEvent('nox:voice-saved', { detail: id })); cur = null; $('#vcP').hidden = true; });
}
