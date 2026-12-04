/* NOX · РЕЗОНАНС — панель артефактов (redesign round 2; канон V29.3 №15 «Split view: чат + файл/проект», №59 «Боковая панель источников», №16 «насыщенные ответы»).
   Любой типизированный блок ответа (схема, график, код, таблица, фото) открывается в боковой панели крупно: вкладка «Вид» / «Исходник», копировать, скачать
   (SVG / PNG / CSV / файл с расширением по языку). Сверху — все артефакты диалога (чипы), можно листать. Панель — это ПРЕДСТАВЛЕНИЕ: данные берутся из уже
   отрисованных блоков ленты, ничего не отправляется на сервер. Esc закрывает, фокус возвращается на кнопку, открывшую панель.
   Ширина ≥ 1000 px — панель сбоку (лента сдвигается), уже — оверлей на всю колонку. */
import { icon } from './icons.js';
import './icons-extra.js';
import { renderCharts, openPhoto, BLOCK_LABEL } from './cards.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const EXT = { python: 'py', py: 'py', javascript: 'js', js: 'js', typescript: 'ts', ts: 'ts', bash: 'sh', sh: 'sh', shell: 'sh', json: 'json', html: 'html', css: 'css', rust: 'rs', rs: 'rs', go: 'go', sql: 'sql', yaml: 'yml', yml: 'yml', md: 'md', markdown: 'md', c: 'c', cpp: 'cpp', java: 'java', mermaid: 'mmd', echarts: 'json', chart: 'json' };
const TYPES = 'diagram,chart,code,table,photo';
const dl = (name, blob) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
const ICON = { diagram: 'topology-star-ring-3', chart: 'chart-line', code: 'terminal', table: 'layout-kanban', photo: 'photo' };

/** данные артефакта из DOM блока ленты */
export function describe(cb) {
  const type = cb.dataset.type; const msg = cb.closest('.msg'); const idx = msg ? +msg.dataset.i : -1;
  let src = '', lang = '', title = BLOCK_LABEL[type] || type;
  if (type === 'diagram' || type === 'chart') { src = cb.querySelector('.mm-src code')?.textContent || cb.querySelector('pre code')?.textContent || ''; lang = type === 'diagram' ? 'mermaid' : 'json'; const t = type === 'chart' ? (() => { try { return JSON.parse(src).title?.text; } catch { return ''; } })() : ''; if (t) title = t; else { const f = src.trim().split('\n', 1)[0]; if (type === 'diagram' && f) title = 'Диаграмма · ' + f.trim().split(/\s+/)[0]; } }
  else if (type === 'code') { const code = cb.querySelector('pre code'); src = code?.textContent || ''; lang = ((code?.className.match(/language-([\w+-]+)/) || [])[1] || cb.dataset.lang || '').toLowerCase(); title = 'Код' + (lang ? ' · ' + lang : ''); }
  else if (type === 'table') { const t = cb.querySelector('table'); src = t ? [...t.rows].map((r) => [...r.cells].map((c) => `"${c.textContent.trim().replace(/"/g, '""')}"`).join(',')).join('\n') : ''; lang = 'csv'; title = 'Таблица' + (t ? ` · ${t.rows.length - 1} строк` : ''); }
  else if (type === 'photo') { const im = cb.querySelector('img'); src = im?.currentSrc || im?.src || ''; title = im?.alt ? 'Фото · ' + im.alt : 'Фото'; }
  return { cb, type, src, lang, title, idx };
}

export class ArtifactPanel {
  constructor(col) {
    this.col = col; this.list = []; this.cur = -1; this.tab = 'view'; this.opener = null;
    const a = document.createElement('div'); a.className = 'art'; a.hidden = true; a.setAttribute('role', 'region'); a.setAttribute('aria-label', 'Панель артефактов');   /* region, не aside: aside внутри section.col — вложенный landmark (axe) */
    a.innerHTML = `<header class="art-h"><div class="art-tabs" role="tablist" aria-label="Артефакты диалога"></div><div class="art-act">
      <button type="button" class="art-b" data-a="copy" title="Копировать исходник">${icon('copy', 15)}<span>Копировать</span></button>
      <button type="button" class="art-b" data-a="dl" title="Скачать">${icon('download', 15)}<span>Скачать</span></button>
      <button type="button" class="art-b art-x" data-a="close" aria-label="Закрыть панель">${icon('x', 16)}</button></div></header>
      <div class="art-sub"><div class="art-ttl"></div><div class="art-seg" role="tablist" aria-label="Режим просмотра"><button type="button" role="tab" data-tab="view" aria-selected="true" tabindex="0">Вид</button><button type="button" role="tab" data-tab="src" aria-selected="false" tabindex="-1">Исходник</button></div></div>
      <div class="art-body" tabindex="0"></div>`;
    col.append(a); this.el = a;
    a.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.a === 'close') this.close(); else if (b.dataset.a === 'copy') this.#copy(); else if (b.dataset.a === 'dl') this.#download();
      else if (b.dataset.tab) { this.tab = b.dataset.tab; this.#show(); } else if (b.dataset.k != null) this.#select(+b.dataset.k); });
    a.addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.stopPropagation(); this.close(); return; }
      const tl = e.target.closest?.('[role=tablist]'); if (!tl || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;   /* WAI-ARIA tabs: стрелки/Home/End, roving tabindex */
      const tabs = [...tl.querySelectorAll('[role=tab]')]; const i = tabs.indexOf(e.target.closest('[role=tab]')); if (i < 0) return; e.preventDefault();
      const n = e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : (i + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length; tabs[n].click(); (tl.querySelector('[role=tab][aria-selected=true]') || tabs[n]).focus(); });
    col.addEventListener('click', (e) => { const o = e.target.closest('.cb-open'); if (o) { e.preventDefault(); this.open(o.closest('.cb'), o); } });
    this.ro = new ResizeObserver(() => this.#layout()); this.ro.observe(col);
  }
  get isOpen() { return !this.el.hidden; }
  #layout() { const wide = this.col.clientWidth >= 1000; this.col.classList.toggle('art-side', this.isOpen && wide); this.col.classList.toggle('art-over', this.isOpen && !wide); }
  collect() { return [...this.col.querySelectorAll('.msg.assistant .cb')].filter((c) => TYPES.includes(c.dataset.type) && !c.dataset.pending).map(describe); }
  open(cb, opener) {
    this.list = this.collect(); this.cur = Math.max(0, this.list.findIndex((x) => x.cb === cb)); this.opener = opener || null; this.tab = 'view';
    this.el.hidden = false; this.col.classList.add('art-open'); this.#layout(); this.#tabs(); this.#show(); requestAnimationFrame(() => this.el.querySelector('.art-x')?.focus({ preventScroll: true }));
  }
  close() { this.el.hidden = true; this.col.classList.remove('art-open', 'art-side', 'art-over'); this.el.querySelector('.art-body').replaceChildren(); this.opener?.isConnected && this.opener.focus?.({ preventScroll: true }); }
  #tabs() { this.el.querySelector('.art-tabs').innerHTML = this.list.map((a, k) => `<button type="button" role="tab" class="art-t" data-k="${k}" aria-selected="${k === this.cur}" tabindex="${k === this.cur ? 0 : -1}" title="${esc(a.title)}">${icon(ICON[a.type] || 'sparkles', 14)}<span>${esc(a.title.length > 26 ? a.title.slice(0, 25) + '…' : a.title)}</span></button>`).join(''); }
  #select(k) { this.cur = k; this.tab = 'view'; this.#tabs(); this.#show(); this.list[k]?.cb.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
  async #show() {
    const a = this.list[this.cur]; const body = this.el.querySelector('.art-body'); if (!a) { body.innerHTML = '<p class="dim art-none">В этом диалоге пока нет артефактов (схем, графиков, кода, таблиц, фото).</p>'; return; }
    this.el.querySelector('.art-ttl').textContent = a.title + (a.idx >= 0 ? ` · сообщение ${a.idx + 1}` : '');
    this.el.querySelectorAll('.art-seg button').forEach((b) => { const on = b.dataset.tab === this.tab; b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1; });
    this.el.querySelector('[data-a=dl] span').textContent = { diagram: 'SVG', chart: 'PNG', code: 'Файл', table: 'CSV', photo: 'Открыть' }[a.type] || 'Скачать';
    this.el.querySelector('[data-a=copy]').hidden = a.type === 'photo';
    body.dataset.type = a.type;
    if (this.tab === 'src' && a.type !== 'photo') { const pre = document.createElement('pre'); pre.className = 'art-src'; const c = document.createElement('code'); c.textContent = a.src; pre.append(c); body.replaceChildren(pre); return; }
    if (a.type === 'diagram') { const svg = a.cb.querySelector('.mm-svg svg'); body.innerHTML = svg ? `<div class="art-fit">${svg.outerHTML}</div>` : '<p class="dim art-none">Диаграмма ещё не отрисована (или не построилась — см. «Исходник»).</p>'; body.querySelector('svg')?.removeAttribute('style'); }
    else if (a.type === 'chart') { body.innerHTML = '<pre><code class="language-echarts"></code></pre>'; body.querySelector('code').textContent = a.src; await renderCharts(body); body.querySelector('.ec-cv') && (body.querySelector('.ec-cv').style.height = 'min(60vh,520px)'); }
    else if (a.type === 'code') { const pre = a.cb.querySelector('pre'); body.innerHTML = `<div class="art-code">${pre ? pre.outerHTML : ''}</div>`; }
    else if (a.type === 'table') { const t = a.cb.querySelector('table'); body.innerHTML = `<div class="art-tbl">${t ? t.outerHTML : ''}</div>`; }
    else if (a.type === 'photo') { const im = a.cb.querySelector('img'); body.innerHTML = `<figure class="art-ph"><img alt="${esc(im?.alt || '')}"><figcaption>${esc(a.cb.querySelector('figcaption')?.textContent || '')}</figcaption></figure>`; body.querySelector('img').src = a.src; body.querySelector('img').addEventListener('click', () => openPhoto(a.src, im?.alt)); }
  }
  async #copy() { const a = this.list[this.cur]; if (!a) return; let ok = true; try { await navigator.clipboard.writeText(a.src); } catch { ok = false; } this.#flash(ok ? 'Скопировано' : 'Копирование не разрешено браузером'); }
  #download() {
    const a = this.list[this.cur]; if (!a) return;
    if (a.type === 'diagram') { const s = a.cb.querySelector('.mm-svg svg'); if (s) dl('diagram.svg', new Blob([new XMLSerializer().serializeToString(s)], { type: 'image/svg+xml' })); else dl('diagram.mmd', new Blob([a.src], { type: 'text/plain' })); }
    else if (a.type === 'chart') { const b = this.el.querySelector('.ec-host [data-a=png]'); if (b) b.click(); else dl('chart.json', new Blob([a.src], { type: 'application/json' })); }
    else if (a.type === 'code') dl('code.' + (EXT[a.lang] || 'txt'), new Blob([a.src], { type: 'text/plain' }));
    else if (a.type === 'table') dl('table.csv', new Blob(['﻿' + a.src], { type: 'text/csv' }));
    else if (a.type === 'photo') window.open(a.src, '_blank', 'noopener,noreferrer');
  }
  #flash(t) { const b = this.el.querySelector('[data-a=copy] span'); const o = b.textContent; b.textContent = t; setTimeout(() => { b.textContent = o; }, 1400); }
}

/** вставить кнопку «Открыть в панели» в готовые блоки */
export function addOpenButtons(root) {
  root.querySelectorAll('.cb[data-type]').forEach((cb) => {
    if (!TYPES.includes(cb.dataset.type) || cb.dataset.pending || cb.querySelector(':scope .cb-open')) return;
    const b = document.createElement('button'); b.type = 'button'; b.className = 'cb-open'; b.setAttribute('aria-label', 'Открыть в панели артефактов'); b.title = 'Открыть в панели'; b.innerHTML = icon('maximize', 14);
    const slot = cb.querySelector(':scope > .cb-h .cb-x') || cb.querySelector('.code-a'); if (slot) { b.classList.add('in-h'); slot.append(b); } else cb.append(b);
  });
}
