/* NOX · §13 общий кит: локальная БД (Dexie, nox-nx13), формы, CRUD-список, честный HOLD. Всё хранится в браузере. */
import Dexie from '../../vendor/dexie/dexie.mjs';
export const ndb = new Dexie('nox-nx13');
ndb.version(1).stores({ items: 'id, kind, ts', logs: '++id, kind, ts' });
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'i' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7));
export const all = (kind) => ndb.items.where('kind').equals(kind).toArray();
export const put = async (kind, o) => { o.id ||= uid(); o.kind = kind; o.ts = Date.now(); await ndb.items.put(o); return o; };
export const del = (id) => ndb.items.delete(id);
export const dayKey = (d = new Date()) => { const z = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`; };
export const cssOnce = () => { if (document.getElementById('nx13-css')) return; const l = document.createElement('link'); l.id = 'nx13-css'; l.rel = 'stylesheet'; l.href = new URL('./nx13.css', import.meta.url).href; document.head.append(l); };
export const chip = (t, cls = '') => `<span class="nx-chip ${cls}">${esc(t)}</span>`;
export const holdBox = (reason) => `<div class="nx-hold" role="note"><nox-state status="HOLD" compact reason="${esc(reason)}"></nox-state><span>${esc(reason)}</span></div>`;
export const head = (r, extra = '') => `<div class="page-h"><h1>${esc(r.title)}</h1><span class="dim">${esc(r.next || '')}</span>${chip('ЛОКАЛЬНО', 'ok')}${extra}</div>`;
export const lsGet = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
export const lsSet = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* квота */ } };
export const copy = async (t) => { try { await navigator.clipboard.writeText(t); return true; } catch { const a = document.createElement('textarea'); a.value = t; document.body.append(a); a.select(); const ok = document.execCommand?.('copy'); a.remove(); return !!ok; } };
export const download = (name, text, mime = 'text/plain') => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: mime + ';charset=utf-8' })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); };
export const toast = (t) => { import('../kits/nox-toast.js').then((m) => m.toast(t)); };   /* P4 DEF-110: единый слой */
/* поле: {k,l,t:'text|num|date|sel|area|range',o:[...],d:default,min,max} */
export function fieldHtml(f, v) {
  const val = v ?? f.d ?? '', id = 'f_' + f.k;
  const lab = `<label for="${id}">${esc(f.l)}</label>`;
  if (f.t === 'area') return `<div class="nx-f">${lab}<textarea id="${id}" class="nx-in" data-k="${f.k}" rows="${f.rows || 3}" placeholder="${esc(f.p || '')}">${esc(val)}</textarea></div>`;
  if (f.t === 'sel') return `<div class="nx-f">${lab}<select id="${id}" class="nx-in" data-k="${f.k}">${f.o.map((o) => `<option ${String(o) === String(val) ? 'selected' : ''}>${esc(o)}</option>`).join('')}</select></div>`;
  const ty = f.t === 'num' ? 'number' : f.t === 'range' ? 'range' : f.t === 'date' ? 'date' : 'text';
  return `<div class="nx-f">${lab}<input id="${id}" class="nx-in" data-k="${f.k}" type="${ty}" value="${esc(val)}" ${f.min != null ? `min="${f.min}"` : ''} ${f.max != null ? `max="${f.max}"` : ''} ${f.step ? `step="${f.step}"` : ''} placeholder="${esc(f.p || '')}" ${f.t === 'num' ? 'inputmode="decimal"' : ''}></div>`;
}
export function readForm(root, fields) {
  const o = {};
  for (const f of fields) { const n = root.querySelector(`[data-k="${f.k}"]`); if (!n) continue; o[f.k] = f.t === 'num' || f.t === 'range' ? (n.value === '' ? null : Number(n.value)) : n.value.trim(); }
  return o;
}
/* CRUD по виду: форма добавления/правки + список. opts.row(item)→html, opts.after(items) — хук, opts.sort, opts.req — обязательное поле */
export function crud(el, kind, fields, opts = {}) {
  const host = document.createElement('div'); host.className = 'nx-crud'; el.append(host);
  let edit = null;
  const draw = async () => {
    let items = await all(kind); if (opts.sort) items.sort(opts.sort);
    host.innerHTML = `<form class="nx-form panel" autocomplete="off"><h2>${esc(opts.formTitle || 'Добавить')}</h2><div class="nx-fg">${fields.map((f) => fieldHtml(f, edit?.[f.k])).join('')}</div>
      <div class="nx-row"><button class="nx-b p" type="submit">${edit ? 'Сохранить' : 'Добавить'}</button>${edit ? '<button class="nx-b" type="button" data-act="cancel">Отмена</button>' : ''}</div></form>
      <div class="nx-list">${items.length ? (opts.render ? opts.render(items) : items.map((it) => `<article class="panel nx-item" data-id="${it.id}">${opts.row(it)}<div class="nx-row"><button class="nx-b" data-act="edit" data-id="${it.id}">Правка</button><button class="nx-b d" data-act="del" data-id="${it.id}" aria-label="Удалить">Удалить</button></div></article>`).join('')) : `${opts.ghost ? `<section class="panel nx-ghost" aria-label="Так будет выглядеть">${opts.ghost()}<p class="dim nx-ghost-n">пример структуры — появится с первой записью</p></section>` : ''}<div class="panel nx-empty">${esc(opts.empty || 'Пока пусто. Добавьте первую запись слева — она сохранится только в этом браузере.')}</div>`}</div>`;
    opts.after?.(host, items, draw);
  };
  host.addEventListener('submit', async (e) => { e.preventDefault(); const v = readForm(host, fields); if (opts.req && (v[opts.req] === '' || v[opts.req] == null)) { toast('Заполните поле «' + fields.find((f) => f.k === opts.req).l + '»'); return; } await put(kind, { ...(edit || {}), ...v }); edit = null; draw(); });
  host.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-act]'); if (!b) return; const id = b.dataset.id;
    if (b.dataset.act === 'del') { const it = await ndb.items.get(id); await del(id); draw(); toast('Удалено'); opts.onDel?.(it); }
    else if (b.dataset.act === 'edit') { edit = await ndb.items.get(id); draw(); host.querySelector('form')?.scrollIntoView({ block: 'nearest' }); }
    else if (b.dataset.act === 'cancel') { edit = null; draw(); }
  });
  draw();
  return { draw };
}
export const stat = (k, v, sub = '') => `<div class="panel nx-stat"><span class="dim">${esc(k)}</span><b>${esc(v)}</b>${sub ? `<span class="dim">${esc(sub)}</span>` : ''}</div>`;
