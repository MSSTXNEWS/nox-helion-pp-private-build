/* NOX · тонкий адаптер «живых миров» CHRONOS / SOMNIUM / FORGE / SYNAPSE.
   Рисует ОРИГИНАЛЬНЫЕ функции V29.3 (vendor/nox-worlds/nox-cinematic-draw.js — дословный срез nox-cinematic-worlds.js, tools/extract_cinematic.mjs).
   Здесь только: canvas, цикл, цвет из токенов мира, качество, reduce-motion, пауза при скрытой вкладке, передача сцены HELION (three) в паузу.
   HELION рисует постоянная сцена three (D02-аналог) — как и в оригинале, 2D-слой для неё не включается. Новых WebGL-контекстов нет. */
import * as D from '../vendor/nox-worlds/nox-cinematic-draw.js';
import { onWorld, getWorld, readScenePalette, isReduce } from './worlds.js';

const NAME = { chronos: 'CHRONOS', somnium: 'SOMNIUM', forge: 'FORGE', synapse: 'SYNAPSE' };
const FN = { chronos: D.chronos, somnium: D.somnium, forge: D.forge, synapse: D.synapse };
const QN = { eco: 'ECO', on: 'BALANCED', high: 'MAX' }, FPS = { ECO: 14, BALANCED: 28, MAX: 50 }, DPR = { ECO: .75, BALANCED: 1.1, MAX: 1.5 };

export function initCinematic({ scene, onStats } = {}) {
  const cv = document.createElement('canvas'); cv.id = 'worldCv'; cv.setAttribute('aria-hidden', 'true');
  cv.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;z-index:var(--nox-z-scene);pointer-events:none;opacity:calc(var(--scene-op,1)*.9);display:none';
  (document.getElementById('scene') || document.body).after(cv);
  const ctx = cv.getContext('2d', { alpha: true });
  const st = { world: 'helion', raf: 0, last: 0, frames: 0, t0: performance.now(), fps: 0, col: [233, 180, 101], colUntil: 0, w: 1, h: 1 };
  const q = () => QN[scene?.level] || 'BALANCED';
  const api = { ok: !!ctx, get world() { return st.world; }, state: () => ({ world: st.world, active: st.world !== 'helion' && !!st.raf || (st.world !== 'helion' && isReduce()), fps: st.fps, quality: q(), reduce: isReduce(), extraWebGLContexts: 0, source: 'nox-cinematic-worlds.js V29.3 sha256 ' + D.SOURCE_SHA256.slice(0, 12) }) };
  if (!ctx) { api.reason = 'Canvas2D недоступен'; return api; }

  function palette() { const p = readScenePalette(); st.col = p.hot.map((v) => Math.round(v * 255)); }
  function resize() {
    const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, DPR[q()]);
    st.w = Math.max(1, r.width); st.h = Math.max(1, r.height); cv.width = Math.round(st.w * dpr); cv.height = Math.round(st.h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function paint(t) {
    D.setCtx(q(), st.world); ctx.clearRect(0, 0, st.w, st.h);
    D.backdrop(ctx, st.w, st.h, t); FN[st.world](ctx, st.w, st.h, t, st.col); D.paintWorldLayer(ctx, st.w, st.h, t, st.col);
  }
  function loop(ms) {
    st.raf = 0; if (st.world === 'helion' || document.hidden || isReduce()) return;
    const fps = FPS[q()]; if (ms - st.last < 1000 / fps) { st.raf = requestAnimationFrame(loop); return; }
    st.last = ms; if (ms < st.colUntil) palette(); paint(ms * .001);
    st.frames++; if (ms - st.t0 > 1000) { st.fps = Math.round(st.frames * 1000 / (ms - st.t0)); st.frames = 0; st.t0 = ms; onStats?.(st.fps, st.world); }
    st.raf = requestAnimationFrame(loop);
  }
  function refresh() {
    cancelAnimationFrame(st.raf); st.raf = 0; const w = getWorld(); st.world = w;
    if (w === 'helion') { cv.style.display = 'none'; scene?.setActive?.(true); onStats?.(0, 'helion'); return; }
    scene?.setActive?.(false); cv.style.display = 'block'; resize(); palette(); st.colUntil = performance.now() + 1800;
    if (isReduce()) { paint(12); onStats?.(0, w, 'reduce'); } else st.raf = requestAnimationFrame(loop);
  }
  onWorld(refresh); new ResizeObserver(() => { if (st.world !== 'helion') { resize(); if (isReduce()) paint(12); } }).observe(document.documentElement);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && st.world !== 'helion' && !st.raf && !isReduce()) st.raf = requestAnimationFrame(loop); });
  document.addEventListener('nox:quality', () => setTimeout(() => { if (st.world !== 'helion') { resize(); isReduce() && paint(12); } }, 50));
  refresh(); api.refresh = refresh; api.NAME = NAME; return api;
}
