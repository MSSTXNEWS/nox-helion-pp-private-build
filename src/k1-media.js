/* NOX · клиент медиа-эндпоинтов K1 (живые с 19.12, вход обязателен: без входа 401):
   POST /v7/graphics/upscale (Real-ESRGAN x4), /v7/graphics/segment (SAM2.1, точка по умолчанию — центр), /v7/music/stems (Demucs → 4 wav),
   POST /v7/video/upload, POST /v7/video/render (ffmpeg; EDL ≤60 с, ≤20 клипов, источник ≤100 МБ; keyframes НЕ применяются → warnings),
   GET /v7/media/file/<имя>. image-guard блокирует nsfw ≥0.5 на входе. Остаются 503 HOLD: /v7/graphics/flow и тест-рендер.
   ВНИМАНИЕ: точные имена полей тела/ответа в этой сессии не сверены с web_server.py (исходник K1 недоступен) — разбор ответа терпимый,
   а любое несоответствие показывается честным текстом ошибки, а не «успехом». */
import { url as cfgUrl } from './config.js';
import { classify } from './api.js';

export const VIDEO_LIMITS = { maxSec: 60, maxClips: 20, maxSourceBytes: 100 * 1024 * 1024 };
export const mediaUrl = (name) => cfgUrl('/v7/media/file/' + encodeURIComponent(String(name).split('/').pop()));

/** понятное объяснение HTTP/классификации (без выдумок о причине, если сервер её не назвал) */
export function explain(r) {
  const why = (x) => (x ? ' — ' + String(x).slice(0, 160) : '');
  const msg = r.data && typeof r.data === 'object' ? (r.data.reason || r.data.error || r.data.message || '') : '';
  if (r.http === 401) return 'Нужен вход: K1 отвечает 401 без авторизации';
  if (r.http === 403) return 'Отказ (403)' + (/guard|nsfw|moder/i.test(JSON.stringify(r.data || '')) ? ': изображение заблокировано модерацией (nsfw ≥0.5)' : why(msg));
  if (r.http === 413) return 'Файл слишком большой для K1 (413)';
  if (r.http === 415 || r.http === 422) return 'K1 не принял формат/параметры (' + r.http + ')' + why(msg);
  if (r.http === 503) return 'HOLD: сервис недоступен (503)' + why(msg);
  return (r.cls?.reason || r.cls?.status || 'нет ответа') + why(r.cls?.status === 'LIVE' ? '' : '');
}

/** [{name,url}] из ответа: name|file|filename|path|url|output, массивы files|stems|outputs|results, объект stems{имя: путь} */
export function mediaFromResponse(d) {
  if (!d || typeof d !== 'object') return [];
  const one = (v, label) => {
    const s = typeof v === 'string' ? v : v && (v.url || v.file || v.name || v.filename || v.path || v.output);
    if (!s || typeof s !== 'string') return null;
    const name = s.split('?')[0].split('/').pop();
    return { label: label || (typeof v === 'object' && (v.stem || v.label)) || name, name, url: /^https?:|^\/v7\/media\//.test(s) ? s : mediaUrl(s) };
  };
  const arr = ['files', 'stems', 'outputs', 'results'].map((k) => d[k]).find(Array.isArray);
  if (arr) return arr.map((v) => one(v)).filter(Boolean);
  const obj = ['stems', 'files', 'outputs'].map((k) => d[k]).find((v) => v && typeof v === 'object' && !Array.isArray(v));
  if (obj) return Object.entries(obj).map(([k, v]) => one(v, k)).filter(Boolean);
  const x = one(d); return x ? [x] : [];
}

/** предупреждения K1 (warnings: строки или {message}) */
export const warningsOf = (d) => (Array.isArray(d?.warnings) ? d.warnings.map((w) => (typeof w === 'string' ? w : w?.message || w?.text || '')).filter(Boolean) : []);

/** проверка EDL до отправки: лимиты K1; keyframes помечаются как «не применяются» */
export function checkEdl(edl, sourceBytes = 0) {
  const errors = [], notes = [], clips = Array.isArray(edl?.clips) ? edl.clips : [];
  if (!clips.length) errors.push('нет клипов');
  if (clips.length > VIDEO_LIMITS.maxClips) errors.push(`клипов ${clips.length} > ${VIDEO_LIMITS.maxClips}`);
  const total = clips.reduce((s, c) => s + Math.max(0, (+c.out || 0) - (+c.in || 0)), 0);
  if (total > VIDEO_LIMITS.maxSec) errors.push(`длительность ${total.toFixed(1)} с > ${VIDEO_LIMITS.maxSec} с`);
  if (sourceBytes > VIDEO_LIMITS.maxSourceBytes) errors.push(`источник ${(sourceBytes / 1048576).toFixed(0)} МБ > 100 МБ`);
  if (clips.some((c) => (c.keyframes || []).length)) notes.push('ключевые кадры (scale/opacity) K1 пока не применяет — в рендере их не будет');
  return { ok: !errors.length, errors, notes, seconds: total };
}

/** POST на K1: JSON или сырое тело (Blob). Результат { r(raw), cls } без исключений */
export async function k1Post(url, body, { timeout = 30000, signal } = {}) {
  const raw = typeof Blob !== 'undefined' && body instanceof Blob;
  const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), timeout), t0 = performance.now();
  signal?.addEventListener('abort', () => ctl.abort());
  const r = { url, ms: 0, http: 0, ok: false, data: null, text: '', net: false, error: '' };
  try {
    const res = await fetch(cfgUrl(url), { method: 'POST', cache: 'no-store', signal: ctl.signal, headers: { 'Content-Type': raw ? (body.type || 'application/octet-stream') : 'application/json' }, body: raw ? body : JSON.stringify(body) });
    r.http = res.status; r.ok = res.ok; r.text = await res.text();
    try { r.data = JSON.parse(r.text); } catch { /* не JSON */ }
    if (!r.data && res.ok) { r.net = true; r.error = 'ответ не JSON (не NOX?)'; }
  } catch (e) { r.net = true; r.error = e && e.name === 'AbortError' ? 'нет ответа за ' + Math.round(timeout / 1000) + ' с' : 'сеть недоступна'; }
  finally { clearTimeout(to); r.ms = Math.round(performance.now() - t0); }
  r.cls = classify(r); return r;
}

/** вывод результата в элемент: текст + ссылки (DOM без innerHTML); аудио → <audio controls> */
export function showResult(host, text, items = [], { audio = false } = {}) {
  host.textContent = text;
  for (const it of items) {
    const a = document.createElement('a'); a.href = it.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = ' ' + it.label; host.append(a);
    if (audio) { const p = document.createElement('audio'); p.controls = true; p.src = it.url; p.setAttribute('aria-label', it.label); p.preload = 'none'; host.append(p); }
  }
}
