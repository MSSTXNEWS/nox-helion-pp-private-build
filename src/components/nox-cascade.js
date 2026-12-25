/* <nox-cascade> · «Как NOX пришёл к ответу» (OPUS-03/08, Дизайнер-2). ОДИН раскрывающийся блок для чата, консилиума и студийных чатов.
   Свёрнут по умолчанию; стрелка ▾ раскрывает: каскад A→B→C→D→V→E, советники (роли и вклад), поиск в интернете (запросы и источники),
   провенанс/опора ([S#]/[W#]) и уверенность, конфликты стадии V, направления.
   ТОЛЬКО реальные данные хода (кадры /api/turn meta/done, /live cascade): el.trace = {stages, advisors, search, provenance, confidence, conflicts, directions, source}.
   Совсем нет данных → компонент скрыт (стрелки нет). Часть данных есть, часть нет → раздел показывает «н/д · HOLD: причина». Ничего не выдумывается (PRIN-007).
   Совместимость: el.stages = [...] (как раньше) и stagesFromFrame(). */
const NAMES = { A: 'UNFOLD', B: 'DEEPEN', C: 'ADVISE∥SEARCH', D: 'CRITIC', V: 'VERIFY', E: 'ASSEMBLE' };
const RUN = { A: 'раскрытие', B: 'глубина', C: 'советники ∥ поиск', D: 'критик', V: 'верификация', E: 'сборка' };
const ORDER = ['A', 'B', 'C', 'D', 'V', 'E'];
const RU = { done: 'готово', run: 'идёт', fail: 'ошибка', skip: 'пропущено', na: 'н/д' };
const ROLE = { r1: 'рассуждение 1', r2: 'рассуждение 2', srch: 'поиск', search: 'поиск', critic: 'критик', assembler: 'сборщик', assemble: 'сборщик', draft: 'быстрая', fast: 'быстрая', body: 'тело', context: 'контекст', verify: 'верификатор' };
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const safeUrl = (u) => { try { const x = new URL(String(u)); return /^https?:$/.test(x.protocol) ? x.href : ''; } catch { return ''; } };
const mark = (t) => esc(t).replace(/\[([SW]\d+)\]/g, '<code class="cx-m">[$1]</code>');
let cssDone = false;
function ensureCss() { if (cssDone) return; cssDone = true; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('../cascade.css', import.meta.url).href; document.head.append(l); }

export class NoxCascade extends HTMLElement {
  #tr = null; #open = false;
  connectedCallback() { ensureCss(); this.#draw(); }
  /** полный след хода; пусто → скрыть */
  set trace(v) { const t = v && typeof v === 'object' ? v : null; this.#tr = t && ['stages', 'advisors', 'search', 'provenance', 'confidence', 'conflicts', 'directions'].some((k) => (Array.isArray(t[k]) ? t[k].length : t[k] && typeof t[k] === 'object' ? Object.keys(t[k]).length : false)) ? t : null; this.#draw(); }
  get trace() { return this.#tr; }
  /** совместимость: только стадии */
  set stages(v) { const a = Array.isArray(v) ? v.filter((s) => s && NAMES[s.id]) : []; this.trace = { ...(this.#tr || {}), stages: a.length ? a : undefined }; }
  get stages() { return this.#tr?.stages || null; }
  #draw() {
    ensureCss(); const t = this.#tr; this.hidden = !t; if (!t) { this.textContent = ''; return; }
    const uid = 'cx' + Math.random().toString(36).slice(2, 7), adv = t.advisors || [], src = t.search?.sources || [], q = t.search?.queries || [], pv = t.provenance, cf = t.confidence;
    const badges = [t.stages?.length ? t.stages.map((s) => s.id).join('→') : '', adv.length ? `советников ${adv.length}` : '', src.length ? `источников ${src.length}` : '', cf && typeof cf.value === 'number' ? `уверенность ${Math.round(cf.value <= 1 ? cf.value * 100 : cf.value)}%` : cf?.label ? `уверенность: ${esc(cf.label)}` : ''].filter(Boolean);
    this.innerHTML = `<button type="button" class="cx-b" aria-expanded="${this.#open}" aria-controls="${uid}" title="Как NOX пришёл к ответу"><svg class="cx-chev" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3.5 6l4.5 4.5L12.5 6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Как NOX пришёл к ответу</span><small>${esc(badges.join(' · '))}</small></button>
      <div class="cx-card" id="${uid}" ${this.#open ? '' : 'hidden'}>${this.#open ? this.#body(t) : ''}</div>`;
    this.querySelector('.cx-b').addEventListener('click', () => { this.#open = !this.#open; this.#draw(); this.querySelector('.cx-b').focus(); });
  }
  #body(t) {
    const na = (why) => `<p class="cx-na"><b>н/д</b> · HOLD: ${esc(why)}</p>`;
    const by = Object.fromEntries((t.stages || []).map((s) => [s.id, s]));
    const stages = t.stages?.length ? `<ol class="cx-st">${ORDER.map((id) => { const s = by[id], k = s ? (RU[s.state] ? s.state : 'na') : 'na'; return `<li data-st="${k}" title="${esc(s?.note || '')}"><b>${id}</b><i>${RUN[id]}</i><u>${s ? RU[k] + (typeof s.ms === 'number' ? ' · ' + Math.round(s.ms) + ' мс' : '') : 'н/д'}</u></li>`; }).join('')}</ol>` : na('сервер не передал стадии каскада (/live cascade)');
    const adv = t.advisors?.length ? `<ul class="cx-adv">${t.advisors.map((a) => `<li><div class="cx-ah"><b>${esc(ROLE[String(a.role).toLowerCase()] || a.role || 'советник')}</b>${a.tier ? `<span>${esc(a.tier)}</span>` : ''}${a.status ? `<span>${esc(a.status)}</span>` : ''}${typeof a.rounds === 'number' ? `<span>раундов ${a.rounds}</span>` : ''}${typeof a.ms === 'number' ? `<span>${Math.round(a.ms)} мс</span>` : ''}</div>${a.text ? `<p>${mark(a.text)}</p>` : '<p class="cx-na">реплика не передана</p>'}${a.markers?.length ? `<div class="cx-mk">${a.markers.map((m) => `<code class="cx-m">${esc(m)}</code>`).join(' ')}</div>` : ''}</li>`).join('')}</ul>` : na('сервер не передаёт вклад советников (CR-043 / done.advisors)');
    const q = t.search?.queries || [], queries = q.length ? `<ul class="cx-q">${q.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
    const sources = (t.search?.sources || []).length ? `<ul class="cx-src">${t.search.sources.map((s) => { const u = safeUrl(s.url); return `<li><code class="cx-m">[${esc(s.id)}]</code> ${u ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(s.title || u)}</a>` : `<span>${esc(s.title || s.key || 'источник')}</span>`}${s.core ? `<small>${esc(s.core)}</small>` : ''}${s.snippet ? `<p>${esc(s.snippet)}</p>` : ''}</li>`; }).join('')}</ul>` : '';
    const search = (queries || sources) ? queries + sources : na('поиск в интернете серверный; запросы и источники не переданы');
    const pv = t.provenance, cf = t.confidence;
    const pct = cf && typeof cf.value === 'number' ? Math.round((cf.value <= 1 ? cf.value * 100 : cf.value)) : null;
    const prov = (pv || cf) ? `${cf ? `<div class="cx-cf"><span>уверенность${cf.label ? ': <b>' + esc(cf.label) + '</b>' : ''}</span>${pct != null ? `<div class="cx-bar" role="img" aria-label="уверенность ${pct}%"><i style="width:${pct}%"></i></div><b>${pct}%</b>` : ''}</div><p class="cx-note">эвристика сервера (согласие 2 советников + сила опоры), не вероятность</p>` : ''}
      ${pv?.support?.length ? `<ul class="cx-sup">${pv.support.map((s) => `<li><code class="cx-m">${esc(s.marker)}</code><span>${esc(s.core || '')}${s.key ? ' · ' + esc(s.key) : ''}</span>${s.sha ? `<small>${esc(String(s.sha).slice(0, 8))}</small>` : ''}</li>`).join('')}</ul>` : ''}
      ${pv?.unsupported?.length ? `<p class="cx-bad">без опоры: ${pv.unsupported.map((m) => `<code class="cx-m">${esc(m)}</code>`).join(' ')}</p>` : ''}
      ${pv && (pv.grounded != null || pv.recall?.length || pv.sha) ? `<p class="cx-note">${pv.grounded != null ? 'заземление: ' + (pv.grounded ? 'да' : 'нет') + ' · ' : ''}${pv.recall?.length ? 'ядра памяти: ' + esc(pv.recall.join(', ')) + ' · ' : ''}${pv.sha ? 'prov_sha ' + esc(String(pv.sha).slice(0, 12)) : ''}</p>` : ''}` : na('провенанс не передан (done.provenance)');
    const v = by.V, conf = Array.isArray(t.conflicts) ? (t.conflicts.length ? `<ul class="cx-cfl">${t.conflicts.map((c) => `<li>${esc(typeof c === 'string' ? c : c.text || c.claim || JSON.stringify(c))}</li>`).join('')}</ul>` : '<p class="cx-note">конфликтов стадии V нет</p>') : na(v ? 'сервер не передал список конфликтов' : 'стадия V не передана');
    const dir = t.directions?.length ? `<section><h4>Смежные направления</h4><ul class="cx-q">${t.directions.map((x) => `<li>${esc(typeof x === 'string' ? x : x.text || JSON.stringify(x))}</li>`).join('')}</ul></section>` : '';
    return `<section><h4>Каскад · A→B→C→D→V→E</h4>${stages}</section><section><h4>Советники</h4>${adv}</section><section><h4>Поиск в интернете</h4>${search}</section><section><h4>Провенанс и опора</h4>${prov}</section><section><h4>Конфликты (стадия V)</h4>${conf}</section>${dir}
      <p class="cx-foot">${esc(t.source || 'источник: кадры хода /api/turn, /live cascade')} · стадии и разделы без данных — «н/д»</p>`;
  }
}
if (!customElements.get('nox-cascade')) customElements.define('nox-cascade', NoxCascade);

/** стадии из кадра сервера; формат не распознан → null */
export function stagesFromFrame(f) { const a = f && (f.cascade?.stages || f.cascade || f.stages || f.thought?.stages); return Array.isArray(a) ? a.map((x) => ({ id: String(x.id ?? x.stage ?? '').toUpperCase(), state: x.state ?? x.status ?? 'done', ms: x.ms, note: x.note })).filter((x) => NAMES[x.id]) : null; }
const arr = (v) => (Array.isArray(v) ? v : []);
/** след хода из {meta, level, done} (кадры /api/turn). Нет ни одного реального поля → null (стрелки нет) */
export function traceFromTurn(turn) {
  const meta = turn?.meta || {}, done = turn?.done || {}; if (!turn || (!turn.meta && !turn.done)) return null;
  const rawAdv = arr(done.advisors).length ? arr(done.advisors) : arr(meta.advisors);
  const advisors = rawAdv.map((a) => (typeof a === 'string' ? { role: a } : { role: a.role || a.id || a.name, tier: a.tier, status: a.status || a.state, rounds: a.rounds, ms: a.ms, text: a.text || a.contribution?.text || a.summary || a.reply, markers: arr(a.markers || a.contribution?.markers) })).filter((a) => a.role);
  const s = done.search || done.web || {}, srcRaw = arr(s.sources || done.sources || done.support), queries = arr(s.queries || done.queries || done.search_queries).map(String);
  const sources = srcRaw.map((x, i) => ({ id: x.id || x.marker || x.n || (x.url ? 'W' + (i + 1) : 'S' + (i + 1)), title: x.title, url: x.url, snippet: x.snippet || x.text, core: x.core, key: x.key })).filter((x) => x.url || x.title || x.key);
  const p = done.provenance || done.prov, support = arr(p?.support || (p ? done.support : null)).map((x) => ({ marker: x.marker || x.id, core: x.core, key: x.key || x.url, sha: x.sha }));
  const provenance = p && typeof p === 'object' ? { support: support.length ? support : sources.map((x) => ({ marker: '[' + x.id + ']', core: x.core || (x.url ? 'web' : ''), key: x.key || x.url, sha: x.sha })), unsupported: arr(p.unsupported_markers || p.unsupported), grounded: p.grounded, recall: arr(p.recall_cores), sha: done.prov_sha || p.sha } : (done.prov_sha ? { sha: done.prov_sha } : null);
  const c = done.confidence; const confidence = c && typeof c === 'object' ? { value: c.value, label: c.label } : typeof c === 'number' ? { value: c } : null;
  const conflicts = Array.isArray(done.conflicts) ? done.conflicts : Array.isArray(done.thought?.conflicts) ? done.thought.conflicts : undefined;
  const tr = { stages: stagesFromFrame(done) || stagesFromFrame(meta) || undefined, advisors, search: queries.length || sources.length ? { queries, sources } : undefined, provenance, confidence, conflicts, directions: arr(done.directions).length ? arr(done.directions) : undefined, source: 'кадры хода /api/turn (meta, done)' }; return advisors.length || tr.stages?.length || tr.search || tr.provenance || tr.confidence || tr.conflicts || tr.directions ? tr : null;
}
