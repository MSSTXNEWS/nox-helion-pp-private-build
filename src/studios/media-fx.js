/* Наклон карточек до 6° (ТЗ И-12.10): vanilla-tilt 1.8.1 (MIT, vendor/vanilla-tilt). Только мышь и без «уменьшить движение». */
import { loadScript } from '../lib/db.js';
export async function tilt(root, selector) {
  if (matchMedia('(prefers-reduced-motion: reduce), (hover: none)').matches) return () => {};
  await loadScript('./vendor/vanilla-tilt/vanilla-tilt.min.js');
  const done = new Set(), run = () => { done.forEach((n) => { if (!n.isConnected) { n.vanillaTilt?.destroy(); done.delete(n); } }); root.querySelectorAll(selector).forEach((n) => { if (done.has(n)) return; done.add(n); window.VanillaTilt.init(n, { max: 6, speed: 400, scale: 1.02, glare: true, 'max-glare': .18 }); }); };
  const mo = new MutationObserver(run); mo.observe(root, { childList: true, subtree: true }); run();
  return () => { mo.disconnect(); done.forEach((n) => n.vanillaTilt?.destroy()); done.clear(); };
}
