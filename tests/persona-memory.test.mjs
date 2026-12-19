import test from 'node:test'; import assert from 'node:assert/strict';
globalThis.location = { origin: 'http://x', search: '', hostname: 'x' }; globalThis.localStorage = { getItem: () => null, setItem() {} };
const { normalizeFacts, mergeFacts, voiceEngines, pickVoice, MAX_FACTS } = await import('../src/persona-memory.js');
test('нормализация и дубли', () => { const n = normalizeFacts([' Любит  чай ', 'любит чай', '', { text: 'Живёт в Москве', src: 'владелец' }, 5]); assert.equal(n.length, 2); assert.equal(n[0].t, 'Любит чай'); assert.equal(n[1].src, 'владелец'); });
test('слияние не затирает', () => { const a = normalizeFacts(['a'], 'владелец'); const m = mergeFacts(a, ['a', 'b']); assert.equal(m.length, 2); assert.equal(m[0].src, 'владелец'); });
test('лимит', () => assert.equal(normalizeFacts(Array.from({ length: 700 }, (_, i) => 'f' + i)).length, MAX_FACTS));
test('не массив', () => assert.deepEqual(normalizeFacts({ a: 1 }), []));
test('voiceEngines', () => { assert.deepEqual(voiceEngines({ tts: ['kokoro', { name: 'piper' }, null] }), ['kokoro', 'piper']); assert.deepEqual(voiceEngines({}), []); assert.deepEqual(voiceEngines(null), []); });
test('pickVoice: сохранённый → dmitri → пусто', () => { assert.equal(pickVoice(['kokoro', 'piper ru_RU-dmitri-medium'], ''), 'piper ru_RU-dmitri-medium'); assert.equal(pickVoice(['kokoro', 'x'], 'x'), 'x'); assert.equal(pickVoice(['kokoro'], 'нет'), ''); assert.equal(pickVoice(null, ''), ''); });
