/* NOX · атлас: marketing, task-orchestrator, team-roles, fact-atlas, browser, cross-check, confidence-license, site-factory */
import { screen, blank, veil, goto, h, esc, btn, xbtn, form, ring, nodata, dot, empty, uid, today, day, pic, url, script, css, mod, reduced, toast, download, axis } from './core.js';
import { table, delCol } from './kit.js';

const stat = (v, l) => h('div.stat', null, h('b', null, String(v)), h('span', null, l));
const card = (v, l) => h('div.p', { style: 'flex:1;min-width:120px', 'data-augmented-ui': 'tl-clip br-clip border' }, stat(v, l));
const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; } };
const link = (u) => (/^https?:\/\//.test(u) ? h('a.chip', { href: u, target: '_blank', rel: 'noopener noreferrer' }, '↗ ' + host(u)) : h('span.chip', null, u));
const spark = (a) => { if (a.length < 2) return '<span style="color:#b3a28e">нет ряда</span>'; const mn = Math.min(...a), r = (Math.max(...a) - mn) || 1; const pts = a.map((v, i) => `${(i / (a.length - 1) * 100).toFixed(1)},${(22 - (v - mn) / r * 20).toFixed(1)}`).join(' '); return `<svg viewBox="0 0 100 24" width="100" height="24" role="img" aria-label="${a.join(', ')}"><polyline points="${pts}" fill="none" stroke="#e8a254" stroke-width="1.8"/></svg>`; };
const words = (s) => String(s || '').split(/\s+/).filter(Boolean);

/* ---------- marketing: таблица кампаний со спарклайнами и сводка-кольцо ---------- */
async function marketing(el) {
  const P = screen(el, { id: 'marketing', title: 'Маркетинг', sub: 'Кампании, каналы и ряды замеров, которые вносите вы', bg: 'bridge', areas: "'m m' 'add tab' 'ring tab'", cols: 'minmax(240px,.8fr) minmax(0,2.6fr)', rows: 'min-content min-content 1fr' });
  const db = P.db, rows = () => db.get('c', []), ST = ['идея', 'готовится', 'идёт', 'завершена'], CH = ['поиск', 'соцсети', 'рассылка', 'сообщество', 'партнёры'];
  const mp = P.panel('m', '', { cls: 'bare', frame: false }), ap = P.panel('add', 'Новая кампания'), tp = P.panel('tab', 'Кампании', { extra: btn('Экспорт CSV', () => T?.download('csv', 'campaigns.csv')) }), rp = P.panel('ring', 'Сводка по каналам');
  const ch = h('div.chart.fill', { style: 'min-height:230px' }); let T = null;
  const chart = await P.chart(ch, { series: [] }); rp.append(ch);
  const nums = (s) => String(s || '').split(/[;,\s]+/).map(Number).filter((x) => isFinite(x));
  const draw = () => {
    const a = rows(), total = a.reduce((s, r) => s + nums(r.series).reduce((x, y) => x + y, 0), 0);
    mp.replaceChildren(h('div.row', { style: 'align-items:stretch' }, card(a.length, 'кампаний'), card(a.filter((r) => r.status === 'идёт').length, 'идёт сейчас'), card(total || '—', 'сумма внесённых замеров'), card(new Set(a.map((r) => r.channel)).size, 'каналов')));
    T?.replaceData(a.map((r) => ({ ...r })));
    veil(tp, !a.length, { p: 'bridge', title: 'Кампаний пока нет', text: 'Внесите кампанию и свои замеры — построятся спарклайны и сводка.', action: 'Новая кампания', onclick: () => goto(ap, '[name=name]') });
    chart?.set({ series: [{ type: 'pie', radius: ['55%', '78%'], itemStyle: { borderColor: '#160f0a', borderWidth: 2 }, label: { show: a.length > 0, color: '#e9dccb' }, data: a.length ? CH.map((c) => ({ name: c, value: a.filter((r) => r.channel === c).length })).filter((d) => d.value) : [{ value: 1, name: 'нет данных', itemStyle: { color: '#ffffff14' } }] }], title: { text: a.length ? String(a.length) : '—', left: 'center', top: 'center', textStyle: { color: '#fff3df', fontFamily: 'Georgia', fontSize: 26 } } });
  };
  ap.append(form([['name', 'Название', 'text', true], ['channel', 'Канал', CH], ['status', 'Статус', ST], ['series', 'Замеры по порядку: 12 18 25']], 'Добавить', (o) => { db.set('c', [...rows(), { id: uid(), ...o }]); draw(); }));
  T = await table(P, tp, [{ title: 'Кампания', field: 'name', editor: 'input', widthGrow: 2, headerFilter: 'input' }, { title: 'Канал', field: 'channel', editor: 'list', editorParams: { values: CH } }, { title: 'Статус', field: 'status', editor: 'list', editorParams: { values: ST } }, { title: 'Замеры', field: 'series', editor: 'input' }, { title: 'Динамика', field: 'series', formatter: (c) => spark(nums(c.getValue())), width: 125, headerSort: false }, delCol((r) => { db.set('c', rows().filter((x) => x.id !== r.id)); draw(); })], [], { edit: (r) => { db.set('c', rows().map((x) => x.id === r.id ? { ...r } : x)); draw(); } });
  draw(); return P;
}

/* ---------- task-orchestrator: очередь задач-агентов, статусы LIVE/HOLD, кольцо эффективности ---------- */
function orchestrator(el) {
  const P = screen(el, { id: 'task-orchestrator', title: 'Task Orchestrator', sub: 'Очередь задач агентам: порядок, состояния и переходы', bg: 'dispatcher', areas: "'add queue eff' 'add queue srv' 'log queue srv'", cols: 'minmax(230px,.8fr) minmax(380px,2.4fr) minmax(220px,.8fr)', rows: 'min-content min-content 1fr' });
  /* машина состояний: разрешённые переходы */
  const NEXT = { очередь: [['Взять', 'в работе'], ['Пауза', 'пауза']], 'в работе': [['Готово', 'готово'], ['Сбой', 'сбой'], ['Пауза', 'пауза']], пауза: [['В очередь', 'очередь']], сбой: [['Повторить', 'очередь']], готово: [] };
  const db = P.db, jobs = () => db.get('j', []), logs = () => db.get('log', []), AG = ['исследователь', 'строитель', 'критик', 'хранитель'];
  const ap = P.panel('add', 'Новая задача'), qp = P.panel('queue', 'Очередь'), ef = P.panel('eff', 'Эффективность'), sp = P.panel('srv', 'Очередь ядра'), lp = P.panel('log', 'Переходы');
  const s = h('div'); sp.append(s); P.server(s, '/v7/state/act_queue');
  const move = (j, to) => { db.set('j', jobs().map((x) => x.id === j.id ? { ...x, st: to } : x)); db.set('log', [{ at: new Date().toLocaleTimeString('ru'), t: j.t, from: j.st, to }, ...logs()].slice(0, 60)); draw(); };
  const shift = (i, d) => { const a = jobs(), k = i + d; if (k < 0 || k >= a.length) return; [a[i], a[k]] = [a[k], a[i]]; db.set('j', a); draw(); };
  ap.append(form([['t', 'Что сделать', 'text', true], ['agent', 'Агент', AG], ['prio', 'Приоритет', ['обычный', 'срочный']]], 'В очередь', (o) => { const j = { id: uid(), st: 'очередь', ...o }; db.set('j', o.prio === 'срочный' ? [j, ...jobs()] : [...jobs(), j]); draw(); }), h('p.mut', null, 'Задачи выполняются, когда подключено ядро; здесь вы ведёте очередь и состояния.'));
  function draw() {
    const a = jobs(), done = a.filter((j) => j.st === 'готово').length, closed = done + a.filter((j) => j.st === 'сбой').length;
    qp.replaceChildren(...(a.length ? a.map((j, i) => h('div.it', null, h('em.dot', { 'data-s': j.st === 'в работе' ? 'LIVE' : j.st === 'пауза' || j.st === 'сбой' ? 'HOLD' : j.st === 'готово' ? 'LOCAL' : 'NA' }, j.st), h('span.g', { style: 'white-space:normal' }, j.t, h('small', null, `${j.agent} · ${j.st}${j.prio === 'срочный' ? ' · срочно' : ''}`)), h('div.row', { style: 'gap:4px' }, NEXT[j.st].map(([n, to]) => btn(n, () => move(j, to))), btn('↑', () => shift(i, -1)), btn('↓', () => shift(i, 1)), xbtn(() => { db.set('j', a.filter((x) => x.id !== j.id)); draw(); })))) : [blank({ p: 'dispatcher', title: 'Очередь пуста', text: 'Поставьте первую задачу: она пройдёт путь «очередь → в работе → готово».', action: 'Поставить задачу', onclick: () => goto(ap, '[name=t]') })]));
    ef.replaceChildren(h('div.row', { style: 'justify-content:center' }, ring(closed ? done / closed : null, 'успешных из завершённых', 130)), h('div.row', null, Object.keys(NEXT).map((k) => stat(a.filter((j) => j.st === k).length, k))));
    lp.replaceChildren(...(logs().length ? logs().slice(0, 14).map((l) => h('div.mut', null, `${l.at} · ${l.t.slice(0, 30)}: ${l.from} → ${l.to}`)) : [empty('Переходов ещё не было.')]));
  }
  draw(); return P;
}

/* ---------- team-roles: ряды плиток, фильтры, сортировка, орбы ---------- */
async function team(el) {
  const P = screen(el, { id: 'team-roles', title: 'Команда и роли', sub: 'Люди и агенты, их роли и права', bg: 'consilium', areas: "'roles roles' 'add tab'", cols: 'minmax(230px,.7fr) minmax(0,2.6fr)', rows: 'min-content 1fr' });
  const db = P.db, team_ = () => db.get('t', []), ROLE = ['владелец', 'архитектор', 'исполнитель', 'ревизор', 'наблюдатель'], KIND = ['человек', 'агент'], RIGHT = ['чтение', 'правка', 'выкладка'];
  const rp = P.panel('roles', '', { cls: 'bare', frame: false }), ap = P.panel('add', 'Добавить участника'), tp = P.panel('tab', 'Состав'); let role = '', T = null;
  function draw() {
    const a = team_();
    rp.replaceChildren(h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px' }, ROLE.map((r, i) => { const m = a.filter((x) => x.role === r); return h('button.ntile', { type: 'button', 'aria-pressed': String(role === r), style: `background-image:url(${pic(['throne', 'spire', 'forge', 'legal', 'wall'][i], true)});${role === r ? 'border-color:#f3c77a' : ''}`, onclick: () => { role = role === r ? '' : r; draw(); } }, h('div.row', null, m.slice(0, 5).map((x) => h('i.orb', { title: x.name }, x.name[0].toUpperCase()))), h('b', null, r), h('small', null, m.length + ' чел./аг.')); })));
    veil(tp, !a.length, { p: 'consilium', title: 'Команда не собрана', text: 'Добавьте людей и агентов, раздайте роли и права.', action: 'Добавить участника', onclick: () => goto(ap, '[name=name]') });
    T?.replaceData(a.filter((x) => !role || x.role === role).map((x) => ({ ...x })));
  }
  ap.append(form([['name', 'Имя', 'text', true], ['kind', 'Кто', KIND], ['role', 'Роль', ROLE], ['right', 'Право', RIGHT]], 'Добавить', (o) => { db.set('t', [...team_(), { id: uid(), ...o }]); draw(); }), h('p.mut', null, 'Права здесь — это запись о договорённости; доступ на сервере они не меняют.'));
  T = await table(P, tp, [{ title: '', field: 'name', width: 46, headerSort: false, formatter: (c) => `<i class="orb">${esc(String(c.getValue())[0].toUpperCase())}</i>` }, { title: 'Имя', field: 'name', editor: 'input', headerFilter: 'input' }, { title: 'Кто', field: 'kind', headerFilter: 'list', headerFilterParams: { values: { '': 'все', человек: 'человек', агент: 'агент' } } }, { title: 'Роль', field: 'role', editor: 'list', editorParams: { values: ROLE } }, { title: 'Право', field: 'right', editor: 'list', editorParams: { values: RIGHT } }, delCol((r) => { db.set('t', team_().filter((x) => x.id !== r.id)); draw(); })], [], { edit: (r) => { db.set('t', team_().map((x) => x.id === r.id ? { ...r } : x)); draw(); } });
  draw(); return P;
}

/* ---------- fact-atlas: карточки фактов, чипы источников, кольцо проверки, поиск сверху ---------- */
function facts(el) {
  const P = screen(el, { id: 'fact-atlas', title: 'Атлас фактов', sub: 'Факт считается проверенным, когда у него не меньше трёх независимых источников', bg: 'code', areas: "'add cards'", cols: 'minmax(230px,.7fr) minmax(0,2.8fr)' });
  const db = P.db, all = () => db.get('f', []); let q = '', only = '';
  const indep = (f) => new Set(words(f.src).map((u) => host(u) || u.toLowerCase())).size;
  P.tools.append(h('input', { type: 'search', placeholder: 'Поиск по фактам и источникам', 'aria-label': 'Поиск по фактам', style: 'min-width:280px', oninput: (e) => { q = e.target.value.toLowerCase(); draw(); } }), ...['проверено', 'проверить'].map((k) => h('button.btn', { type: 'button', 'aria-pressed': 'false', onclick: (e) => { only = only === k ? '' : k; for (const b of P.tools.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.textContent === only)); draw(); } }, k)), btn('Экспорт', () => download('facts.json', JSON.stringify(all(), null, 1))));
  const ap = P.panel('add', 'Новый факт'), cp = P.panel('cards', 'Факты'), grid = h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px' }); cp.append(grid);
  ap.append(form([['t', 'Утверждение', 'area'], ['topic', 'Тема'], ['src', 'Источники: ссылки или названия через пробел', 'area']], 'Добавить', (o) => { if (!o.t.trim()) return toast('Пустое утверждение'); db.set('f', [{ id: uid(), ...o, at: today() }, ...all()]); draw(); }));
  function draw() {
    const L = all().filter((f) => (f.t + f.topic + f.src).toLowerCase().includes(q) && (!only || (indep(f) >= 3) === (only === 'проверено')));
    grid.replaceChildren(...(L.length ? L.map((f) => { const n = indep(f); return h('article', { style: 'display:flex;flex-direction:column;gap:6px;padding:10px;border-radius:12px;border:1px solid #e8a25440;background:#ffffff08' }, h('div.row.between', { style: 'flex-wrap:nowrap;align-items:flex-start' }, h('b', { style: 'font:15px/1.4 Georgia;white-space:pre-wrap' }, f.t), ring(Math.min(1, n / 3), n >= 3 ? 'проверено' : `${n} из 3`, 58)), h('div.row', null, words(f.src).map(link)), h('div.row.between', null, h('span.mut', null, [f.topic, day(f.at)].filter(Boolean).join(' · ')), h('div.row', null, btn('+ источник', () => { const s = prompt('Ссылка или название источника'); if (s) { db.set('f', all().map((x) => x.id === f.id ? { ...x, src: x.src + ' ' + s.trim().replace(/\s+/g, '_') } : x)); draw(); } }), xbtn(() => { db.set('f', all().filter((x) => x.id !== f.id)); draw(); })))); }) : [all().length ? empty('Ничего не найдено.') : h('div', { style: 'grid-column:1/-1;display:flex;flex-direction:column' }, blank({ p: 'code', title: 'Атлас пуст', text: 'Факт с тремя независимыми источниками получает полное кольцо проверки.', action: 'Добавить факт', onclick: () => goto(P.root, 'textarea, input[name]') }))]));
  }
  draw(); return P;
}

/* ---------- browser: адрес и вкладки сверху, читалка Readability, панель источников справа ---------- */
async function browser(el) {
  const P = screen(el, { id: 'browser', title: 'Браузер-читалка', sub: 'Чистый текст страницы и список источников. Сайты без разрешения CORS прочитает только сервер', bg: 'spire_giedi', areas: "'bar bar' 'view src'", cols: 'minmax(0,3fr) minmax(220px,1fr)', rows: 'min-content minmax(480px,calc(100vh - 270px))' });
  await script('vendor/readability/Readability.js').catch(() => {}); const { default: Purify } = await mod('vendor/purify.es.mjs'); if (P.dead) return P;
  const db = P.db; let tabs = db.get('tabs', [{ id: uid(), url: '', title: 'Новая вкладка', html: '', note: '' }]), cur = db.get('cur', tabs[0].id); if (!tabs.some((t) => t.id === cur)) cur = tabs[0].id;
  const T = () => tabs.find((t) => t.id === cur), save = () => { db.set('tabs', tabs); db.set('cur', cur); }, sources = () => db.get('src', []);
  const bp = P.panel('bar', ''), vp = P.panel('view', ''), sp = P.panel('src', 'Источники');
  const addr = h('input', { type: 'url', placeholder: 'https://… адрес страницы', 'aria-label': 'Адрес', style: 'flex:1;min-width:200px' }), tabrow = h('div.row');
  const read = (html, base) => { const doc = new DOMParser().parseFromString(html, 'text/html'); if (base) { const b = doc.createElement('base'); b.href = base; doc.head.prepend(b); } const R = window.Readability; const art = R ? new R(doc).parse() : null; return { title: art?.title || doc.title || 'Без названия', html: Purify.sanitize(art?.content || doc.body.innerHTML, { FORBID_TAGS: ['style', 'form', 'input', 'button'], FORBID_ATTR: ['style'] }) }; };
  const open = async () => {
    const u = addr.value.trim(); if (!/^https?:\/\//.test(u)) return toast('Нужен адрес, начинающийся с http');
    const t = T(); t.url = u; t.title = host(u); t.html = ''; t.note = 'Загружаю…'; draw();
    try { const r = await fetch(u, { credentials: 'omit', referrerPolicy: 'no-referrer', signal: P.signal }); if (!r.ok) throw new Error('HTTP ' + r.status); Object.assign(t, read(await r.text(), u), { note: '' }); }
    catch (e) { t.note = `Прямое чтение не удалось (${e.message}): сайт не разрешает доступ из браузера. Откройте его в новой вкладке или вставьте текст страницы ниже.`; }
    if (P.dead) return; save(); draw();
  };
  bp.append(h('form.row', { style: 'flex-wrap:wrap', onsubmit: (e) => { e.preventDefault(); open(); } }, addr, h('button.btn.pri', { type: 'submit' }, 'Читать'), btn('↗ Открыть', () => { const u = addr.value.trim(); if (/^https?:\/\//.test(u)) window.open(u, '_blank', 'noopener,noreferrer'); }), btn('В источники', () => { const t = T(); const u = addr.value.trim() || t.url; if (!u) return toast('Нет адреса'); db.set('src', [{ id: uid(), url: u, title: t.title, at: today() }, ...sources().filter((s) => s.url !== u)]); draw(); })), tabrow);
  function draw() {
    const t = T(); addr.value = t.url;
    tabrow.replaceChildren(...tabs.map((x) => h('span.row', { style: 'gap:0;flex-wrap:nowrap' }, h('button.btn', { type: 'button', 'aria-selected': String(x.id === cur), onclick: () => { cur = x.id; save(); draw(); } }, (x.title || 'вкладка').slice(0, 24)), tabs.length > 1 ? xbtn(() => { tabs = tabs.filter((y) => y.id !== x.id); if (cur === x.id) cur = tabs[0].id; save(); draw(); }) : null)), btn('+', () => { const n = { id: uid(), url: '', title: 'Новая вкладка', html: '', note: '' }; tabs.push(n); cur = n.id; save(); draw(); }));
    const paste = h('textarea', { rows: 5, placeholder: 'Вставьте сюда HTML или текст страницы — читалка очистит его', 'aria-label': 'Текст страницы' });
    vp.replaceChildren(t.note ? h('p.mut', null, t.note) : '', t.html ? h('article', { style: 'max-width:74ch;margin:0 auto;font:16px/1.7 Georgia,serif;overflow-wrap:anywhere', html: `<h1 style="font-size:24px">${esc(t.title)}</h1>` + t.html }) : h('div', { style: 'display:flex;flex-direction:column;gap:8px' }, paste, h('div.row', null, btn('Очистить и читать', () => { const v = paste.value.trim(); if (!v) return; Object.assign(t, read(/<\w+/.test(v) ? v : v.split(/\n{2,}/).map((p) => `<p>${esc(p)}</p>`).join(''), t.url), { note: '' }); save(); draw(); }, 'pri'))), t.html ? btn('Очистить вкладку', () => { Object.assign(t, { html: '', url: '', title: 'Новая вкладка', note: '' }); save(); draw(); }) : '');
    for (const a of vp.querySelectorAll('article a[href]')) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
    sp.replaceChildren(...(sources().length ? sources().map((s) => h('div.it', null, h('span.g', { style: 'cursor:pointer', onclick: () => { addr.value = s.url; T().url = s.url; open(); } }, s.title || host(s.url), h('small', null, host(s.url) + ' · ' + day(s.at))), xbtn(() => { db.set('src', sources().filter((x) => x.id !== s.id)); draw(); }))) : [empty('Добавляйте страницы кнопкой «В источники».')]), sources().length ? btn('Экспорт списка', () => download('sources.txt', sources().map((s) => s.url).join('\n'), 'text/plain')) : '');
  }
  draw(); return P;
}

/* ---------- cross-check: кольцо достоверности и список расхождений с алертами ---------- */
async function crosscheck(el) {
  const P = screen(el, { id: 'cross-check-verification', title: 'Перекрёстная проверка', sub: 'Сравните показания источников: расхождения подсвечиваются, достоверность считается', bg: 'legal', areas: "'add ring alerts' 'diff diff alerts'", cols: 'minmax(260px,1fr) minmax(280px,1.2fr) minmax(240px,.9fr)', rows: 'min-content 1fr' });
  await script('vendor/diff/diff.min.js'); if (P.dead) return P;
  const db = P.db, claims = () => db.get('c', []); let cur = null;
  const ap = P.panel('add', 'Утверждения'), rp = P.panel('ring', 'Достоверность'), lp = P.panel('alerts', 'Расхождения'), dp = P.panel('diff', 'Сравнение двух текстов');
  const score = (c) => { const y = c.ev.filter((e) => e.v === 'за').length, n = c.ev.filter((e) => e.v === 'против').length; return y + n ? y / (y + n) : null; };
  function draw() {
    const a = claims(); if (!a.some((c) => c.id === cur)) cur = a[0]?.id ?? null; const c = a.find((x) => x.id === cur);
    ap.replaceChildren(form([['t', 'Что проверяем', 'text', true]], 'Добавить', (o) => { const n = { id: uid(), t: o.t, ev: [] }; db.set('c', [n, ...claims()]); cur = n.id; draw(); }), ...a.map((x) => h('div.row', { style: 'flex-wrap:nowrap' }, h('button.it', { type: 'button', 'aria-current': String(x.id === cur), onclick: () => { cur = x.id; draw(); } }, h('span.g', { style: 'white-space:normal' }, x.t), h('span.chip', null, score(x) == null ? '—' : Math.round(score(x) * 100) + '%')), xbtn(() => { db.set('c', a.filter((y) => y.id !== x.id)); draw(); }))));
    rp.replaceChildren(...(c ? [h('div.row', { style: 'justify-content:center' }, ring(score(c), c.ev.length < 3 ? 'мало источников: ' + c.ev.length : 'за против всех', 150)), form([['src', 'Источник', 'text', true], ['v', 'Показание', ['за', 'против']], ['q', 'Цитата или пометка']], 'Внести', (o) => { db.set('c', claims().map((x) => x.id === c.id ? { ...x, ev: [...x.ev, { id: uid(), ...o }] } : x)); draw(); }), ...c.ev.map((e) => h('div.it', null, h('span', { style: `color:${e.v === 'за' ? '#8fd08a' : '#ff8a6a'}` }, e.v === 'за' ? '✓' : '✕'), h('span.g', { style: 'white-space:normal' }, link(e.src), h('small', null, e.q)), xbtn(() => { db.set('c', claims().map((x) => x.id === c.id ? { ...x, ev: x.ev.filter((y) => y.id !== e.id) } : x)); draw(); })))] : [h('div.row', { style: 'justify-content:center' }, ring(null, 'добавьте утверждение', 150))]));
    const bad = a.filter((x) => x.ev.some((e) => e.v === 'за') && x.ev.some((e) => e.v === 'против')), thin = a.filter((x) => x.ev.length < 2);
    veil(P.root.querySelector('.nxs-grid > .p:nth-child(2) > .pb'), !a.length, { p: 'legal', title: 'Что проверяем?', text: 'Запишите утверждение и внесите, что говорит каждый источник.', action: 'Записать утверждение', onclick: () => goto(P.root, 'form input') });
    lp.replaceChildren(...bad.map((x) => h('div.it', { style: 'border-color:#b9482f;background:#b9482f22;white-space:normal' }, dot('HOLD'), h('span.g', { style: 'white-space:normal' }, x.t, h('small', null, 'источники противоречат друг другу')))), ...thin.map((x) => h('div.it', null, dot('NA'), h('span.g', { style: 'white-space:normal' }, x.t, h('small', null, 'меньше двух источников')))), bad.length + thin.length ? '' : empty(a.length ? 'Расхождений нет.' : 'Нет данных: нечего сравнивать.'));
  }
  const A = h('textarea', { rows: 6, placeholder: 'Версия А', 'aria-label': 'Версия А' }, db.get('A', '')), B = h('textarea', { rows: 6, placeholder: 'Версия Б', 'aria-label': 'Версия Б' }, db.get('B', '')), out = h('div', { style: 'white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 Georgia;padding:8px;border-radius:8px;background:#0b0705aa;min-height:60px' }), sum = h('p.mut');
  const cmp = () => { db.set('A', A.value); db.set('B', B.value); if (!A.value && !B.value) { out.textContent = ''; sum.textContent = 'Вставьте два текста.'; return; } const d = window.Diff.diffWordsWithSpace(A.value, B.value); out.replaceChildren(...d.map((p) => h(p.added ? 'ins' : p.removed ? 'del' : 'span', { style: p.added ? 'background:#2f6b2a;color:#fff;text-decoration:none' : p.removed ? 'background:#7a2416;color:#fff' : '' }, p.value))); const nums = (s) => new Set(s.match(/\d+(?:[.,]\d+)?/g) || []); const na = nums(A.value), nb = nums(B.value), miss = [...na].filter((x) => !nb.has(x)).concat([...nb].filter((x) => !na.has(x))); const same = d.filter((p) => !p.added && !p.removed).reduce((s, p) => s + p.value.length, 0); sum.textContent = `Совпадает ${Math.round(same / Math.max(A.value.length, B.value.length, 1) * 100)}% текста` + (miss.length ? ` · расходятся числа: ${miss.join(', ')}` : ' · числа совпадают'); };
  A.addEventListener('input', cmp); B.addEventListener('input', cmp); dp.append(h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:6px' }, A, B), sum, out);
  draw(); cmp(); return P;
}

/* ---------- confidence-license: кольцо уверенности и таблица лицензий в карточках ---------- */
async function licenses(el) {
  const P = screen(el, { id: 'confidence-license', title: 'Уверенность и лицензии', sub: 'Лицензии готовых компонентов этой сборки (из vendor/licenses) и ваших материалов', bg: 'bridge_ash', areas: "'m m' 'ring tab' 'add tab'", cols: 'minmax(240px,.8fr) minmax(0,2.4fr)', rows: 'min-content min-content 1fr' });
  const db = P.db, mine = () => db.get('a', []);
  const mp = P.panel('m', '', { cls: 'bare', frame: false }), rp = P.panel('ring', 'Уверенность'), ap = P.panel('add', 'Ваш материал'), tp = P.panel('tab', 'Реестр'); let T = null;
  let lib = []; try { lib = await (await fetch(new URL('./licenses.json', import.meta.url))).json(); } catch { /* ниже честно «нет данных» */ } if (P.dead) return P;
  function draw() {
    const rows = [...mine().map((m) => ({ ...m, own: true })), ...lib.map((l) => ({ name: l.name, lic: l.lic || 'не распознана', kind: 'компонент', src: url(l.file) }))], known = rows.filter((r) => r.lic !== 'не распознана' && r.lic !== 'неизвестна').length;
    const by = {}; rows.forEach((r) => { by[r.lic] = (by[r.lic] || 0) + 1; });
    mp.replaceChildren(h('div.row', { style: 'align-items:stretch' }, Object.entries(by).sort((a, b) => b[1] - a[1]).map(([k, n]) => card(n, k)), rows.length ? null : nodata('реестр не загрузился')));
    rp.replaceChildren(h('div.row', { style: 'justify-content:center' }, ring(rows.length ? known / rows.length : null, `лицензия определена: ${known} из ${rows.length}`, 160)), h('p.mut', null, 'Определение по тексту файла лицензии. Это не юридическое заключение.'));
    T?.replaceData(rows);
  }
  ap.append(form([['name', 'Название', 'text', true], ['lic', 'Лицензия', ['CC0', 'CC BY 4.0', 'CC BY-SA 4.0', 'MIT', 'своя работа', 'неизвестна']], ['src', 'Ссылка или автор']], 'Добавить', (o) => { db.set('a', [{ id: uid(), kind: 'материал', ...o }, ...mine()]); draw(); }));
  T = await table(P, tp, [{ title: 'Название', field: 'name', headerFilter: 'input', widthGrow: 2 }, { title: 'Тип', field: 'kind' }, { title: 'Лицензия', field: 'lic', headerFilter: 'input' }, { title: 'Текст / источник', field: 'src', widthGrow: 2, formatter: (c) => { const v = String(c.getValue() || ''); return /^https?:\/\//.test(v) ? `<a style="color:#f3c77a" target="_blank" rel="noopener" href="${esc(v)}">${esc(v.split('/').pop())}</a>` : esc(v); } }, delCol((r) => { if (!r.own) return toast('Компоненты сборки не удаляются'); db.set('a', mine().filter((x) => x.id !== r.id)); draw(); })], [], { height: 430 });
  draw(); return P;
}

/* ---------- site-factory: холст блоков GrapesJS, рейка блоков слева, стили справа ---------- */
async function factory(el) {
  const P = screen(el, { id: 'site-factory', title: 'Фабрика сайтов', sub: 'Соберите страницу из блоков; проект хранится в браузере', bg: 'forge', areas: "'blocks canvas styles'", cols: 'minmax(150px,200px) minmax(380px,1fr) minmax(220px,270px)', rows: 'minmax(540px,calc(100vh - 190px))' });
  const bp = P.panel('blocks', 'Блоки'), cp = P.panel('canvas', 'Холст'), sp = P.panel('styles', 'Стили'), blocks = h('div'), styles = h('div'), layers = h('div'), box = h('div.fill', { style: 'min-height:460px' }); bp.append(blocks); sp.append(styles, h('h2', null, 'Слои'), layers); cp.append(box);
  css('apps/sitebuilder/vendor/grapes.min.css'); css('apps/sitebuilder/vendor/font-awesome/css/font-awesome.min.css'); await script('apps/sitebuilder/vendor/grapes.min.js'); await script('apps/sitebuilder/vendor/blocks-basic.js'); if (P.dead) return P;
  P.root.append(h('style', null, '.nxs .gjs-one-bg{background-color:#1b120c}.nxs .gjs-two-color{color:#e9dccb}.nxs .gjs-three-bg{background-color:#8f4a1f;color:#fff}.nxs .gjs-four-color,.nxs .gjs-four-color-h:hover{color:#f3c77a}.nxs .gjs-block{width:100%;min-height:54px;margin:0 0 6px;color:#e9dccb;border-color:#e8a25440;background:#ffffff08}.nxs .gjs-cv-canvas{width:100%;height:100%;top:0;background:#0b0705}.nxs .gjs-sm-sector-title{background:#22160e}.nxs .gjs-field{background:#0f0a07;color:#f3e9dc}.nxs .gjs-block svg{max-width:44px;max-height:44px}'));
  const basic = window['gjs-blocks-basic'], db = P.db;
  const editor = window.grapesjs.init({ container: box, height: '100%', width: 'auto', fromElement: false, storageManager: false, telemetry: false, cssIcons: '', panels: { defaults: [] }, blockManager: { appendTo: blocks }, styleManager: { appendTo: styles }, layerManager: { appendTo: layers }, plugins: basic ? [basic.default || basic] : [], canvas: {} });
  P.off(() => editor.destroy());
  const doc = db.get('doc', null);
  const START = '<section style="padding:60px 24px;text-align:center;background:#17100b;color:#f3e9dc;font-family:Georgia"><h1>Заголовок страницы</h1><p>Перетащите блоки слева и измените стили справа.</p></section>';
  if (doc) editor.loadProjectData(doc); else { editor.setComponents(START); editor.setStyle('body{background:#17100b;color:#f3e9dc;margin:0}'); }
  let t; editor.on('update', () => { clearTimeout(t); t = setTimeout(() => db.set('doc', editor.getProjectData()), 500); }); P.off(() => clearTimeout(t));
  const html = () => `<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:0}${editor.getCss()}</style></head>${editor.getHtml()}</html>`;
  P.tools.append(btn('Отменить', () => editor.UndoManager.undo()), btn('Повторить', () => editor.UndoManager.redo()), ...[['ПК', 'Desktop'], ['Планшет', 'Tablet'], ['Телефон', 'Mobile portrait']].map(([n, d]) => btn(n, () => editor.setDevice(d))), btn('Экспорт HTML', () => download('site.html', html(), 'text/html'), 'pri'), btn('Заново', () => { if (confirm('Начать страницу заново?')) editor.setComponents(START); }));
  return P;
}

export default { marketing, 'task-orchestrator': orchestrator, 'team-roles': team, 'fact-atlas': facts, browser, 'cross-check-verification': crosscheck, 'confidence-license': licenses, 'site-factory': factory };
