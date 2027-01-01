/* <nox-palette> · Ctrl+K. Fuse.js 7 (Apache-2.0) + wa-dialog/wa-input. Палитра 3.0 (W8-38): разделы, команды, миры, локальные данные этого браузера, Атлас; серверная память — при LIVE. Префиксы > @ # / ?. Статус «есть/HOLD» у каждого результата. */
import Fuse from '../../vendor/fuse.mjs';
import { ROUTES } from '../routes.js';
import { WORLDS, setWorld } from '../worlds.js';
import { icon } from '../icons.js';
import { inventory } from '../pages/atlas.js';
import { byId } from '../routes.js';
import { db } from '../lib/db.js';
import { call } from '../api.js';
import { commands as wsCommands, recent as wsRecent } from '../canon.js';
import { ROLES as WROLES } from '../studios/writer-roles.js';
const LSJ = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
/* локальные источники поиска (память/чаты/файлы этого браузера): треды чата, заметки, документы редактора, холсты, книги, схемы, карточки доски, треки */
async function localItems() {
  const go = (h) => () => { location.hash = h; }, out = [], safe = async (f) => { try { return await f(); } catch { return []; } };
  LSJ('nox.chat.threads', []).forEach((t) => out.push({ kind: 'чат', id: 'c-' + t.id, title: t.title || 'Диалог', hay: `диалог чат ${t.project || ''}`, icon: 'messages', status: 'локально', go: () => { const here = location.hash.startsWith('#/chat'); localStorage.setItem('nox.wow.cur', t.id); location.hash = '#/chat'; if (here) location.reload(); } }));
  LSJ('nox.notes', []).forEach((n, i) => out.push({ kind: 'заметка', id: 'n-' + i, title: String(n.t).split('\n')[0].slice(0, 80), hay: n.t, icon: 'notes', status: 'локально', go: go('#/notes') }));
  (await safe(() => db.docs.toArray())).forEach((d) => out.push({ kind: 'документ', id: 'd-' + d.id, title: d.title || 'Без названия', hay: String(d.md || d.text || '').slice(0, 400), icon: 'edit', status: 'локально', go: go('#/editor') }));
  (await safe(() => db.canvases.toArray())).forEach((d) => out.push({ kind: 'холст', id: 'v-' + d.id, title: d.title || 'Без названия', hay: (d.scene?.elements || []).map((e) => e.text || '').join(' ').slice(0, 400), icon: 'wand', status: 'локально', go: go('#/draw') }));
  (await safe(() => db.books.toArray())).forEach((d) => out.push({ kind: 'книга', id: 'b-' + d.id, title: d.title || 'Книга', hay: d.author || '', icon: 'book', status: 'локально', go: go('#/books') }));
  (await safe(() => db.graphs.toArray())).forEach((d) => out.push({ kind: 'схема', id: 'g-' + d.id, title: d.title || 'Схема', hay: (d.graph?.nodes || []).map((n) => Object.values(n.properties || {}).join(' ')).join(' ').slice(0, 400), icon: 'topology-star-ring-3', status: 'локально', go: go('#/constructor') }));
  (await safe(() => db.tracks.toArray())).forEach((d) => out.push({ kind: 'трек', id: 't-' + d.id, title: d.title, hay: 'музыка плейлист', icon: 'music', status: 'локально', go: go('#/music') }));
  const bd = (await safe(() => db.boards.get('main'))) || null; (bd?.cols || []).forEach((c) => c.cards.forEach((k) => out.push({ kind: 'доска · ' + c.title, id: 'k-' + k.id, title: k.title, hay: k.note || '', icon: 'layout-kanban', status: 'локально', go: go('#/board') })));
  return out;
}

/* «раскладка исправляется»: тот же набор клавиш в другой раскладке (ghbdtn ↔ привет) */
const EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`", RU = 'йцукенгшщзхъфывапролджэячсмитьбюё';
const relayout = (t) => [...t.toLowerCase()].map((c) => { const e = EN.indexOf(c); if (e >= 0) return RU[e]; const r = RU.indexOf(c); return r >= 0 ? EN[r] : c; }).join('');
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let INV = []; const invItems = () => INV.map((i) => ({ kind: i.group.toLowerCase(), id: 'a-' + i.slug, title: i.name, hay: `${i.where} ${i.group} ${i.type}`, icon: 'list-check', status: i.status === 'нет' ? 'HOLD' : i.status, go: () => { location.hash = i.route && byId(i.route) && i.status !== 'нет' ? '#/' + i.route : '#/atlas/' + i.slug; } }));
const items = () => [
  ...wsCommands(),
  ...WROLES.map((r) => ({ kind: 'роль Писателя', group: 'Команды', id: 'wr-' + r[0], title: `Писатель · ${r[0]} ${r[2]}`, hay: `писатель роль ${r[0]} ${r[1]} ${r[2]} студия writer`, icon: 'pencil', status: 'рабочее название', go: () => { try { localStorage.setItem('nox.writer.pick', JSON.stringify(r[0])); } catch { /* */ } if (/^#\/(writer|studio\/writer)/.test(location.hash)) document.dispatchEvent(new CustomEvent('nox:writer-role', { detail: r[0] })); else location.hash = '#/writer'; } })),
  { kind: 'рабочее место', group: 'Команды', id: 'ws-say', title: 'Озвучить выделенный текст', hay: 'озвучить прочитать вслух голос tts выделенное', icon: 'microphone', status: window.__noxSel ? 'готов' : 'выделите текст до Ctrl+K', go: () => { const t = (window.__noxSel || '').trim(); if (t && 'speechSynthesis' in window) { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = 'ru-RU'; speechSynthesis.speak(u); } } },
  ...invItems(),
  ...ROUTES.filter((r) => r.id !== 'search' && r.id !== 'p').map((r) => ({ kind: 'раздел', id: r.id, title: r.title, hay: `${r.title} ${r.label} ${r.pkg || ''} ${r.next || ''}${r.id === 'consilium' ? ' консорциум consortium совет' : ''}`, icon: r.icon, status: r.page ? 'готов каркас' : 'HOLD', go: () => { location.hash = '#/' + r.id; } })),
  ...WORLDS.map((w) => ({ kind: 'мир', id: 'w-' + w.id, title: 'Мир: ' + w.name, hay: `мир тема ${w.name} ${w.note}`, icon: 'color-swatch', status: 'готов', go: () => setWorld(w.id) }))
];

/* W8-38: источники префиксов @ (персоны), # (проекты), / (команды чата) */
const PERS = (q) => (INV.find((i) => i.slug?.startsWith('persona-hub'))?.name.match(/\(([^)]+)\)/)?.[1].split(',').map((x) => x.trim()) || ['Кайрен Восс', 'Адриан Мерроу', 'Леон Ардис', 'Элина Вейл', 'Кассиен Вейр']).filter((n) => !q || n.toLowerCase().includes(q.toLowerCase())).map((n) => ({ kind: 'персона', id: 'ps-' + n, title: n, hay: 'персона профиль Persona Hub', icon: 'users-group', status: 'локально', go: () => { location.hash = '#/persona'; } }));
let PROJS = []; import('../mem/store.js').then((m) => m.mdb.projects.toArray().then((a) => { PROJS = a; })).catch(() => {}); document.addEventListener('nox:route-ready', () => import('../mem/store.js').then((m) => m.mdb.projects.toArray().then((a) => { PROJS = a; })).catch(() => {}));
const PROJ = (q) => PROJS.filter((p) => !q || p.name.toLowerCase().includes(q.toLowerCase())).slice(0, 8).map((p) => ({ kind: 'проект', id: 'pj-' + p.id, title: p.name, hay: p.instructions || 'проект', icon: 'folders', status: 'локально', go: () => { location.hash = '#/projects'; } }));
const SLASH = (t) => { let L = []; try { L = JSON.parse(sessionStorage.getItem('nox.p1b.slash') || '[]'); } catch { /* пусто */ } const cur = document.querySelector('nox-chat'); if (cur?.slashList) { try { L = cur.slashList(); sessionStorage.setItem('nox.p1b.slash', JSON.stringify(L)); } catch { /* ок */ } }
  const run = (c) => () => { localStorage.setItem('nox.chat.draft', c); location.hash = '#/chat'; }, low = t.toLowerCase(), out = L.filter(([c, l]) => !low || (c + ' ' + l).toLowerCase().includes(low)).map(([c, l]) => ({ kind: 'команда чата', id: 'sl-' + c, title: c, hay: l, icon: 'terminal', status: 'в ввод чата', go: run(c + ' ') }));
  return out.length ? out : t ? [{ kind: 'команда чата', id: 'sl-x', title: '/' + t.replace(/^\//, ''), hay: 'список команд появится после первого открытия чата', icon: 'terminal', status: 'в ввод чата', go: run('/' + t.replace(/^\//, '')) }] : []; };
/* чипы-фильтры (ref20): группа результатов; пусто — всё */
const CHIPS = [['', 'Всё'], ['Разделы', 'Разделы'], ['Команды', 'Команды'], ['Мой контент', 'Мой контент'], ['Миры', 'Миры']];
export class NoxPalette extends HTMLElement {
  #fuse; #act = false; #list = []; #sel = 0; #d; #q; #ul; #srv = []; #t = 0; #seq = 0; #chip = '';
  connectedCallback() {
    this.innerHTML = `<wa-dialog label="Поиск и команды" light-dismiss id="pd"><wa-input id="pq" placeholder="Раздел, мир, команда…" autocomplete="off" with-clear></wa-input>
      <div class="pal-chips" role="group" aria-label="Фильтр результатов">${CHIPS.map(([g, t], i) => `<button type="button" data-g="${g}" aria-pressed="${!i}">${t}</button>`).join('')}</div>
      <div class="pal-wrap"><ul id="pl" role="listbox" aria-label="Результаты"></ul><div id="pv" class="pal-pv" aria-live="polite"></div></div><div class="pal-foot"><kbd>↑↓</kbd> выбор · <kbd>Enter</kbd> открыть · <kbd>Tab</kbd> действия · <kbd>Ctrl+D</kbd> в избранное · <kbd>Esc</kbd> закрыть &nbsp;|&nbsp; <kbd>&gt;</kbd> команды · <kbd>@</kbd> персоны · <kbd>#</kbd> проекты и разделы · <kbd>/</kbd> команды чата · <kbd>?</kbd> спросить NOX &nbsp;|&nbsp; чаты, заметки, документы, холсты, книги, схемы, доска, треки — этого браузера; память сервера — если отвечает</div></wa-dialog>`;
    this.insertAdjacentHTML('afterbegin', '<style>nox-palette wa-dialog::part(dialog){margin:auto;background:linear-gradient(180deg,rgba(24,17,12,.66),rgba(10,8,7,.8));border:1px solid rgba(255,220,170,.32);border-radius:0;box-shadow:0 24px 80px #000a,inset 0 1px 0 rgba(255,240,214,.16);color:#f1e4d0}nox-palette wa-dialog::part(header),nox-palette wa-dialog::part(body){background:transparent}nox-palette wa-input::part(base){background:rgba(8,6,5,.55);border-radius:0}nox-palette li.grp{display:block;min-height:0;padding:8px 10px 2px;font:600 10px var(--nox-font-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--nox-bronze,#c6833c);cursor:default;background:none!important}nox-palette .pal-pv{margin-top:10px;padding:10px 12px;border:1px solid rgba(198,131,60,.35);border-radius:10px;font-size:13px;min-height:64px}nox-palette .pv-t{color:var(--nox-text-dim);margin:4px 0}nox-palette .pal-wrap{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:12px;align-items:start}nox-palette .pal-wrap .pal-pv{margin-top:0;position:sticky;top:0}nox-palette kbd{font:600 10px var(--nox-font-mono);border:1px solid rgba(198,131,60,.45);border-radius:4px;padding:0 4px}nox-palette .pal-acts{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}nox-palette .pal-acts b{border:1px solid currentColor;border-radius:6px;padding:1px 7px;font-weight:600}nox-palette wa-dialog{--width:min(960px,94vw)}nox-palette #pl{max-height:min(48vh,440px);overflow:auto;margin:0}nox-palette .pal-chips{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}nox-palette .pal-chips button{min-height:32px;padding:0 14px;border-radius:999px;border:1px solid rgba(255,220,170,.3);background:rgba(255,220,170,.06);color:inherit;font:inherit;font-size:12px;cursor:pointer}nox-palette .pal-chips button[aria-pressed="true"]{background:#a9661f;border-color:#e0a04a;color:#140e0a}@media(max-width:759px){nox-palette .pal-wrap{grid-template-columns:1fr}nox-palette .pal-wrap .pal-pv{display:none}}</style>');
    this.#d = this.querySelector('#pd'); this.#q = this.querySelector('#pq'); this.#ul = this.querySelector('#pl');
    const mk = () => new Fuse(items(), { keys: ['title', 'hay'], threshold: .38, ignoreLocation: true }); this.#fuse = mk(); inventory().then((d) => { INV = d?.items || []; this.#fuse = mk(); });
    document.addEventListener('nox:palette', () => this.open());
    addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); this.open(); } });
    this.#q.addEventListener('input', () => this.#render());
    this.#q.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { this.#sel = Math.min(this.#list.length - 1, this.#sel + 1); this.#mark(); e.preventDefault(); }
      else if (e.key === 'ArrowUp') { this.#sel = Math.max(0, this.#sel - 1); this.#mark(); e.preventDefault(); }
      else if (e.key === 'Tab') { e.preventDefault(); this.#act = !this.#act; this.#prev(); }
      else if (this.#act && !e.ctrlKey && !e.metaKey && ['c', 'f'].includes(e.key.toLowerCase()) && !this.#q.value.startsWith('?')) { e.preventDefault(); this.#action(e.key.toLowerCase()); }
      else if (e.key === 'Enter') { this.#run(this.#sel); e.preventDefault(); }
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'd') { e.preventDefault(); const it = this.#list[this.#sel], id = it && (it.kind === 'раздел' ? it.id : it.id.startsWith('rc-') ? it.id.slice(3) : ''); if (id && byId(id)) { const f = LSJ('nox.fav', []); if (!f.includes(id)) localStorage.setItem('nox.fav', JSON.stringify([...f, id])); import('./nox-consent.js').then((m) => m.NoxConsent.toastUndo('«' + it.title + '» в избранном', () => localStorage.setItem('nox.fav', JSON.stringify(LSJ('nox.fav', []).filter((x) => x !== id))))); } }
    });
    this.querySelector('.pal-chips').addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; this.#chip = b.dataset.g; this.#chips(); this.#render(); this.#q.focus(); });
    this.#ul.addEventListener('click', (e) => { const li = e.target.closest('li'); if (li) this.#run(+li.dataset.i); });
  }
  async open() { window.__noxSel = String(getSelection() || ''); this.#d.open = true; this.#q.value = ''; this.#srv = []; this.#chip = ''; this.#chips(); this.#render(); setTimeout(() => this.#q.focus(), 60);
    const loc = await localItems(); this.#fuse = new Fuse([...items(), ...loc], { keys: ['title', 'hay'], threshold: .36, ignoreLocation: true }); if (this.#q.value) this.#render(); }
  #chips() { this.querySelectorAll('.pal-chips button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.g === this.#chip))); }
  #server(q) { clearTimeout(this.#t); this.#srv = []; if (q.length < 2) return; const my = ++this.#seq; this.#t = setTimeout(async () => { const r = await call('/memory/api', { method: 'POST', body: { op: 'search', query: q }, timeout: 4000 }); if (my !== this.#seq) return;
      const d = r.cls.status === 'LIVE' ? (r.data?.data ?? r.data) : null, arr = Array.isArray(d) ? d : d?.results || d?.items || d?.facts;
      this.#srv = Array.isArray(arr) && arr.length ? arr.slice(0, 6).map((x, i) => ({ kind: 'память', id: 'm-' + i, title: String(typeof x === 'object' ? x.text || x.fact || x.title || JSON.stringify(x) : x).slice(0, 110), icon: 'database', status: 'сервер', go: () => { location.hash = '#/memory'; } })) : [{ kind: 'память', id: 'm-none', title: r.cls.status === 'LIVE' ? 'память сервера: совпадений нет' : 'память сервера недоступна: ' + r.cls.status, icon: 'database', status: 'HOLD', go: () => { location.hash = '#/memory'; } }];
      this.#render(true); }, 350); }
  /* Ctrl+K 2.0 (W1-03): группы, префиксы (> команды · # разделы · @ данные · ? память), превью и действие «в избранное» (Ctrl+D) */
  #render(keep) {
    let q = (this.#q.value || '').trim(); const px = ['>', '#', '@', '?', '/'].includes(q[0]) ? q[0] : ''; const raw = q.slice(1); if (px) q = q.slice(1).trim(); this.#act = this.#act && !px; if (!keep) this.#server(q);
    const G = (it) => it.group || (/^(раздел)$/.test(it.kind) ? 'Разделы' : it.kind === 'недавнее' ? 'Недавнее' : it.kind === 'память' ? 'Память (сервер)' : it.kind === 'персона' ? 'Персоны' : it.kind === 'проект' ? 'Проекты' : it.kind === 'команда чата' ? 'Команды чата' : it.kind === 'мир' ? 'Миры' : /^(чат|заметка|документ|холст|книга|схема|трек|доска)/.test(it.kind) ? 'Мой контент' : it.id.startsWith('ws-') || it.id.startsWith('cmd') ? 'Команды' : 'Прочее');
    const only = { '>': ['Команды', 'Миры'], '#': ['Проекты', 'Разделы', 'Прочее'], '@': ['Персоны'], '/': ['Команды чата'], '?': ['Спросить NOX'] }[px];
    if (px === '?') { const t = raw.trim(); this.#list = t ? [{ kind: 'вопрос', id: 'ask', title: 'Спросить NOX: ' + t, hay: t, icon: 'messages', status: 'в ввод чата', go: () => { localStorage.setItem('nox.chat.draft', t); location.hash = '#/chat'; } }] : []; this.#ul.innerHTML = this.#list.length ? `<li class="grp" role="presentation">Спросить NOX</li><li role="option" data-i="0"><span class="pi">${icon('messages', 16)}</span><span class="pt">${esc(this.#list[0].title)}</span><span class="pk">вопрос</span><span class="ps">в ввод чата</span></li>` : '<li class="none">введите вопрос после «?» — Enter положит его в ввод чата (ничего не отправляется)</li>'; this.#sel = 0; this.#mark(); return; }
    /* обе раскладки сравниваются по оценке Fuse; исправленная берётся, только если она заметно точнее */
    let found = [], fixed = '';
    if (q) { const scored = (t) => this.#fuse.search(t, { limit: 40 }); const a = scored(q), alt = relayout(q), b = alt !== q.toLowerCase() ? scored(alt) : [];
      const best = (x, t) => x.some((r) => r.item.title.toLowerCase().includes(t.toLowerCase())) ? 2 : x.length ? 1 : 0;
      found = a; if (b.length && best(b, alt) > best(a, q)) { found = b; fixed = alt; } }
    const rc = () => wsRecent().slice(0, 5).map((r) => { const R = byId(r.id); return R && { kind: 'недавнее', id: 'rc-' + r.id, title: R.title, icon: R.icon, status: 'готов', hay: 'Недавно открывали', go: () => { location.hash = '#/' + r.id; } }; }).filter(Boolean);
    const own = q ? found.map((r) => r.item) : [...rc(), ...items().filter((x) => x.id.startsWith('consilium') || x.id.startsWith('ws-') || !x.id.startsWith('a-'))];
    const extra = px === '@' ? PERS(q) : px === '/' ? SLASH(raw.trim()) : px === '#' ? PROJ(q) : [];
    const pool = [...(this.#chip ? own : own.slice(0, 40)), ...extra, ...this.#srv].filter((it) => (!only || only.includes(G(it))) && (!this.#chip || G(it) === this.#chip)), order = ['Недавнее', 'Команды', 'Команды чата', 'Персоны', 'Проекты', 'Разделы', 'Мой контент', 'Миры', 'Память (сервер)', 'Прочее'], by = {};
    pool.forEach((it) => (by[G(it)] ||= []).push(it)); this.#list = []; let h = '';
    order.forEach((g) => { const a = (by[g] || []).slice(0, this.#chip ? 30 : q ? 6 : 5); if (!a.length) return; h += `<li class="grp" role="presentation">${g}</li>`;
      a.forEach((it) => { h += `<li role="option" data-i="${this.#list.length}"><span class="pi">${icon(it.icon, 16)}</span><span class="pt">${esc(it.title)}</span><span class="pk">${esc(it.kind)}</span><span class="ps ${it.status === 'HOLD' ? 'hold' : ''}">${esc(it.status)}</span></li>`; this.#list.push(it); }); });
    /* свободный запрос без префикса всегда можно передать каскаду */
    if (q && !px) { const t = q; h += `<li class="grp" role="presentation">Спросить NOX</li><li role="option" data-i="${this.#list.length}"><span class="pi">${icon('messages', 16)}</span><span class="pt">Спросить NOX: ${esc(t)}</span><span class="pk">вопрос</span><span class="ps">в ввод чата</span></li>`; this.#list.push({ kind: 'вопрос', id: 'ask', title: 'Спросить NOX: ' + t, hay: t, icon: 'messages', status: 'в ввод чата', go: () => { localStorage.setItem('nox.chat.draft', t); location.hash = '#/chat'; } }); }
    if (fixed && h) h = `<li class="grp" role="presentation">раскладка исправлена: ${esc(fixed)}</li>` + h;
    this.#ul.innerHTML = h || '<li class="none">ничего не найдено</li>'; if (!keep) this.#sel = 0; this.#mark();
  }
  #prev() { const it = this.#list[this.#sel], p = this.querySelector('#pv'); if (!p) return; if (!it) { p.innerHTML = ''; return; }
    p.innerHTML = `<b>${esc(it.title)}</b> <span class="pk">${esc(it.kind)} · ${esc(it.status)}</span><div class="pv-t">${esc(String(it.hay || 'нет описания').slice(0, 160))}</div><div class="pk">Enter открыть${it.id.startsWith('a-') || it.kind === 'раздел' ? ' · Ctrl+D в избранное' : ''} · Tab — действия</div>${this.#act ? '<div class="pal-acts" role="group" aria-label="Действия над результатом"><b>Enter</b> открыть <b>C</b> копировать nox://-ссылку <b>F</b> в избранное <b>Tab</b> назад</div>' : ''}`; }
  #mark() { [...this.#ul.querySelectorAll('li[data-i]')].forEach((li) => { const on = +li.dataset.i === this.#sel; li.setAttribute('aria-selected', String(on)); if (on) li.scrollIntoView({ block: 'nearest' }); }); this.#prev(); }
  #action(k) { const it = this.#list[this.#sel]; if (!it) return; const ref = it.kind === 'раздел' ? 'nox://route/' + it.id : 'nox://' + it.kind.replace(/\s+/g, '-') + '/' + encodeURIComponent(it.id);
    if (k === 'c') { navigator.clipboard?.writeText(ref).catch(() => {}); this.querySelector('#pv').insertAdjacentHTML('beforeend', `<div class="pk" role="status">Скопировано: ${esc(ref)}</div>`); }
    else { const id = it.kind === 'раздел' ? it.id : it.id.startsWith('rc-') ? it.id.slice(3) : ''; if (id && byId(id)) { const f = LSJ('nox.fav', []); if (!f.includes(id)) localStorage.setItem('nox.fav', JSON.stringify([...f, id])); this.querySelector('#pv').insertAdjacentHTML('beforeend', '<div class="pk" role="status">Добавлено в избранное</div>'); } else this.querySelector('#pv').insertAdjacentHTML('beforeend', '<div class="pk" role="status">В избранное можно только разделы</div>'); } }
  #run(i) { const it = this.#list[i]; if (!it) return; this.#d.open = false; it.go(); }
}
customElements.define('nox-palette', NoxPalette);
