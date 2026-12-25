/* D-B P0: клиент презенса (W8-32…35). Всё локально; на сервер НИЧЕГО не отправляется (приём nox:idle — HOLD: эндпоинт не подтверждён).
   • детектор простоя: nox:idle / nox:active (в событии только {since}; текст ввода не читается) • «пока вас не было» = реальный дифф локальных данных • напоминания (Dexie nox-mem) + Notification/Badging с согласием. */
import { mdb, LSj, LSw, fmtT } from '../mem/store.js';
import { db } from '../lib/db.js';
const K = { on: 'nox.presence.idle', ms: 'nox.presence.idle.ms', seen: 'nox.presence.lastSeen', away: 'nox.presence.away' };
export const enabled = () => localStorage.getItem(K.on) !== '0';
export const setEnabled = (v) => { localStorage.setItem(K.on, v ? '1' : '0'); v ? start() : stop(); dispatchEvent(new CustomEvent('nox:presence-cfg')); };
export const state = { idle: false, since: Date.now(), idleSince: 0 };
let timer, hb, rem, offs = [];
async function snapshotChanges(since) {
  const items = [], after = (t) => (t || 0) > since, th = LSj('nox.chat.threads', []).filter((t) => after(t.ts) && t.title !== 'Новый диалог'), nt = LSj('nox.notes', []).filter((n) => after(n.ts)), jr = LSj('nox.journal', []).filter((j) => after(j.ts));
  th.forEach((t) => items.push({ ts: t.ts, text: 'Диалог обновлён: ' + t.title, href: '#/chat' })); nt.forEach((n) => items.push({ ts: n.ts, text: 'Новая заметка: ' + String(n.t).slice(0, 60), href: '#/notes' }));
  jr.forEach((j) => items.push({ ts: j.ts, text: 'Журнал: ' + (j.title || j.cat), href: '#/journal' }));
  const cr = LSj('nox.consilium.last', null); if (cr && after(cr.ts || cr.at || cr.finished)) items.push({ ts: cr.ts || cr.at || cr.finished, text: 'Завершён прогон Совета', href: '#/consilium' });
  const b = await db.boards.get('main').catch(() => null); if (b && after(b.updatedAt)) items.push({ ts: b.updatedAt, text: 'Доска изменена', href: '#/board' });
  (await mdb.reminders.toArray()).filter((r) => r.fired && after(r.fired)).forEach((r) => items.push({ ts: r.fired, text: 'Сработало напоминание: ' + r.text, href: '#/home' }));
  return items.sort((a, b2) => b2.ts - a.ts).slice(0, 12);
}
async function wake(since) { const items = await snapshotChanges(since); if (items.length) LSw(K.away, { since, until: Date.now(), items, seen: 0 }); dispatchEvent(new CustomEvent('nox:away-updated')); }
function ms() { return Math.max(1000, +localStorage.getItem(K.ms) || 60000); }
function bump() { const t = Date.now(); if (state.idle) { state.idle = false; const s = state.idleSince; state.since = t; dispatchEvent(new CustomEvent('nox:active', { detail: { since: s, at: t } })); wake(s); } state.since = t; clearTimeout(timer); timer = setTimeout(goIdle, ms()); }
function goIdle() { if (!enabled()) return; state.idle = true; state.idleSince = Date.now() - ms(); dispatchEvent(new CustomEvent('nox:idle', { detail: { since: state.idleSince } })); dispatchEvent(new CustomEvent('nox:presence-cfg')); }
const EV = ['pointerdown', 'pointermove', 'keydown', 'touchstart', 'scroll', 'focus', 'wheel'];
export function start() { if (!enabled() || offs.length) return; const f = () => bump(); EV.forEach((e) => { addEventListener(e, f, { passive: true, capture: true }); offs.push(() => removeEventListener(e, f, { capture: true })); }); document.addEventListener('visibilitychange', f); offs.push(() => document.removeEventListener('visibilitychange', f));
  /* возврат после закрытой/спящей вкладки: если heartbeat старше порога — считаем простоем */
  const last = +localStorage.getItem(K.seen) || 0; if (last && Date.now() - last > ms() * 2) { wake(last); }
  hb = setInterval(() => localStorage.setItem(K.seen, String(Date.now())), 15000); localStorage.setItem(K.seen, String(Date.now())); bump(); }
export function stop() { offs.forEach((o) => o()); offs = []; clearTimeout(timer); clearInterval(hb); state.idle = false; }
/* напоминания: сработают, только пока браузер открыт (24/7 — серверный планировщик, HOLD) */
async function tick() { const now = Date.now(), due = await mdb.reminders.where('done').equals(0).filter((r) => r.at <= now && !r.fired).toArray(); for (const r of due) { await mdb.reminders.update(r.id, { fired: now }); if (window.Notification?.permission === 'granted') try { new Notification('NOX · напоминание', { body: r.text }); } catch { /* */ } import('../kits/toast.js').then((m) => m.toastUndo('Напоминание: ' + r.text, null, 15000)); dispatchEvent(new CustomEvent('nox:reminders-changed')); } badge(); }
export async function badge() { const n = await mdb.reminders.filter((r) => !r.done && r.fired).count().catch(() => 0); try { n ? await navigator.setAppBadge?.(n) : await navigator.clearAppBadge?.(); } catch { /* нет Badging */ } }
export const getAway = () => LSj(K.away, null); export const clearAway = () => { localStorage.removeItem(K.away); dispatchEvent(new CustomEvent('nox:away-updated')); };
start(); rem = setInterval(tick, 15000); tick();
