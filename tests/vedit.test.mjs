import test from 'node:test'; import assert from 'node:assert/strict';
Object.defineProperty(globalThis, 'navigator', { value: { userAgent: 'node' }, configurable: true });
globalThis.document = { head: { append() {} }, querySelector: () => null, createElement: () => ({}) }; globalThis.location = { href: 'http://x/' };
const { parseCues, toVtt, toEdl } = await import('../src/pages/vedit.js');
test('vedit: VTT/SRT разбор и экспорт', () => {
  const c = parseCues('WEBVTT\n\n1\n00:00:01.500 --> 00:00:03.000\nПривет\n\n00:04,000 --> 00:05,250\nМир\nстрока2\n\nплохой блок\n');
  assert.equal(c.length, 2); assert.equal(c[0].s, 1.5); assert.equal(c[1].e, 5.25); assert.equal(c[1].t, 'Мир\nстрока2');
  const v = toVtt(c); assert.ok(v.startsWith('WEBVTT')); assert.deepEqual(parseCues(v).map((x) => [x.s, x.e]), [[1.5, 3], [4, 5.25]]);
});
test('vedit: EDL обрезает и сдвигает реплики', () => {
  const e = toEdl('a.mp4', 10, 2, 5, [{ s: 1, e: 3, t: 'a' }, { s: 6, e: 7, t: 'b' }]);
  assert.deepEqual(e.clips[0], { track: 'V1', in: 2, out: 5, keyframes: [] }); assert.equal(e.subtitles.length, 1); assert.deepEqual([e.subtitles[0].s, e.subtitles[0].e], [0, 1]);
});
test('vedit: ключи — линейная интерполяция и экспорт в EDL', async () => {
  const { valueAt } = await import('../src/pages/vedit.js');
  const k = [{ t: 2, scale: 1, opacity: 1 }, { t: 4, scale: 2, opacity: 0 }];
  assert.deepEqual(valueAt([], 1), { scale: 1, opacity: 1 }); assert.deepEqual(valueAt(k, 1), { scale: 1, opacity: 1 }); assert.deepEqual(valueAt(k, 3), { scale: 1.5, opacity: 0.5 }); assert.deepEqual(valueAt(k, 9), { scale: 2, opacity: 0 });
  const { toEdl } = await import('../src/pages/vedit.js'); assert.deepEqual(toEdl('a', 10, 1, 5, [], k).clips[0].keyframes, [{ t: 1, scale: 1, opacity: 1 }, { t: 3, scale: 2, opacity: 0 }]);
});
