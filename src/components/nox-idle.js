/* NOX · клиентский сигнал простоя владельца (CAN-ALIVE-001/002/012, AUD2-P14/L01/L02). <=50 строк логики.
   60 с без pointer/key/touch/scroll/focus -> POST /owner/idle; любой ввод -> POST /owner/active (<=100 мс от события; throttle только для повторов).
   В сервер уходят ТОЛЬКО {device (случайный id вкладки), ts, visible}; содержимое ввода/позиции/клавиши не читаются и не передаются.
   Владелец может выключить: localStorage nox.idle.signal='off' (и серверный POST /owner/signal {enabled:false}); без сигнала поведение прежнее.
   Один тихий знак «уступил чату» (nox:yield) — рисуют дизайнеры; здесь только событие и aria-live. Нет ответа сервера -> знак не показываем (не имитируем). */
import { call } from '../api.js';
const IDLE_MS = 60000, THROTTLE_MS = 100, EVENTS = ['pointerdown', 'pointermove', 'keydown', 'touchstart', 'wheel', 'scroll', 'focus'];
const dev = (() => { try { let d = sessionStorage.getItem('nox.dev'); if (!d) { d = (crypto.randomUUID?.() || String(Date.now())).slice(0, 8); sessionStorage.setItem('nox.dev', d); } return d; } catch { return 'anon'; } })();
const off = () => { try { return localStorage.getItem('nox.idle.signal') === 'off'; } catch { return false; } };
let idle = false, timer = 0, lastSent = 0;
const send = (kind) => call('/owner/' + kind, { method: 'POST', body: { device: dev, ts: Date.now(), visible: !document.hidden }, timeout: 3000 });
async function goActive() {
  const t = performance.now(); if (t - lastSent < THROTTLE_MS && !idle) return; lastSent = t;
  const wasIdle = idle; idle = false; arm();
  if (!wasIdle || off()) return;                                   // активность без предшествующего простоя серверу не нужна (меньше шума и приватнее)
  const r = await send('active'); document.documentElement.dataset.noxIdle = 'active';
  if (r.cls.status === 'LIVE') document.dispatchEvent(new CustomEvent('nox:yield', { detail: { deadline_s: r.data?.deadline_s ?? null, ms: r.ms } }));
  document.dispatchEvent(new CustomEvent('nox:active', { detail: { ok: r.cls.status === 'LIVE' } }));
}
async function goIdle() {
  if (off()) return; idle = true; document.documentElement.dataset.noxIdle = 'idle';
  const r = await send('idle'); document.dispatchEvent(new CustomEvent('nox:idle', { detail: { ok: r.cls.status === 'LIVE', reason: r.cls.reason } }));
}
function arm() { clearTimeout(timer); timer = setTimeout(goIdle, IDLE_MS); }
export function startIdleSignal() {
  if (startIdleSignal.on) return; startIdleSignal.on = true;
  for (const e of EVENTS) addEventListener(e, goActive, { passive: true, capture: true });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) goActive(); });   // фон не считается активностью, возврат во вкладку — считается
  arm();
}
export const setIdleSignal = (on) => { try { localStorage.setItem('nox.idle.signal', on ? 'on' : 'off'); } catch { /* нет хранилища */ } if (!on) { clearTimeout(timer); idle = false; } else arm(); return call('/owner/signal', { method: 'POST', body: { enabled: !!on }, timeout: 3000 }); };
