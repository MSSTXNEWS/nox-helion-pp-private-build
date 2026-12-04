/* <nox-palette> · Ctrl+K. Fuse.js 7 (Apache-2.0) + wa-dialog/wa-input. ЗАГЛУШКА по охвату (T09): пока ищет только разделы (все ROUTES)
   и быстрые действия; память/чаты/файлы/действия — для проверяющего (источники данных появятся с бэкендом). Статус «есть/HOLD» у каждого результата. */
import Fuse from '../../vendor/fuse.mjs';
import { ROUTES } from '../routes.js';
import { WORLDS, setWorld } from '../worlds.js';
import { icon } from '../icons.js';
import { inventory } from '../pages/atlas.js';
import { byId } from '../routes.js';
import { db } from '../lib/db.js';
import { call } from '../api.js';
import { commands as wsCommands, recent as wsRecent } from '../canon.js';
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

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let INV = []; const invItems = () => INV.map((i) => ({ kind: i.group.toLowerCase(), id: 'a-' + i.slug, title: i.name, hay: `${i.where} ${i.group} ${i.type}`, icon: 'list-check', status: i.status === 'нет' ? 'HOLD' : i.status, go: () => { location.hash = i.route && byId(i.route) && i.status !== 'нет' ? '#/' + i.route : '#/atlas/' + i.slug; } }));
import { ACTIONS as WOW } from '../wow-fx.js';
const items = () => [
  ...wsCommands(),
  ...WOW.map((a) => ({ kind: 'действие', id: a.id, title: a.title(), hay: a.hay, icon: a.icon, status: 'готов', go: a.run })),
  ...invItems(),
  ...ROUTES.filter((r) => r.id !== 'search').map((r) => ({ kind: 'раздел', id: r.id, title: r.title, hay: `${r.title} ${r.label} ${r.pkg || ''} ${r.next || ''}`, icon: r.icon, status: r.page ? 'готов каркас' : 'HOLD', go: () => { location.hash = '#/' + r.id; } })),
  ...WORLDS.map((w) => ({ kind: 'мир', id: 'w-' + w.id, title: 'Мир: ' + w.name, hay: `мир тема ${w.name} ${w.note}`, icon: 'color-swatch', status: 'готов', go: () => setWorld(w.id) }))
];
export class NoxPalette extends HTMLElement {
  #fuse; #list = []; #sel = 0; #d; #q; #ul; #srv = []; #t = 0; #seq = 0;
  connectedCallback() {
    this.innerHTML = `<wa-dialog label="Поиск и команды" light-dismiss id="pd"><wa-input id="pq" placeholder="Раздел, мир, команда…" autocomplete="off" with-clear></wa-input>
      <ul id="pl" role="listbox" aria-label="Результаты"></ul><div class="pal-foot">↑↓ выбрать · Enter открыть · Esc закрыть · чаты, заметки, документы, холсты, книги, схемы, доска, треки — этого браузера; память сервера — если отвечает</div></wa-dialog>`;
    this.#d = this.querySelector('#pd'); this.#q = this.querySelector('#pq'); this.#ul = this.querySelector('#pl');
    const mk = () => new Fuse(items(), { keys: ['title', 'hay'], threshold: .38, ignoreLocation: true }); this.#fuse = mk(); inventory().then((d) => { INV = d?.items || []; this.#fuse = mk(); });
    document.addEventListener('nox:palette', () => this.open());
    addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); this.open(); } });
    this.#q.addEventListener('input', () => this.#render());
    this.#q.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { this.#sel = Math.min(this.#list.length - 1, this.#sel + 1); this.#mark(); e.preventDefault(); }
      else if (e.key === 'ArrowUp') { this.#sel = Math.max(0, this.#sel - 1); this.#mark(); e.preventDefault(); }
      else if (e.key === 'Enter') { this.#run(this.#sel); e.preventDefault(); }
    });
    this.#ul.addEventListener('click', (e) => { const li = e.target.closest('li'); if (li) this.#run(+li.dataset.i); });
  }
  async open() { this.#d.open = true; this.#q.value = ''; this.#srv = []; this.#render(); setTimeout(() => this.#q.focus(), 60);
    const loc = await localItems(); this.#fuse = new Fuse([...items(), ...loc], { keys: ['title', 'hay'], threshold: .36, ignoreLocation: true }); if (this.#q.value) this.#render(); }
  #server(q) { clearTimeout(this.#t); this.#srv = []; if (q.length < 2) return; const my = ++this.#seq; this.#t = setTimeout(async () => { const r = await call('/memory/api', { method: 'POST', body: { op: 'search', query: q }, timeout: 4000 }); if (my !== this.#seq) return;
      const d = r.cls.status === 'LIVE' ? (r.data?.data ?? r.data) : null, arr = Array.isArray(d) ? d : d?.results || d?.items || d?.facts;
      this.#srv = Array.isArray(arr) && arr.length ? arr.slice(0, 6).map((x, i) => ({ kind: 'память', id: 'm-' + i, title: String(typeof x === 'object' ? x.text || x.fact || x.title || JSON.stringify(x) : x).slice(0, 110), icon: 'database', status: 'сервер', go: () => { location.hash = '#/memory'; } })) : [{ kind: 'память', id: 'm-none', title: r.cls.status === 'LIVE' ? 'память сервера: совпадений нет' : 'память сервера недоступна: ' + r.cls.status, icon: 'database', status: 'HOLD', go: () => { location.hash = '#/memory'; } }];
      this.#render(true); }, 350); }
  #render(keep) {
    const q = (this.#q.value || '').trim(); if (!keep) this.#server(q); const own = q ? this.#fuse.search(q).map((r) => r.item) : [...wsRecent().slice(0, 5).map((r) => { const R = byId(r.id); return { kind: 'недавнее', id: 'rc-' + r.id, title: R.title, icon: R.icon, status: 'готов', go: () => { location.hash = '#/' + r.id; } }; }), ...items().filter((x) => x.id.startsWith('consilium') || x.id.startsWith('ws-') || !x.id.startsWith('a-'))]; this.#list = [...own.slice(0, 12), ...this.#srv]; if (!keep) this.#sel = 0;
    this.#ul.innerHTML = this.#list.length ? this.#list.map((it, i) => `<li role="option" data-i="${i}"><span class="pi">${icon(it.icon, 16)}</span><span class="pt">${esc(it.title)}</span><span class="pk">${it.kind}</span><span class="ps ${it.status === 'HOLD' ? 'hold' : ''}">${it.status}</span></li>`).join('') : '<li class="none">ничего не найдено</li>';
    this.#mark();
  }
  #mark() { [...this.#ul.children].forEach((li, i) => li.setAttribute('aria-selected', String(i === this.#sel))); }
  #run(i) { const it = this.#list[i]; if (!it) return; this.#d.open = false; it.go(); }
}
customElements.define('nox-palette', NoxPalette);
