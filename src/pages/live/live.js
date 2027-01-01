/* NOX · экраны LIVE-01…15: 15 композиций по ТЗ. Только настоящие данные этого браузера и файлов сборки;
   чего нет — «Нет данных». Графики: ECharts (vendor), граф: Cytoscape (vendor), срезы: augmented-ui (vendor). */
import { loadScript, esc } from '../../lib/db.js';

const v = (f) => new URL('../../../vendor/' + f, import.meta.url).href;
const ND = 'Нет данных';
const LS = { g(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s(k, x) { try { localStorage.setItem(k, JSON.stringify(x)); } catch { /* нет хранилища */ } } };
const json = (f) => fetch(new URL('../../../data/' + f, import.meta.url)).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const pages = async () => { const d = await json('sitemap.json'); return d ? (Array.isArray(d) ? d : d.pages) : []; };
const fmtD = (t) => new Date(t).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' });
const day = (t) => new Date(t).setHours(0, 0, 0, 0);
const lastDays = (rows, n = 14) => { const d0 = day(Date.now()), out = Array(n).fill(0); for (const t of rows) { const k = n - 1 - Math.round((d0 - day(t)) / 864e5); if (k >= 0 && k < n) out[k]++; } return out; };

const P = (title, body, cls = '') => `<section class="lv-p ${cls}">${title ? `<h2>${title}</h2>` : ''}${body}</section>`;
const nd = (t = ND) => `<p class="lv-nd">${t}</p>`;
const list = (rows) => (rows.length ? `<ul class="lv-ul">${rows.map(([t, val, cls = '']) => `<li class="${cls}">${cls ? '<i class="lv-dot"></i>' : ''}<span>${t}</span><span>${val ?? ''}</span></li>`).join('')}</ul>` : nd());
/* кольцо: frac 0..1 или null («нет данных» — пунктир без заливки) */
const ring = (frac, text, label = '') => `<div class="lv-ring"><svg viewBox="0 0 100 100" role="img" aria-label="${esc(label)}: ${esc(text)}"><circle cx="50" cy="50" r="42" fill="none" stroke="rgba(232,162,84,.16)" stroke-width="8"${frac == null ? ' stroke-dasharray="2 5"' : ''}/>${frac == null ? '' : `<circle cx="50" cy="50" r="42" fill="none" stroke="${frac < .34 ? '#c4452f' : '#e8a254'}" stroke-width="8" stroke-dasharray="${(264 * Math.min(1, frac)).toFixed(1)} 264" transform="rotate(-90 50 50)"/>`}<circle cx="50" cy="50" r="33" fill="none" stroke="#6d645c" stroke-dasharray="3 4"/><text x="50" y="55" text-anchor="middle" fill="#f3e9dc" font-size="${text.length > 7 ? 10 : 15}">${esc(text)}</text></svg>${label ? `<span>${label}</span>` : ''}</div>`;

/* ---- ECharts ---- */
const charts = new Set();
async function chart(el, opt, sig) {
  await loadScript(v('echarts/echarts.min.js'));
  if (sig.aborted || !el.isConnected) return null;
  const c = window.echarts.init(el, null, { renderer: 'canvas' }); c.setOption({ animation: false, textStyle: { color: '#c9a57a' }, grid: { left: 36, right: 12, top: 12, bottom: 24 }, ...opt });
  const ro = new ResizeObserver(() => c.resize()); ro.observe(el); charts.add(c);
  sig.addEventListener('abort', () => { ro.disconnect(); charts.delete(c); c.dispose(); });
  return c;
}
const ax = { axisLabel: { color: '#a8927c' }, axisLine: { lineStyle: { color: '#5a4434' } }, splitLine: { lineStyle: { color: 'rgba(232,200,165,.12)' } } };
const xy = (cats, data, type = 'line', extra = {}) => ({ xAxis: { type: 'category', data: cats, ...ax }, yAxis: { type: 'value', minInterval: 1, ...ax }, series: [{ type, data, smooth: true, itemStyle: { color: '#e8a254' }, areaStyle: type === 'line' ? { color: 'rgba(232,162,84,.28)' } : undefined, ...extra }], tooltip: { trigger: 'axis' } });
const dayCats = (n) => Array.from({ length: n }, (_, i) => fmtD(Date.now() - (n - 1 - i) * 864e5));

/* ---- мозг-HUD (ref18): сетка узлов внутри силуэта + кольца ---- */
function brain(scan) {
  let seed = 11; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const shape = [[-150, 10], [-158, -40], [-128, -86], [-78, -118], [-10, -128], [62, -120], [120, -90], [154, -42], [160, 8], [136, 46], [96, 58], [82, 84], [40, 92], [30, 130], [6, 128], [-4, 84], [-52, 72], [-104, 66], [-136, 44]];
  const inside = (x, y) => shape.reduce((a, [x1, y1], i) => { const [x2, y2] = shape[(i + shape.length - 1) % shape.length]; return (y1 > y) !== (y2 > y) && x < (x2 - x1) * (y - y1) / (y2 - y1) + x1 ? !a : a; }, false);
  const pts = shape.map((p) => p.slice()); for (let i = 0; i < 900 && pts.length < 150; i++) { const x = rnd() * 320 - 160, y = rnd() * 260 - 130; if (inside(x, y) && pts.every(([a, b]) => Math.hypot(a - x, b - y) > 17)) pts.push([x, y]); }
  let l = ''; pts.forEach((a, i) => pts.forEach((b, j) => { if (j > i && Math.hypot(a[0] - b[0], a[1] - b[1]) < 38) l += `M${a[0].toFixed(0)} ${a[1].toFixed(0)}L${b[0].toFixed(0)} ${b[1].toFixed(0)}`; }));
  const circ = (r, c, w = 1, d = '') => `<circle r="${r}" fill="none" stroke="${c}" stroke-width="${w}"${d ? ` stroke-dasharray="${d}"` : ''}/>`;
  return `<svg viewBox="-230 -215 460 430" aria-hidden="true">${circ(205, '#6d645c')}<g class="lv-spin" style="--t:90s">${circ(198, '#c9a57a', 5, '1 9')}</g><g class="lv-rev" style="--t:60s">${circ(188, '#e8a254', 2, '120 30 12 30')}</g>${circ(176, '#6d645c', 1, '2 6')}<path d="M${shape.map((p) => p.join(' ')).join('L')}Z" fill="rgba(122,52,24,.22)" stroke="#e8a254" stroke-width="1.6"/><path d="${l}" stroke="#c9a57a" stroke-width=".6" opacity=".55"/>${pts.map(([x, y], i) => `<circle cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${i % 9 ? 1.8 : 3.6}" fill="${i % 7 ? '#e8a254' : '#c4452f'}"${i % 3 ? '' : ` class="lv-blink" style="--d:${-(i % 8) / 2}s"`}/>`).join('')}${scan ? '<g class="lv-scan"><path d="M-175 0H175" stroke="#fff0dc" stroke-width="2"/><rect x="-175" y="-16" width="350" height="16" fill="#e8a254" opacity=".14"/></g>' : ''}<g transform="translate(86,4)">${circ(17, '#e8a254', 2)}<g class="lv-spin" style="--t:12s">${circ(24, '#c9a57a', 3, '12 9')}</g></g></svg>`;
}

/* ---- настоящие пробы браузера ---- */
async function probes() {
  const t0 = performance.now(), one = async (name, fn) => { const s = performance.now(); try { const r = await fn(); return { name, state: r === 'hold' ? 'HOLD' : r ? 'AVAILABLE' : 'DEGRADED', ms: Math.round(performance.now() - s), at: Date.now() }; } catch { return { name, state: 'DEGRADED', ms: Math.round(performance.now() - s), at: Date.now() }; } };
  const head = (f) => fetch(new URL('../../../' + f, import.meta.url), { method: 'HEAD', cache: 'no-store' }).then((r) => r.ok);
  const out = await Promise.all([
    one('Локальное хранилище', () => { localStorage.setItem('nox.probe', '1'); localStorage.removeItem('nox.probe'); return true; }),
    one('База IndexedDB', () => new Promise((ok) => { const q = indexedDB.open('nox-probe'); q.onsuccess = () => { q.result.close(); ok(true); }; q.onerror = () => ok(false); })),
    one('Офлайн-кэш (service worker)', () => !!navigator.serviceWorker?.controller),
    one('Защищённый контекст', () => isSecureContext),
    one('WebGL 2', () => { const g = document.createElement('canvas').getContext('webgl2'); g?.getExtension('WEBGL_lose_context')?.loseContext(); return !!g; }),
    one('Реестр страниц', () => head('data/sitemap.json')),
    one('Манифест приложения', () => head('manifest.webmanifest')),
    one('Графики (ECharts)', () => head('vendor/echarts/echarts.min.js')),
    one('Микрофон', async () => (await navigator.mediaDevices.enumerateDevices()).some((d) => d.kind === 'audioinput')),
    one('Сервер NOX', () => fetch('/v7/health', { signal: AbortSignal.timeout(2500) }).then((r) => (r.ok && /json/.test(r.headers.get('content-type') || '') ? true : 'hold')).catch(() => 'hold'))
  ]);
  out.total = Math.round(performance.now() - t0); return out;
}
const pCls = (s) => (s === 'AVAILABLE' ? 'ok' : s === 'HOLD' ? 'hold' : 'bad');
const pRu = { AVAILABLE: 'работает', DEGRADED: 'не работает', HOLD: 'HOLD' };

/* ---- замеры: кадры, задержка цикла, память ---- */
function meter(sig, cb, period = 1000) {
  let frames = 0, lag = 0, last = performance.now(), raf;
  const f = () => { frames++; raf = requestAnimationFrame(f); }; raf = requestAnimationFrame(f);
  const id = setInterval(() => { const now = performance.now(), dt = now - last; lag = Math.max(0, Math.round(dt - period)); const fps = Math.round(frames * 1000 / dt); frames = 0; last = now; const m = performance.memory; cb({ fps: document.hidden ? null : fps, lag, heap: m ? m.usedJSHeapSize / 1048576 : null, heapMax: m ? m.jsHeapSizeLimit / 1048576 : null }); }, period);
  sig.addEventListener('abort', () => { cancelAnimationFrame(raf); clearInterval(id); });
}
const storage = () => navigator.storage?.estimate?.().then((e) => ({ use: e.usage || 0, quota: e.quota || 0 })).catch(() => null) ?? Promise.resolve(null);

/* ================= 15 экранов ================= */
const S = {};

S['01'] = async (g, sig) => {
  const [pr, all, canon] = await Promise.all([probes(), pages(), json('web_canon_progress.json')]);
  if (sig.aborted) return;
  const cn = Object.values(canon || {}), count = (k) => cn.filter((x) => x.status.startsWith(k)).length, ok = pr.filter((x) => x.state === 'AVAILABLE').length;
  g.innerHTML = P('Паспорт сборки', list([['Страниц в реестре', all.length || ND], ['Групп страниц', all.length ? new Set(all.map((p) => p.group)).size : ND], ['Проб пройдено', `${ok} из ${pr.length}`], ['Сборка реестра', pr.total + ' мс']])) +
    `<div class="lv-brain">${brain(false)}</div>` +
    P('Что умею (проверено)', list(pr.filter((x) => x.state === 'AVAILABLE').slice(0, 6).map((x) => [x.name, x.ms + ' мс', 'ok']))) +
    P('Пункты веб-канона', cn.length ? list([['Сделано и проверено', count('DONE'), 'ok'], ['Частично', count('PART'), 'hold'], ['Не сделано', count('OPEN'), 'bad'], ['Ждёт сервера', count('HOLD'), 'hold']]) : nd()) +
    P('Где предел', list(pr.filter((x) => x.state !== 'AVAILABLE').map((x) => [x.name, pRu[x.state], pCls(x.state)]))) +
    P('Реестр «кто я»', `<div class="lv-form" role="group" aria-label="Фильтр">${['все', 'AVAILABLE', 'DEGRADED', 'HOLD'].map((s, i) => `<button type="button" class="lv-b" data-f="${i ? s : ''}" aria-pressed="${!i}">${i ? pRu[s] : s}</button>`).join('')}</div><div id="reg"></div>`);
  const draw = (f) => { g.querySelector('#reg').innerHTML = list(pr.filter((x) => !f || x.state === f).map((x) => [esc(x.name), `${pRu[x.state]} · ${new Date(x.at).toLocaleTimeString('ru')}`, pCls(x.state)])); };
  draw(''); g.addEventListener('click', (e) => { const b = e.target.closest('[data-f]'); if (b) { for (const x of b.parentNode.children) x.setAttribute('aria-pressed', x === b); draw(b.dataset.f); } }, { signal: sig });
};

S['02'] = (g, sig) => {
  const kinds = [['input', 'Ввод'], ['pointer', 'Указатель'], ['view', 'Экран'], ['net', 'Сеть'], ['err', 'Ошибки'], ['nox', 'NOX']];
  const n = Object.fromEntries(kinds.map(([k]) => [k, 0])), feed = [], off = new Set();
  g.innerHTML = P('Радиальный пульт', `<div class="lv-pult">${kinds.map(([k, t], i) => { const a = -Math.PI / 2 + i * Math.PI / 3; return `<button type="button" class="lv-b" data-k="${k}" aria-pressed="true" style="left:${(50 + 38 * Math.cos(a)).toFixed(1)}%;top:${(50 + 38 * Math.sin(a)).toFixed(1)}%">${t}</button>`; }).join('')}<b id="sum">0</b></div><p class="lv-nd">Сигналы считаются в памяти этой вкладки, текст клавиш не читается и ничего не отправляется.</p><div id="cnt"></div>`) +
    `<div class="lv-brain">${brain(true)}</div>` + P('Поток входов и реакций', '<ul class="lv-ul lv-feed" id="feed"><li><span>ждём первый сигнал…</span></li></ul>');
  const draw = () => { g.querySelector('#sum').textContent = Object.values(n).reduce((a, b) => a + b, 0); g.querySelector('#cnt').innerHTML = list(kinds.map(([k, t]) => [t, n[k]])); g.querySelector('#feed').innerHTML = feed.filter((x) => !off.has(x.k)).slice(0, 60).map((x) => `<li><span>${x.t}</span><span>${x.at}</span></li>`).join('') || '<li><span>ждём первый сигнал…</span></li>'; };
  let dirty = false; const hit = (k, t) => { n[k]++; feed.unshift({ k, t: esc(t), at: new Date().toLocaleTimeString('ru') }); feed.length = Math.min(feed.length, 200); if (!dirty) { dirty = true; setTimeout(() => { dirty = false; if (!sig.aborted) draw(); }, 250); } };
  const on = (t, e, f) => t.addEventListener(e, f, { signal: sig, passive: true });
  on(window, 'keydown', () => hit('input', 'нажата клавиша')); let pm = 0; on(window, 'pointermove', () => { if (Date.now() - pm > 1500) { pm = Date.now(); hit('pointer', 'движение указателя'); } }); on(window, 'pointerdown', () => hit('pointer', 'касание или клик'));
  on(document, 'visibilitychange', () => hit('view', document.hidden ? 'вкладка скрыта' : 'вкладка активна')); on(window, 'resize', () => hit('view', `окно ${innerWidth}×${innerHeight}`)); on(window, 'focus', () => hit('view', 'окно в фокусе'));
  on(window, 'online', () => hit('net', 'сеть вернулась')); on(window, 'offline', () => hit('net', 'сеть пропала')); on(window, 'error', (e) => hit('err', 'ошибка: ' + String(e.message).slice(0, 80)));
  on(document, 'nox:stop', () => hit('nox', 'STOP принят')); on(document, 'nox:route-ready', (e) => hit('nox', 'открыт раздел ' + e.detail));
  g.addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (!b) return; const k = b.dataset.k; off.has(k) ? off.delete(k) : off.add(k); b.setAttribute('aria-pressed', !off.has(k)); draw(); }, { signal: sig });
  hit('view', `экран открыт · ${innerWidth}×${innerHeight}`); hit('net', navigator.onLine ? 'сеть: онлайн' : 'сеть: офлайн');
};

S['03'] = async (g, sig) => {
  const st = await storage(); if (sig.aborted) return;
  const bat = await navigator.getBattery?.().catch(() => null) ?? null; if (sig.aborted) return;
  g.innerHTML = ['fps', 'heap', 'store', 'bat'].map((k, i) => P(['Кадры', 'Память скриптов', 'Хранилище', 'Батарея'][i], `<div id="r-${k}">${ring(null, '…')}</div>`)).join('') +
    P('Это устройство', list([['Ядра процессора', navigator.hardwareConcurrency || ND], ['Память', navigator.deviceMemory ? '≥ ' + navigator.deviceMemory + ' ГБ' : ND], ['Экран', `${screen.width}×${screen.height}`], ['Сеть', navigator.onLine ? navigator.connection?.effectiveType || 'онлайн' : 'нет']])) +
    P('Сервер NOX', nd('Нет данных: телеметрия сервера не подключена.')) + P('Замеры сегодня', '<div id="now"></div>') + P('Что хранится', '<div id="keys"></div>') +
    P('Дневные замеры: память скриптов и кадры', '<div class="lv-ch" id="tl" style="flex:1"></div>', 'wide');
  const set = (k, html) => { const e = g.querySelector('#r-' + k); if (e) e.innerHTML = html; };
  set('store', st?.quota ? ring(st.use / st.quota, (st.use / 1048576).toFixed(1) + ' МБ', 'из ' + (st.quota / 1073741824).toFixed(1) + ' ГБ') : ring(null, ND));
  set('bat', bat ? ring(bat.level, Math.round(bat.level * 100) + '%', bat.charging ? 'заряжается' : 'от батареи') : ring(null, ND));
  g.querySelector('#keys').innerHTML = list([['Ключей настроек', localStorage.length], ['Заметок', LS.g('nox.notes', []).length], ['Диалогов', LS.g('nox.chat.threads', []).length], ['Записей журнала', LS.g('nox.journal', []).length]]);
  const log = LS.g('nox.body', []); const c = await chart(g.querySelector('#tl'), { xAxis: { type: 'category', data: [], ...ax }, yAxis: [{ type: 'value', name: 'МБ', ...ax }, { type: 'value', name: 'к/с', ...ax, splitLine: { show: false } }], tooltip: { trigger: 'axis' }, legend: { textStyle: { color: '#c9a57a' } }, grid: { left: 44, right: 44, top: 34, bottom: 24 }, series: [{ name: 'память, МБ', type: 'line', areaStyle: { opacity: .25 }, itemStyle: { color: '#e8a254' }, data: [] }, { name: 'кадры', type: 'bar', yAxisIndex: 1, barWidth: 14, itemStyle: { color: '#8c3216' }, data: [] }] }, sig);
  const plot = () => c?.setOption({ xAxis: { data: log.map((x) => fmtD(x.d)) }, series: [{ data: log.map((x) => x.heap) }, { data: log.map((x) => x.fps) }] }); plot();
  meter(sig, (m) => {
    set('fps', m.fps == null ? ring(null, ND) : ring(m.fps / 60, m.fps + ' к/с', 'замер этой вкладки'));
    set('heap', m.heap == null ? ring(null, ND) : ring(m.heap / m.heapMax, Math.round(m.heap) + ' МБ', 'из ' + Math.round(m.heapMax) + ' МБ'));
    g.querySelector('#now').innerHTML = list([['Кадры в секунду', m.fps ?? ND], ['Задержка цикла', m.lag + ' мс']]);
    if (m.fps != null) { const d = day(Date.now()); let row = log.find((x) => x.d === d); if (!row) { row = { d }; log.push(row); log.splice(0, log.length - 30); } row.fps = m.fps; row.heap = m.heap && Math.round(m.heap); LS.s('nox.body', log); plot(); }
  });
};

S['04'] = (g, sig) => {
  const errs = [];
  g.innerHTML = P('Лента инцидентов', '<div id="inc"></div>') + `<div class="lv-p lv-big"><div id="hr">${ring(null, 'проверка…')}</div><button type="button" class="lv-b pri" id="again">Проверить снова</button></div>` + P('Шкалы восстановления', '<div id="rec"></div>');
  const run = async () => {
    g.querySelector('#hr').innerHTML = ring(null, 'проверка…');
    const pr = await probes(); if (sig.aborted) return;
    const local = pr.filter((x) => x.state !== 'HOLD'), ok = local.filter((x) => x.state === 'AVAILABLE').length;
    g.querySelector('#hr').innerHTML = ring(ok / local.length, `${ok}/${local.length}`, 'здоровье системы: пройденные локальные пробы');
    const log = LS.g('nox.journal', []).filter((x) => /fail|blocked|ошиб/i.test(String(x.outcome || x.title || ''))).slice(-20).reverse();
    const inc = [...errs, ...pr.filter((x) => x.state !== 'AVAILABLE').map((x) => [esc(x.name), pRu[x.state] + ' · ' + new Date(x.at).toLocaleTimeString('ru'), pCls(x.state)]), ...log.map((x) => [esc(x.title || x.category || 'запись журнала'), fmtD(x.ts), 'bad'])];
    g.querySelector('#inc').innerHTML = inc.length ? list(inc) : nd('Инцидентов нет.');
    const groups = [['Хранение', /Локальное|IndexedDB|кэш/], ['Графика', /WebGL|Графики/], ['Сборка', /Реестр|Манифест|контекст/], ['Сервер', /Сервер/]];
    g.querySelector('#rec').innerHTML = groups.map(([t, re]) => { const p = pr.filter((x) => re.test(x.name)), k = p.filter((x) => x.state === 'AVAILABLE').length; return `<div>${t} <span style="float:right;color:#c9a57a">${k} из ${p.length}</span><div class="lv-bar"><i style="width:${p.length ? k / p.length * 100 : 0}%"></i></div></div>`; }).join('') + nd('Самолечение на сервере не подключено: HOLD. Здесь только проверки и повтор.');
  };
  addEventListener('error', (e) => { errs.unshift([esc(String(e.message).slice(0, 90)), new Date().toLocaleTimeString('ru'), 'bad']); }, { signal: sig });
  g.querySelector('#again').addEventListener('click', run, { signal: sig }); run();
};

S['05'] = async (g, sig) => {
  const get = () => LS.g('nox.diary', []);
  g.innerHTML = P('Настроение по дням (1 — тяжело, 5 — отлично)', '<div class="lv-ch" id="m" style="flex:1"></div>', 'lv-curve') +
    P('Записать вывод', `<form class="lv-form" id="f"><input class="lv-in" id="x" placeholder="Вывод или наблюдение" aria-label="Вывод или наблюдение" required><input class="lv-in" id="rf" placeholder="Основание (чем подтверждается)" aria-label="Основание"><select class="lv-in" id="md" aria-label="Настроение"><option value="">настроение не указано</option>${[5, 4, 3, 2, 1].map((n) => `<option value="${n}">настроение ${n}</option>`).join('')}</select><button class="lv-b pri">Записать</button></form>`) +
    P('Дневник', '<div id="rows"></div>');
  const c = await chart(g.querySelector('#m'), {}, sig);
  const draw = () => {
    const d = get(), n = 30, cats = dayCats(n), d0 = day(Date.now()), vals = Array(n).fill(null), bag = {};
    for (const r of d) if (r.mood) (bag[day(r.id)] ||= []).push(r.mood);
    for (const [k, a] of Object.entries(bag)) { const i = n - 1 - Math.round((d0 - k) / 864e5); if (i >= 0) vals[i] = +(a.reduce((x, y) => x + y, 0) / a.length).toFixed(1); }
    c?.setOption({ xAxis: { type: 'category', data: cats, ...ax, boundaryGap: false }, yAxis: { type: 'value', min: 0, max: 5, ...ax }, tooltip: { trigger: 'axis' }, series: [{ type: 'line', smooth: true, connectNulls: true, symbolSize: 9, data: vals, itemStyle: { color: '#ffd9a6' }, lineStyle: { width: 3, color: '#e8a254' }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(232,162,84,.75)' }, { offset: 1, color: 'rgba(122,34,22,.08)' }] } } }], graphic: Object.keys(bag).length ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'Нет данных: настроение ещё не отмечено', fill: '#c9b098', font: '14px sans-serif' } }] }, true);
    g.querySelector('#rows').innerHTML = d.length ? `<ul class="lv-ul">${d.slice().reverse().map((r) => `<li><span><b>${esc(r.text)}</b><br><small>${esc(r.ref || 'без основания')}${r.mood ? ' · настроение ' + r.mood : ''}</small></span><span>${fmtD(r.id)} · ${esc(r.s)}<br><button type="button" class="lv-b" data-a="Принято" data-i="${r.id}"${r.ref ? '' : ' disabled'}>Верно</button> <button type="button" class="lv-b" data-a="Отклонено" data-i="${r.id}">Неверно</button> <button type="button" class="lv-b" data-a="del" data-i="${r.id}">Удалить</button></span></li>`).join('')}</ul>` : nd('Записей нет. Без основания вывод нельзя принять.');
  };
  g.querySelector('#f').addEventListener('submit', (e) => { e.preventDefault(); const q = (s) => g.querySelector(s); if (!q('#x').value.trim()) return; LS.s('nox.diary', [...get(), { id: Date.now(), text: q('#x').value.trim(), ref: q('#rf').value.trim(), mood: +q('#md').value || undefined, s: 'Не проверено' }]); e.target.reset(); draw(); }, { signal: sig });
  g.addEventListener('click', (e) => { const b = e.target.closest('[data-a]'); if (!b) return; let d = get(); if (b.dataset.a === 'del') { if (!confirm('Удалить запись?')) return; d = d.filter((x) => x.id !== +b.dataset.i); } else d.forEach((x) => { if (x.id === +b.dataset.i) x.s = b.dataset.a; }); LS.s('nox.diary', d); draw(); }, { signal: sig });
  draw();
};

S['06'] = (g, sig) => {
  /* значения по умолчанию — из канона LIVE-06 (config/soul/core.yaml) */
  const DEF = { tact: .6, self_irony: .5, persistence: .7, humor: .4, mode: 'спокойный' };
  const T = [['tact', 'Такт'], ['self_irony', 'Самоирония'], ['persistence', 'Настойчивость'], ['humor', 'Юмор']];
  let c = { ...DEF, ...LS.g('nox.anima', {}) };
  const cut = (title, body) => `<section class="lv-cut" data-augmented-ui="tl-clip tr-clip br-clip bl-clip border"><h2>${title}</h2>${body}</section>`;
  const scale = (x) => `<div class="lv-scale">${Array.from({ length: 20 }, (_, i) => `<i class="${i < Math.round(x * 20) ? 'on' : ''}"></i>`).join('')}</div>`;
  const draw = () => {
    const hist = LS.g('nox.anima.log', []).slice(-8).reverse();
    g.innerHTML = T.map(([k, t]) => cut(t, `<div class="lv-trait"><b>${c[k].toFixed(2)}</b>${scale(c[k])}<input type="range" min="0" max="1" step="0.05" value="${c[k]}" data-t="${k}" aria-label="${t}"></div>`)).join('') +
      cut('Режим', `<div class="lv-form">${['спокойный', 'выразительный', 'экономный'].map((m) => `<button type="button" class="lv-b${c.mode === m ? ' pri' : ''}" data-m="${m}">${m}</button>`).join('')}</div><p class="lv-nd">Настройка владельца, хранится в этом браузере. Модели на сервере она пока не передаётся (HOLD).</p>`) +
      cut('Ценности (только владелец)', list(['Честность', 'Прямота без лести', 'Забота о свободе человека', 'Доделывать', 'Красота решения'].map((x) => [x, '', 'ok']))) +
      cut('Голос и юмор', list([['Голос', 'мужской, по-русски'], ['Краткость', 'по обстановке'], ['Без юмора', 'кризис, горе, право']]) + '<p class="lv-nd">Метки честности: ФАКТ · МНЕНИЕ · НЕ ЗНАЮ · ВЫМЫСЕЛ</p>') +
      cut('История сдвигов', (hist.length ? list(hist.map((h) => [esc(h.what), fmtD(h.ts)])) : nd('Сдвигов не было.')) + '<button type="button" class="lv-b" id="back">Вернуть по канону</button>');
  };
  const put = (k, x) => { LS.s('nox.anima.log', [...LS.g('nox.anima.log', []), { ts: Date.now(), what: `${(T.find((t) => t[0] === k) || [k, 'Режим'])[1]}: ${c[k]} → ${x}` }].slice(-100)); c[k] = x; LS.s('nox.anima', c); draw(); };
  g.addEventListener('change', (e) => { const t = e.target.dataset.t; if (t) put(t, +e.target.value); }, { signal: sig });
  g.addEventListener('click', (e) => { const m = e.target.closest('[data-m]'); if (m && m.dataset.m !== c.mode) put('mode', m.dataset.m); if (e.target.closest('#back')) { LS.s('nox.anima', {}); c = { ...DEF }; draw(); } }, { signal: sig });
  draw();
  if (!document.querySelector('link[data-aug]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = v('augmented-ui/augmented-ui.min.css'); l.dataset.aug = '1'; document.head.append(l); }
};

S['07'] = async (g, sig) => {
  const { mdb } = await import('../../mem/store.js'); const facts = await mdb.facts.toArray().catch(() => []); if (sig.aborted) return;
  const src = [
    ...facts.map((f) => ({ kind: 'Факт', text: f.text, ts: f.ts, sub: 'источник: ' + f.source })),
    ...LS.g('nox.notes', []).map((n) => ({ kind: 'Заметка', text: n.t, ts: n.ts, sub: 'из «Заметок»' })),
    ...LS.g('nox.chat.threads', []).map((t) => ({ kind: 'Диалог', text: t.title || 'Диалог', ts: t.ts, sub: 'из «Резонанса»' })),
    ...LS.g('nox.diary', []).map((d) => ({ kind: 'Вывод', text: d.text, ts: d.id, sub: d.s }))
  ].sort((a, b) => (b.ts || 0) - (a.ts || 0));
  const spark = (a) => { const m = Math.max(1, ...a); return `<svg viewBox="0 0 130 30" preserveAspectRatio="none" aria-hidden="true"><path d="${a.map((x, i) => `${i ? 'L' : 'M'}${i * 10} ${28 - x / m * 26}`).join('')}" fill="none" stroke="#e8a254" stroke-width="1.6"/></svg>`; };
  g.innerHTML = `<div class="lv-form" style="grid-column:1/-1"><input class="lv-in" type="search" id="q" placeholder="Поиск по памяти" aria-label="Поиск по памяти"><a class="lv-b" href="#/memory">Исправить или забыть</a></div>` +
    ['Факт', 'Заметка', 'Диалог', 'Вывод'].map((k) => { const r = src.filter((x) => x.kind === k); return `<section class="lv-p lv-glass"><h2>${{ Факт: 'Факты обо мне', Заметка: 'Заметки', Диалог: 'Разговоры', Вывод: 'Выводы дневника' }[k]}</h2><b class="m">${r.length}</b>${spark(lastDays(r.map((x) => x.ts || 0)))}<small>${r.length ? 'за 14 дней · последнее ' + fmtD(r[0].ts) : ND}</small></section>`; }).join('') + '<div class="lv-g lv-cards" id="cards" style="grid-column:1/-1"></div>';
  g.style.gridTemplateColumns = 'repeat(auto-fit,minmax(220px,1fr))';
  const draw = (q) => { const r = src.filter((x) => !q || String(x.text).toLowerCase().includes(q)).slice(0, 60); g.querySelector('#cards').innerHTML = r.length ? r.map((x) => `<section class="lv-p lv-glass"><h2>${x.kind}</h2><p>${esc(String(x.text).slice(0, 220))}</p><small>${x.ts ? fmtD(x.ts) + ' · ' : ''}${esc(x.sub)}</small></section>`).join('') : nd(q ? 'Ничего не найдено.' : 'Нет данных: запомненного пока нет.'); };
  g.querySelector('#q').addEventListener('input', (e) => draw(e.target.value.trim().toLowerCase()), { signal: sig }); draw('');
};

S['08'] = async (g, sig) => {
  const { pdb1 } = await import('../../p1b/db.js'); if (sig.aborted) return;
  const pr = () => LS.g('nox.initiative', {});
  const draw = async () => {
    const all = (await pdb1.inbox.orderBy('ts').reverse().toArray().catch(() => [])).filter((x) => x.state === 'new'); if (sig.aborted) return;
    const m = pr();
    g.innerHTML = `<div class="lv-p" style="grid-column:1/-1"><ul class="lv-ul"><li class="hold"><i class="lv-dot"></i><span>Инициативы от самого NOX: HOLD — сервер не подключён. Ниже — ваше входящее, ждущее решения.</span></li></ul><form class="lv-form" id="f"><input class="lv-in" id="t" placeholder="Новое дело или идея" aria-label="Новое дело" required><button class="lv-b pri">Добавить</button></form></div>` +
      (all.length ? all.map((i) => { const s = m[i.id] || {}, p = s.p || 0; return `<section class="lv-p lv-init">${ring(p ? p / 3 : null, p ? ['низкий', 'средний', 'высокий'][p - 1] : '—', 'приоритет')}<div><p style="margin:0 0 4px">${esc(i.text || i.name || '(пусто)')}</p><small style="color:#c9a57a">${fmtD(i.ts)}${s.later ? ' · отложено' : ''}</small></div><div class="act" data-i="${esc(i.id)}">${[1, 2, 3].map((n) => `<button type="button" class="lv-b${p === n ? ' pri' : ''}" data-p="${n}" aria-label="Приоритет ${n}">${n}</button>`).join('')}<button type="button" class="lv-b" data-a="note">Принять в заметки</button><button type="button" class="lv-b" data-a="later">Отложить</button><button type="button" class="lv-b" data-a="no">Отклонить</button></div></section>`; }).join('') : `<div class="lv-p" style="grid-column:1/-1">${nd('Нет данных: входящих дел нет.')}</div>`);
    g.querySelector('#f').addEventListener('submit', async (e) => { e.preventDefault(); const t = g.querySelector('#t').value.trim(); if (!t) return; await pdb1.inbox.put({ id: 'i' + Date.now().toString(36), ts: Date.now(), kind: 'text', text: t, state: 'new' }); draw(); }, { signal: sig });
  };
  g.addEventListener('click', async (e) => {
    const b = e.target.closest('.act button'); if (!b) return; const id = b.parentNode.dataset.i, m = pr(), a = b.dataset.a;
    if (b.dataset.p) { m[id] = { ...m[id], p: +b.dataset.p }; LS.s('nox.initiative', m); }
    else if (a === 'later') { m[id] = { ...m[id], later: 1 }; LS.s('nox.initiative', m); }
    else { const i = await pdb1.inbox.get(id); if (!i) return; if (a === 'note') LS.s('nox.notes', [{ id: i.id, t: i.text || i.name || '', ts: Date.now() }, ...LS.g('nox.notes', [])]); await pdb1.inbox.update(id, { state: 'done', dest: a === 'note' ? 'note' : 'rejected' }); }
    draw();
  }, { signal: sig });
  draw();
};

const STOPW = new Set('это как что для или его она они был была было если уже ещё еще так все всё мне меня тебя при над под без про чтобы когда где который которая которые можно нужно надо будет есть нет the and for with that this from'.split(' '));
S['09'] = async (g, sig) => {
  const texts = [...LS.g('nox.notes', []).map((n) => n.t), ...LS.g('nox.diary', []).map((d) => d.text), ...LS.g('nox.chat.threads', []).flatMap((t) => [t.title, ...LS.g('nox.chat.msgs.' + t.id, []).map((m) => m.content)])];
  const freq = {}; for (const t of texts) for (const w of String(t || '').toLowerCase().match(/\p{L}{4,}/gu) || []) if (!STOPW.has(w)) freq[w] = (freq[w] || 0) + 1;
  const top = Object.entries(freq).sort((a, b) => b[1] - a[1]).slice(0, 45);
  g.innerHTML = P('Облако тем: размер узла — частота упоминаний', '<div class="lv-cy" id="cy" role="img" aria-label="Граф тем"></div>') + P('Темы', top.length ? list(top.slice(0, 16).map(([w, n]) => [esc(w), n])) : nd('Нет данных: напишите заметку или начните разговор — темы появятся здесь.'));
  await loadScript(v('cytoscape/cytoscape.min.js')); if (sig.aborted) return;
  const max = top[0]?.[1] || 1, nodes = [{ data: { id: 'n', label: 'мысли', s: 46 }, classes: 'hub' }, ...top.map(([w, n]) => ({ data: { id: 'w' + w, label: w, s: 14 + 40 * n / max } }))];
  const edges = top.map(([w], i) => ({ data: { id: 'e' + i, source: i < 8 ? 'n' : 'w' + top[i % 8][0], target: 'w' + w } }));
  if (!top.length) for (let i = 0; i < 10; i++) { nodes.push({ data: { id: 'x' + i, label: '', s: 12 }, classes: 'empty' }); edges.push({ data: { id: 'ex' + i, source: 'n', target: 'x' + i } }); }
  const cy = window.cytoscape({ container: g.querySelector('#cy'), elements: [...nodes, ...edges], userZoomingEnabled: false, style: [{ selector: 'node', style: { width: 'data(s)', height: 'data(s)', label: 'data(label)', color: '#f3e9dc', 'font-size': 12, 'text-valign': 'bottom', 'text-margin-y': 4, 'background-color': '#e8a254', 'border-width': 3, 'border-color': '#5a2a14' } }, { selector: '.hub', style: { 'background-color': '#070303', 'border-color': '#e8a254' } }, { selector: '.empty', style: { 'background-color': '#3a281c' } }, { selector: 'edge', style: { width: 1, 'line-color': '#7a5a3c', opacity: .6, 'curve-style': 'straight' } }], layout: { name: 'concentric', concentric: (n) => (n.id() === 'n' ? 100 : n.data('s')), levelWidth: () => 10, minNodeSpacing: 34, animate: false } });
  sig.addEventListener('abort', () => cy.destroy());
};

S['10'] = async (g, sig) => {
  const get = () => LS.g('nox.curiosity', []);
  g.innerHTML = P('Радар интересов', '<div class="lv-ch" id="rd" style="flex:1"></div>', 'tall') + P('Вопросы по неделям', '<div class="lv-ch" id="hs" style="flex:1"></div>', 'tall') +
    P('Мой вопрос', `<form class="lv-form" id="f"><input class="lv-in" id="q" placeholder="Что хочется узнать" aria-label="Вопрос" required><input class="lv-in" id="tp" placeholder="Тема" aria-label="Тема" list="tps"><datalist id="tps"></datalist><button class="lv-b pri">Записать</button></form><p class="lv-nd">Вопросы самого NOX — HOLD: фоновые гипотезы считает сервер.</p>`) + P('Открытые вопросы', '<div id="rows"></div><div class="nx-ans" id="ans" hidden></div>');
  const a = await chart(g.querySelector('#rd'), {}, sig), b = await chart(g.querySelector('#hs'), {}, sig); if (sig.aborted) return;
  const draw = () => {
    const d = get(), by = {}; d.forEach((x) => { by[x.topic] = (by[x.topic] || 0) + 1; });
    let keys = Object.keys(by).slice(0, 8); const empty = !keys.length; for (const k of ['наука', 'техника', 'люди', 'искусство', 'история']) if (keys.length < 5 && !keys.includes(k)) keys.push(k);
    const max = Math.max(3, ...Object.values(by));
    a?.setOption({ radar: { indicator: keys.map((name) => ({ name, max })), radius: '68%', axisName: { color: '#c9a57a' }, splitLine: { lineStyle: { color: 'rgba(232,162,84,.3)' } }, splitArea: { areaStyle: { color: ['rgba(232,162,84,.04)', 'rgba(232,162,84,.09)'] } }, axisLine: { lineStyle: { color: '#5a4434' } } }, series: [{ type: 'radar', data: empty ? [] : [{ value: keys.map((k) => by[k] || 0) }], areaStyle: { color: 'rgba(232,162,84,.4)' }, itemStyle: { color: '#e8a254' } }], graphic: empty ? [{ type: 'text', left: 'center', top: 'middle', style: { text: ND, fill: '#c9b098' } }] : [] }, true);
    const W = 8, wk = Array(W).fill(0); d.forEach((x) => { const i = W - 1 - Math.floor((Date.now() - x.ts) / 6048e5); if (i >= 0) wk[i]++; });
    b?.setOption({ ...xy(wk.map((_, i) => (i === W - 1 ? 'эта' : '−' + (W - 1 - i) + ' нед.')), wk, 'bar'), grid: { left: 36, right: 12, top: 12, bottom: 24 } }, true);
    g.querySelector('#tps').innerHTML = Object.keys(by).map((k) => `<option value="${esc(k)}">`).join('');
    g.querySelector('#rows').innerHTML = d.length ? `<ul class="lv-ul">${d.slice().reverse().map((x) => `<li><span>${esc(x.q)}<br><small style="color:#c9a57a">${esc(x.topic)} · ${fmtD(x.ts)}</small></span><span><button type="button" class="lv-b" data-ask="${x.ts}">Спросить NOX</button> <button type="button" class="lv-b" data-del="${x.ts}">Удалить</button></span></li>`).join('')}</ul>` : nd('Вопросов пока нет.');
  };
  g.querySelector('#f').addEventListener('submit', (e) => { e.preventDefault(); const q = g.querySelector('#q').value.trim(); if (!q) return; LS.s('nox.curiosity', [...get(), { ts: Date.now(), q, topic: g.querySelector('#tp').value.trim().toLowerCase() || 'разное' }]); e.target.reset(); draw(); }, { signal: sig });
  g.addEventListener('click', async (e) => { const del = e.target.closest('[data-del]'), ask = e.target.closest('[data-ask]'); if (del) { LS.s('nox.curiosity', get().filter((x) => x.ts !== +del.dataset.del)); draw(); } if (ask) { const q = get().find((x) => x.ts === +ask.dataset.ask); const ai = await import('../../ai.js'); ai.answer(g.querySelector('#ans'), q.q); } }, { signal: sig });
  draw();
};

const canonRows = async () => Object.entries((await json('web_canon_progress.json')) || {}).map(([id, x]) => ({ id, ...x, k: x.status.split('(')[0] }));
S['11'] = async (g, sig) => {
  const rows = await canonRows(); if (sig.aborted) return;
  const n = (k) => rows.filter((r) => r.k === k).length, K = [['DONE', 'сделано'], ['PART', 'частично'], ['OPEN', 'открыто'], ['HOLD', 'ждёт сервера']];
  g.innerHTML = P('Журнал улучшений (веб-канон)', rows.length ? `<div class="lv-form">${K.map(([k, t], i) => `<button type="button" class="lv-b" data-k="${k}" aria-pressed="${!i}">${t}</button>`).join('')}</div><div id="log"></div>` : nd(), 'lv-log') +
    `<div class="lv-g"><div class="lv-g lv-sig">${K.map(([k, t]) => P(t, `<b>${n(k)}</b><div class="lv-bar"><i style="width:${rows.length ? n(k) / rows.length * 100 : 0}%"></i></div>`)).join('')}</div>${P('Состояние по семействам пунктов', '<div class="lv-ch" id="c" style="height:330px"></div>')}${P('Самодописание кода', nd('HOLD: изменения кода самим NOX возможны только на сервере с независимой приёмкой и вашим согласием.'))}</div>`;
  const draw = (k) => { const l = g.querySelector('#log'); if (l) l.innerHTML = list(rows.filter((r) => r.k === k).slice(0, 80).map((r) => [`<b>${esc(r.id)}</b> ${esc(r.note || '')}`, '', k === 'DONE' ? 'ok' : k === 'OPEN' ? 'bad' : 'hold'])); };
  draw('DONE'); g.addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (b) { for (const x of b.parentNode.children) x.setAttribute('aria-pressed', x === b); draw(b.dataset.k); } }, { signal: sig });
  const fam = [...new Set(rows.map((r) => r.id.split(/[ -]/)[0]))].slice(0, 10);
  await chart(g.querySelector('#c'), { xAxis: { type: 'category', data: fam, ...ax }, yAxis: { type: 'value', ...ax }, tooltip: { trigger: 'axis' }, legend: { textStyle: { color: '#c9a57a' } }, grid: { left: 36, right: 12, top: 34, bottom: 24 }, series: K.map(([k, t], i) => ({ name: t, type: 'bar', stack: 'a', barMaxWidth: 46, itemStyle: { color: ['#e8a254', '#9c6a3c', '#c4452f', '#4a423c'][i] }, data: fam.map((f) => rows.filter((r) => r.k === k && r.id.split(/[ -]/)[0] === f).length) })) }, sig);
};

S['12'] = (g, sig) => {
  g.innerHTML = `<button type="button" class="lv-stop" id="stop">STOP</button><div class="lv-pole"></div><p role="status" id="st" style="margin:0;font-size:16px">Готов. Клавиши: Ctrl + . или Ctrl + Shift + .</p>` +
    P('Что останавливается', list([['Запросы к модели из этой вкладки', 'сразу', 'ok'], ['Анимации и фоновые эффекты', 'на 10 с', 'ok'], ['Фоновые задачи на сервере', 'HOLD', 'hold']]), 'muted') + P('Последние остановки', '<div id="h"></div>', 'muted');
  const hist = () => { const h = LS.g('nox.stop.log', []).slice(-5).reverse(); g.querySelector('#h').innerHTML = h.length ? list(h.map((x) => [esc(x.r), new Date(x.ts).toLocaleString('ru')])) : nd('Остановок не было.'); };
  let t0 = 0; const st = g.querySelector('#st');
  const note = (r) => { LS.s('nox.stop.log', [...LS.g('nox.stop.log', []), { ts: Date.now(), r }].slice(-30)); st.textContent = r; hist(); };
  const press = () => { t0 = performance.now(); st.textContent = 'Останавливаю…'; const top = document.querySelector('#stopAll'); if (top) top.click(); else document.dispatchEvent(new CustomEvent('nox:stop')); };
  document.addEventListener('nox:stop-done', (e) => note(e.detail?.ok ? `Остановлено за ${Math.round(performance.now() - t0)} мс` : 'Нечего останавливать: активных запросов нет'), { signal: sig });
  document.addEventListener('nox:stop-timeout', () => note('STOP не подтверждён: квитанции нет'), { signal: sig });
  g.querySelector('#stop').addEventListener('click', press, { signal: sig });
  addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.code === 'Period') { e.preventDefault(); press(); } }, { signal: sig });
  hist();
};

S['13'] = async (g, sig) => {
  g.innerHTML = `<div class="lv-g">${P('Кадры', '<div id="a"></div>')}${P('Память скриптов', '<div id="b"></div>')}</div><div class="mid">${P('Кадры в секунду', '<div class="lv-ch" id="c1" style="flex:1"></div>')}${P('Задержка цикла, мс (занятость процессора вкладкой)', '<div class="lv-ch" id="c2" style="flex:1"></div>')}</div><div class="lv-g">${P('Задержка', '<div id="c"></div>')}${P('Очередь пульса', list([['Фоновые дела сервера', 'HOLD', 'hold'], ['Замер вкладки', 'каждую секунду', 'ok']]))}</div>`;
  const h = { fps: [], lag: [] }, cats = Array.from({ length: 60 }, (_, i) => i - 59 + ' с');
  const c1 = await chart(g.querySelector('#c1'), xy(cats, []), sig), c2 = await chart(g.querySelector('#c2'), xy(cats, [], 'bar'), sig); if (sig.aborted) return;
  const pad = (a) => [...Array(60 - a.length).fill(null), ...a];
  g.querySelector('#a').innerHTML = ring(null, '…'); g.querySelector('#b').innerHTML = ring(null, '…'); g.querySelector('#c').innerHTML = ring(null, '…');
  meter(sig, (m) => {
    h.fps.push(m.fps); h.lag.push(m.lag); if (h.fps.length > 60) { h.fps.shift(); h.lag.shift(); }
    g.querySelector('#a').innerHTML = m.fps == null ? ring(null, ND) : ring(m.fps / 60, m.fps + ' к/с');
    g.querySelector('#b').innerHTML = m.heap == null ? ring(null, ND) : ring(m.heap / m.heapMax, Math.round(m.heap) + ' МБ');
    g.querySelector('#c').innerHTML = ring(Math.min(1, m.lag / 200), m.lag + ' мс');
    c1?.setOption({ series: [{ data: pad(h.fps) }] }); c2?.setOption({ series: [{ data: pad(h.lag) }] });
  });
};

S['14'] = async (g, sig) => {
  const rows = await canonRows(); if (sig.aborted) return;
  const fam = [...new Set(rows.map((r) => r.id.split(/[ -]/)[0]))].map((f) => { const a = rows.filter((r) => r.id.split(/[ -]/)[0] === f); return { f, all: a.length, done: a.filter((r) => r.k === 'DONE').length, items: a }; }).sort((a, b) => b.all - a.all).slice(0, 9);
  if (!fam.length) { g.innerHTML = P('Самосборка', nd()); return; }
  /* изометрия: плита 3×3, высота блока = число пунктов семейства, янтарная часть = сделано */
  const W = 74, top = Math.max(...fam.map((x) => x.all));
  const face = (x, y, h, c, o) => `<path d="M${x - W} ${y - h}L${x} ${y - h + W / 2}V${y + W / 2}L${x - W} ${y}Z" fill="${c}" opacity="${o * .8}"/><path d="M${x + W} ${y - h}L${x} ${y - h + W / 2}V${y + W / 2}L${x + W} ${y}Z" fill="${c}" opacity="${o * .5}"/><path d="M${x} ${y - h - W / 2}L${x + W} ${y - h}L${x} ${y - h + W / 2}L${x - W} ${y - h}Z" fill="${c}" opacity="${o}" stroke="#f0c892" stroke-width="1"/>`;
  const draw = (sel) => {
    const cells = fam.map((x, i) => ({ ...x, i, c: i % 3, r: Math.floor(i / 3) })).sort((a, b) => a.c + a.r - (b.c + b.r));
    return `<svg viewBox="-330 -230 660 500" role="img" aria-label="Изометрия готовности по семействам">${Array.from({ length: 7 }, (_, i) => `<path d="M${-330 + i * 55} ${10 + i * 40}L${i * 55} ${-150 + i * 40}" stroke="#6d645c" opacity=".4"/><path d="M${330 - i * 55} ${10 + i * 40}L${-i * 55} ${-150 + i * 40}" stroke="#6d645c" opacity=".4"/>`).join('')}${cells.map((b) => { const x = (b.c - b.r) * (W + 24), y = (b.c + b.r) * (W / 2 + 12) - 70, h = 14 + 130 * b.all / top, d = h * b.done / b.all; return `<g data-s="${b.i}" class="lv-step">${face(x, y, h, '#5a3a26', sel === b.i ? .75 : .38)}${b.done ? face(x, y, d, '#e8a254', .85) : ''}<text x="${x}" y="${y - h + 4}" text-anchor="middle">${esc(b.f)} ${b.done}/${b.all}</text></g>`; }).join('')}</svg>`;
  };
  g.innerHTML = P('Шаги сборки', `<ul class="lv-ul">${fam.map((x, i) => `<li class="lv-step ${x.done === x.all ? 'ok' : x.done ? 'hold' : 'bad'}" data-s="${i}" tabindex="0"><i class="lv-dot"></i><span>${i + 1}. ${esc(x.f)}</span><span>${x.done} из ${x.all}</span></li>`).join('')}</ul><div id="det"></div>`) + '<div class="lv-p iso" id="iso"></div>';
  const pick = (i) => { g.querySelector('#iso').innerHTML = draw(i); g.querySelectorAll('li[data-s]').forEach((l) => l.setAttribute('aria-current', +l.dataset.s === i)); g.querySelector('#det').innerHTML = list(fam[i].items.filter((r) => r.k !== 'DONE').slice(0, 5).map((r) => [`<b>${esc(r.id)}</b> ${esc(r.note || r.k)}`, ''])); };
  g.addEventListener('click', (e) => { const s = e.target.closest('[data-s]'); if (s) pick(+s.dataset.s); }, { signal: sig });
  g.addEventListener('keydown', (e) => { const s = e.target.closest('li[data-s]'); if (s && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); pick(+s.dataset.s); } }, { signal: sig });
  pick(0);
};

S['15'] = async (g, sig) => {
  const [all, ref] = await Promise.all([pages(), json('refmap.json')]); if (sig.aborted) return;
  if (!all.length) { g.innerHTML = P('Паспорт элемента', nd()); return; }
  g.innerHTML = `<div class="lv-form lv-pass"><select class="lv-in" id="s" aria-label="Элемент" style="flex:1">${all.map((p) => `<option value="${esc(p.id)}">${esc(p.id)} — ${esc(p.title)}</option>`).join('')}</select></div><section class="lv-p lv-pass" id="pp"></section>`;
  const draw = (id) => {
    const p = all.find((x) => x.id === id), tz = String(ref?.[id]?.tz || '').replace(/^И-[\d.]+\s*[·:]?\s*/, '').replace(/\s*\(?ref\d+\)?/gi, '');
    const names = (s) => String(s || '').split(';').map((x) => x.replace(/\(.*?\)/g, '').trim()).filter(Boolean).join(', ');
    const f = [['Что это', p.group], ['Состояние', String(p.state || '').replace(/\s*apps\/\S+/, '')], ['Задание', tz], ['Движки', names(p.engine)], ['Образец сборки', names(p.template)], ['Рабочий экран', p.open ? 'есть' : '']];
    const k = f.filter(([, x]) => x).length;
    g.querySelector('#pp').innerHTML = `<button type="button" class="lv-b lv-more" id="more" aria-expanded="false">ещё</button><div class="top">${ring(k / f.length, `${k}/${f.length}`, 'заполнено полей паспорта')}<div><h2 style="font-size:22px;font-weight:300;margin:0">${esc(p.title)}</h2><p style="color:#c9a57a;margin:4px 0">${esc(p.id)}</p><a class="lv-b pri" href="${p.open ? esc(p.open) : '#/p/' + encodeURIComponent(p.id)}">Открыть</a></div></div><dl>${f.slice(0, 3).map(([t, x]) => `<dt>${t}</dt><dd>${esc(x || ND)}</dd>`).join('')}</dl><dl id="rest" hidden>${f.slice(3).map(([t, x]) => `<dt>${t}</dt><dd>${esc(x || ND)}</dd>`).join('')}</dl><p class="lv-nd">Источник: реестр страниц этой сборки.</p>`;
  };
  g.querySelector('#s').addEventListener('change', (e) => draw(e.target.value), { signal: sig });
  g.addEventListener('click', (e) => { const m = e.target.closest('#more'); if (m) { const r = g.querySelector('#rest'); r.hidden = !r.hidden; m.setAttribute('aria-expanded', !r.hidden); } }, { signal: sig });
  g.querySelector('#s').value = 'LIVE-15'; draw('LIVE-15');
};

const PIC = ['colonnade_night', 'gate_night', 'forge_night', 'bastion_night', 'canyon_night', 'throne_dusk', 'memory', 'spire_night', 'notes', 'research', 'forge', 'arena_night', 'wall', 'ziggurat_dusk', 'throne'];

export async function mount(el) {
  const id = (location.hash.split('?')[0].split('/')[2] || '').replace('LIVE-', '');
  const ac = new AbortController(), sig = ac.signal;
  if (!document.getElementById('lv-css')) { const l = document.createElement('link'); l.id = 'lv-css'; l.rel = 'stylesheet'; l.href = new URL('./live.css', import.meta.url).href; await new Promise((ok) => { l.onload = l.onerror = ok; document.head.append(l); }); }
  const all = await pages(), p = all.find((x) => x.id === 'LIVE-' + id), draw = S[id];
  if (!p || !draw) { el.innerHTML = '<div class="lv"><p>Такого экрана нет. <a href="#/map">Все страницы</a></p></div>'; return () => ac.abort(); }
  const n = +id, sib = (k) => '#/p/LIVE-' + String((n - 1 + k + 15) % 15 + 1).padStart(2, '0');
  el.innerHTML = `<div class="lv lv-s${id}" style="--bg:url('${v('pics/' + PIC[n - 1] + '.webp')}')"><header class="lv-h"><em>LIVE-${id}</em><h1>${esc(p.title)}</h1><span class="sp"></span>${p.open ? `<a class="lv-b pri" href="${esc(p.open)}">Открыть рабочее</a>` : ''}<a class="lv-b" href="${sib(-1)}" aria-label="Предыдущий экран">‹</a><a class="lv-b" href="${sib(1)}" aria-label="Следующий экран">›</a></header><main class="lv-g lv-${id}"><p class="lv-nd">Загрузка…</p></main></div>`;
  document.title = p.title + ' · NOX HELION';
  Promise.resolve(draw(el.querySelector('main'), sig)).catch((e) => { console.error(e); if (!sig.aborted) el.querySelector('main').innerHTML = P('Не загрузилось', nd(esc(e.message || e))); });
  return () => ac.abort();
}
