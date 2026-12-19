/* NOX · Конструктор вселенной (T4): граф-редактор на готовом litegraph.js 0.7.18 (MIT, vendor/litegraph, core-сборка БЕЗ встроенных узлов:
   в полной сборке есть узел «script» с eval — не берём) + 3d-force-graph 1.80 (MIT, vendor/forcegraph3d, three внутри бандла) для V2-обзора.
   V1: графы в IndexedDB (Dexie), узлы Вход/Шаг/Условие/Выход/Заметка, автосохранение, экспорт/импорт JSON, текстовое зеркало узлов (клавиатура/скринридер), «в консилиум».
   V2: 3D-вид того же графа (только реальные узлы и связи этого графа), подсветка пути выбранного узла. Ничего не выдумывается: пустой граф = пустой холст.
   HOLD: серверный контракт studio (дроблёного контракта нет → SOURCE_REQUIRED), запуск графа как конвейера не делается — это схема, а не исполнитель. */
import { db, esc, loadScript, uid, toastUndo } from '../lib/db.js';
import { icon } from '../icons.js';
import { cssRgb, onWorld } from '../worlds.js';
import { NoxConsent } from '../components/nox-consent.js';
let cssDone = false;
const ROLES = ['Исполнитель', 'Проверяющий', 'Критик', 'Планировщик'];
function registerNodes(LG) {
  if (LG.__nox) return; LG.__nox = 1;
  const mk = (type, title, cfg) => { function N() { cfg.init.call(this); this.size = cfg.size || [210, 80]; this.serialize_widgets = true; } N.title = title; N.prototype.nodeKind = type; LG.registerNodeType('nox/' + type, N); };
  mk('in', 'Вход', { init() { this.addOutput('данные', 'text'); this.addWidget('text', 'вход', '', (v) => { this.properties.text = v; }); this.properties = { text: '' }; } });
  mk('step', 'Шаг', { size: [230, 112], init() { this.addInput('вход', 'text'); this.addOutput('результат', 'text'); this.properties = { role: ROLES[0], prompt: '' }; this.addWidget('combo', 'роль', ROLES[0], (v) => { this.properties.role = v; }, { values: ROLES }); this.addWidget('text', 'задача', '', (v) => { this.properties.prompt = v; }); } });
  mk('if', 'Условие', { init() { this.addInput('вход', 'text'); this.addOutput('да', 'text'); this.addOutput('нет', 'text'); this.properties = { cond: '' }; this.addWidget('text', 'если', '', (v) => { this.properties.cond = v; }); } });
  mk('out', 'Выход', { init() { this.addInput('итог', 'text'); this.properties = { text: '' }; this.addWidget('text', 'результат', '', (v) => { this.properties.text = v; }); } });
  mk('note', 'Заметка', { size: [200, 70], init() { this.properties = { text: '' }; this.addWidget('text', 'заметка', '', (v) => { this.properties.text = v; }); } });
}
function theme(LG, gc) {
  const cs = getComputedStyle(document.documentElement), pr = document.createElement('i'); document.body.append(pr);
  const col = (css, a = 1) => { pr.style.setProperty('color', css); const [r, g, b] = cssRgb(getComputedStyle(pr).color); return `rgba(${r * 255 | 0},${g * 255 | 0},${b * 255 | 0},${a})`; };
  LG.NODE_DEFAULT_COLOR = col('oklch(.32 .06 var(--h))'.replace('var(--h)', cs.getPropertyValue('--h') || 40)); LG.NODE_DEFAULT_BGCOLOR = col(`oklch(.17 .03 ${cs.getPropertyValue('--h') || 40})`);
  LG.NODE_DEFAULT_BOXCOLOR = col('var(--nox-accent)'); LG.NODE_TITLE_COLOR = col('var(--nox-text)'); LG.NODE_TEXT_COLOR = col('var(--nox-text-dim)'); LG.NODE_SELECTED_TITLE_COLOR = col('var(--nox-accent-2)');
  LG.LINK_COLOR = col('var(--nox-accent)', .8); LG.WIDGET_BGCOLOR = col('oklch(.1 .02 40)'); LG.WIDGET_TEXT_COLOR = col('var(--nox-text)'); LG.WIDGET_OUTLINE_COLOR = col('var(--nox-line-strong)');
  gc.clear_background_color = col('oklch(.1 .02 var(--h))'.replace('var(--h)', cs.getPropertyValue('--h') || 40)); gc.default_link_color = LG.LINK_COLOR; gc.render_shadows = false; pr.remove();
}
export async function mount(el) {
  if (!cssDone) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './vendor/litegraph/litegraph.css'; document.head.append(l); cssDone = true; }
  el.innerHTML = `<div class="page gx"><div class="page-h"><h1>Конструктор вселенной</h1><nox-state status="LIVE" reason="схемы хранятся только в этом браузере (IndexedDB); серверный контракт studio не подключён" source="Dexie · litegraph" compact></nox-state><span id="gxSave" class="dim mono" role="status"></span></div>
   <div class="wow-cols"><aside class="panel wow-list"><div class="wow-bar nx-il-margin-0"><b>Схемы</b><span class="sp"></span><wa-button id="gxNew" size="s" variant="brand"><span slot="start">${icon('plus', 14)}</span>Новая</wa-button></div><div id="gxDocs" class="wow-list"></div>
     <wa-button id="gxImp" size="s" appearance="outlined">Импорт JSON</wa-button><input id="gxFile" type="file" accept=".json,application/json" hidden>
     <p class="hold-note nx-il-font-size-12px nx-il-margin-6px-0-0">Это схема, а не исполнитель: запуск графа как конвейера — HOLD (нет серверного контракта studio).</p></aside>
    <section><div class="wow-bar"><input id="gxTitle" class="wow-in nx-il-flex-1 nx-il-min-width-140px" placeholder="Название схемы" aria-label="Название схемы">
      ${[['in', 'Вход'], ['step', 'Шаг'], ['if', 'Условие'], ['out', 'Выход'], ['note', 'Заметка']].map(([k, n]) => `<wa-button size="s" data-add="${k}" appearance="outlined">+ ${n}</wa-button>`).join('')}
      <wa-button id="gxDel" size="s" appearance="outlined" title="Удалить выбранные узлы">Удалить узел</wa-button><wa-button id="gxFit" size="s" appearance="outlined">Вписать</wa-button>
      <wa-button id="gx3d" size="s" appearance="outlined" aria-pressed="false">3D-вид</wa-button></div>
     <div class="gx-stage" id="gxStage"><canvas id="gxCv" aria-label="Холст графа (litegraph). Список узлов — таблица ниже." tabindex="0"></canvas><div class="gx-3d" id="gx3" hidden></div></div>
     <div class="wow-bar nx-il-margin-top-10px"><wa-button id="gxExp" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>Экспорт JSON</wa-button><wa-button id="gxTask" size="s" appearance="outlined">В консилиум (как задача)</wa-button><wa-button id="gxRm" size="s" variant="danger" appearance="outlined">Удалить схему</wa-button><span id="gxMsg" class="dim mono" role="status"></span></div>
     <details class="panel nx-il-margin-top-10px"><summary>Узлы и связи (текстовое зеркало)</summary><div id="gxTbl"></div></details></section></div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  await loadScript('./vendor/litegraph/litegraph.core.min.js'); const LG = window.LiteGraph; registerNodes(LG);
  const graph = new LG.LGraph(); window.__noxG = graph; const cv = $('#gxCv'), gc = new LG.LGraphCanvas(cv, graph); theme(LG, gc);
  let cur = null, last = '', forge = null; const msg = (t) => ($('#gxMsg').textContent = t), stat = (t) => ($('#gxSave').textContent = t);
  const size = () => { const r = $('#gxStage').getBoundingClientRect(); cv.width = Math.max(100, r.width * devicePixelRatio | 0); cv.height = Math.max(100, r.height * devicePixelRatio | 0); cv.style.setProperty('width', r.width + 'px'); cv.style.setProperty('height', r.height + 'px'); gc.resize?.(); gc.setDirty(true, true); };
  const ro = new ResizeObserver(size); ro.observe($('#gxStage')); size();
  const data = () => { const s = graph.serialize(); return { nodes: s.nodes || [], links: s.links || [], s }; };
  const mirror = () => { const { nodes, links } = data(), nm = Object.fromEntries(nodes.map((n) => [n.id, n]));
    const lab = (n) => `${(n.type || '').replace('nox/', '')} #${n.id}${n.properties?.text || n.properties?.prompt || n.properties?.cond ? ' — ' + esc(String(n.properties.text || n.properties.prompt || n.properties.cond).slice(0, 60)) : ''}`;
    $('#gxTbl').innerHTML = nodes.length ? `<table class="gx-tbl"><caption class="dim nx-il-text-align-left">узлов: ${nodes.length} · связей: ${links.length}</caption><thead><tr><th>Узел</th><th>Выходит в</th></tr></thead><tbody>${nodes.map((n) => `<tr><td>${lab(n)}</td><td>${links.filter((l) => l && l[1] === n.id).map((l) => nm[l[3]] ? lab(nm[l[3]]) : '').join('; ') || '<span class="dim">—</span>'}</td></tr>`).join('')}</tbody></table>` : '<p class="dim">Схема пуста. Добавьте узел кнопкой «+».</p>'; };
  async function list() { const L = await db.graphs.orderBy('updatedAt').reverse().toArray(); $('#gxDocs').innerHTML = L.length ? L.map((d) => `<button class="wow-item" data-id="${d.id}" aria-current="${d.id === cur?.id}"><b>${esc(d.title || 'Без названия')}</b><span class="dim mono">${new Date(d.updatedAt).toLocaleString('ru', { dateStyle: 'short', timeStyle: 'short' })} · узлов ${d.graph?.nodes?.length ?? 0}</span></button>`).join('') : '<p class="dim">Схем нет — создайте первую.</p>'; }
  async function save(force) { if (!cur) return; const s = graph.serialize(), key = JSON.stringify(s) + $('#gxTitle').value; if (!force && key === last) return; last = key; cur.title = $('#gxTitle').value; cur.graph = s; cur.updatedAt = Date.now(); await db.graphs.put(cur); stat('сохранено ' + new Date().toLocaleTimeString('ru')); mirror(); list(); if (forge) draw3d(); }
  async function open(id) { const d = await db.graphs.get(id); if (!d) return; await save(); cur = d; $('#gxTitle').value = d.title || ''; graph.clear(); if (d.graph) graph.configure(d.graph); last = JSON.stringify(graph.serialize()) + $('#gxTitle').value; graph.start(); gc.setDirty(true, true); mirror(); list(); if (forge) draw3d(); }
  async function create(title = 'Новая схема', g = null) { const d = { id: uid(), title, graph: g, updatedAt: Date.now() }; await db.graphs.put(d); await open(d.id); }
  on($('#gxNew'), 'click', () => create());
  on($('#gxDocs'), 'click', (e) => { const b = e.target.closest('[data-id]'); if (b) open(b.dataset.id); });
  on($('#gxTitle'), 'input', () => save());
  el.querySelectorAll('[data-add]').forEach((b) => on(b, 'click', () => { if (!cur) return msg('сначала создайте схему'); const n = LG.createNode('nox/' + b.dataset.add); const r = cv.getBoundingClientRect(); const o = (graph._nodes.length % 6) * 28; n.pos = gc.convertEventToCanvasOffset({ clientX: r.left + r.width * .3 + o, clientY: r.top + r.height * .25 + o }); graph.add(n); gc.selectNode(n); gc.setDirty(true, true); save(); }));
  on($('#gxDel'), 'click', () => { const sel = Object.values(gc.selected_nodes || {}); if (!sel.length) return msg('выберите узел'); sel.forEach((n) => graph.remove(n)); gc.setDirty(true, true); save(); });
  on($('#gxFit'), 'click', () => { if (graph._nodes.length) gc.centerOnNode?.(graph._nodes[0]); gc.ds.scale = 1; gc.setDirty(true, true); });
  on($('#gxExp'), 'click', () => { if (!cur) return; const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({ nox_graph: 1, title: $('#gxTitle').value, graph: graph.serialize() }, null, 2)], { type: 'application/json' })); a.download = (cur.title || 'graph') + '.nox-graph.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); msg('экспортировано'); });
  on($('#gxImp'), 'click', () => $('#gxFile').click());
  on($('#gxFile'), 'change', async (e) => { try { const o = JSON.parse(await e.target.files[0].text()); if (!o.nox_graph || !o.graph) throw new Error('не схема NOX'); await create(o.title || 'Импорт', o.graph); msg('импортировано'); } catch (x) { msg('FAIL: ' + x.message); } e.target.value = ''; });
  on($('#gxTask'), 'click', () => { const { nodes, links } = data(); if (!nodes.length) return msg('схема пуста'); const nm = Object.fromEntries(nodes.map((n) => [n.id, n])); const t = (n) => `${(n.type || '').replace('nox/', '')}${n.properties?.role ? ' (' + n.properties.role + ')' : ''}: ${n.properties?.text || n.properties?.prompt || n.properties?.cond || '—'}`;
    localStorage.setItem('nox.consilium.draft', `Схема «${$('#gxTitle').value}»:\n${nodes.map((n) => '- ' + t(n)).join('\n')}\nСвязи:\n${links.filter(Boolean).map((l) => `- ${t(nm[l[1]] || {})} → ${t(nm[l[3]] || {})}`).join('\n') || '- нет'}\n\nЗадача: `); location.hash = '#/consilium'; });
  on($('#gxRm'), 'click', async () => { if (!cur) return; const r = await NoxConsent.ask({ category: 'delete', title: 'Удалить схему «' + (cur.title || '') + '»?', preview: 'Схема удалится из этого браузера. Отмена доступна 7 секунд.' }); if (!r?.confirmed) return; const d = cur; await db.graphs.delete(d.id); cur = null; graph.clear(); $('#gxTitle').value = ''; mirror(); await list(); toastUndo('Схема удалена.', async () => { await db.graphs.put(d); await open(d.id); }); const f = await db.graphs.orderBy('updatedAt').last(); if (f) open(f.id); });
  /* V2: 3D-вид (ленивая загрузка бандла 1.4 МБ) */
  async function draw3d() { const { nodes, links } = data(), host = $('#gx3'); if (!forge) { const { ForceGraph3D } = await import('../../vendor/forcegraph3d/forcegraph3d.bundle.js'); forge = ForceGraph3D()(host); window.__noxFg = forge; }
    const sel = Object.values(gc.selected_nodes || {})[0]?.id, nm = Object.fromEntries(nodes.map((n) => [n.id, n])); const cs = getComputedStyle(document.documentElement), hh = +cs.getPropertyValue('--h') || 40;
    const K = { 'nox/in': 140, 'nox/step': hh, 'nox/if': 300, 'nox/out': 20, 'nox/note': 260 };
    forge.width(host.clientWidth || 600).height(host.clientHeight || 400).backgroundColor('rgba(0,0,0,0)').nodeLabel((n) => n.label).nodeColor((n) => `hsl(${K[n.type] ?? hh},80%,${n.id === sel ? 80 : 58}%)`).linkDirectionalArrowLength(4).linkDirectionalParticles(0).linkColor(() => 'rgba(255,190,120,.7)')
      .graphData({ nodes: nodes.map((n) => ({ id: n.id, type: n.type, label: `${(n.type || '').replace('nox/', '')} #${n.id}` })), links: links.filter((l) => l && nm[l[1]] && nm[l[3]]).map((l) => ({ source: l[1], target: l[3] })) }); }
  on($('#gx3d'), 'click', async () => { const b = $('#gx3d'), v = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(v)); $('#gx3').hidden = !v; if (v) { try { await draw3d(); msg('3D: только узлы и связи этой схемы'); } catch (x) { msg('3D FAIL: ' + (x.message || x)); } } });
  const iv = setInterval(() => save(), 1500); let dead = false; onWorld(() => { if (!dead) { theme(LG, gc); gc.setDirty(true, true); } });
  const first = await db.graphs.orderBy('updatedAt').last(); await list(); if (first) await open(first.id); else { mirror(); }
  return () => { dead = true; clearInterval(iv); ac.abort(); ro.disconnect(); graph.stop(); save(); try { forge?._destructor?.(); } catch { /* */ } };
}
