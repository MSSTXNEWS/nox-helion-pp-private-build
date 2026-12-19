/* NOX · голосовой слой · ЧИСТЫЕ функции (без DOM, без сети). Покрыты тестами tests/pure.test.mjs. */

export const PHASE = Object.freeze({
  IDLE: 'idle',
  REQUESTING: 'requesting',   // ждём разрешение/поток микрофона
  LISTENING: 'listening',     // идёт запись
  PROCESSING: 'processing',   // отправлено в STT, ждём текст
  SPEAKING: 'speaking',       // воспроизводится ответ (TTS)
  HOLD: 'hold',               // эндпоинта/данных нет — честное состояние
  ERROR: 'error',
});

export function initialVoiceState() {
  return { phase: PHASE.IDLE, held: false, handsFree: false, error: null, reason: '' };
}

/* Редьюсер состояния голоса. Не трогает DOM и сеть: эффекты выполняет контроллер index.js. */
export function voiceReducer(s, ev) {
  switch (ev.type) {
    case 'press': {
      if (s.phase === PHASE.PROCESSING) return { ...s, held: true };
      if (s.phase === PHASE.LISTENING || s.phase === PHASE.REQUESTING) return { ...s, held: true };
      // из IDLE/SPEAKING (barge-in)/HOLD/ERROR — новый захват; hands-free остаётся включённым
      return { ...s, held: true, phase: PHASE.REQUESTING, error: null, reason: '' };
    }
    case 'release':
      if (s.phase === PHASE.LISTENING) return { ...s, held: false, phase: PHASE.PROCESSING };
      return { ...s, held: false };
    case 'release_idle':   // отпускание без записи (фаза не меняется)
      return { ...s, held: false };
    case 'ready':
      if (s.phase !== PHASE.REQUESTING) return s;
      return s.held ? { ...s, phase: PHASE.LISTENING } : { ...s, phase: PHASE.IDLE };
    case 'cancel':   // свайп-отмена или отмена во время записи — без отправки
    case 'discard':  // слишком короткая запись
      return { ...s, held: false, phase: PHASE.IDLE, error: null, reason: '' };
    case 'mic_error':
      return { ...s, held: false, phase: PHASE.ERROR, error: ev.code, reason: ev.reason || '' };
    case 'done':     // текст получен
      return { ...s, phase: PHASE.IDLE, error: null, reason: '' };
    case 'hold':
      return { ...s, phase: PHASE.HOLD, error: null, reason: ev.reason || 'эндпоинт не подключён' };
    case 'fail':
      return { ...s, phase: PHASE.ERROR, error: 'fail', reason: ev.reason || 'ошибка' };
    case 'speak_start':
      return { ...s, phase: PHASE.SPEAKING };
    case 'speak_end':
      return s.phase === PHASE.SPEAKING ? { ...s, phase: PHASE.IDLE } : s;
    case 'vad_start':
      if (!s.handsFree) return s;
      return { ...s, phase: PHASE.LISTENING };
    case 'vad_end':
      return s.phase === PHASE.LISTENING ? { ...s, phase: PHASE.PROCESSING } : s;
    case 'vad_misfire':
      return s.phase === PHASE.LISTENING ? { ...s, phase: PHASE.IDLE } : s;
    case 'handsfree':
      return { ...s, handsFree: !!ev.on, phase: ev.on ? PHASE.IDLE : (s.phase === PHASE.LISTENING ? PHASE.IDLE : s.phase), error: null, reason: '' };
    case 'vad_error':
      return { ...s, handsFree: false, phase: PHASE.ERROR, error: 'vad', reason: ev.reason || 'VAD недоступен' };
    case 'stop':
      return initialVoiceState();
    default:
      return s;
  }
}

/* ---- уровень и аудио ---- */

export function rmsOf(samples) {
  const n = samples?.length || 0;
  if (!n) return 0;
  let acc = 0;
  for (let i = 0; i < n; i++) acc += samples[i] * samples[i];
  return Math.sqrt(acc / n);
}

/* RMS → шкала 0..1 по дБ: −60 дБ = 0, 0 дБ = 1. Для индикатора уровня. */
export function levelFromRms(rms) {
  if (!(rms > 0)) return 0;
  const db = 20 * Math.log10(rms);
  return Math.min(1, Math.max(0, (db + 60) / 60));
}

export function concatFloat32(chunks) {
  let total = 0;
  for (const c of chunks) total += c.length;
  const out = new Float32Array(total);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.length; }
  return out;
}

/* Линейная передискретизация (Bluetooth-гарнитура даёт 8/16 кГц, STT ждёт 16 кГц). */
export function resampleLinear(input, fromRate, toRate) {
  if (!input?.length) return new Float32Array(0);
  if (fromRate === toRate) return Float32Array.from(input);
  const ratio = fromRate / toRate;
  const outLen = Math.max(1, Math.round(input.length / ratio));
  const out = new Float32Array(outLen);
  for (let i = 0; i < outLen; i++) {
    const pos = i * ratio;
    const i0 = Math.floor(pos);
    const i1 = Math.min(i0 + 1, input.length - 1);
    const frac = pos - i0;
    out[i] = input[i0] * (1 - frac) + input[i1] * frac;
  }
  return out;
}

/* PCM float → WAV (16-бит, моно). Заголовок 44 байта. */
export function encodeWav(samples, sampleRate) {
  const n = samples.length;
  const buf = new ArrayBuffer(44 + n * 2);
  const v = new DataView(buf);
  const str = (off, s) => { for (let i = 0; i < s.length; i++) v.setUint8(off + i, s.charCodeAt(i)); };
  str(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); str(8, 'WAVE');
  str(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, sampleRate, true); v.setUint32(28, sampleRate * 2, true);
  v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  str(36, 'data'); v.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buf;
}

export function formatDuration(ms) {
  const total = Math.max(0, Math.floor(ms / 1000));
  const m = Math.floor(total / 60), s = total % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

/* ---- версия VAD ---- */

export function checkVadVersion(actual, required) {
  if (typeof actual !== 'string' || !actual.trim()) return { ok: false, reason: 'версия пакета не прочитана (package.json)' };
  if (actual.trim() !== required) return { ok: false, reason: `установлено ${actual.trim()}, требуется ${required}` };
  return { ok: true, reason: '' };
}

/* ---- ошибки микрофона ---- */

const MIC_NAME_CODE = {
  NotAllowedError: 'denied',
  PermissionDeniedError: 'denied',
  SecurityError: 'insecure',
  NotFoundError: 'no_device',
  DevicesNotFoundError: 'no_device',
  NotReadableError: 'busy',
  TrackStartError: 'busy',
  AbortError: 'busy',
  OverconstrainedError: 'constraints',
  ConstraintNotSatisfiedError: 'constraints',
  TypeError: 'unsupported',
};

export function classifyMicError(errOrName) {
  const name = typeof errOrName === 'string' ? errOrName : (errOrName?.name || '');
  return MIC_NAME_CODE[name] || 'unknown';
}

export const MIC_TEXT = Object.freeze({
  denied: 'Доступ к микрофону запрещён. Разрешите микрофон для этого сайта в настройках браузера или системы и повторите.',
  insecure: 'Микрофон работает только по HTTPS (защищённое соединение).',
  no_device: 'Микрофон не найден. Подключите устройство записи и повторите.',
  busy: 'Микрофон занят другим приложением или недоступен. Закройте его и повторите.',
  constraints: 'Устройство записи не поддерживает запрошенные параметры.',
  unsupported: 'Этот браузер не поддерживает запись с микрофона.',
  unknown: 'Не удалось открыть микрофон. Повторите попытку.',
});

/* Текст ошибки для интерфейса. На iOS в режиме «На экран Домой» разрешение может переспрашиваться — подсказка. */
export function errorText(code, { standaloneIOS = false } = {}) {
  const base = MIC_TEXT[code] || MIC_TEXT.unknown;
  if (code === 'denied' && standaloneIOS) return base + ' В режиме «На экран Домой» откройте страницу в Safari и разрешите микрофон там.';
  return base;
}

/* ---- жесты и клавиатура ---- */

export function shouldCancelBySwipe(dx, thresholdPx) {
  return dx <= -Math.abs(thresholdPx);
}

export function pttKeyAction(e) {
  const isKey = e && (e.key === ' ' || e.key === 'Enter');
  if (!isKey) return null;
  if (e.type === 'keydown') return e.repeat ? null : 'press';
  if (e.type === 'keyup') return 'release';
  return null;
}

/* ---- хаптика ---- */

const HAPTIC = Object.freeze({
  start: [15],
  stop: [8],
  cancel: [20, 40, 20],
  error: [40, 60, 40],
  done: [10],
});

export function hapticPattern(kind) {
  const p = HAPTIC[kind];
  return p ? p.slice() : null;
}

/* ---- платформа ---- */

export function isIOS(ua = '', maxTouchPoints = 0) {
  if (/iPad|iPhone|iPod/.test(ua)) return true;
  return /Macintosh/.test(ua) && maxTouchPoints > 1;   // iPadOS в режиме «рабочий стол»
}

export function isStandaloneIOS({ ua = '', maxTouchPoints = 0, navigatorStandalone = false, displayStandalone = false } = {}) {
  return isIOS(ua, maxTouchPoints) && (navigatorStandalone === true || displayStandalone === true);
}

/* ---- ответ эндпоинта → решение UI (статусы из api.js: LIVE/HOLD/OFFLINE/FAIL/NA) ---- */

export function endpointDecision(status) {
  switch (status) {
    case 'LIVE': return { kind: 'ok', label: 'Готово' };
    case 'HOLD': return { kind: 'hold', label: 'HOLD: эндпоинт голоса не подключён на сервере' };
    case 'OFFLINE': return { kind: 'offline', label: 'Нет связи с сервером голоса' };
    case 'FAIL': return { kind: 'fail', label: 'Сервер голоса вернул ошибку' };
    case 'NA': return { kind: 'empty', label: 'Сервер голоса не вернул данных' };
    default: return { kind: 'fail', label: 'Неизвестный статус ответа' };
  }
}
