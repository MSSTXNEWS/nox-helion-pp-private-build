import { test } from 'node:test'; import assert from 'node:assert/strict';
import { normalize } from '../src/tiles-status.js';
test('контракт', () => {
  const m = normalize({ routes: { chat: { state: 'works', ts: 1 }, voice: { state: 'hold', reason: '404' }, x: { state: 'bogus' } }, events: { chat: 3, voice: -1 } });
  assert.equal(m.chat.status, 'works'); assert.equal(m.chat.events, 3);
  assert.equal(m.voice.status, 'hold'); assert.equal(m.voice.events, null);
  assert.equal(m.x.status, 'no-data');
});
test('мусор → пусто', () => { assert.deepEqual(normalize(null), {}); assert.deepEqual(normalize({ organs: {} }), {}); });
