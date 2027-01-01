/* NOX · приборные страницы на ПК: общий каркас. Графики и кольца — ECharts 6 (vendor/echarts), своё здесь только палитра и тема. */
import { C, glyph } from '../nox-kit.js';
export { C, glyph };
export const PC = () => matchMedia('(min-width: 900px)').matches;
export const REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const fmt = (n) => (Number(n) || 0).toLocaleString('ru-RU', { maximumFractionDigits: 2 });
export const INK = '#ecdcc0', DIM = '#a8947a', LINE = 'rgba(214,170,110,.18)', HI = '#e0a04a', SAND = '#e8cf9e', RED = '#b3402a';
export const PIC = (n) => new URL(`../../../vendor/pics/${n}.webp`, import.meta.url).href;
export function css(...names) {
  for (const [id, href] of [['aug-css', '../../../vendor/augmented-ui/augmented-ui.min.css'], ['glass-css', '../../glass.css'], ['gk-css', '../../../vendor/ready/glasskit/glasskit.css']]) {
    if (document.getElementById(id)) continue;
    const l = document.createElement('link'); l.id = id; l.rel = 'stylesheet'; l.href = new URL(href, import.meta.url).href; document.head.append(l);
  }
  for (const n of ['pk', ...names]) {
    if (document.getElementById('pk-css-' + n)) continue;
    const l = document.createElement('link'); l.id = 'pk-css-' + n; l.rel = 'stylesheet'; l.href = new URL(`./${n}.css`, import.meta.url).href; document.head.append(l);
  }
}
/* корень страницы: свой кадр-фон; чужие декоративные слои скрываются в pk.css */
export function frame(el, id, pic, inner) {
  css(id); document.body.dataset.nxflat = 'pk'; /* art.js не клеит кадры в блоки */
  el.innerHTML = `<div class="pk pk-${id}" data-noart style="--pic:url('${PIC(pic)}')">${inner}</div>`;
  glass(el.firstElementChild);
  return el.firstElementChild;
}
/* все плашки — общим стеклом проекта (src/glass.css + augmented-ui) */
export function glass(root) { for (const p of root.querySelectorAll('.pk-p')) { p.classList.add('gl'); p.setAttribute('data-augmented-ui', 'tl-clip br-clip border'); } }
export const title = (id, t, sub, right = '') => `<header class="pk-top">${glyph(id)}<h1>${t}</h1><span class="pk-sub">${sub}</span><div class="pk-tools">${right}</div></header>`;

const scripts = {};
export const script = (path) => scripts[path] ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = new URL('../../../vendor/' + path, import.meta.url).href; s.onload = ok; s.onerror = () => { delete scripts[path]; no(new Error(path)); }; document.head.append(s); });
/* движок графиков: set(узел, option) создаёт/обновляет ECharts; dispose() при уходе со страницы */
export async function charts() {
  await script('echarts/echarts.min.js');
  const map = new Map(), ro = new ResizeObserver((l) => l.forEach((e) => map.get(e.target)?.resize()));
  return {
    set(node, option, on) {
      let c = map.get(node);
      if (!c) { c = window.echarts.init(node, null, { renderer: 'canvas' }); map.set(node, c); ro.observe(node); if (on) c.on('click', on); }
      if (option.series?.[0]?.type === 'gauge') c.clear(); // ECharts: повторная отрисовка gauge без стрелки падает
      c.setOption({ animation: !REDUCE(), animationDuration: 900, animationEasing: 'cubicOut', textStyle: { color: DIM, fontFamily: getComputedStyle(node).fontFamily }, ...option }, true);
      return c;
    },
    dispose() { ro.disconnect(); map.forEach((c) => c.dispose()); map.clear(); }
  };
}
export const glow = (color, n = 10) => ({ shadowBlur: n, shadowColor: color });
export const fade = (color, a = .45) => ({ type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: color + Math.round(a * 255).toString(16).padStart(2, '0') }, { offset: 1, color: color + '00' }] });
/* кольцо: насечка снаружи, дуга значения внутри */
export function gauge(p, big, label, color = HI, size = 19) {
  return { series: [
    { type: 'gauge', radius: '88%', center: ['50%', '48%'], startAngle: 225, endAngle: -45, min: 0, max: 1, pointer: { show: false }, progress: { show: p != null, width: 7, itemStyle: { color, ...glow(color) } }, axisLine: { lineStyle: { width: 7, color: [[1, 'rgba(255,220,170,.1)']] } }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, title: { offsetCenter: [0, '92%'], color: DIM, fontSize: 10 }, detail: { offsetCenter: [0, 0], color: INK, fontSize: size, fontWeight: 300, formatter: () => big }, data: [{ value: p == null ? 0 : Math.max(0, Math.min(1, p)), name: label }] },
    { type: 'gauge', radius: '66%', center: ['50%', '48%'], startAngle: 90, endAngle: -270, pointer: { show: false }, axisLine: { show: false }, axisTick: { distance: 0, length: 4, splitNumber: 1, lineStyle: { color: LINE, width: 1 } }, splitNumber: 40, splitLine: { show: false }, axisLabel: { show: false }, detail: { show: false }, title: { show: false }, data: [{ value: 0 }] }
  ] };
}
