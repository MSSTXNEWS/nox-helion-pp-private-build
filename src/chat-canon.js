/* Окна инструментов чата «Резонанс» (WEB 03, 13, 24, 26, 31, 33, 60, 66, 72): плавающие панели поверх <nox-chat>,
   ядро чата и пять колонок не меняются. Только данные этого браузера. */
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, S = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет места */ } };
const h = (t, a = {}, ...c) => { const e = document.createElement(t); for (const k in a) k.startsWith('on') ? (e[k] = a[k]) : e.setAttribute(k, a[k]); e.append(...c.filter((x) => x != null && x !== false)); return e; };
const btn = (t, fn, a = {}) => h('button', { type: 'button', onclick: fn, ...a }, t), none = (t = 'Нет данных') => h('p', { class: 'cw-muted' }, t);
const V = '../vendor/';
const cyLib = () => window.cytoscape ? Promise.resolve(window.cytoscape) : new Promise((ok, no) => { const s = document.createElement('script'); s.src = new URL(V + 'cytoscape/cytoscape.min.js', import.meta.url).href; s.onload = () => ok(window.cytoscape); s.onerror = () => no(new Error('cytoscape не загрузился')); document.head.append(s); });
const CSS = `.cw{position:fixed;z-index:60;display:flex;flex-direction:column;background:rgba(22,14,10,.97);color:#f3e9dc;border:1px solid rgba(232,162,84,.45);box-shadow:0 14px 40px rgba(0,0,0,.55);resize:both;overflow:hidden;min-width:240px;min-height:150px;max-width:96vw;max-height:84vh;font-size:13px}
.cw>header{display:flex;justify-content:space-between;align-items:center;padding:6px 10px;border-bottom:1px solid rgba(232,162,84,.25);cursor:move;touch-action:none;font-weight:600;flex:none}
.cw>div{flex:1;min-height:0;overflow:auto;padding:10px;display:flex;flex-direction:column;gap:8px}.cw>div>*{flex:none}
.cw button,.cw select,.cw input,.cw textarea,.cw-menu button{background:#1d1411;color:#f3e9dc;border:1px solid rgba(222,170,110,.28);border-radius:8px;padding:5px 9px;font:inherit;min-width:0}
.cw textarea{resize:vertical}.cw .cw-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.cw-muted{color:#a8927c;margin:0}
.cw-item{display:flex;gap:6px;justify-content:space-between;align-items:center;border-bottom:1px solid rgba(222,170,110,.18);padding-bottom:4px;overflow-wrap:anywhere}
.cw .cw-graph{flex:1;min-height:240px}.cw-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px}.cw-grid figure{margin:0;overflow-wrap:anywhere}.cw-grid img,.cw-grid video{width:100%;aspect-ratio:1;object-fit:cover}.cw-grid audio{width:100%}
.cw-menu{position:fixed;z-index:61;display:flex;flex-direction:column;gap:4px;padding:8px;background:#160e0a!important;border:1px solid rgba(232,162,84,.45);max-height:70vh;overflow:auto}
nox-chat .col-chat:has(deep-chat) .composer > .d1-att:not([hidden]){display:flex!important;flex-wrap:wrap;gap:6px;max-height:160px;overflow:auto}
@media (max-width:700px){.cw{left:2vw!important;width:96vw!important;top:auto!important;bottom:64px;height:56vh}}`;
const STOP = new Set('и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня еще нет о из ему теперь когда даже ну ли если уже или ни быть был него до вас нибудь уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой ним этом это эта эти the and for that with this from you are was'.split(' '));
export function terms(msgs, n = 24) { const m = new Map(); msgs.forEach((x, i) => (String(x.content || '').toLowerCase().match(/[a-zа-яё]{4,}/g) || []).forEach((w) => { if (STOP.has(w)) return; const e = m.get(w) || { w, n: 0, at: new Set() }; e.n++; e.at.add(i); m.set(w, e); })); return [...m.values()].sort((a, b) => b.n - a.n).slice(0, n).map((e) => ({ w: e.w, n: e.n, at: [...e.at] })); }

export function canon(el, chat, sig) {
  if (chat.pane) return; const doc = document, $ = (s) => chat.querySelector(s), inp = $('#inp'); if (!inp) return;
  if (!doc.getElementById('cw-css')) doc.head.append(h('style', { id: 'cw-css' }, CSS));
  const wins = new Map(), timers = new Set(), openedAt = Date.now(); let menu = null;
  /* видимая лента — Deep Chat (shadow DOM): сопоставляем его пузыри с chat.msgs, как это делает #syncDeep */
  const dc = () => chat.dc, root = () => dc()?.shadowRoot;
  const bubbles = () => { const r = root(); if (!r) return []; const els = [...r.querySelectorAll('.outer-message-container')], idx = chat.msgs.map((m, i) => (m.content ? i : -1)).filter((i) => i >= 0), off = els.length - idx.length; return off < 0 ? els.map((e, k) => ({ el: e, i: idx[k] })) : idx.map((i, k) => ({ el: els[k + off], i })); };
  const field = () => root()?.querySelector('#text-input'), getText = () => { const f = field(); return !f || f.classList.contains('text-input-placeholder') ? '' : f.innerText.replace(/\n$/, ''); };
  const setText = (t) => { const f = field(); if (!f) return; f.classList.remove('text-input-placeholder'); f.textContent = t; f.dispatchEvent(new InputEvent('input', { bubbles: true })); };
  /* скрытое поле ядра (#inp) наполняют цитата, правка, вложения и черновики — показываем это в видимом поле */
  inp.addEventListener('input', () => { setText(inp.value); }, { signal: sig });
  const show = (i) => { const b = bubbles().find((x) => x.i === i); if (!b) return; b.el.scrollIntoView({ block: 'center' }); b.el.style.outline = '2px solid #e8a254'; setTimeout(() => { b.el.style.outline = ''; }, 1800); };
  /* действия с сообщением (WEB 02/93): нажатие на пузырь показывает ту же панель, что была в ленте ядра */
  let hooked = null;
  const hook = async () => { const r = root(); if (!r || r === hooked) return; hooked = r; const { actionBar } = await import('./chat-extras.js');
    r.append(h('style', {}, '.acts{display:flex;flex-wrap:wrap;gap:4px;margin:4px 40px;justify-content:flex-start}.acts button{background:#1d1411;color:#f3e9dc;border:1px solid rgba(222,170,110,.3);border-radius:8px;padding:4px 7px;cursor:pointer}.acts svg{width:16px;height:16px;display:block}.outer-message-container{cursor:pointer}'));
    r.addEventListener('click', (e) => { if (e.target.closest('button,a,.acts') || String(root().getSelection?.() || '')) return; const el_ = e.target.closest('.outer-message-container'); if (!el_ || chat.busy) return; const hit = bubbles().find((x) => x.el === el_); const old = el_.querySelector(':scope > .acts'); r.querySelectorAll('.acts').forEach((x) => x.remove()); if (hit && !old) el_.append(actionBar(chat.msgs[hit.i], hit.i, chat)); }, { signal: sig }); };
  const close = (id) => { const w = wins.get(id); if (!w) return; w.off?.(); w.el.remove(); wins.delete(id); };
  function open(id, pos) {
    if (wins.has(id)) return wins.get(id);
    const [title, build] = TOOLS[id], body = h('div'), head = h('header', {}, title, btn('×', () => close(id), { 'aria-label': 'Закрыть окно' }));
    const n = wins.size, el_ = h('section', { class: 'cw', role: 'dialog', 'aria-label': title, 'data-cw': id }, head, body);
    Object.assign(el_.style, { left: (pos?.x ?? 240 + n * 36) + 'px', top: (pos?.y ?? 90 + n * 36) + 'px', width: (pos?.w ?? 380) + 'px', height: (pos?.h ?? 360) + 'px' });
    head.onpointerdown = (e) => { if (e.target.closest('button')) return; const r = el_.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top; head.setPointerCapture(e.pointerId); head.onpointermove = (m) => { el_.style.left = Math.max(0, Math.min(innerWidth - 80, m.clientX - dx)) + 'px'; el_.style.top = Math.max(0, Math.min(innerHeight - 40, m.clientY - dy)) + 'px'; }; head.onpointerup = () => { head.onpointermove = null; }; };
    doc.body.append(el_); const w = { el: el_, body }; wins.set(id, w); w.off = build(body); return w;
  }
  const tick = (ms, fn) => { fn(); const t = setInterval(fn, ms); timers.add(t); return () => { clearInterval(t); timers.delete(t); }; };
  const TOOLS = {
    /* WEB 03 */
    editor: ['Редактор запроса', (b) => { const t = h('textarea', { 'aria-label': 'Текст запроса', rows: '10' }), c = h('span', { class: 'cw-muted' }); t.value = getText();
      const count = () => { c.textContent = t.value.length + ' знаков · ' + (t.value.match(/\S+/g) || []).length + ' слов'; };
      t.oninput = () => { setText(t.value); count(); }; const off = tick(500, () => { if (doc.activeElement !== t && t.value !== getText()) { t.value = getText(); count(); } }); count(); b.append(t, h('div', { class: 'cw-row' }, btn('Отправить', () => { const v = t.value.trim(); if (!v || chat.busy) return; dc().submitUserMessage({ text: v }); t.value = ''; setText(''); count(); }), btn('Очистить', () => { t.value = ''; t.oninput(); }), c)); return off; }],
    /* WEB 13 */
    topics: ['Карта темы разговора', (b) => { const box = h('div', { class: 'cw-graph' }), note = h('p', { class: 'cw-muted' }); b.append(note, box); let cy, last = '';
      const off = tick(1500, async () => { const key = chat.cid + ':' + chat.msgs.length; if (key === last) return; last = key; const ts = terms(chat.msgs); note.textContent = ts.length ? 'Слова диалога и их соседство в сообщениях. Нажмите слово, чтобы перейти к сообщению.' : 'Нет данных — в диалоге пока нет текста';
        const cytoscape = await cyLib(); cy?.destroy(); const nodes = ts.map((t) => ({ data: { id: t.w, s: 16 + t.n * 6 } })), edges = [];
        ts.forEach((a, i) => ts.slice(i + 1).forEach((z) => { const both = a.at.filter((x) => z.at.includes(x)).length; if (both) edges.push({ data: { source: a.w, target: z.w, w: Math.min(6, both) } }); }));
        cy = cytoscape({ container: box, elements: [...nodes, ...edges.sort((x, y) => y.data.w - x.data.w).slice(0, 60)], layout: { name: 'concentric', concentric: (n) => n.data('s'), minNodeSpacing: 22 }, style: [{ selector: 'node', style: { label: 'data(id)', width: 'data(s)', height: 'data(s)', 'background-color': '#c78a4a', color: '#f3e9dc', 'font-size': 11 } }, { selector: 'edge', style: { width: 'data(w)', 'line-color': '#4a3222' } }] });
        b.cy = cy; cy.on('tap', 'node', (e) => { const t = ts.find((x) => x.w === e.target.id()); t.k = ((t.k ?? -1) + 1) % t.at.length; show(t.at[t.k]); }); });
      return () => { off(); cy?.destroy(); }; }],
    /* WEB 26 */
    chains: ['Цепочки команд', (b) => { const key = 'nox.chat.chains', name = h('input', { placeholder: 'Название цепочки', 'aria-label': 'Название цепочки' }), steps = h('textarea', { placeholder: 'Шаги: по одному в строке. {вход} — текст из поля чата', 'aria-label': 'Шаги цепочки', rows: '4' }), list = h('div'), st = h('p', { class: 'cw-muted', role: 'status' }); let run = null;
      const fill = (t, x) => t.split('{вход}').join(x);
      const auto = async (c) => { const src = getText(); run = { stop: false }; const me = run;
        for (let i = 0; i < c.s.length && !me.stop; i++) { st.textContent = `Шаг ${i + 1} из ${c.s.length}…`; const before = chat.msgs.length; dc().submitUserMessage({ text: fill(c.s[i], src) }); const wait = (ms) => new Promise((r) => setTimeout(r, ms)); for (let n = 0; n < 20 && chat.msgs.length <= before; n++) await wait(200); while (chat.busy && !me.stop) await wait(300); await wait(300); const a = chat.msgs[chat.msgs.length - 1];
          if (me.stop) break; if (chat.msgs.length <= before || a?.role !== 'assistant' || !a.content || /(^|\n)(Ошибка:|Остановлено\.)/.test(a.content)) { st.textContent = `Остановлено на шаге ${i + 1}: ответа нет`; return; } }
        st.textContent = me.stop ? 'Остановлено' : 'Цепочка выполнена'; };
      const draw = () => { const d = J(key, []); list.replaceChildren(...(d.length ? d.map((c, i) => { let next = 0; const one = btn('Шаг 1', () => { setText(fill(c.s[next], getText())); field()?.focus(); st.textContent = `Шаг ${next + 1} в поле ввода`; next = (next + 1) % c.s.length; one.textContent = 'Шаг ' + (next + 1); });
        return h('div', { class: 'cw-item' }, h('span', {}, c.n + ' · шагов: ' + c.s.length), h('span', { class: 'cw-row' }, one, btn('Запустить', () => auto(c)), btn('×', () => { d.splice(i, 1); S(key, d); draw(); }, { 'aria-label': 'Удалить цепочку' }))); }) : [none('Цепочек пока нет')])); };
      b.append(name, steps, btn('Сохранить цепочку', () => { const s = steps.value.split('\n').map((x) => x.trim()).filter(Boolean); if (!name.value.trim() || !s.length) { st.textContent = 'Нужны название и хотя бы один шаг'; return; } S(key, [...J(key, []), { n: name.value.trim(), s }]); name.value = steps.value = ''; draw(); }), list, st, btn('Стоп', () => { if (run) run.stop = true; chat.stop?.(); })); draw(); return () => { if (run) run.stop = true; }; }],
    /* WEB 31 */
    now: ['Текущее действие', (b) => { const st = h('p', { role: 'status' }), last = h('div'), stop = btn('STOP', () => doc.querySelector('#stopAll')?.click() ?? chat.stop?.()); let since = 0; b.append(st, stop, h('b', {}, 'Последние действия'), last);
      return tick(500, () => { if (chat.busy) { since ||= Date.now(); st.textContent = 'Формируется ответ · ' + Math.round((Date.now() - since) / 1000) + ' с · диалог «' + (chat.threads.find((t) => t.id === chat.cid)?.title || 'Диалог') + '»'; } else { since = 0; st.textContent = 'Сейчас ничего не выполняется'; } stop.disabled = !chat.busy;
        const j = J('nox.journal', []).slice(-5).reverse(), key = JSON.stringify(j); if (last.dataset.k === key) return; last.dataset.k = key; last.replaceChildren(...(j.length ? j.map((x) => h('div', { class: 'cw-item' }, h('span', {}, (x.ok ? '✓ ' : '✕ ') + x.title), h('small', {}, new Date(x.ts).toLocaleTimeString('ru')))) : [none('Квитанций пока нет')])); }); }],
    /* WEB 33 */
    graph: ['Проект → задача → документ', (b) => { const box = h('div', { class: 'cw-graph' }), note = h('p', { class: 'cw-muted' }); b.append(note, box); let cy;
      (async () => { const [{ mdb }, { db }, cytoscape] = await Promise.all([import('./mem/store.js'), import('./lib/db.js'), cyLib()]);
        const projects = await mdb.projects.toArray(), board = await db.boards.get('main'), cards = (board?.cols || []).flatMap((c) => c.cards.map((x) => ({ ...x, col: c.title }))), th = J('nox.chat.threads', []), els = [], have = new Set();
        const node = (id, label, k) => { if (!have.has(id)) { have.add(id); els.push({ data: { id, label: String(label).slice(0, 40), k } }); } }, edge = (a, z) => els.push({ data: { source: a, target: z } });
        projects.forEach((p) => { node('p' + p.id, p.name, 'p'); (p.files || []).forEach((f, i) => { node('f' + p.id + '_' + i, f.name, 'd'); edge('p' + p.id, 'f' + p.id + '_' + i); }); });
        cards.forEach((c) => { const cid = String(c.from || '').match(/[0-9a-f-]{8,}/)?.[0], t = th.find((x) => x.id === cid), p = projects.find((x) => x.name === t?.project); node('t' + c.id, c.title, 't'); if (p) edge('p' + p.id, 't' + c.id); if (t) { node('c' + t.id, 'Диалог: ' + t.title, 'd'); edge('t' + c.id, 'c' + t.id); } });
        th.forEach((t) => { const p = projects.find((x) => x.name === t.project); if (p) { node('c' + t.id, 'Диалог: ' + t.title, 'd'); edge('p' + p.id, 'c' + t.id); } });
        note.textContent = els.length ? `Проектов: ${projects.length} · задач: ${cards.length} (квадраты — проекты, круги — задачи, ромбы — документы и диалоги)` : 'Нет данных — создайте проект или превратите список из ответа в задачи';
        cy = cytoscape({ container: box, elements: els, layout: { name: 'breadthfirst', directed: true, spacingFactor: 1.1 }, style: [{ selector: 'node', style: { label: 'data(label)', color: '#f3e9dc', 'font-size': 11, 'background-color': '#c78a4a', 'text-wrap': 'wrap', 'text-max-width': 110, 'text-valign': 'bottom' } }, { selector: 'node[k="p"]', style: { shape: 'rectangle', 'background-color': '#8a4f22', width: 40, height: 40 } }, { selector: 'node[k="d"]', style: { shape: 'diamond', 'background-color': '#c9b06a' } }, { selector: 'edge', style: { width: 2, 'line-color': '#6b4a30', 'target-arrow-color': '#6b4a30', 'target-arrow-shape': 'triangle', 'curve-style': 'bezier' } }] });
        b.cy = cy; })().catch((e) => { note.textContent = 'Не построено: ' + e.message; });
      return () => cy?.destroy(); }],
    /* WEB 60 */
    media: ['Медиатека', (b) => { const type = h('select', { 'aria-label': 'Тип' }, ...['все', 'картинки', 'звук', 'видео', 'документы'].map((x) => h('option', {}, x))), src = h('select', { 'aria-label': 'Источник' }), q = h('input', { type: 'search', placeholder: 'Поиск по имени', 'aria-label': 'Поиск по имени' }), grid = h('div', { class: 'cw-grid' }), note = h('p', { class: 'cw-muted' }); let items = [], urls = [], own;
      const kind = (t, n) => (/^image\//.test(t) ? 'картинки' : /^audio\//.test(t) || /\.(mp3|wav|ogg|m4a)$/i.test(n) ? 'звук' : /^video\//.test(t) || /\.(mp4|webm|mov)$/i.test(n) ? 'видео' : 'документы');
      const draw = () => { urls.forEach(URL.revokeObjectURL); urls = []; const t = q.value.trim().toLowerCase(), list = items.filter((x) => (type.value === 'все' || x.k === type.value) && (src.value === 'все' || x.src === src.value) && (!t || x.name.toLowerCase().includes(t)));
        note.textContent = items.length ? `Показано ${list.length} из ${items.length}` : 'Нет данных — добавьте файлы';
        grid.replaceChildren(...list.map((x) => { const u = URL.createObjectURL(x.blob); urls.push(u); const view = x.k === 'картинки' ? h('img', { src: u, alt: x.name }) : x.k === 'звук' ? h('audio', { src: u, controls: '' }) : x.k === 'видео' ? h('video', { src: u, controls: '' }) : h('div', { class: 'cw-muted' }, '📄'); return h('figure', {}, view, h('figcaption', {}, h('a', { href: u, download: x.name }, x.name), h('br'), h('small', { class: 'cw-muted' }, x.src))); })); };
      const load = async () => { const { default: Dexie } = await import(V + 'dexie/dexie.mjs'); own ||= new Dexie('nox-media'); if (!own.isOpen()) { own.version(1).stores({ files: '++id' }); await own.open(); }
        items = (await own.files.toArray()).map((f) => ({ name: f.name, blob: f.blob, src: 'добавлено здесь' }));
        const names = (await Dexie.getDatabaseNames());
        for (const [dbn, store, label] of [['nox-gallery', 'pics', 'Галерея'], ['nox-comic', 'pics', 'Комиксы']]) if (names.includes(dbn)) { const d = new Dexie(dbn); await d.open(); if (d.tables.some((t) => t.name === store)) (await d.table(store).toArray()).forEach((p, i) => p.blob && items.push({ name: p.name || label + ' ' + (i + 1), blob: p.blob, src: label })); d.close(); }
        const { mdb } = await import('./mem/store.js'); (await mdb.projects.toArray()).forEach((p) => (p.files || []).forEach((f) => f.blob && items.push({ name: f.name, blob: f.blob, src: 'Проект: ' + p.name })));
        items.forEach((x) => { x.k = kind(x.blob.type || '', x.name); }); const was = src.value; src.replaceChildren(...['все', ...new Set(items.map((x) => x.src))].map((x) => h('option', {}, x))); if ([...src.options].some((o) => o.value === was)) src.value = was; draw(); };
      type.onchange = src.onchange = q.oninput = draw; const add = h('input', { type: 'file', multiple: '', 'aria-label': 'Добавить файлы в медиатеку', onchange: async (e) => { for (const f of e.target.files) await own.files.add({ name: f.name, blob: f }); e.target.value = ''; load(); } });
      b.append(h('div', { class: 'cw-row' }, type, src, q), add, note, grid); load().catch((e) => { note.textContent = 'Не открылось: ' + e.message; }); return () => urls.forEach(URL.revokeObjectURL); }],
    /* WEB 66 */
    receipts: ['Подсветка операций', (b) => { const list = h('div'); b.append(h('p', { class: 'cw-muted' }, 'Сообщения, над которыми есть квитанции: золотая черта — выполнено, красная — отказ.'), list);
      const off = tick(800, () => { const j = J('nox.journal', []).filter((x) => String(x.object || '').startsWith(chat.cid + '#')), by = new Map(); j.forEach((x) => { const i = +x.object.split('#')[1]; by.set(i, [...(by.get(i) || []), x]); });
        bubbles().forEach(({ el: m, i }) => { const r = by.get(i); m.style.boxShadow = r ? `inset 3px 0 0 ${r.at(-1).ok ? '#e8c07a' : '#e0664f'}` : ''; m.dataset.receipt = r ? (r.at(-1).ok ? 'ok' : 'bad') : ''; });
        const key = chat.cid + ':' + j.length; if (list.dataset.k === key) return; list.dataset.k = key; list.replaceChildren(...(j.length ? j.slice(-30).reverse().map((x) => h('div', { class: 'cw-item' }, btn((x.ok ? '✓ ' : '✕ ') + x.title, () => show(+x.object.split('#')[1])), h('small', {}, String(x.receipt ?? '')))) : [none('Квитанций по этому диалогу нет')])); });
      return () => { off(); bubbles().forEach(({ el: m }) => { m.style.boxShadow = ''; delete m.dataset.receipt; }); }; }],
    /* WEB 72 */
    inspector: ['Инспектор объектов', (b) => { const out = h('div'); b.append(h('p', { class: 'cw-muted' }, 'Нажмите на сообщение в ленте.'), out);
      const pick = async (e) => { const m = e.composedPath().find((n) => n.classList?.contains('outer-message-container')); const i = m && bubbles().find((z) => z.el === m)?.i, x = chat.msgs[i]; if (!x) return;
        const sha = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(x.content || '')))].map((v) => v.toString(16).padStart(2, '0')).join('');
        const rows = [['Объект', chat.cid.slice(0, 8) + '#' + i], ['Автор', x.role === 'user' ? 'вы' : 'NOX'], ['Время', x.ts ? new Date(x.ts).toLocaleString('ru') : 'Нет данных'], ['Знаков', (x.content || '').length], ['Слов', ((x.content || '').match(/\S+/g) || []).length], ['Закреплено', x.pin ? 'да' : 'нет'], ['Квитанций', J('nox.journal', []).filter((r) => r.object === chat.cid + '#' + i).length], ['SHA-256', sha.slice(0, 16) + '…']];
        out.replaceChildren(...rows.map(([k, v]) => h('div', { class: 'cw-item' }, h('span', { class: 'cw-muted' }, k), h('b', {}, String(v))))); };
      chat.addEventListener('click', pick); return () => chat.removeEventListener('click', pick); }],
    /* WEB 24 */
    desks: ['Рабочие столы режимов', (b) => { const key = 'nox.chat.desks', name = h('input', { placeholder: 'Название стола: Письмо, Разбор…', 'aria-label': 'Название стола' }), list = h('div');
      const snap = () => [...wins].filter(([id]) => id !== 'desks').map(([id, w]) => { const r = w.el.getBoundingClientRect(); return { id, x: r.left, y: r.top, w: r.width, h: r.height }; });
      const apply = (d) => { [...wins.keys()].filter((id) => id !== 'desks').forEach(close); d.forEach((p) => TOOLS[p.id] && open(p.id, p)); };
      const draw = () => { const d = J(key, []); list.replaceChildren(...(d.length ? d.map((x, i) => h('div', { class: 'cw-item' }, btn(x.n + ' · окон: ' + x.w.length, () => apply(x.w)), btn('×', () => { d.splice(i, 1); S(key, d); draw(); }, { 'aria-label': 'Удалить стол' }))) : [none('Столов пока нет')])); };
      b.append(h('p', { class: 'cw-muted' }, 'Откройте нужные окна, расставьте их и сохраните расстановку под именем режима.'), name, btn('Сохранить стол', () => { if (!name.value.trim()) return; S(key, [...J(key, []).filter((x) => x.n !== name.value.trim()), { n: name.value.trim(), w: snap() }]); name.value = ''; draw(); }), btn('Чистый стол', () => apply([])), list); draw(); }]
  };
  const toggle = (anchor) => { if (menu) { menu.remove(); menu = null; return; } const r = anchor.getBoundingClientRect();
    menu = h('div', { class: 'cw-menu', role: 'menu' }, ...Object.entries(TOOLS).map(([id, [t]]) => btn(t, () => { menu.remove(); menu = null; open(id); }, { role: 'menuitem', 'data-open': id })),
      btn('Вложить файл', () => { menu.remove(); menu = null; $('.inwrap input[type=file]')?.click(); }, { role: 'menuitem', 'data-act': 'attach' }),
      btn('Второе окно чата', () => { menu.remove(); menu = null; chat.dispatchEvent(new CustomEvent('nox:pane-toggle', { bubbles: true })); }, { role: 'menuitem', 'data-act': 'split' })); menu.style.top = r.bottom + 4 + 'px'; menu.style.right = Math.max(8, innerWidth - r.right) + 'px'; doc.body.append(menu); };
  const b = h('button', { type: 'button', id: 'chTools', class: 'pane-b', 'aria-label': 'Окна инструментов чата', title: 'Окна инструментов: редактор, карта темы, цепочки, квитанции…', onclick: () => toggle(b) }, '⧉');
  const split = $('#chSplit'); split ? split.before(b) : $('.col-chat')?.prepend(b);
  /* черновик, пришедший до готовности Deep Chat (из документа или студии), ещё раз переносим в видимое поле */
  const draft = inp.value; let tries = 0, stable = 0;
  const hk = setInterval(() => { hook(); if (draft && inp.value === draft && field()) { if (!getText()) { setText(draft); stable = 0; } else stable++; } if (++tries > 40 || (hooked && (!draft || stable > 6))) clearInterval(hk); }, 500); timers.add(hk);
  sig.addEventListener('abort', () => { [...wins.keys()].forEach(close); timers.forEach(clearInterval); menu?.remove(); b.remove(); });
}
