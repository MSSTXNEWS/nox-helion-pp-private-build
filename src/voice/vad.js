/* NOX · голосовой слой · VAD (@ricky0123/vad-web, Silero на onnxruntime-web).
   Пакет vad-web 0.0.31 не имеет ESM-входа (main = CJS, browser = UMD bundle → window.vad, нужен window.ort).
   Поэтому «динамический импорт» реализован как загрузка по требованию: сначала проверяем версию по package.json,
   потом подгружаем ort и bundle, и только после этого создаём MicVAD. Всё self-host (VOICE_CFG.VAD_BASE). */
import { VOICE_CFG } from './config.js';
import { checkVadVersion } from './pure.js';

function vadError(message) {
  const e = new Error(message);
  e.name = 'VadError';
  return e;
}

function loadScript(src, doc) {
  return new Promise((resolve, reject) => {
    const s = doc.createElement('script');
    s.src = src;
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(vadError('не загружен ' + src));
    doc.head.appendChild(s);
  });
}

let loading = null;

/* Загружает и проверяет пакет. Повторные вызовы получают тот же промис; при ошибке кэш сбрасывается. */
export function loadVadBundle({
  base = VOICE_CFG.VAD_BASE,
  required = VOICE_CFG.VAD_VERSION,
  fetchFn = globalThis.fetch,
  win = globalThis.window,
  doc = globalThis.document,
} = {}) {
  if (loading) return loading;
  loading = (async () => {
    const res = await fetchFn(base + 'package.json', { cache: 'no-cache' });
    if (!res.ok) throw vadError(`package.json недоступен (HTTP ${res.status})`);
    const pkg = await res.json();
    const chk = checkVadVersion(pkg.version, required);
    if (!chk.ok) throw vadError('версия vad-web: ' + chk.reason);
    if (!win.ort) await loadScript(base + 'ort/ort.min.js', doc);
    if (!win.vad) await loadScript(base + 'dist/bundle.min.js', doc);
    if (!win.vad || typeof win.vad.MicVAD !== 'function') throw vadError('bundle не экспортирует MicVAD');
    return { MicVAD: win.vad.MicVAD, version: pkg.version };
  })();
  loading.catch(() => { loading = null; });
  return loading;
}

/* Создаёт MicVAD (не запускает). mic — объект из mic.js; общий AudioContext передаём, чтобы не плодить контексты. */
export async function createHandsFreeVad({ mic, onSpeechStart, onSpeechEnd, onMisfire, base = VOICE_CFG.VAD_BASE, deps } = {}) {
  const { MicVAD } = await loadVadBundle({ base, ...(deps || {}) });
  const ctx = mic.prime();
  return MicVAD.new({
    model: VOICE_CFG.VAD_MODEL,
    baseAssetPath: base + 'dist/',
    onnxWASMBasePath: base + 'ort/',
    startOnLoad: false,
    audioContext: ctx || undefined,
    getStream: () => mic.acquire(),
    pauseStream: async () => { mic.release(); },
    resumeStream: async () => mic.acquire(),
    onSpeechStart: () => { onSpeechStart?.(); },
    onSpeechEnd: (audio) => { onSpeechEnd?.(audio); },
    onVADMisfire: () => { onMisfire?.(); },
  });
}

/* только для тестов: сброс кэша загрузки */
export function _resetVadLoaderForTests() { loading = null; }
