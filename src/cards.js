/* NOX · РЕЗОНАНС — система карточек ответа (redesign 2026-12).
   Принцип: ответ по-прежнему приходит обычным markdown-потоком (NDJSON delta). Карточка — это ПРЕДСТАВЛЕНИЕ, а не новый контракт:
   после marked+DOMPurify готовый HTML раскладывается на типизированные блоки (cardify). Исходный текст остаётся в m.content и в экспорте.
   Типы блоков: prose · diagram (mermaid) · chart (echarts, за защитой) · photo · code · table · callout · sources.
   Существующие рендеры (mermaid, hljs, KaTeX, таблицы CSV) продолжают работать по тем же селекторам внутри блоков. Ничего не имитируется. */
import { icon } from './icons.js';
import './icons-extra.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const BASE = new URL('../vendor/', import.meta.url).href;

/* ---------- ярлыки типов ---------- */
export const BLOCK_LABEL = { diagram: 'Диаграмма', chart: 'График', photo: 'Фото', code: 'Код', table: 'Таблица', callout: 'Заметка', sources: 'Источники' };
export const BLOCK_ICON = { diagram: 'topology-star-ring-3', chart: 'chart-line', photo: 'palette', code: 'terminal', table: 'layout-kanban', callout: 'sparkles', sources: 'external-link' };
const ALERTS = { NOTE: ['Заметка', 'note'], TIP: ['Совет', 'tip'], IMPORTANT: ['Важно', 'important'], WARNING: ['Внимание', 'warn'], CAUTION: ['Осторожно', 'warn'] };
const SRC_HEAD = /^(источники?|ссылки|sources?|references?|литература|использованные источники)\s*:?$/i;

const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; } };
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
const lang = (pre) => ((pre.querySelector('code')?.className.match(/language-([\w+-]+)/) || [])[1] || '').toLowerCase();

function block(type, head) {
  const b = el('section', 'cb'); b.dataset.type = type;
  const lbl = head ?? BLOCK_LABEL[type];
  if (lbl) b.append(el('header', 'cb-h', `<span class="cb-i" aria-hidden="true">${icon(BLOCK_ICON[type] || 'sparkles', 15)}</span><span class="cb-l">${esc(lbl)}</span><span class="cb-x"></span>`));
  b.append(el('div', 'cb-b'));
  return b;
}

/* параграф из одних картинок (marked при breaks:true разделяет их <br>) */
function imageOnly(p) {
  if (p.tagName !== 'P') return null;
  const imgs = []; for (const n of p.childNodes) {
    if (n.nodeType === 3) { if (n.nodeValue.trim()) return null; continue; }
    if (n.tagName === 'BR') continue;
    const im = n.tagName === 'IMG' ? n : (n.tagName === 'A' && n.children.length === 1 && n.firstElementChild.tagName === 'IMG' ? n.firstElementChild : null);
    if (!im) return null; imgs.push(im);
  }
  return imgs.length ? imgs : null;
}
/* подпись под фото: <p><em>текст — Wikipedia</em></p> (формат backend illustrate.py) */
function captionOf(p) {
  if (!p || p.tagName !== 'P' || p.children.length !== 1 || !['EM', 'I'].includes(p.firstElementChild.tagName)) return null;
  const t = p.textContent.trim(); if (!t || t.length > 220) return null;
  const m = t.match(/^(.*?)\s+[—–-]\s+([^—–-]{2,40})$/); return m ? { text: m[1], source: m[2] } : { text: t, source: '' };
}

function photoBlock(imgs, cap) {
  const b = block('photo'); const body = b.querySelector('.cb-b'); body.classList.add(imgs.length > 1 ? 'ph-grid' : 'ph-one');
  const srcSet = new Set();
  for (const im of imgs) {
    const fig = el('figure', 'ph'); const frame = el('div', 'ph-frame');
    const img = new Image(); img.src = im.getAttribute('src') || ''; img.alt = im.getAttribute('alt') || ''; img.loading = 'lazy'; img.decoding = 'async'; img.referrerPolicy = 'no-referrer';
    const ok = () => frame.classList.add('loaded'), bad = () => { frame.classList.add('failed'); frame.innerHTML = `<a class="ph-fail" href="${esc(img.src)}" target="_blank" rel="noopener noreferrer">${icon('external-link', 15)}<span>Изображение не загрузилось — открыть по ссылке</span></a>`; };
    img.addEventListener('load', ok); img.addEventListener('error', bad); if (img.complete && img.naturalWidth) ok();
    frame.append(img); frame.tabIndex = 0; frame.setAttribute('role', 'button'); frame.setAttribute('aria-label', 'Открыть фото: ' + (img.alt || 'без подписи'));
    fig.append(frame); const host = hostOf(img.src); if (host) srcSet.add(host);
    const text = (imgs.length === 1 && cap?.text) || img.alt; if (text) fig.append(el('figcaption', 'ph-cap', esc(text)));
    body.append(fig);
  }
  const foot = el('footer', 'ph-src');
  if (cap?.source) foot.append(el('span', 'chip', `${icon('book', 13)}<span>${esc(cap.source)}</span>`));
  [...srcSet].forEach((h) => foot.append(el('span', 'chip chip-host', esc(h))));
  if (foot.children.length) b.append(foot);
  return b;
}

function sourcesBlock(list, titleEl) {
  const b = block('sources', titleEl ? titleEl.textContent.trim() : 'Источники'); const body = b.querySelector('.cb-b'); body.className = 'cb-b src-row';
  [...list.querySelectorAll(':scope > li')].forEach((li, i) => {
    const a = li.querySelector('a[href]'); const href = a?.getAttribute('href') || ''; const host = hostOf(href); const txt = (a?.textContent || li.textContent).trim().slice(0, 90);
    const chip = a ? el('a', 'src-chip') : el('span', 'src-chip'); if (a) { chip.href = href; chip.target = '_blank'; chip.rel = 'noopener noreferrer'; }
    chip.innerHTML = `<span class="src-n">${i + 1}</span><span class="src-t">${esc(txt)}</span>${host ? `<span class="src-h">${esc(host)}</span>` : ''}`;
    body.append(chip);
  });
  return b;
}

function calloutBlock(bq) {
  let kind = 'note', label = BLOCK_LABEL.callout;
  const first = bq.querySelector('p'); const m = first && first.textContent.trim().match(/^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*/i);
  if (m) { [label, kind] = ALERTS[m[1].toUpperCase()]; first.innerHTML = first.innerHTML.replace(/^\s*\[!\w+\]\s*(<br\s*\/?>)?\s*/i, ''); if (!first.textContent.trim()) first.remove(); }
  else if (/^(важно|внимание|примечание|совет|note|warning|tip)[:!]/i.test(bq.textContent.trim())) { /* обычная цитата с ключевым словом */ const w = bq.textContent.trim().match(/^(\S+?)[:!]/)[1].toLowerCase(); kind = /внимани|warning/.test(w) ? 'warn' : /совет|tip/.test(w) ? 'tip' : 'note'; label = w[0].toUpperCase() + w.slice(1); }
  else return null;                                           // обычная цитата остаётся цитатой в прозе
  const b = block('callout', label); b.dataset.kind = kind; b.querySelector('.cb-b').append(...bq.childNodes); return b;
}

/* ---------- ГЛАВНОЕ: HTML ответа → типизированные блоки ----------
   createCardifier() — СОСТОЯТЕЛЬНЫЙ построитель: add(nodes) можно вызывать порциями (инкрементальный стрим, см. stream-render.js);
   проза продолжается в том же .cb-prose между порциями. cardify(root) — разовый вызов для готового ответа (канонический результат).
   streaming:true — заголовок берётся сразу (до того, как пришло остальное). Возвращаемая модель: {title, blocks:[{type,...}]}. */
const IMG_LINES = /^(\s*!\[[^\]]*\]\([^)\s]+(?:\s+"[^"]*")?\)\s*)+$/;
export const needsLookahead = (md) => IMG_LINES.test(md.trim()) || /^#{1,6}\s*(источники?|ссылки|sources?|references?|литература|использованные источники)\s*:?\s*$/i.test(md.trim());
export function createCardifier({ streaming = false, first: startFirst = true } = {}) {
  const frag = document.createDocumentFragment(); const model = { title: '', blocks: [] };
  let prose = null, first = startFirst;
  const push = (b, type, extra = {}) => { frag.append(b); prose = null; model.blocks.push({ type, ...extra }); };
  const proseB = () => { if (!prose) { prose = el('div', 'cb-prose'); prose.dataset.type = 'prose'; frag.append(prose); model.blocks.push({ type: 'prose' }); } return prose; };
  /* kids — массив уже санитизированных элементов; подпись к фото / список источников ищутся в этом же массиве (lookahead) */
  function add(kids) {
    for (let i = 0; i < kids.length; i++) {
      const k = kids[i]; const tag = k.tagName; const isFirst = first; first = false;
      if (isFirst && /^H[1-3]$/.test(tag) && (streaming || kids.length > 1)) { model.title = k.textContent.trim(); continue; }      // заголовок → шапка карточки
      if (tag === 'PRE') {
        const l = lang(k);
        if (l === 'mermaid') { const b = block('diagram'); b.querySelector('.cb-b').append(k); push(b, 'diagram'); }
        else if (l === 'echarts' || l === 'chart') { const b = block('chart'); b.querySelector('.cb-b').append(k); push(b, 'chart'); }
        else { const b = el('section', 'cb cb-code'); b.dataset.type = 'code'; b.append(k); push(b, 'code', { lang: l }); }
        continue;
      }
      if (tag === 'TABLE') { const b = block('table'); b.querySelector('.cb-b').append(k); push(b, 'table'); continue; }
      const imgs = imageOnly(k);
      if (imgs) {
        let cap = null; const c = captionOf(kids[i + 1]); if (c) { cap = c; i++; }
        push(photoBlock(imgs, cap), 'photo', { count: imgs.length, source: cap?.source || '' }); continue;
      }
      if (/^H[1-6]$/.test(tag) && SRC_HEAD.test(k.textContent.trim()) && kids[i + 1] && /^[OU]L$/.test(kids[i + 1].tagName) && kids[i + 1].querySelector('a[href]')) {
        push(sourcesBlock(kids[i + 1], k), 'sources', { count: kids[i + 1].children.length }); i++; continue;
      }
      if (tag === 'BLOCKQUOTE') { const c = calloutBlock(k); if (c) { push(c, 'callout'); continue; } }
      proseB().append(k);
    }
  }
  return { frag, model, add };
}
export function cardify(root, { max = 6000 } = {}) {
  const kids = [...root.children]; const cf = createCardifier();
  cf.add(kids.slice(0, max));
  if (kids.length > max) cf.add(kids.slice(max).map((k) => { const p = el('div'); p.append(k); return p; }));   // сверхдлинный ответ: остаток — проза
  root.replaceChildren(cf.frag);
  return cf.model;
}

/* ---------- лайтбокс для фото (нативный <dialog>, без зависимостей) ---------- */
let lb;
export function openPhoto(src, alt) {
  if (!lb) { lb = document.createElement('dialog'); lb.className = 'rz-lb'; lb.innerHTML = '<button type="button" class="rz-lb-x" aria-label="Закрыть">×</button><img alt=""><p class="rz-lb-c"></p>'; document.body.append(lb); lb.addEventListener('click', (e) => { if (e.target === lb || e.target.closest('.rz-lb-x')) lb.close(); }); }
  lb.querySelector('img').src = src; lb.querySelector('img').alt = alt || ''; lb.querySelector('.rz-lb-c').textContent = alt || ''; lb.showModal();
}

/* ---------- ECHARTS в чате: ЗА ЗАЩИТОЙ ----------
   Контракт (необязателен, backend пока не шлёт): блок ```echarts (или ```chart) с ЧИСТЫМ JSON-объектом option.
   Защита: JSON.parse (без eval/Function); белый список ключей верхнего уровня и типов серий; запрет formatter/rich/graphic/image:// и т. п.;
   лимиты размера/глубины/числа узлов; рендерер SVG; библиотека — только vendor/echarts/echarts.min.js (6.1.0, Apache-2.0), грузится лениво.
   Любое нарушение → блок не рисуется, показывается исходник и причина (как у mermaid). */
const EC_TOP = new Set(['title', 'legend', 'grid', 'xAxis', 'yAxis', 'polar', 'radiusAxis', 'angleAxis', 'radar', 'series', 'tooltip', 'dataset', 'color', 'visualMap', 'dataZoom', 'aria', 'animation', 'animationDuration', 'textStyle']);
const EC_SERIES = new Set(['line', 'bar', 'pie', 'scatter', 'radar', 'gauge', 'funnel', 'heatmap']);
const EC_DENY_KEY = new Set(['formatter', 'rich', 'richText', 'renderMode', 'extraCssText', 'graphic', 'toolbox', 'media', 'baseOption', 'options', 'link', 'sublink', 'target', 'subtarget', 'symbolSize_fn', 'position', 'backgroundColor', 'appendToBody', 'confine_']);
export class ChartRejected extends Error {}
/* R3: «a<b», «p<0.05», «x < y» — обычный текст графика и допустимы. Отклоняется то, что похоже на HTML: законченный тег <tag …>/</tag>, <!…, <?…, либо начатый тег с атрибутом (<img src=x onerror=…).
   Безопасность не держится на этом фильтре: единственный HTML-приёмник ECharts (tooltip) мы форматируем СВОЕЙ функцией с экранированием (safeTip), formatter из ответа вырезается. */
const HTML_LIKE = /<\/?[a-zA-Z][^<>]*>|<[!?]|<[a-zA-Z][\w:-]*\s+[\w:-]+\s*=/;
const escH = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
/** безопасный tooltip: все данные экранируются; marker — генерируется самим ECharts из нашей палитры */
export function safeTip(p) {
  const arr = Array.isArray(p) ? p : [p]; if (!arr.length || !arr[0]) return ''; const axis = Array.isArray(p) && arr[0].axisValueLabel != null;
  const val = (x) => (Array.isArray(x.value) ? x.value[x.value.length - 1] : x.value);
  return (axis ? `<div style="font-weight:600;margin-bottom:2px">${escH(arr[0].axisValueLabel)}</div>` : '') + arr.map((x) => `<div>${x.marker || ''}${axis ? escH(x.seriesName) : escH(x.name || x.seriesName)}: <b>${escH(val(x))}</b>${x.percent != null ? ` (${escH(x.percent)}%)` : ''}</div>`).join('');
}
export function safeEchartsOption(text, info = {}) {
  info.dropped = [];
  if (text.length > 60000) throw new ChartRejected('слишком большой JSON (>60 КБ)');
  let o; try { o = JSON.parse(text); } catch (e) { throw new ChartRejected('не JSON: ' + String(e.message).slice(0, 80)); }
  if (!o || typeof o !== 'object' || Array.isArray(o)) throw new ChartRejected('ожидается объект option');
  let nodes = 0;
  const walk = (v, d) => {
    if (++nodes > 6000) throw new ChartRejected('слишком много узлов (>6000)'); if (d > 9) throw new ChartRejected('слишком глубокая вложенность');
    if (typeof v === 'string') { if (v.length > 600) throw new ChartRejected('слишком длинная строка'); if (/^(image|path|data|javascript):/i.test(v.trim()) || HTML_LIKE.test(v)) throw new ChartRejected('запрещённое значение строки'); return v; }
    if (Array.isArray(v)) return v.map((x) => walk(x, d + 1));
    if (v && typeof v === 'object') { const out = {}; for (const k of Object.keys(v)) { if (k === '__proto__' || k === 'constructor') { if (!info.dropped.includes(k)) info.dropped.push(k); continue; } if (EC_DENY_KEY.has(k)) { if (!info.dropped.includes(k)) info.dropped.push(k); continue; } out[k] = walk(v[k], d + 1); } return out; }
    return v;
  };
  const out = {};
  for (const k of Object.keys(o)) { if (!EC_TOP.has(k)) throw new ChartRejected('ключ «' + k + '» не разрешён'); out[k] = walk(o[k], 0); }
  const ser = Array.isArray(out.series) ? out.series : out.series ? [out.series] : [];
  if (!ser.length) throw new ChartRejected('нет series');
  for (const s of ser) if (!s || !EC_SERIES.has(s.type)) throw new ChartRejected('тип серии «' + (s && s.type) + '» не разрешён');
  out.series = ser; out.animation = out.animation !== false;
  return out;
}
let ecLoad;
const loadEcharts = () => (window.echarts ? Promise.resolve(window.echarts) : ecLoad ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = BASE + 'echarts/echarts.min.js'; s.onload = () => ok(window.echarts); s.onerror = () => { ecLoad = null; no(new Error('не загрузился vendor/echarts')); }; document.head.append(s); }));
const cssVar = (n, d) => (getComputedStyle(document.documentElement).getPropertyValue(n) || '').trim() || d;
function palette(host) { const cs = getComputedStyle(host); const g = (n, d) => cs.getPropertyValue(n).trim() || d; return { text: g('--rz-text', '#e8e6e3'), dim: g('--rz-dim', '#a09a94'), line: g('--rz-line', 'rgba(255,255,255,.12)'), series: [g('--rz-c1', '#ff8a4c'), g('--rz-c2', '#5ec2ff'), g('--rz-c3', '#9be26b'), g('--rz-c4', '#c58bff'), g('--rz-c5', '#ffd25e'), g('--rz-c6', '#ff6b8a')] }; }

export async function renderCharts(root) {
  const pres = [...root.querySelectorAll('pre > code.language-echarts, pre > code.language-chart')]; if (!pres.length) return;
  for (const code of pres) {
    const pre = code.parentElement, src = code.textContent, body = pre.closest('.cb-b') || pre.parentElement; const host = el('figure', 'ec-host');
    host.innerHTML = '<div class="ec-cv" role="img" aria-label="График"></div><figcaption class="ec-cap"><button type="button" class="cb-btn" data-a="src" aria-pressed="false">Исходник</button><button type="button" class="cb-btn" data-a="png">Скачать PNG</button><span class="ec-st dim"></span></figcaption><pre class="mm-src" hidden><code></code></pre>';
    host.querySelector('.mm-src code').textContent = src; const cv = host.querySelector('.ec-cv'), st = host.querySelector('.ec-st'); let chart = null;
    pre.replaceWith(host);
    try {
      const info = {}; const opt = safeEchartsOption(src, info); const ec = await loadEcharts(); const P = palette(host);
      cv.setAttribute('aria-label', 'График' + (opt.title?.text ? ': ' + opt.title.text : ''));
      chart = ec.init(cv, null, { renderer: 'svg' });
      const build = (P) => ({ color: P.series, textStyle: { color: P.dim, fontFamily: 'inherit' }, grid: { left: 8, right: 16, top: 48, bottom: 8, containLabel: true }, ...opt, tooltip: { trigger: opt.series[0].type === 'pie' ? 'item' : 'axis', confine: true, backgroundColor: 'rgba(20,20,24,.92)', borderColor: P.line, textStyle: { color: '#eee' }, ...(opt.tooltip || {}), formatter: safeTip }, title: opt.title && { left: 0, top: 0, ...opt.title, textStyle: { color: P.text, fontSize: 13, fontWeight: 600 } }, legend: opt.legend && { right: 0, top: 0, ...opt.legend, textStyle: { color: P.dim } },
        xAxis: opt.xAxis && styleAxis(opt.xAxis, P), yAxis: opt.yAxis && styleAxis(opt.yAxis, P) });
      chart.setOption(build(P));
      let rt = 0; const repaint = () => { clearTimeout(rt); rt = setTimeout(() => { if (cv.isConnected) chart.setOption(build(palette(host)), true); }, 1300); }; /* мир меняет --h плавно (1.2 с) — перекрашиваем после */ const mo = new MutationObserver(() => { if (!cv.isConnected) { mo.disconnect(); return; } chart.setOption(build(palette(host)), true); repaint(); }); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-nox-scheme', 'data-nox-world', 'data-nox-color'] });
      st.textContent = 'график построен локально (echarts ' + (ec.version || '') + ')' + (info.dropped.length ? ' · по правилам безопасности убрано: ' + info.dropped.join(', ') : '');
      const ro = new ResizeObserver(() => { if (!cv.isConnected) { ro.disconnect(); chart.dispose(); return; } chart.resize(); }); ro.observe(cv);
    } catch (e) { host.classList.add('mm-fail'); host.querySelector('.mm-src').hidden = false; cv.hidden = true; st.textContent = 'график не построен: ' + String(e.message || e).split('\n')[0].slice(0, 140) + ' — показан исходник'; }
    host.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.a === 'src') { const h = host.querySelector('.mm-src'); h.hidden = !h.hidden; b.setAttribute('aria-pressed', String(!h.hidden)); }
      else if (b.dataset.a === 'png' && chart) { const a = document.createElement('a'); a.href = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: '#14161a' }); a.download = 'chart.png'; a.click(); } });
  }
}
function styleAxis(ax, P) { const f = (a) => ({ ...a, axisLine: { lineStyle: { color: P.line } }, axisLabel: { color: P.dim }, splitLine: { lineStyle: { color: P.line, opacity: .5 } }, nameTextStyle: { color: P.dim } }); return Array.isArray(ax) ? ax.map(f) : f(ax); }

/* ---------- всё, что карточке нужно после готового ответа ---------- */
export async function enhanceCards(root) {
  root.querySelectorAll('.ph-frame:not([data-bound])').forEach((f) => { f.dataset.bound = '1'; const open = () => { const im = f.querySelector('img'); if (im && f.classList.contains('loaded')) openPhoto(im.currentSrc || im.src, im.alt); }; f.addEventListener('click', open); f.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } }); });
  await renderCharts(root);
}

/* краткая сводка карточки для шапки/доков: какие типы блоков в ответе */
const CHIP_N = { diagram: 'схема', chart: 'график', photo: 'фото', code: 'код', table: 'таблица', callout: 'заметка', sources: 'источники' };
/** чипы видов блоков в шапке карточки (с иконкой; иконка декоративна) */
export const chipsHtml = (kinds) => kinds.map((k) => `<span class="chip" data-k="${k}" title="${esc(CHIP_N[k] || k)}"><i aria-hidden="true">${icon(BLOCK_ICON[k] || 'sparkles', 12)}</i>${esc(CHIP_N[k] || k)}</span>`).join('');
export const kindsOf = (model) => [...new Set(model.blocks.map((b) => b.type).filter((t) => t !== 'prose'))];
