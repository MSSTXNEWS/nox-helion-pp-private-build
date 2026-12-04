/* NOX mobile: экраны 1,3,4,5,6,7,8,10 (Пульт, ИИ-голос, Сервисы, Мир, Кино, Память, /self, Настройки). */
import { $, $$, esc, ic, art, orb, uid, LS, ago, state, licBlock, sheet, closeSheet, toast, route, go, header, ACTS, SERVICES, DESKTOP_ONLY, cfg, applyTheme, tbl, md, share, download, pickFile } from './core.js';
import { call, ask, streamTurn, stopTurn, base } from './api.js';
import { lib } from './lib.js';
import { worldFeed } from './feed.js';
import { scene } from './scenes.js';
import { pushCard } from './push.js';

const ARTS = [1, 2, 3, 4, 5, 6, 7];

/* ===== 1 · Пульт ===== */
route('home', { async render(v) {
  const tiles = ['chat', 'board', 'cinema', 'music', 'voice', 'memory', 'translate', 'writer'].map((id) => SERVICES.find((s) => s.id === id));
  v.innerHTML = `<div class="tp"><button class="av" data-go="#/self" aria-label="О сборке /self"><span>Я</span><i></i></button><button class="sf" data-act="search" aria-label="Поиск по NOX">${ic('search')}<span>Поиск по NOX</span></button><button class="ib" data-act="events" aria-label="События${LS.get('nox.unread', false) ? ', есть новое' : ''}">${ic('bell')}${LS.get('nox.unread', false) ? '<em></em>' : ''}</button></div>
  <div class="row" style="padding-top:0;padding-bottom:16px">${[['bolt', 'Сводка дня', '#/world', 1], ['note', 'Заметка', 'note', 1], ['check', 'Задача', '#/world', 0], ['mic', 'Диктовка', '#/ai', 1], ['clip', 'Файл', '#/studio/writer', 0], ['sliders', 'Мир', '#/settings', 0]].map(([i, t, g, n]) => `<button class="stv" ${g.startsWith('#') ? `data-go="${g}"` : `data-act="${g}"`}><div class="sr ${n ? 'new' : ''}"><span>${ic(i)}</span></div><small>${t}</small></button>`).join('')}</div>
  <div class="hero card">${scene("hero-"+new Date().getHours(), { kind: "dawn", palette: "dawn", h: 176, cls: "bg" })}<div class="tx"><small>Добрый ${new Date().getHours() < 5 ? 'ночи' : new Date().getHours() < 12 ? 'утро' : new Date().getHours() < 18 ? 'день' : 'вечер'}</small><h2>Чем займёмся?</h2></div><div class="orb-w" style="position:absolute;right:40px;top:8px">${orb(92, 'idle', 'sm')}</div><button class="ask" data-go="#/chat" aria-label="Спросить NOX">${ic('search')}<span>Спросить NOX…</span><b>${ic('up')}</b></button></div>
  <div style="height:20px"></div><div class="shh"><h3>Сервисы</h3><a href="#/services" data-go="#/services">Все${ic('next')}</a></div>
  <div class="tls">${tiles.map((s) => `<button class="tl" data-go="${s.go}" style="--c:${s.c}"><span class="tli">${ic(s.i)}</span><small>${s.t}</small></button>`).join('')}</div>
  <div style="height:20px"></div><div id="cont"></div><div class="stack" style="margin-top:16px"><div class="card" style="padding:16px;display:grid;gap:8px" id="health"><b>Ядро NOX</b>${state('NA', 'проверяю /v7/health…', 'ПРОВЕРКА')}</div>
  <div class="card" style="padding:16px;display:grid;gap:8px" id="morning"><b>Сводка дня</b>${state('NA', 'загружаю /api/nox/morning…', 'ЗАГРУЗКА')}</div></div>`;
  const cs = (await (await tbl('convs')).toArray()).sort((a, b) => b.ts - a.ts)[0];
  if (cs) $('#cont', v).innerHTML = `<button class="cont card" data-go="#/chat/${cs.id}"><div class="th pi">${art(3)}</div><div style="flex:1;min-width:0"><b style="display:block;font:600 15px/20px Inter;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(cs.title)}</b><small class="mut">Чат · ${ago(cs.ts)}</small></div>${ic('next')}</button>`;
  const [h, m] = await Promise.all([call('/v7/health'), call('/api/nox/morning')]);
  const hb = $('#health', v), mb = $('#morning', v); if (!hb) return;
  hb.innerHTML = `<b>Ядро NOX</b>${state(h.cls.status, h.cls.reason)}` + (h.data && typeof h.data === 'object' ? `<small class="mut">${esc(JSON.stringify(h.data).slice(0, 160))}</small>` : '');
  const txt = m.data && (m.data.text || m.data.summary || m.data.morning || (typeof m.data === 'string' ? m.data : ''));
  mb.innerHTML = `<b>Сводка дня</b>${state(m.cls.status, m.cls.status === 'LIVE' ? '' : m.cls.reason)}${txt ? `<p style="font-size:14px;line-height:20px">${esc(String(txt).slice(0, 400))}</p>` : ''}`;
} });

ACTS.search = () => {
  const items = [...SERVICES.map((s) => ({ t: s.t, s: s.s, go: s.go, i: s.i })), ...DESKTOP_ONLY.map((t) => ({ t, s: 'только на десктопе', go: null, i: 'lock' }))];
  sheet(`<h3>Поиск</h3><input class="in" id="q" type="search" placeholder="Сервис, команда, диалог…" aria-label="Поиск" autofocus><div id="res" style="margin-top:8px"></div>`, (s) => {
    const q = $('#q', s), r = $('#res', s);
    const draw = async () => { const t = q.value.trim().toLowerCase(); const convs = (await (await tbl('convs')).toArray()).map((c) => ({ t: c.title, s: 'диалог · ' + ago(c.ts), go: '#/chat/' + c.id, i: 'chat' }));
      const f = [...items, ...convs].filter((x) => !t || (x.t + ' ' + x.s).toLowerCase().includes(t)).slice(0, 14);
      r.innerHTML = f.map((x) => `<button class="li" ${x.go ? `data-go="${x.go}"` : 'disabled'} style="${x.go ? '' : 'opacity:.55'}">${ic(x.i)}<span><b>${esc(x.t)}</b><small>${esc(x.s)}</small></span></button>`).join('') || '<p class="mut">Ничего не найдено</p>'; };
    q.addEventListener('input', draw); draw();
  });
};
ACTS.events = async () => {
  LS.set('nox.unread', false); document.querySelector('[data-act=events] em')?.remove();
  const s = sheet(`<h3>События</h3><div id="ev">${state('NA', 'загрузка', 'ЗАГРУЗКА')}</div>`);
  const m = await call('/api/nox/morning'); $('#ev', s).innerHTML = state(m.cls.status, m.cls.reason) + (m.data ? `<pre style="white-space:pre-wrap;font:13px/18px Inter;margin-top:8px">${esc(JSON.stringify(m.data, null, 2).slice(0, 1200))}</pre>` : '');
};
ACTS.note = () => sheet(`<h3>Быстрая заметка</h3><textarea class="in" id="nt" placeholder="Текст заметки" aria-label="Текст заметки" autofocus></textarea><div class="row2" style="margin-top:12px"><button class="btn p" data-act="note-save">Сохранить</button></div>`);
ACTS['note-save'] = async () => {
  const text = $('#nt').value.trim(); if (!text) return; const n = { id: uid(), text, ts: Date.now() }; await (await tbl('notes')).put(n);
  const r = await call('/api/notes', { method: 'POST', body: { text, id: n.id }, timeout: 4000 }); closeSheet();
  toast(r.cls.status === 'LIVE' ? 'Заметка сохранена (устройство и сервер)' : 'Сохранено на устройстве · сервер: ' + r.cls.status);
};

/* ===== 4 · Сервисы ===== */
route('services', { render(v) {
  const groups = ['Все', 'Работа', 'Медиа', 'Система']; let g = 'Все';
  v.innerHTML = `<div class="ttl"><h1>Сервисы</h1><button class="av" data-go="#/self" aria-label="О сборке"><span>Я</span></button></div><button class="mx sf" data-act="search">${ic('search')}<span>Найти сервис или команду</span></button><div class="row" style="padding:12px 20px" id="grp">${groups.map((x) => `<button class="chip ${x === g ? 'on' : ''}" data-g="${x}" aria-pressed="${x === g}">${x}</button>`).join('')}</div><div id="list"></div>
  <div class="mx card" style="padding:0;margin-top:12px;overflow:hidden"><div style="height:84px">${scene("svc-banner", { kind: "orbit", palette: "lagoon", h: 84 })}</div><div style="padding:16px"><b>Студии: ${DESKTOP_ONLY.slice(0, 3).join(', ')}</b><small class="mut" style="display:block;margin-top:4px">Доступны на десктопе. Здесь: «${DESKTOP_ONLY.join('», «')}» не показываются.</small></div></div>`;
  const draw = () => { $('#list', v).innerHTML = `<div class="grp">${SERVICES.filter((s) => g === 'Все' || s.g === g).map((s) => `<button class="li" data-go="${s.go}" style="padding:8px 16px"><span class="tli" style="--c:${s.c};width:48px;height:48px;border-radius:16px">${ic(s.i)}</span><span style="flex:1"><b>${s.t}</b><small>${s.s}${s.studio ? ' · студия' : ''}</small></span>${ic('next')}</button>`).join('')}</div>`; };
  $('#grp', v).addEventListener('click', (e) => { const b = e.target.closest('[data-g]'); if (!b) return; g = b.dataset.g; $$('#grp .chip', v).forEach((c) => { c.classList.toggle('on', c === b); c.setAttribute('aria-pressed', c === b); }); draw(); });
  draw();
} });

/* ===== 5 · Мир: лента + доска ===== */
route('world', { async render(v) {
  let tab = 'feed';
  v.innerHTML = `${header('Мир', 'события, сводки, задачи', '', '#/home')}<div class="seg" role="tablist" id="seg"><button class="on" data-t="feed" role="tab">Лента</button><button data-t="board" role="tab">Доска</button><button data-t="ev" role="tab">События</button></div><div style="height:12px"></div><div id="wb"></div>`;
  const draw = async () => {
    const w = $('#wb', v);
    if (tab === 'feed') {
      await worldFeed(v);
    } else if (tab === 'board') {
      const cols = LS.get('nox.board', { 'К делу': [], 'В работе': [], 'Готово': [] });
      w.innerHTML = `<div class="kan">${Object.keys(cols).map((k) => `<section aria-label="${k}"><h4>${k} · ${cols[k].length}</h4>${cols[k].map((c, i) => `<div class="cd"><span>${esc(c)}</span><span style="display:flex;gap:4px">${k !== 'К делу' ? `<button class="ib" style="width:44px;height:44px;border-radius:12px" data-act="mv" data-k="${k}" data-i="${i}" data-d="-1" aria-label="Назад">${ic('back')}</button>` : ''}${k !== 'Готово' ? `<button class="ib" style="width:44px;height:44px;border-radius:12px" data-act="mv" data-k="${k}" data-i="${i}" data-d="1" aria-label="Дальше">${ic('next')}</button>` : `<button class="ib" style="width:44px;height:44px;border-radius:12px" data-act="rm" data-k="${k}" data-i="${i}" aria-label="Удалить">${ic('trash')}</button>`}</span></div>`).join('')}${k === 'К делу' ? `<button class="btn s" data-act="add-task">${ic('plus')}Задача</button>` : ''}</section>`).join('')}</div><p class="note">Локально на устройстве. Перенос на сервер: HOLD (нет подтверждённого эндпоинта).</p>`;
    } else {
      const r = await call('/api/pc-metrics'); w.innerHTML = `<div class="pad"><div class="card" style="padding:16px;display:grid;gap:8px"><b>Нагрузка сервера</b>${state(r.cls.status, r.cls.reason)}${r.data ? `<pre style="white-space:pre-wrap;font:13px/18px Inter">${esc(JSON.stringify(r.data, null, 2).slice(0, 900))}</pre>` : ''}</div></div>`;
    }
  };
  $('#seg', v).addEventListener('click', (e) => { const b = e.target.closest('[data-t]'); if (!b) return; tab = b.dataset.t; $$('#seg button', v).forEach((x) => x.classList.toggle('on', x === b)); draw(); });
  ACTS.redrawWorld = draw; draw();
} });
const moveTask = (k, i, d) => { const b = LS.get('nox.board', { 'К делу': [], 'В работе': [], 'Готово': [] }); const ks = Object.keys(b); const [t] = b[k].splice(i, 1); b[ks[ks.indexOf(k) + d]].push(t); LS.set('nox.board', b); ACTS.redrawWorld(); };
ACTS.mv = (a) => moveTask(a.dataset.k, +a.dataset.i, +a.dataset.d);
ACTS.rm = (a) => { const b = LS.get('nox.board', {}); b[a.dataset.k].splice(+a.dataset.i, 1); LS.set('nox.board', b); ACTS.redrawWorld(); };
ACTS['add-task'] = () => sheet(`<h3>Новая задача</h3><input class="in" id="tk" placeholder="Что сделать" aria-label="Задача" autofocus><div class="row2" style="margin-top:12px"><button class="btn p" data-act="task-save">Добавить</button></div>`);
ACTS['task-save'] = () => { const t = $('#tk').value.trim(); if (!t) return; const b = LS.get('nox.board', { 'К делу': [], 'В работе': [], 'Готово': [] }); b['К делу'].push(t); LS.set('nox.board', b); closeSheet(); ACTS.redrawWorld?.(); };
ACTS.copy = async (a) => { try { await navigator.clipboard.writeText(a.dataset.t); toast('Скопировано'); } catch { toast('Не удалось скопировать'); } };
ACTS.share = (a) => share(a.dataset.t);

/* ===== 6 · Кинотеатр (локальные файлы, готовый плеер = нативный <video> + Media Session; Media Chrome не бандлим) ===== */
route('cinema', { async render(v) {
  v.innerHTML = `<div style="height:200px;position:relative;margin:0 0 12px">${art(3)}<div style="position:absolute;inset:0;background:linear-gradient(transparent 62%,var(--bg))"></div><div style="position:absolute;left:20px;top:16px"><button class="ib" data-go="#/services" aria-label="Назад" style="background:rgba(10,10,14,.6);color:#fff">${ic('back')}</button></div></div>
  <div class="pad"><span class="bdg n">ЛОКАЛЬНЫЙ ФАЙЛ</span><h1 style="font:700 24px/28px Inter;margin-top:8px" id="ct">Кинотеатр</h1><p class="mut" id="cs">Источник не выбран. Файлы остаются на устройстве.</p>
  <div class="canvas-wrap" id="cv" style="margin:12px 0;min-height:180px"><button class="btn p" data-act="cin-pick">${ic('plus')}Выбрать видео или аудио</button></div><div class="shh" style="padding:0"><h3>Далее</h3></div><div class="row" style="padding:0" id="cq"></div></div>`;
  const q = []; let urls = [];
  const play = (f) => { const u = URL.createObjectURL(f); urls.push(u); const m = f.type.startsWith('audio') ? 'audio' : 'video'; $('#cv', v).innerHTML = `<${m} controls playsinline preload="metadata" src="${u}" style="width:100%;border-radius:20px" aria-label="${esc(f.name)}"></${m}>`; $('#ct', v).textContent = f.name.replace(/\.[^.]+$/, ''); $('#cs', v).textContent = (f.size / 1048576).toFixed(1) + ' МБ · ' + (f.type || 'файл');
    const el = $('#cv ' + m, v); el.onerror = () => { $('#cs', v).innerHTML = state('FAIL', 'файл не воспроизводится в этом браузере'); };
    if ('mediaSession' in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: f.name }); };
  ACTS['cin-pick'] = async () => { const fs = await pickFile('video/*,audio/*', true); if (!fs?.length) return; fs.forEach((f) => q.push(f)); play(fs[0]); $('#cq', v).innerHTML = q.map((f, i) => `<button class="ps" data-act="cin-play" data-i="${i}" style="width:104px"><div class="pi" style="height:145px">${art(ARTS[(i + 1) % 7])}</div><b>${esc(f.name)}</b><small>${(f.size / 1048576).toFixed(0)} МБ</small></button>`).join(''); };
  ACTS['cin-play'] = (a) => play(q[+a.dataset.i]);
  return () => urls.forEach((u) => URL.revokeObjectURL(u));
} });

/* ===== 7 · Что я знаю о тебе (локальная память; серверная /v7/memory = HOLD) ===== */
route('memory', { async render(v) {
  const t = await tbl('facts'); let list = (await t.toArray()).sort((a, b) => b.ts - a.ts); const ask = LS.get('nox.mem.ask', true);
  const srv = await call('/v7/memory');
  v.innerHTML = `${header('Что я знаю о тебе', list.length + ' фактов · только сказанное тобой', `<button class="ib" data-act="fact-add" aria-label="Добавить факт">${ic('plus')}</button>`)}
  <div class="card mx" style="padding:16px;margin-bottom:12px"><p style="font-size:14px;line-height:20px">У каждого факта указан источник. Я ничего не придумываю и не сохраняю без твоего согласия.</p><div style="margin-top:8px">${state(srv.cls.status === 'LIVE' ? 'LIVE' : 'HOLD', srv.cls.status === 'LIVE' ? 'серверная память подключена' : 'серверная память /v7/memory не подключена: факты хранятся только на этом устройстве', srv.cls.status === 'LIVE' ? '' : 'ТОЛЬКО ЛОКАЛЬНО')}</div></div>
  <div id="fl" class="stack"></div><div class="card mx" style="padding:16px;display:flex;align-items:center;gap:12px"><div style="flex:1"><b>Запоминать новое</b><small class="mut" style="display:block">${ask ? 'Спрашивать перед сохранением' : 'Не спрашивать'}</small></div><button class="btn s" data-act="mem-ask" aria-pressed="${ask}">${ask ? 'Спрашивать' : 'Выкл'}</button></div>
  <div class="row2 pad" style="margin-top:12px"><button class="btn d" data-act="mem-wipe">${ic('trash')}Забыть всё</button><button class="btn" data-act="mem-export">${ic('down')}Экспорт</button></div>`;
  const draw = async () => { list = (await t.toArray()).sort((a, b) => b.ts - a.ts); $('#fl', v).innerHTML = list.length ? list.map((f) => `<div class="card" style="padding:16px;display:grid;gap:8px"><span class="bdg">${esc(f.kind || 'ФАКТ')}</span><b style="font:600 16px/22px Inter">${esc(f.text)}</b><small class="mut">${esc(f.src || 'добавлено вручную')} · ${new Date(f.ts).toLocaleDateString('ru-RU')}</small><div class="row2"><button class="btn s" data-act="fact-edit" data-id="${f.id}">${ic('pen')}Править</button><button class="btn s d" data-act="fact-del" data-id="${f.id}">${ic('trash')}Забыть</button></div></div>`).join('') : `<div class="card" style="padding:20px;text-align:center"><b>Пока ничего не сохранено</b><p class="mut">Добавьте факт кнопкой «+» или сохраните из чата.</p></div>`; };
  ACTS['fact-add'] = () => sheet(`<h3>Новый факт</h3><textarea class="in" id="ft" aria-label="Факт" autofocus placeholder="Например: отвечать коротко"></textarea><div class="row2" style="margin-top:12px"><button class="btn p" data-act="fact-save" data-id="">Сохранить</button></div>`);
  ACTS['fact-edit'] = (a) => { const f = list.find((x) => x.id === a.dataset.id); sheet(`<h3>Править факт</h3><textarea class="in" id="ft" aria-label="Факт" autofocus>${esc(f.text)}</textarea><div class="row2" style="margin-top:12px"><button class="btn p" data-act="fact-save" data-id="${f.id}">Сохранить</button></div>`); };
  ACTS['fact-save'] = async (a) => { const text = $('#ft').value.trim(); if (!text) return; const old = list.find((x) => x.id === a.dataset.id); await t.put({ ...(old || { id: uid(), src: 'вручную', kind: 'ФАКТ' }), text, ts: Date.now() }); closeSheet(); draw(); };
  ACTS['fact-del'] = (a) => sheet(`<h3>Забыть факт?</h3><p class="mut">Он будет удалён с этого устройства без возможности восстановления.</p><div class="row2" style="margin-top:12px"><button class="btn d" data-act="fact-del-ok" data-id="${a.dataset.id}">Забыть</button><button class="btn" data-close data-act="close">Отмена</button></div>`);
  ACTS['fact-del-ok'] = async (a) => { await t.delete(a.dataset.id); closeSheet(); draw(); toast('Забыто'); };
  ACTS.close = closeSheet;
  ACTS['mem-ask'] = () => { LS.set('nox.mem.ask', !LS.get('nox.mem.ask', true)); go('#/memory'); };
  ACTS['mem-wipe'] = () => sheet(`<h3>Забыть всё?</h3><p class="mut">Все локальные факты будут удалены.</p><div class="row2" style="margin-top:12px"><button class="btn d" data-act="mem-wipe-ok">Забыть всё</button><button class="btn" data-act="close">Отмена</button></div>`);
  ACTS['mem-wipe-ok'] = async () => { await t.clear?.() ?? await Promise.all(list.map((f) => t.delete(f.id))); closeSheet(); draw(); };
  ACTS['mem-export'] = () => download('nox-memory.json', new Blob([JSON.stringify(list, null, 2)], { type: 'application/json' }));
  draw();
} });

/* ===== 8 · /self ===== */
route('self', { async render(v) {
  const h = await call('/v7/health');
  v.innerHTML = `${header('/self', 'кто я и что знаю', '', '#/home')}<div class="card mx" style="padding:16px;display:flex;gap:16px;align-items:center">${orb(72, 'idle', 'sm')}<div><b style="font:700 20px/28px Inter">NOX HELION</b><div><span class="bdg">ИИ · НЕ ЧЕЛОВЕК</span></div></div></div>
  <div style="height:12px"></div><div class="grp"><div class="li" style="padding:8px 16px"><span style="flex:1"><small>ВЕРСИЯ</small><b>mobile 0.1 · web-live-mobile</b></span></div><div class="li" style="padding:8px 16px"><span style="flex:1"><small>API-база</small><b>${esc(base() || 'тот же origin')}</b></span></div><div class="li" style="padding:8px 16px"><span style="flex:1"><small>Хранилище</small><b>${esc((await import('./core.js').then((m) => m.store())).kind)}</b></span></div></div>
  <div class="card mx" style="padding:16px;margin-top:12px;display:grid;gap:6px"><b>Чего я не знаю</b>${state(h.cls.status, h.cls.status === 'LIVE' ? '' : 'Связь с ядром не подтверждена. Я её не имитирую.')}${h.data ? `<small class="mut">${esc(JSON.stringify(h.data).slice(0, 240))}</small>` : ''}</div>
  <div class="card mx" style="padding:16px;margin-top:12px;display:grid;gap:8px"><b>Мои границы · три запрета</b><span class="bdg ok">Нет несовершеннолетним</span><span class="bdg ok">Нет реальным людям без согласия</span><span class="bdg ok">Нет незаконному</span><p class="mut" style="font-size:13px;line-height:18px">Я ИИ, не человек. Не заявляю о сознании или чувствах; говорю о «функциональном состоянии» по данным.</p></div>`;
} });

/* ===== 10 · Настройки / миры ===== */
route('settings', { render(v) {
  const worlds = [['HELION', 'чёрное солнце', 1], ['CHRONOS', 'латунь и время', 2], ['SOMNIUM', 'перламутр, сон', 5], ['FORGE', 'титан и жар', 6], ['SYNAPSE', 'нейромембрана', 7]];
  const seg = (id, vals, cur) => `<div class="seg" role="group" aria-label="${id}" style="margin:0">${vals.map(([k, t]) => `<button class="${k === cur ? 'on' : ''}" data-act="set" data-id="${id}" data-v="${k}" aria-pressed="${k === cur}">${t}</button>`).join('')}</div>`;
  v.innerHTML = `${header('Миры и настройки', 'один IA, разные материалы', '', '#/home')}<div class="row" style="padding-bottom:12px">${worlds.map(([n, d, a]) => `<button class="ps" data-act="set" data-id="world" data-v="${n}" style="width:132px" aria-pressed="${cfg.world === n}"><div class="pi" style="height:160px;${cfg.world === n ? 'outline:3px solid var(--ac)' : ''}">${art(a)}</div><b>${n}</b><small>${d}</small></button>`).join('')}</div>
  <div class="stack"><div class="card" style="padding:16px;display:grid;gap:10px" id="pushc"></div><div class="card" style="padding:16px;display:grid;gap:10px"><b>Жизнь мира</b><small class="mut">Мастер-переключатель движения</small>${seg('quality', [['ECO', 'ECO'], ['AUTO', 'AUTO'], ['BAL', 'BAL'], ['MAX', 'MAX']], cfg.quality)}</div>
  <div class="card" style="padding:16px;display:flex;align-items:center;gap:12px"><div style="flex:1"><b>Уменьшить движение</b><small class="mut" style="display:block">Reduced Motion · статичный орб</small></div>${seg('rm', [['0', 'Выкл'], ['1', 'Вкл']], cfg.rm ? '1' : '0')}</div>
  <div class="card" style="padding:16px;display:grid;gap:10px"><b>Тема</b>${seg('theme', [['dark', 'Тёмная'], ['light', 'Светлая'], ['auto', 'Авто']], cfg.theme)}</div>
  <div class="card" style="padding:16px;display:grid;gap:10px"><b>Сервер razum</b><small class="mut">Пусто = тот же origin. Например https://host:8080</small><input class="in" id="apib" value="${esc(localStorage.getItem('nox.api') || '')}" placeholder="тот же origin" aria-label="Адрес API" inputmode="url"><button class="btn s" data-act="api-save">Сохранить адрес</button></div>
  <div class="card" style="padding:16px;display:grid;gap:10px"><b>Диктовка: Web Speech</b><small class="mut">Приватность: браузер отправляет аудио в Google. По умолчанию выключено; без неё работает локальный Whisper.</small>${seg('ws', [['0', 'Выкл'], ['1', 'Вкл (аудио уходит в Google)']], cfg.webSpeech ? '1' : '0')}</div></div>
  <p class="note">При наборе текста движение снижается. Три запрета действуют во всех мирах.</p>`;
  pushCard($('#pushc', v));
} });
ACTS.set = (a) => { const { id, v } = a.dataset; if (id === 'rm') cfg.rm = v === '1'; else if (id === 'ws') cfg.webSpeech = v === '1'; else cfg[id] = v; go('#/settings'); setTimeout(() => location.hash === '#/settings' && applyTheme(), 0); };
ACTS['api-save'] = () => { const val = $('#apib').value.trim(); if (val) localStorage.setItem('nox.api', val); else localStorage.removeItem('nox.api'); toast('Адрес сохранён'); };

/* ===== 3 · ИИ-ассистент (голос): орб-состояния, STT = локальный Whisper (Transformers.js) или Web Speech за флагом; TTS = Web Speech Synthesis ===== */
route('ai', { async render(v) {
  let st = 'idle', rec = null, stream = null, ctl = null; const LBL = { idle: 'Покой', listening: 'Слушаю', thinking: 'Думаю', speaking: 'Отвечаю', error: 'Ошибка' };
  v.innerHTML = `${header('Голос', 'NOX · ИИ-ассистент', `<button class="ib" data-go="#/settings" aria-label="Настройки">${ic('sliders')}</button>`, '#/home')}
  <div class="row" style="gap:8px;padding-top:8px;justify-content:center;overflow:visible" id="chips">${Object.entries(LBL).slice(0, 4).map(([k, t]) => `<span class="chip" data-k="${k}">${t}</span>`).join('')}</div>
  <div class="vstage" id="orbw" data-state="idle"><div class="vbg" aria-hidden="true">${scene('voice-bg', { kind: 'orbit', palette: 'violet', h: 300, cls: 'bgv' })}</div>${orb(228, 'idle')}<i class="vring" aria-hidden="true"></i></div>
  <div class="wave" aria-hidden="true">${[16, 32, 44, 24, 40, 20, 36, 14, 28].map((h, i) => `<i style="height:${h}px;animation-delay:-${(i * .3).toFixed(1)}s"></i>`).join('')}</div>
  <div style="text-align:center;padding:8px 32px 0"><div id="stt" role="status" aria-live="polite" style="font:700 22px/28px Inter">Покой</div><p class="mut" id="said" style="margin-top:4px;min-height:44px"></p></div>
  <div style="display:flex;justify-content:center;align-items:center;gap:24px;margin-top:8px"><button class="ib" style="width:56px;height:56px;border-radius:20px" data-act="v-type" aria-label="Ввести текстом">${ic('kbd')}</button><button class="btn p" id="vmic" style="width:72px;height:72px;padding:0;border-radius:26px" aria-label="Говорить" aria-pressed="false">${ic('mic')}</button><button class="ib" style="width:56px;height:56px;border-radius:20px" data-act="v-mute" aria-label="Остановить озвучку">${ic('stop')}</button></div>
  <p class="note" id="vnote" style="margin-top:16px">Я — ИИ, не человек. Без чувств и сознания; о состоянии ядра говорю только по данным.</p>`;
  const level = (x) => { const o = $('#orbw', v); if (o) o.style.setProperty('--lv', x.toFixed(2)); }; let raf = 0, actx = null;
  const meter = (stm) => { try { actx = new (window.AudioContext || window.webkitAudioContext)(); const an = actx.createAnalyser(); an.fftSize = 256; actx.createMediaStreamSource(stm).connect(an); const buf = new Uint8Array(an.frequencyBinCount); const tick = () => { an.getByteTimeDomainData(buf); let m = 0; for (const b of buf) m = Math.max(m, Math.abs(b - 128)); level(Math.min(1, m / 60)); raf = requestAnimationFrame(tick); }; if (!matchMedia('(prefers-reduced-motion: reduce)').matches && !cfg.rm) tick(); } catch { /* без индикатора */ } };
  const unmeter = () => { cancelAnimationFrame(raf); try { actx?.close(); } catch { /* */ } actx = null; level(0); };
  const set = (s, said) => { st = s; $('#stt', v).textContent = LBL[s]; $('.orb', v).dataset.state = s; $('#orbw', v).dataset.state = s; if (s !== 'listening') level(0); $$('#chips .chip', v).forEach((c) => c.classList.toggle('on', c.dataset.k === s)); if (said !== undefined) $('#said', v).textContent = said; };
  const speak = (text) => { if (!('speechSynthesis' in window)) return set('idle'); const u = new SpeechSynthesisUtterance(text.replace(/[*_`#>]/g, '').slice(0, 1500)); u.lang = 'ru-RU'; u.onend = () => set('idle'); u.onerror = () => set('idle'); set('speaking'); speechSynthesis.speak(u); };
  const turn = async (text) => { set('thinking', '«' + text + '»'); ctl = new AbortController(); let ans = '';
    try { await streamTurn({ cid: 'voice-' + (LS.get('nox.vcid') || LS.set('nox.vcid', uid()) || LS.get('nox.vcid')), message: text, mode: 'fast', signal: ctl.signal, onDelta: (t) => { ans += t; } }); $('#said', v).textContent = ans.slice(0, 300); speak(ans); }
    catch (e) { set('error', e.name === 'AbortError' ? 'Остановлено' : 'Нет ответа от ядра: ' + e.message); setTimeout(() => st === 'error' && set('idle'), 3000); } };
  ACTS['v-type'] = () => sheet(`<h3>Сказать текстом</h3><input class="in" id="vt" autofocus aria-label="Сообщение"><div class="row2" style="margin-top:12px"><button class="btn p" data-act="v-send">Отправить</button></div>`);
  ACTS['v-send'] = () => { const t = $('#vt').value.trim(); closeSheet(); if (t) turn(t); };
  ACTS['v-mute'] = () => { speechSynthesis?.cancel(); ctl?.abort(); set('idle'); };
  const stopRec = () => { try { rec?.stop(); } catch { /* */ } stream?.getTracks().forEach((t) => t.stop()); unmeter(); };
  const mic = $('#vmic', v);
  mic.addEventListener('click', async () => {
    if (st === 'listening') { stopRec(); return; }
    if (cfg.webSpeech && (window.SpeechRecognition || window.webkitSpeechRecognition)) { /* Web Speech: только по явному включению (аудио уходит в Google) */
      const R = window.SpeechRecognition || window.webkitSpeechRecognition; const r = new R(); r.lang = 'ru-RU'; r.onresult = (e) => turn(e.results[0][0].transcript); r.onerror = () => set('error', 'Не расслышал'); r.onend = () => st === 'listening' && set('idle'); set('listening', 'Говорите…'); r.start(); return; }
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch { return set('error', 'Нет доступа к микрофону'); }
    const chunks = []; rec = new MediaRecorder(stream); rec.ondataavailable = (e) => chunks.push(e.data);
    rec.onstop = async () => { set('thinking', 'Распознаю локально (Whisper)…'); try { const T = await lib('transformers'); const asr = await T.pipeline('automatic-speech-recognition', 'Xenova/whisper-tiny', { device: 'wasm' }); const ab = await new Blob(chunks).arrayBuffer(); const ctx = new AudioContext({ sampleRate: 16000 }); const au = await ctx.decodeAudioData(ab); const out = await asr(au.getChannelData(0), { language: 'russian', task: 'transcribe' }); const text = (out.text || '').trim(); if (text) turn(text); else set('idle', 'Ничего не расслышал'); } catch (e) { set('error', 'Распознавание недоступно: ' + e.message); } };
    rec.start(); meter(stream); set('listening', 'Говорите, нажмите ещё раз, чтобы закончить'); setTimeout(() => st === 'listening' && stopRec(), 20000); });
  if (sessionStorage.getItem('nox.autolisten')) { sessionStorage.removeItem('nox.autolisten'); }
  return () => { try { speechSynthesis?.cancel(); } catch { /* */ } stopRec(); ctl?.abort(); };
} });
