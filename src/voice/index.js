/* NOX · голосовой слой · контроллер: push-to-talk + свободная речь (VAD) + STT/TTS + barge-in + STOP.
   Точка входа: createVoice({ root, getCid, getTurnId, onTranscript }). Всё, чего нет на сервере, уходит в HOLD (не в имитацию). */
import { PHASE, initialVoiceState, voiceReducer, resampleLinear, encodeWav, concatFloat32, classifyMicError, isStandaloneIOS, endpointDecision } from './pure.js';
import { createMic } from './mic.js';
import { createHaptics } from './haptics.js';
import { bindPtt } from './ptt.js';
import { createHandsFreeVad } from './vad.js';
import { transcribe, synthesize, bargeIn, stopTurn } from './net.js';
import { createIndicator } from './indicator.js';
import { VOICE_CFG } from './config.js';
import { STATUS } from '../api.js';

export function createVoice({
  root,
  getCid = () => null,
  getTurnId = () => null,
  onTranscript = () => {},
  onStateChange,
  mic: micOverride,
  doc = globalThis.document,
  win = globalThis.window,
  nav = globalThis.navigator,
} = {}) {
  if (!root) throw new Error('createVoice: нужен root');

  const mic = micOverride || createMic();
  const ui = createIndicator(root);
  const haptics = createHaptics({ nav, onFallback: (kind) => ui.flash(kind) });
  const standaloneIOS = isStandaloneIOS({
    ua: nav?.userAgent || '',
    maxTouchPoints: nav?.maxTouchPoints || 0,
    navigatorStandalone: nav?.standalone === true,
    displayStandalone: win?.matchMedia?.('(display-mode: standalone)')?.matches === true,
  });

  let s = initialVoiceState();
  let vad = null;
  let capturing = false;
  let chunks = [];
  let recRate = VOICE_CFG.TARGET_RATE;
  let recStart = 0;
  let elapsedTimer = null;
  let sttAbort = null;
  let ttsAbort = null;
  let audio = null;
  let audioUrl = null;
  let unbindPtt = () => {};

  const render = () => {
    ui.render(s, { standaloneIOS, elapsedMs: capturing ? Date.now() - recStart : undefined });
    onStateChange?.(s);
  };
  const dispatch = (ev) => { s = voiceReducer(s, ev); render(); };

  const startElapsed = () => { clearInterval(elapsedTimer); elapsedTimer = setInterval(render, 500); };
  const stopElapsed = () => { clearInterval(elapsedTimer); elapsedTimer = null; };

  // Когда работает свободная речь, микрофон держит VAD: PTT не должен его закрывать.
  const releaseUnlessHandsFree = () => { if (!s.handsFree) mic.release(); };

  function dropCapture() {
    capturing = false;
    chunks = [];
    mic.stopRecording();
    stopElapsed();
  }

  /* ---- отправка речи в STT ---- */
  async function sendPcm(pcm, rate) {
    const wav = encodeWav(resampleLinear(pcm, rate, VOICE_CFG.TARGET_RATE), VOICE_CFG.TARGET_RATE);
    const ctrl = new AbortController();
    sttAbort = ctrl;
    const r = await transcribe(wav, { signal: ctrl.signal });
    if (sttAbort === ctrl) sttAbort = null;
    if (ctrl.signal.aborted) return;                       // STOP пришёл раньше ответа
    if (r.status === STATUS.LIVE) {
      dispatch({ type: 'done' });
      haptics.buzz('done');
      onTranscript(r.text);
      return;
    }
    if (r.status === STATUS.HOLD) { dispatch({ type: 'hold', reason: r.reason }); return; }
    const d = endpointDecision(r.status);
    dispatch({ type: 'fail', reason: d.label + (r.reason ? ': ' + r.reason : '') });
    haptics.buzz('error');
  }

  /* ---- конец реплики push-to-talk ---- */
  async function finishUtterance() {
    capturing = false;                                      // после отпускания ничего не пишем (≤200 мс, MOB-119)
    stopElapsed();
    mic.stopRecording();
    const pcm = concatFloat32(chunks);
    chunks = [];
    releaseUnlessHandsFree();
    const durMs = (pcm.length / recRate) * 1000;
    if (durMs < VOICE_CFG.MIN_RECORD_MS) { dispatch({ type: 'discard' }); return; }
    haptics.buzz('stop');
    await sendPcm(pcm, recRate);
  }

  /* ---- push-to-talk ---- */
  async function press() {
    const wasSpeaking = s.phase === PHASE.SPEAKING;
    mic.prime();                                            // синхронно в жесте: iOS требует жест для AudioContext
    if (wasSpeaking) {
      stopPlayback();
      const cid = getCid();
      if (cid) bargeIn({ conversation_id: cid, turn_id: getTurnId() || undefined });   // barge-in
    }
    if (s.phase === PHASE.PROCESSING) return;
    haptics.buzz('start');
    dispatch({ type: 'press' });
    if (s.phase !== PHASE.REQUESTING) return;

    try {
      await mic.acquire();
    } catch (e) {
      releaseUnlessHandsFree();
      dispatch({ type: 'mic_error', code: classifyMicError(e) });
      haptics.buzz('error');
      return;
    }
    if (!s.held) { releaseUnlessHandsFree(); dispatch({ type: 'ready' }); return; }

    try {
      const info = await mic.startRecording((chunk) => { if (capturing) chunks.push(chunk); });
      recRate = info.sampleRate || VOICE_CFG.TARGET_RATE;
    } catch {
      releaseUnlessHandsFree();
      dispatch({ type: 'mic_error', code: 'unsupported' });
      haptics.buzz('error');
      return;
    }
    if (!s.held) { mic.stopRecording(); releaseUnlessHandsFree(); dispatch({ type: 'ready' }); return; }

    chunks = [];
    capturing = true;
    recStart = Date.now();
    dispatch({ type: 'ready' });
    startElapsed();
  }

  async function release() {
    if (!capturing) { dispatch({ type: 'release_idle' }); return; }   // не записывали — фаза не меняется
    dispatch({ type: 'release' });
    await finishUtterance();
  }

  function cancel() {
    if (!capturing && s.phase !== PHASE.REQUESTING) return;
    dropCapture();
    releaseUnlessHandsFree();
    haptics.buzz('cancel');
    dispatch({ type: 'cancel' });
  }

  /* ---- озвучка ответа (кнопка «Слушать») ---- */
  function cleanupAudio() {
    if (audio) {
      audio.onended = null;
      audio.onerror = null;
      try { audio.pause(); } catch { /* */ }
      audio = null;
    }
    if (audioUrl) { URL.revokeObjectURL(audioUrl); audioUrl = null; }
  }

  function stopPlayback() {
    const was = !!audio;
    cleanupAudio();
    if (was && s.phase === PHASE.SPEAKING) dispatch({ type: 'speak_end' });
  }

  async function speak(text) {
    if (!text) return;
    stopPlayback();
    if (ttsAbort) ttsAbort.abort();
    const ctrl = new AbortController();
    ttsAbort = ctrl;
    const r = await synthesize(text, { signal: ctrl.signal });
    if (ttsAbort === ctrl) ttsAbort = null;
    if (ctrl.signal.aborted) return;
    if (r.status !== STATUS.LIVE) {
      if (r.status === STATUS.HOLD) dispatch({ type: 'hold', reason: r.reason });
      else dispatch({ type: 'fail', reason: endpointDecision(r.status).label + (r.reason ? ': ' + r.reason : '') });
      return;
    }
    audioUrl = URL.createObjectURL(r.blob);
    audio = new Audio(audioUrl);
    audio.onended = () => { cleanupAudio(); dispatch({ type: 'speak_end' }); };
    audio.onerror = () => { cleanupAudio(); dispatch({ type: 'fail', reason: 'аудио не воспроизвелось' }); };
    dispatch({ type: 'speak_start' });
    try {
      await audio.play();
    } catch (e) {
      cleanupAudio();
      dispatch({ type: 'fail', reason: 'воспроизведение заблокировано браузером (' + (e?.message || e) + ')' });
    }
  }

  /* Экран не гаснет, пока идёт свободная речь (MOB-123); без поддержки — тихо пропускаем. */
  let wakeLock = null;
  async function holdWake(on) {
    try {
      if (on && !wakeLock && nav?.wakeLock?.request) wakeLock = await nav.wakeLock.request('screen');
      if (!on && wakeLock) { const w = wakeLock; wakeLock = null; await w.release(); }
    } catch { wakeLock = null; }
  }

  /* ---- свободная речь (VAD) ---- */
  async function setHandsFree(on) {
    if (on) {
      if (s.handsFree) return;
      mic.prime();
      dispatch({ type: 'handsfree', on: true });
      try {
        vad = await createHandsFreeVad({
          mic,
          onSpeechStart: () => {
            stopPlayback();                                   // barge-in: речь пользователя перебивает озвучку
            const cid = getCid();
            if (cid) bargeIn({ conversation_id: cid, turn_id: getTurnId() || undefined });
            haptics.buzz('start');
            dispatch({ type: 'vad_start' });
          },
          onSpeechEnd: (audioF32) => {
            dispatch({ type: 'vad_end' });
            sendPcm(audioF32, VOICE_CFG.VAD_RATE);
          },
          onMisfire: () => dispatch({ type: 'vad_misfire' }),
        });
        await vad.start();
        holdWake(true);
      } catch (e) {
        const v = vad; vad = null;
        if (v) { try { await v.destroy(); } catch { /* */ } }
        dispatch({ type: 'vad_error', reason: String(e?.message || e) });
      }
      return;
    }
    const v = vad; vad = null;
    if (v) { try { await v.destroy(); } catch { /* */ } }
    mic.release();
    holdWake(false);
    dispatch({ type: 'handsfree', on: false });
  }

  /* ---- STOP: запись, озвучка, генерация — одним касанием из любого состояния (MOB-123) ---- */
  async function stopAll() {
    dropCapture();
    if (sttAbort) { sttAbort.abort(); sttAbort = null; }
    if (ttsAbort) { ttsAbort.abort(); ttsAbort = null; }
    stopPlayback();
    const cid = getCid();
    if (cid) stopTurn(cid, getTurnId() || undefined);      // ошибки сети не бросаются (api.js)
    const v = vad; vad = null;
    if (v) { try { await v.destroy(); } catch { /* */ } }
    mic.release();
    holdWake(false);
    haptics.buzz('stop');
    dispatch({ type: 'stop' });
  }

  /* ---- проводка событий ---- */
  mic.setLevelListener((level) => ui.setLevel(level));
  mic.setLostListener(() => {
    if (capturing) { release(); return; }
    if (s.phase === PHASE.REQUESTING || s.phase === PHASE.LISTENING) dispatch({ type: 'mic_error', code: 'busy' });
  });

  unbindPtt = bindPtt(ui.refs.ptt, {
    onPress: () => { press(); },
    onRelease: () => { release(); },
    onCancel: () => cancel(),
  });
  const onToggle = () => { mic.prime(); setHandsFree(!s.handsFree); };
  const onStop = () => { stopAll(); };
  ui.refs.toggle.addEventListener('click', onToggle);
  ui.refs.stop.addEventListener('click', onStop);

  const onVisibility = () => { if (doc?.hidden) stopAll(); };
  const onPageHide = () => { stopAll(); };
  doc?.addEventListener('visibilitychange', onVisibility);
  win?.addEventListener('pagehide', onPageHide);

  /* Media Session: пауза/стоп с экрана блокировки и наушников → STOP (MOB-123) */
  try {
    nav?.mediaSession?.setActionHandler?.('pause', () => { stopAll(); });
    nav?.mediaSession?.setActionHandler?.('stop', () => { stopAll(); });
  } catch { /* браузер не знает действие — пропускаем */ }

  render();

  return {
    press,
    release,
    cancel,
    speak,
    setHandsFree,
    stopAll,
    getState: () => s,
    destroy() {
      stopAll();
      unbindPtt();
      ui.refs.toggle.removeEventListener('click', onToggle);
      ui.refs.stop.removeEventListener('click', onStop);
      doc?.removeEventListener('visibilitychange', onVisibility);
      win?.removeEventListener('pagehide', onPageHide);
      mic.destroy();
    },
  };
}

export { PHASE, STATUS, VOICE_CFG };
