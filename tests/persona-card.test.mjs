import test from 'node:test'; import assert from 'node:assert/strict';
import { validateCard, normalizeCard } from '../src/persona-card.js';
test('character card v3: валидация и нормализация', () => {
  assert.equal(validateCard({ spec: 'chara_card_v2', data: { name: 'x' } }).ok, false);
  assert.equal(validateCard({ spec: 'chara_card_v3', data: { name: ' ' } }).ok, false);
  assert.equal(validateCard({ spec: 'chara_card_v3', data: { name: 'Аня', tags: [1] } }).ok, false);
  const j = { spec: 'chara_card_v3', spec_version: '3.0', data: { name: 'Аня', description: 'd', tags: ['a'] } };
  assert.equal(validateCard(j).ok, true);
  const n = normalizeCard(j); assert.equal(n.data.name, 'Аня'); assert.equal(n.data.first_mes, ''); assert.deepEqual(n.data.tags, ['a']);
});
