/* NOX · РЕЗОНАНС — сворачиваемый каскад рассуждения (redesign round 2; канон V29.3 №01/02/10/35: «видно, что NOX работает», правдивые состояния).
   ТОЛЬКО реальные кадры /api/turn: meta{cid,turn,model,rid,advisors?} · level{level,backend,fallback,levels?} · delta{text} · error{error} · done{status,final,confidence,path,stages,advisors,nox?}.
   Чего сервер не передал — этого нет и в панели (никаких выдуманных «шагов мышления»). Иллюстрация backend (illustrate.py) распознаётся по форме
   отдельной финальной дельты (```mermaid или ![..](..) после основного текста) и подписывается как «авто-иллюстрация». */
import { icon } from './icons.js';
import './icons-extra.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LEVEL_RU = { glm: 'GLM', nox: 'NOX · ядро', fast: 'быстрый тир' };
const fmtS = (ms) => (ms < 950 ? Math.round(ms) + ' мс' : (ms / 1000).toFixed(ms < 10000 ? 1 : 0) + ' с');
const short = (v, n = 90) => { let t; try { t = typeof v === 'string' ? v : JSON.stringify(v); } catch { t = String(v); } return t.length > n ? t.slice(0, n - 1) + '…' : t; };
const ILL = /^\s*(```mermaid|!\[[^\]]*\]\(https?:)/;

/** накопитель кадров одного хода. Все времена — от t0 (момент отправки). */
export class Cascade {
  constructor(t0 = performance.now()) { this.t0 = t0; this.steps = []; this.deltas = 0; this.chars = 0; this.firstDelta = null; this.state = 'live'; this.illus = false; }
  #at() { return Math.round(performance.now() - this.t0); }
  #push(s) { this.steps.push({ at: this.#at(), ...s }); }
  meta(f) {
    const bits = []; if (f.rid) bits.push('rid ' + String(f.rid).slice(0, 12)); if (f.model) bits.push('модель ' + f.model); if (f.turn) bits.push('ход ' + f.turn);
    this.#push({ k: 'meta', label: 'Ход принят', detail: bits.join(' · ') });
    if (Array.isArray(f.advisors) && f.advisors.length) this.#push({ k: 'adv', label: 'Советники', detail: f.advisors.map((a) => a.name || a.id || String(a)).join(', ') });
  }
  level(lv, f) {
    const d = []; if (f.backend) d.push('backend ' + f.backend); if (f.fallback) d.push('RTE недоступен, ход через ядро'); if (Array.isArray(f.levels) && f.levels.length) d.push('уровни ' + f.levels.join('→'));
    this.#push({ k: 'level', label: 'Уровень: ' + (LEVEL_RU[lv] || String(lv).toUpperCase()), detail: d.join(' · ') });
  }
  delta(text) {
    if (this.firstDelta === null) { this.firstDelta = this.#at(); this.#push({ k: 'first', label: 'Первый фрагмент ответа', detail: 'через ' + fmtS(this.firstDelta) }); }
    else if (!this.illus && this.deltas > 0 && ILL.test(text) && text.length > 20) { this.illus = true; this.#push({ k: 'illus', label: 'Авто-иллюстрация', detail: /```mermaid/.test(text) ? 'диаграмма Mermaid от backend (illustrate.py)' : 'фото Wikipedia от backend (illustrate.py)' }); }
    this.deltas++; this.chars += text.length;
  }
  error(msg) { this.state = 'error'; this.#push({ k: 'error', label: 'Ошибка хода', detail: short(msg, 160) }); }
  done(f) {
    this.state = f?.status === 'error' ? 'error' : f?.status === 'cancelled' || f?.status === 'stopped' ? 'stopped' : 'done';
    const d = []; if (f?.path) d.push('путь ' + f.path); if (typeof f?.confidence === 'number') d.push('уверенность ' + f.confidence.toFixed(2));
    if (f?.nox && (f.nox.via || f.nox.tier)) d.push(['nox', f.nox.via, f.nox.tier, f.nox.mode].filter(Boolean).join(' '));
    this.#push({ k: 'done', label: this.state === 'done' ? 'Готово' : this.state === 'stopped' ? 'Остановлено' : 'Завершено с ошибкой', detail: d.join(' · '), stages: f?.stages && typeof f.stages === 'object' ? f.stages : null });
    if (!this.steps.some((s) => s.k === 'adv') && Array.isArray(f?.advisors) && f.advisors.length) this.steps.splice(this.steps.length - 1, 0, { at: this.steps[this.steps.length - 1].at, k: 'adv', label: 'Советники', detail: f.advisors.map((a) => a.name || a.id || String(a)).join(', ') });
  }
  /** компактный снимок для хранения в сообщении (m.cascade). think = «думал N с»: от отправки до первого фрагмента ответа (иначе — весь ход) */
  snapshot() { const total = this.steps.length ? this.steps[this.steps.length - 1].at : 0; return { state: this.state, deltas: this.deltas, chars: this.chars, total, think: this.firstDelta ?? total, t0: this.t0, steps: this.steps.slice(0, 24) }; }
}

const KICON = { meta: 'route', adv: 'users-group', level: 'brain', first: 'sparkles', illus: 'palette', error: 'x', done: 'player-play' };
const ST_RU = { done: 'готово', running: 'в работе', error: 'ошибка', queued: 'в очереди' };
function stagesHtml(st) {
  const ent = Object.entries(st).slice(0, 8); if (!ent.length) return '';
  return '<ul class="casc-st">' + ent.map(([k, v]) => `<li><span class="mono">${esc(k)}</span> <span class="dim">${esc(short(v, 70))}</span></li>`).join('') + '</ul>';
}
/** подпись свёрнутого блока (AI Elements Reasoning): live → «Думает…», готово → «Думал N с» */
export function thinkLabel(s, live) {
  if (live) return 'Думает…'; const st = s.state || 'done';
  if (st === 'error') return 'Ход с ошибкой'; if (st === 'stopped' || st === 'cancelled') return 'Остановлено';
  const t = s.think ?? s.total ?? 0; return 'Думал ' + (t < 950 ? '<1 с' : fmtS(t));
}
/** шаг как карточка-инструмент (AI Elements Tool): имя, статус, свёрнутый вывод. Без вывода — компактная строка. */
function stepHtml(x) {
  const st = x.k === 'error' ? 'error' : 'done'; const out = x.stages ? stagesHtml(x.stages) : (x.k === 'adv' && x.detail ? `<div class="dim">${esc(x.detail)}</div>` : '');
  const head = `<span class="casc-i" aria-hidden="true">${icon(KICON[x.k] || 'sparkles', 13)}</span><span class="tool-n"><b>${esc(x.label)}</b>${x.detail && !out ? ` <span class="dim">${esc(x.detail)}</span>` : ''}</span><span class="tool-b" data-st="${st}">${ST_RU[st]}</span><time class="mono dim">+${fmtS(x.at)}</time>`;
  if (!out) return `<li data-k="${x.k}" data-st="${st}"><div class="tool-r">${head}</div></li>`;
  return `<li data-k="${x.k}" data-st="${st}"><details class="tool rz-d"><summary>${head}<span class="tool-c" aria-hidden="true">${icon('chevron-down', 12)}</span></summary><div class="rz-c"><div class="rz-ci"><div class="tool-o">${out}</div></div></div></details></li>`;
}
/** рендер каскада в <details>. snap — Cascade.snapshot() или живой Cascade (для стрима) */
export function cascadeHtml(snap, { live = false } = {}) {
  const s = snap; const total = s.total ?? (s.steps.length ? s.steps[s.steps.length - 1].at : 0);
  const lvl = s.steps.find((x) => x.k === 'level'); const head = lvl ? lvl.label.replace('Уровень: ', '') : 'ход';
  const st = live ? 'live' : s.state || 'done';
  const sum = `<span class="casc-dot" data-s="${st}" aria-hidden="true"></span><span class="casc-t${live ? ' rz-shim' : ''}">${thinkLabel(s, live)}</span>${live ? '<span class="casc-tm mono dim" data-t0="' + Math.round(s.t0 || 0) + '"></span>' : ''}<span class="casc-h">${esc(head)}</span><span class="casc-m dim">${s.steps.length} ${s.steps.length === 1 ? 'шаг' : 'шагов'}${total ? ' · ' + fmtS(total) : ''}${s.chars ? ' · ' + s.chars + ' симв.' : ''}</span><span class="casc-c" aria-hidden="true">${icon('chevron-down', 14)}</span>`;
  const run = live ? `<li data-k="run" data-st="running"><div class="tool-r"><span class="casc-i" aria-hidden="true">${icon('hourglass', 13)}</span><span class="tool-n rz-shim"><b>Ответ формируется</b>${s.chars ? ` <span class="dim">${s.chars} симв.</span>` : ''}</span><span class="tool-b" data-st="running">${ST_RU.running}</span></div></li>` : '';
  const none = s.steps.length <= 1 && !lvl ? '<li class="casc-none dim">Сервер не передал уровень/советников этого хода — показаны только реальные кадры.</li>' : '';
  return { sum, body: `<ol class="casc-l">${s.steps.map(stepHtml).join('')}${run}${none}</ol>` };
}

/* ---------- раскрытие с анимацией высоты: grid-template-rows 0fr → 1fr (GPU-дружелюбно: без измерения высот в JS) ---------- */
const reduced = () => matchMedia('(prefers-reduced-motion:reduce)').matches || document.documentElement.dataset.noxReduce === '1';
/** открыть/закрыть <details class="rz-d"> с анимацией. open остаётся true до конца закрывающей анимации (контент не пропадает на лету) */
export function toggleDisclosure(d, want = !d.open) {
  if (want === d.open && d.dataset.anim !== 'closing') return;
  const c = d.querySelector(':scope > .rz-c');
  if (!c || reduced()) { d.removeAttribute('data-anim'); d.open = want; return; }
  if (want) { d.dataset.anim = 'pre'; d.open = true; void c.offsetHeight; d.removeAttribute('data-anim'); }
  else { d.dataset.anim = 'closing'; let end = false; const fin = () => { if (end) return; end = true; if (d.dataset.anim === 'closing') { d.removeAttribute('data-anim'); d.open = false; } }; c.addEventListener('transitionend', (e) => { if (e.target === c) fin(); }, { once: true }); setTimeout(fin, 420); }
}
const wired = new WeakSet();
function wire(slot) {
  if (wired.has(slot)) return; wired.add(slot);
  slot.addEventListener('click', (e) => { const sm = e.target.closest('summary'); const d = sm?.parentElement; if (!d?.matches?.('details.rz-d') || !slot.contains(d)) return; e.preventDefault(); const want = d.dataset.anim === 'closing' ? true : !d.open; if (d.matches('.casc')) d.dataset.user = want ? 'open' : 'closed'; toggleDisclosure(d, want); });   /* выбор пользователя = клик/Enter по summary (а не событие toggle: оно срабатывает и на программное открытие живого каскада) */
}
let tickT = 0;
function tick() { const live = document.querySelectorAll('details.casc[data-live="1"] .casc-tm'); if (!live.length) { clearInterval(tickT); tickT = 0; return; } const now = performance.now(); live.forEach((el) => { const t0 = +el.dataset.t0; if (t0) el.textContent = fmtS(now - t0); }); }
/** смонтировать/обновить <details class="casc"> в слоте; пользовательское раскрытие запоминается и не перебивается автосворачиванием */
export function paintCascade(slot, snap, { live = false } = {}) {
  if (!snap || !snap.steps.length) { slot.replaceChildren(); return; }
  wire(slot); let d = slot.querySelector('details.casc');
  if (!d) { d = document.createElement('details'); d.className = 'casc rz-d'; d.innerHTML = '<summary></summary><div class="casc-b rz-c"><div class="rz-ci"><div class="casc-bp"></div></div></div>'; d.open = !!live; slot.append(d); }
  const { sum, body } = cascadeHtml(snap, { live }); d.dataset.live = live ? '1' : '0';
  const openTools = [...d.querySelectorAll('details.tool')].map((x) => x.open);
  d.querySelector('summary').innerHTML = sum; d.querySelector('.casc-bp').innerHTML = body;
  if (openTools.some(Boolean)) d.querySelectorAll('details.tool').forEach((x, i) => { if (openTools[i]) x.open = true; });
  if (live && !tickT) { tickT = setInterval(tick, 1000); } if (live) tick();
  if (!live && d.dataset.user !== 'open' && d.open) toggleDisclosure(d, false);
}
