import assert from 'node:assert/strict';
import { transcribe, synthesize, bargeIn } from '../../../src/voice/net.js';
import { loadVadBundle, _resetVadLoaderForTests } from '../../../src/voice/vad.js';
import { createMic } from '../../../src/voice/mic.js';

const resp = (status, body, type = 'application/json') => new Response(body, { status, headers: { 'Content-Type': type } });
let next; const calls = [];
globalThis.fetch = async (u, opts) => { calls.push([u, opts?.method, opts?.headers?.['Content-Type']]); const r = next(u); if (r instanceof Error) throw r; return r; };
const wav = new ArrayBuffer(44);

// STT
next = () => resp(200, JSON.stringify({ text: ' привет ' }));
let r = await transcribe(wav); assert.equal(r.status, 'LIVE'); assert.equal(r.text, 'привет');
assert.equal(calls.at(-1)[0], '/stt/transcribe'); assert.equal(calls.at(-1)[2], 'audio/wav');
next = () => resp(404, 'Not Found', 'text/plain'); r = await transcribe(wav); assert.equal(r.status, 'HOLD');
next = () => resp(503, JSON.stringify({ reason: 'источник отключён' })); r = await transcribe(wav); assert.equal(r.status, 'HOLD'); assert.equal(r.reason, 'источник отключён');
next = () => new Error('boom'); r = await transcribe(wav); assert.equal(r.status, 'OFFLINE');
next = () => resp(200, JSON.stringify({ ok: true })); r = await transcribe(wav); assert.equal(r.status, 'FAIL');
next = () => resp(200, JSON.stringify({ text: '   ' })); r = await transcribe(wav); assert.equal(r.status, 'NA');
next = () => resp(200, '<html>hosting</html>', 'text/html'); r = await transcribe(wav); assert.equal(r.status, 'OFFLINE');

// TTS
next = () => resp(200, new Uint8Array([1, 2, 3]), 'audio/wav'); r = await synthesize('тест'); assert.equal(r.status, 'LIVE'); assert.ok(r.blob.size === 3);
assert.equal(calls.at(-1)[0], '/tts/session');
next = () => resp(405, 'no'); r = await synthesize('x'); assert.equal(r.status, 'HOLD');
next = () => resp(200, 'data: 1\n\n', 'text/event-stream'); r = await synthesize('x'); assert.equal(r.status, 'HOLD'); assert.match(r.reason, /SSE/);
next = () => resp(200, '', 'audio/wav'); r = await synthesize('x'); assert.notEqual(r.status, 'LIVE');

// barge
next = () => resp(404, 'no'); r = await bargeIn({ conversation_id: 'c1', turn_id: 't1' }); assert.equal(r.status, 'HOLD');
next = () => resp(200, JSON.stringify({ status: 'LIVE', ok: true })); r = await bargeIn({ conversation_id: 'c1' }); assert.notEqual(r.status, 'HOLD');

// VAD version check through loader (fake fetch + fake window)
_resetVadLoaderForTests();
const fakeWin = { }; 
const fakeDoc = { head: { appendChild() {} }, createElement: () => ({}) };
next = () => resp(200, JSON.stringify({ version: '0.0.22' }));
await assert.rejects(loadVadBundle({ fetchFn: globalThis.fetch, win: fakeWin, doc: fakeDoc }), /0\.0\.22.*0\.0\.31/);
_resetVadLoaderForTests();
next = () => resp(200, JSON.stringify({ version: '0.0.31' }));
fakeWin.ort = {}; fakeWin.vad = { MicVAD: class {} };
const ok = await loadVadBundle({ fetchFn: globalThis.fetch, win: fakeWin, doc: fakeDoc });
assert.equal(ok.version, '0.0.31');

// mic: acquire reuse, release, error names
const tracks = () => { const t = { readyState: 'live', stopped: false, stop() { this.stopped = true; this.readyState = 'ended'; }, addEventListener() {} }; return t; };
let gumCalls = 0; let lastTracks;
const navigator = { mediaDevices: { getUserMedia: async () => { gumCalls++; lastTracks = [tracks()]; return { active: true, getAudioTracks: () => lastTracks, getTracks: () => lastTracks }; } } };
class FakeCtx { constructor() { this.state = 'running'; this.sampleRate = 48000; this.destination = {}; } createMediaStreamSource() { return { connect() {}, disconnect() {} }; } createAnalyser() { return { fftSize: 1024, connect() {}, disconnect() {}, getFloatTimeDomainData(b) { b.fill(0); } }; } createGain() { return { gain: { value: 1 }, connect() {}, disconnect() {} }; } resume() { return Promise.resolve(); } close() { return Promise.resolve(); } }
const mic = createMic({ navigator, AudioContextCtor: FakeCtx, isSecureContext: true });
mic.prime();
const s1 = await mic.acquire(); const s2 = await mic.acquire();
assert.equal(gumCalls, 1); assert.equal(s1, s2); assert.equal(mic.active, true);
mic.release(); assert.equal(lastTracks[0].stopped, true); assert.equal(mic.active, false);
const denied = createMic({ navigator: { mediaDevices: { getUserMedia: async () => { const e = new Error('x'); e.name = 'NotAllowedError'; throw e; } } }, AudioContextCtor: FakeCtx, isSecureContext: true });
await assert.rejects(denied.acquire(), (e) => e.name === 'NotAllowedError');
const insecure = createMic({ navigator, AudioContextCtor: FakeCtx, isSecureContext: false });
await assert.rejects(insecure.acquire(), (e) => e.name === 'SecurityError');
console.log('SMOKE OK: net(STT/TTS/barge) + VAD version gate + mic acquire/release/errors');
console.log('calls:', calls.length);
