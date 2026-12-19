/* NOX · голосовой слой · интерфейс: разметка, индикатор уровня, строка статуса (aria-live), подсказки состояний. */
import { PHASE, errorText, formatDuration } from './pure.js';

export const PHASE_TEXT = Object.freeze({
  [PHASE.IDLE]: 'Готово. Удерживайте кнопку, чтобы говорить.',
  [PHASE.REQUESTING]: 'Запрашиваю доступ к микрофону…',
  [PHASE.LISTENING]: 'Слушаю…',
  [PHASE.PROCESSING]: 'Распознаю речь…',
  [PHASE.SPEAKING]: 'Озвучиваю ответ. Нажмите STOP, чтобы остановить.',
});

export function voiceMarkup() {
  return `
<div class="nx-voice" data-voice-root>
  <div class="nx-voice__row">
    <button type="button" class="nx-voice__ptt" data-voice-ptt aria-describedby="nx-voice-status">
      <span class="nx-voice__ptt-label">Удерживать — говорить</span>
    </button>
    <button type="button" class="nx-voice__btn" data-voice-toggle aria-pressed="false">Свободная речь</button>
    <button type="button" class="nx-voice__btn nx-voice__btn--stop" data-voice-stop>STOP</button>
  </div>
  <div class="nx-voice__meter" data-voice-meter aria-hidden="true"><span class="nx-voice__bar" data-voice-bar></span></div>
  <p id="nx-voice-status" class="nx-voice__status" data-voice-status role="status" aria-live="polite"></p>
</div>`;
}

export function createIndicator(root) {
  root.innerHTML = voiceMarkup();
  const q = (sel) => root.querySelector(sel);
  const ptt = q('[data-voice-ptt]');
  const toggle = q('[data-voice-toggle]');
  const stop = q('[data-voice-stop]');
  const bar = q('[data-voice-bar]');
  const status = q('[data-voice-status]');
  const pttLabel = q('.nx-voice__ptt-label');
  let flashTimer = null;

  function text(s, opts) {
    if (s.phase === PHASE.ERROR) {
      if (s.error === 'fail') return 'Ошибка голоса: ' + (s.reason || 'сервер не ответил корректно');
      if (s.error === 'vad') return 'Свободная речь недоступна (' + (s.reason || 'VAD') + '). Работает удержание кнопки.';
      return errorText(s.error, opts);
    }
    if (s.phase === PHASE.HOLD) return 'Нет данных: ' + (s.reason || 'эндпоинт голоса не подключён') + '. Текст не отправлен.';
    if (s.handsFree && s.phase === PHASE.IDLE) return 'Свободная речь включена. Говорите — ответ распознаю автоматически.';
    return PHASE_TEXT[s.phase] || '';
  }

  return {
    refs: { ptt, toggle, stop, bar, status },
    render(s, opts = {}) {
      const label = s.phase === PHASE.LISTENING ? 'Отпустите, чтобы отправить' : 'Удерживать — говорить';
      if (pttLabel) pttLabel.textContent = label;
      ptt.dataset.phase = s.phase;
      ptt.setAttribute('aria-pressed', s.held ? 'true' : 'false');
      toggle.setAttribute('aria-pressed', s.handsFree ? 'true' : 'false');
      // STOP доступен всегда (MOB-123: «STOP работает в любом состоянии»)
      let t = text(s, opts);
      if (s.phase === PHASE.LISTENING && Number.isFinite(opts.elapsedMs)) t += ' ' + formatDuration(opts.elapsedMs);
      status.textContent = t;
      status.dataset.kind = s.phase === PHASE.ERROR ? 'error' : (s.phase === PHASE.HOLD ? 'hold' : 'info');
    },
    setLevel(level) {
      bar.classList.add('nx-il-level-bar'); bar.style.setProperty('--lvl', Math.max(0, Math.min(1, level)).toFixed(3));
    },
    /* визуальный фолбэк хаптики (iOS без navigator.vibrate) */
    flash(kind) {
      ptt.classList.add('is-buzz');
      ptt.dataset.buzz = kind;
      clearTimeout(flashTimer);
      flashTimer = setTimeout(() => { ptt.classList.remove('is-buzz'); delete ptt.dataset.buzz; }, 160);
    },
  };
}
