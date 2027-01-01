/* NOX · nxs — общий каркас экранов UNIVERSE и атласа. Данные только локальные (localStorage/IndexedDB) либо ответ сервера; нет ответа — «Нет данных». */
import { call } from '../api.js';

const BASE = new URL('../../', import.meta.url);
export const url = (p) => new URL(p, BASE).href;
const loaded = new Map();
export function script(rel) {
  if (!loaded.has(rel)) loaded.set(rel, new Promise((ok, no) => { const s = document.createElement('script'); s.src = url(rel); s.onload = ok; s.onerror = () => { loaded.delete(rel); no(new Error('не загрузился ' + rel)); }; document.head.append(s); }));
  return loaded.get(rel);
}
export function css(rel) { if (!loaded.has(rel)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = url(rel); document.head.append(l); loaded.set(rel, 1); } }
export const mod = (rel) => import(url(rel));
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function h(tag, attrs, ...kids) {
  const [t, ...cls] = tag.split('.'); const e = document.createElement(t || 'div'); if (cls.length) e.className = cls.join(' ');
  for (const [k, v] of Object.entries(attrs || {})) { if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'html') e.innerHTML = v; else if (k === 'style') e.style.cssText = v; else if (k in e && typeof v !== 'string') e[k] = v; else e.setAttribute(k, v === true ? '' : v); }
  // родные append/replaceChildren печатают null текстом: для наших узлов пустые значения отбрасываем
  const clean = (list) => list.flat().filter((x) => x != null && x !== false);
  e.append = (...k) => Element.prototype.append.apply(e, clean(k)); e.replaceChildren = (...k) => Element.prototype.replaceChildren.apply(e, clean(k));
  e.append(...kids); return e;
}
export const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
export const today = () => new Date().toLocaleDateString('sv');
export const day = (iso) => (iso ? new Date(iso).toLocaleDateString('ru', { day: '2-digit', month: 'short', year: 'numeric' }) : '');
export const pic = (n, thumb) => url(`vendor/pics/${thumb ? 't/' : ''}${n}.webp`);

export function store(id) {
  const key = 'nox.nxs.' + id; let data; try { data = JSON.parse(localStorage.getItem(key)) || {}; } catch { data = {}; }
  return {
    get: (k, d) => (data[k] ?? d),
    set(k, v) { data[k] = v; try { localStorage.setItem(key, JSON.stringify(data)); } catch { toast('Память браузера переполнена — не сохранено'); } return v; },
  };
}
/* крупные файлы (картинки, видео) — IndexedDB */
const idb = () => new Promise((ok, no) => { const r = indexedDB.open('nox-nxs', 1); r.onupgradeneeded = () => r.result.createObjectStore('f', { keyPath: 'id' }); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const tx = async (mode, fn) => { const db = await idb(); return new Promise((ok, no) => { const t = db.transaction('f', mode), q = fn(t.objectStore('f')); t.oncomplete = () => { db.close(); ok(q?.result); }; t.onerror = () => no(t.error); }); };
export const files = { put: (r) => tx('readwrite', (s) => s.put(r)), del: (id) => tx('readwrite', (s) => s.delete(id)), all: async (kind) => ((await tx('readonly', (s) => s.getAll())) || []).filter((r) => r.kind === kind) };

export function toast(text) { const t = h('div.nxs-toast', { role: 'status' }, text); document.body.append(t); setTimeout(() => t.remove(), 2600); }
export function download(name, data, type = 'application/json') { const a = h('a', { href: typeof data === 'string' && data.startsWith('data:') ? data : URL.createObjectURL(new Blob([data], { type })), download: name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }

export function nodata(reason) { return h('div.nnd', null, h('i', { 'aria-hidden': 'true' }), h('b', null, 'Нет данных'), h('span', null, reason || '')); }
export function dot(state) { return h('em.dot', { 'data-s': state, title: state }, state === 'LIVE' ? 'LIVE' : state === 'HOLD' ? 'HOLD' : state === 'LOCAL' ? 'локально' : 'нет данных'); }

/** кольцо: v — доля 0..1 или null (нет данных) */
export function ring(v, label, size = 96) {
  const has = typeof v === 'number' && isFinite(v), p = has ? Math.max(0, Math.min(1, v)) : 0;
  return h('figure.ring', { style: `--s:${size}px` }, h('div', { html: `<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="44" class="tr"/><circle cx="50" cy="50" r="44" class="va" pathLength="100" stroke-dasharray="${p * 100} 100"/><circle cx="50" cy="50" r="35" class="tk"/></svg><b>${has ? Math.round(p * 100) + '%' : '—'}</b>` }), h('figcaption', null, label));
}

/** форма: fields = [[name, label, type|options[], required]] */
export function form(fields, submit, onSubmit) {
  const f = h('form.nf', { onsubmit: (e) => { e.preventDefault(); const o = Object.fromEntries(new FormData(f)); onSubmit(o, f); f.reset(); for (const s of f.querySelectorAll('[data-def]')) s.value = s.dataset.def; } });
  for (const [name, label, type = 'text', req] of fields) {
    let c;
    if (Array.isArray(type)) c = h('select', { name, 'aria-label': label }, type.map((o) => h('option', { value: o }, o)));
    else if (type === 'area') c = h('textarea', { name, placeholder: label, 'aria-label': label, rows: 2, required: !!req });
    else c = h('input', { name, type, placeholder: label, 'aria-label': label, title: label, required: !!req, step: type === 'number' ? 'any' : null });
    if (type === 'date') { c.value = today(); c.dataset.def = today(); }
    f.append(c);
  }
  f.append(h('button.btn.pri', { type: 'submit' }, submit));
  return f;
}
export const btn = (text, onclick, cls = '') => h('button.btn' + (cls ? '.' + cls : ''), { type: 'button', onclick }, text);
export const xbtn = (onclick) => h('button.x', { type: 'button', 'aria-label': 'Удалить', title: 'Удалить', onclick: (e) => { e.stopPropagation(); onclick(); } }, '×');
export const empty = (t) => h('p.mut', null, t);

const ECH = ['#e8a254', '#b9482f', '#f3d9a4', '#8a6a4a', '#d9702c', '#9c9188', '#6f4b33', '#ffcf8f'];

/** экран: возвращает P с панелями, таймерами и автоматической очисткой */
export function screen(el, { id, title, sub, bg, areas, cols, rows, tone }) {
  css('src/nxs/nxs.css'); css('vendor/augmented-ui/augmented-ui.min.css');
  const off = [], ac = new AbortController();
  const tools = h('div.nxs-tools');
  const grid = h('div.nxs-grid', { style: `--areas:${areas};--cols:${cols};--rows:${rows || 'auto'}` });
  const root = h('section.nxs', { 'data-id': id, 'data-tone': tone, 'aria-label': title },
    h('div.nxs-bg', { style: `background-image:url(${pic(bg)})`, 'aria-hidden': 'true' }),
    h('header.nxs-head', null, h('i.sun', { 'aria-hidden': 'true' }), h('div', null, h('h1', null, title), h('p', null, sub)), tools), grid);
  el.append(root);
  const P = {
    id, root, grid, tools, signal: ac.signal, db: store(id), dead: false,
    off: (fn) => off.push(fn),
    every(ms, fn) { const t = setInterval(() => { if (!document.hidden) fn(); }, ms); off.push(() => clearInterval(t)); },
    raf(fn) { let r, last = 0; const loop = (t) => { r = requestAnimationFrame(loop); if (document.hidden || t - last < 32) return; last = t; fn(t / 1000); }; if (reduced()) { fn(0); return; } r = requestAnimationFrame(loop); off.push(() => cancelAnimationFrame(r)); },
    on(target, ev, fn) { target.addEventListener(ev, fn, { signal: ac.signal }); },
    panel(area, name, { cls = '', extra, frame = true } = {}) {
      const body = h('div.pb'); const head = name ? h('header', null, h('h2', null, name), extra) : null;
      const p = h('section.p' + (cls ? '.' + cls.split(' ').join('.') : ''), { style: `grid-area:${area}`, 'data-augmented-ui': frame ? 'tl-clip br-clip border' : null }, head, body);
      grid.append(p); body.panel = p; body.head = head; return body;
    },
    async chart(box, option) {
      await script('vendor/echarts/echarts.min.js'); if (P.dead) return null;
      const c = window.echarts.init(box, null, { renderer: 'canvas' });
      const base = { color: ECH, backgroundColor: 'transparent', textStyle: { color: '#d8c8b4', fontFamily: 'inherit' }, animation: !reduced(), tooltip: { confine: true, backgroundColor: '#1a120c', borderColor: '#e8a25466', textStyle: { color: '#f3e9dc' } } };
      c.setOption({ ...base, ...option });
      const ro = new ResizeObserver(() => c.resize()); ro.observe(box); off.push(() => { ro.disconnect(); c.dispose(); });
      return { set: (o) => c.setOption({ ...base, ...o }, true), raw: c };
    },
    /** сервер: показываем ответ только если он LIVE */
    server(box, path, render) {
      box.replaceChildren(h('p.mut', null, 'Запрос ' + path + '…'));
      call(path, { timeout: 5000, signal: ac.signal }).then((r) => { if (P.dead) return; const c = r.cls; if (c.status === 'LIVE' && render) box.replaceChildren(render(r.data)); else if (c.status === 'LIVE') box.replaceChildren(h('pre.raw', null, JSON.stringify(r.data, null, 1).slice(0, 1500))); else box.replaceChildren(nodata(`${path} · ${c.reason}`)); });
    },
    dispose() { P.dead = true; ac.abort(); off.reverse().forEach((f) => { try { f(); } catch (e) { console.warn('nxs', e); } }); },
  };
  return P;
}
/** пустое состояние по ТЗ: живой кадр, объяснение и одна кнопка действия (без выдуманных данных) */
export function blank({ p = 'rings', title, text, action, onclick, cls = '' }) {
  return h('div.nblank' + (cls ? '.' + cls : ''), null, h('i.kb', { style: `background-image:url(${pic(p)})`, 'aria-hidden': 'true' }), h('i.seal', { 'aria-hidden': 'true' }),
    h('b', null, title), text ? h('span', null, text) : null, action ? h('button.btn.pri', { type: 'button', onclick }, action) : null);
}
/** накрыть пустую область (график, таблицу) пустым состоянием; show=false — убрать */
export function veil(box, show, o) {
  box.querySelector(':scope > .nblank')?.remove();
  box.classList.toggle('veiled', !!show);
  if (show) box.append(blank({ ...o, cls: 'over' }));
}
/** перевести человека к первому действию: фокус на поле и мягкая подсветка */
export function goto(root, sel) { const e = root.querySelector(sel); if (!e) return; e.scrollIntoView({ block: 'center', behavior: reduced() ? 'auto' : 'smooth' }); e.focus({ preventScroll: true }); const p = e.closest('.p') || e; p.classList.remove('ping'); void p.offsetWidth; p.classList.add('ping'); }

export const axis = (o) => ({ axisLine: { lineStyle: { color: '#e8a25440' } }, axisLabel: { color: '#bfae97', fontSize: 10 }, splitLine: { lineStyle: { color: '#ffffff10' } }, ...o });
