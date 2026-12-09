/* NOX · liveStore (OPUS-01): ЕДИНСТВЕННЫЙ источник всех живых UI. GET /live/signals (снимок) + SSE /live/stream.
   Схема снимка: presence·cascade·cores·context·advisors·idle·load·ledger_tail. Поля нет → get() === undefined → компоненты показывают «н/д»/скрыты.
   Сервер недоступен → snapshot=null за ≤2 с (SSE onerror = мгновенно; опрос 2 с пока вкладка видима). Имитаций нет: без данных — честный HOLD/OFFLINE. */
import { call } from '../api.js';
let sseOff = 0, snap = null, status = 'NA', reason = 'ещё не опрашивалось', ts = 0, es = null, timer = 0, started = false;
const subs = new Set(), emit = () => subs.forEach((f) => { try { f(snap, status); } catch { /* */ } });
export const liveStore = {
  get status() { return status; }, get reason() { return reason; }, get ts() { return ts; },
  get(path) { if (!snap) return undefined; return path.split('.').reduce((o, k) => (o == null ? undefined : o[k]), snap); },
  subscribe(fn) { subs.add(fn); start(); fn(snap, status); return () => subs.delete(fn); }
};
function set(s, st, why) { snap = s; status = st; reason = why || ''; ts = Date.now(); emit(); }
async function pull() {
  if (document.hidden) return;
  const r = await call('/live/signals', { timeout: 1800 });
  if (r.cls.status === 'LIVE' && r.data && typeof r.data === 'object') set(r.data, 'LIVE', ''); else set(null, r.cls.status, r.cls.reason);
}
function sse() {
  if (es || Date.now() < sseOff || typeof EventSource === 'undefined') return;
  try { es = new EventSource('/live/stream'); es.onmessage = (e) => { try { const d = JSON.parse(e.data); set({ ...(snap || {}), ...d }, 'LIVE', ''); } catch { /* кадр не JSON */ } }; es.onerror = () => { es?.close(); es = null; sseOff = Date.now() + 30000; pull(); }; } catch { es = null; }
}
function start() { if (started) return; started = true; pull().then(() => { if (status === 'LIVE') sse(); }); timer = setInterval(() => { if (!es) pull().then(() => { if (status === 'LIVE') sse(); }); }, 2000); document.addEventListener('visibilitychange', () => { if (!document.hidden) pull(); }); }
