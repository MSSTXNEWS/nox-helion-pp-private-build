import test from 'node:test'; import assert from 'node:assert/strict';
Object.defineProperty(globalThis, 'navigator', { value: { userAgent: 'node' }, configurable: true });
globalThis.devicePixelRatio = 1; globalThis.document = { createElement: () => ({ getContext: () => null, style: {} }), head: { append() {} }, documentElement: { style: {} }, addEventListener() {} }; globalThis.window = globalThis; globalThis.location = { href: 'http://x/' }; globalThis.matchMedia = () => ({ matches: false, addEventListener() {} });
const { summarize } = await import('../src/hub-live.js');
test('hub-live: summarize по контракту /v7/health/routes', () => {
  assert.equal(summarize(null), null); assert.equal(summarize({}), null);
  const s = summarize({ routes: { chat: { state: 'works' }, a: { state: 'hold', reason: 'нет эндпоинта' }, b: { state: 'weird' } }, events: { chat: 3, a: -1 } });
  assert.deepEqual(s.counts, { works: 1, hold: 1, 'no-data': 1 }); assert.equal(s.total, 3); assert.equal(s.events, 3); assert.equal(s.rows.find((x) => x.id === 'a').events, null);
});
