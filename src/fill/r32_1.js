// r32_1 · приборные панели: вместо штрихов и выдуманных шкал — настоящие данные этого браузера или «Нет данных».
// Раскладки (r90_1/2/3/5) ставят метки <i data-nx="вид">, этот модуль наполняет их и обновляет.
const ND = 'Нет данных';
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const num = (v, d = 0) => v.toLocaleString('ru-RU', { maximumFractionDigits: d });
const size = (b) => (b >= 1073741824 ? num(b / 1073741824, 1) + ' ГБ' : b >= 1048576 ? num(b / 1048576, 1) + ' МБ' : num(b / 1024) + ' КБ');
const ls = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const arr = (k) => { const v = ls(k); return Array.isArray(v) ? v : []; };
const COL = ['#ff9d4a', '#d9bd93', '#d8402f', '#b0764a'];
const route = () => location.hash.replace(/^#\/?/, '').split(/[/?]/)[0] || 'home';

/* ---------- замер кадров ---------- */
const frames = []; let last = 0;
const tickFrame = (t) => { if (last && t - last < 5000) { frames.push(t - last); if (frames.length > 56) frames.shift(); } last = t; requestAnimationFrame(tickFrame); };
requestAnimationFrame(tickFrame);

/* ---------- хранилище и записи ---------- */
const S = { sto: null, bat: null, dbs: null, projects: null, board: null };
const req = (r) => new Promise((ok) => { r.onsuccess = () => ok(r.result); r.onerror = () => ok(null); });
async function scan() {
  try { const e = await navigator.storage?.estimate?.(); if (e?.quota) S.sto = e; } catch { /* нет оценки */ }
  try { const b = await navigator.getBattery?.(); if (b) S.bat = b; } catch { /* нет батареи */ }
  if (!indexedDB.databases) return;
  const out = []; let projects = [], board = null;
  for (const { name } of await indexedDB.databases()) {
    if (!name) continue;
    const db = await req(indexedDB.open(name)); if (!db) continue;
    let n = 0;
    try {
      for (const s of db.objectStoreNames) {
        const st = db.transaction(s, 'readonly').objectStore(s);
        if (s === 'projects') projects = (await req(st.getAll())) || [];
        else if (s === 'boards') board = ((await req(st.getAll())) || []).find((b) => b.id === 'main') || null;
        n += (await req(db.transaction(s, 'readonly').objectStore(s).count())) || 0;
      }
    } catch { /* база занята */ }
    db.close(); out.push({ name, n });
  }
  Object.assign(S, { dbs: out, projects, board });
}

const resources = () => performance.getEntriesByType('resource').map((r) => ({ name: decodeURIComponent(r.name.split(/[?#]/)[0].split('/').pop() || '/'), bytes: r.decodedBodySize || r.transferSize || 0, ms: r.duration }));
const kind = (n) => (/\.m?js$/.test(n) ? 'Скрипты' : /\.css$/.test(n) ? 'Стили' : /\.(webp|png|jpe?g|svg|avif)$/.test(n) ? 'Картинки' : 'Прочее');
function shares() { const m = {}; for (const r of resources()) m[kind(r.name)] = (m[kind(r.name)] || 0) + r.bytes; return Object.entries(m).filter((e) => e[1] > 0).sort((a, b) => b[1] - a[1]); }

const lsBytes = () => { let n = 0; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); n += (k.length + (localStorage.getItem(k) || '').length) * 2; } return n; };

/* что браузер действительно получил для этой страницы — по-человечески, без имён файлов */
const GROUPS = [['Оформление', /\.css$/], ['Сценарии интерфейса', /\.m?js$/], ['Кадры и фоны', /\.(webp|jpe?g|avif|png)$/], ['Значки и схемы', /\.svg$/], ['Шрифты', /\.(woff2?|ttf|otf)$/], ['Справочные данные', /\.(json|webmanifest)$/]];
function loaded() {
  const r = performance.getEntriesByType('resource').map((e) => ({ path: e.name.split(/[?#]/)[0], bytes: e.decodedBodySize || e.transferSize || 0, ms: e.duration })).filter((e) => e.bytes);
  if (!r.length) return [];
  const sum = (l) => l.reduce((a, e) => a + e.bytes, 0);
  const out = GROUPS.map(([t, re]) => [t, r.filter((e) => re.test(e.path))]).filter((g) => g[1].length).map(([t, l]) => [`${t}: ${num(l.length)}`, size(sum(l))]);
  const lib = r.filter((e) => e.path.includes('/vendor/') && /\.(m?js|css)$/.test(e.path));
  if (lib.length) out.push([`Готовые библиотеки: ${num(lib.length)}`, size(sum(lib))]);
  out.push(['Всего получено', size(sum(r))], ['Самый крупный файл', size(Math.max(...r.map((e) => e.bytes)))],
    ['Средняя загрузка', num(r.reduce((a, e) => a + e.ms, 0) / r.length) + ' мс'], ['Самая долгая загрузка', num(Math.max(...r.map((e) => e.ms))) + ' мс']);
  return out;
}

/* доли 0…1; null — браузер не даёт */
function ratios() {
  const m = performance.memory, r = resources(), sh = shares(), tot = sh.reduce((a, e) => a + e[1], 0), c = navigator.connection;
  const avg = frames.length ? frames.reduce((a, b) => a + b, 0) / frames.length : 0;
  return [
    ['Кадры к 60/с', avg ? Math.min(1, 1000 / avg / 60) : null],
    ['Куча JS', m?.jsHeapSizeLimit ? m.usedJSHeapSize / m.jsHeapSizeLimit : null],
    ['Хранилище', S.sto ? S.sto.usage / S.sto.quota : null],
    ['Настройки, из 5 МБ', Math.min(1, lsBytes() / 5242880)],
    ['Скрипты в трафике', tot ? (sh.find((e) => e[0] === 'Скрипты')?.[1] || 0) / tot : null],
    ['Из кэша', r.length ? performance.getEntriesByType('resource').filter((e) => e.transferSize === 0 && e.decodedBodySize > 0).length / r.length : null],
    ['Батарея', S.bat ? S.bat.level : null],
    ['Канал, из 10 Мбит', c?.downlink ? Math.min(1, c.downlink / 10) : null]
  ];
}

function facts() {
  const c = navigator.connection, d = new Date(), nav = performance.getEntriesByType('navigation')[0], r = resources(), m = performance.memory;
  const own = [];
  if (route() === 'projects') own.push(['Проекты', S.projects ? num(S.projects.length) : null], ['Файлы проектов', S.projects ? num(S.projects.reduce((a, p) => a + (p.files?.length || 0), 0)) : null], ['Диалоги', num(arr('nox.chat.threads').length)]);
  if (route() === 'board') own.push(...[['todo', 'Очередь'], ['doing', 'В работе'], ['done', 'Готово']].map(([id, t]) => [t, S.board ? num(S.board.cols.find((x) => x.id === id)?.cards.length || 0) : '0']));
  if (route() === 'downloads') own.push(['Загружено файлов', num(r.length)], ['Объём', r.length ? size(r.reduce((a, x) => a + x.bytes, 0)) : null], ['Занято на диске', S.sto ? size(S.sto.usage) : null]);
  return [...own,
    ['Время', d.toLocaleTimeString('ru-RU')], ['Дата', d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })],
    ['Сеть', navigator.onLine ? 'онлайн' : 'офлайн'], ['Канал', c?.downlink ? num(c.downlink, 1) + ' Мбит/с' : null],
    ['Ядра', navigator.hardwareConcurrency || null], ['Память', navigator.deviceMemory ? '≥' + navigator.deviceMemory + ' ГБ' : null],
    ['Экран', `${screen.width}×${screen.height}`], ['Окно', `${innerWidth}×${innerHeight}`], ['Плотность', num(devicePixelRatio, 2) + '×'],
    ['Язык', navigator.language], ['Пояс', Intl.DateTimeFormat().resolvedOptions().timeZone],
    ['Открытие', nav?.domContentLoadedEventEnd ? num(nav.domContentLoadedEventEnd / 1000, 1) + ' с' : null],
    ['Файлов получено', num(r.length)], ['Куча JS', m ? size(m.usedJSHeapSize) : null],
    ['Диск занят', S.sto ? size(S.sto.usage) : null], ['Квота', S.sto ? size(S.sto.quota) : null],
    ['Баз в браузере', S.dbs ? num(S.dbs.length) : null], ['Записей в базах', S.dbs ? num(S.dbs.reduce((a, x) => a + x.n, 0)) : null],
    ['Ключей настроек', num(localStorage.length)], ['Узлов страницы', num(document.getElementsByTagName('*').length)],
    ['RTT', c?.rtt != null ? c.rtt + ' мс' : null], ['Тип сети', c?.effectiveType || null],
    ['Касание', navigator.maxTouchPoints ? 'да' : 'нет'], ['Офлайн-кэш', navigator.serviceWorker?.controller ? 'включён' : 'выключен']];
}

function records() {
  const out = [];
  for (const [k, what] of [['nox.journal', 'Журнал'], ['nox.artifacts', 'Артефакт'], ['nox.chat.threads', 'Диалог']]) for (const x of arr(k)) out.push({ what, title: x.title || x.name || what, ts: +x.ts || +x.updatedAt || 0 });
  for (const p of S.projects || []) out.push({ what: 'Проект', title: p.name, ts: p.updatedAt || 0 });
  for (const col of S.board?.cols || []) for (const k of col.cards) out.push({ what: 'Карточка', title: k.title, ts: k.ts || 0 });
  return out.sort((a, b) => b.ts - a.ts);
}

/* ---------- графики ---------- */
const SERIES = {
  frames: ['кадры, мс', () => frames.slice(-40)],
  kb: ['файлы, КБ', () => resources().slice(-40).map((r) => r.bytes / 1024)],
  ms: ['загрузка файлов, мс', () => resources().slice(-40).map((r) => r.ms)],
  days: ['записи за 14 дней', () => { const a = Array(14).fill(0), now = Date.now(); for (const x of records()) { const d = Math.floor((now - x.ts) / 864e5); if (d >= 0 && d < 14) a[13 - d]++; } return a.some(Boolean) ? a : []; }]
};
function chart(key, type, color) {
  const [cap, get] = SERIES[key], v = get();
  if (v.length < 2) return `<span class="nx-cap">${cap}</span><span class="nx-nd nx-flat">${ND}</span>`;
  const top = [...v].sort((a, b) => a - b)[Math.floor((v.length - 1) * .95)] || Math.max(...v) || 1;
  const y = (x) => (58 - Math.min(1, x / top) * 52).toFixed(1);
  let body;
  if (type === 'bar') body = v.map((x, i) => `<rect x="${(i * 200 / v.length).toFixed(1)}" y="${y(x)}" width="${(140 / v.length).toFixed(1)}" height="${(60 - y(x)).toFixed(1)}" fill="${color}" opacity="${(.55 + .45 * i / v.length).toFixed(2)}"/>`).join('');
  else { const p = v.map((x, i) => `${(i * 200 / (v.length - 1)).toFixed(1)},${y(x)}`).join(' '); body = `<polygon points="0,60 ${p} 200,60" fill="${color}" opacity=".22"/><polyline points="${p}" fill="none" stroke="${color}" stroke-width="1.6" vector-effect="non-scaling-stroke"/>`; }
  return `<span class="nx-cap">${cap}<b>до ${num(top, top < 10 ? 1 : 0)}</b></span><svg viewBox="0 0 200 60" preserveAspectRatio="none">${[15, 30, 45].map((h) => `<path d="M0 ${h}H200" stroke="#d9bd93" stroke-opacity=".12"/>`).join('')}${body}</svg>`;
}
const arcs = (p, color) => `<circle cx="40" cy="40" r="36" class="nx-tick"/><circle cx="40" cy="40" r="29" class="nx-trk"/>${p == null ? '' : `<circle cx="40" cy="40" r="29" fill="none" stroke="${color}" stroke-width="7" pathLength="100" stroke-dasharray="${(p * 100).toFixed(1)} 100" transform="rotate(-90 40 40)"/>`}`;
function ring([label, p], color) {
  return `<svg viewBox="0 0 80 80">${arcs(p, color)}<text x="40" y="45">${p == null ? '—' : num(p * 100) + '%'}</text></svg><span class="nx-cap">${label}${p == null ? `<em class="nx-nd">${ND}</em>` : ''}</span>`;
}
const rows = (list) => list.map(([l, p], i) => `<span class="nx-row"><span>${l}</span><b>${p == null ? ND : num(p * 100, p < .1 ? 1 : 0) + '%'}</b><u><s style="width:${p == null ? 0 : (p * 100).toFixed(1)}%;background:${COL[i % 3]}"></s></u></span>`).join('');
function donut(legend) {
  const sh = shares(), tot = sh.reduce((a, e) => a + e[1], 0);
  if (!tot) return `<span class="nx-nd">${ND}</span>`;
  let off = 0;
  const d = sh.map(([, b], i) => { const p = b / tot * 100, s = `<circle cx="40" cy="40" r="29" fill="none" stroke="${COL[i % 4]}" stroke-width="11" pathLength="100" stroke-dasharray="${Math.max(.5, p - 1).toFixed(1)} 100" stroke-dashoffset="${(-off).toFixed(1)}" transform="rotate(-90 40 40)"/>`; off += p; return s; }).join('');
  return `<svg viewBox="0 0 80 80"><circle cx="40" cy="40" r="38" class="nx-tick"/>${d}<text x="40" y="44">${size(tot)}</text></svg>${legend ? `<span class="nx-leg">${sh.map(([k, b], i) => `<span><u style="background:${COL[i % 4]}"></u>${k}<b>${size(b)}</b></span>`).join('')}</span>` : ''}`;
}
function radar() {
  const have = ratios().filter((r) => r[1] != null).slice(0, 6);
  if (have.length < 3) return `<span class="nx-nd">${ND}</span>`;
  const P = (r, i) => { const a = i / have.length * Math.PI * 2 - Math.PI / 2; return `${(60 + Math.cos(a) * r).toFixed(1)},${(50 + Math.sin(a) * r).toFixed(1)}`; };
  return `<svg viewBox="0 0 120 100">${[14, 28, 42].map((r) => `<polygon points="${have.map((_, i) => P(r, i)).join(' ')}" class="nx-web"/>`).join('')}<polygon points="${have.map((h, i) => P(3 + h[1] * 39, i)).join(' ')}" fill="#ff9d4a" fill-opacity=".3" stroke="#ff9d4a"/></svg>`;
}

/* ---------- наполнение меток ---------- */
let used = new WeakMap(), seq = 0, seqRoute = '';
function fill(el, pool) {
  const d = el.dataset, n = +d.n || 4, col = d.c || COL[0];
  switch (d.nx) {
    case 'fact': {
      if (!used.has(el)) used.set(el, seq++);
      const f = pool[used.get(el)];
      return f ? `<small>${f[0]}</small><b>${esc(f[1] ?? ND)}</b>` : '';
    }
    case 'meters': return rows(ratios().slice(+d.o || 0).concat(ratios()).slice(0, n));
    case 'series': return chart(d.s, d.t, col);
    case 'ring': { const r = ratios(); return ring(r[(+d.o || 0) % r.length], col); }
    case 'donut': return donut(d.l === '1');
    case 'radar': return radar();
    case 'files': { const l = loaded(); return l.length ? l.slice((+d.o || 0) % l.length).concat(l.slice(0, (+d.o || 0) % l.length)).slice(0, n).map(([t, v]) => `<span class="nx-file"><span>${t}</span><b>${v}</b></span>`).join('') : `<span class="nx-nd">${ND}</span>`; }
    case 'records': {
      const l = records().slice(+d.o || 0, (+d.o || 0) + n);
      return l.map((x, i) => `<span class="nx-rec" style="border-color:${COL[i % 3]}"><small>${x.what}${x.ts ? ' · ' + new Date(x.ts).toLocaleDateString('ru-RU') : ''}</small><b>${esc(x.title)}</b></span>`).join('') || `<span class="nx-rec"><small>Записи пользователя</small><b class="nx-nd">${ND} · здесь появятся ваши записи</b></span>`;
    }
    case 'count': {
      const all = records(), c = d.k === 'Проект' ? S.projects?.length : d.k === 'Файлы' ? S.projects?.reduce((a, p) => a + (p.files?.length || 0), 0) : d.k === 'Инструкции' ? S.projects?.filter((p) => p.instructions || p.instr).length : d.k === 'Диалоги' ? arr('nox.chat.threads').length : d.k === 'Задачи' ? all.filter((x) => x.what === 'Карточка').length : all.filter((x) => x.what === d.k).length;
      return `<b>${c == null ? '—' : num(c)}</b><small>${d.k}</small>`;
    }
  }
  return '';
}
// голое «—» вместо значения в панелях → честная подпись (владельцы перезапишут, когда значение появится)
const DASH = '.dl-n,.dm-fps,.dm-st,.datagrid-content,#view .fw-medium,#view .h1,.px-meta b,tz-tile b,.r5-m b,.rzw-b .mono,.r2-dl dd';
const dashes = () => { for (const el of document.querySelectorAll(DASH)) if (!el.firstElementChild && el.textContent.trim() === '—') el.textContent = ND; };
function refresh() {
  if (document.hidden) return;
  dashes();
  if (seqRoute !== route()) { seqRoute = route(); seq = 0; used = new WeakMap(); }
  const pool = facts();
  for (const el of document.querySelectorAll('[data-nx]')) {
    const html = fill(el, pool);
    if (el.__h !== html) { el.__h = html; el.innerHTML = html; }
  }
}
let queued = 0;
const soon = () => { if (!queued) queued = setTimeout(() => { queued = 0; refresh(); }, 60); };
new MutationObserver((m) => { if (m.some((r) => [...r.addedNodes].some((n) => n.nodeType === 1 && (n.matches('[data-nx]') || n.querySelector('[data-nx]'))))) soon(); }).observe(document.body, { childList: true, subtree: true });
setInterval(refresh, 1000);
scan().then(soon); setInterval(() => scan(), 7000);
addEventListener('hashchange', () => { scan().then(soon); });
soon();
