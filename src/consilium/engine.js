/* NOX · клиент движка консилиума (/home/claude/consilium_build: FastAPI). Логику НЕ дублирует: шлёт POST /council, слушает SSE,
   при обрыве/перезагрузке восстанавливает по журналу GET /council/{id}. База: ?council=URL | localStorage nox.council.base | тот же origin. */
import { parseSSE } from './model.js';
import { call } from '../api.js';
import { url as cfgUrl, COUNCIL_BASE } from '../config.js';
export const base = () => { try { const q = new URLSearchParams(location.hash.split('?')[1] || '').get('council'); if (q) { localStorage.setItem('nox.council.base', q); } return (q || localStorage.getItem('nox.council.base') || COUNCIL_BASE || '').replace(/\/$/, ''); } catch { return COUNCIL_BASE || ''; } };
const U = (p) => (base() ? base() + p : cfgUrl(p));
export const health = () => call(U('/council/health'), { timeout: 4000 });
export const registry = () => call(U('/council/registry'), { timeout: 4000 });
export const journal = (id) => call(U('/council/' + encodeURIComponent(id)), { timeout: 8000 });
export const stop = (id) => call(U('/council/' + encodeURIComponent(id) + '/stop'), { method: 'POST', timeout: 8000 });

/** Запуск: onEvent(event,data) на каждый кадр. Резолвится {ok, id, ended:'done'|'dropped'|'error', httpError?}.
    При обрыве потока без done — сам вызывает resume (журнал) и дочитывает недостающее. */
export async function run({ task, config, signal, onEvent, onId }) {
  let id = null, seen = 0, finished = false, error = null;
  const emit = (event, data) => { seen++; if (event === 'start' && data?.id) { id = data.id; onId?.(id); } if (event === 'done' || event === 'error') finished = true; if (event === 'error') error = String(data?.detail || data?.error || 'ошибка движка'); onEvent(event, data); };
  let res;
  try { res = await fetch(U('/council'), { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body: JSON.stringify({ task, config, stream: true }), signal }); }
  catch (e) { return { ok: false, ended: 'offline', error: e.name === 'AbortError' ? 'отменено' : 'движок недоступен (сеть)' }; }
  if (!res.ok) { let m = 'HTTP ' + res.status; try { const j = await res.json(); m = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail || j); } catch { /* не JSON */ } return { ok: false, ended: 'error', httpError: res.status, error: m }; }
  if (!/event-stream/.test(res.headers.get('content-type') || '')) return { ok: false, ended: 'offline', error: 'ответ не SSE (это не движок консилиума)' };
  try {
    const rd = res.body.getReader(), dec = new TextDecoder(); let buf = '';
    for (;;) { const { value, done } = await rd.read(); if (done) break; const p = parseSSE(buf + dec.decode(value, { stream: true })); buf = p.rest; p.events.forEach((e) => emit(e.event, e.data)); }
  } catch (e) { if (e.name === 'AbortError') return { ok: false, ended: 'aborted', id, error: 'отменено' }; /* обрыв → восстановление ниже */ }
  if (!finished && id) { const r = await resume(id, seen, onEvent, { signal }); return { ok: r.ok, id, ended: r.finished ? (r.ok ? 'done' : 'error') : 'dropped', resumed: true, error: r.error }; }
  return { ok: finished && !error, id, ended: error ? 'error' : finished ? 'done' : 'dropped', ...(error ? { error } : {}) };
}
/** Восстановление из журнала: отдаёт кадры начиная с `from`; пока сессия не завершена — опрос каждые 1.5 с. */
export async function resume(id, from, onEvent, { signal, every = 1500, maxTries = 400 } = {}) {
  let n = from || 0;
  for (let t = 0; t < maxTries && !signal?.aborted; t++) {
    const r = await journal(id);
    if (r.http === 404) return { ok: false, finished: false, error: 'сессия не найдена в журнале движка (перезапуск движка?)' };
    if (!r.ok || !r.data) { await new Promise((ok) => setTimeout(ok, every)); continue; }
    const ev = r.data.events || []; for (; n < ev.length; n++) onEvent(ev[n].event, ev[n].data);
    if (r.data.finished) { const failed = ev.find((e) => e.event === 'error'); return { ok: !failed, finished: true, ...(failed ? { error: String(failed.data?.detail || failed.data?.error || 'ошибка движка') } : {}) }; }
    await new Promise((ok) => setTimeout(ok, every));
  }
  return { ok: false, finished: false, error: 'журнал недоступен' };
}
