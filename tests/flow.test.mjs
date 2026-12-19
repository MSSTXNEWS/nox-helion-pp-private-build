import fs from 'fs'; import vm from 'vm';
globalThis.window = globalThis; globalThis.document = { createElement: () => ({ getContext: () => null, style: {} }), addEventListener() {}, getElementById: () => null, body: {}, head: { append() {} }, querySelector: () => null };
Object.defineProperty(globalThis,"navigator",{value:{userAgent:"node"},configurable:true}); globalThis.localStorage = { getItem: () => null, setItem() {} };
globalThis.requestAnimationFrame = () => 0; globalThis.location = { href: 'http://x/' };
(0, eval)(fs.readFileSync(new URL('../vendor/litegraph/litegraph.core.min.js', import.meta.url), 'utf8'));
const LG = globalThis.LiteGraph; console.log('LG', !!LG);
import test from 'node:test'; import assert from 'node:assert/strict';
const { NODES, toApiPrompt, validate } = await import('../src/pages/flow.js');
test('flow: граф → ComfyUI API-prompt, validate', () => {
  for (const [t, d] of Object.entries(NODES)) {
    function N() { (d.in || []).forEach(([n, ty]) => this.addInput(n, ty)); (d.out || []).forEach(([n, ty]) => this.addOutput(n, ty)); (d.w || []).forEach(([n, k, v]) => this.addWidget(k, n, v, () => {})); }
    N.title = t; N.prototype.comfyType = t; LG.registerNodeType('nox-flow/' + t, N);
  }
  const g = new LG.LGraph(); const mk = (t) => { const n = LG.createNode('nox-flow/' + t); g.add(n); return n; };
  const ck = mk('CheckpointLoaderSimple'), p = mk('CLIPTextEncode'), ng = mk('CLIPTextEncode'), lt = mk('EmptyLatentImage'), ks = mk('KSampler'), vd = mk('VAEDecode'), sv = mk('SaveImage');
  assert.ok(validate(g).length > 0);
  ck.connect(0, ks, 0); ck.connect(1, p, 0); ck.connect(1, ng, 0); p.connect(0, ks, 1); ng.connect(0, ks, 2); lt.connect(0, ks, 3); ks.connect(0, vd, 0); ck.connect(2, vd, 1); vd.connect(0, sv, 0);
  assert.deepEqual(validate(g), []); const k = toApiPrompt(g)[String(ks.id)]; assert.equal(k.class_type, 'KSampler'); assert.deepEqual(k.inputs.model, [String(ck.id), 0]); assert.equal(k.inputs.steps, 20);
});
