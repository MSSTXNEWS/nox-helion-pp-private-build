/* Общий набор для разделов на реальных данных (H13, DSN-089): карточки источника /v7/* и честные HOLD.
   Данные — только из ответа эндпоинта (api.call → classify). Нет данных → «н/д» / HOLD с причиной, ничего не имитируется. */
import { call } from '../api.js';
import { TEMPLATES } from '../routes.js';

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const S2 = 'панель S2 выключена (старые /api/* → 503 по MAP.md); бэкенда на S1 нет';

export function kv(d) {
  if (d == null) return '';
  const o = d.data && typeof d.data === 'object' ? d.data : d;
  if (Array.isArray(o)) return `<p class="dim">записей: ${o.length}</p>` + (o.length ? `<ul class="mono" style="margin:6px 0 0;padding-left:18px">${o.slice(0, 8).map((x) => `<li>${esc(typeof x === 'object' ? JSON.stringify(x).slice(0, 140) : x)}</li>`).join('')}</ul>` : '');
  const rows = Object.entries(o).filter(([k]) => k !== 'status').slice(0, 14);
  return rows.length ? `<dl style="display:grid;grid-template-columns:max-content 1fr;gap:3px 14px;margin:8px 0 0">${rows.map(([k, v]) => `<dt class="dim mono">${esc(k)}</dt><dd class="mono" style="margin:0;overflow-wrap:anywhere">${esc(typeof v === 'object' ? JSON.stringify(v).slice(0, 160) : v)}</dd>`).join('')}</dl>` : '';
}

/* карточка источника: статус берётся из ответа сервера (nox-state), тело — только при LIVE */
export function sourceCard(id, title, ep, { method = 'GET', body, note = '' } = {}) {
  return `<section class="panel" data-ep="${esc(id)}" data-url="${esc(ep)}" data-method="${method}" ${body ? `data-body='${esc(JSON.stringify(body))}'` : ''}>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">${esc(title)}</h2><nox-state compact></nox-state><span class="mono dim">${esc(method)} ${esc(ep)}</span></div>
    ${note ? `<p class="dim" style="margin:6px 0 0">${note}</p>` : ''}<div class="body"></div></section>`;
}

export function holdCard(title, reason, extra = '') {
  return `<section class="panel"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">${esc(title)}</h2><nox-state status="HOLD" reason="${esc(reason)}" source="MAP.md"></nox-state></div><p class="hold-note" style="margin:8px 0 0">${esc(reason)}</p>${extra ? `<p style="margin:8px 0 0">${extra}</p>` : ''}</section>`;
}

export async function fillSources(el, signal) {
  await Promise.all([...el.querySelectorAll('[data-ep]')].map(async (c) => {
    const body = c.dataset.body ? JSON.parse(c.dataset.body) : undefined;
    const r = await call(c.dataset.url, { method: c.dataset.method, body, signal });
    if (signal.aborted) return;
    c.querySelector('nox-state').apply(r.cls);
    c.querySelector('.body').innerHTML = r.cls.status === 'LIVE' ? kv(r.data) : `<p class="hold-note" style="margin:8px 0 0">${esc(r.cls.status)}: ${esc(r.cls.reason)}</p>`;
  }));
}

/* каркас страницы: заголовок, сетка карточек; build(ctx) → массив HTML-карточек. Возвращает функцию очистки. */
export function mountReal(el, ctx, build) {
  const { route } = ctx, ac = new AbortController();
  el.innerHTML = `<div class="page"><div class="page-h"><h1>${esc(route.title)}</h1><span class="chip dim mono">${route.tpl} · ${esc(TEMPLATES[route.tpl] || '')}</span></div><div class="cb" style="display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr))">${build(ctx).join('')}</div></div>`;
  fillSources(el, ac.signal);
  return () => ac.abort();
}
