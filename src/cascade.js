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
  /** компактный снимок для хранения в сообщении (m.cascade) */
  snapshot() { return { state: this.state, deltas: this.deltas, chars: this.chars, total: this.steps.length ? this.steps[this.steps.length - 1].at : 0, steps: this.steps.slice(0, 24) }; }
}

const KICON = { meta: 'route', adv: 'users-group', level: 'brain', first: 'sparkles', illus: 'palette', error: 'x', done: 'player-play' };
function stagesHtml(st) {
  const ent = Object.entries(st).slice(0, 8); if (!ent.length) return '';
  return '<ul class="casc-st">' + ent.map(([k, v]) => `<li><span class="mono">${esc(k)}</span> <span class="dim">${esc(short(v, 70))}</span></li>`).join('') + '</ul>';
}
/** рендер каскада в <details>. snap — Cascade.snapshot() или живой Cascade (для стрима) */
export function cascadeHtml(snap, { live = false } = {}) {
  const s = snap; const total = s.total ?? (s.steps.length ? s.steps[s.steps.length - 1].at : 0);
  const lvl = s.steps.find((x) => x.k === 'level'); const head = lvl ? lvl.label.replace('Уровень: ', '') : 'ход';
  const st = live ? 'live' : s.state || 'done';
  const sum = `<span class="casc-dot" data-s="${st}" aria-hidden="true"></span><span class="casc-t">Каскад</span><span class="casc-h">${esc(head)}</span><span class="casc-m dim">${s.steps.length} ${s.steps.length === 1 ? 'шаг' : 'шагов'}${total ? ' · ' + fmtS(total) : ''}${s.chars ? ' · ' + s.chars + ' симв.' : ''}</span><span class="casc-c" aria-hidden="true">${icon('chevron-down', 14)}</span>`;
  const items = s.steps.map((x) => `<li data-k="${x.k}"><span class="casc-i" aria-hidden="true">${icon(KICON[x.k] || 'sparkles', 13)}</span><div><b>${esc(x.label)}</b>${x.detail ? ` <span class="dim">${esc(x.detail)}</span>` : ''}${x.stages ? stagesHtml(x.stages) : ''}</div><time class="mono dim">+${fmtS(x.at)}</time></li>`).join('');
  const none = s.steps.length <= 1 && !lvl ? '<li class="casc-none dim">Сервер не передал уровень/советников этого хода — показаны только реальные кадры.</li>' : '';
  return { sum, body: `<ol class="casc-l">${items}${none}</ol>` };
}
/** смонтировать/обновить <details class="casc"> в слоте; пользовательское раскрытие запоминается и не перебивается автосворачиванием */
export function paintCascade(slot, snap, { live = false } = {}) {
  if (!snap || !snap.steps.length) { slot.replaceChildren(); return; }
  let d = slot.querySelector('details.casc');
  if (!d) { d = document.createElement('details'); d.className = 'casc'; d.innerHTML = '<summary></summary><div class="casc-b"></div>'; d.open = !!live; d.addEventListener('toggle', () => { if (d.dataset.auto !== '1') d.dataset.user = d.open ? 'open' : 'closed'; d.dataset.auto = ''; }); slot.append(d); }
  const { sum, body } = cascadeHtml(snap, { live }); d.dataset.live = live ? '1' : '0';
  d.querySelector('summary').innerHTML = sum; d.querySelector('.casc-b').innerHTML = body;
  if (!live && d.dataset.user !== 'open' && d.open) { d.dataset.auto = '1'; d.open = false; }
}
