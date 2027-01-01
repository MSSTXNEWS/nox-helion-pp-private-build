/* NOX · снимок текущего раздела в PNG (html-to-image, MIT). Локально; фон-сцена на WebGL в снимок не входит. */
import { download } from './files.js';
const lib = () => window.htmlToImage ? Promise.resolve(window.htmlToImage) : new Promise((ok, no) => {
  const s = document.createElement('script'); s.src = new URL('../../vendor/html-to-image/html-to-image.js', import.meta.url).href;
  s.onload = () => ok(window.htmlToImage); s.onerror = () => no(new Error('не загрузилась библиотека снимка')); document.head.append(s);
});
/* html-to-image не учитывает backface-visibility: оборотные стороны плиток убираем сами */
const visibleFace = (n) => {
  if (!(n instanceof Element)) return true;
  const s = getComputedStyle(n);
  if (s.backfaceVisibility !== 'hidden' || s.transform === 'none') return true;
  const m = new DOMMatrixReadOnly(s.transform);
  return m.m33 > 0;
};
export async function shot(node = document.getElementById('view')) {
  const h = await lib();
  const bg = getComputedStyle(document.body).backgroundColor;
  const blob = await h.toBlob(node, { filter: visibleFace, pixelRatio: Math.min(2, devicePixelRatio || 1), backgroundColor: !bg || bg === 'rgba(0, 0, 0, 0)' ? '#0a0506' : bg });
  if (!blob) throw new Error('снимок не получился');
  download(blob, `nox-${(location.hash.replace(/^#\/?/, '').split(/[/?]/)[0] || 'home')}.png`);
  return blob.size;
}
