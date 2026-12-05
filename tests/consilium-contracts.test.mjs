import test from 'node:test';
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = process.env.NOX_SOURCE_ROOT || fileURLToPath(new URL('../', import.meta.url));
const engine = await import(pathToFileURL(resolve(root, 'src/consilium/engine.js')));
const event = (name, data) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
const stream = (...events) => new Response(events.join(''), { headers: { 'Content-Type': 'text/event-stream' } });
const journal = (events) => Response.json({ finished: true, events });

test('council error remains failure even if followed by a terminal done frame', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => stream(
    event('start', { id: 'run-1' }), event('error', { detail: 'runner failed' }), event('done', {})
  ));
  const seen = [];
  const result = await engine.run({ task: 'test', config: {}, onEvent: (name) => seen.push(name) });
  assert.equal(result.ok, false);
  assert.equal(result.ended, 'error');
  assert.equal(result.error, 'runner failed');
  assert.equal(result.id, 'run-1');
  assert.deepEqual(seen, ['start', 'error', 'done']);
});

test('normal terminal done remains successful', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => stream(event('start', { id: 'run-2' }), event('done', {})));
  const result = await engine.run({ task: 'test', config: {}, onEvent() {} });
  assert.equal(result.ok, true);
  assert.equal(result.ended, 'done');
  assert.equal(result.error, undefined);
});

test('finished journal reports an error even when its frame precedes the resume cursor', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => journal([
    { event: 'start', data: { id: 'run-3' } },
    { event: 'error', data: { detail: 'journal failure' } },
    { event: 'done', data: {} }
  ]));
  const seen = [];
  const result = await engine.resume('run-3', 2, (name) => seen.push(name));
  assert.equal(result.ok, false);
  assert.equal(result.finished, true);
  assert.equal(result.error, 'journal failure');
  assert.deepEqual(seen, ['done']);
});

test('a dropped stream resumed to an error is not relabelled done', async (t) => {
  let requests = 0;
  t.mock.method(globalThis, 'fetch', async () => ++requests === 1
    ? stream(event('start', { id: 'run-4' }))
    : journal([{ event: 'start', data: { id: 'run-4' } }, { event: 'error', data: { detail: 'resumed failure' } }]));
  const result = await engine.run({ task: 'test', config: {}, onEvent() {} });
  assert.equal(requests, 2);
  assert.equal(result.resumed, true);
  assert.equal(result.ok, false);
  assert.equal(result.ended, 'error');
  assert.equal(result.error, 'resumed failure');
});
