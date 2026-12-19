/* DSN-203 · STOP: кнопка в шапке + Ctrl/Cmd+Shift+. (клиентская часть).
   Эндпоинт: POST /api/turn/stop — stopTurn() из api.js (реальный, уже есть).
   Серверный рубильник (файл channel/STOP, воркеры ≤1 с, стрим ≤5 с) через клиент не виден → HOLD в README.
   Честность: «остановлено» пишется ТОЛЬКО когда поток хода закрыт (markStopped), а не по клику. */
import { stopTurn, STATUS } from './api.js';

export const STOP_STATE = Object.freeze({
  IDLE: 'idle',                 // кнопка готова
  SENDING: 'sending',           // STOP отправлен, ждём ответ сервера
  STOPPING: 'stopping',         // сервер принял; воркеры до 1 с, стрим до 5 с
  STOPPED: 'stopped',           // поток хода закрыт — с временем
  NOT_CONFIRMED: 'not_confirmed', // сервер не подтвердил
  OFFLINE: 'offline',           // связи нет — STOP не дошёл
});

export const STOP_TEXT = Object.freeze({
  idle: 'STOP',
  sending: 'STOP отправляется…',
  stopping: 'Остановка идёт: воркеры до 1 с, стрим до 5 с',
  stopped: 'Остановлено',
  not_confirmed: 'STOP отправлен, подтверждение не получено',
  offline: 'STOP не дошёл, связи нет',
});

/** Горячая клавиша по code (не key): при Shift символ меняется, раскладки RU/US отличаются. */
export function isStopShortcut(e) {
  return e.code === 'Period' && e.shiftKey && (e.ctrlKey || e.metaKey) && !e.altKey;
}

/** Перевод результата call() (классификация из api.js) в состояние карточки. */
export function reduceStopResult(cls) {
  if (cls.status === STATUS.LIVE) return { state: STOP_STATE.STOPPING, reason: '' };
  if (cls.status === STATUS.OFFLINE) return { state: STOP_STATE.OFFLINE, reason: cls.reason || '' };
  // HOLD / FAIL / NA: сервер не подтвердил — не пишем «остановлено»
  return { state: STOP_STATE.NOT_CONFIRMED, reason: cls.reason || '' };
}

/** Текст подписи: время остановки только для STOPPED. */
export function stopCaption(state, reason = '', stoppedAt = null) {
  const base = STOP_TEXT[state] ?? STOP_TEXT.idle;
  if (state === STOP_STATE.STOPPED && stoppedAt) return `${base} в ${new Date(stoppedAt).toLocaleTimeString('ru-RU')}`;
  if ((state === STOP_STATE.NOT_CONFIRMED || state === STOP_STATE.OFFLINE) && reason) return `${base} (${reason})`;
  return base;
}

/**
 * Монтирование кнопки.
 * opts.getCid()      → id текущего диалога
 * opts.getTurnId()   → id идущего хода (или null)
 * opts.abortStream() → прервать локальный поток streamTurn (AbortController.abort)
 * Возвращает { setStreamClosed(), destroy() }. setStreamClosed() вызывает чат, когда поток хода реально закрыт.
 */
export function mountStop(root, opts) {
  root.innerHTML = `
    <button type="button" class="ai-stop" data-state="${STOP_STATE.IDLE}" aria-label="Остановить ответ" aria-describedby="aiStopCap">
      <span class="ai-stop__label">STOP</span>
    </button>
    <p id="aiStopCap" class="ai-stop__cap" role="status" aria-live="polite">${STOP_TEXT.idle}</p>`;
  const btn = root.querySelector('.ai-stop'), cap = root.querySelector('.ai-stop__cap');
  let state = STOP_STATE.IDLE, reason = '', stoppedAt = null, busy = false;

  const paint = () => {
    btn.dataset.state = state;
    btn.disabled = busy || state === STOP_STATE.SENDING;
    cap.textContent = stopCaption(state, reason, stoppedAt);
  };

  async function stop() {
    if (busy) return;
    const turnId = opts.getTurnId?.() ?? null;
    busy = true; state = STOP_STATE.SENDING; reason = ''; stoppedAt = null; paint();
    document.dispatchEvent(new CustomEvent('nox:stop', { detail: { cid: opts.getCid?.() ?? null, turnId } }));
    opts.abortStream?.();                                   // локальный поток — сразу
    const res = await stopTurn(opts.getCid(), turnId);      // call() из api.js: { cls, … }
    const r = reduceStopResult(res.cls);
    state = r.state; reason = r.reason; busy = false; paint();
  }

  const onKey = (e) => { if (isStopShortcut(e)) { e.preventDefault(); stop(); } };
  btn.addEventListener('click', stop);
  if (opts.shortcut !== false) document.addEventListener('keydown', onKey);   /* shortcut:false — горячую клавишу держит nox-chat (одна обработка, без двойного POST) */

  return {
    /** Чат сообщает: поток хода закрыт (done/error/abort). Только тогда — «Остановлено» с временем. */
    setStreamClosed() {
      if (state === STOP_STATE.STOPPING || state === STOP_STATE.SENDING) { state = STOP_STATE.STOPPED; stoppedAt = Date.now(); paint(); }
    },
    /** Новый ход начат — сбросить подпись. */
    reset() { state = STOP_STATE.IDLE; reason = ''; stoppedAt = null; paint(); },
    destroy() { btn.removeEventListener('click', stop); document.removeEventListener('keydown', onKey); root.innerHTML = ''; },
  };
}
