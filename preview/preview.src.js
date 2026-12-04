/* РЕЗОНАНС · превью redesign (раунд 2): РЕАЛЬНЫЙ <nox-chat> (src/components/nox-chat.js) + реальные WA-компоненты, mermaid, echarts, hljs.
   Подменён только сетевой слой (preview/replay.js): NDJSON реальной формы с темпом. Сборка: node tools/build-preview.mjs */
import '../src/scheme.js';
import '../vendor/webawesome/components/button/button.js'; import '../vendor/webawesome/components/slider/slider.js'; import '../vendor/webawesome/components/split-panel/split-panel.js';
import '../vendor/webawesome/components/drawer/drawer.js'; import '../vendor/webawesome/components/input/input.js'; import '../vendor/webawesome/components/card/card.js';
import hljs from '../vendor/hljs/hljs.mjs';
import { initWorlds, setWorld, setColor, getWorld, getColor, WORLDS, COLORS } from '../src/worlds.js';
import { cycleScheme, getScheme, effective } from '../src/scheme.js';
import { installReplay, SCENARIOS, state } from './replay.js';
window.__noxLib = { hljs };
installReplay(); initWorlds();
import '../src/components/nox-state.js'; import '../src/components/nox-consent.js'; import '../src/components/nox-chat.js';
const $ = (s, r = document) => r.querySelector(s); const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
document.body.innerHTML = `
<header class="pv-bar" role="toolbar" aria-label="Панель превью">
  <b class="pv-brand">NOX <i>·</i> РЕЗОНАНС</b><span class="pv-tag">redesign r4 · реальный &lt;nox-chat&gt; · replay NDJSON</span>
  <label class="pv-f">Сценарий <select id="pvSc"><option value="auto">авто (по тексту)</option>${SCENARIOS.map((s) => `<option value="${s.id}">${esc(s.title)}</option>`).join('')}</select></label>
  <div class="pv-g" id="pvW" role="group" aria-label="Мир">${WORLDS.map((w) => `<button type="button" data-w="${w.id}" title="${esc(w.note)}">${w.name}</button>`).join('')}</div>
  <div class="pv-g pv-sw" id="pvC" role="group" aria-label="Цвет">${COLORS.map((c) => `<button type="button" data-c="${c.id}" data-k="${c.id || 'world'}" title="${esc(c.name)}" aria-label="${esc(c.name)}"></button>`).join('')}</div>
  <button type="button" id="pvS" class="pv-b" title="Тема">тема: —</button><button type="button" id="pvSp" class="pv-b" title="Скорость стрима">×1</button><button type="button" id="pvDemo" class="pv-b pv-go">▶ Показать всё</button><button type="button" id="pvTpl" class="pv-b pv-go" title="Пять шаблонов карточек ответа: сравнение, данные, шаги, объяснение, сводка с фото">▶ Шаблоны карточек</button>
</header>
<main><nox-chat></nox-chat></main>`;
const chat = $('nox-chat'); const root = document.documentElement;
const sync = () => { $('#pvW').querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.w === getWorld()))); $('#pvC').querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.c === getColor()))); $('#pvS').textContent = 'тема: ' + { auto: 'авто', dark: 'тёмная', light: 'светлая' }[getScheme()]; };
$('#pvW').onclick = (e) => { const b = e.target.closest('button'); if (b) { setWorld(b.dataset.w); sync(); } }; $('#pvC').onclick = (e) => { const b = e.target.closest('button'); if (b) { setColor(b.dataset.c); sync(); } };
$('#pvS').onclick = () => { cycleScheme(); sync(); }; $('#pvSc').onchange = (e) => { state.scenario = e.target.value; };
$('#pvSp').onclick = () => { state.speed = state.speed === 1 ? 3 : state.speed === 3 ? 8 : 1; $('#pvSp').textContent = '×' + state.speed; };
document.addEventListener('nox:scheme', sync); sync();
const idle = () => new Promise((ok) => { const t = setInterval(() => { if (!chat.busy) { clearInterval(t); ok(); } }, 120); });
$('#pvDemo').onclick = async () => { const b = $('#pvDemo'); b.disabled = true; b.textContent = '… идёт показ'; const prev = state.scenario; for (const id of ['pie', 'photo', 'long', 'council']) { const s = SCENARIOS.find((x) => x.id === id); state.scenario = id; chat.ask(s.prompt); await new Promise((r) => setTimeout(r, 700)); await idle(); await new Promise((r) => setTimeout(r, 500)); } state.scenario = prev; b.disabled = false; b.textContent = '▶ Показать всё'; };
$('#pvTpl').onclick = async () => { const b = $('#pvTpl'); b.disabled = true; b.textContent = '… шаблоны'; const prev = state.scenario; const sp = state.speed; state.speed = Math.max(sp, 3);
  for (const id of ['tpl_explainer', 'tpl_compare', 'tpl_data', 'tpl_steps', 'photo']) { const s = SCENARIOS.find((x) => x.id === id); state.scenario = id; chat.ask(s.prompt); await new Promise((r) => setTimeout(r, 700)); await idle(); await new Promise((r) => setTimeout(r, 500)); }
  state.scenario = prev; state.speed = sp; b.disabled = false; b.textContent = '▶ Шаблоны карточек'; };
window.__pv = { chat, SCENARIOS, state };
