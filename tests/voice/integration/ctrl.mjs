import assert from 'node:assert/strict';
import { createVoice } from '../../../src/voice/index.js';
import { createMic } from '../../../src/voice/mic.js';

// --- фейковый DOM (только то, что трогает indicator/ptt) ---
class El {
  constructor(tag = 'div') { this.tag = tag; this.listeners = {}; this.attrs = {}; this.dataset = {}; this.style = {}; this.classList = { set: new Set(), add(c) { this.set.add(c); }, remove(c) { this.set.delete(c); } }; this.textContent = ''; this.disabled = false; }
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  removeEventListener(t, f) { this.listeners[t] = (this.listeners[t] || []).filter((x) => x !== f); }
  fire(t, e = {}) { (this.listeners[t] || []).forEach((f) => f({ preventDefault() {}, pointerId: 1, button: 0, clientX: 0, ...e })); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  setPointerCapture() {}
}
const sels = {};
const root = new El('root');
Object.defineProperty(root, 'innerHTML', { set(v) { this._h = v; for (const k of ['[data-voice-ptt]', '[data-voice-toggle]', '[data-voice-stop]', '[data-voice-bar]', '[data-voice-status]', '.nx-voice__ptt-label']) sels[k] = sels[k] || new El(); }, get() { return this._h; } });
root.querySelector = (s) => sels[s] || null;
const doc = { hidden: false, listeners: {}, addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }, removeEventListener() {} };
const win = { addEventListener() {}, removeEventListener() {} };

// --- фейковый аудио-стек ---
let nodes = [];
class FakeCtx { constructor() { this.state = 'running'; this.sampleRate = 16000; this.destination = {}; this.audioWorklet = { addModule: async () => {} }; } createMediaStreamSource() { return { connect() {}, disconnect() {} }; } createAnalyser() { return { fftSize: 1024, connect() {}, disconnect() {}, getFloatTimeDomainData(b) { b.fill(0.1); } }; } createGain() { return { gain: { value: 1 }, connect() {}, disconnect() {} }; } resume() { return Promise.resolve(); } close() { return Promise.resolve(); } }
globalThis.AudioWorkletNode = class { constructor() { this.port = {}; nodes.push(this); } connect() {} disconnect() {} };
globalThis.Blob = globalThis.Blob;
const tracks = []; let gum = 0;
const navigator = { vibrate: undefined, mediaDevices: { getUserMedia: async () => { gum++; const t = { readyState: 'live', stop() { this.readyState = 'ended'; }, addEventListener() {} }; tracks.push(t); return { getAudioTracks: () => [t], getTracks: () => [t] }; } } };
const mic = createMic({ navigator, AudioContextCtor: FakeCtx, isSecureContext: true, window: win });

// --- сеть: STT отвечает текстом ---
let sttBody = null;
globalThis.fetch = async (u, o) => { sttBody = o?.body; return new Response(JSON.stringify({ text: 'Привет, NOX' }), { status: 200, headers: { 'Content-Type': 'application/json' } }); };

const transcripts = [];
const v = createVoice({ root, mic, doc, win, nav: navigator, onTranscript: (t) => transcripts.push(t), getCid: () => 'c1', getTurnId: () => null });
const ptt = sels['[data-voice-ptt]'];

// PTT: нажатие → запись → 1 c звука → отпускание
ptt.fire('pointerdown');
await new Promise((r) => setTimeout(r, 20));
assert.equal(v.getState().phase, 'listening');
assert.equal(gum, 1);
const node = nodes[0];
node.port.onmessage({ data: new Float32Array(16000).fill(0.2) });   // 1 с, 16 кГц
ptt.fire('pointerup');
await new Promise((r) => setTimeout(r, 50));
assert.equal(transcripts.length, 1); assert.equal(transcripts[0], 'Привет, NOX');
assert.equal(v.getState().phase, 'idle');
assert.equal(tracks[0].readyState, 'ended', 'микрофон освобождён после реплики');
assert.ok(sttBody instanceof ArrayBuffer && sttBody.byteLength === 44 + 16000 * 2, 'WAV 16 кГц моно уходит на STT');

// свайп-отмена: без отправки
let before = transcripts.length;
ptt.fire('pointerdown', { clientX: 200 });
await new Promise((r) => setTimeout(r, 20));
nodes.at(-1).port.onmessage({ data: new Float32Array(8000).fill(0.2) });
ptt.fire('pointermove', { clientX: 100 });   // dx = -100 → отмена
ptt.fire('pointerup', { clientX: 100 });
await new Promise((r) => setTimeout(r, 30));
assert.equal(transcripts.length, before, 'свайп-отмена не отправляет речь');
assert.equal(v.getState().phase, 'idle');

// STOP во время записи
ptt.fire('pointerdown', { clientX: 0 });
await new Promise((r) => setTimeout(r, 20));
sels['[data-voice-stop]'].fire('click');
await new Promise((r) => setTimeout(r, 20));
assert.equal(v.getState().phase, 'idle');
assert.equal(tracks.at(-1).readyState, 'ended');

// отказ в доступе → ERROR с текстом
const denyNav = { mediaDevices: { getUserMedia: async () => { const e = new Error('denied'); e.name = 'NotAllowedError'; throw e; } } };
const deniedMic = createMic({ navigator: denyNav, AudioContextCtor: FakeCtx, isSecureContext: true });
const v2root = root;
const v2 = createVoice({ root: v2root, mic: deniedMic, doc, win, nav: denyNav });
const ptt2 = sels["[data-voice-ptt]"];
ptt2.fire('pointerdown'); await new Promise((r) => setTimeout(r, 20));
assert.equal(v2.getState().phase, 'error'); assert.equal(v2.getState().error, 'denied');
assert.match(sels['[data-voice-status]'].textContent, /запрещён/);
console.log('CTRL OK: PTT-цикл, свайп-отмена, STOP, отказ в доступе');
