import test from 'node:test'; import assert from 'node:assert/strict';
globalThis.location = globalThis.location || { origin: 'http://x', search: '', hostname: 'x' };
globalThis.localStorage = globalThis.localStorage || { getItem: () => null, setItem() {} };
const { wavFromFloat32, cuesFromResponse } = await import('../src/stt-client.js');
test('wav header', async () => { const b = wavFromFloat32(new Float32Array(16000)); assert.equal(b.size, 44 + 32000); const u = new Uint8Array(await b.arrayBuffer()); assert.equal(String.fromCharCode(...u.slice(0, 4)), 'RIFF'); });
test('cues: one text', () => assert.deepEqual(cuesFromResponse({ text: ' привет ' }, 5), [{ s: 0, e: 5, t: 'привет' }]));
test('cues: list', () => assert.equal(cuesFromResponse({ segments: [{ start: 1, end: 2, text: 'a' }, { start: 3, end: 2, text: 'bad' }, { start: 0, end: 1, text: '' }] }).length, 1));
test('cues: empty', () => { assert.deepEqual(cuesFromResponse(null), []); assert.deepEqual(cuesFromResponse({}), []); });
test('recognize: сырое тело, без FormData', async () => {
  const { recognize } = await import('../src/stt-client.js'); let seen;
  globalThis.fetch = async (u, o) => { seen = o; return { status: 200, ok: true, text: async () => JSON.stringify({ text: 'привет' }) }; };
  const wav = wavFromFloat32(new Float32Array(160)); const r = await recognize(wav);
  assert.equal(seen.method, 'POST'); assert.equal(seen.body, wav); assert.equal(seen.headers['Content-Type'], 'audio/wav'); assert.equal(r.cls.status, 'LIVE'); assert.equal(r.cues[0].t, 'привет');
});
test('recognize: 503 stt_backend_down → HOLD', async () => {
  const { recognize } = await import('../src/stt-client.js');
  globalThis.fetch = async () => ({ status: 503, ok: false, text: async () => JSON.stringify({ error: 'stt_backend_down' }) });
  const r = await recognize(wavFromFloat32(new Float32Array(16))); assert.equal(r.cls.status, 'HOLD'); assert.deepEqual(r.cues, []);
});
