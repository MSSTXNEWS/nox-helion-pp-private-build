/* P0 DEF-003: «Это устройство» — живые локальные метрики браузера (ничего не уходит в сеть). Готовое: uPlot 1.6 (MIT, npm, vendor/uplot) — sparkline;
   адаптер: сбор navigator и performance + рисование. Нет API в браузере → тире «—» (честно, без выдумок). */
import uPlot from '../../vendor/uplot/uPlot.esm.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const gpu = () => { try { const g = document.createElement('canvas').getContext('webgl'), e = g.getExtension('WEBGL_debug_renderer_info'); const n = e ? String(g.getParameter(e.UNMASKED_RENDERER_WEBGL)) : ''; g.getExtension('WEBGL_lose_context')?.loseContext(); return /swiftshader|llvmpipe|software/i.test(n) ? 'программный рендер' : n.replace(/ANGLE \(|\)$/g, '').split(',').slice(0, 2).join(' ').slice(0, 38) || '—'; } catch { return '—'; } };
const gb = (b) => (b / 2 ** 30 >= 1 ? (b / 2 ** 30).toFixed(1) + ' ГБ' : Math.round(b / 2 ** 20) + ' МБ');
export function deviceMetrics(host) {
  const nav = navigator, c = nav.connection || {}, fps = new Array(60).fill(null); let stop = false, n = 0, t0 = performance.now(), plot = null, raf = 0;
  host.innerHTML = `<dl class="dm-g"><div><dt>Ядра CPU</dt><dd>${nav.hardwareConcurrency || '—'}</dd></div><div><dt>Память</dt><dd>${nav.deviceMemory ? '≥ ' + nav.deviceMemory + ' ГБ' : '—'}</dd></div><div><dt>Видео</dt><dd title="${esc(gpu())}">${esc(gpu())}</dd></div>
    <div><dt>Сеть</dt><dd>${c.effectiveType ? esc(c.effectiveType) + (c.downlink ? ' · ' + c.downlink + ' Мбит/с' : '') : nav.onLine ? 'онлайн' : 'офлайн'}</dd></div><div><dt>Хранилище</dt><dd class="dm-st">—</dd></div><div><dt>Кадров/с</dt><dd class="dm-fps num">—</dd></div></dl><div class="dm-sp" role="img" aria-label="Частота кадров интерфейса, последние 30 секунд"></div>`;
  nav.storage?.estimate?.().then((e) => { const el = host.querySelector('.dm-st'); if (el && e.quota) el.textContent = gb(e.usage) + ' из ' + gb(e.quota); }).catch(() => {});
  const sp = host.querySelector('.dm-sp'), col = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#c2410c';
  const draw = () => { const v = fps.filter((x) => x != null); if (v.length < 2) return; const d = [v.map((_, i) => i), v]; if (!plot) plot = new uPlot({ width: sp.clientWidth || 260, height: 44, legend: { show: false }, cursor: { show: false }, select: { show: false }, scales: { x: { time: false, range: (u, a, b) => [0, Math.max(b, 20)] }, y: { range: [0, 70] } }, axes: [{ show: false }, { show: false }], series: [{}, { stroke: col, width: 1.5, fill: col + '22', points: { show: false } }] }, d, sp); else plot.setData(d); };
  const tick = (now) => { if (stop || !host.isConnected) return; n++; if (now - t0 >= 500) { const v = Math.round(n * 1000 / (now - t0)); n = 0; t0 = now; fps.shift(); fps.push(v); const el = host.querySelector('.dm-fps'); if (el) el.textContent = v; draw(); } raf = requestAnimationFrame(tick); };
  raf = requestAnimationFrame(tick);
  return () => { stop = true; cancelAnimationFrame(raf); plot?.destroy(); };
}
