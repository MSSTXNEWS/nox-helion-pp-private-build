/* H11 · общие части UI ИИ-функций (DSN-201…216): реестр эндпоинтов, подписи состояний, безопасный вывод, опрос, локальный кэш.
   Эндпоинты (см. ENDPOINTS):
     real   — уже вызываются в /tmp/w9/src (проверено чтением кода);
     canon  — названы в каноне; проверяются через call(): 404/405/501 → HOLD автоматически (api.js);
     null   — в каноне и в проекте эндпоинта нет: HOLD «нет эндпоинта» без запроса. Ничего не выдумано.
   Модуль не трогает DOM при импорте (тесты в node). */
import { call, STATUS } from './api.js';

export const ENDPOINTS = Object.freeze({
  health:          { url: '/v7/health', kind: 'real' },
  moodUi:          { url: '/v7/state/mood_ui', kind: 'real' },
  phase:           { url: '/v7/state/phase', kind: 'real' },
  actQueue:        { url: '/v7/state/act_queue', kind: 'real' },
  graphicsStatus:  { url: '/v7/graphics/status', kind: 'real' },
  graphicsSubmit:  { url: '/v7/graphics/submit', kind: 'real', method: 'POST' },
  councilHealth:   { url: '/council/health', kind: 'real' },
  councilRegistry: { url: '/council/registry', kind: 'real' },
  proposals:       { url: '/v7/state/proposals', kind: 'canon', why: 'LV-18: state/proposals (эндпоинт не проверен)' },
  lexicon:         { url: '/v7/lexicon', kind: 'canon', why: 'EL-17: /v7/lexicon (план)' },
  ownerQueue:      { url: null, kind: 'null', why: 'OWNER_QUEUE: канон даёт файл OWNER_QUEUE.md на K1, эндпоинт не назван' },
  ownerDecision:   { url: null, kind: 'null', why: 'запись решения владельца: эндпоинт не назван в каноне' },
  sleepReport:     { url: null, kind: 'null', why: 'отчёт «Сон дня» (LV-22): эндпоинт не назван' },
  trophies:        { url: null, kind: 'null', why: 'trophies.jsonl: эндпоинт не назван' },
  testResults:     { url: null, kind: 'null', why: 'результаты T1–T10 (res_*): эндпоинт не назван' },
  megactxView:     { url: null, kind: 'null', why: ':8210 /view (W-01): путь через прокси не назван' },
  soulLog:         { url: null, kind: 'null', why: 'soul_memfs (git): эндпоинта чтения нет' },
  cascade:         { url: null, kind: 'null', why: 'OpenTelemetry / Prometheus (W-08): эндпоинт не назван' },
  voiceText:       { url: null, kind: 'null', why: 'передача распознанного текста из Bolt :8112 в чат: эндпоинт не назван' },
});

/** Журнал запуска консилиума (real: GET /council/{id}, см. consilium/engine.js). */
export const councilJournalUrl = (id) => '/council/' + encodeURIComponent(String(id));

/** Вызов по ключу реестра. Без url — HOLD без запроса; с url — call() из api.js (классификация там же). */
export async function probe(key, { body, method, timeout = 6000 } = {}) {
  const e = ENDPOINTS[key];
  if (!e || !e.url) {
    return { http: 0, ok: false, net: false, data: null, text: '', ms: 0,
      cls: { status: STATUS.HOLD, reason: 'нет эндпоинта: ' + (e?.why || key), source: '', ms: null, ts: Date.now(), http: 0 } };
  }
  return call(e.url, { method: method || e.method || (body !== undefined ? 'POST' : 'GET'), body, timeout });
}

/** Тело ответа: сервер часто кладёт полезную нагрузку в data.data (как в проекте). */
export const payloadOf = (res) => {
  const d = res?.data;
  if (d && typeof d === 'object' && !Array.isArray(d) && 'data' in d) return d.data ?? null;
  return d ?? null;
};

/** Подпись состояния текстом (не только цвет). LIVE — без подписи. */
export function captionOf(cls) {
  switch (cls?.status) {
    case STATUS.LIVE: return '';
    case STATUS.HOLD: return 'HOLD — ' + (cls.reason || 'нет эндпоинта');
    case STATUS.OFFLINE: return 'оффлайн — ' + (cls.reason || 'нет связи');
    case STATUS.FAIL: return 'ошибка — ' + (cls.reason || 'сервер вернул ошибку');
    default: return 'н/д — ответ без данных';
  }
}

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** Ссылка только http(s) или путь от корня; javascript: и протокол-относительные отсекаются. */
export function safeHref(u) {
  return typeof u === 'string' && (/^https?:\/\//i.test(u) || (u.startsWith('/') && !u.startsWith('//'))) ? u : null;
}

/** Опрос с паузой при скрытой вкладке. Возвращает stop(). */
export function every(fn, ms) {
  let alive = true, t = null;
  const tick = async () => {
    if (!alive) return;
    if (!document.hidden) { try { await fn(); } catch (e) { /* ошибка одного цикла не останавливает опрос */ } }
    if (alive) t = setTimeout(tick, ms);
  };
  tick();
  return () => { alive = false; clearTimeout(t); };
}

/** Локальный кэш (localStorage, префикс nox.ai.). Ошибки квоты/приватного режима — молча. */
export const cache = {
  get(k) { try { const v = localStorage.getItem('nox.ai.' + k); return v == null ? null : JSON.parse(v); } catch { return null; } },
  set(k, v) { try { localStorage.setItem('nox.ai.' + k, JSON.stringify(v)); } catch { /* квота */ } },
};

/** Время по Москве (МСК, UTC+3, без перехода на летнее время). */
const mskFmt = new Intl.DateTimeFormat('ru-RU', { timeZone: 'Europe/Moscow', hour: '2-digit', minute: '2-digit', hour12: false });
export const mskTime = (ts) => mskFmt.format(new Date(ts)) + ' МСК';
export const mskHour = (ts) => Number(new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/Moscow', hour: '2-digit', hourCycle: 'h23' }).format(new Date(ts)));

/** Пустая подпись состояния в виде строки разметки (класс — для CSS и тестов). */
export const capHtml = (cls, id = '') => {
  const c = captionOf(cls);
  return c ? `<p class="ai-cap" data-st="${esc(String(cls?.status || '').toLowerCase())}"${id ? ` id="${esc(id)}"` : ''} role="status">${esc(c)}</p>` : '';
};
