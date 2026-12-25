/* NOX · §13 ПУЛЬТ РОЛЕЙ в Резонансе (колонка 4 «Советник»): выбор активной роли → промпт роли добавляется к текущему ходу.
   Локальные инструменты роли открываются в листе (native <dialog>), без отдельных маршрутов. Серверное исполнение — HOLD, как у всего чата. */
import { cssOnce, esc, lsGet, lsSet } from './kit.js';
import * as R from './roles.js';
import * as S from './sections.js';
import { NX13 } from './catalog.js';
const T = (id) => NX13.find((x) => x.id === id);
export const ROLE_DEFS = [
  { id: 'strategist', name: 'Стратег', hint: 'цели, SWOT, три хода', prompt: 'Действуй как стратег: уточни цель, разбери сильные/слабые стороны, возможности и угрозы, предложи не более трёх ходов с критерием успеха.', tools: [['SWOT и три хода', 'r-strategist', R.strategist], ['Сравнение решений', 'decide', S.decide]] },
  { id: 'critic', name: 'Критик-оппонент', hint: 'ищет слабые места', prompt: 'Действуй как критик-оппонент: найди слабые места, скрытые допущения и контрпримеры, задай три самых неудобных вопроса. Не соглашайся из вежливости.', tools: [['Проверка текста по правилам', 'r-critic', R.critic]] },
  { id: 'factcheck', name: 'Фактчекер', hint: 'утверждения и источники', prompt: 'Действуй как фактчекер: выдели проверяемые утверждения, для каждого укажи, чем его можно проверить; не выдумывай источники и помечай то, что проверить нельзя.', tools: [['Утверждения и статусы', 'r-factcheck', R.factcheck]] },
  { id: 'style', name: 'Редактор стиля', hint: 'ясность и краткость', prompt: 'Действуй как редактор стиля: сократи, убери канцелярит и воду, сохрани смысл и голос автора; покажи правки списком.', tools: [['Читаемость и канцелярит', 'r-style', R.style]] },
  { id: 'coach', name: 'Коуч', hint: 'вопросы вместо советов', prompt: 'Действуй как коуч по модели GROW: задавай по одному открытому вопросу (цель, реальность, варианты, план), не давай готовых советов, пока не спросят.', tools: [['Сессия GROW', 'r-coach', R.coach]] },
  { id: 'negotiator', name: 'Переговорщик', hint: 'позиции, BATNA, уступки', prompt: 'Действуй как переговорщик: выясни интересы сторон, мой BATNA, предложи якорь и лестницу уступок, предупреди о ловушках.', tools: [['ZOPA / BATNA', 'r-negotiator', R.negotiator]] },
  { id: 'lawopp', name: 'Юрист-оппонент', hint: 'позиция против позиции', prompt: 'Действуй как юрист-оппонент: изложи самые сильные доводы противоположной стороны и слабые места моей позиции. Не ссылайся на нормы, которых не можешь назвать точно; это не юридическая консультация.', tools: [['Карта аргументов', 'r-lawopp', R.lawopp]] },
  { id: 'judge', name: 'Судья A/B', hint: 'сравнить два ответа', prompt: 'Действуй как независимый судья: сравни два варианта по рубрике (точность, полнота, ясность, польза), назови победителя и объясни разницу.', tools: [['Рубрика A/B', 'r-judge', R.judge]] }
];
export function activeRole() { const id = lsGet('nox.chat.role', ''); return ROLE_DEFS.find((r) => r.id === id) || null; }
export function wrap(text) { const r = activeRole(); return r ? `[Роль: ${r.name}] ${r.prompt}\n\n${text}` : text; }
function openTool(tool) {
  cssOnce(); const d = document.createElement('dialog'); d.className = 'nx-dlg'; d.setAttribute('aria-label', tool[0]);
  d.innerHTML = `<div class="nx-dh"><b>${esc(tool[0])}</b><button class="nx-b" data-x aria-label="Закрыть">Закрыть</button></div><div class="nx-db"></div>`; document.body.append(d);
  const ac = new AbortController(), ctx = { on: (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }) }; let stop;
  const close = () => { ac.abort(); stop?.(); d.close(); d.remove(); };
  d.addEventListener('click', (e) => { if (e.target.closest('[data-x]') || e.target === d) close(); }); d.addEventListener('cancel', (e) => { e.preventDefault(); close(); });
  d.showModal(); Promise.resolve(tool[2](d.querySelector('.nx-db'), { ...T(tool[1]), next: '' }, ctx)).then((s) => (stop = s)).catch(console.error);
}
/* ---- ПУЛЬТ РЕЖИМОВ ОТВЕТА (HUD): каждый ползунок — реальный параметр хода. Хранится в localStorage и уходит в /api/turn (length + options).
   Готовые компоненты: wa-slider, wa-progress-ring, wa-switch (Web Awesome 3.15, MIT, vendor). Тема — только токены. ---- */
export const PULT_DEF = { length: 1, tone: 50, creativity: 40, council: false, search: false, reasoning: false };
export const pultGet = () => ({ ...PULT_DEF, ...lsGet('nox.chat.pult', {}) });
export const LEN = ['short', 'normal', 'long'], LEN_RU = ['коротко', 'норма', 'подробно'];
/* то, что реально уходит в тело /api/turn (кроме message/mode/conversation_id) */
export function pultPayload() { const p = pultGet(), r = activeRole(); return { length: LEN[p.length] || 'normal', options: { tone: p.tone, creativity: p.creativity, search: p.search, show_reasoning: p.reasoning, council: p.council, role: r ? r.id : null } }; }
const toneLabel = (v) => (v < 25 ? 'строго' : v < 45 ? 'деловой' : v < 65 ? 'ровный' : v < 85 ? 'тёплый' : 'очень тёплый');
export function mountPult(chat, col) {
  cssOnce(); const host = col.querySelector('#rolePult'); if (!host) return; host.classList.add('nx-pult');
  const ring = (id, v, t) => `<wa-progress-ring class="nx-pr" id="${id}" value="${v}" label="${esc(t)}" style="--size:46px;--track-width:4px;--indicator-width:4px">${esc(t)}</wa-progress-ring>`;
  const sl = (k, l, v, o = {}) => `<div class="nx-ps"><div class="nx-pl"><span>${l}</span></div>${ring('pr_' + k, o.ringV ?? v, o.ringT ?? String(v))}<wa-slider class="nx-sl" data-p="${k}" min="${o.min ?? 0}" max="${o.max ?? 100}" step="${o.step ?? 1}" value="${v}" ${o.mk ? 'with-markers' : ''} aria-label="${esc(l)}" with-tooltip></wa-slider></div>`;
  const draw = () => { const p = pultGet(), a = activeRole(), dp = chat.depth ?? 1;
    host.innerHTML = `<div class="rz-sh"><span class="col-t">Пульт ответа</span><nox-state status="HOLD" compact label="HOLD" reason="значения реальные: сохраняются и уходят в /api/turn (length, options). Применит ли их сервер — подтвердится при LIVE; без сервера ответа нет, ничего не имитируется"></nox-state></div>
    <div class="nx-hud">
      <div class="nx-ps"><div class="nx-pl"><span>Глубина</span></div>${ring('pr_depth', (dp / 3) * 100, ['М', 'О', 'Г', 'С'][dp])}<wa-slider class="nx-sl" data-p="depth" min="0" max="3" step="1" value="${dp}" with-markers aria-label="Глубина ответа" with-tooltip></wa-slider></div>
      ${sl('length', 'Длина', p.length, { min: 0, max: 2, mk: 1, ringV: (p.length / 2) * 100, ringT: LEN_RU[p.length][0].toUpperCase() })}
      ${sl('tone', 'Тон: строго ↔ тепло', p.tone, { ringT: toneLabel(p.tone)[0].toUpperCase() })}
      ${sl('creativity', 'Креативность', p.creativity)}
      <div class="nx-sw">${[['council', 'Позвать Совет'], ['search', 'Поиск'], ['reasoning', 'Показать ход мысли']].map(([k, n]) => `<label><wa-switch data-sw="${k}" ${p[k] ? 'checked' : ''}></wa-switch><span>${n}</span></label>`).join('')}</div>
      <div class="nx-pl"><span>Роль-советник</span></div><select id="rpSel" class="nx-in" aria-label="Активная роль"><option value="">Без роли</option>${ROLE_DEFS.map((r) => `<option value="${r.id}" ${a?.id === r.id ? 'selected' : ''}>${esc(r.name)}</option>`).join('')}</select>
      <p class="dim nx-pn">${a ? `С ролью «${esc(a.name)}»: ${esc(a.hint)}.` : 'Роль задаёт манеру ответа.'} Тон: ${toneLabel(p.tone)} · длина: ${LEN_RU[p.length]}.</p>
      ${a ? `<div class="nx-row" style="margin-top:0">${a.tools.map((t, i) => `<button class="nx-b" data-tool="${i}">${esc(t[0])}</button>`).join('')}</div>` : ''}
      <details class="nx-pn"><summary>Что уходит в ход</summary><pre class="nx-pre">${esc(JSON.stringify(pultPayload(), null, 1))}</pre>${a ? `<p class="dim">+ префикс роли: ${esc(a.prompt)}</p>` : ''}</details></div>`; };
  const setRing = (k, v, t) => { const r = host.querySelector('#pr_' + k); if (r) { r.value = v; r.textContent = t; } };
  const onSlide = (e) => { const el = e.target.closest?.('wa-slider'); if (!el) return; const k = el.dataset.p, v = Number(el.value);
    if (k === 'depth') { chat.querySelector(`#depthL .dl[data-i="${v}"]`)?.click(); setRing('depth', (v / 3) * 100, ['М', 'О', 'Г', 'С'][v]); return; }
    const p = pultGet(); p[k] = v; lsSet('nox.chat.pult', p); if (k === 'length') setRing(k, (v / 2) * 100, LEN_RU[v][0].toUpperCase()); else setRing(k, v, k === 'tone' ? toneLabel(v)[0].toUpperCase() : String(v));
    if (e.type === 'change') { const pre = host.querySelector('.nx-pre'); if (pre) pre.textContent = JSON.stringify(pultPayload(), null, 1); } };
  host.addEventListener('input', onSlide); host.addEventListener('change', (e) => {
    if (e.target.id === 'rpSel') { lsSet('nox.chat.role', e.target.value); chat.dataset.role = e.target.value; draw(); document.dispatchEvent(new CustomEvent('nox:role', { detail: e.target.value })); return; }
    const sw = e.target.closest?.('wa-switch'); if (sw) { const p = pultGet(); p[sw.dataset.sw] = sw.checked; lsSet('nox.chat.pult', p); const pre = host.querySelector('.nx-pre'); if (pre) pre.textContent = JSON.stringify(pultPayload(), null, 1); return; }
    onSlide(e); });
  host.addEventListener('click', (e) => { const b = e.target.closest('[data-tool]'); if (b) openTool(activeRole().tools[+b.dataset.tool]); });
  chat.dataset.role = activeRole()?.id || ''; customElements.whenDefined('wa-slider').then(draw); draw();
}
