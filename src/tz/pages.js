/* NOX · доводка страниц по референсам и ТЗ: подключается по nox:route-ready. Всё считается из реальных данных этого браузера
   или из файлов сборки; где нужен сервер/ПК — «Нет данных». Внешних запросов нет. */
import { icon } from '../icons.js';
import { pick } from '../fill/pick.js';
import { waitFor, view, esc, J, list, save, at, ring, rings, chart, days14, perDay, storagePct, mb, loadScript } from './kit.js';

let seq = 0;
const PIC = 'board bridge chat code consilium dispatcher docs home legal memory music notes photo projects research studio studios training translate video voice writer forge spire throne wall rings'.split(' ');
const H = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const dayL = () => days14().map((d) => String(new Date(d).getDate()));
const db = () => import('../lib/db.js').then((m) => m.db);
const nx = () => import('../nx13/kit.js');
const mem = () => import('../mem/store.js');
const p1 = () => import('../p1b/db.js');
const safe = async (f, d) => { try { return await f(); } catch { return d; } };
const boardMain = () => safe(async () => (await (await db()).boards.get('main')) || null, null);
const boardCards = async () => ((await boardMain())?.cols || []).flatMap((c) => c.cards.map((k) => ({ ...k, col: c.id, colTitle: c.title })));
const files = () => safe(async () => (await p1()).pdb1.files.orderBy('ts').reverse().toArray(), []);
const toChat = (text) => { try { localStorage.setItem('nox.chat.draft', text); } catch { /* нет хранилища */ } location.hash = '#/chat'; };
const once = (root, id) => !root.querySelector('#' + id);

/* ---------- PG13: кольца состояния ---------- */
async function browserState() {
  const reg = await safe(() => navigator.serviceWorker?.getRegistration?.(), null), keys = await safe(() => caches.keys(), []), per = await safe(() => navigator.storage?.persisted?.(), false);
  const gl = !!document.createElement('canvas').getContext('webgl2');
  return [['Сеть', navigator.onLine], ['Защищённый контекст', window.isSecureContext], ['Service worker', !!reg?.active], ['Офлайн-кэш', (keys || []).length > 0], ['WebGL 2', gl], ['Хранилище закреплено', !!per]];
}
async function dashRings(id, alive) {
  if (id === 'status') {   /* HUD h5 уже даёт кольца железа; здесь — центральное кольцо состояния */
    const top = await waitFor('.h5-top', alive); if (!top || !once(view(), 'tzCore')) return;
    const s = await browserState(), ok = s.filter((x) => x[1]).length; if (!alive() || !top.isConnected || !once(view(), 'tzCore')) return;
    top.after(H(`<section class="panel tz-rings tz-core" id="tzCore" aria-label="Состояние оболочки"><h2>Состояние оболочки в этом браузере</h2><div class="tz-rr">${ring('пройдено проверок', ok / s.length * 100, `${ok} из ${s.length}`)}<ul class="tz-checks">${s.map(([t, v]) => `<li data-ok="${v ? 1 : 0}"><span>${v ? '✓' : '✗'}</span>${esc(t)}</li>`).join('')}</ul></div><p class="dim">Это состояние клиента. Ответы сервера — в «Источниках» ниже.</p></section>`));
    return;
  }
  const page = await waitFor('.page', alive); if (!page || !once(page, 'tzRings')) return;
  const box = H('<section id="tzRings"></section>'); page.prepend(box);   /* section, не div: dash.js берёт «.page > div» */
  const st = await storagePct(), heap = performance.memory, stSub = st ? `${mb(st.used)} из ${mb(st.quota)}` : 'браузер не сообщает';
  /* диспетчер: доли из журнала и Доски + «горный» график событий */
  const j = list('nox.journal'), cards = await boardCards(), F = await files(), ran = j.filter((x) => x.ok === true || x.ok === false);
  box.innerHTML = rings('Очередь и загрузка', ring('успешные действия', ran.length ? ran.filter((x) => x.ok).length / ran.length * 100 : NaN, ran.length ? `${ran.length} в журнале` : '', '#/events') + ring('задачи готовы', cards.length ? cards.filter((c) => c.col === 'done').length / cards.length * 100 : NaN, cards.length ? `${cards.length} на Доске` : '', '#/board') + ring('в работе', cards.length ? cards.filter((c) => c.col === 'doing').length / cards.length * 100 : NaN, '', '#/board') + ring('хранилище', st ? st.pct : NaN, stSub) + ring('память вкладки', heap ? heap.usedJSHeapSize / heap.jsHeapSizeLimit * 100 : NaN))
    + '<section class="panel tz-mount"><h2>Пульс · 14 суток</h2><div class="tz-chart" id="tzPulse"></div><p class="dim">Действия из журнала, файлы и карточки Доски по дням. Данные только этого браузера.</p></section>';
  const s = [['действия', perDay(j)], ['файлы', perDay(F)], ['карточки', perDay(cards)]];
  if (!s.some((x) => x[1].some(Boolean))) { box.querySelector('#tzPulse').outerHTML = '<p class="dim">Нет данных за 14 суток.</p>'; return; }
  chart(box.querySelector('#tzPulse'), { grid: { left: 30, right: 8, top: 26, bottom: 22 }, legend: { textStyle: { color: '#b9a28c' } }, tooltip: { trigger: 'axis' }, xAxis: { type: 'category', data: dayL(), boundaryGap: false }, yAxis: { type: 'value', minInterval: 1 }, series: s.map(([name, data]) => ({ name, data, type: 'line', smooth: true, symbol: 'none', areaStyle: { opacity: .28 } })) });
}

/* ---------- ref31: «Я / Устройство» — круговой центр ---------- */
async function me(alive) {
  const page = await waitFor('.cb .page-body .container-xl', alive); if (!page || !once(page, 'tzMe')) return;
  const st = await storagePct(), m = await safe(async () => (await mem()).mdb.facts.count(), null), F = await files(), cards = await boardCards();
  if (!alive()) return;
  const nodes = [['диалоги', list('nox.chat.threads').filter((t) => t.title !== 'Новый диалог').length, 'chat'], ['заметки', list('nox.notes').length, 'notes'], ['факты памяти', m, 'memory'], ['карточки', cards.length, 'board'], ['файлы', F.length, 'downloads'], ['события', list('nox.journal').length, 'events']];
  const name = localStorage.getItem('nox.user.name') || 'Создатель';
  page.prepend(H(`<section class="panel tz-orbit" id="tzMe" aria-label="Мои данные в этом браузере"><div class="tz-o"><div class="tz-o-c">${ring('хранилище', st ? st.pct : NaN, st ? mb(st.used) : '')}<b>${esc(name)}</b></div>${nodes.map(([t, n, h], i) => { const a = i / nodes.length * 2 * Math.PI - Math.PI / 2; return `<a class="tz-o-n" href="#/${h}" style="left:${(50 + 41 * Math.cos(a)).toFixed(2)}%;top:${(50 + 41 * Math.sin(a)).toFixed(2)}%"><b>${n ?? '—'}</b><span>${t}</span></a>`; }).join('')}</div><p class="dim">Счётчики — из этого браузера. Нажмите узел, чтобы открыть раздел.</p></section>`));
}

/* ---------- PG24: кольца обучения ---------- */
async function training(alive) {
  const cont = await waitFor('.cb .container-xl, .cb', alive); if (!cont) return;
  const paint = async () => {
    const { all, dayKey } = await nx(), cards = await safe(() => all('card'), []); if (!alive()) return;
    let box = view().querySelector('#tzTr'); const host = view().querySelector('.cb .page-body .container-xl') || view().querySelector('.cb'); if (!host) return;
    if (!box) { box = H('<div id="tzTr"></div>'); host.prepend(box); }
    const now = Date.now(), seen = cards.filter((c) => c.fsrs && c.fsrs.state !== 0), due = seen.filter((c) => +new Date(c.fsrs.due) <= now).length, review = seen.filter((c) => c.fsrs.state === 2).length, today = cards.filter((c) => c.fsrs?.last_review && dayKey(new Date(c.fsrs.last_review)) === dayKey()).length;
    const html = rings('Прогресс', ring('изучено', cards.length ? seen.length / cards.length * 100 : NaN, cards.length ? `${seen.length} из ${cards.length}` : '') + ring('закреплено', cards.length ? review / cards.length * 100 : NaN, cards.length ? `${review} карт.` : '') + ring('повторено сегодня', today + due ? today / (today + due) * 100 : NaN, today + due ? `${today}, осталось ${due}` : ''));
    if (box.dataset.h !== html) { box.dataset.h = html; box.innerHTML = html; }
  };
  await paint(); const t = setInterval(() => { if (!alive()) return clearInterval(t); paint(); }, 2500);
}

/* ---------- DES-SEC-008: советники — квоты кольцами, роли, закрепить, спросить ---------- */
async function advisors(alive) {
  const host = await waitFor('.adv18', alive); if (!host || !once(view(), 'tzAdv')) return;
  const d = await safe(() => fetch('./data/advisors_free.json').then((r) => r.json()), null), P = d?.providers || []; if (!P.length || !alive()) return;
  const rpd = (p) => +(p.rpd || p.daily || p.limit_day || 0), tot = P.reduce((a, p) => a + (+p.rpm || 0), 0), top = Math.max(...P.map(rpd), 0);
  const roles = { general: 'общий разбор', research: 'поиск и факты', fallback: 'запасной', code: 'код', critic: 'критика' };
  const node = H('<div id="tzAdv"></div>'); host.after(node);
  const paint = () => {
    const pin = new Set(list('nox.adv.pin')), log = list('nox.adv.log').slice(0, 8);
    const R = [...new Set(P.map((p) => p.role))].sort((a, b) => (pin.has(b) ? 1 : 0) - (pin.has(a) ? 1 : 0));
    node.innerHTML = rings('Квоты по файлу конфигурации (это не живой статус)', P.map((p) => ring(`волна ${p.prio}`, top ? rpd(p) / top * 100 : (tot ? p.rpm / tot * 100 : NaN), top ? `${rpd(p)} в сутки` : `${p.rpm} в минуту`)).join(''))
      + `<section class="panel"><h2>Роли</h2><div class="tz-roles">${R.map((r) => `<article class="tz-role" data-pin="${pin.has(r) ? 1 : 0}"><b>${esc(roles[r] || r)}</b><small>${P.filter((p) => p.role === r).length} советн.</small><div class="tz-bar"><button type="button" data-ask="${esc(r)}">Спросить в Резонансе</button><button type="button" data-pinr="${esc(r)}" aria-pressed="${pin.has(r)}">${pin.has(r) ? 'Закреплено' : 'Закрепить'}</button></div></article>`).join('')}</div>
      <h3>Журнал обращений отсюда</h3>${log.length ? `<ul class="tz-ul">${log.map((x) => `<li>${new Date(x.ts).toLocaleString('ru-RU')} — ${esc(roles[x.role] || x.role)} → черновик в чате</li>`).join('')}</ul>` : '<p class="dim">Обращений ещё не было.</p>'}</section>`;
  };
  node.addEventListener('click', (e) => { const a = e.target.closest('[data-ask]'), p = e.target.closest('[data-pinr]');
    if (a) { const log = list('nox.adv.log'); log.unshift({ ts: Date.now(), role: a.dataset.ask }); save('nox.adv.log', log.slice(0, 40)); toChat(`Нужен совет (роль: ${roles[a.dataset.ask] || a.dataset.ask}). Вопрос: `); }
    if (p) { const s = new Set(list('nox.adv.pin')), k = p.dataset.pinr; s.has(k) ? s.delete(k) : s.add(k); save('nox.adv.pin', [...s]); paint(); } });
  paint();
}

/* ---------- PG22: настройки — разделы слева, выбранный раздел справа ---------- */
const SET_IC = ['sun', 'palette', 'color-swatch', 'cpu', 'layout-grid', 'sparkles', 'topology-star-ring-3', 'layout-dashboard', 'download', 'edit', 'package', 'route', 'heart-rate-monitor', 'database', 'bell', 'user'];
async function settings(alive) {
  const orbit = await waitFor('.ref-orbit', alive); if (!orbit || !once(view(), 'tzSet')) return;
  await new Promise((ok) => setTimeout(ok, 350)); if (!alive()) return;
  const page = orbit.parentElement, secs = [...page.querySelectorAll(':scope > .ref-orbit > section, :scope > section')];
  if (secs.length < 3) return;
  /* именованные группы разделов; на плитке — текущее значение из самого раздела (живые плитки) */
  const GROUPS = [['Внешний вид', /миров|Оформление|цветов|материалов|атмосфер|Слой FX/i], ['Работа и скорость', /Качество|Звук|Живой канал|Рабочее место/i], ['Приложение и данные', /./]];
  const title = (x) => x.querySelector('h2')?.textContent || 'Раздел', grp = secs.map((x) => GROUPS.findIndex(([, re]) => re.test(title(x))));
  const btn = (x, i) => `<button type="button" data-i="${i}">${icon(SET_IC[i % SET_IC.length], 40)}<b>${esc(title(x))}</b><small></small></button>`;
  const nav = H(`<nav class="tz-setnav" id="tzSet" aria-label="Разделы настроек">${GROUPS.map(([g], k) => `<h4 class="tz-grp">${g}</h4>` + secs.map((x, i) => (grp[i] === k ? btn(x, i) : '')).join('')).join('')}</nav>`);
  const live = () => nav.querySelectorAll('button[data-i]').forEach((b) => { const x = secs[+b.dataset.i], on = x.querySelector('.tile[aria-pressed="true"] b'); b.querySelector('small').textContent = on ? on.textContent.trim() : /PWA/.test(title(x)) ? (navigator.onLine ? 'в сети' : 'без сети') : ''; });
  live(); nav.style.setProperty('grid-auto-rows', 'min-content', 'important'); document.addEventListener('nox:style', live); page.addEventListener('click', () => setTimeout(live, 80));
  const wrap = H('<div class="tz-set"><div class="tz-setb"><button type="button" class="tz-back">← Разделы</button></div></div>'), body = wrap.querySelector('.tz-setb');
  wrap.prepend(nav); orbit.before(wrap); secs.forEach((s) => body.append(s)); orbit.remove();
  const show = (i, open) => { secs.forEach((s, k) => { s.hidden = k !== i; }); nav.querySelectorAll('button').forEach((b) => b.setAttribute('aria-current', String(+b.dataset.i === i))); wrap.dataset.open = open ? '1' : ''; save('nox.set.sec', i); };
  const start = Math.max(0, secs.findIndex((s) => s.querySelector('#hSch')));
  show(Math.min(secs.length - 1, J('nox.set.sec', start)), false);
  nav.addEventListener('click', (e) => { const b = e.target.closest('[data-i]'); if (b) { show(+b.dataset.i, true); if (matchMedia('(max-width:760px)').matches) wrap.scrollIntoView(); } });
  body.querySelector('.tz-back').addEventListener('click', () => { wrap.dataset.open = ''; });
}

/* ---------- downloads: график из журнала файлов ---------- */
async function downloads(alive) {
  const host = await waitFor('#p1bDl', alive); if (!host) return;
  const paint = async () => {
    const F = await files(); if (!alive()) return;
    let box = view().querySelector('#tzDl'); if (!box) { box = H('<section class="panel" id="tzDl"></section>'); host.after(box); }
    const ext = {}; F.forEach((f) => { const e = (String(f.name).match(/\.([a-z0-9]{1,5})$/i)?.[1] || 'др').toLowerCase(); ext[e] = (ext[e] || 0) + (f.size || 0); });
    box.innerHTML = F.length ? '<h2>Объём копий</h2><div class="tz-2"><div class="tz-chart" data-c="day"></div><div class="tz-chart" data-c="ext"></div></div><p class="dim">Слева — файлов по дням за 14 суток, справа — байты по типам. Пауза и докачка относятся к серверным загрузкам: без сервера — нет данных.</p>' : '<h2>Объём копий</h2><p class="dim">Нет данных: в журнале пока нет файлов. График появится после первого экспорта или приёма файла.</p>';
    if (!F.length) return;
    chart(box.querySelector('[data-c=day]'), { grid: { left: 30, right: 8, top: 10, bottom: 22 }, tooltip: {}, xAxis: { type: 'category', data: dayL() }, yAxis: { type: 'value', minInterval: 1 }, series: [{ type: 'bar', data: perDay(F) }] });
    const e = Object.entries(ext).sort((a, b) => b[1] - a[1]).slice(0, 8);
    chart(box.querySelector('[data-c=ext]'), { grid: { left: 46, right: 60, top: 6, bottom: 6 }, tooltip: { formatter: (p) => `.${esc(p.name)}: ${mb(p.value)}` }, xAxis: { type: 'value', show: false }, yAxis: { type: 'category', data: e.map((x) => x[0]).reverse() }, series: [{ type: 'bar', data: e.map((x) => x[1]).reverse(), label: { show: true, position: 'right', color: '#b9a28c', formatter: (p) => mb(p.value) } }] });
  };
  await paint(); const h = () => { if (!alive()) return document.removeEventListener('nox:file-logged', h); paint(); }; document.addEventListener('nox:file-logged', h);
}

/* ---------- release: радар матрицы и гистограмма Атласа ---------- */
async function release(alive) {
  const grid = await waitFor('.hb-mx', alive); if (!grid || !once(view(), 'tzRel')) return;
  const inv = await safe(() => fetch('./data/inventory.json').then((r) => r.json()), null), items = inv?.items || [];
  const box = H('<section class="panel" id="tzRel"><h2>Радар и гистограмма</h2><div class="tz-2"><div class="tz-chart tz-tall" data-c="r"></div><div class="tz-chart tz-tall" data-c="h"></div></div><p class="dim">Радар — позиции матрицы 10+10+10 по группам (самооценка из этой страницы). Гистограмма — статусы Атласа по группам из data/inventory.json.</p></section>');
  view().querySelector('#rlChk')?.closest('.panel')?.before(box);
  const cells = [...grid.querySelectorAll('.hb-c')], G = [['A', 'Анимация'], ['R', 'Рендер'], ['U', 'Интерфейс']];
  const n = (g, st) => cells.filter((c) => c.querySelector('b').textContent.startsWith(g) && c.dataset.st === st).length;
  chart(box.querySelector('[data-c=r]'), { legend: { bottom: 0, textStyle: { color: '#b9a28c' } }, tooltip: {}, radar: { indicator: G.map(([, name]) => ({ name, max: 10 })), splitArea: { show: false }, splitLine: { lineStyle: { color: 'rgba(222,170,110,.22)' } }, radius: '62%' }, series: [{ type: 'radar', data: ['SOURCE', 'PARTIAL', 'HOLD'].map((st) => ({ name: st, value: G.map(([g]) => n(g, st)), areaStyle: { opacity: .18 } })) }] });
  const gr = [...new Set(items.map((i) => i.group))];
  if (!gr.length) { box.querySelector('[data-c=h]').textContent = 'Нет данных: inventory.json не прочитан.'; return; }
  chart(box.querySelector('[data-c=h]'), { grid: { left: 92, right: 12, top: 8, bottom: 44 }, legend: { bottom: 0, textStyle: { color: '#b9a28c' } }, tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } }, xAxis: { type: 'value' }, yAxis: { type: 'category', data: gr, axisLabel: { color: '#b9a28c', width: 86, overflow: 'truncate' } }, series: ['есть', 'частично', 'нет'].map((st) => ({ name: st, type: 'bar', stack: 's', data: gr.map((g) => items.filter((i) => i.group === g && i.status === st).length) })) });
}

/* ---------- ref11: дайджест — статья-герой и ряд «Продолжить» ---------- */
async function digest(alive) {
  const md = await waitFor('.nx-md', alive); if (!md || !once(view(), 'tzDg')) return;
  const { all, dayKey } = await nx(), ag = await safe(() => all('agenda'), []), rk = await safe(() => all('risk'), []), cards = await boardCards(), notes = list('nox.notes');
  const { recent } = await import('../canon.js'), { byId } = await import('../routes.js');
  if (!alive()) return;
  const plan = ag.filter((a) => a.day === dayKey() && !a.done).sort((a, b) => String(a.time).localeCompare(String(b.time)))[0], doing = cards.find((c) => c.col === 'doing'), risk = [...rk].sort((a, b) => (b.p || 0) * (b.i || 0) - (a.p || 0) * (a.i || 0))[0], note = [...notes].sort((a, b) => at(b) - at(a))[0];
  const h = plan ? ['Ближайшее по плану', `${plan.time || ''} ${plan.text}`, 'agenda'] : doing ? ['Сейчас в работе', doing.title, 'board'] : risk ? ['Главный риск', risk.name, 'risks'] : note ? ['Последняя заметка', note.t.slice(0, 120), 'notes'] : ['Сегодня пусто', 'Добавьте дело в план дня — оно станет главной темой сводки.', 'agenda'];
  const rec = recent().filter((r) => r.id !== 'digest' && r.id !== 'home' && byId(r.id)).slice(0, 8);
  const box = H(`<div id="tzDg"><a class="tz-hero" href="#/${h[2]}" style="background-image:linear-gradient(0deg,rgba(14,10,8,.94),rgba(14,10,8,.15)),url(./vendor/pics/docs.webp)"><small>${esc(h[0])}</small><b>${esc(h[1])}</b><span>Открыть →</span></a><h2 class="tz-h">Продолжить</h2>${rec.length ? `<div class="tz-shelf">${rec.map((r) => `<a href="#/${r.id}"><img src="${pick(PIC.includes(r.id) ? r.id : 'docs', 200, 125)}" alt="" loading="lazy"><b>${esc(byId(r.id).title.replace(/ \(.*/, ''))}</b></a>`).join('')}</div>` : '<p class="dim">Пока нечего продолжать.</p>'}</div>`);
  md.before(box);
}

/* ---------- PG08: доска — рейка слева, док справа, канбан/список/календарь ---------- */
async function board(alive) {
  const cols = await waitFor('#bdC', alive); if (!cols || !once(view(), 'tzBd')) return;
  const wrap = H('<div class="tz-bd" id="tzBd"><aside class="panel tz-rail" aria-label="Вид и колонки"></aside><div class="tz-mid"><div class="tz-alt" hidden></div></div><aside class="panel tz-dock" aria-label="Карточка и сроки"></aside></div>');
  cols.before(wrap); const mid = wrap.querySelector('.tz-mid'), alt = wrap.querySelector('.tz-alt'), rail = wrap.querySelector('.tz-rail'), dock = wrap.querySelector('.tz-dock'); mid.prepend(cols);
  let mode = J('nox.board.view', 'kanban'), only = '', sel = '', month = new Date();
  const paint = async () => {
    const B = await boardMain(); if (!alive() || !wrap.isConnected) return;
    const C = B?.cols || [...cols.querySelectorAll('.bd-col')].map((c) => ({ id: c.dataset.col, title: c.querySelector('h2').firstChild.textContent.trim(), cards: [] }));
    const all = C.flatMap((c) => c.cards.map((k) => ({ ...k, col: c.id, colTitle: c.title })));
    rail.innerHTML = `<h2>Вид</h2><div class="tz-col">${[['kanban', 'Канбан'], ['list', 'Список'], ['cal', 'Календарь']].map(([k, t]) => `<button type="button" data-view="${k}" aria-pressed="${mode === k}">${t}</button>`).join('')}</div><h2>Колонка</h2><div class="tz-col">${[{ id: '', title: 'Все', cards: all }, ...C].map((c) => `<button type="button" data-only="${c.id}" aria-pressed="${only === c.id}">${esc(c.title)} · ${c.cards.length}</button>`).join('')}</div>`;
    const k = all.find((x) => x.id === sel), due = all.filter((x) => x.due && x.col !== 'done').sort((a, b) => a.due.localeCompare(b.due)).slice(0, 6);
    dock.innerHTML = `<h2>Карточка</h2>${k ? `<p><b>${esc(k.title)}</b></p><p class="dim">${esc(k.colTitle)}${k.due ? ' · срок ' + esc(k.due) : ''}</p><p>${esc(k.note || 'без заметки')}</p><button type="button" data-ask="1">Обсудить в Резонансе</button>` : '<p class="dim">Выберите карточку.</p>'}<h2>Ближайшие сроки</h2>${due.length ? `<ul class="tz-ul">${due.map((x) => `<li><button type="button" class="tz-link" data-sel="${x.id}">${esc(x.due)} · ${esc(x.title)}</button></li>`).join('')}</ul>` : '<p class="dim">Сроков нет. Срок задаётся кнопкой правки карточки.</p>'}`;
    cols.hidden = mode !== 'kanban'; alt.hidden = mode === 'kanban';
    cols.querySelectorAll('.bd-col').forEach((c) => { c.hidden = !!only && c.dataset.col !== only; });
    const L = all.filter((x) => !only || x.col === only);
    if (mode === 'list') alt.innerHTML = `<section class="panel">${L.length ? `<table class="tz-t"><thead><tr><th>Задача</th><th>Колонка</th><th>Срок</th></tr></thead><tbody>${L.map((x) => `<tr><td><button type="button" class="tz-link" data-sel="${x.id}">${esc(x.title)}</button></td><td>${esc(x.colTitle)}</td><td>${esc(x.due || '—')}</td></tr>`).join('')}</tbody></table>` : '<p class="dim">Карточек нет.</p>'}</section>`;
    if (mode === 'cal') { const y = month.getFullYear(), m = month.getMonth(), first = (new Date(y, m, 1).getDay() + 6) % 7, n = new Date(y, m + 1, 0).getDate(), z = (v) => String(v).padStart(2, '0');
      alt.innerHTML = `<section class="panel"><div class="tz-bar"><button type="button" data-mon="-1" aria-label="Прошлый месяц">←</button><b>${month.toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' })}</b><button type="button" data-mon="1" aria-label="Следующий месяц">→</button></div><div class="tz-cal">${['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'].map((d) => `<i>${d}</i>`).join('')}${'<span></span>'.repeat(first)}${Array.from({ length: n }, (_, i) => { const key = `${y}-${z(m + 1)}-${z(i + 1)}`; return `<div><em>${i + 1}</em>${L.filter((x) => x.due === key).map((x) => `<button type="button" class="tz-link" data-sel="${x.id}">${esc(x.title)}</button>`).join('')}</div>`; }).join('')}</div>${L.some((x) => x.due) ? '' : '<p class="dim">Нет карточек со сроком.</p>'}</section>`; }
  };
  wrap.addEventListener('click', async (e) => { const q = (a) => e.target.closest(`[data-${a}]`);
    if (q('view')) { mode = q('view').dataset.view; save('nox.board.view', mode); } else if (q('only')) only = q('only').dataset.only; else if (q('sel')) sel = q('sel').dataset.sel; else if (q('mon')) month = new Date(month.getFullYear(), month.getMonth() + +q('mon').dataset.mon, 1);
    else if (q('ask')) { const k = (await boardCards()).find((x) => x.id === sel); if (k) toChat(`Помоги с задачей «${k.title}». ${k.note || ''}`); return; }
    else { const c = e.target.closest('.bd-card'); if (!c) return; sel = c.dataset.id; }
    paint(); });
  let t = 0; new MutationObserver(() => { clearTimeout(t); t = setTimeout(paint, 120); }).observe(cols, { childList: true, subtree: true });
  paint();
}

/* ---------- ref21: холст Excalidraw внутри заметок ---------- */
async function notes(alive) {
  const tabN = await waitFor('#ntTabN', alive); if (!tabN || !once(view(), 'tzCv')) return;
  const bar = tabN.parentElement, btn = H('<button type="button" class="c1-btn" role="tab" id="tzCv" aria-selected="false">Холст</button>'); bar.append(btn);
  const pane = H('<div id="tzCvP" hidden><p class="c1-dim">Холст Excalidraw хранится в этом браузере.</p></div>'); bar.after(pane);
  const sibs = () => [...pane.parentElement.children].filter((n) => n !== pane && n !== bar && n.id !== 'ntM');
  let was = null;
  btn.addEventListener('click', () => { if (!pane.hidden) return; was = sibs().map((n) => [n, n.hidden]); was.forEach(([n]) => { n.hidden = true; }); pane.hidden = false; btn.setAttribute('aria-selected', 'true'); btn.dataset.v = 'brand'; bar.querySelectorAll('[role=tab]').forEach((t) => { if (t !== btn) { t.dataset.v = ''; t.setAttribute('aria-selected', 'false'); } });
    if (!pane.querySelector('iframe')) pane.append(H('<iframe src="./apps/whiteboard/index.html" title="Холст" class="tz-canvas"></iframe>')); });
  bar.addEventListener('click', (e) => { const t = e.target.closest('[role=tab]'); if (!t || t === btn || pane.hidden) return; pane.hidden = true; btn.dataset.v = ''; btn.setAttribute('aria-selected', 'false'); was?.forEach(([n, h]) => { n.hidden = h; }); const inbox = t.id === 'ntTabI'; const pn = view().querySelector('#ntPaneN'), pi = view().querySelector('#ntPaneI'); if (pn) pn.hidden = inbox; if (pi) pi.hidden = !inbox; t.dataset.v = 'brand'; t.setAttribute('aria-selected', 'true'); });
}

/* ---------- PG16: проекты — этапы на диаграмме Ганта (готовый DHTMLX Gantt, MIT; здесь только адаптер) ---------- */
const DAY = 864e5, iso = (d) => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
let ganttWired = false, ganttRedraw = null;
function ganttShow(box, S, redraw) {
  const g = window.gantt; ganttRedraw = redraw;
  box.style.height = Math.min(520, 96 + S.length * 34) + 'px';
  if (!ganttWired) {
    ganttWired = true; g.setSkin?.('dark'); g.i18n.setLocale('ru');
    Object.assign(g.config, { date_format: '%Y-%m-%d', drag_links: false, details_on_dblclick: false, columns: [{ name: 'text', label: 'Этап', width: 230, tree: true }, { name: 'start_date', label: 'Начало', align: 'center', width: 96 }, { name: 'duration', label: 'Дней', align: 'center', width: 56 }] });
    /* перетаскивание и прогресс сразу сохраняются в тот же список этапов этого браузера */
    g.attachEvent('onAfterTaskDrag', (id) => { const t = g.getTask(id); save('nox.gantt', list('nox.gantt').map((s) => (s.id === String(id) ? { ...s, start: iso(t.start_date), end: iso(new Date(+t.end_date - DAY)), progress: Math.round((t.progress || 0) * 100) } : s))); ganttRedraw(); });
  }
  box.style.setProperty('--dhx-gantt-task-background', '#a9661f');
  g.init(box); g.clearAll();
  g.parse({ data: S.map((s) => ({ id: s.id, text: `${s.project}: ${s.name}`, start_date: s.start, end_date: iso(new Date(+new Date(s.end + 'T00:00') + DAY)), progress: (s.progress || 0) / 100 })) });
}
async function projects(alive) {
  const add = await waitFor('#pAdd', alive); if (!add) return;
  const cb = view().querySelector('.cb'), { mdb } = await mem();
  const paint = async () => {
    if (!alive() || !cb.querySelector('#pAdd') || cb.querySelector('#tzGn')) return;
    const node = H('<div class="container-xl" id="tzGn"><section class="panel"><h2>Этапы (Гант)</h2><div class="tz-bar tz-gform"><select aria-label="Проект"></select><input aria-label="Название этапа" placeholder="Этап"><input type="date" aria-label="Начало"><input type="date" aria-label="Конец"><button type="button" data-add="1">Добавить этап</button></div><p class="dim" role="status"></p><div class="tz-gantt"></div><ul class="tz-ul"></ul></section></div>');
    cb.querySelector('.page-body').append(node);
    const ps = await mdb.projects.toArray(), sel = node.querySelector('select'), [name, from, to] = node.querySelectorAll('input'), msg = node.querySelector('p');
    sel.innerHTML = ps.length ? ps.map((p) => `<option>${esc(p.name)}</option>`).join('') : '<option value="">сначала создайте проект</option>';
    from.value = new Date().toISOString().slice(0, 10); to.value = new Date(Date.now() + 6 * 864e5).toISOString().slice(0, 10);
    const draw = async () => {
      const S = list('nox.gantt').filter((s) => ps.some((p) => p.name === s.project)), box = node.querySelector('.tz-gantt');
      node.querySelector('ul').innerHTML = S.map((s) => `<li>${esc(s.project)} · ${esc(s.name)} · ${s.start} — ${s.end} · ${s.progress || 0}% <button type="button" data-step="${s.id}">+25%</button> <button type="button" data-del="${s.id}">Удалить</button></li>`).join('');
      if (!S.length) { window.gantt?.clearAll(); box.innerHTML = ''; box.style.height = ''; msg.textContent = 'Этапов нет. Даты вводите вы — ничего не додумывается.'; return; }
      msg.textContent = '';
      if (!document.getElementById('tz-gcss')) document.head.append(H('<link id="tz-gcss" rel="stylesheet" href="./vendor/dhtmlx-gantt/dhtmlxgantt.css">'));
      await loadScript('./vendor/dhtmlx-gantt/dhtmlxgantt.js'); if (!box.isConnected) return;
      ganttShow(box, S, draw);
    };
    node.addEventListener('click', (e) => { const d = e.target.closest('[data-del]'), st = e.target.closest('[data-step]'), a = e.target.closest('[data-add]'); let S = list('nox.gantt');
      if (a) { if (!sel.value) return (msg.textContent = 'Сначала создайте проект.'); if (!name.value.trim()) { name.focus(); return (msg.textContent = 'Введите название этапа.'); } if (!from.value || !to.value || to.value < from.value) return (msg.textContent = 'Конец не может быть раньше начала.'); S.push({ id: 's' + Date.now().toString(36), project: sel.value, name: name.value.trim(), start: from.value, end: to.value, progress: 0 }); name.value = ''; }
      else if (st) S = S.map((s) => (s.id === st.dataset.step ? { ...s, progress: ((s.progress || 0) + 25) % 125 } : s)); else if (d) S = S.filter((s) => s.id !== d.dataset.del); else return;
      save('nox.gantt', S); draw(); });
    draw();
  };
  await paint(); let t = 0; new MutationObserver(() => { clearTimeout(t); t = setTimeout(paint, 80); }).observe(cb, { childList: true });
}

/* ---------- ref21: установка — рейка платформ ---------- */
const PLAT = [['android', 'Android', ['Откройте сайт NOX в Chrome.', 'Меню ⋮ → «Установить приложение».', 'Либо установите APK из раздела «Загрузки», если он выдан владельцем.']], ['windows', 'Windows', ['Откройте сайт в Edge или Chrome.', 'Значок установки в адресной строке → «Установить».', 'Запуск — из меню «Пуск».']], ['mac', 'macOS', ['Chrome/Edge: значок установки в адресной строке.', 'Safari: «Файл» → «Добавить в Dock».']], ['ios', 'iPhone / iPad', ['Откройте сайт в Safari.', 'Кнопка «Поделиться» → «На экран „Домой“».']], ['linux', 'Linux', ['Chrome/Chromium: значок установки в адресной строке → «Установить».']]];
async function install(alive) {
  const c = await waitFor('#p1bInst', alive); if (!c || !once(view(), 'tzIn')) return;
  const ua = navigator.userAgent, here = /Android/.test(ua) ? 'android' : /iPhone|iPad/.test(ua) ? 'ios' : /Windows/.test(ua) ? 'windows' : /Mac OS/.test(ua) ? 'mac' : 'linux';
  const page = c.parentElement, kids = [...page.children];
  const wrap = H(`<div class="tz-inst" id="tzIn"><nav class="panel tz-rail" aria-label="Платформы"><h2>Платформы</h2><div class="tz-col">${PLAT.map(([k, t]) => `<button type="button" data-p="${k}">${t}${k === here ? ' · это устройство' : ''}</button>`).join('')}</div></nav><div class="tz-mid"><section class="panel" data-steps></section></div></div>`);
  page.prepend(wrap); const mid = wrap.querySelector('.tz-mid'); kids.forEach((k) => mid.append(k));
  const show = (k) => { const p = PLAT.find((x) => x[0] === k); wrap.querySelectorAll('[data-p]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.p === k))); wrap.querySelector('[data-steps]').innerHTML = `<h2>${p[1]}: как установить</h2><ol>${p[2].map((s) => `<li>${esc(s)}</li>`).join('')}</ol>`; };
  wrap.addEventListener('click', (e) => { const b = e.target.closest('[data-p]'); if (b) show(b.dataset.p); }); show(here);
}

/* ---------- ref05: мозг — граф локальных связей ---------- */
async function brain(alive) {
  const page = await waitFor('.page', alive); if (!page || !once(view(), 'tzBr')) return;
  const { mdb } = await mem(), facts = await safe(() => mdb.facts.toArray(), []), prj = await safe(() => mdb.projects.toArray(), []), notes = list('nox.notes');
  if (!alive()) return;
  const box = H('<section class="panel" id="tzBr"><h2>Граф этого браузера</h2></section>'); page.querySelector('.page-h, .page-header')?.after(box); if (!box.isConnected) page.prepend(box);
  if (!facts.length && !notes.length && !prj.length) { box.insertAdjacentHTML('beforeend', '<p class="dim">Нет данных: нет фактов памяти, заметок и проектов. Серверный слой памяти появится после подключения.</p>'); return; }
  const E = [{ data: { id: 'nox', label: 'NOX' } }], hub = (id, label) => { E.push({ data: { id, label } }, { data: { source: 'nox', target: id } }); };
  const leaf = (parent, id, label, href) => E.push({ data: { id, label: String(label).slice(0, 28), href } }, { data: { source: parent, target: id } });
  if (facts.length) { hub('hf', 'память'); facts.slice(0, 40).forEach((f, i) => leaf('hf', 'f' + i, f.text, 'memory')); }
  if (prj.length) { hub('hp', 'проекты'); prj.slice(0, 20).forEach((p, i) => leaf('hp', 'p' + i, p.name, 'projects')); }
  if (notes.length) { hub('hn', 'заметки'); const tags = new Set(); notes.slice(0, 40).forEach((n, i) => { leaf('hn', 'n' + i, n.t, 'notes'); (String(n.t).match(/#[\p{L}\p{N}_-]{2,30}/gu) || []).forEach((g) => { const id = 't' + g.toLowerCase(); if (!tags.has(id)) { tags.add(id); E.push({ data: { id, label: g } }); } E.push({ data: { source: 'n' + i, target: id } }); }); }); }
  const g = H('<div class="tz-graph" role="img" aria-label="Граф связей фактов, заметок и проектов"></div>'); box.append(g);
  await loadScript('./vendor/cytoscape/cytoscape.min.js'); if (!g.isConnected) return;
  const cy = window.cytoscape({ container: g, elements: E, layout: { name: 'cose', animate: false }, style: [{ selector: 'node', style: { label: 'data(label)', color: '#f3e9dc', 'font-size': 10, 'background-color': '#c8704e', width: 14, height: 14, 'text-wrap': 'ellipsis', 'text-max-width': 110 } }, { selector: '#nox', style: { width: 34, height: 34, 'background-color': '#e8a254' } }, { selector: 'edge', style: { width: 1, 'line-color': 'rgba(222,170,110,.4)' } }] });
  cy.on('tap', 'node', (ev) => { const h = ev.target.data('href'); if (h) location.hash = '#/' + h; });
}

/* ---------- ref22: входящее — правый док выбранной записи ---------- */
async function inbox(alive) {
  const l = await waitFor('#inL', alive); if (!l || !once(view(), 'tzIx')) return;
  const pane = view().querySelector('#ntPaneI'), wrap = H('<div class="tz-ix" id="tzIx"><div class="tz-mid"></div><aside class="panel tz-dock" aria-label="Разбор записи"></aside></div>'), mid = wrap.querySelector('.tz-mid'), dock = wrap.querySelector('.tz-dock');
  [...pane.children].forEach((k) => mid.append(k)); pane.append(wrap);
  let sel = '';
  const paint = async () => {
    const { pdb1 } = await p1(), all = await pdb1.inbox.toArray(); if (!alive()) return;
    const x = all.find((i) => i.id === sel), by = {}; all.forEach((i) => { by[i.state || 'new'] = (by[i.state || 'new'] || 0) + 1; });
    dock.innerHTML = `<h2>Запись</h2>${x ? `<p>${esc(x.text || x.name || '(пусто)')}</p><p class="dim">${new Date(x.ts).toLocaleString('ru-RU')}</p><div class="tz-col"><button type="button" data-ask="1">Разобрать в Резонансе</button><button type="button" data-copy="1">Копировать</button></div>` : '<p class="dim">Выберите запись слева.</p>'}<h2>Всего</h2><ul class="tz-ul"><li>новых: ${by.new || 0}</li><li>разобрано: ${all.length - (by.new || 0)}</li></ul>`;
    dock.onclick = (e) => { if (e.target.closest('[data-ask]') && x) toChat('Разбери входящую запись и предложи действие:\n' + (x.text || x.name || '')); if (e.target.closest('[data-copy]') && x) navigator.clipboard?.writeText(x.text || x.name || ''); };
  };
  mid.addEventListener('click', (e) => { const li = e.target.closest('#inL [data-id]'); if (li) { sel = li.dataset.id; mid.querySelectorAll('#inL [data-id]').forEach((n) => n.toggleAttribute('data-sel', n === li)); paint(); } });
  new MutationObserver(paint).observe(l, { childList: true }); paint();
}

/* ---------- ref14: повестка — таймер кольцом и Гант дня ---------- */
async function agenda(alive) {
  const tm = await waitFor('#tm', alive); if (!tm || !once(view(), 'tzTm')) return;
  const ringBox = H('<div class="tz-tm" id="tzTm"></div>'); tm.before(ringBox); ringBox.append(tm);
  let total = 25 * 60; view().querySelector('#tmGo')?.addEventListener('click', () => { total = 25 * 60; }); view().querySelector('#tmBr')?.addEventListener('click', () => { total = 5 * 60; });
  const sync = () => { const [m, s] = tm.textContent.split(':').map(Number); ringBox.style.setProperty('--p', String(Math.max(0, Math.min(100, (m * 60 + s) / total * 100)))); };
  new MutationObserver(sync).observe(tm, { childList: true, characterData: true, subtree: true }); sync();
  const plan = view().querySelector('#plan'); if (!plan) return;
  const day = H('<section class="panel" id="tzDay"><h2>Гант дня</h2><div></div></section>'); plan.before(day);
  const draw = async () => {
    const { all, dayKey } = await nx(), items = (await safe(() => all('agenda'), [])).filter((a) => a.day === dayKey()); if (!alive()) return;
    const P = items.map((a) => { const m = String(a.time || '').match(/^(\d{1,2})[:.](\d{2})/); return m ? { ...a, min: +m[1] * 60 + +m[2] } : null; }).filter(Boolean).sort((a, b) => a.min - b.min);
    day.lastElementChild.innerHTML = P.length ? `<div class="tz-dg"><div class="tz-dg-h"><span></span><div>${[0, 6, 12, 18, 24].map((h) => `<i style="left:${h / 24 * 100}%">${h}</i>`).join('')}</div></div>${P.map((a, i) => { const end = Math.min(1440, P[i + 1] ? Math.max(a.min + 15, Math.min(P[i + 1].min, a.min + 60)) : a.min + 60); return `<div class="tz-dg-r"><span>${esc(a.time)} ${esc(a.text)}</span><div><b class="${a.done ? 'done' : ''}" style="left:${a.min / 14.4}%;width:${Math.max(1.5, (end - a.min) / 14.4)}%"></b></div></div>`; }).join('')}</div><p class="dim">Длительность не задаётся: полоса — до следующего дела, не дольше часа.</p>` : '<p class="dim">Нет дел со временем на сегодня.</p>';
  };
  draw(); let t = 0; new MutationObserver(() => { clearTimeout(t); t = setTimeout(draw, 120); }).observe(plan, { childList: true, subtree: true });
}

/* ---------- ref07: CRM — живые плитки 2×1 ---------- */
async function crm(alive) {
  const cr = await waitFor('#cr', alive); if (!cr || !once(view(), 'tzCr')) return;
  const box = H('<div class="tz-tiles" id="tzCr"></div>'); cr.before(box);
  const draw = async () => {
    const { all, dayKey } = await nx(), C = await safe(() => all('contact'), []); if (!alive()) return;
    const late = (c) => (c.every ? (c.last ? Math.floor((Date.now() - new Date(c.last).getTime()) / 864e5) - c.every : 0) : null);
    const L = C.filter((c) => late(c) > 0), today = C.filter((c) => c.last === dayKey()), next = C.filter((c) => c.every && late(c) <= 0).sort((a, b) => late(b) - late(a))[0];
    const tile = (t, v, s) => `<article class="tz-tile"><small>${t}</small><b>${v}</b><span>${esc(s)}</span></article>`;
    box.innerHTML = tile('Контактов', C.length, C.length ? C.slice(-3).map((c) => c.name).join(', ') : 'добавьте первый ниже') + tile('Пора написать', C.length ? L.length : '—', L.length ? L.slice(0, 3).map((c) => c.name).join(', ') : C.length ? 'никого' : 'Нет данных') + tile('На связи сегодня', C.length ? today.length : '—', today.length ? today.slice(0, 3).map((c) => c.name).join(', ') : C.length ? 'пока никого' : 'Нет данных') + tile('Следующий', next ? -late(next) + ' дн.' : '—', next ? next.name : 'Нет данных');
  };
  draw(); let t = 0; new MutationObserver(() => { clearTimeout(t); t = setTimeout(draw, 120); }).observe(cr, { childList: true, subtree: true });
}

/* ---------- ref11: кинотеатр — герой-плеер и полка «Продолжить» под ним ---------- */
async function cinema(alive) {
  const res = await waitFor('#pxRes', alive), media = await waitFor('media-controller', alive); if (!res || !media || !once(view(), 'tzCn')) return;
  const player = media.closest('section'); if (!player) return;
  const shelf = H('<div class="tz-cine-shelf" id="tzCn"></div>'), h = res.previousElementSibling;
  if (h?.tagName === 'H3') shelf.append(h); shelf.append(res); player.append(shelf);
  const t = view().querySelector('input[type=file]'); if (!t) return;
  const b = H('<button type="button" class="tz-open" id="tzCnOpen">Открыть видео</button>'); media.parentElement.before(b); b.onclick = () => t.click();
  const v = media.querySelector('video'); v?.addEventListener('loadedmetadata', () => { b.hidden = true; }); if (v?.readyState > 0) b.hidden = true;
}

/* ---------- DES: эффекты — комета-кромка и магнит (действуют на интерфейс, выключаются здесь же) ---------- */
export function applyFx() {
  const f = J('nox.fx.extra', {}), R = document.documentElement;
  R.toggleAttribute('data-fx-comet', !!f.comet); R.toggleAttribute('data-fx-magnet', !!f.magnet);
}
let magnetOn = false;
function magnet() {
  if (magnetOn) return; magnetOn = true; let cur = null;
  document.addEventListener('pointermove', (e) => { if (!document.documentElement.hasAttribute('data-fx-magnet') || e.pointerType !== 'mouse' || matchMedia('(prefers-reduced-motion:reduce)').matches) { if (cur) { cur.style.translate = ''; cur = null; } return; }
    const b = e.target.closest?.('button,.hm-tile,.tile,wa-button'); if (cur && cur !== b) cur.style.translate = ''; cur = b; if (!b) return; const r = b.getBoundingClientRect(), k = (v) => Math.max(-4, Math.min(4, v * .12)); b.style.translate = `${k(e.clientX - r.x - r.width / 2)}px ${k(e.clientY - r.y - r.height / 2)}px`; }, { passive: true });
}
async function effects(alive) {
  const page = await waitFor('.cb .page-body .container-xl, .cb', alive); if (!page || !once(view(), 'tzFx')) return;
  await new Promise((ok) => setTimeout(ok, 500)); if (!alive()) return;
  const host = view().querySelector('.cb .page-body .container-xl') || view().querySelector('.cb');
  const box = H(`<section class="panel" id="tzFx"><h2>Кромка и магнит</h2><div class="tz-2">${[['comet', 'Комета по кромке', 'Бегущий блик по краю панелей.'], ['magnet', 'Магнит кнопок', 'Кнопки и плитки чуть тянутся к курсору мыши.']].map(([k, t, d]) => `<article class="tz-fx" data-demo="${k}"><b>${t}</b><p class="dim">${d}</p><button type="button" data-fx="${k}">…</button></article>`).join('')}</div><p class="dim">Действует на весь интерфейс в этом браузере. При «уменьшить движение» не анимируется.</p></section>`);
  host.append(box);
  const paint = () => box.querySelectorAll('[data-fx]').forEach((b) => { const on = !!J('nox.fx.extra', {})[b.dataset.fx]; b.textContent = on ? 'Включено — выключить' : 'Включить'; b.setAttribute('aria-pressed', String(on)); });
  box.addEventListener('click', (e) => { const b = e.target.closest('[data-fx]'); if (!b) return; const f = J('nox.fx.extra', {}); f[b.dataset.fx] = !f[b.dataset.fx]; save('nox.fx.extra', f); applyFx(); paint(); });
  paint();
}

/* ---------- ref31: мир — правая колонка «небо и время» ---------- */
function sun(lat, lon, d = new Date()) { // высота солнца над горизонтом, градусы (приближение NOAA)
  const rad = Math.PI / 180, n = d.getTime() / 864e5 + 2440587.5 - 2451545, L = (280.46 + 0.9856474 * n) % 360, g = ((357.528 + 0.9856003 * n) % 360) * rad;
  const l = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * rad, e = 23.439 * rad, dec = Math.asin(Math.sin(e) * Math.sin(l)), ra = Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l));
  const gmst = (18.697374558 + 24.06570982441908 * n) % 24, ha = (gmst * 15 + lon) * rad - ra, la = lat * rad;
  return Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(ha)) / rad;
}
const SKY = [['Москва', 55.75, 37.62, 'Europe/Moscow'], ['Лондон', 51.5, -0.12, 'Europe/London'], ['Дубай', 25.2, 55.27, 'Asia/Dubai'], ['Дели', 28.6, 77.2, 'Asia/Kolkata'], ['Пекин', 39.9, 116.4, 'Asia/Shanghai'], ['Токио', 35.68, 139.69, 'Asia/Tokyo'], ['Нью-Йорк', 40.71, -74, 'America/New_York'], ['Сан-Паулу', -23.55, -46.63, 'America/Sao_Paulo']];
async function world(alive) {
  const map = await waitFor('#wcMap', alive); if (!map || !once(view(), 'tzSky')) return;
  const tabs = view().querySelector('#wTc'); if (!tabs) return;
  const root = tabs.parentElement, wrap = H('<div class="tz-wd"><div class="tz-mid"></div><aside class="panel tz-dock" id="tzSky" aria-label="Небо и языки"></aside></div>'), mid = wrap.querySelector('.tz-mid');
  tabs.before(wrap); ['#wTc', '#wTl', '#wTx'].forEach((s) => { const n = root.querySelector(s); if (n) mid.append(n); });
  const dock = wrap.querySelector('#tzSky'), lang = new Intl.DisplayNames(['ru'], { type: 'language' });
  const paint = () => { const now = new Date(), sky = SKY.map(([n, la, lo, tz]) => { const h = sun(la, lo, now); return `<li><span>${n}<small>${h > 0 ? 'день' : h > -6 ? 'сумерки' : 'ночь'} · солнце ${Math.round(h)}°</small></span><b>${now.toLocaleTimeString('ru-RU', { timeZone: tz, hour: '2-digit', minute: '2-digit' })}</b></li>`; }).join('');
    const mine = [...new Set(navigator.languages || [navigator.language])].slice(0, 5);
    dock.innerHTML = `<h2>Небо и время</h2><ul class="tz-sky">${sky}</ul><p class="dim">Высота солнца вычислена здесь по координатам города.</p><h2>Языки этого браузера</h2><ul class="tz-ul">${mine.map((c) => `<li>${esc((() => { try { return lang.of(c); } catch { return c; } })())} <small class="dim">${esc(c)}</small></li>`).join('')}</ul>`; };
  paint(); const t = setInterval(() => { if (!alive() || !dock.isConnected) return clearInterval(t); paint(); }, 30000);
}

const MAP = { status: (a) => dashRings('status', a), dispatcher: (a) => dashRings('dispatcher', a), me, training, advisors, settings, downloads, release, digest, board, notes, projects, install, brain, inbox: async (a) => { await inbox(a); }, agenda, crm, cinema, effects, world };
if (!document.getElementById('tz-css')) document.head.append(H(`<link id="tz-css" rel="stylesheet" href="${new URL('./tz.css', import.meta.url).href}">`));
applyFx(); magnet();
let last = '';
const run = (id) => { if (id !== last) seq++; const s = seq; last = id;   /* повторный route-ready того же маршрута не отменяет уже идущую доводку */ const f = Object.hasOwn(MAP, id) ? MAP[id] : null; f?.(() => s === seq)?.catch?.((e) => console.warn('tz', id, e)); };
document.addEventListener('nox:route-ready', (e) => run(e.detail));
/* прямой заход по ссылке: страница могла смонтироваться раньше подписки */
setTimeout(() => { if (!last) { const id = location.hash.replace(/^#\/?/, '').split(/[/?]/)[0]; if (id) run(id); } }, 1200);
