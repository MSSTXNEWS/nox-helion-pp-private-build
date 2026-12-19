/* DSN-214 · Оффлайн-очередь команд и индикатор сети.
   Команда получает idempotency-ключ (UUID) и хранится в localStorage (nox.ai.queue).
   Отправка строго по одной; сетевой сбой — стоп до следующего события online; 4xx/5xx — не повторяются сами;
   409 — «уже выполнено» (ключ уже применён); без эндпоинта — остаётся в очереди с HOLD.
   STOP и «отмена» в очередь не ставятся (DSN-203): если связи нет, интерфейс пишет «не дошло».
   Команда старше STALE_MS после долгого оффлайна требует подтверждения пользователя. */
import { call, STATUS } from './api.js';
import { cache, esc } from './ai-core.js';

export const STALE_MS = 30 * 60 * 1000;
export const NEVER_QUEUED = Object.freeze(new Set(['stop', 'cancel']));
export const QSTATE = Object.freeze({
  QUEUED: 'queued', SENDING: 'sending', DONE: 'done', CONFLICT: 'conflict',
  ERROR: 'error', STALE: 'stale', NO_ENDPOINT: 'no_endpoint',
});
export const QTEXT = Object.freeze({
  queued: 'ждёт отправки', sending: 'отправляется', done: 'отправлено один раз',
  conflict: 'уже выполнено на сервере (ключ совпал)', error: 'ошибка отправки',
  stale: 'долго ждала — нужно подтверждение', no_endpoint: 'не отправлено: эндпоинт не назван (HOLD)',
});

const newKey = () => (globalThis.crypto?.randomUUID?.() ?? (Date.now().toString(36) + '-' + Math.random().toString(36).slice(2)));
export const readQueue = () => cache.get('queue') ?? [];
const writeQueue = (q) => cache.set('queue', q);

/** Ставит команду в очередь. Возвращает { ok, key, reason }. */
export function enqueue({ kind, endpoint = null, method = 'POST', body = {}, now = Date.now(), key = null }) {
  if (NEVER_QUEUED.has(kind)) return { ok: false, key: null, reason: 'STOP и отмена не ставятся в очередь: при обрыве связи пишется «не дошло»' };
  const k = key || newKey();
  const q = readQueue();
  if (q.some((x) => x.key === k)) return { ok: true, key: k, reason: 'уже в очереди' };
  q.push({ key: k, kind: String(kind || 'command'), endpoint, method, body, createdAt: now, state: endpoint ? QSTATE.QUEUED : QSTATE.NO_ENDPOINT });
  writeQueue(q);
  return { ok: true, key: k, reason: '' };
}

/** Число команд, которые ещё не ушли (индикатор «N команд ждут»). */
export const pendingCount = () => readQueue().filter((x) => x.state !== QSTATE.DONE && x.state !== QSTATE.CONFLICT).length;

/** Отправка одной команды. Ключ идемпотентности передаётся в теле — сервер сверяет повтор. */
export async function sendOne(item) {
  return call(item.endpoint, { method: item.method || 'POST', body: { ...item.body, idempotency_key: item.key }, timeout: 8000 });
}

/**
 * Проход очереди. online — текущая связь; send — подменяется в тестах.
 * confirmed — набор ключей, которые пользователь подтвердил после долгого оффлайна.
 * Возвращает { sent, done, conflicts, errors, stale, left }.
 */
export async function flush({ now = Date.now(), online = true, send = sendOne, confirmed = new Set() } = {}) {
  const q = readQueue();
  const sum = { sent: 0, done: 0, conflicts: 0, errors: 0, stale: 0, left: 0 };
  for (const it of q) {
    if (it.state === QSTATE.DONE || it.state === QSTATE.CONFLICT) continue;
    if (!it.endpoint) { it.state = QSTATE.NO_ENDPOINT; sum.left++; continue; }
    if (now - it.createdAt > STALE_MS && !confirmed.has(it.key)) { it.state = QSTATE.STALE; sum.stale++; sum.left++; continue; }
    if (!online) { it.state = QSTATE.QUEUED; sum.left++; break; }
    it.state = QSTATE.SENDING; writeQueue(q);
    const r = await send(it); sum.sent++;
    if (r.cls.status === STATUS.OFFLINE) { it.state = QSTATE.QUEUED; sum.left++; writeQueue(q); break; }
    if (r.http === 409) { it.state = QSTATE.CONFLICT; sum.conflicts++; }
    else if (r.cls.status === STATUS.HOLD) { it.state = QSTATE.NO_ENDPOINT; sum.left++; }
    else if (r.ok && r.cls.status !== STATUS.FAIL) { it.state = QSTATE.DONE; sum.done++; }
    else { it.state = QSTATE.ERROR; it.reason = r.cls.reason || ('HTTP ' + r.http); sum.errors++; }
    writeQueue(q);
  }
  writeQueue(q.filter((x) => x.state !== QSTATE.DONE));
  return sum;
}

/** Состояние индикатора по событиям браузера. */
export function netView({ online, flushing, pending }) {
  if (flushing) return { tone: 'reconnect', text: 'переподключение: отправка очереди' + (pending ? ', команд ждут: ' + pending : '') };
  if (!online) return { tone: 'offline', text: pending ? 'оффлайн: команд ждут: ' + pending : 'оффлайн: работаем с кэшем' };
  return { tone: 'online', text: pending ? 'онлайн: команд ждут: ' + pending : 'онлайн' };
}

/** Индикатор в шапке: онлайн / оффлайн / переподключение и счётчик команд. Возвращает destroy(). */
export function mountNetIndicator(root) {
  root.innerHTML = '<p class="ai-net" role="status" aria-live="polite"></p><ol class="ai-net__list" aria-label="очередь команд"></ol>';
  const p = root.querySelector('.ai-net'), list = root.querySelector('.ai-net__list');
  let flushing = false;
  const paint = () => {
    const v = netView({ online: navigator.onLine, flushing, pending: pendingCount() });
    p.dataset.tone = v.tone; p.textContent = v.text;
    list.innerHTML = readQueue().filter((x) => x.state !== QSTATE.DONE).slice(0, 20).map((x) =>
      `<li data-st="${esc(x.state)}">${esc(x.kind)} · ${esc(QTEXT[x.state] || x.state)}${x.reason ? ' — ' + esc(x.reason) : ''}</li>`).join('');
  };
  const run = async () => {
    if (flushing || !navigator.onLine) { paint(); return; }
    flushing = true; paint();
    await flush({ online: true }); flushing = false; paint();
  };
  const onOn = () => run(), onOff = () => paint();
  addEventListener('online', onOn); addEventListener('offline', onOff);
  const t = setInterval(paint, 5000); paint(); run();
  return { refresh: paint, destroy() { removeEventListener('online', onOn); removeEventListener('offline', onOff); clearInterval(t); } };
}
