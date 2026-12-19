import test from 'node:test'; import assert from 'node:assert/strict';
globalThis.location = { origin: 'http://x', search: '', hostname: 'x' }; globalThis.localStorage = { getItem: () => null, setItem() {} };
const m = await import('../src/k1-media.js');
test('mediaFromResponse: массив, объект, одиночный', () => {
  assert.equal(m.mediaFromResponse({ stems: [{ stem: 'vocals', file: 'a/v.wav' }, 'b.wav'] }).length, 2);
  assert.deepEqual(m.mediaFromResponse({ stems: { vocals: 'v.wav', drums: 'd.wav' } }).map((x) => x.label), ['vocals', 'drums']);
  assert.equal(m.mediaFromResponse({ file: 'out.mp4' })[0].name, 'out.mp4');
  assert.deepEqual(m.mediaFromResponse(null), []); assert.deepEqual(m.mediaFromResponse({ ok: true }), []);
});
test('mediaFromResponse: абсолютный /v7/media не двоится', () => assert.equal(m.mediaFromResponse({ url: '/v7/media/file/x.wav' })[0].url, '/v7/media/file/x.wav'));
test('checkEdl: лимиты и keyframes', () => {
  const ok = m.checkEdl({ clips: [{ in: 0, out: 10, keyframes: [{ t: 1, scale: 1.2, opacity: 1 }] }] }, 1e6); assert.equal(ok.ok, true); assert.equal(ok.notes.length, 1);
  assert.equal(m.checkEdl({ clips: [{ in: 0, out: 61 }] }).ok, false);
  assert.equal(m.checkEdl({ clips: Array.from({ length: 21 }, () => ({ in: 0, out: 1 })) }).ok, false);
  assert.equal(m.checkEdl({ clips: [{ in: 0, out: 5 }] }, 101 * 1048576).ok, false); assert.equal(m.checkEdl({}).ok, false);
});
test('explain: 401/503/403', () => {
  assert.match(m.explain({ http: 401 }), /вход/); assert.match(m.explain({ http: 503, data: { reason: 'нет VAE' } }), /HOLD.*нет VAE/);
  assert.match(m.explain({ http: 403, data: { error: 'image_guard nsfw' } }), /модерац/);
});
test('warningsOf', () => assert.deepEqual(m.warningsOf({ warnings: ['a', { message: 'b' }, null] }), ['a', 'b']));
