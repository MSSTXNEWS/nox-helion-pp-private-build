/* NOX · общие кирпичи доводки по ТЗ: ожидание узла, кольца, графики ECharts. Только реальные значения; null → «Нет данных». */
import { esc } from '../lib/db.js';
export { esc };
/* свой кэш: общий loadScript из lib/db отдаёт успех повторному вызову, пока скрипт ещё грузится */
const libs = {};
export const loadScript = (src) => (libs[src] ||= new Promise((ok, no) => { const e = document.createElement('script'); e.src = src; e.onload = () => ok(); e.onerror = () => { delete libs[src]; e.remove(); no(new Error('не загрузился ' + src)); }; document.head.append(e); }));
export const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch { return d; } };
export const list = (k) => { const v = J(k, []); return Array.isArray(v) ? v : []; };
export const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } };
export const at = (x) => +new Date(x?.ts || x?.at || x?.updatedAt || x?.created || 0) || 0;
export const view = () => document.getElementById('view') || document.body;
/* ждать узел, пока открыт тот же маршрут */
export function waitFor(sel, alive, ms = 12000) {
  return new Promise((ok) => {
    const t0 = Date.now(), tick = () => { if (!alive()) return ok(null); const n = view().querySelector(sel); if (n) return ok(n); if (Date.now() - t0 > ms) return ok(null); setTimeout(tick, 80); };
    tick();
  });
}
export function ring(label, pct, sub = '', href = '') {
  const has = Number.isFinite(pct), v = has ? Math.max(0, Math.min(100, pct)) : 0, tag = href ? 'a' : 'div';
  return `<${tag} class="tz-ring${has ? '' : ' tz-na'}"${href ? ` href="${href}"` : ''}><i style="--p:${v}" role="img" aria-label="${esc(label)}: ${has ? Math.round(v) + '%' : 'нет данных'}"><b>${has ? Math.round(v) + '%' : '—'}</b></i><span>${esc(label)}</span><small>${esc(sub || (has ? '' : 'Нет данных'))}</small></${tag}>`;
}
export const rings = (title, html) => `<section class="panel tz-rings" aria-label="${esc(title)}"><h2>${esc(title)}</h2><div class="tz-rr">${html}</div></section>`;
export async function chart(node, option) {
  await loadScript('./vendor/echarts/echarts.min.js'); if (!node.isConnected) return null;
  const c = window.echarts.init(node, null, { renderer: 'svg' }), ink = '#b9a28c', line = 'rgba(222,170,110,.18)';
  const ax = (a) => (a ? { axisLabel: { color: ink }, axisLine: { lineStyle: { color: line } }, splitLine: { lineStyle: { color: line } }, ...a } : undefined);
  const o = { animation: false, color: ['#e8a254', '#c8704e', '#8a7a68', '#f3e9dc'], textStyle: { color: ink }, ...option };
  if (option.xAxis) o.xAxis = ax(option.xAxis);
  if (option.yAxis) o.yAxis = ax(option.yAxis);
  c.setOption(o); new ResizeObserver(() => { if (node.isConnected) c.resize(); }).observe(node); return c;
}
export const days14 = () => { const d0 = new Date().setHours(0, 0, 0, 0); return Array.from({ length: 14 }, (_, i) => d0 - (13 - i) * 864e5); };
export const perDay = (rows) => { const d = days14(), out = Array(14).fill(0); for (const x of rows) { const t = at(x); if (t < d[0]) continue; const k = Math.min(13, Math.floor((t - d[0]) / 864e5)); out[k]++; } return out; };
export const storagePct = async () => { const q = await navigator.storage?.estimate?.().catch(() => null); return q?.quota ? { pct: (q.usage / q.quota) * 100, used: q.usage, quota: q.quota } : null; };
export const mb = (n) => (n >= 1073741824 ? (n / 1073741824).toFixed(1) + ' ГБ' : n >= 1048576 ? (n / 1048576).toFixed(1) + ' МБ' : Math.round(n / 1024) + ' КБ');
