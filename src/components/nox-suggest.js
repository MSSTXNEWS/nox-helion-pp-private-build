/* NOX · <nox-suggest for="#inp" mode="chat|council|code|mini" [layout="rank"] [ghost]> — СОВЕТНИК (Дизайнер-2, переделка Резонанса).
   Советник — ОТДЕЛЬНАЯ МОДЕЛЬ на сервере (POST /api/suggest; HOLD, пока эндпоинт не подтверждён): подбирает релевантные варианты, ДОБАВЛЯЯ так, чтобы
   РАЗВЕРНУТЬ вопрос («развернуть») или УСКОРИТЬ задачу («ускорить»). Ранжированный список; САМЫЙ вероятный — ЧЕРНОВИК (ghost) в поле ввода, принимается по TAB.
   Честно (PRIN-007): нет ответа сервера → ЛОКАЛЬНЫЕ ШАБЛОНЫ с меткой «локально · шаблоны, не модель»; процент уверенности показывается ТОЛЬКО если его прислал сервер.
   Клик и Tab ТОЛЬКО вставляют текст в поле — НИКОГДА не отправляют. Чипы «Продолжить · Раскрыть · Улучшить · Дополнить» и слэш-подсказки сохранены. */
import { call } from '../api.js';

const CHIPS = [
  ['Продолжить', 'Продолжи мысль и предложи следующий шаг.', (t) => `${t}\n\nПродолжи эту мысль.`],
  ['Раскрыть', 'Раскрой предыдущий ответ подробнее, с примерами.', (t) => `${t}\n\nРаскрой подробнее, с примерами.`],
  ['Улучшить', 'Улучши предыдущий ответ: точнее, короче, структурнее.', (t) => `Улучши формулировку и структуру:\n${t}`],
  ['Дополнить', 'Дополни: что упущено и что стоит проверить?', (t) => `${t}\n\nДополни: что упущено?`]
];
/* пустое поле: [текст, вид]; вид: «развернуть» (углубить вопрос) | «ускорить» (сократить путь к результату) */
const NEXT = {
  chat: [['Раскрой подробнее: причины, варианты, примеры', 'развернуть'], ['Подведи итог в 3 пунктах', 'ускорить'], ['Какие риски и что проверить?', 'развернуть'], ['Предложи следующий шаг и сделай его', 'ускорить']],
  council: [['Сформулируй вопрос для совета одной фразой', 'ускорить'], ['Какие критерии выбора решения?', 'развернуть'], ['Где мнения советников расходятся?', 'развернуть']],
  code: [['Опиши критерий приёмки одним тестом', 'ускорить'], ['Где риск регрессии?', 'развернуть'], ['Разбей задачу на 3 шага', 'ускорить']],
  mini: [['Что сейчас важнее всего?', 'развернуть'], ['Кратко: статус и следующий шаг', 'ускорить']]
};
const SLASH = [['/status', 'статус тела'], ['/new', 'новый диалог'], ['/clear', 'очистить ввод'], ['/world', 'следующий мир'], ['/stop', 'остановить'], ['/export', 'экспорт диалога'], ['/memory', 'к памяти']];
const QW = /^(как|почему|зачем|что|какой|какая|какие|какое|где|когда|кто|сколько|можно ли|чем|в чём|отчего)\b/i;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* кэш сервера: по ключу режим+текст+контекст; при HOLD/OFFLINE/FAIL — 60 с не опрашиваем (локальные шаблоны) */
const srv = { dead: 0, key: '', list: null, status: 'NA', reason: '' };
async function fromServer(mode, text, ctx) {
  const key = mode + '|' + text.slice(-300) + '|' + ctx.slice(-120);
  if (key === srv.key) return srv.list;
  if (Date.now() < srv.dead) return null;
  const r = await call('/api/suggest', { method: 'POST', body: { mode, text: text.slice(-600), context: ctx.slice(-600) }, timeout: 2500 });
  srv.status = r.cls.status; srv.reason = r.cls.reason; srv.key = key; srv.list = null;
  if (r.cls.status !== 'LIVE') { srv.dead = Date.now() + 60000; srv.key = ''; return null; }
  const a = r.data && (r.data.suggestions || r.data.items || r.data.data?.suggestions);
  if (Array.isArray(a) && a.length) srv.list = a.slice(0, 6).map((x) => (typeof x === 'string' ? { text: x } : { text: String(x.text ?? ''), kind: x.kind, score: typeof x.score === 'number' ? x.score : null })).filter((x) => x.text);
  return srv.list;
}

class NoxSuggest extends HTMLElement {
  #el = null; #on = null; #acc = ''; #tm = 0; #items = []; #fromSrv = false; #rid = 0;
  connectedCallback() {
    this.mode = this.getAttribute('mode') || 'chat'; this.rank = this.getAttribute('layout') === 'rank'; this.useGhost = this.hasAttribute('ghost');
    this.setAttribute('role', 'group'); this.setAttribute('aria-label', 'Советник: подсказки вставляются в поле, не отправляются; Tab принимает черновик');
    this.classList.toggle('sg-rank-on', this.rank);
    this.addEventListener('click', (e) => { const b = e.target.closest('button[data-ins]'); if (b) this.#insert(b.dataset.ins, b.dataset.mode); });
    queueMicrotask(() => this.#bind());
  }
  disconnectedCallback() { this.#el?.removeEventListener('input', this.#on); clearTimeout(this.#tm); this.#el?.removeEventListener('nox:ghost-accepted', this.#accFn); this.#setGhost(''); }
  #accFn = () => { this.#acc = this.#val(); };
  #bind() {
    this.#el = (this.getRootNode().querySelector?.(this.getAttribute('for')) || document.querySelector(this.getAttribute('for')));
    this.#on = () => { this.#draw(); this.#later(); };
    this.#el?.addEventListener('input', this.#on); this.#el?.addEventListener('focus', () => this.#later(0), { once: true });
    this.#el?.addEventListener('nox:ghost-accepted', this.#accFn);
    this.#draw(); this.#later(300);
  }
  #val() { return (this.#el?.value ?? '').toString(); }
  #chat() { return this.closest('nox-chat') || document.querySelector('nox-chat'); }
  #ctx() { const m = this.#chat()?.msgs; if (!Array.isArray(m)) return ''; const a = [...m].reverse().find((x) => x.role === 'assistant' && x.content && !x.pending); return a ? String(a.content) : ''; }
  #slash() { const l = this.#chat()?.slashList?.(); return Array.isArray(l) && l.length ? l : SLASH; }
  /* серверная модель — с задержкой; пока нет ответа, остаются локальные шаблоны (честная метка) */
  #later(ms = 550) {
    clearTimeout(this.#tm); const t = this.#val().trim(); if (t.startsWith('/')) return;
    const id = ++this.#rid;
    this.#tm = setTimeout(async () => {
      const had = this.#fromSrv; let l = null; try { l = await fromServer(this.mode, t, this.#ctx()); } catch { l = null; }
      if (id !== this.#rid || this.#val().trim() !== t) return;
      if (!!l !== had || l) this.#draw(l);
    }, ms);
  }
  /* локальные кандидаты: {t: полный текст для вставки в пустое поле либо хвост-добавка, kind, add}; порядок — правила, не модель */
  #local(t) {
    const hasCtx = !!this.#ctx();
    if (!t) return (hasCtx ? NEXT.chat : (NEXT[this.mode] || NEXT.chat)).map(([x, k]) => ({ text: x, kind: k, add: false }));
    const q = /\?\s*$/.test(t) || QW.test(t);
    const a = { text: ' Раскрой подробнее: причины, варианты, примеры.', kind: 'развернуть', add: true }, b = { text: ' Ответь коротко и по делу, сразу с готовым результатом.', kind: 'ускорить', add: true };
    const c = { text: '\n\nКакие подвопросы, ограничения и критерий «готово» здесь важны? Сформулируй и затем выполни.', kind: 'развернуть', add: true }, d = { text: ' Сделай сразу, без уточнений; в конце — что проверить.', kind: 'ускорить', add: true };
    return q ? [a, b, c, d] : [d, c, a, b];
  }
  #setGhost(s) { if (!this.useGhost) return; this.#chat()?.setSuggestGhost?.(s || ''); }
  #insert(txt, how) {
    const el = this.#el; if (!el) return; const cur = this.#val();
    const v = how === 'replace' ? txt : how === 'add' ? cur + txt : (cur.trim() ? cur.replace(/\s+$/, '') + (how === 'append' ? ' ' : '\n') + txt : txt);
    el.value = v; el.dispatchEvent(new Event('input', { bubbles: true, composed: true })); el.dispatchEvent(new Event('change', { bubbles: true, composed: true }));
    el.focus?.(); const n = el.shadowRoot?.querySelector('textarea,input') || el; try { n.setSelectionRange?.(v.length, v.length); } catch { /* wa-* без selection */ }
  }
  #draw(srvList = srv.list) {
    const raw = this.#val(), t = raw.trim();
    const b = (label, ins, how, cls = '', title = '') => `<button type="button" class="sg-c ${cls}" data-ins="${esc(ins)}" data-mode="${how}" title="${esc(title || 'Вставить в поле (не отправляет): ' + ins)}">${esc(label)}</button>`;
    let h = '', ghost = '';
    this.#fromSrv = false; this.#items = [];
    if (t.startsWith('/')) {
      const q = t.split(/\s/)[0].toLowerCase(), all = this.#slash(), m = all.filter(([c]) => c.startsWith(q) && c !== q);
      h = (m.length ? m : all.filter(([c]) => c === q)).map(([c, d]) => b(c + ' · ' + d, c + ' ', 'replace', 'sg-s')).join('') || '<span class="sg-n">команд с таким началом нет</span>';
      if (m[0] && !t.includes(' ')) ghost = m[0][0].slice(q.length) + ' ';
      this.innerHTML = `<div class="sg-r">${h}</div>`; this.#fin(ghost, false, 'slash'); return;
    }
    h = CHIPS.map(([l, empty, wrap]) => b(l, t ? wrap(t) : empty, 'replace')).join('');
    /* кандидаты: сервер (если пришёл) иначе локальные шаблоны */
    let items; const fromSrv = !!(srvList && srvList.length);
    if (fromSrv) items = srvList.slice(0, 3).map((x) => { const full = x.text; const add = !!t && full.startsWith(t) && full.length > t.length; return { text: add ? full.slice(t.length) : full, kind: x.kind || '', score: x.score, add, full: !t || !add }; });
    else items = this.#local(t).slice(0, 3);
    this.#fromSrv = fromSrv; this.#items = items;
    if (!this.rank) {
      if (!t) h += '<i class="sg-d" aria-hidden="true"></i>' + items.map((x) => b(x.text, x.text, 'replace', 'sg-p')).join('');
      this.innerHTML = `<div class="sg-r">${h}</div><span class="sg-src" title="${fromSrv ? 'ответ POST /api/suggest' : 'сервер подсказок (/api/suggest) не подтверждён — базовые шаблоны'}">${fromSrv ? 'сервер' : 'локально'}</span>`; this.#fin('', fromSrv, 'plain'); return;
    }
    /* ранжированный список: №1 = черновик в поле (Tab) */
    const li = items.map((x, i) => {
      const prev = x.add ? '…' + x.text.trim() : x.text, ins = x.add ? x.text : (t && !x.full ? x.text : x.text), how = x.add ? 'add' : (t ? 'append' : 'replace');
      const sc = typeof x.score === 'number' ? `<span class="sg-sc" title="уверенность, присланная сервером">${Math.round(x.score <= 1 ? x.score * 100 : x.score)}%</span>` : '';
      const tg = `${x.kind ? `<span class="sg-k ${x.kind === 'ускорить' ? 'fast' : 'wide'}" title="${x.kind === 'ускорить' ? 'ускоряет задачу' : 'разворачивает вопрос'}">${esc(x.kind)}</span>` : ''}${sc}${i === 0 ? '<kbd title="Tab в поле ввода принимает этот вариант">Tab</kbd>' : ''}`;
      return `<li class="${i === 0 ? 'top' : ''}"><span class="sg-n0" aria-hidden="true">${i + 1}</span><div class="sg-b"><button type="button" class="sg-it" data-ins="${esc(ins)}" data-mode="${how}" title="Вставить в поле (не отправляет)"><span class="sg-tx">${esc(prev.replace(/\n+/g, ' ⏎ '))}</span></button>${tg ? `<span class="sg-tg">${tg}</span>` : ''}</div></li>`;
    }).join('');
    const src = fromSrv ? '<span class="sg-src ok" title="Ответ отдельной модели-советника: POST /api/suggest">модель · /api/suggest</span>'
      : `<span class="sg-src" title="${esc('Сервер подсказок (/api/suggest) ' + (srv.status === 'NA' ? 'ещё не опрошен' : srv.status + (srv.reason ? ': ' + srv.reason : '')) + '. Показаны локальные шаблоны — это НЕ умная модель.')}"><i class="hold-dot" aria-hidden="true"></i>локально · шаблоны, не модель</span>`;
    this.innerHTML = `<div class="sg-h"><b>Варианты ответа</b><span class="sg-hint">№1 — черновик в поле, Tab принимает</span></div><ol class="sg-rank" aria-label="Три варианта ответа: первый — черновик, Tab принимает">${li}</ol>${src}<div class="sg-r sg-quick" aria-label="Быстрые вставки">${h}</div>`;
    const top = items[0]; this.#fin(top ? (top.add ? top.text : (t ? '\n' + top.text : top.text)) : '', fromSrv, 'rank');
  }
  /* ghost: только если поле — «наше»; после принятия по Tab новый ghost не рисуем, пока пользователь не изменит текст */
  #fin(ghost, fromSrv, kind) {
    if (this.#acc && this.#val() === this.#acc) { this.#setGhost(''); return; }
    this.#acc = ''; this.#setGhost(ghost);
  }
}
if (!customElements.get('nox-suggest')) customElements.define('nox-suggest', NoxSuggest);
export { SLASH };
