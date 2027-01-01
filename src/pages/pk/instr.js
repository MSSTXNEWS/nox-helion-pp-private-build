/* NOX · тонкий адаптер: в приборные композиции (fill/r90_2) ставит настоящие графики этого браузера.
   status — три кольца ECharts по радиусу (ЦП потока, ОЗУ кучи JS, сеть); dispatcher — горный график очереди (uPlot);
   training — четыре гряды из карточек FSRS (uPlot). Нет записей → «Нет данных», силуэт остаётся тусклым фоном. */
import { charts, css, HI, SAND, RED, DIM, LINE, INK } from './pk.js';
import uPlot from '../../../vendor/uplot/uPlot.esm.js';
import { db, loadScript } from '../../lib/db.js';

const DAY = 864e5;
const panel = (box, name) => [...box.querySelectorAll('.r2-m')].find((m) => m.querySelector('.r2-h span')?.textContent === name);
const day0 = () => new Date().setHours(0, 0, 0, 0);
const span = (from, n) => Array.from({ length: n }, (_, i) => day0() + (from + i) * DAY);
const count = (days, stamps) => days.map((d) => stamps.filter((t) => t >= d && t < d + DAY).length);
const journal = () => { try { return JSON.parse(localStorage.getItem('nox.journal')) || []; } catch { return []; } };

/* горы uPlot: ряды накладываются, заливка градиентом, сглаживание spline */
function peaks(host, days, series, bag) {
  const node = document.createElement('div'); node.className = 'pk-peaks'; host.append(node);
  const has = series.some((s) => s.data.some((v) => v > 0));
  const fill = (color) => (u) => { if (!Number.isFinite(u.bbox?.height)) return color + '55'; const g = u.ctx.createLinearGradient(0, u.bbox.top, 0, u.bbox.top + u.bbox.height); g.addColorStop(0, color + 'cc'); g.addColorStop(1, color + '0a'); return g; };
  const axis = { stroke: DIM, grid: { stroke: LINE, width: 1 }, ticks: { show: false }, font: '10px sans-serif' };
  const size = () => ({ width: Math.max(160, node.clientWidth), height: Math.max(90, node.clientHeight - (series.length > 1 ? 24 : 0)) });
  const u = new uPlot({ ...size(), cursor: { drag: { x: false, y: false } }, legend: { show: series.length > 1, live: false },
    scales: { y: { range: (_u, _a, max) => [0, Math.max(4, Math.ceil((max || 0) * 1.15))] } },
    axes: [{ ...axis, values: (_u, v) => v.map((t) => { const d = new Date(t * 1000); return `${d.getDate()}.${String(d.getMonth() + 1).padStart(2, '0')}`; }) }, { ...axis, size: 30, incrs: [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000] }],
    series: [{}, ...series.map((s) => ({ label: s.name, stroke: s.color, width: 2, fill: fill(s.color), paths: uPlot.paths.spline(), points: { show: false } }))]
  }, [days.map((d) => d / 1000), ...series.map((s) => s.data)], node);
  const ro = new ResizeObserver(() => u.setSize(size())); ro.observe(node);
  if (!has) { const p = document.createElement('p'); p.className = 'pk-nodata'; p.textContent = 'Нет данных'; node.append(p); }
  host.classList.toggle('pk-has', has); host.classList.add('pk-live');
  bag.push(() => { ro.disconnect(); u.destroy(); node.remove(); });
}

async function dispatcher(box, bag) {
  const m = panel(box, 'Рельеф очереди'); if (!m) return;
  m.querySelector('.r2-h span').textContent = 'Очередь задач · 14 дней';
  const B = await db.boards.get('main').catch(() => null), days = span(-13, 14);
  const col = (id) => (B?.cols.find((c) => c.id === id)?.cards || []).map((k) => k.ts).filter(Boolean);
  peaks(m, days, [{ name: 'Очередь', color: SAND, data: count(days, col('todo')) }, { name: 'В работе', color: HI, data: count(days, col('doing')) }, { name: 'Готово', color: RED, data: count(days, col('done')) },
    { name: 'Действия', color: '#8a6a4a', data: count(days, journal().map((x) => +new Date(x.ts || x.at || x.t || 0)).filter(Boolean)) }], bag);
}

async function training(box, bag) {
  const { all } = await import('../../nx13/kit.js'), cards = await all('card').catch(() => []);
  const past = span(-13, 14), next = span(0, 14), at = (v) => (v ? +new Date(v) : 0);
  const stamp = (f) => cards.map(f).filter(Boolean);
  const sets = [['Прогноз повторов · 14 дней', next, 'к повтору', SAND, stamp((c) => at(c.fsrs?.due))], ['Повторения · 14 дней', past, 'повторено', RED, stamp((c) => at(c.fsrs?.last_review))],
    ['Правки карточек · 14 дней', past, 'изменено', '#c8704e', stamp((c) => at(c.ts))], ['Забывания · 14 дней', past, 'забыто', HI, stamp((c) => (c.fsrs?.lapses > 0 ? at(c.fsrs.last_review) : 0))]];
  [...box.querySelectorAll('.r2-quad')].forEach((q, i) => { const m = panel(q, 'Гряда'); if (!m || !sets[i]) return; const [name, days, label, color, t] = sets[i]; m.querySelector('.r2-h span').textContent = name; peaks(m, days, [{ name: label, color, data: count(days, t) }], bag); });
}

/* три настоящих кольца вместо декоративных дуг вокруг ядра */
async function status(box, bag) {
  const c = box.querySelector('.r2-C'), orbit = c?.querySelector('svg.r2-fill:has(circle[r="44"])'); if (!orbit) return;
  orbit.querySelector('g.r2-rev[style*="60s"]')?.remove();
  const node = document.createElement('div'); node.className = 'pk-rings'; orbit.parentElement.append(node);
  const legend = document.createElement('dl'); legend.className = 'pk-legend'; c.append(legend);
  const E = await charts(); if (!node.isConnected) return E.dispose();
  const place = () => { const a = orbit.getBoundingClientRect(), b = node.parentElement.getBoundingClientRect(); Object.assign(node.style, { left: a.left - b.left + 'px', top: a.top - b.top + 'px', width: a.width + 'px', height: a.height + 'px' }); };
  let busy = [], disk = null, po = null;
  try { po = new PerformanceObserver((l) => l.getEntries().forEach((e) => busy.push([performance.now(), e.duration]))); po.observe({ entryTypes: ['longtask'] }); } catch { po = null; }
  navigator.storage?.estimate?.().then((s) => { if (s.quota) disk = s.usage / s.quota; });
  const draw = () => {
    place(); const now = performance.now(); busy = busy.filter(([t]) => now - t < 5000);
    const heap = performance.memory, net = navigator.connection?.downlink;
    const rows = [['ЦП: занятость потока 5 с', po ? Math.min(1, busy.reduce((s, x) => s + x[1], 0) / 5000) : null, HI, '79%'], ['ОЗУ: куча JS', heap ? heap.usedJSHeapSize / heap.jsHeapSizeLimit : null, RED, '72%'],
      ['Сеть: из 10 Мбит/с', navigator.onLine && net != null ? Math.min(1, net / 10) : null, SAND, '65%'], ['Диск: квота браузера', disk, '#8f6b48', '58%']];
    E.set(node, { series: rows.map(([name, v, color, r]) => ({ name, type: 'gauge', radius: r, center: ['50%', '50%'], startAngle: 90, endAngle: -270, min: 0, max: 1, pointer: { show: false }, progress: { show: v != null, width: 9, roundCap: false, itemStyle: { color, shadowBlur: 12, shadowColor: color } }, axisLine: { lineStyle: { width: 9, color: [[1, 'rgba(255,220,170,.09)']] } }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, title: { show: false }, detail: { show: false }, data: [{ value: v ?? 0 }] })) });
    legend.innerHTML = rows.map(([name, v, color]) => `<div><i style="--c:${color}"></i><dt>${name}</dt><dd>${v == null ? 'Нет данных' : (v * 100).toFixed(v < .1 ? 1 : 0) + '%'}</dd></div>`).join('');
  };
  draw(); const t = setInterval(draw, 2000), ro = new ResizeObserver(place); ro.observe(node.parentElement);
  bag.push(() => { clearInterval(t); ro.disconnect(); po?.disconnect(); E.dispose(); node.remove(); legend.remove(); });
}

const JOBS = { status, dispatcher, training };
/* подключение: ждём, пока слой композиции отрисует .r2, и один раз наполняем его */
export function attach(id, sig) {
  const job = JOBS[id], view = document.getElementById('view'); if (!job || !view) return;
  css('instr'); const bag = [];
  const run = () => { const box = view.querySelector(`.r2[data-id="${id}"]`); if (!box || box.dataset.pk) return; box.dataset.pk = '1'; bag.splice(0).forEach((f) => f()); job(box, bag); };
  const mo = new MutationObserver(run); mo.observe(view, { childList: true }); run();
  sig.addEventListener('abort', () => { mo.disconnect(); bag.splice(0).forEach((f) => f()); });
}
