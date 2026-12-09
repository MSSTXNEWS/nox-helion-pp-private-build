/* NOX · ЕДИНЫЙ pulse-bus (AUD2-P09): один requestAnimationFrame на всё приложение; подписчики вызываются только пока вкладка видима и (для элементов) элемент в экране.
   В фоне (document.hidden) цикл ОСТАНОВЛЕН: 0 активных rAF/таймеров. Подписка: pulse.on(fn(dt, t)) -> off(); pulse.watch(el, fn) — только пока el виден (IntersectionObserver).
   Частота пульса из реальной нагрузки/yield — через liveStore (CAN-LINK-20), не из таймера: pulse.setRate(hz|null) (null = родная частота кадров). Ничего не рисует сам. */
const subs = new Set(); let raf = 0, last = 0, minDt = 0;
const loop = (t) => { raf = 0; if (document.hidden || !subs.size) { last = 0; return; } const dt = last ? t - last : 16; if (dt >= minDt) { last = t; subs.forEach((f) => { try { f(dt, t); } catch { /* подписчик не должен ронять шину */ } }); } raf = requestAnimationFrame(loop); };
const kick = () => { if (!raf && !document.hidden && subs.size) raf = requestAnimationFrame(loop); };
document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; last = 0; } else kick(); });
const io = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver((es) => es.forEach((e) => { const w = e.target.__pulse; if (w) { w.vis = e.isIntersecting; } })) : null;
export const pulse = {
  on(fn) { subs.add(fn); kick(); return () => { subs.delete(fn); if (!subs.size) { cancelAnimationFrame(raf); raf = 0; last = 0; } }; },
  watch(el, fn) { const w = { vis: !io }; el.__pulse = w; io?.observe(el); const off = pulse.on((dt, t) => { if (w.vis) fn(dt, t); }); return () => { off(); io?.unobserve(el); delete el.__pulse; }; },
  setRate(hz) { minDt = hz && hz > 0 ? 1000 / hz : 0; },
  get active() { return !!raf; }, get size() { return subs.size; }
};
