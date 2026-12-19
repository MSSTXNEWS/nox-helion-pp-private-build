/* NOX · Граф-нод (ComfyUI-класс): готовый движок litegraph (vendor/litegraph) + таблица узлов ComfyUI.
   Граф сериализуется в формат ComfyUI API-prompt и уходит на K1 по контракту docs/FLOW_CONTRACT.md (POST /v7/graphics/flow → sd.cpp/ComfyUI).
   Нет эндпоинта/ошибка → честный HOLD с причиной; «успех» без ответа сервера не показывается. Локально: сохранение схемы в localStorage, экспорт JSON. */
import { loadScript, esc } from '../lib/db.js';
import { call } from '../api.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/studio-layers.css');
const KEY = 'nox.flow.graph';
/* type → { in: [[name, type]], out: [[name, type]], w: [[name, kind, default]] } — совпадает с ComfyUI class_type и именами входов */
export const NODES = {
  CheckpointLoaderSimple: { out: [['MODEL', 'MODEL'], ['CLIP', 'CLIP'], ['VAE', 'VAE']], w: [['ckpt_name', 'text', '']] },
  LoraLoader: { in: [['model', 'MODEL'], ['clip', 'CLIP']], out: [['MODEL', 'MODEL'], ['CLIP', 'CLIP']], w: [['lora_name', 'text', ''], ['strength_model', 'number', 1], ['strength_clip', 'number', 1]] },
  CLIPTextEncode: { in: [['clip', 'CLIP']], out: [['CONDITIONING', 'CONDITIONING']], w: [['text', 'text', '']] },
  ControlNetLoader: { out: [['CONTROL_NET', 'CONTROL_NET']], w: [['control_net_name', 'text', '']] },
  LoadImage: { out: [['IMAGE', 'IMAGE']], w: [['image', 'text', '']] },
  ControlNetApply: { in: [['conditioning', 'CONDITIONING'], ['control_net', 'CONTROL_NET'], ['image', 'IMAGE']], out: [['CONDITIONING', 'CONDITIONING']], w: [['strength', 'number', 1]] },
  EmptyLatentImage: { out: [['LATENT', 'LATENT']], w: [['width', 'number', 1024], ['height', 'number', 1024], ['batch_size', 'number', 1]] },
  KSampler: { in: [['model', 'MODEL'], ['positive', 'CONDITIONING'], ['negative', 'CONDITIONING'], ['latent_image', 'LATENT']], out: [['LATENT', 'LATENT']], w: [['seed', 'number', 0], ['steps', 'number', 20], ['cfg', 'number', 7], ['sampler_name', 'text', 'euler'], ['scheduler', 'text', 'normal'], ['denoise', 'number', 1]] },
  VAEDecode: { in: [['samples', 'LATENT'], ['vae', 'VAE']], out: [['IMAGE', 'IMAGE']], w: [] },
  SaveImage: { in: [['images', 'IMAGE']], out: [], w: [['filename_prefix', 'text', 'nox']] }
};
/* Граф litegraph → ComfyUI API-prompt: { "<id>": { class_type, inputs: { widget: value, link: [srcId, srcSlot] } } } */
export function toApiPrompt(graph) {
  const out = {};
  for (const n of graph._nodes) {
    const def = NODES[n.comfyType]; if (!def) continue;
    const inputs = {};
    (def.w || []).forEach(([name], i) => { inputs[name] = n.widgets[i].value; });
    (def.in || []).forEach(([name], i) => {
      const lid = n.inputs?.[i]?.link; const l = lid != null ? graph.links[lid] : null;
      if (l) inputs[name] = [String(l.origin_id), l.origin_slot];
    });
    out[String(n.id)] = { class_type: n.comfyType, inputs };
  }
  return out;
}
/* Проверка полноты: у каждого входа должна быть связь; иначе запуск не предлагается. */
export function validate(graph) {
  const bad = [];
  for (const n of graph._nodes) { const def = NODES[n.comfyType]; (def?.in || []).forEach(([name], i) => { if (n.inputs?.[i]?.link == null) bad.push(`${n.title}: вход «${name}» не подключён`); }); }
  if (!graph._nodes.some((n) => n.comfyType === 'SaveImage')) bad.push('нет узла SaveImage');
  return bad;
}
function register(LG) {
  for (const [t, d] of Object.entries(NODES)) {
    if (LG.registered_node_types?.['nox-flow/' + t]) continue;
    function N() { (d.in || []).forEach(([n, ty]) => this.addInput(n, ty)); (d.out || []).forEach(([n, ty]) => this.addOutput(n, ty)); (d.w || []).forEach(([n, k, v]) => this.addWidget(k, n, v, () => {})); this.size = [260, 40 + 24 * Math.max((d.in || []).length, (d.out || []).length, (d.w || []).length)]; this.serialize_widgets = true; }
    N.title = t; N.prototype.comfyType = t; LG.registerNodeType('nox-flow/' + t, N);
  }
}
function template(LG, g) {
  const mk = (t, x, y) => { const n = LG.createNode('nox-flow/' + t); n.pos = [x, y]; g.add(n); return n; };
  const ck = mk('CheckpointLoaderSimple', 20, 40), p = mk('CLIPTextEncode', 330, 20), ng = mk('CLIPTextEncode', 330, 150), lt = mk('EmptyLatentImage', 330, 290);
  const ks = mk('KSampler', 640, 60), vd = mk('VAEDecode', 940, 60), sv = mk('SaveImage', 1180, 60);
  ck.connect(0, ks, 0); ck.connect(1, p, 0); ck.connect(1, ng, 0); p.connect(0, ks, 1); ng.connect(0, ks, 2); lt.connect(0, ks, 3); ks.connect(0, vd, 0); ck.connect(2, vd, 1); vd.connect(0, sv, 0);
}
export async function mount(el) {
  el.innerHTML = `<div class="page ly"><div class="page-h"><h1>Граф-нод</h1><nox-state status="HOLD" reason="исполнитель ComfyUI/sd.cpp на K1: эндпоинт POST /v7/graphics/flow (docs/FLOW_CONTRACT.md)" source="/v7/graphics/flow" compact></nox-state></div>
  <div class="ly-bar"><label class="ly-f">Добавить узел <select id="fxAdd">${Object.keys(NODES).map((t) => `<option>${esc(t)}</option>`).join('')}</select></label>
   <button type="button" class="ly-t" id="fxAddB">+ Узел</button><button type="button" class="ly-t" id="fxSave">Сохранить</button><button type="button" class="ly-t" id="fxExp">Экспорт API-prompt</button><button type="button" class="ly-t" id="fxRun">Запустить на K1</button></div>
  <div id="fxMsg" class="dim" role="status" aria-live="polite">Статус: не запускалось</div>
  <div class="ly-stage fx-stage"><canvas id="fxCv" width="1200" height="640" aria-label="Холст графа (litegraph). Текстовое зеркало — ниже." tabindex="0"></canvas></div>
  <details class="panel"><summary>Узлы и связи (текстовое зеркало)</summary><pre id="fxTxt" class="mono"></pre></details></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  await loadScript('./vendor/litegraph/litegraph.core.min.js');
  const LG = window.LiteGraph; register(LG);
  const graph = new LG.LGraph(); const gc = new LG.LGraphCanvas($('#fxCv'), graph);
  /* мобильные жесты (src/mobile-studios.js): pinch → масштаб, подгонка холста под ширину экрана */
  $('#fxCv').addEventListener('nox:graph-zoom', (e) => { const c = $('#fxCv'); gc.ds.changeScale(Math.min(4, Math.max(.2, gc.ds.scale * e.detail.factor)), [c.width / 2, c.height / 2]); gc.setDirty(true, true); });
  $('#fxCv').addEventListener('nox:graph-resize', (e) => { gc.resize(e.detail.w, e.detail.h); gc.setDirty(true, true); });
  const saved = (() => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } })();
  if (saved) graph.configure(saved); else template(LG, graph);
  graph.start();
  const mirror = () => { $('#fxTxt').textContent = graph._nodes.map((n) => `#${n.id} ${n.title}: ` + (NODES[n.comfyType]?.w || []).map(([k], i) => `${k}=${n.widgets[i].value}`).join(', ')).join('\n') || 'узлов нет'; };
  const msg = (t) => { $('#fxMsg').textContent = t; };
  mirror(); const iv = setInterval(mirror, 1500);
  on($('#fxAddB'), 'click', () => { const n = LG.createNode('nox-flow/' + $('#fxAdd').value); n.pos = [40 + (20 * graph._nodes.length) % 200, 40]; graph.add(n); mirror(); });
  on($('#fxSave'), 'click', () => { try { localStorage.setItem(KEY, JSON.stringify(graph.serialize())); msg('Схема сохранена в этом браузере'); } catch { msg('Не удалось сохранить (хранилище недоступно)'); } });
  on($('#fxExp'), 'click', () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(toApiPrompt(graph), null, 2)], { type: 'application/json' })); a.download = 'nox-comfy-prompt.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); });
  on($('#fxRun'), 'click', async () => {
    const bad = validate(graph); if (bad.length) { msg('Запуск невозможен: ' + bad.join('; ')); return; }
    msg('Отправка…'); const r = await call('/v7/graphics/flow', { method: 'POST', body: { prompt: toApiPrompt(graph) }, timeout: 15000 });
    if (r.cls.status === 'LIVE' && r.data && r.data.prompt_id) msg('Принято исполнителем K1: prompt_id ' + r.data.prompt_id);
    else msg('HOLD: исполнитель недоступен — ' + (r.cls.reason || r.cls.status) + '. Граф не выполнен.');
  });
  return () => { ac.abort(); clearInterval(iv); graph.stop(); };
}
