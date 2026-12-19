/* NOX · голосовой слой · микрофон: getUserMedia, AudioContext (iOS-жест), AnalyserNode-уровень, PCM-захват через AudioWorklet.
   Захват — только по жесту пользователя (вызовы prime()/acquire() из обработчика pointerdown/click). */
import { rmsOf, levelFromRms, classifyMicError } from './pure.js';

// Процессор отдаёт блоки Float32 из первого канала. Собран inline (Blob URL), без отдельного файла и без CDN.
const WORKLET_SRC = `
class NoxPcm extends AudioWorkletProcessor {
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (ch && ch.length) this.port.postMessage(ch.slice(0));
    return true;
  }
}
registerProcessor('nox-pcm', NoxPcm);`;

const CONSTRAINTS = Object.freeze({
  audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
});

export function createMic(deps = {}) {
  const nav = deps.navigator ?? (typeof navigator !== 'undefined' ? navigator : null);
  const win = deps.window ?? (typeof window !== 'undefined' ? window : null);
  const Ctx = deps.AudioContextCtor ?? (win && (win.AudioContext || win.webkitAudioContext)) ?? null;
  const isSecure = deps.isSecureContext ?? (win ? win.isSecureContext !== false : true);

  let ctx = null;
  let stream = null;
  let src = null;
  let analyser = null;
  let pcmNode = null;
  let pcmGain = null;
  let workletLoaded = null;
  let levelTimer = null;
  let onLevel = () => {};
  let onLost = () => {};

  function makeError(name, message) {
    const e = new Error(message || name);
    e.name = name;
    return e;
  }

  /* Вызывать СИНХРОННО из обработчика жеста: создаёт/возобновляет AudioContext (iOS требует жеста). */
  function prime() {
    if (!ctx && Ctx) ctx = new Ctx();
    if (ctx && ctx.state === 'suspended') ctx.resume().catch(() => {});
    return ctx;
  }

  function liveTracks(s) {
    return !!s && s.getAudioTracks().some((t) => t.readyState === 'live');
  }

  function stopLevelLoop() {
    if (levelTimer) { clearInterval(levelTimer); levelTimer = null; }
  }

  function startLevelLoop() {
    stopLevelLoop();
    if (!analyser) return;
    const buf = new Float32Array(analyser.fftSize);
    levelTimer = setInterval(() => {
      analyser.getFloatTimeDomainData(buf);
      onLevel(levelFromRms(rmsOf(buf)));
    }, 1000 / 30);
  }

  /* Возвращает живой поток; повторно не запрашивает разрешение, если поток уже есть. */
  async function acquire() {
    if (liveTracks(stream)) return stream;
    if (!isSecure) throw makeError('SecurityError', 'insecure context');
    if (!nav?.mediaDevices?.getUserMedia) throw makeError('TypeError', 'getUserMedia недоступен');
    prime();
    const s = await nav.mediaDevices.getUserMedia(CONSTRAINTS);
    stream = s;
    s.getAudioTracks().forEach((t) => {
      t.addEventListener('ended', () => { onLost('ended'); release(); });
    });
    if (ctx) {
      src = ctx.createMediaStreamSource(s);
      analyser = ctx.createAnalyser();
      analyser.fftSize = 1024;
      src.connect(analyser);
      startLevelLoop();
    }
    return s;
  }

  async function ensureWorklet() {
    if (!ctx?.audioWorklet) throw makeError('TypeError', 'AudioWorklet недоступен');
    if (!workletLoaded) {
      const blobUrl = URL.createObjectURL(new Blob([WORKLET_SRC], { type: 'application/javascript' }));
      workletLoaded = ctx.audioWorklet.addModule(blobUrl).finally(() => URL.revokeObjectURL(blobUrl));
    }
    await workletLoaded;
  }

  /* Старт PCM-захвата. onChunk(Float32Array) получает блоки; возвращает реальную частоту контекста. */
  async function startRecording(onChunk) {
    if (!stream || !src) throw makeError('TypeError', 'микрофон не открыт');
    await ensureWorklet();
    pcmNode = new AudioWorkletNode(ctx, 'nox-pcm', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1] });
    pcmNode.port.onmessage = (e) => onChunk(e.data);
    // нулевой выход нужен, чтобы граф тянул процессор (иначе часть браузеров его не запускает)
    pcmGain = ctx.createGain();
    pcmGain.gain.value = 0;
    src.connect(pcmNode);
    pcmNode.connect(pcmGain);
    pcmGain.connect(ctx.destination);
    return { sampleRate: ctx.sampleRate };
  }

  function stopRecording() {
    if (pcmNode) {
      pcmNode.port.onmessage = null;
      try { src?.disconnect(pcmNode); } catch { /* уже отсоединён */ }
      try { pcmNode.disconnect(); } catch { /* */ }
      pcmNode = null;
    }
    if (pcmGain) { try { pcmGain.disconnect(); } catch { /* */ } pcmGain = null; }
  }

  /* Освобождает микрофон (индикатор ОС гаснет). AudioContext сохраняется для следующего жеста. */
  function release() {
    stopRecording();
    stopLevelLoop();
    if (src) { try { src.disconnect(); } catch { /* */ } src = null; }
    if (analyser) { try { analyser.disconnect(); } catch { /* */ } analyser = null; }
    if (stream) { stream.getTracks().forEach((t) => t.stop()); stream = null; }
    onLevel(0);
  }

  async function destroy() {
    release();
    if (ctx) { const c = ctx; ctx = null; workletLoaded = null; await c.close().catch(() => {}); }
  }

  return {
    prime,
    acquire,
    startRecording,
    stopRecording,
    release,
    destroy,
    get context() { return ctx; },
    get active() { return liveTracks(stream); },
    setLevelListener(fn) { onLevel = typeof fn === 'function' ? fn : () => {}; },
    setLostListener(fn) { onLost = typeof fn === 'function' ? fn : () => {}; },
    classify: classifyMicError,
  };
}
