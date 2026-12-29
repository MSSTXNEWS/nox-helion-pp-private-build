/* NOX · кадр под размер блока и плотность экрана: миниатюра 720×450, полный 1920×1200, для стоячих блоков 1170×2532 (без растяжения = без «мыла») */
const P = new URL('../../vendor/pics/', import.meta.url).href;
export const TALL = ['spire', 'chat', 'home', 'throne', 'memory'];
const hash = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7);
export function pick(name, w, h) {
  const d = window.devicePixelRatio || 1, up = (nw, nh) => Math.max((w * d) / nw, (h * d) / nh);
  if (up(720, 450) <= 1.1) return `${P}t/${name}.webp`;
  if (h > w * 1.15) return `${P}v/${TALL.includes(name) ? name : TALL[hash(name) % TALL.length]}.webp`;
  return `${P}${name}.webp`;
}
