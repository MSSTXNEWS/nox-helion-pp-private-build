import assert from 'node:assert/strict';
import { createVoice } from '../../../src/voice/index.js';
import { createMic } from '../../../src/voice/mic.js';
import { _resetVadLoaderForTests } from '../../../src/voice/vad.js';
class El { constructor(){ this.listeners={}; this.attrs={}; this.dataset={}; this.style={}; this.classList={add(){},remove(){}}; this.textContent=''; }
  addEventListener(t,f){(this.listeners[t]||=[]).push(f);} removeEventListener(){} fire(t,e={}){(this.listeners[t]||[]).forEach(f=>f({preventDefault(){},pointerId:1,button:0,clientX:0,...e}));} setAttribute(k,v){this.attrs[k]=String(v);} setPointerCapture(){} }
const sels={}; const root={ innerHTML:'', querySelector:(s)=>(sels[s]||=new El()) };
const doc={hidden:false,addEventListener(){},removeEventListener(){}}; const win={addEventListener(){},removeEventListener(){}};
globalThis.fetch = async (u) => new Response('Not Found', { status: 404 });   // package.json отсутствует → VAD недоступен
const navigator = { mediaDevices: { getUserMedia: async () => ({ getAudioTracks: () => [], getTracks: () => [] }) } };
const mic = createMic({ navigator, AudioContextCtor: class { constructor(){ this.state='running'; this.sampleRate=16000; this.destination={}; } createGain(){return {gain:{},connect(){},disconnect(){}};} resume(){return Promise.resolve();} close(){return Promise.resolve();} }, isSecureContext: true });
_resetVadLoaderForTests();
const v = createVoice({ root, mic, doc, win, nav: navigator });
await v.setHandsFree(true);
const st = v.getState();
assert.equal(st.handsFree, false); assert.equal(st.phase, 'error'); assert.equal(st.error, 'vad');
assert.match(sels['[data-voice-status]'].textContent, /Свободная речь недоступна/);
assert.ok(sels['[data-voice-ptt]'], 'PTT-кнопка есть');
console.log('HF OK: без VAD — ошибка свободной речи, PTT-кнопка остаётся');
