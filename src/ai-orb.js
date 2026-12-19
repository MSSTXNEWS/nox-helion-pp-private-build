/* DSN-202 · Орб «сердцебиение». Ритм привязан к реальным сигналам: /v7/health (связь, ошибка), /v7/state/mood_ui (ритм),
   /v7/state/phase (ночной цикл). Нет данных → UNKNOWN: серый и «состояние неизвестно», не «ноль нагрузки».
   Связь потеряна → серый и «нет связи с сервером» (не «всё хорошо»). reduce-motion → статичный кадр с той же подписью. */
import { probe, payloadOf, every, esc, captionOf } from './ai-core.js';

export const ORB_TONE = Object.freeze({ UNKNOWN: 'unknown', NORMAL: 'normal', LOAD: 'load', SLEEP: 'sleep', ERROR: 'error', OFFLINE: 'offline' });
export const ORB_RHYTHM = Object.freeze({ STILL: 'still', NORM: 'norm', FAST: 'fast', SLOW: 'slow' });

/** Чистая логика: из трёх результатов probe() → тон, ритм, подпись. */
export function orbState({ health, mood, phase }) {
  const hs = health?.cls?.status;
  if (hs === 'OFFLINE') return { tone: ORB_TONE.OFFLINE, rhythm: ORB_RHYTHM.STILL, caption: 'нет связи с сервером' };
  if (hs === 'FAIL') {
    const code = health.http ? ' (HTTP ' + health.http + ')' : '';
    return { tone: ORB_TONE.ERROR, rhythm: ORB_RHYTHM.NORM, caption: 'ошибка' + code + ': ' + (health.cls.reason || 'сервер вернул ошибку') };
  }
  if (hs !== 'LIVE') return { tone: ORB_TONE.UNKNOWN, rhythm: ORB_RHYTHM.STILL, caption: 'состояние неизвестно' };

  const ph = payloadOf(phase);
  const name = String(ph?.phase ?? ph?.state ?? '').toLowerCase();
  if (phase?.cls?.status === 'LIVE' && (name === 'sleep' || name === 'сон')) {
    return { tone: ORB_TONE.SLEEP, rhythm: ORB_RHYTHM.SLOW, caption: 'ночной цикл' };
  }
  const hd = payloadOf(health);
  const load = typeof hd?.load === 'number' ? hd.load : (typeof hd?.load_ratio === 'number' ? hd.load_ratio : null);
  if (load === null) return { tone: ORB_TONE.NORMAL, rhythm: ORB_RHYTHM.NORM, caption: 'норма · нагрузка: нет данных' };
  if (load >= 0.75) return { tone: ORB_TONE.LOAD, rhythm: ORB_RHYTHM.FAST, caption: 'нагрузка ' + Math.round(load * 100) + '%' };
  return { tone: ORB_TONE.NORMAL, rhythm: ORB_RHYTHM.NORM, caption: 'норма · нагрузка ' + Math.round(load * 100) + '%' };
}

/** Что показывать в подписи, если сигнал пришёл, но отдельный опрос (mood) недоступен. */
export const moodNote = (mood) => (mood?.cls?.status === 'LIVE' ? '' : captionOf(mood?.cls));

export function mountOrb(root, { intervalMs = 5000 } = {}) {
  root.innerHTML = `
    <div class="ai-orb" data-tone="unknown" data-rhythm="still" role="img" aria-label="состояние неизвестно">
      <span class="ai-orb__core" aria-hidden="true"></span>
    </div>
    <p class="ai-orb__cap" role="status" aria-live="polite">состояние неизвестно</p>`;
  const orb = root.querySelector('.ai-orb'), cap = root.querySelector('.ai-orb__cap');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const paint = (s) => {
    orb.dataset.tone = s.tone; orb.dataset.rhythm = reduce.matches ? 'still' : s.rhythm;
    orb.setAttribute('aria-label', s.caption); cap.textContent = s.caption;
  };
  const stop = every(async () => {
    const [health, mood, phase] = await Promise.all([probe('health'), probe('moodUi'), probe('phase')]);
    const s = orbState({ health, mood, phase });
    const note = moodNote(mood);
    paint(note && s.tone === ORB_TONE.NORMAL ? { ...s, caption: s.caption + ' · настроение: ' + note } : s);
  }, intervalMs);
  return { destroy: stop };
}

export const mount = (el) => mountOrb(el);
