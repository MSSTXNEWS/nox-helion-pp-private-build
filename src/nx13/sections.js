/* NOX · §13 разделы SEC-NEW-02…11: повестка, OKR, привычки, дайджест, риски, вики, решения, карточки FSRS, CRM, финзаметки. Только реальные локальные функции. */
import { download, ndb, esc, all, put, del, uid, dayKey, head, holdBox, chip, crud, stat, toast, copy, lsGet, lsSet, readForm, fieldHtml } from './kit.js';
import { createEmptyCard, fsrs, generatorParameters, Rating } from '../../vendor/fsrs/ts-fsrs.mjs';
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import Fuse from '../../vendor/fuse.mjs';
import { db } from '../lib/db.js';
const H = (r, body, hold) => `<div class="page nx">${head(r)}${body}${hold ? holdBox(hold) : ''}</div>`;
const ring = (p, label) => `<svg class="nx-ring" viewBox="0 0 36 36" role="img" aria-label="${esc(label)} ${Math.round(p)}%"><circle cx="18" cy="18" r="15.9" fill="none" stroke="var(--nox-line,#fff3)" stroke-width="3"/><circle cx="18" cy="18" r="15.9" fill="none" stroke="var(--nox-accent,#9cf)" stroke-width="3" stroke-linecap="round" stroke-dasharray="${Math.max(0, Math.min(100, p)).toFixed(1)} 100" transform="rotate(-90 18 18)"/><text x="18" y="21" text-anchor="middle" font-size="8" fill="currentColor">${Math.round(p)}%</text></svg>`;
const pct = (s, t, c) => (t === s ? (c >= t ? 100 : 0) : Math.max(0, Math.min(100, ((c - s) / (t - s)) * 100)));

/* ---------- SEC-NEW-02 Повестка + фокус-таймер (Wake Lock + Notification) ---------- */
const GH = {
  bars: () => `<h3>График · доходы и расходы</h3><div class="nx-gh-bars" aria-hidden="true">${[40, 65, 30, 80, 55, 70].map((h, i) => `<span style="--gh:${h}%" class="${i % 2 ? 'b' : 'a'}"></span>`).join('')}</div>`,
  rows: () => `<h3>Ритм связи</h3>${[0, 1, 2].map((i) => `<div class="nx-gh-row" aria-hidden="true"><i class="nx-gh-av"></i><span class="nx-gh-l"><b></b><b></b></span><em>${['пора написать', 'в ритме', 'в ритме'][i]}</em></div>`).join('')}`,
  plan: () => `<h3>План дня</h3>${['09:30', '12:00', '16:00'].map((t, i) => `<div class="nx-gh-row" aria-hidden="true"><code>${t}</code><span class="nx-gh-l"><b style="--w:${[70, 50, 60][i]}%"></b></span></div>`).join('')}`,
  deck: () => '<div class="nx-gh-deck" aria-hidden="true"><i></i><i></i><i></i></div>',
  wiki: () => '<svg class="nx-gh-wiki" viewBox="0 0 160 80" aria-hidden="true"><path d="M30 40 L80 18 L130 40 M80 18 L80 64"/><circle cx="30" cy="40" r="9"/><circle cx="80" cy="18" r="9"/><circle cx="130" cy="40" r="9"/><circle cx="80" cy="64" r="9"/></svg>'
};
export async function agenda(el, r, ctx) {
  const today = dayKey(); const t3 = lsGet('nx13.top3.' + today, ['', '', '']);
  el.innerHTML = H(r, `<section class="panel"><h2>Топ-3 на сегодня <span class="dim">${today}</span></h2><div class="nx-fg">${t3.map((v, i) => `<div class="nx-f"><label for="t3_${i}">Приоритет ${i + 1}</label><input id="t3_${i}" class="nx-in" data-t3="${i}" value="${esc(v)}" placeholder="Главное дело"></div>`).join('')}</div></section>
    <section class="panel nx-focus" aria-label="Фокус-таймер"><h2>Фокус-таймер</h2><div class="nx-timer" id="tm" aria-live="off">25:00</div><div class="nx-row"><button class="nx-b p" id="tmGo">Старт 25</button><button class="nx-b" id="tmBr">Пауза 5</button><button class="nx-b" id="tmX">Сброс</button></div><p class="dim" id="tmN">Экран не гаснет, пока идёт таймер (Screen Wake Lock), уведомление в конце, если разрешено.</p></section>
    <section class="panel" id="bd"><h2>Из Доски</h2><p class="dim" id="bdT">…</p></section><h2 class="nx-h2">План дня</h2><div id="plan"></div>`, 'синхронизация с календарём и устройствами — сервер; локально только этот браузер');
  el.querySelectorAll('[data-t3]').forEach((i) => ctx.on(i, 'input', () => { t3[+i.dataset.t3] = i.value; lsSet('nx13.top3.' + today, t3); }));
  const b = await db.boards.get('main').catch(() => null);
  const cols = b?.cols || []; el.querySelector('#bdT').innerHTML = cols.length ? cols.map((c) => `${esc(c.title)}: <b>${c.cards.length}</b>`).join(' · ') + ` · <a href="#/board">открыть Доску</a>` : 'Доска пуста — <a href="#/board">создать задачи</a>.';
  const doing = cols.find((c) => c.id === 'doing')?.cards.slice(0, 5) || []; if (doing.length) el.querySelector('#bd').insertAdjacentHTML('beforeend', '<ul>' + doing.map((c) => `<li>${esc(c.title)}</li>`).join('') + '</ul>');
  crud(el.querySelector('#plan'), 'agenda', [{ k: 'time', l: 'Время', t: 'text', p: '09:30' }, { k: 'text', l: 'Дело', t: 'text' }, { k: 'day', l: 'День', t: 'date', d: today }], { req: 'text', formTitle: 'Добавить в план', ghost: GH.plan, sort: (a, b) => (a.day + a.time).localeCompare(b.day + b.time),
    row: (it) => `<label class="nx-chk"><input type="checkbox" data-done="${it.id}" ${it.done ? 'checked' : ''}><b>${esc(it.time || '··:··')}</b> <span class="${it.done ? 'nx-done' : ''}">${esc(it.text)}</span> <span class="dim">${esc(it.day)}</span></label>`,
    after: (h) => h.querySelectorAll('[data-done]').forEach((c) => ctx.on(c, 'change', async () => { const it = await ndb.items.get(c.dataset.done); it.done = c.checked; await put('agenda', it); })) });
  let left = 0, tick = null, lock = null; const tm = el.querySelector('#tm');
  const show = () => { tm.textContent = `${String(Math.floor(left / 60)).padStart(2, '0')}:${String(left % 60).padStart(2, '0')}`; };
  const stop = async () => { clearInterval(tick); tick = null; try { await lock?.release(); } catch { /* уже снята */ } lock = null; };
  const beep = () => { try { const a = new AudioContext(), o = a.createOscillator(), g = a.createGain(); o.connect(g); g.connect(a.destination); g.gain.value = .08; o.frequency.value = 660; o.start(); setTimeout(() => { o.stop(); a.close(); }, 350); } catch { /* нет аудио */ } };
  const run = async (m) => { await stop(); left = m * 60; show(); try { lock = await navigator.wakeLock?.request('screen'); } catch { /* не поддерживается */ }
    if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission().catch(() => {});
    tick = setInterval(() => { left--; show(); if (left <= 0) { stop(); beep(); toast('Таймер завершён'); if ('Notification' in window && Notification.permission === 'granted') new Notification('NOX · фокус', { body: 'Интервал завершён' }); } }, 1000); };
  ctx.on(el.querySelector('#tmGo'), 'click', () => run(25)); ctx.on(el.querySelector('#tmBr'), 'click', () => run(5)); ctx.on(el.querySelector('#tmX'), 'click', async () => { await stop(); left = 25 * 60; show(); });
  left = 25 * 60; show(); return stop;
}

/* ---------- SEC-NEW-03 OKR ---------- */
export function okr(el, r) {
  el.innerHTML = H(r, '<div id="o"></div>', 'авто-подсчёт прогресса из задач и памяти NOX — сервер (C01); здесь значения вводите сами');
  crud(el.querySelector('#o'), 'okr', [{ k: 'obj', l: 'Цель (Objective)', t: 'text', p: 'Выпустить MVP' }, { k: 'kr', l: 'Ключевой результат', t: 'text' }, { k: 'start', l: 'Старт', t: 'num', d: 0 }, { k: 'target', l: 'Цель (число)', t: 'num', d: 100 }, { k: 'cur', l: 'Сейчас', t: 'num', d: 0 }], { req: 'kr', formTitle: 'Ключевой результат', ghost: () => `<div class="nx-row nx-ai">${ring(0, 'Цель')}<div class="nx-f1"><h3>Цель → ключевые результаты</h3><div class="nx-bar"><i></i></div></div></div>`,
    render: (items) => { const g = {}; items.forEach((i) => (g[i.obj || 'Без цели'] ||= []).push(i)); return Object.entries(g).map(([o, ks]) => { const avg = ks.reduce((s, k) => s + pct(k.start ?? 0, k.target ?? 100, k.cur ?? 0), 0) / ks.length; return `<article class="panel nx-item"><div class="nx-row nx-ai">${ring(avg, o)}<h3 class="nx-f160">${esc(o)}</h3></div>${ks.map((k) => `<div class="nx-kr"><span>${esc(k.kr)}</span><span class="dim">${k.cur ?? 0} / ${k.target ?? 100}</span><div class="nx-bar"><i style="width:${pct(k.start ?? 0, k.target ?? 100, k.cur ?? 0)}%"></i></div><div class="nx-row"><button class="nx-b" data-act="edit" data-id="${k.id}">Правка</button><button class="nx-b d" data-act="del" data-id="${k.id}">Удалить</button></div></div>`).join('')}</article>`; }).join(''); } });
}

/* ---------- SEC-NEW-04 Привычки: серии + тепловая карта (GitHub-стиль) ---------- */
export async function habits(el, r, ctx) {
  el.innerHTML = H(r, '<div id="hb"></div>', 'напоминания вне вкладки — сервер/push; серия считается по отметкам в этом браузере');
  const WEEKS = 12; const days = []; const t = new Date(); t.setHours(12); 
  for (let i = WEEKS * 7 - 1; i >= 0; i--) { const d = new Date(t); d.setDate(t.getDate() - i); days.push(dayKey(d)); }
  const draw = async (host, items, redraw) => {
    const logs = await all('hlog'); const set = new Set(logs.map((l) => l.id)); const today = dayKey();
    host.querySelectorAll('.nx-item').forEach((card) => {
      const id = card.dataset.id; let streak = 0; const d = new Date(); if (!set.has(`${id}|${dayKey(d)}`)) d.setDate(d.getDate() - 1); while (set.has(`${id}|${dayKey(d)}`)) { streak++; d.setDate(d.getDate() - 1); }
      const total = days.filter((x) => set.has(`${id}|${x}`)).length;
      card.insertAdjacentHTML('afterbegin', `<div class="nx-row nx-ai"><button class="nx-b ${set.has(`${id}|${today}`) ? 'p' : ''}" data-hl="${id}" aria-pressed="${set.has(`${id}|${today}`)}">${set.has(`${id}|${today}`) ? 'Сегодня сделано' : 'Отметить сегодня'}</button>${chip('серия ' + streak + ' дн.', streak ? 'ok' : '')}${chip(total + '/' + days.length + ' за 12 нед.')}</div><div class="nx-heat" role="img" aria-label="Тепловая карта 12 недель">${days.map((x) => `<i class="${set.has(`${id}|${x}`) ? 'on' : ''}" title="${x}"></i>`).join('')}</div>`);
    });
    host.querySelectorAll('[data-hl]').forEach((b) => ctx.on(b, 'click', async () => { const id = `${b.dataset.hl}|${today}`; if (set.has(id)) await ndb.items.delete(id); else await ndb.items.put({ id, kind: 'hlog', ts: Date.now() }); redraw(); }));
  };
  crud(el.querySelector('#hb'), 'habit', [{ k: 'name', l: 'Привычка', t: 'text', p: 'Зарядка 10 минут' }, { k: 'why', l: 'Зачем', t: 'text' }], { req: 'name', formTitle: 'Новая привычка', ghost: () => `<h3>Тепловая карта · 12 недель</h3><div class="nx-heat" aria-hidden="true">${days.map((x, i) => `<i class="${i % 5 === 0 ? 'on' : ''} nx-dim45"></i>`).join('')}</div>`, row: (it) => `<h3>${esc(it.name)}</h3><p class="dim">${esc(it.why || '')}</p>`, after: draw, onDel: async (it) => { const ids = (await all('hlog')).filter((l) => l.id.startsWith(it.id + '|')).map((l) => l.id); await ndb.items.bulkDelete(ids); } });
}

/* ---------- SEC-NEW-05 Дайджест ---------- */
export async function digest(el, r) {
  const now = Date.now(), wk = now - 7 * 864e5, today = dayKey();
  const [ok, hb, hl, rk, cd, cr, ag] = await Promise.all(['okr', 'habit', 'hlog', 'risk', 'card', 'contact', 'agenda'].map(all));
  const docs = await db.docs.toArray().catch(() => []); const b = await db.boards.get('main').catch(() => null);
  const objs = {}; ok.forEach((k) => (objs[k.obj || 'Без цели'] ||= []).push(pct(k.start ?? 0, k.target ?? 100, k.cur ?? 0)));
  const L = [`# Дайджест ${today}`, '', '## Цели'];
  Object.entries(objs).forEach(([o, a]) => L.push(`- ${o}: ${Math.round(a.reduce((s, x) => s + x, 0) / a.length)}%`)); if (!ok.length) L.push('- целей нет');
  L.push('', '## Привычки'); hb.forEach((h) => L.push(`- ${h.name}: ${hl.some((l) => l.id === `${h.id}|${today}`) ? 'сегодня сделано' : 'сегодня не отмечено'}`)); if (!hb.length) L.push('- привычек нет');
  const topR = rk.map((x) => ({ ...x, s: (x.p || 0) * (x.i || 0) })).sort((a, b) => b.s - a.s).slice(0, 3); L.push('', '## Главные риски'); topR.forEach((x) => L.push(`- ${x.name} (${x.s}/25)`)); if (!topR.length) L.push('- рисков нет');
  const due = cd.filter((c) => c.fsrs && new Date(c.fsrs.due) <= new Date()).length; L.push('', '## Карточки к повтору', `- ${due}`);
  const late = cr.filter((c) => c.last && c.every && (now - new Date(c.last).getTime()) / 864e5 > c.every); L.push('', '## Пора написать'); late.slice(0, 5).forEach((c) => L.push(`- ${c.name}`)); if (!late.length) L.push('- никого');
  const plan = ag.filter((a) => a.day === today && !a.done); L.push('', '## План на сегодня'); plan.forEach((a) => L.push(`- ${a.time || ''} ${a.text}`)); if (!plan.length) L.push('- пусто');
  L.push('', '## Работа', `- документов изменено за 7 дней: ${docs.filter((d) => d.updatedAt > wk).length}`, `- карточек на Доске: ${(b?.cols || []).reduce((s, c) => s + c.cards.length, 0)}`);
  const md = L.join('\n');
  el.innerHTML = H(r, `<div class="nx-stats">${stat('Цели', Object.keys(objs).length)}${stat('Привычки', hb.length)}${stat('Риски', rk.length)}${stat('К повтору', due)}${stat('Пора написать', late.length)}${stat('План сегодня', plan.length)}</div>
    <section class="panel nx-md">${DOMPurify.sanitize(marked.parse(md))}</section><div class="nx-row"><button class="nx-b p" id="cp">Копировать</button><button class="nx-b" id="sh">Поделиться</button></div>`, 'внешние новости и ночные итоги NOX (/api/nox/morning) — сервер; здесь только данные этого браузера');
  el.querySelector('#cp').onclick = async () => toast((await copy(md)) ? 'Скопировано' : 'Не удалось скопировать');
  el.querySelector('#sh').onclick = async () => { if (navigator.share) { try { await navigator.share({ title: 'Дайджест NOX', text: md }); } catch { /* отмена */ } } else toast((await copy(md)) ? 'Web Share недоступен — скопировано' : 'Недоступно'); };
}

/* ---------- SEC-NEW-06 Риски: матрица 5×5 ---------- */
export function risks(el, r) {
  el.innerHTML = H(r, '<div id="rk"></div>', 'авто-детект рисков из журнала NOX — сервер (C05); оценки вводите сами');
  const col = (s) => (s >= 15 ? 'hi' : s >= 8 ? 'mid' : 'lo');
  crud(el.querySelector('#rk'), 'risk', [{ k: 'name', l: 'Риск', t: 'text' }, { k: 'p', l: 'Вероятность 1–5', t: 'sel', o: [1, 2, 3, 4, 5], d: 3 }, { k: 'i', l: 'Влияние 1–5', t: 'sel', o: [1, 2, 3, 4, 5], d: 3 }, { k: 'fix', l: 'Мера / план Б', t: 'area', rows: 2 }, { k: 'own', l: 'Ответственный', t: 'text' }], { req: 'name', formTitle: 'Добавить риск', ghost: () => `<h3>Матрица 5×5 (влияние →, вероятность ↑)</h3><div class="nx-mx" aria-hidden="true">${[5, 4, 3, 2, 1].map((p) => [1, 2, 3, 4, 5].map((i) => `<div class="${col(p * i)}"></div>`).join('')).join('')}</div>`,
    sort: (a, b) => b.p * b.i - a.p * a.i,
    render: (items) => { const cell = (p, i) => items.filter((x) => +x.p === p && +x.i === i); return `<section class="panel"><h3>Матрица (влияние →, вероятность ↑)</h3><div class="nx-mx" role="img" aria-label="Матрица рисков 5 на 5">${[5, 4, 3, 2, 1].map((p) => [1, 2, 3, 4, 5].map((i) => `<div class="${col(p * i)}" title="В${p}×Вл${i}">${cell(p, i).length ? `<b>${cell(p, i).length}</b>` : ''}</div>`).join('')).join('')}</div></section>` + items.map((x) => `<article class="panel nx-item" data-id="${x.id}"><div class="nx-row nx-ai"><span class="nx-score ${col(x.p * x.i)}">${x.p * x.i}</span><h3 class="nx-f140">${esc(x.name)}</h3></div><p class="dim">В${x.p} × Вл${x.i}${x.own ? ' · ' + esc(x.own) : ''}</p><p>${esc(x.fix || 'мера не задана')}</p><div class="nx-row"><button class="nx-b" data-act="edit" data-id="${x.id}">Правка</button><button class="nx-b d" data-act="del" data-id="${x.id}">Удалить</button></div></article>`).join(''); } });
}

/* ---------- SEC-NEW-07 Вики: [[ссылки]], обратные ссылки, Fuse ---------- */
export async function wiki(el, r, ctx) {
  el.innerHTML = H(r, `<div class="nx-wiki"><aside class="panel"><input class="nx-in" id="wq" placeholder="Поиск по базе" aria-label="Поиск"><div id="wl" class="nx-wl"></div><button class="nx-b p" id="wn">Новая страница</button></aside><section class="panel" id="wp"></section></div>`, 'общая память S03 и семантический поиск — сервер; страницы лежат в этом браузере');
  let pages = await all('wiki'), cur = null, q = '';
  const slug = (s) => String(s).trim().toLowerCase(), links = (t) => [...String(t || '').matchAll(/\[\[([^\]\n]+)\]\]/g)].map((m) => m[1].trim());
  const list = () => { const f = q ? new Fuse(pages, { keys: ['title', 'body'], threshold: .35 }).search(q).map((x) => x.item) : [...pages].sort((a, b) => a.title.localeCompare(b.title)); el.querySelector('#wl').innerHTML = f.map((p) => `<button class="nx-b ${cur?.id === p.id ? 'p' : ''}" data-p="${p.id}">${esc(p.title)}</button>`).join('') || '<p class="dim">Страниц нет</p>'; };
  const view = (edit) => { const w = el.querySelector('#wp'); if (!cur) { w.innerHTML = GH.wiki() + '<p class="dim">Выберите или создайте страницу. Ссылки на другие страницы: [[Название]] — связи появятся графом.</p>'; return; }
    const back = pages.filter((p) => p.id !== cur.id && links(p.body).some((l) => slug(l) === slug(cur.title)));
    if (edit) { w.innerHTML = `<div class="nx-f"><label for="wt">Название</label><input id="wt" class="nx-in" value="${esc(cur.title)}"></div><div class="nx-f"><label for="wb">Текст (Markdown, [[ссылки]])</label><textarea id="wb" class="nx-in" rows="12">${esc(cur.body || '')}</textarea></div><div class="nx-row"><button class="nx-b p" data-w="save">Сохранить</button><button class="nx-b" data-w="view">Отмена</button></div>`; return; }
    const html = DOMPurify.sanitize(marked.parse(String(cur.body || '').replace(/\[\[([^\]\n]+)\]\]/g, (_, t) => `<a href="#" data-wl="${esc(t.trim())}" class="${pages.some((p) => slug(p.title) === slug(t)) ? '' : 'nx-miss'}">${esc(t.trim())}</a>`)), { ADD_ATTR: ['data-wl'] });
    w.innerHTML = `<h2>${esc(cur.title)}</h2><div class="nx-md">${html || '<p class="dim">Пусто</p>'}</div><div class="nx-row"><button class="nx-b" data-w="edit">Править</button><button class="nx-b d" data-w="del">Удалить</button></div><h3>Обратные ссылки (${back.length})</h3>${back.map((p) => `<button class="nx-b" data-p="${p.id}">${esc(p.title)}</button>`).join('') || '<p class="dim">Никто не ссылается</p>'}`; };
  const open = (p) => { cur = p; list(); view(false); };
  ctx.on(el.querySelector('#wq'), 'input', (e) => { q = e.target.value; list(); });
  ctx.on(el.querySelector('#wn'), 'click', async () => { const p = await put('wiki', { title: 'Страница ' + (pages.length + 1), body: '' }); pages.push(p); cur = p; list(); view(true); });
  ctx.on(el, 'click', async (e) => {
    const a = e.target.closest('[data-wl]'); if (a) { e.preventDefault(); let p = pages.find((x) => slug(x.title) === slug(a.dataset.wl)); if (!p) { p = await put('wiki', { title: a.dataset.wl, body: '' }); pages.push(p); open(p); view(true); return; } open(p); return; }
    const pb = e.target.closest('[data-p]'); if (pb) { open(pages.find((x) => x.id === pb.dataset.p)); return; }
    const w = e.target.closest('[data-w]'); if (!w || !cur) return;
    if (w.dataset.w === 'edit') view(true); else if (w.dataset.w === 'view') view(false);
    else if (w.dataset.w === 'save') { cur.title = el.querySelector('#wt').value.trim() || cur.title; cur.body = el.querySelector('#wb').value; await put('wiki', cur); pages = await all('wiki'); cur = pages.find((x) => x.id === cur.id); list(); view(false); toast('Сохранено'); }
    else if (w.dataset.w === 'del') { await del(cur.id); pages = await all('wiki'); cur = null; list(); view(false); toast('Удалено'); } });
  list(); view(false);
}

/* ---------- SEC-NEW-08 Решения: взвешенная матрица + устойчивость (Монте-Карло ±30% весов) ---------- */
export function decide(el, r, ctx) {
  const S = lsGet('nx13.decide', { opts: ['Вариант A', 'Вариант B'], crit: [['Стоимость', 5], ['Скорость', 3], ['Риск', 4]], sc: {} });
  const sv = () => lsSet('nx13.decide', S);
  const calc = (w) => S.opts.map((o, oi) => S.crit.reduce((s, c, ci) => s + (Number(S.sc[oi + ':' + ci]) || 0) * w[ci], 0));
  const draw = () => {
    const w = S.crit.map((c) => Number(c[1]) || 0), tot = calc(w), mx = Math.max(...tot, 1), win = tot.indexOf(Math.max(...tot)); let wins = 0; const N = 300;
    for (let n = 0; n < N; n++) { const p = calc(w.map((x) => x * (0.7 + Math.random() * 0.6))); if (p.indexOf(Math.max(...p)) === win) wins++; }
    el.querySelector('#dm').innerHTML = `<div class="nx-tw"><table class="nx-t"><thead><tr><th>Критерий</th><th>Вес 0–5</th>${S.opts.map((o, i) => `<th><input class="nx-in" data-o="${i}" value="${esc(o)}" aria-label="Вариант ${i + 1}"></th>`).join('')}</tr></thead><tbody>${S.crit.map((c, ci) => `<tr><td><input class="nx-in" data-cn="${ci}" value="${esc(c[0])}" aria-label="Критерий"></td><td><input class="nx-in" type="number" min="0" max="5" data-cw="${ci}" value="${c[1]}"></td>${S.opts.map((o, oi) => `<td><input class="nx-in" type="number" min="0" max="10" data-s="${oi}:${ci}" value="${S.sc[oi + ':' + ci] ?? ''}" aria-label="Оценка 0–10"></td>`).join('')}</tr>`).join('')}</tbody></table></div>
      <div class="nx-row"><button class="nx-b" data-d="ao">+ вариант</button><button class="nx-b" data-d="ac">+ критерий</button><button class="nx-b d" data-d="ro" ${S.opts.length < 3 ? 'disabled' : ''}>− вариант</button><button class="nx-b d" data-d="rc" ${S.crit.length < 2 ? 'disabled' : ''}>− критерий</button></div>
      <section class="panel"><h3>Итог</h3>${S.opts.map((o, i) => `<div class="nx-kr"><span>${i === win && tot[win] > 0 ? '★ ' : ''}${esc(o)}</span><span class="dim">${tot[i].toFixed(1)}</span><div class="nx-bar"><i style="width:${(tot[i] / mx) * 100}%"></i></div></div>`).join('')}<p>${tot[win] > 0 ? `Победитель «${esc(S.opts[win])}» остаётся первым в <b>${Math.round((wins / N) * 100)}%</b> прогонов при сдвиге весов ±30% (${N} прогонов в браузере).` : 'Поставьте оценки, чтобы увидеть итог.'}</p></section>`;
  };
  el.innerHTML = H(r, '<div id="dm"></div>', 'ИИ-оценка и поиск вариантов — серверная роль; оценки и веса задаёте вы'); draw();
  const box = el.querySelector('#dm');
  ctx.on(box, 'change', (e) => { const t = e.target; if (t.dataset.o != null) S.opts[+t.dataset.o] = t.value; else if (t.dataset.cn != null) S.crit[+t.dataset.cn][0] = t.value; else if (t.dataset.cw != null) S.crit[+t.dataset.cw][1] = Math.max(0, Math.min(5, Number(t.value) || 0)); else if (t.dataset.s) S.sc[t.dataset.s] = t.value === '' ? '' : Math.max(0, Math.min(10, Number(t.value))); sv(); draw(); });
  ctx.on(box, 'click', (e) => { const b = e.target.closest('[data-d]'); if (!b) return; const a = b.dataset.d; if (a === 'ao') S.opts.push('Вариант ' + 'ABCDEFGH'[S.opts.length] || S.opts.length + 1); if (a === 'ac') S.crit.push(['Критерий ' + (S.crit.length + 1), 3]); if (a === 'ro') { S.opts.pop(); } if (a === 'rc') { S.crit.pop(); } sv(); draw(); });
}

/* ---------- SEC-NEW-09 Карточки: FSRS-6 (ts-fsrs 6.0.1, MIT) ---------- */
export async function cards(el, r, ctx) {
  const F = fsrs(generatorParameters({ enable_fuzz: true }));
  const fmt = (ms) => { const m = Math.round(ms / 6e4); return m < 60 ? Math.max(1, m) + ' мин' : m < 1440 ? Math.round(m / 60) + ' ч' : Math.round(m / 1440) + ' дн'; };
  el.innerHTML = H(r, `<section class="panel" id="rv"></section><details class="panel"><summary>Добавить карточки</summary><div class="nx-f"><label for="cf">Лицевая сторона</label><input id="cf" class="nx-in"></div><div class="nx-f"><label for="cb">Оборот</label><textarea id="cb" class="nx-in" rows="2"></textarea></div><div class="nx-f"><label for="cbulk">Или пачкой: «вопрос ; ответ» по строке</label><textarea id="cbulk" class="nx-in" rows="3"></textarea></div><div class="nx-row"><button class="nx-b p" id="ca">Добавить</button></div></details><p class="dim" id="cs"></p>`, 'генерация карточек из материалов — серверная роль; расписание повторов считает FSRS-6 локально');
  let items = [], queue = [], shown = false;
  const load = async () => { items = await all('card'); queue = items.filter((c) => new Date(c.fsrs.due) <= new Date()).sort((a, b) => new Date(a.fsrs.due) - new Date(b.fsrs.due)); draw(); };
  const draw = () => { const rv = el.querySelector('#rv'); el.querySelector('#cs').textContent = `Всего: ${items.length} · к повтору: ${queue.length}`;
    if (!items.length) { rv.innerHTML = GH.deck() + '<p class="dim">Колода пуста. Добавьте карточки ниже — повтор по FSRS-6 начнётся автоматически.</p>'; return; }
    if (!queue.length) { const nx = items.map((c) => new Date(c.fsrs.due)).sort((a, b) => a - b)[0]; rv.innerHTML = `<h2>Всё повторено</h2><p class="dim">Следующая карточка: ${nx.toLocaleString('ru-RU')}</p>`; return; }
    const c = queue[0], rec = F.repeat(c.fsrs, new Date());
    rv.innerHTML = `<div class="nx-card" aria-live="polite"><div class="nx-q">${esc(c.front)}</div>${shown ? `<div class="nx-a">${esc(c.back)}</div><div class="nx-rate">${[[Rating.Again, 'Снова'], [Rating.Hard, 'Трудно'], [Rating.Good, 'Хорошо'], [Rating.Easy, 'Легко']].map(([g, n]) => `<button class="nx-b" data-g="${g}">${n}<small>${fmt(rec[g].card.due - Date.now())}</small></button>`).join('')}</div>` : '<button class="nx-b p" id="sa">Показать ответ</button>'}</div><div class="nx-row"><button class="nx-b d" id="cx">Удалить карточку</button></div>`; };
  ctx.on(el, 'click', async (e) => {
    if (e.target.closest('#sa')) { shown = true; draw(); return; }
    const g = e.target.closest('[data-g]'); if (g) { const c = queue[0]; c.fsrs = F.repeat(c.fsrs, new Date())[Number(g.dataset.g)].card; await put('card', c); shown = false; await load(); return; }
    if (e.target.closest('#cx') && queue[0]) { await del(queue[0].id); shown = false; await load(); return; }
    if (e.target.closest('#ca')) { const lines = el.querySelector('#cbulk').value.split('\n').map((l) => l.split(';')), f = el.querySelector('#cf').value.trim(), b = el.querySelector('#cb').value.trim(); const add = [...(f && b ? [[f, b]] : []), ...lines.filter((l) => l.length > 1 && l[0].trim()).map((l) => [l[0].trim(), l.slice(1).join(';').trim()])];
      if (!add.length) { toast('Нужна пара «вопрос — ответ»'); return; } for (const [front, back] of add) await put('card', { front, back, fsrs: createEmptyCard(new Date()) }); ['#cf', '#cb', '#cbulk'].forEach((s) => (el.querySelector(s).value = '')); toast('Добавлено: ' + add.length); load(); } });
  load();
}

/* ---------- SEC-NEW-10 CRM лайт ---------- */
export function crm(el, r) {
  el.innerHTML = H(r, '<div id="cr"></div>', 'импорт контактов и почты — сервер/коннекторы; данные только в этом браузере, наружу не уходят');
  const late = (c) => (c.last && c.every ? Math.floor((Date.now() - new Date(c.last).getTime()) / 864e5) - c.every : c.every ? 0 : -999);
  crud(el.querySelector('#cr'), 'contact', [{ k: 'name', l: 'Имя', t: 'text' }, { k: 'rel', l: 'Связь', t: 'sel', o: ['друг', 'семья', 'коллега', 'клиент', 'наставник', 'другое'] }, { k: 'last', l: 'Последний контакт', t: 'date' }, { k: 'every', l: 'Писать раз в (дней)', t: 'num', d: 30 }, { k: 'note', l: 'Заметка / тема', t: 'area', rows: 2 }], { req: 'name', formTitle: 'Контакт', ghost: GH.rows, sort: (a, b) => late(b) - late(a),
    row: (c) => `<div class="nx-row nx-ai"><h3 class="nx-f140">${esc(c.name)}</h3>${chip(c.rel || '')}${late(c) > 0 ? chip('пора написать · +' + late(c) + ' дн.', 'warn') : chip('в ритме', 'ok')}</div><p class="dim">последний: ${esc(c.last || 'не указан')} · ритм ${c.every || '—'} дн.</p><p>${esc(c.note || '')}</p><button class="nx-b" data-today="${c.id}">Связались сегодня</button>`,
    after: (h, _i, redraw) => h.querySelectorAll('[data-today]').forEach((b) => b.addEventListener('click', async () => { const c = await ndb.items.get(b.dataset.today); c.last = dayKey(); await put('contact', c); redraw(); })) });
}

/* ---------- SEC-NEW-11 Финзаметки ---------- */
export function finance(el, r, ctx) {
  const ym = dayKey().slice(0, 7); let month = ym;
  el.innerHTML = H(r, '<div class="nx-row"><label class="dim" for="fm">Месяц</label><input class="nx-in nx-mw200" id="fm" type="month" value="' + ym + '"><button class="nx-b" id="fx">CSV</button></div><div id="fs"></div><div id="fc"></div>', 'банки и счета не подключаем; это личные заметки, не финансовый совет и не учёт для налогов');
  const fs = el.querySelector('#fs'); let cache = [];
  const sum = async () => { cache = (await all('fin')).filter((x) => (x.day || '').startsWith(month)); const inc = cache.filter((x) => x.type === 'доход').reduce((s, x) => s + (x.sum || 0), 0), exp = cache.filter((x) => x.type === 'расход').reduce((s, x) => s + (x.sum || 0), 0); const cat = {}; cache.filter((x) => x.type === 'расход').forEach((x) => (cat[x.cat || 'без категории'] = (cat[x.cat || 'без категории'] || 0) + (x.sum || 0))); const mx = Math.max(...Object.values(cat), 1);
    fs.innerHTML = `<div class="nx-stats">${stat('Доходы', inc.toLocaleString('ru-RU'))}${stat('Расходы', exp.toLocaleString('ru-RU'))}${stat('Баланс', (inc - exp).toLocaleString('ru-RU'))}</div>${Object.keys(cat).length ? `<section class="panel"><h3>Расходы по категориям</h3>${Object.entries(cat).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<div class="nx-kr"><span>${esc(k)}</span><span class="dim">${v.toLocaleString('ru-RU')}</span><div class="nx-bar"><i style="width:${(v / mx) * 100}%"></i></div></div>`).join('')}</section>` : ''}`; };
  const C = crud(el.querySelector('#fc'), 'fin', [{ k: 'day', l: 'Дата', t: 'date', d: dayKey() }, { k: 'type', l: 'Тип', t: 'sel', o: ['расход', 'доход'] }, { k: 'sum', l: 'Сумма', t: 'num' }, { k: 'cat', l: 'Категория', t: 'text', p: 'еда, транспорт…' }, { k: 'note', l: 'Заметка', t: 'text' }], { req: 'sum', formTitle: 'Запись', ghost: GH.bars, sort: (a, b) => (b.day || '').localeCompare(a.day || ''),
    render: (items) => `<div class="nx-tw"><table class="nx-t"><thead><tr><th>Дата</th><th>Тип</th><th>Сумма</th><th>Категория</th><th></th></tr></thead><tbody>${items.filter((x) => (x.day || '').startsWith(month)).map((x) => `<tr><td>${esc(x.day)}</td><td>${esc(x.type)}</td><td>${(x.sum || 0).toLocaleString('ru-RU')}</td><td>${esc(x.cat || '')} <span class="dim">${esc(x.note || '')}</span></td><td><button class="nx-b" data-act="edit" data-id="${x.id}">Правка</button> <button class="nx-b d" data-act="del" data-id="${x.id}">×</button></td></tr>`).join('')}</tbody></table></div>`, after: () => sum() });
  ctx.on(el.querySelector('#fm'), 'change', (e) => { month = e.target.value || ym; C.draw(); });
  ctx.on(el.querySelector('#fx'), 'click', async () => { const rows = [['дата', 'тип', 'сумма', 'категория', 'заметка'], ...cache.map((x) => [x.day, x.type, x.sum, x.cat || '', x.note || ''])]; const csv = rows.map((a) => a.map((v) => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(',')).join('\n'); download(`finance-${month}.csv`, '﻿' + csv, 'text/csv'); });
}
