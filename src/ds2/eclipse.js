/* NOX · ds2/eclipse.js · переход «Затмение» (SIG-03): круговое раскрытие от элемента-источника (орб), 480 мс, ease .22,.8,.24,1.
   eclipse(apply, fromEl) — apply() меняет мир/тему/маршрут. Фолбэк: fade 160 мс (reduce, ECO, нет View Transitions). Свой код ≤30 строк, без движка. */
export function eclipse(apply, fromEl) {
  const root = document.documentElement, reduce = root.dataset.noxReduce === '1' || matchMedia('(prefers-reduced-motion: reduce)').matches || root.dataset.noxQEff === 'eco';
  if (!document.startViewTransition || reduce) { if (document.startViewTransition) { document.startViewTransition(apply); } else apply(); return; }
  const b = (fromEl || document.querySelector('.tb-logo'))?.getBoundingClientRect(), x = b ? b.left + b.width / 2 : innerWidth / 2, y = b ? b.top + b.height / 2 : 0;
  const r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  const vt = document.startViewTransition(apply);
  vt.ready.then(() => document.documentElement.animate({ clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${r}px at ${x}px ${y}px)`] }, { duration: 480, easing: 'cubic-bezier(.22,.8,.24,1)', pseudoElement: '::view-transition-new(root)' })).catch(() => {});
  return vt;
}
window.noxEclipse = eclipse;
