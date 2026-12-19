/* Живая панель хаба (Grafana-подход): карточки статуса, спарклайн задержки (uPlot, реальная история опроса) и таблица маршрутов.
   Источники: GET /v7/health (связь/задержка) и GET /v7/health/routes ({routes:{id:{state,reason,ts}},events:{id}}).
   Нет ответа → «нет данных»/HOLD с причиной; история копится только из реальных ответов этой вкладки (ничего не дорисовывается). */
import { call } from './api.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const MAXH = 60;
/* Чистая функция: тело /v7/health/routes → счётчики и строки (не по контракту → null) */
export function summarize(body) {
  const r = body && typeof body === 'object' ? body.routes : null;
  if (!r || typeof r !== 'object') return null;
  const rows = Object.entries(r).map(([id, o]) => ({ id, state: ['works', 'hold', 'no-data'].includes(o?.state) ? o.state : 'no-data', reason: typeof o?.reason === 'string' ? o.reason : '', events: Number.isInteger(body.events?.[id]) && body.events[id] >= 0 ? body.events[id] : null }));
  const c = { works: 0, hold: 0, 'no-data': 0 }; rows.forEach((x) => { c[x.state]++; });
  return { counts: c, total: rows.length, events: rows.reduce((a, x) => a + (x.events || 0), 0), rows };
}
export function mountHubLive(host, { every = 10000 } = {}) {
  host.innerHTML = `<section class="panel hl" aria-label="Живое состояние"><h2 class="nx-il-font-size-16px">Живое состояние</h2>
    <div class="hl-cards"><div class="hl-c"><b>Связь</b><span id="hlH">нет данных</span></div><div class="hl-c"><b>Работает</b><span id="hlW">нет данных</span></div><div class="hl-c"><b>HOLD</b><span id="hlO">нет данных</span></div><div class="hl-c"><b>Нет данных</b><span id="hlN">нет данных</span></div><div class="hl-c"><b>События</b><span id="hlE">нет данных</span></div></div>
    <div id="hlSp" class="hl-sp" role="img" aria-label="График задержки /v7/health"></div><p class="dim" id="hlSpT" role="status" aria-live="polite">История задержки: ожидание первых ответов.</p>
    <details class="hl-tb"><summary>Маршруты (текстовая таблица)</summary><table class="mono"><thead><tr><th scope="col">Раздел</th><th scope="col">Состояние</th><th scope="col">Причина</th><th scope="col">Событий</th></tr></thead><tbody id="hlR"><tr><td colspan="4" class="dim">нет данных</td></tr></tbody></table></details></section>`;
  const $ = (s) => host.querySelector(s); const xs = [], ys = []; let plot = null, dead = false, timer = 0;
  const draw = async () => {
    $('#hlSpT').textContent = ys.length ? `Задержка /v7/health: последняя ${ys[ys.length - 1]} мс, замеров ${ys.length} (только эта вкладка)` : 'История задержки: нет ответов.';
    if (!ys.length) return;
    if (!plot) { const { default: uPlot } = await import('../vendor/uplot/uPlot.esm.js'); if (dead || plot) return; plot = new uPlot({ width: Math.max(260, $('#hlSp').clientWidth || 360), height: 90, legend: { show: false }, cursor: { show: false }, scales: { x: { time: false } }, axes: [{ show: false }, { size: 44 }], series: [{}, { stroke: '#e9b465', width: 2 }] }, [xs, ys], $('#hlSp')); }
    else plot.setData([xs, ys]);
  };
  const tick = async () => {
    const [h, r] = await Promise.all([call('/v7/health', { timeout: 5000 }), call('/v7/health/routes', { timeout: 5000 })]);
    if (dead) return;
    $('#hlH').textContent = h.cls.status === 'LIVE' ? `LIVE · ${h.ms} мс` : (h.cls.status + (h.cls.reason ? ': ' + h.cls.reason : ''));
    if (h.cls.status === 'LIVE') { xs.push(xs.length ? xs[xs.length - 1] + 1 : 0); ys.push(h.ms); if (ys.length > MAXH) { xs.shift(); ys.shift(); } draw(); }
    const sm = r.cls.status === 'LIVE' ? summarize(r.data) : null;
    if (sm) { $('#hlW').textContent = sm.counts.works; $('#hlO').textContent = sm.counts.hold; $('#hlN').textContent = sm.counts['no-data']; $('#hlE').textContent = sm.events;
      $('#hlR').innerHTML = sm.rows.map((x) => `<tr><td>${esc(x.id)}</td><td>${esc(x.state)}</td><td>${esc(x.reason)}</td><td>${x.events ?? '—'}</td></tr>`).join(''); }
    else { for (const k of ['#hlW', '#hlO', '#hlN', '#hlE']) $(k).textContent = 'нет данных'; $('#hlR').innerHTML = `<tr><td colspan="4" class="dim">HOLD: /v7/health/routes — ${esc(r.cls.reason || r.cls.status)}</td></tr>`; }
    timer = setTimeout(tick, every);
  };
  tick();
  return () => { dead = true; clearTimeout(timer); plot?.destroy(); };
}
