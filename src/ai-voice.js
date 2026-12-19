/* DSN-201 · Голос: кнопка микрофона, состояния речи, конец фразы, остановка жестом.
   Звук не уходит наружу: захват и детектор — в браузере. Микрофон запрашивается только по нажатию кнопки.
   Детектор — энергетический (RMS по AnalyserNode), он подменяем через opts.detector (адаптер Silero / vad-web после сверки версии).
   Распознавание текста: эндпоинта передачи текста из Bolt :8112 в каноне нет → фраза заканчивается, текст помечается HOLD. */
import { probe, esc, mskTime } from './ai-core.js';

export const VOICE = Object.freeze({ EMPTY: 'empty', LISTENING: 'listening', SPEECH: 'speech', PAUSE: 'pause', PHRASE_END: 'phrase_end', ERROR: 'error', OFFLINE: 'offline', OFF: 'off' });
export const VOICE_TEXT = Object.freeze({
  empty: 'микрофон не выдан — нажмите, чтобы разрешить доступ',
  listening: 'слушаю',
  speech: 'речь',
  pause: 'пауза',
  phrase_end: 'фраза закончена',
  error: 'ошибка микрофона',
  offline: 'голос недоступен — текстовый ввод',
  off: 'голос выключен',
});
export const VOICE_CFG = Object.freeze({ threshold: 0.02, speechFrames: 3, endSilenceMs: 700, frameMs: 50 });

/**
 * Один шаг детектора (чистая функция). st: { spoke, speechRun, silentMs }.
 * emit=true — фраза закончена (один раз на фразу). Порог и сроки — VOICE_CFG.
 */
export function vadStep(st, rms, dtMs, cfg = VOICE_CFG) {
  const s = { spoke: false, speechRun: 0, silentMs: 0, ...st, state: VOICE.LISTENING, emit: false };
  if (rms >= cfg.threshold) {
    s.speechRun += 1; s.silentMs = 0;
    if (s.speechRun >= cfg.speechFrames) { s.state = VOICE.SPEECH; s.spoke = true; }
    return s;
  }
  s.speechRun = 0; s.silentMs += dtMs;
  if (s.spoke && s.silentMs >= cfg.endSilenceMs) { s.spoke = false; s.state = VOICE.PHRASE_END; s.emit = true; return s; }
  if (s.spoke) s.state = VOICE.PAUSE;
  return s;
}

/** Текст для подписи и итоговый вид кнопки по состоянию. */
export function voiceView(state, { flagOn = true, textHold = null } = {}) {
  if (!flagOn) return { hidden: true, text: VOICE_TEXT.off, tone: VOICE.OFF };
  const text = VOICE_TEXT[state] ?? VOICE_TEXT.empty;
  const hold = state === VOICE.PHRASE_END && textHold ? ' · распознавание: ' + textHold : '';
  return { hidden: false, text: text + hold, tone: state };
}

/** Захват микрофона. Возвращает { ok, reason, stop }. Вызывать только из обработчика клика. */
export async function startMic(onRms, { cfg = VOICE_CFG, mediaDevices = globalThis.navigator?.mediaDevices, secure = globalThis.isSecureContext } = {}) {
  if (!secure || !mediaDevices?.getUserMedia) return { ok: false, state: VOICE.OFFLINE, reason: 'нужен защищённый контекст и доступ к микрофону' };
  let stream;
  try { stream = await mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
  catch (e) { return { ok: false, state: VOICE.ERROR, reason: e?.name === 'NotAllowedError' ? 'доступ к микрофону отклонён' : 'нет устройства или ошибка захвата' }; }
  const Ctx = globalThis.AudioContext || globalThis.webkitAudioContext;
  const ctx = new Ctx(), src = ctx.createMediaStreamSource(stream), an = ctx.createAnalyser();
  an.fftSize = 1024; src.connect(an);
  const buf = new Float32Array(an.fftSize);
  const timer = setInterval(() => {
    an.getFloatTimeDomainData(buf);
    let sum = 0; for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
    onRms(Math.sqrt(sum / buf.length));
  }, cfg.frameMs);
  return {
    ok: true, state: VOICE.LISTENING, reason: '',
    stop() { clearInterval(timer); stream.getTracks().forEach((t) => t.stop()); ctx.close?.(); },
  };
}

/** Монтирование: кнопка, подпись, журнал фраз. flag — флаг chat_roles.off из канона (false = кнопка скрыта). */
export function mountVoice(root, { flag = true, detector = null, onPhrase = null } = {}) {
  root.innerHTML = `
    <button type="button" class="ai-mic" aria-pressed="false" aria-describedby="aiMicCap">
      <span class="ai-mic__dot" aria-hidden="true"></span><span class="ai-mic__label">Микрофон</span>
    </button>
    <p id="aiMicCap" class="ai-mic__cap" role="status" aria-live="polite"></p>
    <ol class="ai-mic__phrases" aria-label="фразы"></ol>`;
  const btn = root.querySelector('.ai-mic'), cap = root.querySelector('.ai-mic__cap'), list = root.querySelector('.ai-mic__phrases');
  let mic = null, st = { spoke: false, speechRun: 0, silentMs: 0 }, state = VOICE.EMPTY, last = 0, holdTimer = null;
  const paint = (s, hold = null) => {
    const v = voiceView(s, { flagOn: flag, textHold: hold });
    root.hidden = v.hidden; btn.dataset.tone = v.tone; btn.setAttribute('aria-pressed', String(!!mic?.ok));
    cap.textContent = v.text;
  };
  const onRms = (rms) => {
    const now = performance.now(), dt = last ? now - last : VOICE_CFG.frameMs; last = now;
    const r = (detector ? detector(rms, dt) : vadStep(st, rms, dt));
    st = { spoke: r.spoke, speechRun: r.speechRun, silentMs: r.silentMs };
    if (r.emit) {
      const phrase = { at: Date.now(), text: null };
      list.insertAdjacentHTML('afterbegin', `<li>${esc(mskTime(phrase.at))} · фраза закончена</li>`);
      onPhrase?.(phrase);
      clearTimeout(holdTimer);
      probe('voiceText').then((res) => {
        paint(VOICE.PHRASE_END, res.cls.status === 'LIVE' ? 'отправлено в чат' : res.cls.reason);
      });
      holdTimer = setTimeout(() => { holdTimer = null; state = VOICE.LISTENING; paint(VOICE.LISTENING); }, 1500);
      return;
    }
    if (state !== VOICE.PHRASE_END || !holdTimer) { state = r.state; paint(state); }
  };
  btn.addEventListener('click', async () => {
    if (mic?.ok) { mic.stop(); mic = null; state = VOICE.EMPTY; btn.setAttribute('aria-pressed', 'false'); paint(VOICE.EMPTY); return; }
    const res = await startMic(onRms);
    mic = res; state = res.ok ? VOICE.LISTENING : res.state; paint(state, null);
    if (!res.ok) cap.textContent = VOICE_TEXT[res.state] + ': ' + res.reason;
  });
  const stopAll = () => { if (mic?.ok) { mic.stop(); mic = null; } state = VOICE.EMPTY; paint(VOICE.EMPTY); };
  document.addEventListener('nox:stop', stopAll);
  paint(VOICE.EMPTY);
  return { stop: stopAll, destroy() { stopAll(); document.removeEventListener('nox:stop', stopAll); clearTimeout(holdTimer); } };
}

export const mount = (el) => mountVoice(el);
