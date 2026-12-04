/* РЕЗОНАНС · replay: подменяет ТОЛЬКО бэкенд. <nox-chat>, streamTurn(), cardify, cascade, панель — настоящие, как в боевой сборке.
   /api/turn отдаёт кадры НДJSON реальной формы (tests/fixtures/*.ndjson) настоящим ReadableStream с темпом, пауза перед иллюстрацией имитирует задержку illustrate.py.
   Кадры не правятся; единственная подмена на уровне сети — «офлайн-фото»: URL upload.wikimedia.org меняется на встроенную картинку (в песочнице нет интернета; опция). */
import pie from '../tests/fixtures/pie_diagram.ndjson'; import photo from '../tests/fixtures/photo_wikipedia.ndjson'; import long from '../tests/fixtures/long_stream.ndjson';
import flow from '../tests/fixtures/diagram_flowchart.ndjson'; import stopped from '../tests/fixtures/stopped_midstream.ndjson'; import cut from '../tests/fixtures/unclosed_fence.ndjson'; import lt18 from '../tests/fixtures/lt18_chart.ndjson'; import err from '../tests/fixtures/error_midstream.ndjson'; import council from '../tests/fixtures/cascade_council.ndjson';
import cited from '../tests/fixtures/cited_sources.ndjson';
import tplCompare from '../tests/fixtures/tpl_compare.ndjson';
import tplData from '../tests/fixtures/tpl_data.ndjson';
import tplSteps from '../tests/fixtures/tpl_steps.ndjson';
import tplExplainer from '../tests/fixtures/tpl_explainer.ndjson';
const parse = (t) => t.split('\n').filter(Boolean).map((l) => JSON.parse(l));
export const SCENARIOS = [
  { id: 'pie', title: 'Диаграмма (pie от backend)', prompt: 'Покажи состав атмосферы Земли в процентах', kw: /атмосфер|состав|процент|диаграмм/i, frames: parse(pie) },
  { id: 'flow', title: 'Схема flowchart (авто-иллюстрация)', prompt: 'Нарисуй схему: как устроен конвейер выкатки', kw: /схем[уой]|конвейер|выкатк/i, frames: parse(flow) },
  { id: 'stopped', title: 'STOP: сервер оборвал ход (done/cancelled)', prompt: 'Останови и покажи, что успело прийти', kw: /останов|стоп/i, frames: parse(stopped) },
  { id: 'photo', title: 'Фото Wikipedia', prompt: 'Как выглядит аргонавт? Покажи фото', kw: /фото|как выглядит|аргонавт|осьмин/i, frames: parse(photo) },
  { id: 'long', title: 'Длинный ответ: таблица, код, схема, источники', prompt: 'Какую базу данных выбрать для сервиса отчётов? Сравни и покажи пример', kw: /баз[уы]|сравн|отчёт|sql|подробн/i, frames: parse(long) },
  { id: 'tpl_compare', title: 'Шаблон: Сравнение (A vs B)', prompt: 'Сравни PostgreSQL и SQLite для отчётов', kw: /сравн|vs|что лучше/i, frames: parse(tplCompare) },
  { id: 'tpl_data', title: 'Шаблон: Данные (цифры + график)', prompt: 'Как ускорились отчёты после оптимизации?', kw: /ускор|оптимиз|цифр/i, frames: parse(tplData) },
  { id: 'tpl_steps', title: 'Шаблон: Шаги (как сделать)', prompt: 'Как перенести базу без простоя?', kw: /как перенес|шаг|без простоя/i, frames: parse(tplSteps) },
  { id: 'tpl_explainer', title: 'Шаблон: Объяснение (текст + схема)', prompt: 'Что такое блокировка строк?', kw: /блокировк|объясни|что такое/i, frames: parse(tplExplainer) },
  { id: 'cited', title: 'Ответ со ссылками [1][2][3] и источниками', prompt: 'Что выбрать для сервиса отчётов, с источниками?', kw: /источник|цитат|ссылк/i, frames: parse(cited) },
  { id: 'council', title: 'Каскад / консилиум (advisors, level, followups)', prompt: 'Стоит ли переписывать сервис на Rust?', kw: /rust|переписыв|совет|консилиум/i, frames: parse(council) },
  { id: 'chart', title: 'График ECharts со строкой «<18»', prompt: 'Покажи график аудитории по возрасту', kw: /график|возраст|аудитор/i, frames: parse(lt18) },
  { id: 'cut', title: 'Обрыв потока посреди ```mermaid', prompt: 'Составь план миграции схемой', kw: /план|миграц|обрыв/i, frames: parse(cut) },
  { id: 'error', title: 'Ошибка посреди потока', prompt: 'Разбери вопрос и ответь подробно', kw: /ошибк/i, frames: parse(err) }
];
const SVG = (w, h) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}"><defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b2a4a"/><stop offset=".6" stop-color="#145a7a"/><stop offset="1" stop-color="#0a1f33"/></linearGradient><radialGradient id="g" cx=".5" cy=".4" r=".6"><stop offset="0" stop-color="#ffe9c9"/><stop offset="1" stop-color="#e49b6a"/></radialGradient></defs><rect width="${w}" height="${h}" fill="url(#s)"/><g opacity=".25" fill="#8fd3ff"><circle cx="90" cy="80" r="5"/><circle cx="540" cy="60" r="8"/><circle cx="500" cy="190" r="4"/><circle cx="130" cy="260" r="6"/></g><path d="M200 250c10-95 70-140 130-140s125 45 130 140c-70 38-190 38-260 0z" fill="url(#g)"/><path d="M230 235c40 26 140 26 180 0" stroke="#b6683a" stroke-width="4" fill="none"/><g stroke="#e0b48a" stroke-width="7" stroke-linecap="round" fill="none"><path d="M260 255c-30 50-55 80-90 90"/><path d="M300 262c-10 50-25 80-50 105"/><path d="M345 262c10 50 30 78 56 100"/><path d="M385 255c30 46 60 74 96 84"/></g></svg>`;
const OFFLINE = 'data:image/svg+xml;utf8,' + encodeURIComponent(SVG(640, 400)).replace(/\(/g, '%28').replace(/\)/g, '%29');
export const state = { scenario: 'auto', speed: 1, offlinePhotos: true, last: null };
const pick = (msg) => { if (state.scenario !== 'auto') return SCENARIOS.find((s) => s.id === state.scenario); const m = SCENARIOS.find((s) => s.kw.test(msg || '')); if (m) return m; const i = (state.n = (state.n || 0) + 1) % 3; return SCENARIOS.find((x) => x.id === ['pie', 'long', 'council'][i]); };
const fix = (f) => { if (!state.offlinePhotos) return f; const r = (s) => (typeof s === 'string' ? s.replace(/https:\/\/upload\.wikimedia\.org\/[^)\s]+/g, OFFLINE) : s); return f.t === 'delta' ? { ...f, text: r(f.text) } : f.t === 'done' && f.final ? { ...f, final: r(f.final) } : f; };
const json = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { 'Content-Type': 'application/json' } });
function streamResponse(frames, signal) {
  const enc = new TextEncoder(); const nd = frames.filter((f) => f.t === 'delta').length; const per = nd <= 120 ? 24 : Math.max(5, 7000 / nd);
  const sleep = (ms) => new Promise((ok, no) => { const t = setTimeout(ok, ms / state.speed); signal?.addEventListener('abort', () => { clearTimeout(t); no(new DOMException('Aborted', 'AbortError')); }, { once: true }); });
  return new Response(new ReadableStream({ async start(c) {
    try { const lastD = frames.map((f) => f.t).lastIndexOf('delta'); let seen = 0; await sleep(420);
      for (let i = 0; i < frames.length; i++) { const f = fix(frames[i]);
        if (f.t === 'delta') { seen++; await sleep(i === lastD && seen > 1 && /^\n\n(```mermaid|!\[)/.test(f.text) ? 750 : per); } else if (f.t === 'level') await sleep(120); else if (f.t === 'error' || f.t === 'done') await sleep(90);
        c.enqueue(enc.encode(JSON.stringify(f) + '\n')); }
      c.close(); } catch (e) { try { c.error(e); } catch { /* закрыт */ } } } }), { status: 200, headers: { 'Content-Type': 'application/x-ndjson' } });
}
export function installReplay() {
  const real = window.fetch.bind(window);
  window.fetch = async (input, init = {}) => {
    const u = new URL(typeof input === 'string' ? input : input.url, location.href); const p = u.pathname; const method = (init.method || 'GET').toUpperCase();
    if (p === '/api/turn' && method === 'POST') { let b = {}; try { b = JSON.parse(init.body || '{}'); } catch { /* пусто */ } const sc = pick(b.message); state.last = { id: sc.id, mode: b.mode, cid: b.conversation_id, message: String(b.message || '').slice(0, 80) }; document.dispatchEvent(new CustomEvent('pv:turn', { detail: state.last }));
      const fr = sc.frames.map((f) => (f.t === 'meta' ? { ...f, cid: b.conversation_id || f.cid } : f)); return streamResponse(fr, init.signal); }
    if (p === '/api/turn/stop') return json({ ok: true, replay: true });
    if (p.startsWith('/api/conv/')) return json({ known: false, messages: [] });
    if (p === '/v7/health' || p === '/health') return json({ ok: true, brain: 'replay', note: 'replay NDJSON; сервер не подключён' });
    if (p.startsWith('/v7/')) return json({ ok: true, status: 'HOLD', reason: 'replay: источник не подключён' }, 200);
    if (p.startsWith('/api/')) return json({ status: 'HOLD', reason: 'replay: эндпоинта нет' }, 404);
    return real(input, init);
  };
}
