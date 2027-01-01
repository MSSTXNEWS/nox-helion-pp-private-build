/* NOX · UNIVERSE UNV-01..08 */
import { screen, blank, veil, goto, h, btn, xbtn, form, ring, nodata, dot, empty, uid, today, day, pic, url, script, css, mod, reduced, toast, download, axis, files } from './core.js';
import { core3d, THREE } from './fx.js';

const stat = (v, l) => h('div.stat', null, h('b', null, String(v)), h('span', null, l));
const mins = (s) => (s < 3600 ? Math.floor(s / 60) + ' мин' : (s / 3600).toFixed(1) + ' ч');

/* ---------- UNV-01 Присутствие: ref01 — «иллюминатор» по центру, стеклянные панели и орбы вокруг ---------- */
function u01(el) {
  const P = screen(el, { id: 'UNV-01', title: 'Присутствие', sub: 'Кто здесь сейчас: вы, этот браузер и ядро NOX', bg: 'gate_night',
    areas: "'me core srv' 'vis core orbs' 'log log log'", cols: 'minmax(220px,1fr) minmax(280px,1.6fr) minmax(220px,1fr)', rows: 'auto minmax(220px,1fr) auto' });
  const db = P.db, t0 = Date.now(), visits = db.get('visits', {}); visits[today()] = (visits[today()] || 0) + 1; db.set('visits', visits);
  const me = P.panel('me', 'Вы здесь', { extra: dot('LOCAL') }), nameIn = h('input', { value: db.get('name', ''), placeholder: 'Ваше имя для NOX', 'aria-label': 'Ваше имя', onchange: (e) => { db.set('name', e.target.value); who.textContent = e.target.value || '—'; av.textContent = (e.target.value || '?')[0].toUpperCase(); } });
  const av = h('i.orb', { style: 'width:56px;height:56px;font-size:22px' }, (db.get('name', '') || '?')[0].toUpperCase()), who = h('b', { style: 'font:600 18px Georgia' }, db.get('name', '') || '—');
  const sess = h('b', null, '0 мин'), net = h('div');
  me.append(h('div.row', null, av, h('div', null, who, h('div.mut', null, 'имя хранится только в этом браузере'))), nameIn, h('div.row', null, h('div.stat', null, sess, h('span', null, 'эта сессия')), stat(Object.keys(visits).length, 'дней с визитом')), net);
  const upNet = () => net.replaceChildren(dot(navigator.onLine ? 'LIVE' : 'NA'), ' ', navigator.onLine ? 'сеть есть' : 'сети нет'); upNet(); P.on(window, 'online', upNet); P.on(window, 'offline', upNet);
  P.every(1000, () => { sess.textContent = mins((Date.now() - t0) / 1000); });
  const core = P.panel('core', '', { cls: 'bare', frame: false }); const port = h('div.fill', { style: 'position:relative;min-height:340px;border-radius:50%/50%' }); core.append(port); core3d(P, port, { ash: 900 });
  const srv = P.panel('srv', 'Ядро NOX', { extra: btn('Обновить', () => probe()) }), sb = h('div'); srv.append(sb); const probe = () => P.server(sb, '/presence/state'); probe();
  const vis = P.panel('vis', 'Визиты за 14 дней'), ch = h('div.chart.fill'); vis.append(ch);
  const days = Array.from({ length: 14 }, (_, i) => new Date(Date.now() - (13 - i) * 864e5).toLocaleDateString('sv'));
  P.chart(ch, { grid: { left: 28, right: 8, top: 12, bottom: 22 }, xAxis: axis({ type: 'category', data: days.map((d) => d.slice(8)) }), yAxis: axis({ type: 'value', minInterval: 1 }), series: [{ type: 'bar', data: days.map((d) => visits[d] || 0), itemStyle: { borderRadius: [4, 4, 0, 0] } }] });
  const orbs = P.panel('orbs', 'Рядом'); const grid = h('div.row'); orbs.append(grid, empty('Орбы открывают связанные пространства.'));
  for (const [id, n] of [['UNV-02', 'Разговор'], ['UNV-04', 'Разум'], ['UNV-07', 'Дворец'], ['UNV-09', 'Сны'], ['UNV-24', 'Убежище']]) grid.append(h('a', { href: '#/p/' + id, style: 'text-align:center;text-decoration:none;color:inherit;width:64px' }, h('i.orb', { style: 'width:48px;height:48px;margin:0 auto' }, n[0]), h('div.mut', null, n)));
  const log = P.panel('log', 'Заметки присутствия'), ul = h('ul.list'); const draw = () => { const a = db.get('notes', []); ul.replaceChildren(...(a.length ? a.slice(0, 20).map((n) => h('li.it', null, h('span.chip', null, n.at), h('span.g', null, n.text), xbtn(() => { db.set('notes', db.get('notes', []).filter((x) => x.id !== n.id)); draw(); }))) : [empty('Пока пусто.')])); };
  log.append(form([['text', 'Что сейчас происходит?', 'text', true]], 'Отметить', (o) => { db.set('notes', [{ id: uid(), at: new Date().toLocaleString('ru', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }), text: o.text }, ...db.get('notes', [])].slice(0, 200)); draw(); }), ul); draw();
  return P;
}

/* ---------- UNV-02 Разговор: 5 колонок, deep-chat, карточки nox-card (чат «Резонанс» не трогаем) ---------- */
async function u02(el) {
  const P = screen(el, { id: 'UNV-02', title: 'Разговор', sub: 'Тематические разговоры с NOX: нити, лента, карточки', bg: 'voice',
    areas: "'threads cmd chat cards stats'", cols: 'minmax(150px,.9fr) minmax(130px,.7fr) minmax(320px,2.4fr) minmax(170px,1fr) minmax(140px,.7fr)', rows: 'minmax(520px,calc(100vh - 190px))' });
  const db = P.db; let threads = db.get('threads', null) || [{ id: uid(), name: 'Новый разговор', msgs: [] }]; let cur = db.get('cur', threads[0].id); if (!threads.some((t) => t.id === cur)) cur = threads[0].id;
  const save = () => { db.set('threads', threads); db.set('cur', cur); }; const T = () => threads.find((t) => t.id === cur);
  const tl = P.panel('threads', 'Нити'), cm = P.panel('cmd', 'Команды'), chat = P.panel('chat', 'Лента'), cards = P.panel('cards', 'Карточки'), st = P.panel('stats', 'Нить');
  const { streamTurn } = await import('../api.js'); const { why } = await import('../ai.js'); await mod('vendor/deep-chat/deepChat.bundle.js'); if (P.dead) return P;
  let chatEl;
  const drawThreads = () => tl.replaceChildren(btn('+ Нить', () => { const t = { id: uid(), name: 'Разговор ' + (threads.length + 1), msgs: [] }; threads.unshift(t); open(t.id); }, 'pri'), ...threads.map((t) => h('div.row', { style: 'flex-wrap:nowrap' }, h('button.it', { type: 'button', 'aria-current': String(t.id === cur), onclick: () => open(t.id) }, h('i.orb', null, t.name[0]), h('span.g', null, t.name, h('small', null, t.msgs.length + ' сообщ.'))), xbtn(() => { threads = threads.filter((x) => x.id !== t.id); if (!threads.length) threads = [{ id: uid(), name: 'Новый разговор', msgs: [] }]; open(cur === t.id ? threads[0].id : cur); }))));
  const drawSide = () => {
    const t = T(); st.replaceChildren(ring(t.msgs.length ? t.msgs.filter((m) => m.role === 'ai').length / t.msgs.length : null, 'доля ответов', 90), stat(t.msgs.filter((m) => m.role === 'user').length, 'ваших реплик'), h('input', { value: t.name, 'aria-label': 'Название нити', onchange: (e) => { t.name = e.target.value || t.name; save(); drawThreads(); } }), btn('Экспорт', () => download('razgovor.json', JSON.stringify(t, null, 1))));
    const c = db.get('cards', []); cards.replaceChildren(...(c.length ? c.map((x) => h('article.it', { style: 'align-items:flex-start' }, h('span.g', { style: 'white-space:pre-wrap' }, h('small', null, x.from), x.text.slice(0, 240)), xbtn(() => { db.set('cards', db.get('cards', []).filter((y) => y.id !== x.id)); drawSide(); }))) : [empty('Сохраните реплику из ленты кнопкой «В карточку».')]));
  };
  const open = (id) => {
    cur = id; save(); drawThreads(); drawSide();
    chatEl = document.createElement('deep-chat'); chatEl.className = 'fill';
    chatEl.style.cssText = 'width:100%;height:100%;border:0;background:transparent;font-family:inherit';
    chatEl.history = T().msgs.map((m) => ({ role: m.role, text: m.text }));
    chatEl.messageStyles = { default: { shared: { bubble: { fontSize: '13px', maxWidth: '82%', borderRadius: '16px' } }, user: { bubble: { background: '#8f4a1fcc', color: '#fff8ea' } }, ai: { bubble: { background: '#ffffff14', color: '#f3e9dc' } } } };
    chatEl.textInput = { placeholder: { text: 'Написать…', style: { color: '#b3a28e' } }, styles: { container: { background: '#0f0a07', border: '1px solid #e8a25455', color: '#f3e9dc' } } };
    chatEl.introMessage = T().msgs.length ? undefined : { text: 'Нить открыта. Сообщения хранятся в этом браузере.' };
    const thread = T();
    chatEl.connect = { handler: async (body, sig) => {
      const text = body.messages?.at(-1)?.text?.trim(); if (!text) return; thread.msgs.push({ role: 'user', text }); save(); drawSide();
      let acc = ''; try { await streamTurn({ cid: 'unv02-' + thread.id, message: text, signal: P.signal, onDelta: (d) => { acc += d; } }); sig.onResponse({ text: acc || 'Ответ пуст.' }); if (acc) thread.msgs.push({ role: 'ai', text: acc }); }
      catch (e) { sig.onResponse({ error: 'Нет ответа: ' + why(e) }); }
      save(); drawSide();
    } };
    chatEl.errorMessages = { displayServiceErrorMessages: true };
    chat.style.cssText = `background:linear-gradient(#0e090633,#0e0906b3),url(${pic('chat')}) center/cover;border-radius:10px;padding:6px`;
    chat.replaceChildren(chatEl, h('div.row', null, btn('В карточку: последняя реплика', () => { const m = thread.msgs.at(-1); if (!m) return toast('Нить пуста'); db.set('cards', [{ id: uid(), from: thread.name, text: m.text }, ...db.get('cards', [])].slice(0, 100)); drawSide(); })));
  };
  cm.append(empty('Быстрые команды — в поле, не отправляются сами.'), ...['Объясни проще', 'Найди слабые места', 'Составь план', 'Дай три варианта', 'Сделай итог нити'].map((c) => btn(c, () => { chatEl?.focusInput?.(); chatEl?.setPlaceholderText?.(c); const i = chatEl?.shadowRoot?.querySelector('#text-input'); if (i) { i.textContent = c + ': '; i.classList.remove('text-input-placeholder'); i.focus(); i.dispatchEvent(new Event('input', { bubbles: true })); } })));
  open(cur); return P;
}

/* ---------- UNV-03 Обсерватория: ref31 — кольцо-центр, модули-графики по краям; замеры самого браузера ---------- */
async function u03(el) {
  const P = screen(el, { id: 'UNV-03', title: 'Обсерватория', sub: 'Живые замеры этого устройства и ответы ядра. Ничего не выдумано', bg: 'rings',
    areas: "'fps ring store' 'mem ring srv' 'perf perf srv'", cols: 'minmax(240px,1fr) minmax(300px,1.3fr) minmax(240px,1fr)', rows: 'minmax(190px,1fr) minmax(190px,1fr) auto' });
  css('vendor/uplot/uPlot.min.css'); const { default: uPlot } = await mod('vendor/uplot/uPlot.esm.js'); if (P.dead) return P;
  const plot = (box, label) => { const xs = [], ys = []; const u = new uPlot({ width: 260, height: 140, legend: { show: false }, cursor: { show: false }, scales: { x: { time: false } }, axes: [{ show: false }, { stroke: '#bfae97', grid: { stroke: '#ffffff12' }, size: 38 }], series: [{}, { label, stroke: '#e8a254', fill: '#e8a25433', width: 1.5, points: { show: false } }] }, [xs, ys], box);
    const ro = new ResizeObserver(() => u.setSize({ width: box.clientWidth, height: Math.max(110, box.clientHeight) })); ro.observe(box); P.off(() => { ro.disconnect(); u.destroy(); });
    let n = 0; return (v) => { xs.push(n++); ys.push(v); if (xs.length > 90) { xs.shift(); ys.shift(); } u.setData([xs, ys]); }; };
  const fpsB = P.panel('fps', 'Кадры в секунду', { extra: dot('LIVE') }), fb = h('div.fill', { style: 'min-height:110px;overflow:hidden' }), fv = h('b', { style: 'font:600 22px Georgia' }, '—'); fpsB.append(fv, fb);
  const memB = P.panel('mem', 'Память JS, МБ'), mb = h('div.fill', { style: 'min-height:110px;overflow:hidden' }); memB.append(mb);
  const pf = plot(fb, 'FPS'); let frames = 0, last = performance.now(), fid, stop = false; const tick = () => { if (stop) return; frames++; fid = requestAnimationFrame(tick); }; tick(); P.off(() => { stop = true; cancelAnimationFrame(fid); });
  const pm = performance.memory ? plot(mb, 'МБ') : null; if (!pm) mb.append(nodata('браузер не отдаёт память JS'));
  const center = P.panel('ring', 'Пульт наблюдения', { cls: 'bare', frame: false }), rc = h('div.chart.fill', { style: 'min-height:400px' }); center.append(rc);
  const g = (r, v, color, name, i) => ({ type: 'gauge', radius: r, startAngle: 90, endAngle: -270, pointer: { show: false }, progress: { show: true, width: 10, roundCap: true, itemStyle: { color } }, axisLine: { lineStyle: { width: 10, color: [[1, '#ffffff22']] } }, axisTick: { show: i === 0, distance: 6, length: 4, lineStyle: { color: '#f3c77a66' } }, splitLine: { show: false }, axisLabel: { show: false }, title: { show: false }, detail: { show: false }, data: [{ value: v, name }] });
  const ch = await P.chart(rc, { series: [] });
  const fpsVal = { v: 0, s: null };
  const paint = () => { const on = navigator.onLine ? 100 : 0; ch?.set({ tooltip: { formatter: (p) => `${p.name}: ${Math.round(p.value)}%` }, title: { text: fpsVal.v ? String(fpsVal.v) : '—', subtext: 'кадр/с', left: 'center', top: 'center', textStyle: { color: '#fff3df', fontSize: 40, fontFamily: 'Georgia' }, subtextStyle: { color: '#c9b8a2' } }, series: [g('94%', Math.min(100, fpsVal.v / 60 * 100), '#f3c77a', 'FPS из 60', 0), g('78%', fpsVal.s ?? 0, '#d9702c', 'Занято хранилище', 1), g('62%', on, '#8a6a4a', 'Сеть', 2)] }); };
  const stB = P.panel('store', 'Хранилище браузера'), sbox = h('div'); stB.append(sbox);
  const quota = () => navigator.storage?.estimate ? navigator.storage.estimate().then((e) => { if (P.dead) return; fpsVal.s = e.quota ? e.usage / e.quota * 100 : 0; sbox.replaceChildren(h('div.row', null, ring(e.quota ? e.usage / e.quota : null, 'занято'), h('div', null, stat((e.usage / 1048576).toFixed(1) + ' МБ', 'использовано'), stat((e.quota / 1073741824).toFixed(1) + ' ГБ', 'доступно')))); }) : sbox.replaceChildren(nodata('Storage API недоступен')); quota(); P.every(10000, quota);
  P.every(1000, () => { const now = performance.now(), v = Math.round(frames * 1000 / (now - last)); frames = 0; last = now; fpsVal.v = v; fv.textContent = v + ' кадр/с'; pf(v); pm?.(+(performance.memory.usedJSHeapSize / 1048576).toFixed(1)); paint(); });
  const srv = P.panel('srv', 'Ядро NOX'), a = h('div'), b = h('div'); srv.append(a, b); P.server(a, '/v7/health'); P.server(b, '/v7/metrics');
  const perf = P.panel('perf', 'Самые долгие загрузки этой вкладки'), ch2 = h('div.chart', { style: 'height:180px' }); perf.append(ch2);
  const res = performance.getEntriesByType('resource').sort((x, y) => y.duration - x.duration).slice(0, 8).reverse();
  P.chart(ch2, { grid: { left: 150, right: 30, top: 6, bottom: 20 }, xAxis: axis({ type: 'value', name: 'мс' }), yAxis: axis({ type: 'category', data: res.map((r) => r.name.split('/').pop().split('?')[0].slice(-22) || '/') }), series: [{ type: 'bar', data: res.map((r) => Math.round(r.duration)), barMaxWidth: 10 }] });
  return P;
}

/* ---------- UNV-04 Разум: ref18 HUD, граф узлов-мыслей 3d-force-graph ---------- */
async function u04(el) {
  const P = screen(el, { id: 'UNV-04', title: 'Разум', sub: 'Граф мыслей: узлы и связи, которые добавляете вы; мысли ядра — только с сервера', bg: 'code',
    areas: "'add hud info' 'list hud srv'", cols: 'minmax(220px,.8fr) minmax(360px,2.4fr) minmax(220px,.8fr)', rows: 'auto minmax(380px,1fr)' });
  const db = P.db, TYPES = ['идея', 'вопрос', 'вывод', 'сомнение'], COL = { идея: '#f3c77a', вопрос: '#d9702c', вывод: '#e9dccb', сомнение: '#b9482f', core: '#e8a254' };
  const nodes = () => db.get('nodes', []); let sel = null, G = null;
  const add = P.panel('add', 'Новая мысль'), hud = P.panel('hud', 'Мозг'), info = P.panel('info', 'Выбранный узел'), list = P.panel('list', 'Мысли'), srv = P.panel('srv', 'Ядро NOX');
  const sb = h('div'); srv.append(sb); P.server(sb, '/v7/state/mood_ui');
  const parent = h('select', { 'aria-label': 'Связать с' });
  const f = form([['text', 'Мысль', 'text', true], ['type', 'Тип', TYPES]], 'Добавить', (o) => { const n = { id: uid(), text: o.text, type: o.type, to: parent.value || 'core' }; db.set('nodes', [...nodes(), n]); sel = n.id; draw(); });
  add.append(h('label.mut', null, 'связать с', parent), f);
  const wrap = h('div.fill', { style: 'position:relative;min-height:420px;overflow:hidden' }), rings = h('div', { style: 'position:absolute;inset:0;pointer-events:none', 'aria-hidden': 'true', html: '<svg class="hudr" viewBox="-100 -100 200 200" width="100%" height="100%"><g fill="none" stroke="#e8a254" stroke-opacity=".45"><circle r="92" stroke-dasharray="1 5"/><circle class="r1" r="84" stroke-width="1.6" stroke-dasharray="70 30 12 30"/><circle class="r2" r="76" stroke-width=".6" stroke-dasharray="4 8"/><path d="M-98 0h10M88 0h10M0-98v10M0 88v10"/></g></svg><style>.hudr .r1{animation:hr 40s linear infinite}.hudr .r2{animation:hr 26s linear infinite reverse}@keyframes hr{to{transform:rotate(360deg)}}@media(prefers-reduced-motion:reduce){.hudr circle{animation:none!important}}</style>' }), g3 = h('div', { style: 'position:absolute;inset:0' }); wrap.append(g3, rings); hud.append(wrap);
  const { ForceGraph3D } = await mod('vendor/forcegraph3d/forcegraph3d.bundle.js'); if (P.dead) return P;
  try { G = ForceGraph3D()(g3).backgroundColor('rgba(0,0,0,0)').showNavInfo(false).nodeLabel((n) => String(n.text).replace(/</g, '&lt;')).nodeColor((n) => n.id === sel ? '#ffffff' : COL[n.type]).nodeVal((n) => n.val).nodeOpacity(.95).linkColor(() => '#e8a254').linkOpacity(.4).linkDirectionalParticles(reduced() ? 0 : 2).linkDirectionalParticleWidth(1.2).onNodeClick((n) => { sel = n.id === 'core' ? null : n.id; draw(false); }); } catch (e) { g3.append(nodata('WebGL недоступен: ' + e.message)); }
  const ro = new ResizeObserver(() => G?.width(wrap.clientWidth).height(wrap.clientHeight)); ro.observe(wrap); P.off(() => { ro.disconnect(); G?.pauseAnimation(); G?._destructor?.(); });
  function draw(data = true) {
    const a = nodes();
    parent.replaceChildren(h('option', { value: '' }, 'ядро NOX'), ...a.map((n) => h('option', { value: n.id }, n.text.slice(0, 40)))); if (sel) parent.value = sel;
    if (data) G?.graphData({ nodes: [{ id: 'core', text: 'NOX', type: 'core', val: 30 }, ...a.map((n) => ({ ...n, val: 3 + a.filter((x) => x.to === n.id).length * 3 }))], links: a.map((n) => ({ source: n.id, target: a.some((x) => x.id === n.to) ? n.to : 'core' })) }); else G?.nodeColor(G.nodeColor());
    list.replaceChildren(...(a.length ? [...a].reverse().map((n) => h('div.row', { style: 'flex-wrap:nowrap' }, h('button.it', { type: 'button', 'aria-current': String(n.id === sel), onclick: () => { sel = n.id; draw(false); } }, h('span', { style: `color:${COL[n.type]}` }, '◆'), h('span.g', null, n.text)), xbtn(() => { db.set('nodes', nodes().filter((x) => x.id !== n.id)); if (sel === n.id) sel = null; draw(); }))) : [empty('Граф пуст: только ядро. Добавьте первую мысль.')]));
    wrap.querySelector(':scope > .nblank')?.remove();
    if (!a.length) wrap.append(blank({ p: 'rings', cls: 'float', title: 'Пока только ядро', text: 'Запишите первую мысль — она появится узлом рядом с NOX.', action: 'Записать мысль', onclick: () => goto(P.root, '[name=text]') }));
    const n = a.find((x) => x.id === sel);
    info.replaceChildren(...(n ? [h('b', null, n.text), h('span.chip', null, n.type), stat(a.filter((x) => x.to === n.id).length, 'исходящих ветвей'), ring(a.length ? (1 + a.filter((x) => x.to === n.id).length) / a.length : null, 'вес в графе')] : [empty('Нажмите узел графа или строку списка.'), stat(a.length, 'мыслей'), stat(TYPES.filter((t) => a.some((x) => x.type === t)).length, 'типов из 4')]));
  }
  draw(); P.every(1500, () => G && wrap.clientWidth && G.width() !== wrap.clientWidth && G.width(wrap.clientWidth).height(wrap.clientHeight));
  return P;
}

/* ---------- UNV-05 Личность: Windows 8.1 Start — плитки с фото и статусами, поиск сверху ---------- */
function u05(el) {
  const P = screen(el, { id: 'UNV-05', title: 'Личность', sub: 'Черты и принципы NOX, как вы их задаёте; серверные TRAITS — отдельно', bg: 'training',
    areas: "'tiles side'", cols: 'minmax(0,3fr) minmax(240px,1fr)' });
  const db = P.db, PICS = ['throne_dusk', 'forge', 'spire', 'gate_night', 'canyon_night', 'voice', 'rings', 'wall_dusk'];
  const DEF = ['Голос', 'Темперамент', 'Ценности', 'Границы', 'Интересы', 'Манера спора', 'Юмор', 'Забота'].map((n, i) => ({ id: 't' + i, name: n, text: '', level: null, size: i === 0 ? 'big' : i === 2 ? 'wide' : '', bg: PICS[i] }));
  const traits = () => db.get('traits', DEF); let sel = traits()[0]?.id, q = '';
  const search = h('input', { type: 'search', placeholder: 'Найти черту', 'aria-label': 'Найти черту', oninput: (e) => { q = e.target.value.toLowerCase(); draw(); } });
  P.tools.append(search, btn('+ Плитка', () => { const t = { id: uid(), name: 'Новая черта', text: '', level: null, size: '', bg: PICS[traits().length % PICS.length] }; db.set('traits', [...traits(), t]); sel = t.id; draw(); }, 'pri'));
  const tp = P.panel('tiles', 'Плитки', { cls: 'bare', frame: false }), grid = h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));grid-auto-rows:118px;grid-auto-flow:dense;gap:6px' }); tp.append(grid);
  const side = P.panel('side', 'Паспорт черты'), srv = h('div');
  function draw() {
    const a = traits();
    grid.replaceChildren(...a.filter((t) => (t.name + t.text).toLowerCase().includes(q)).map((t) => h('button.ntile' + (t.size ? '.' + t.size : ''), { type: 'button', style: `background-image:url(${pic(t.bg, true)})`, 'aria-current': String(t.id === sel), onclick: () => { sel = t.id; draw(); } }, dot(t.text ? 'LOCAL' : 'NA'), h('b', null, t.name), h('small', null, t.text ? t.text.slice(0, t.size ? 140 : 50) : 'не заполнено'), t.level != null ? h('small', null, '▮'.repeat(Math.round(t.level / 2)) + '▯'.repeat(5 - Math.round(t.level / 2))) : null)));
    const t = a.find((x) => x.id === sel);
    const upd = (k, v) => { db.set('traits', traits().map((x) => x.id === sel ? { ...x, [k]: v } : x)); draw(); };
    side.replaceChildren(...(t ? [h('input', { value: t.name, 'aria-label': 'Название', onchange: (e) => upd('name', e.target.value || t.name) }), h('textarea', { rows: 6, placeholder: 'Как NOX должен проявлять эту черту', 'aria-label': 'Описание', onchange: (e) => upd('text', e.target.value) }, t.text),
      h('label.mut', null, 'Выраженность: ' + (t.level ?? '—'), h('input', { type: 'range', min: 0, max: 10, value: t.level ?? 0, onchange: (e) => upd('level', +e.target.value) })),
      h('div.row', null, ['', 'wide', 'big'].map((s, i) => h('button.btn', { type: 'button', 'aria-pressed': String(t.size === s), onclick: () => upd('size', s) }, ['1×1', '2×1', '2×2'][i]))),
      h('div.row', null, btn('Другое фото', () => upd('bg', PICS[(PICS.indexOf(t.bg) + 1) % PICS.length])), btn('Удалить плитку', () => { db.set('traits', a.filter((x) => x.id !== sel)); sel = traits()[0]?.id; draw(); }), btn('Экспорт', () => download('lichnost.json', JSON.stringify(a, null, 1))))] : [empty('Выберите плитку.')]), h('h2', null, 'TRAITS на сервере'), srv);
  }
  draw(); P.server(srv, '/api/traits'); return P;
}

/* ---------- UNV-06 Биография: лента жизни по годам (vis-timeline) + колонки событий (ref22) ---------- */
async function u06(el) {
  const P = screen(el, { id: 'UNV-06', title: 'Биография', sub: 'Лента жизни по годам: события вносите вы', bg: 'bridge_ash',
    areas: "'tl tl tl' 'add cols cols'", cols: 'minmax(240px,1fr) 2fr 1fr', rows: 'minmax(260px,auto) auto' });
  const db = P.db, LINES = ['Жизнь', 'Работа', 'Творчество', 'NOX'];
  const ev = () => db.get('ev', []);
  const tlB = P.panel('tl', 'Лента времени', { extra: h('div.row') }), box = h('div.tlbox'); tlB.append(h('style', null, '.nxs .tlbox .vis-timeline{border-color:#e8a25440}.nxs .tlbox .vis-text,.nxs .tlbox .vis-label{color:#d8c8b4!important}.nxs .tlbox .vis-grid,.nxs .tlbox .vis-panel,.nxs .tlbox .vis-labelset .vis-label,.nxs .tlbox .vis-foreground .vis-group{border-color:#ffffff1c!important}.nxs .tlbox .vis-item{background:#2a1b10;border-color:#e8a254;color:#fff3df;border-radius:6px}.nxs .tlbox .vis-current-time{background:#f3c77a}'), box);
  css('vendor/vis-timeline/vis-timeline-graph2d.min.css'); await script('vendor/vis-timeline/vis-timeline-graph2d.min.js'); if (P.dead) return P;
  const addP = P.panel('add', 'Новое событие'), colsP = P.panel('cols', 'По годам');
  const V = window.vis, items = new V.DataSet(), tl = new V.Timeline(box, items, new V.DataSet(LINES.map((l) => ({ id: l, content: l }))), { height: 260, locale: 'ru', stack: true, zoomMin: 864e5 * 7, zoomMax: 864e5 * 365 * 150, orientation: 'top', start: new Date(new Date().getFullYear() - 6, 0, 1), end: new Date(new Date().getFullYear() + 1, 0, 1) }); P.off(() => tl.destroy());
  tlB.head.lastChild.append(btn('Всё', () => tl.fit()), btn('Год', () => tl.setWindow(Date.now() - 365 * 864e5, Date.now() + 30 * 864e5)), btn('Экспорт', () => download('biografiya.json', JSON.stringify(ev(), null, 1))));
  const e2 = document.createElement('div');
  function draw() {
    const a = [...ev()].sort((x, y) => x.date.localeCompare(y.date));
    veil(tlB, !a.length, { p: 'bridge', title: 'Лента жизни ждёт первого года', text: 'Внесите событие: дату, линию и что произошло.', action: 'Добавить событие', onclick: () => goto(P.root, '[name=title]') });
    items.clear(); items.add(a.map((e) => ({ id: e.id, group: e.line, start: e.date, content: e.title.replace(/</g, '&lt;') })));
    const years = [...new Set(a.map((e) => e.date.slice(0, 4)))].reverse();
    e2.replaceChildren(...(years.length ? years.map((y) => h('div', { style: 'flex:0 0 220px;display:flex;flex-direction:column;gap:4px' }, h('b', { style: 'font:600 20px Georgia;color:#f3c77a' }, y), a.filter((e) => e.date.startsWith(y)).map((e) => h('div.it', null, h('span.g', { style: 'white-space:normal' }, h('small', null, day(e.date) + ' · ' + e.line), e.title), xbtn(() => { db.set('ev', ev().filter((x) => x.id !== e.id)); draw(); }))))) : [empty('Лента пуста. Добавьте первое событие — оно появится здесь и на временной шкале.')]));
  }
  e2.style.cssText = 'display:flex;gap:10px;overflow-x:auto;align-items:flex-start;padding-bottom:4px';
  addP.append(form([['title', 'Что произошло', 'text', true], ['date', 'Дата', 'date', true], ['line', 'Линия', LINES]], 'Добавить', (o) => { db.set('ev', [...ev(), { id: uid(), ...o }]); draw(); tl.fit(); })); colsP.append(e2); draw(); if (ev().length) tl.fit(); return P;
}

/* ---------- UNV-07 Дворец памяти: бетонные залы, свет из щелей, переходы по залам (three) ---------- */
function u07(el) {
  const P = screen(el, { id: 'UNV-07', title: 'Дворец памяти', sub: 'Залы из бетона и света: положите память в зал и вернитесь к ней', bg: 'memory',
    areas: "'halls view items'", cols: 'minmax(180px,.7fr) minmax(380px,2.6fr) minmax(230px,1fr)', rows: 'minmax(520px,calc(100vh - 190px))' });
  const db = P.db, halls = () => db.get('halls', ['Атрий', 'Зал людей', 'Зал дел', 'Зал находок']), mem = () => db.get('mem', []); let cur = 0, sel = null;
  const hp = P.panel('halls', 'Залы'), vp = P.panel('view', 'Зал'), ip = P.panel('items', 'Память зала');
  const box = h('div.fill', { style: 'position:relative;overflow:hidden;border-radius:8px;background:#0a0705;cursor:grab' }); vp.append(box);
  let R; try { R = new THREE.WebGLRenderer({ antialias: true }); } catch { box.append(nodata('WebGL недоступен — залы списком')); }
  const GAP = 16, sc = new THREE.Scene(); sc.fog = new THREE.FogExp2(0x0d0906, .07); sc.background = new THREE.Color(0x0d0906);
  const cam = new THREE.PerspectiveCamera(62, 1, .1, 80); cam.position.set(0, 2, 6);
  const tex = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); g.fillStyle = '#6b5a49'; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 5000; i++) { g.fillStyle = `rgba(${Math.random() < .5 ? '20,12,6' : '190,170,140'},${Math.random() * .18})`; g.fillRect(Math.random() * 256, Math.random() * 256, 1 + Math.random() * 3, 1 + Math.random() * 3); } g.strokeStyle = '#0005'; g.strokeRect(0, 0, 256, 128); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; })();
  const concrete = new THREE.MeshStandardMaterial({ map: tex, roughness: .95 }), light = new THREE.MeshBasicMaterial({ color: 0xffd9a0 }), dark = new THREE.MeshStandardMaterial({ color: 0x140d08, roughness: .5, metalness: .4 });
  const B = (w, h_, d, m, x, y, z, g = sc) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h_, d), m); o.position.set(x, y, z); g.add(o); return o; };
  sc.add(new THREE.AmbientLight(0x80624a, .9)); const world = new THREE.Group(); sc.add(world); const picks = [];
  const label = (text, w = 2.4) => { const c = document.createElement('canvas'); c.width = 512; c.height = 96; const g = c.getContext('2d'); g.font = '600 38px Georgia'; g.fillStyle = '#fff3df'; g.textAlign = 'center'; g.shadowColor = '#000'; g.shadowBlur = 10; g.fillText(text.length > 24 ? text.slice(0, 23) + '…' : text, 256, 60); const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), transparent: true, fog: false })); s.scale.set(w, w * 96 / 512, 1); return s; };
  function build() {
    world.traverse((o) => { o.geometry?.dispose(); if (o.isSprite) { o.material.map.dispose(); o.material.dispose(); } }); world.clear(); picks.length = 0;
    halls().forEach((name, i) => {
      const g = new THREE.Group(); g.position.z = -i * GAP; world.add(g);
      B(12, .2, GAP, dark, 0, -.1, 0, g); B(12, .4, GAP, concrete, 0, 6.2, 0, g);
      for (const sx of [-6, 6]) { for (let k = 0; k < 4; k++) { B(1, 6.4, 2.6, concrete, sx, 3, -6 + k * 4, g); B(.08, 5.4, .22, light, sx * .97, 3, -4 + k * 4, g); } }
      for (const sx of [-4.4, 4.4]) B(3.2, 6.4, .8, concrete, sx, 3, -GAP / 2, g); B(5.6, 1.4, .8, concrete, 0, 5.5, -GAP / 2, g);
      const pl = new THREE.PointLight(0xffb866, 22, 16, 1.6); pl.position.set(0, 5, 0); g.add(pl); B(3.2, .06, .25, light, 0, 5.98, 0, g);
      const l = label(name, 3.4); l.position.set(0, 4.4, -GAP / 2 + .6); g.add(l);
      mem().filter((m) => m.hall === i).slice(0, 12).forEach((m, k) => { const x = (k % 2 ? 1 : -1) * (1.7 + (k % 4 > 1 ? 1.5 : 0)), z = 1.5 - Math.floor(k / 4) * 2.6; B(.9, .35, .9, concrete, x, .17, z, g); const o = B(.42, 1.5, .18, dark, x, 1.1, z, g); const e = B(.46, .05, .2, light, x, 1.88, z, g); o.userData = { id: m.id }; picks.push(o); const t = label(m.title, 1.8); t.position.set(x, 2.25, z); g.add(t); if (m.id === sel) e.scale.set(1.5, 3, 1.5); });
    });
  }
  const size = () => { if (!R) return; const w = box.clientWidth, ht = box.clientHeight; if (!w) return; R.setSize(w, ht, false); cam.aspect = w / ht; cam.updateProjectionMatrix(); R.render(sc, cam); };
  let look = 0, drag = null;
  if (R) { R.setPixelRatio(Math.min(devicePixelRatio, 1.5)); R.domElement.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;touch-action:pan-y'; R.domElement.setAttribute('aria-label', 'Трёхмерный вид зала; список справа дублирует содержимое'); box.append(R.domElement); const ro = new ResizeObserver(size); ro.observe(box); P.off(() => { ro.disconnect(); build(); R.dispose(); R.forceContextLoss(); tex.dispose(); });
    const ray = new THREE.Raycaster();
    P.on(box, 'pointerdown', (e) => { drag = { x: e.clientX, l: look, moved: false }; });
    P.on(window, 'pointermove', (e) => { if (!drag) return; if (Math.abs(e.clientX - drag.x) > 4) drag.moved = true; look = Math.max(-1.1, Math.min(1.1, drag.l + (e.clientX - drag.x) / 300)); if (reduced()) paint(0); });
    P.on(window, 'pointerup', (e) => { if (drag && !drag.moved && e.target === R.domElement) { const r = R.domElement.getBoundingClientRect(); ray.setFromCamera({ x: (e.clientX - r.left) / r.width * 2 - 1, y: -(e.clientY - r.top) / r.height * 2 + 1 }, cam); const hit = ray.intersectObjects(picks)[0]; if (hit) { sel = hit.object.userData.id; draw(); } } drag = null; });
  }
  function paint(t) { if (!R) return; const z = 6 - cur * GAP; cam.position.z += (z - cam.position.z) * (reduced() ? 1 : .08); cam.position.y = 2 + (reduced() ? 0 : Math.sin(t * .5) * .05); cam.rotation.set(0, look + (reduced() ? 0 : Math.sin(t * .17) * .03), 0); R.render(sc, cam); }
  function draw() {
    build(); paint(0);
    vp.panel.querySelector('h2').textContent = halls()[cur];
    hp.replaceChildren(...halls().map((n, i) => h('button.it', { type: 'button', 'aria-current': String(i === cur), onclick: () => { cur = i; sel = null; draw(); } }, h('i.orb', null, i + 1), h('span.g', null, n, h('small', null, mem().filter((m) => m.hall === i).length + ' записей')))), form([['name', 'Новый зал', 'text', true]], '+', (o) => { db.set('halls', [...halls(), o.name]); cur = halls().length - 1; draw(); }), btn('Переименовать зал', () => { const n = prompt('Название зала', halls()[cur]); if (n) { db.set('halls', halls().map((x, i) => i === cur ? n : x)); draw(); } }));
    const a = mem().filter((m) => m.hall === cur);
    ip.replaceChildren(form([['title', 'Что запомнить', 'text', true], ['text', 'Подробности', 'area']], 'Положить в зал', (o) => { db.set('mem', [...mem(), { id: uid(), hall: cur, title: o.title, text: o.text, at: today() }]); draw(); }), ...(a.length ? a.map((m) => h('div.it', { 'aria-current': String(m.id === sel), onclick: () => { sel = m.id; draw(); } }, h('span.g', { style: 'white-space:normal' }, m.title, h('small', null, day(m.at)), m.id === sel && m.text ? h('div', { style: 'white-space:pre-wrap' }, m.text) : null), xbtn(() => { db.set('mem', mem().filter((x) => x.id !== m.id)); draw(); }))) : [empty('В этом зале пока нет памяти.')]));
  }
  draw(); size(); P.raf(paint); return P;
}

/* ---------- UNV-08 Воображарий: Photoshop-вид — кисти, холст, слои (Konva) ---------- */
async function u08(el) {
  const P = screen(el, { id: 'UNV-08', title: 'Воображарий', sub: 'Студия воображения: кисти, фигуры, слои; рисунок хранится в браузере', bg: 'translate',
    areas: "'opt opt opt' 'rail canvas dock'", cols: '52px minmax(360px,1fr) minmax(210px,260px)', rows: 'auto minmax(480px,calc(100vh - 240px))' });
  const opt = P.panel('opt', ''), rail = P.panel('rail', ''), cv = P.panel('canvas', ''), dock = P.panel('dock', 'Слои');
  rail.panel.style.padding = '6px 4px';
  await script('vendor/konva/konva.min.js'); if (P.dead) return P; const K = window.Konva, db = P.db, W = 1200, H = 750;
  const box = h('div.fill', { style: 'overflow:auto;background:#0b0806;display:grid;place-items:center;border-radius:8px' }), host = h('div', { style: 'box-shadow:0 0 0 1px #e8a25455,0 14px 40px #000' }); box.append(host); cv.append(box);
  const stage = new K.Stage({ container: host, width: W, height: H }); P.off(() => stage.destroy());
  const bgL = new K.Layer({ listening: false }); stage.add(bgL); bgL.add(new K.Rect({ width: W, height: H, fill: '#1b130d' }));
  const BGS = ['', 'city_giedi', 'bastion_dusk', 'rings', 'throne']; let bgName = db.get('bg', '');
  const setBg = (n) => { bgName = n; db.set('bg', n); bgL.destroyChildren(); bgL.add(new K.Rect({ width: W, height: H, fill: '#1b130d' })); if (n) { const i = new Image(); i.onload = () => { if (P.dead) return; bgL.add(new K.Image({ image: i, width: W, height: H })); }; i.src = pic(n); } };
  let layers = [], act = 0, tool = 'brush', color = '#f3c77a', width = 8, alpha = 1, draft = null, hist = [];
  cv.style.position = 'relative';
  const hint = () => { cv.querySelector(':scope > .nblank')?.remove(); if (!bgName && !layers.some((l) => l.k.getChildren().length)) cv.append(blank({ p: 'rings', cls: 'float', title: 'Холст ждёт первый штрих', text: 'Рисуйте кистью прямо по холсту или начните с подложки.', action: 'Поставить подложку', onclick: () => { setBg('bastion_dusk'); hint(); cv.parentElement.querySelector('.nblank')?.remove(); } })); };
  const persist = () => { db.set('layers', layers.map((l) => ({ name: l.name, vis: l.k.visible(), nodes: l.k.getChildren().map((n) => n.toObject()) }))); hint(); };
  const addLayer = (name, vis = true, nodes = []) => { const k = new K.Layer({ visible: vis }); stage.add(k); for (const o of nodes) k.add(K.Node.create(JSON.stringify(o))); layers.push({ name, k }); act = layers.length - 1; };
  (db.get('layers', null) || [{ name: 'Слой 1', vis: true, nodes: [] }]).forEach((l) => addLayer(l.name, l.vis, l.nodes)); setBg(bgName);
  const TOOLS = [['brush', '✎', 'Кисть'], ['erase', '⌫', 'Ластик'], ['line', '╱', 'Линия'], ['rect', '▭', 'Прямоугольник'], ['ellipse', '◯', 'Эллипс'], ['glow', '✺', 'Свет'], ['text', 'T', 'Текст']];
  const drawRail = () => rail.replaceChildren(...TOOLS.map(([id, g, n]) => h('button.btn', { type: 'button', title: n, 'aria-label': n, 'aria-pressed': String(tool === id), style: 'padding:7px 0;font-size:17px', onclick: () => { tool = id; drawRail(); } }, g)));
  const drawDock = () => dock.replaceChildren(h('div.row', null, btn('+ Слой', () => { addLayer('Слой ' + (layers.length + 1)); persist(); drawDock(); }, 'pri'), btn('Отменить', () => { const n = hist.pop(); n?.destroy(); persist(); drawDock(); })),
    ...layers.map((l, i) => h('div.it', { 'aria-current': String(i === act), onclick: () => { act = i; drawDock(); } }, h('input', { type: 'checkbox', checked: l.k.visible(), 'aria-label': 'Видимость слоя ' + l.name, onclick: (e) => { e.stopPropagation(); l.k.visible(e.target.checked); persist(); } }), h('span.g', null, l.name, h('small', null, l.k.getChildren().length + ' объектов')), i > 0 ? btn('↓', () => { l.k.moveDown(); [layers[i - 1], layers[i]] = [layers[i], layers[i - 1]]; act = i - 1; persist(); drawDock(); }) : null, layers.length > 1 ? xbtn(() => { l.k.destroy(); layers.splice(i, 1); act = 0; hist = []; persist(); drawDock(); }) : null)).reverse(),
    h('h2', null, 'Подложка'), h('div.row', null, BGS.map((b) => h('button.ntile', { type: 'button', 'aria-label': b || 'без фона', 'aria-pressed': String(b === bgName), style: `min-height:40px;width:52px;padding:2px;${b ? `background-image:url(${pic(b, true)})` : ''}`, onclick: () => { setBg(b); hint(); drawDock(); } }, b ? '' : 'нет'))));
  opt.append(h('div.row', null, h('label.row', null, 'Цвет', h('input', { type: 'color', value: color, oninput: (e) => { color = e.target.value; } })), ['#f3c77a', '#b9482f', '#e9dccb', '#0a0705', '#8a6a4a'].map((c) => h('button.btn', { type: 'button', 'aria-label': 'Цвет ' + c, style: `background:${c};width:22px;height:22px;padding:0`, onclick: () => { color = c; opt.querySelector('input[type=color]').value = c; } })),
    h('label.row', null, 'Размер', h('input', { type: 'range', min: 1, max: 60, value: width, style: 'width:120px', oninput: (e) => { width = +e.target.value; } })), h('label.row', null, 'Непрозрачность', h('input', { type: 'range', min: 5, max: 100, value: 100, style: 'width:100px', oninput: (e) => { alpha = e.target.value / 100; } })),
    btn('Сохранить PNG', () => download('voobrazhariy.png', stage.toDataURL({ pixelRatio: 1 / stage.scaleX() }))), btn('Очистить слой', () => { layers[act].k.destroyChildren(); persist(); drawDock(); })));
  const pos = () => stage.getRelativePointerPosition();
  stage.on('pointerdown', () => {
    const p = pos(), l = layers[act].k; if (!l.visible()) return toast('Слой скрыт');
    const base = { stroke: color, strokeWidth: width, opacity: alpha, lineCap: 'round', lineJoin: 'round' };
    if (tool === 'text') { const t = prompt('Текст'); if (t) { const n = new K.Text({ x: p.x, y: p.y, text: t, fontSize: 14 + width * 2, fontFamily: 'Georgia', fill: color, opacity: alpha }); l.add(n); hist.push(n); persist(); drawDock(); } return; }
    let n; if (tool === 'rect') n = new K.Rect({ x: p.x, y: p.y, ...base }); else if (tool === 'ellipse') n = new K.Ellipse({ x: p.x, y: p.y, radiusX: 1, radiusY: 1, ...base });
    else n = new K.Line({ points: [p.x, p.y, p.x + .1, p.y], ...base, tension: .4, ...(tool === 'erase' ? { globalCompositeOperation: 'destination-out', opacity: 1 } : {}), ...(tool === 'glow' ? { shadowColor: color, shadowBlur: width * 4, globalCompositeOperation: 'lighter' } : {}) });
    l.add(n); draft = { n, p };
  });
  stage.on('pointermove', () => { if (!draft) return; const p = pos(), { n, p: s } = draft; if (tool === 'rect') n.setAttrs({ width: p.x - s.x, height: p.y - s.y }); else if (tool === 'ellipse') n.setAttrs({ radiusX: Math.abs(p.x - s.x), radiusY: Math.abs(p.y - s.y) }); else if (tool === 'line') n.points([s.x, s.y, p.x, p.y]); else n.points(n.points().concat([p.x, p.y])); });
  P.on(window, 'pointerup', () => { if (draft) { hist.push(draft.n); draft = null; persist(); drawDock(); } });
  const fit = () => { const s = Math.min((box.clientWidth - 16) / W, (box.clientHeight - 16) / H) || .5; if (s > 0) { stage.scale({ x: s, y: s }); stage.size({ width: W * s, height: H * s }); } };
  const ro = new ResizeObserver(fit); ro.observe(box); P.off(() => ro.disconnect()); host.style.touchAction = 'none';
  drawRail(); drawDock(); fit(); hint(); return P;
}

export default { 'UNV-01': u01, 'UNV-02': u02, 'UNV-03': u03, 'UNV-04': u04, 'UNV-05': u05, 'UNV-06': u06, 'UNV-07': u07, 'UNV-08': u08 };
