// H23 · тонкий адаптер поверх готового голосового слоя src/voice (createVoice).
// Не дублирует PTT/VAD/STT/barge-in/Media Session/wake lock — они уже в src/voice/index.js.
// Здесь только то, чего там нет: ECO-гейт хаптики, кнопка «Слушать» (TTS), STOP/barge-in по орбу.
import { PHASE } from './voice/pure.js';

/** Активен ли ECO-режим качества (shell.js пишет root.dataset.noxQEff). */
export const isEco = (root = globalThis.document?.documentElement) => root?.dataset?.noxQEff === 'eco';

/**
 * Обёртка navigator для createVoice: при ECO vibrate возвращает false,
 * createHaptics тогда уходит в визуальный фолбэк (вибрации нет, сигнал виден).
 */
export function ecoGatedNav(nav, eco = () => isEco()) {
  if (!nav) return nav;
  return new Proxy(nav, {
    get(target, key) {
      if (key === 'vibrate') {
        return typeof target.vibrate === 'function'
          ? (pattern) => (eco() ? false : target.vibrate(pattern))
          : undefined;
      }
      const v = Reflect.get(target, key, target);
      return typeof v === 'function' ? v.bind(target) : v;
    },
  });
}

/** Фазы, в которых тап по орбу = STOP/перебить (barge-in). */
export const BARGE_PHASES = Object.freeze([PHASE.LISTENING, PHASE.PROCESSING, PHASE.SPEAKING]);

/** Действие по тапу на орб: stop — остановить/перебить; open — обычное поведение орба. */
export function orbTapAction(phase) {
  return BARGE_PHASES.includes(phase) ? 'stop' : 'open';
}

/** Подпись кнопки «Слушать» по фазе голоса. */
export function listenLabel(phase) {
  if (phase === PHASE.SPEAKING) return { text: 'Стоп', pressed: true };
  if (phase === PHASE.HOLD) return { text: 'Слушать (нет озвучки)', pressed: false };
  return { text: 'Слушать', pressed: false };
}

/**
 * Привязывает кнопку «Слушать» к озвучке текста через voice.speak (TTS-эндпоинт src/voice/net.js).
 * Пустой текст — кнопка выключена. Во время озвучки та же кнопка = STOP.
 * Перерисовка — по событию nox:voice-state (его шлёт ai-mobile-h23.js из onStateChange).
 */
export function attachListenButton(btn, { getText, voice, doc = globalThis.document }) {
  const paint = () => {
    const l = listenLabel(voice.getState().phase);
    btn.textContent = l.text;
    btn.setAttribute('aria-pressed', String(l.pressed));
    btn.disabled = !(getText() || '').trim();
  };
  const onClick = () => {
    if (voice.getState().phase === PHASE.SPEAKING) voice.stopAll();
    else voice.speak(getText());
  };
  btn.addEventListener('click', onClick);
  doc.addEventListener('nox:voice-state', paint);
  paint();
  return () => { btn.removeEventListener('click', onClick); doc.removeEventListener('nox:voice-state', paint); };
}
