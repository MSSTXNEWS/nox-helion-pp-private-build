import { test } from 'node:test'; import assert from 'node:assert/strict';
globalThis.matchMedia = () => ({ matches: false, addEventListener() {} });
globalThis.document = { getElementById: () => null, addEventListener() {}, documentElement: {} };
globalThis.MutationObserver = class { observe() {} };
const { pinchPan } = await import('../src/mobile-studios.js');
function el() { const h = {}; return { addEventListener: (t, f) => { h[t] = f; }, removeEventListener() {}, setPointerCapture() {}, getBoundingClientRect: () => ({ left: 0, width: 300 }), h }; }
test('pinch: масштаб растёт и ограничен max', () => {
  const e = el(); let st; pinchPan(e, { max: 4, onChange: (v) => { st = v; } });
  e.h.pointerdown({ pointerId: 1, clientX: 100, clientY: 0 }); e.h.pointerdown({ pointerId: 2, clientX: 200, clientY: 0 });
  e.h.pointermove({ pointerId: 2, clientX: 300, clientY: 0 }); assert.equal(st.scale, 2);
  e.h.pointermove({ pointerId: 2, clientX: 900, clientY: 0 }); assert.equal(st.scale, 4);
});
test('pinch: min 1 сбрасывает сдвиг', () => {
  const e = el(); let st; pinchPan(e, { onChange: (v) => { st = v; } });
  e.h.pointerdown({ pointerId: 1, clientX: 100, clientY: 0 }); e.h.pointerdown({ pointerId: 2, clientX: 200, clientY: 0 });
  e.h.pointermove({ pointerId: 2, clientX: 120, clientY: 0 }); assert.equal(st.scale, 1); assert.equal(st.x, 0);
});
test('двойной тап: левая треть передаётся как fx<.33', () => {
  const e = el(); let fx = null; pinchPan(e, { onDoubleTap: (v) => { fx = v; } });
  for (let k = 0; k < 2; k++) { e.h.pointerdown({ pointerId: 1, clientX: 30, clientY: 0 }); e.h.pointerup({ pointerId: 1, clientX: 30, clientY: 0 }); }
  assert.ok(fx !== null && fx < .33);
});
test('контракт событий граф-нод/слоёв присутствует в страницах', async () => {
  const { readFileSync } = await import('node:fs');
  const f = readFileSync(new URL('../src/pages/flow.js', import.meta.url), 'utf8'), l = readFileSync(new URL('../src/pages/layers.js', import.meta.url), 'utf8');
  for (const n of ['nox:graph-zoom', 'nox:graph-resize']) assert.ok(f.includes(n), n);
  for (const n of ['nox:stage-scale', 'nox:stroke-cancel', 'getAbsoluteTransform']) assert.ok(l.includes(n), n);
});
test('ключи маски согласованы между Слоями, Фото и мобильным слоем', async () => {
  const { readFileSync } = await import('node:fs'); const r = (n) => readFileSync(new URL('../src/' + n, import.meta.url), 'utf8');
  for (const f of ['pages/layers.js', 'pages/photo.js', 'mobile-studios.js']) assert.ok(r(f).includes('nox.photo.mask'), f);
  assert.ok(r('mobile-studios.js').includes('nox.photo.sheet'));
  assert.ok(r('ai-mobile-sheet.js').includes('/v7/voice/status'));
});
