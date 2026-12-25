/* NOX · Пульт (E-08, Дизайнер-2): герой «Тело» (кольцо-печать) + ≤6 gauge + sparkline. ТОЛЬКО реальные данные:
   источник /v7/health (форма ответа не зафиксирована → поля CPU/GPU/VRAM/RAM ищутся по ключам; нет поля → «н/д», дуга не рисуется), задержка — измеренная api.call().ms,
   график — реальные живые замеры этой сессии (uPlot рисуется при ≥2 точках). Канал /live/* = HOLD (liveStore). Опрос 20 с, пауза при document.hidden (api.poll). */
import { poll, liveStore } from '../api.js';
import { liveLabel } from './bridge.js';
import { cssRgb } from '../worlds.js';
import uPlot from '../../vendor/uplot/uPlot.esm.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const SEAL = { LIVE: '◉', HOLD: '◎', FAIL: '◍', OFFLINE: '○', NA: '○' };
const TITLE = { hw: 'Тело сервера', status: 'Статус NOX', dispatcher: 'Диспетчер', system: 'Система' };
export const FIELDS = [['cpu', 'CPU', /cpu/i], ['gpu', 'GPU', /gpu(?!.*mem)/i], ['vram', 'VRAM', /vram|gpu.?mem/i], ['ram', 'RAM', /\b(ram|mem(ory)?)\b|^mem/i]];
/** плоский обход ответа: [путь, число] — только числа */
export function nums(o, p = '', out = [], d = 0) { if (o && typeof o === 'object' && d < 4) for (const [k, v] of Object.entries(o)) { const q = p ? p + '.' + k : k; if (typeof v === 'number' && isFinite(v)) out.push([q, v]); else if (v && typeof v === 'object') nums(v, q, out, d + 1); } return out; }
export const pctKey = /(pct|percent|util|load|usage|used_p|%)/i;
export function mountPult(host, kind, signal) {
  if (!host || host.querySelector('.pult')) return;
  const box = document.createElement('section'); box.className = 'pult'; box.setAttribute('aria-label', 'Пульт: ' + (TITLE[kind] || kind));
  box.innerHTML = `<div class="pult-hero"><span class="pult-k">${esc(TITLE[kind] || 'Пульт')}</span>
    <svg class="pult-ring" viewBox="0 0 168 168" role="img" aria-label="Состояние источника" data-st="NA" data-live-src="/v7/health"><circle class="tr" cx="84" cy="84" r="72"/><circle class="ar" cx="84" cy="84" r="72" stroke-dasharray="452.4" stroke-dashoffset="452.4"/><text x="84" y="88">н/д</text><text class="sub" x="84" y="112">нет данных</text></svg>
    <span class="pult-seal">○ печать доверия: ещё не проверялось</span></div>
    <div class="pult-grid"></div>`;
  host.prepend(box);
  const grid = box.querySelector('.pult-grid'), ring = box.querySelector('.pult-ring'), seal = box.querySelector('.pult-seal');
  const lat = [], ts = [], stat = { ok: 0, all: 0 }; let u = null, last = null;
  const gauge = (k, label, val, unit, pct, src) => `<div class="pult-g" data-g="${k}" ${val == null ? 'data-na="1"' : ''}><span class="pult-k">${label}</span><span class="v">${val == null ? 'н/д' : esc(val) + (unit ? `<small>${unit}</small>` : '')}</span>${pct != null ? `<div class="bar" aria-hidden="true"><i style="width:${Math.max(0, Math.min(100, pct))}%"></i></div>` : ''}<span class="src">${esc(src)}</span></div>`;
  const paint = (r) => {
    const c = r.cls, live = c.status === 'LIVE'; stat.all++; if (live) { stat.ok++; lat.push(r.ms); ts.push(Math.round(Date.now() / 1000)); if (lat.length > 60) { lat.shift(); ts.shift(); } }
    last = r;
    const share = stat.all ? stat.ok / stat.all : 0; ring.dataset.st = c.status; ring.dataset.tick = live ? '1' : '';
    ring.querySelector('.ar').setAttribute('stroke-dashoffset', String(452.4 * (1 - (live || stat.ok ? share : 0))));
    const tx = ring.querySelectorAll('text'); tx[0].textContent = live ? 'LIVE' : c.status === 'NA' ? 'н/д' : c.status; tx[1].textContent = c.status === 'OFFLINE' ? 'нет связи' : r.ms != null && !r.net ? r.ms + ' мс' : 'нет данных';
    seal.textContent = `${SEAL[c.status] || '○'} /v7/health · ${new Date(c.ts).toLocaleTimeString('ru-RU')}${c.reason ? ' · ' + c.reason : ''}`;
    const d = live ? (r.data?.data && typeof r.data.data === 'object' ? r.data.data : r.data) : null, all = d ? nums(d) : [];
    const cells = [gauge('ms', 'ответ', r.net ? null : r.ms, 'мс', r.net ? null : Math.min(100, r.ms / 10), 'измерено клиентом · шкала 0–1000 мс'),
      gauge('ok', 'успешных опросов', stat.all ? `${stat.ok}/${stat.all}` : null, '', stat.all ? share * 100 : null, 'эта сессия, опрос 20 с')];
    for (const [k, label, re] of FIELDS) { const hit = all.find(([p]) => re.test(p)); const isPct = hit && pctKey.test(hit[0]) && hit[1] >= 0 && hit[1] <= 100; cells.push(gauge(k, label, hit ? +hit[1].toFixed(1) : null, isPct ? '%' : '', isPct ? hit[1] : null, hit ? 'поле ' + hit[0] : live ? 'поля нет в /v7/health' : 'нет данных')); }
    grid.querySelectorAll('.pult-g, .pult-spark').forEach((n) => n.remove());
    grid.insertAdjacentHTML('beforeend', cells.join('') + `<div class="pult-spark"><span class="pult-k">задержка /v7/health, мс · живые замеры сессии</span><div class="u" id="pultU">${lat.length < 2 ? '<span class="pult-seal">н/д — нужно ≥2 живых замера (график не рисуется)</span>' : ''}</div></div>`
      + `<div class="pult-live"><nox-state compact status="${liveStore.state.status}" reason="${esc(liveStore.state.reason)}" source="/live/signals"></nox-state><span>${esc(liveLabel())} · пока не подтверждён: присутствие, каскад, ядра, контекст, советники — «н/д»</span></div>`);
    const host2 = grid.querySelector('#pultU');
    if (lat.length >= 2 && host2) { u?.destroy(); const css = getComputedStyle(document.documentElement), pr = document.createElement('i'); pr.style.cssText = 'position:fixed;visibility:hidden;color:var(--nox-accent)'; document.body.append(pr); const [r0, g0, b0] = cssRgb(getComputedStyle(pr).color).map((x) => Math.round(x * 255)); pr.remove(); const acc = `rgb(${r0},${g0},${b0})`;
      u = new uPlot({ width: Math.max(220, host2.clientWidth || 420), height: 80, legend: { show: false }, cursor: { show: false }, scales: { x: { time: false } }, axes: [{ show: false }, { size: 38, stroke: css.getPropertyValue('--nox-text-dim').trim() || '#999', grid: { stroke: 'rgba(128,128,128,.15)' } }], series: [{}, { stroke: acc, width: 1.5, fill: `rgba(${r0},${g0},${b0},.14)` }] }, [ts, lat], host2); }
  };
  const stop = poll('/v7/health', paint, 20000); signal?.addEventListener('abort', () => { stop(); u?.destroy(); box.remove(); }, { once: true });
}
