/* NOX · адаптер статусов плиток-сервисов (экосистема): GET /v7/health/routes (read-only; эндпоинт добавляет исполнитель K1 из health_contract.py).
   Единый контракт (согласован с H-W1/Сонетом-A, 19.12):
     { "routes": { "<route.id>": { "state": "works|hold|no-data", "reason": "…", "ts": <unix ms> } }, "events": { "<route.id>": <целое ≥0> } }
   Правила: «works» только из реального ответа; нет эндпоинта/ошибка/нет записи → «Нет данных»; счётчик — только целое ≥0 из источника.
   Ничего не выдумывает, ничего не пишет на сервер. Применяет значения к отрисованным плиткам .mk-tile[data-app] (data-status, .mk-st, .mk-cnt). */
import { call } from './api.js';

export const STATUS_URL = '/v7/health/routes';
const STATE = { works: 'works', hold: 'hold', 'no-data': 'no-data' };
const LABEL = { works: 'Работает', hold: 'HOLD: нет эндпоинта', 'no-data': 'Нет данных' };

/* Чистая функция: сырой ответ → { [id]: { status, reason, events } }; не по контракту → {}. */
export function normalize(body) {
  const out = {};
  const src = body && typeof body === 'object' ? body.routes : null;
  if (!src || typeof src !== 'object') return out;
  for (const [id, v] of Object.entries(src)) {
    const status = STATE[String(v && typeof v === 'object' ? v.state : '').toLowerCase()] || 'no-data';
    const ev = body.events && body.events[id];
    out[id] = { status, reason: v && v.reason ? String(v.reason) : '', events: Number.isInteger(ev) && ev >= 0 ? ev : null };
  }
  return out;
}

export async function loadStatus(fetcher = call) {
  try {
    const r = await fetcher(STATUS_URL);
    if (!r || r.status !== 'LIVE') return { ok: false, map: {}, why: r?.reason || r?.status || 'нет ответа' };
    return { ok: true, map: normalize(r.data) };
  } catch (e) { return { ok: false, map: {}, why: String(e.message || e) }; }
}

/* Плитки без записи получают «Нет данных» — «Работает» по умолчанию не бывает. */
export function applyToTiles(map, root = document) {
  root.querySelectorAll('.mk-tile[data-app]').forEach((t) => {
    const e = map[t.dataset.app]; const status = e ? e.status : 'no-data';
    t.dataset.status = status;
    const st = t.querySelector('.mk-st'); if (st) st.textContent = LABEL[status];
    let c = t.querySelector('.mk-cnt');
    if (e && e.events != null) {
      if (!c) { c = document.createElement('span'); c.className = 'mk-cnt'; t.append(c); }
      c.textContent = String(e.events); c.setAttribute('aria-label', 'событий: ' + e.events);
    } else if (c) c.remove();
    t.setAttribute('aria-label', (t.querySelector('b')?.textContent || '') + ', ' + LABEL[status] + (e && e.events != null ? ', событий: ' + e.events : ''));
  });
}

let timer = 0, last = {}, busy = false;
export async function start(every = 30000) {
  const tick = async () => { if (document.hidden) return; last = (await loadStatus()).map; applyToTiles(last); };
  await tick(); clearInterval(timer); timer = setInterval(tick, every);
  new MutationObserver(() => { if (busy) return; busy = true; try { applyToTiles(last); } finally { busy = false; } }).observe(document.body, { childList: true, subtree: true });
}
