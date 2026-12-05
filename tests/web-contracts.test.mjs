// Run: node --experimental-vm-modules --test tests/web-contracts.test.mjs
// NOX_SOURCE_ROOT can point at an untouched baseline for red/green comparison.
// Actual page/chat modules execute in a fresh VM; only browser/network/vendor
// boundaries are doubles. The real code/model.js implements hashes, prompts,
// harness serialization and gateStatus. No source-text assertions or npm deps.
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setMaxListeners } from 'node:events';

const ROOT = resolve(process.env.NOX_SOURCE_ROOT || fileURLToPath(new URL('../', import.meta.url)));
const FENCE = String.fromCharCode(96).repeat(3);
const quiet = { log() {}, warn() {}, error() {} };
const flush = async () => { for (let i = 0; i < 16; i++) await Promise.resolve(); };
const deferred = () => {
  let resolvePromise, reject;
  const promise = new Promise((ok, no) => { resolvePromise = ok; reject = no; });
  return { promise, resolve: resolvePromise, reject };
};
const escapeHTML = (s) => String(s ?? '').replace(/[&<>"']/g, (c) =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

class Target {
  listeners = new Map();
  events = [];
  addEventListener(type, fn, options = {}) {
    if (options.signal?.aborted) return;
    if (!this.listeners.has(type)) this.listeners.set(type, new Set());
    this.listeners.get(type).add(fn);
    if (options.signal) {
      setMaxListeners(0, options.signal);
      options.signal.addEventListener('abort', () => this.removeEventListener(type, fn), { once: true });
    }
  }
  removeEventListener(type, fn) { this.listeners.get(type)?.delete(fn); }
  dispatchEvent(event) {
    this.events.push(event);
    for (const fn of [...(this.listeners.get(event.type) || [])]) fn.call(this, event);
    return true;
  }
  count(type) { return this.listeners.get(type)?.size || 0; }
}

class Element extends Target {
  constructor(tag = 'div') {
    super();
    this.tagName = tag.toUpperCase();
    this.dataset = {};
    this.style = {};
    this.attributes = new Map();
    this.nodes = new Map();
    this.children = [];
    this.value = '';
    this.id = '';
    this.textContent = '';
    this._html = '';
    this.scrollHeight = 100;
    this.scrollTop = 0;
    this.clientHeight = 100;
    this.removed = false;
    const classes = new Set();
    this.classList = {
      add: (...xs) => xs.forEach((x) => classes.add(x)),
      remove: (...xs) => xs.forEach((x) => classes.delete(x)),
      contains: (x) => classes.has(x),
      toggle: (x, on = !classes.has(x)) => { on ? classes.add(x) : classes.delete(x); return on; }
    };
  }
  set innerHTML(value) { this._html = String(value); this.textContent = ''; }
  get innerHTML() { return this._html; }
  querySelector(selector) {
    if (!this.nodes.has(selector)) {
      const node = new Element(selector === '#inp' ? 'textarea' : 'div');
      if (/^#[\w-]+$/.test(selector)) node.id = selector.slice(1);
      this.nodes.set(selector, node);
    }
    return this.nodes.get(selector);
  }
  querySelectorAll() { return []; }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  hasAttribute(name) { return this.attributes.has(name); }
  removeAttribute(name) { this.attributes.delete(name); }
  append(...nodes) { for (const node of nodes) { node.parentNode = this; this.children.push(node); } }
  replaceChildren(...nodes) { this.children = []; this.append(...nodes); }
  get lastElementChild() { return this.children.at(-1) || null; }
  remove() {
    this.removed = true;
    if (this.parentNode) this.parentNode.children = this.parentNode.children.filter((x) => x !== this);
  }
  replaceWith(node) {
    if (!this.parentNode) return;
    const i = this.parentNode.children.indexOf(this);
    if (i >= 0) { this.parentNode.children[i] = node; node.parentNode = this.parentNode; }
  }
  closest(selector) {
    if (selector === 'wa-button') return this.tagName === 'WA-BUTTON' ? this : null;
    if (selector.startsWith('#')) return this.id === selector.slice(1) ? this : null;
    const m = /^\[data-([\w-]+)\]$/.exec(selector);
    if (m) {
      const key = m[1].replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      return Object.hasOwn(this.dataset, key) ? this : null;
    }
    return null;
  }
  apply(value) { this.applied = value; }
  focus() {}
  setSelectionRange() {}
  animate() { return { finished: Promise.resolve() }; }
}

function environment() {
  const timers = new Map(), storage = new Map(), frames = [], streams = [], stopCalls = [];
  let timerSeq = 0, randomSeq = 0;
  const window = new Target(), document = new Target();
  document.documentElement = new Element('html');
  document.head = new Element('head');
  document.createElement = (tag) => {
    const node = new Element(tag);
    if (tag === 'iframe') { node.contentWindow = {}; frames.push(node); }
    return node;
  };
  class CustomEvent {
    constructor(type, options = {}) { this.type = type; this.detail = options.detail; }
  }
  const clock = {
    setTimeout(fn, ms) { const id = ++timerSeq; timers.set(id, { fn, ms }); return id; },
    clearTimeout(id) { timers.delete(id); }
  };
  const ctx = vm.createContext({
    console: quiet, window, document, AbortController, URL, URLSearchParams,
    HTMLElement: class extends Element { constructor() { super('nox-chat'); } },
    customElements: { define() {} }, CustomEvent, Event: CustomEvent,
    navigator: { clipboard: { writeText: async () => {} } },
    CSS: { escape: String }, location: { hash: '#/code' },
    getComputedStyle: () => ({ getPropertyValue: () => '' }),
    matchMedia: () => ({ matches: true, addEventListener() {}, removeEventListener() {} }),
    crypto: { randomUUID: () => 'uuid-' + (++randomSeq) },
    performance: { now: () => 1 },
    localStorage: {
      getItem: (key) => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, String(value)),
      removeItem: (key) => storage.delete(key)
    },
    fetch: async () => ({ status: 501, text: async () => 'Unsupported method' }),
    ...clock
  });
  // Deterministic identifiers; production still generates its own run IDs.
  ctx.Math = Object.create(Math);
  ctx.Math.random = () => (++randomSeq) / 1000;
  const state = {
    ctx, timers, storage, frames, streams, stopCalls, window, document,
    stopReply: async () => ({ cls: { status: 'OFFLINE', reason: 'offline' }, data: null })
  };
  state.api = {
    call: async () => ({ cls: { status: 'HOLD', reason: 'test boundary' }, data: null }),
    poll: () => () => {},
    classify: () => ({ status: 'HOLD' }),
    streamTurn: (options) => {
      const pending = deferred();
      streams.push({ ...pending, options });
      // Deliberately allow an aborted transport to deliver a late callback:
      // production ownership/identity guards must protect state independently.
      return pending.promise;
    },
    stopTurn: (cid, turnId) => { stopCalls.push({ cid, turnId }); return state.stopReply(cid, turnId); }
  };
  return state;
}

async function source(env, rel, linker) {
  const path = resolve(ROOT, rel);
  const module = new vm.SourceTextModule(await readFile(path, 'utf8'), {
    context: env.ctx, identifier: pathToFileURL(path).href,
    importModuleDynamically: async () => { throw new Error('Vendor DOM renderer intentionally absent'); }
  });
  await module.link(linker || (() => { throw new Error('Unexpected dependency of ' + rel); }));
  await module.evaluate();
  return module;
}

function synthetic(env, id, exports) {
  return new vm.SyntheticModule(Object.keys(exports), function () {
    for (const [name, value] of Object.entries(exports)) this.setExport(name, value);
  }, { context: env.ctx, identifier: 'stub:' + id });
}

function linker(env, overrides = {}) {
  const cache = new Map();
  const stubs = {
    'api.js': env.api,
    'config.js': { PLANNER_BASE: '/planner', url: (value) => value },
    'icons.js': { icon: () => '' },
    'db.js': { esc: escapeHTML, loadScript: async () => {} },
    'engine.js': { registry: async () => ({ cls: { status: 'HOLD' }, data: null }) },
    'nox-consent.js': { NoxConsent: { ask: async () => ({ executed: false }), toastUndo() {} } },
    'marked.esm.js': { marked: { setOptions() {}, parse: (value) => value } },
    'purify.es.mjs': { default: { addHook() {}, sanitize: (value) => value } },
    'worlds.js': { WORLDS: [], getWorld: () => ({}), setWorld() {} },
    'chat-extras.js': {
      enhanceMessage: async () => {}, actionBar: () => new Element(),
      userHtml: String, installChatTools() {}, liveIndicator: () => '', toast() {}
    },
    ...overrides
  };
  return async (specifier) => {
    const name = specifier.split('/').at(-1);
    assert.ok(Object.hasOwn(stubs, name), 'Explicit boundary stub required: ' + specifier);
    if (!cache.has(name)) cache.set(name, synthetic(env, name, stubs[name]));
    return cache.get(name);
  };
}

async function codeHarness(t) {
  const env = environment();
  const real = await source(env, 'src/code/model.js');
  const M = real.namespace, S = M.STARTER();
  S.spec.src = 'manual';
  S.spec.items = [S.spec.items[0]];
  S.files = [
    { name: 'a.js', text: 'function alpha() { return 1; }\n', base: '' },
    { name: 'b.js', text: 'function beta() { return 2; }\n', base: 'accepted beta\n' },
    { name: 'a.test.js', text: "test('EP-001: alpha', () => expect(alpha()).toBe(1));\n", base: '' }
  ];
  S.cur = 'a.js';
  const module = await source(env, 'src/pages/code.js', linker(env, {
    'model.js': { ...M, STARTER: () => S }
  }));
  const root = new Element('main');
  const unmount = await module.namespace.mount(root);
  await flush();
  let stopped = false;
  const destroy = () => { if (!stopped) { stopped = true; unmount(); } };
  t.after(destroy);
  const button = (id) => Object.assign(new Element('wa-button'), { id });
  const click = (id, host = root) => host.dispatchEvent({ type: 'click', target: button(id) });
  const startAgent = () => { click('edAgent'); assert.ok(env.streams.length); return env.streams.at(-1); };
  const finishAgent = async (request, code) => {
    request.options.onDelta(FENCE + 'js\n' + code + FENCE);
    request.resolve({ status: 'done' });
    await flush();
  };
  const startTests = () => {
    click('tRun', root.querySelector('#tests'));
    const frame = env.frames.at(-1);
    assert.ok(frame && !frame.removed, 'Actual runTests handler must mount a live iframe');
    return frame;
  };
  const report = (frame, label, ok = true, errors = []) => {
    // Read the wire token serialized by the real buildHarness; no control logic
    // is extracted or rewritten. Delivery invokes the actual message listener.
    const wire = /run:("(?:[^"\\]|\\.)*")/.exec(frame.srcdoc);
    assert.ok(wire, 'Real iframe harness includes run identity');
    env.window.dispatchEvent({
      type: 'message', source: frame.contentWindow,
      data: { nox: 'code-tests', run: JSON.parse(wire[1]), results: [{ name: label, ok, ms: 1 }], errors }
    });
  };
  return { ...env, S, M, root, destroy, click, startAgent, finishAgent, startTests, report };
}

async function chatHarness() {
  const env = environment();
  const module = await source(env, 'src/components/nox-chat.js', linker(env));
  const chat = new module.namespace.NoxChat();
  chat.cid = 'conversation-A';
  chat.turnId = 'turn-A';
  chat.busy = true;
  chat.ctl = new AbortController();
  chat.threads = [{ id: chat.cid, title: 'Test', ts: 0 }];
  const receipts = () => env.document.events.filter((e) => e.type === 'nox:stop-done');
  return { ...env, env, chat, receipts };
}

test('a harness/load error blocks gates and shipping even when the reported assertion passed', async (t) => {
  const h = await codeHarness(t);
  h.S.checks['EP-001'] = true;
  const frame = h.startTests();
  h.report(frame, 'EP-001: alpha', true, ['SyntaxError in another required file']);
  await flush();
  assert.equal(h.M.gateStatus(h.S.spec.items[0], h.S.run, false).st, 'red');
  assert.match(h.root.querySelector('#ship').innerHTML, /id="shGo"[^>]*disabled/);
});

test('acceptance identifiers match exactly instead of accepting longer identifiers', async (t) => {
  const h = await codeHarness(t), item = h.S.spec.items[0];
  for (const name of ['EP-0010: other task', 'EP-001-extra: other task', 'XEP-001', 'EP-001_2']) {
    assert.equal(h.M.gateStatus(item, { results: [{ name, ok: true }], errors: [] }, false).st, 'notest', name);
  }
  assert.equal(h.M.gateStatus(item, { results: [{ name: 'suite › EP-001: alpha', ok: true }], errors: [] }, false).st, 'green');
  assert.equal(h.M.hasTestId('suite (A.1): example', 'A.1'), true);
  assert.equal(h.M.hasTestId('suite (Ax1): example', 'A.1'), false);
});

test('an incomplete local test receipt cannot report a green gate', async (t) => {
  const h = await codeHarness(t), item = h.S.spec.items[0];
  assert.equal(h.M.gateStatus(item, { results: [{ name: 'EP-001: alpha', ok: true }] }, false).st, 'red');
});

test('whole-file editing refuses an unseen tail before contacting the model', async (t) => {
  const h = await codeHarness(t), file = h.S.files[0];
  file.text = '// ' + 'x'.repeat(8100) + '\nexport const REQUIRED_TAIL = 7;\n';
  const original = file.text;
  h.click('edAgent');
  await flush();
  assert.equal(h.streams.length, 0, 'No incomplete source is sent for whole-file replacement');
  assert.equal(file.text, original);
  assert.match(h.root.querySelector('#edNote').textContent, /Неполное чтение/);
});

test('critic refuses partial files and partial bundles; complete input retains the tail', async (t) => {
  const h = await codeHarness(t);
  const input = { spec: h.S.spec, files: [{ name: 'a.js', text: 'x'.repeat(5100) + '\nREQUIRED_TAIL' }], tokens: [], useTokens: false };
  assert.throws(() => h.M.criticPrompt(input), (e) => e.code === 'NOX_CONTEXT_INCOMPLETE');
  input.files = ['a.js', 'b.js', 'c.js'].map((name) => ({ name, text: 'x'.repeat(4900) }));
  assert.throws(() => h.M.criticPrompt(input), (e) => e.code === 'NOX_CONTEXT_INCOMPLETE');
  input.files = [{ name: 'a.js', text: 'const head = 1;\nconst REQUIRED_TAIL = 7;' }];
  assert.ok(h.M.criticPrompt(input).includes(input.files[0].text));
});

test('agent reply remains bound to A when the user switches to B; empty base is preserved', async (t) => {
  const h = await codeHarness(t), a = h.S.files[0], b = h.S.files[1];
  const beforeB = { ...b }, request = h.startAgent();
  const tab = new Element('button'); tab.dataset.file = b.name;
  h.root.querySelector('#edBarC').dispatchEvent({ type: 'click', target: tab });
  assert.equal(h.S.cur, 'b.js');
  await h.finishAgent(request, 'function alpha() { return 10; }\n');
  assert.equal(a.text, 'function alpha() { return 10; }\n');
  assert.equal(a.base, '', 'An accepted empty base must not be replaced by current text');
  assert.equal(b.text, beforeB.text);
  assert.equal(b.base, beforeB.base);
  assert.equal(h.S.cur, 'b.js', 'A reply must not steal the active file');
  const saved = JSON.parse(h.storage.get('nox.code.v1'));
  assert.equal(saved.files[0].text, a.text, 'Off-screen update must be persisted');
});

test('agent conflict: edited text, changed base and same-name replacement preserve owner changes', async (t) => {
  for (const conflict of ['text', 'base', 'replacement']) {
    const h = await codeHarness(t), target = h.S.files[0], request = h.startAgent();
    if (conflict === 'replacement') h.S.files[0] = { ...target, text: 'replacement owner text\n' };
    else target[conflict] = 'owner changed ' + conflict + '\n';
    const before = h.S.files.map((file) => ({ ...file }));
    await h.finishAgent(request, '<img src=x onerror=alert(1)>\n');
    assert.equal(JSON.stringify(h.S.files), JSON.stringify(before), conflict + ' must not be overwritten');
    const note = h.root.querySelector('#edNote').innerHTML;
    assert.ok(note.includes('Правка не применена'), 'Conflict is explained');
    assert.ok(note.includes('&lt;img'), 'Candidate remains reviewable as escaped text');
    assert.ok(!note.includes('<img'), 'Candidate cannot create markup');
  }
});

test('superseded agent success and error cannot replace the latest reply or note', async (t) => {
  const h = await codeHarness(t), old = h.startAgent(), latest = h.startAgent();
  assert.equal(old.options.signal.aborted, true);
  await h.finishAgent(latest, 'function alpha() { return 20; }\n');
  const text = h.S.files[0].text, note = h.root.querySelector('#edNote').textContent;
  await h.finishAgent(old, 'function alpha() { return 999; }\n');
  assert.equal(h.S.files[0].text, text);
  assert.equal(h.root.querySelector('#edNote').textContent, note);
  const oldError = h.startAgent(), next = h.startAgent();
  await h.finishAgent(next, 'function alpha() { return 30; }\n');
  const note2 = h.root.querySelector('#edNote').textContent;
  oldError.reject(new Error('late obsolete network failure'));
  await flush();
  assert.equal(h.S.files[0].text, 'function alpha() { return 30; }\n');
  assert.equal(h.root.querySelector('#edNote').textContent, note2);
});

test('unmount fences late agent replies without changing files or persisted state', async (t) => {
  const h = await codeHarness(t), request = h.startAgent();
  h.destroy();
  const files = JSON.stringify(h.S.files), saved = h.storage.get('nox.code.v1');
  const note = h.root.querySelector('#edNote').textContent;
  await h.finishAgent(request, 'function alpha() { return 999; }\n');
  assert.equal(request.options.signal.aborted, true);
  assert.equal(JSON.stringify(h.S.files), files);
  assert.equal(h.storage.get('nox.code.v1'), saved);
  assert.equal(h.root.querySelector('#edNote').textContent, note);
});

test('tests certify the immutable submitted snapshot, not edited current files', async (t) => {
  const h = await codeHarness(t), expected = h.M.filesHash(h.S.files);
  const frame = h.startTests();
  h.S.files[0].text = 'function alpha() { return 777; }\n';
  assert.ok(frame.srcdoc.includes('return 1;'));
  assert.ok(!frame.srcdoc.includes('return 777;'));
  h.report(frame, 'EP-001: submitted snapshot');
  assert.equal(h.S.run.hash, expected);
  assert.notEqual(h.S.run.hash, h.M.filesHash(h.S.files));
  assert.equal(h.M.gateStatus(h.S.spec.items[0], h.S.run, true).st, 'stale');
  assert.ok(h.root.querySelector('#tests').innerHTML.includes('прогон устарел'));
  assert.ok(h.root.querySelector('#ship').innerHTML.includes('Выкатка заблокирована'));
  assert.equal(frame.removed, true);
  assert.equal(h.window.count('message'), 0);
});

test('new test runs and unmount clean up old frames, listeners and deadlines', async (t) => {
  const h = await codeHarness(t), first = h.startTests();
  const oldListener = [...h.window.listeners.get('message')][0];
  const oldDeadline = [...h.timers.values()].find((x) => x.ms === 8000).fn;
  const second = h.startTests();
  assert.equal(first.removed, true, 'Superseded iframe must be removed immediately');
  assert.equal(h.window.count('message'), 1);
  oldDeadline();
  h.report(first, 'EP-001: obsolete');
  assert.equal(h.S.run, null, 'Old timeout/result cannot settle the new run');
  assert.equal([...h.timers.values()].filter((x) => x.ms === 8000).length, 1);
  h.report(second, 'EP-001: latest');
  const accepted = JSON.stringify(h.S.run);
  const oldRun = JSON.parse(/run:("(?:[^"\\]|\\.)*")/.exec(first.srcdoc)[1]);
  oldListener({ source: first.contentWindow, data: { nox: 'code-tests', run: oldRun, results: [], errors: ['late'] } });
  assert.equal(JSON.stringify(h.S.run), accepted, 'Captured stale callback is fenced too');
  assert.equal(h.window.count('message'), 0);
  assert.equal([...h.timers.values()].filter((x) => x.ms === 8000).length, 0);
  const third = h.startTests(), pendingListener = [...h.window.listeners.get('message')][0];
  const thirdRun = JSON.parse(/run:("(?:[^"\\]|\\.)*")/.exec(third.srcdoc)[1]);
  h.destroy();
  assert.equal(third.removed, true);
  assert.equal(h.window.count('message'), 0);
  pendingListener({ source: third.contentWindow, data: { nox: 'code-tests', run: thirdRun, results: [], errors: ['after unmount'] } });
  assert.equal(JSON.stringify(h.S.run), accepted);
});

test('STOP accepts only an explicit matching terminal receipt, including positive controls', async () => {
  const cases = [
    ['offline', 'OFFLINE', null, false],
    ['HTTP 503', 'HOLD', { reason: 'unavailable' }, false],
    ['timeout', 'OFFLINE', { reason: 'timeout' }, false],
    ['empty HTTP 200', 'LIVE', {}, false],
    ['accepted is not stopped', 'LIVE', { ok: true, status: 'accepted' }, false],
    ['negative acknowledgement', 'LIVE', { ok: false, stopped: true }, false],
    ['different turn', 'LIVE', { stopped: true, turn_id: 'other' }, false],
    ['different conversation', 'LIVE', { status: 'stopped', conversation_id: 'other' }, false],
    ['matching stopped flag', 'LIVE', { ok: true, stopped: true, turn_id: 'turn-A', conversation_id: 'conversation-A' }, true],
    ['matching stopped status', 'LIVE', { status: 'stopped', turn_id: 'turn-A' }, true]
  ];
  for (const [name, status, data, expected] of cases) {
    const h = await chatHarness(), controller = h.chat.ctl;
    h.env.stopReply = async () => ({ cls: { status }, data });
    await h.chat.stop();
    assert.equal(controller.signal.aborted, true, name + ': local transport stops');
    assert.equal(h.receipts().length, 1, name);
    assert.equal(h.receipts()[0].detail.ok, expected, name);
    if (!expected) assert.ok(h.receipts()[0].detail.reason, name + ': uncertainty remains visible');
    assert.equal(h.stopCalls[0].cid, 'conversation-A');
    assert.equal(h.stopCalls[0].turnId, 'turn-A');
  }
});

test('late STOP receipt for the previous target cannot acknowledge the new turn', async () => {
  const h = await chatHarness(), reply = deferred();
  h.env.stopReply = () => reply.promise;
  const pending = h.chat.stop();
  h.chat.cid = 'conversation-B'; h.chat.turnId = 'turn-B'; h.chat.ctl = new AbortController();
  reply.resolve({ cls: { status: 'LIVE' }, data: { stopped: true, conversation_id: 'conversation-A', turn_id: 'turn-A' } });
  await pending;
  assert.equal(h.receipts().length, 0);
  assert.equal(h.chat.ctl.signal.aborted, false);
  assert.equal(h.chat.busy, true);
});

test('send resets the previous turn ID before metadata; early STOP uses no stale turn', async () => {
  const h = await chatHarness();
  h.chat.busy = false;
  h.chat.querySelector('#inp').value = 'new request';
  const send = h.chat.send();
  assert.equal(h.streams.length, 1);
  assert.equal(h.chat.turnId, '', 'Previous turn must not leak into a new request');
  await h.chat.stop();
  assert.equal(h.stopCalls[0].turnId, '');
  const abort = new Error('local reader aborted'); abort.name = 'AbortError';
  h.streams[0].reject(abort);
  await send;
  assert.equal(h.chat.busy, false);
});

test('real send AbortError preserves partial text without claiming server termination', async () => {
  const h = await chatHarness();
  h.chat.busy = false;
  h.chat.querySelector('#inp').value = 'request with a partial response';
  const send = h.chat.send(), request = h.streams[0];
  request.options.onMeta({ turn_id: 'new-turn' });
  request.options.onDelta('partial answer');
  const stopping = h.chat.stop();
  const abort = new Error('stream interrupted'); abort.name = 'AbortError';
  request.reject(abort);
  await send; await stopping;
  const answer = h.chat.msgs.at(-1);
  assert.equal(answer.content, 'partial answer');
  assert.notEqual(answer.via, 'ОСТАНОВЛЕНО');
  assert.ok(answer.via.includes('ПРЕРВАНО'));
  assert.ok(answer.state.reason.includes('подтверждения сервера'));
  assert.equal(h.receipts().at(-1).detail.ok, false);
  assert.equal(h.chat.busy, false);
});
