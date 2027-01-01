import assert from 'node:assert/strict';
import { shortest, pagerank } from '../../apps/studio/tz.js';
const e = [{ a: 1, b: 2 }, { a: 2, b: 3 }, { a: 1, b: 4 }, { a: 4, b: 3 }, { a: 3, b: 5 }];
assert.equal(shortest(e, 1, 5).length, 4); assert.equal(shortest(e, 5, 1), null);
const r = pagerank([1, 2, 3, 4, 5], e); assert.ok(Math.abs([...r.values()].reduce((a, b) => a + b) - 1) < 1e-9); assert.ok(r.get(3) > r.get(1));
console.log('tz_test: OK');
