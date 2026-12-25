/* NOX · ambilight для кино-режима: приём «сэмплинг кадра» — кадры <video> рисуются в крошечный canvas (requestVideoFrameCallback), canvas растягивается и размывается CSS позади плеера.
   Готовой «установочной» библиотеки с нужной лицензией не взято: приём 20 строк, зависимостей нет, ресурсов почти (64×36 px, ≤ 12 кадров/с). Источник без CORS тоже работает (drawImage без чтения пикселей).
   Свет только от реального кадра: пауза/нет видео → слой гаснет. reduce-motion → выключено. */
export function ambilight(video, host, { fps = 12 } = {}) {
  /* canvas создаётся только при включении (лимит ≤2 canvas на экран: сцена + ambilight) */
  let cv = null, g = null; host.classList.add('amb'); let on = false, id = 0, last = 0;
  const frame = (t) => { if (!on) return; if (t - last > 1000 / fps && video.readyState >= 2 && video.videoWidth) { try { g.drawImage(video, 0, 0, 64, 36); last = t; } catch { /* кадр недоступен */ } } id = video.requestVideoFrameCallback ? video.requestVideoFrameCallback((n) => frame(performance.now())) : requestAnimationFrame(frame); };
  return { set(v) { on = !!v; host.dataset.on = String(on); cancelAnimationFrame(id); video.cancelVideoFrameCallback?.(id); if (on && !cv) { cv = document.createElement('canvas'); cv.className = 'amb-c'; cv.width = 64; cv.height = 36; cv.setAttribute('aria-hidden', 'true'); host.prepend(cv); g = cv.getContext('2d'); } if (!on && cv) { cv.remove(); cv = null; g = null; } if (on) frame(performance.now()); }, get on() { return on; }, destroy() { on = false; cv?.remove(); host.classList.remove('amb'); } };
}
