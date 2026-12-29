/* Разделы T1–T8 (22 шт.): одна честная страница на раздел, конфиг SECTIONS ниже.
   Правило: данные только из эндпоинтов MAP.md; нет бэкенда/данных → HOLD с причиной, ничего не имитируется.
   Локальные функции (заметки, избранное, редактор, голос-устройства, эффекты, кинотеатр) работают без сервера и помечены как «локально». */
import { ws as workspace } from '../kits/ws.js';
import { call } from '../api.js';
import { TEMPLATES, ROUTES } from '../routes.js';
import { CUES } from '../scene.js';
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { ambilight } from '../lib/ambilight.js';
import { REDUCE, db } from '../lib/db.js';
import { icon } from '../icons.js';
import { studioSkin } from '../lib/studio-skin.js';
import '../components/nox-suggest.js';
import * as tb from '../kits/tb.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS = { g(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const $ = (el, s) => el.querySelector(s);
const OLD = (f) => `<span class="dim">старая страница: <a href="${f}" target="_blank" rel="noopener">${f}</a> (прямая ссылка остаётся)</span>`;
const S2 = 'панель S2 выключена (старые /api/* → 503 по MAP.md); бэкенда на S1 нет';

/* ---- карточка источника: nox-state + краткое содержимое только при LIVE ---- */
function kv(d) {
  if (d == null) return '';
  const o = d.data && typeof d.data === 'object' ? d.data : d;
  if (Array.isArray(o)) return `<p class="text-secondary">записей: ${o.length}</p>` + (o.length ? `<div class="list-group list-group-flush">${o.slice(0, 8).map((x) => `<div class="list-group-item mono small">${esc(typeof x === 'object' ? JSON.stringify(x).slice(0, 140) : x)}</div>`).join('')}</div>` : '');
  const rows = Object.entries(o).filter(([k]) => k !== 'status').slice(0, 14);
  return rows.length ? tb.dgrid(rows.map(([k, v]) => [k, `<span class="mono">${esc(typeof v === 'object' ? JSON.stringify(v).slice(0, 160) : v)}</span>`])) : '';
}
const holdBox = (st, reason) => tb.empty(st, reason);
function sourceCard(id, title, ep, { method = 'GET', body, note = '' } = {}) {
  return tb.card(title, `${method} ${ep}`, `${note ? `<p class="text-secondary">${note}</p>` : ''}<div class="body"></div>`, { actions: '<nox-state compact></nox-state>', at: { 'data-ep': id, 'data-url': ep, 'data-method': method, 'data-body': body ? JSON.stringify(body) : null } });
}
async function fillSources(el, signal) {
  await Promise.all([...el.querySelectorAll('[data-ep]')].map(async (c) => {
    const body = c.dataset.body ? JSON.parse(c.dataset.body) : undefined;
    const r = await call(c.dataset.url, { method: c.dataset.method, body });
    if (signal.aborted) return;
    if (r.cls.status !== 'LIVE') { (c.parentElement?.className.startsWith('col') ? c.parentElement : c).remove(); return; }
    c.querySelector('nox-state').apply(r.cls);
    const b = c.querySelector('.body');
    b.innerHTML = kv(r.data);
  }));
}
const holdCard = () => ''; // нет источника данных → блок не показывается
const grid = (cards) => tb.grid(cards);
/* music (студии — зона Дизайнера-2): прежняя разметка без изменений */
const holdCardL = () => ''; // нет источника данных → блок не показывается
const gridL = (cards, min = 320) => `<div style="display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(min(${min}px,100%),1fr))">${cards.join('')}</div>`;

/* ---- конфиг разделов ---- */
const SECTIONS = {
  constructor: { cards: () => [holdCard('Конструктор вселенной (studio)', S2, OLD('studio.html')), holdCard('Граф узлов', 'готовая библиотека графа (litegraph / 3d-force-graph) ещё не вендорена; без данных узлов граф не рисуется', '')] },
  atelier_old: { cards: () => [sourceCard('g', 'Генератор графики', '/v7/graphics/status', { note: 'Мастер-промпт, позитив/негатив/общий, ползунок режима. POST /v7/graphics/submit → NOX_IMG; генератор на S2/ПК (нет на S1) — отправка отключена.' }),
    `<section class="panel"><h2 style="font-size:16px">Промпты (3 поля)</h2><wa-textarea label="Позитивный" rows="2" resize="auto"></wa-textarea><wa-textarea label="Негативный" rows="2" resize="auto"></wa-textarea><wa-textarea label="Общий (мастер)" rows="2" resize="auto"></wa-textarea><p style="margin-top:10px"><wa-button disabled>Отправить</wa-button> <nox-state status="HOLD" reason="POST /v7/graphics/submit: генератор на S2/ПК, нет на S1" source="/v7/graphics/submit"></nox-state></p></section>`] },
  board: { cards: () => [sourceCard('q', 'Очередь задач (канбан)', '/v7/state/act_queue', { note: 'Перемещение карточек = POST /v7/act/move (квитанция-заявка, исполняет ACT task_runner). Пока HOLD: drag отключён.' }), sourceCard('c', 'Календарь', '/v7/state/act_calendar')] },
  music: { legacy: true, cards: () => [holdCardL('Студия / плейлисты', S2, OLD('studio.html')), `<section class="panel"><h2 style="font-size:16px">Локальный плеер</h2><p class="dim">Файл читается только в браузере, на сервер не уходит.</p><input type="file" accept="audio/*" id="mf" aria-label="Выбрать аудио"><audio id="ma" controls style="width:100%;margin-top:10px"></audio></section>`], after(el, sig) { const f = $(el, '#mf'); f?.addEventListener('change', () => { const x = f.files[0]; if (x) $(el, '#ma').src = URL.createObjectURL(x); }, { signal: sig }); } },
  dispatcher: { cards: () => [sourceCard('d', 'Службы (DSP)', '/v7/state/dsp_state'), sourceCard('h', 'Апстримы', '/v7/health')] },
  downloads: { cards: () => [holdCard('Загрузки', S2, OLD('downloads.html'))] },
  training: { custom: 'training' },
  memory: { cards: () => [sourceCard('f', 'Факты памяти', '/memory/api', { method: 'POST', body: { op: 'list' }, note: 'Провенанс «откуда я это знаю» требует MEM provenance.install_hook, иначе HOLD.' })] },
  hw: { cards: (ctx) => [sourceCard('h', 'Тело сервера (health)', '/v7/health', { note: 'Телеметрия CPU/GPU/VRAM сервера: отдельного эндпоинта в MAP.md нет → «н/д» (не рисуем выдуманные графики).' }),
    `<section class="panel"><div style="display:flex;gap:10px;align-items:center"><h2 style="font-size:16px">Это устройство (браузер)</h2><nox-state status="LIVE" source="navigator" label="локально"></nox-state></div>${kv({ 'ядра CPU': navigator.hardwareConcurrency ?? 'н/д', 'память, ГБ (≈)': navigator.deviceMemory ?? 'н/д', 'сцена': ctx.scene?.ok ? `${ctx.scene.level} · ${ctx.scene.fps || '—'} к/с` : 'недоступна', 'GPU': gpu() })}</section>`] },
  status: { cards: () => [sourceCard('h', '/v7/health', '/v7/health'), sourceCard('m', 'Настроение', '/v7/state/mood_ui'), sourceCard('p', 'Присутствие', '/presence/state')] },
  me: { cards: () => [sourceCard('a', 'Атлас (self_atlas)', '/v7/state/self_atlas'), sourceCard('p', 'Фаза', '/v7/state/phase'), sourceCard('m', 'Настроение', '/v7/state/mood_ui'), sourceCard('t', 'TRAITS', '/api/traits', { note: 'Папки TRAITS нет → HOLD с точкой подключения NoxTraitsPanel.mount (vendor/v7/traits).' })] },
  system: { cards: () => [sourceCard('e', 'Оценка (eval_top)', '/v7/state/eval_top'), sourceCard('a', 'Атлас', '/v7/state/self_atlas'), sourceCard('h', 'Health', '/v7/health')] },
  projects: { cards: () => [holdCard('Проекты', S2, OLD('projects.html'))] },
  install: { cards: () => [holdCard('Установка / версия / откат', S2 + '. Откат пойдёт через <nox-consent> (категория «ключи/удаление»)', OLD('install.html')), sourceCard('h', 'Версия (health)', '/v7/health')] },
  atelier: { custom: 'atelier' }, effects: { custom: 'effects' }, voice: { custom: 'voice' }, cinema: { custom: 'cinema' }, advisors: { custom: 'advisors' },
  favorites: { custom: 'favorites' }, notes: { custom: 'notes' }, inbox: { custom: 'notes' }, editor: { custom: 'editor' }, events: { custom: 'events' }, journal: { custom: 'events' }
};
function gpu() { try { const g = document.createElement('canvas').getContext('webgl'); const e = g?.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'н/д'; } catch { return 'н/д'; } }

/* ---- локальные страницы ---- */
const CUSTOM = {
  /* Ателье → готовый app-workspace Flowbite 5 (kits/atelier.js): sidebar + canvas + inspector */
  async atelier(el, sig) { const m = await import('../kits/atelier.js'); return m.atelier(el.querySelector('.cb'), sig); },
  effects(el, sig, { scene }) {
    el.querySelector('.cb').innerHTML = `<section class="panel"><h2 style="font-size:16px">Положения камеры (cue)</h2><p class="dim">Раздел = положение солнца и затемнение. Клик — перелёт.</p><div class="tiles" id="cues">${Object.keys(CUES).map((k) => `<button type="button" class="tile" data-cue="${k}" style="--h:var(--w-hue)" aria-pressed="${scene?.cue === k}"><b>${k}</b><small>dim ${CUES[k].dim ?? '—'}</small></button>`).join('')}</div></section>
      <section class="panel" style="margin-top:14px"><h2 style="font-size:16px">Качество</h2><div class="tiles" id="q">${[['auto', 'АВТО'], ['eco', 'ECO'], ['on', 'BALANCED'], ['high', 'MAX']].map(([i, n]) => `<button type="button" class="tile" data-q="${i}" style="--h:var(--w-hue)" aria-pressed="${(localStorage.getItem('nox.quality') || 'auto') === i}"><b>${n}</b></button>`).join('')}</div></section><section class="panel" style="margin-top:14px"><h2 style="font-size:16px">Шейдерные эффекты</h2><p class="dim">Paper Shaders (Apache-2.0) · цвета берутся из текущей темы · считается на вашей видеокарте.</p><div id="shc" class="shc-grid"></div></section>`;
    import('../kits/shaders-cat.js').then((m) => m.mountShaderCatalog(el.querySelector('#shc'), sig)).catch((e) => { el.querySelector('#shc').innerHTML = `<p class="dim">н/д · ${String(e.message || e)}</p>`; });
    el.addEventListener('click', (e) => {
      const c = e.target.closest('[data-cue]'); if (c) { scene?.setCue?.(c.dataset.cue); el.querySelectorAll('[data-cue]').forEach((t) => t.setAttribute('aria-pressed', String(t === c))); }
      const q = e.target.closest('[data-q]'); if (q) { localStorage.setItem('nox.quality', q.dataset.q); document.dispatchEvent(new CustomEvent('nox:quality', { detail: q.dataset.q })); el.querySelectorAll('[data-q]').forEach((t) => t.setAttribute('aria-pressed', String(t === q))); }
    }, { signal: sig });
    const back = ROUTES.find((r) => r.id === 'effects')?.cue; sig.addEventListener('abort', () => scene?.setCue?.(back));
  },
  async voice(el, sig) { const m = await import('../studios/voice-pro.js'); return m.voice(el.querySelector('.cb'), sig); },
  async voice_old(el, sig) {
    const b = el.querySelector('.cb'); let devs = [], err = '';
    const load = async () => { try { devs = await navigator.mediaDevices.enumerateDevices(); err = ''; } catch (e) { err = String(e.message || e); } draw(); };
    const W = await workspace(b, { title: 'Голос', inspTitle: 'Push-to-talk', insp: holdCard('Push-to-talk / барж-ин', 'POST /voice/barge → WOW voice_server :8098 не подключён к этой оболочке; передача звука не включается без согласия и сервера'), sideTitle: 'Права', side: '<p class="ws-note">Имена устройств скрыты браузером, пока нет разрешения микрофона. Разрешение даётся только по нажатию.</p><wa-button id="perm" size="s">Разрешить микрофон</wa-button>' });
    const draw = () => { W.canvas.innerHTML = `<div style="display:flex;gap:10px;align-items:center"><h2>Устройства (локально)</h2><nox-state status="${err ? 'FAIL' : 'LIVE'}" reason="${esc(err)}" source="navigator.mediaDevices"></nox-state></div>
      <div class="tiles" style="margin-top:10px">${devs.map((d) => `<div class="panel"><b>${esc(d.kind)}</b><br><span class="dim">${esc(d.label || 'имя скрыто до разрешения микрофона')}</span></div>`).join('') || '<p class="dim">н/д</p>'}</div>`; };
    $(b, '#perm')?.addEventListener('click', async () => { try { (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((t) => t.stop()); } catch (e) { err = String(e.message); } load(); });
    load();
  },
  async cinema(el, sig, { scene }) {
    const b = el.querySelector('.cb'); scene?.setCue?.('media');
    { const M = await import('../studios/more.js'); if (M.wantStudio('cinema') === 'video') { const c = await M.mountStudio('video', b); sig.addEventListener('abort', () => c?.()); return; } }
    const CW = await workspace(b, { title: 'Кинотеатр', fill: true, sideW: '280px', sideTitle: 'Источник', side: `<p class="ws-note">Media Chrome + Shaka (HLS/DASH/mp4). Источник — URL или локальный файл; на сервер не уходит.</p><div class="ws-list" style="margin-top:8px"><wa-input id="u" class="sr-label" label="Адрес видео (URL)" placeholder="https://…/manifest.m3u8 или .mpd/.mp4"></wa-input><wa-button id="go">Открыть</wa-button><input type="file" id="f" accept="video/*" aria-label="Файл"></div>`,
      canvas: `<div id="ambH"><media-controller style="width:100%;aspect-ratio:16/9;background:#000"><video slot="media" id="v" crossorigin="anonymous" playsinline></video><media-control-bar><media-play-button></media-play-button><media-mute-button></media-mute-button><media-volume-range></media-volume-range><media-seek-backward-button seek-offset="10"></media-seek-backward-button><media-seek-forward-button seek-offset="10"></media-seek-forward-button><media-time-range></media-time-range><media-time-display show-duration></media-time-display><media-playback-rate-button rates="0.5 0.75 1 1.25 1.5 2"></media-playback-rate-button><media-captions-button></media-captions-button><media-pip-button></media-pip-button><media-fullscreen-button></media-fullscreen-button></media-control-bar></media-controller></div><p id="m" class="mono dim"></p>`,
      inspTitle: 'Режимы и субтитры', insp: `<wa-switch id="amb">Ambilight (свет от кадра)</wa-switch><wa-switch id="cm">Кино-режим (сцена гаснет)</wa-switch><div class="sub-box"><label class="dim" for="sub">Субтитры (.vtt / .srt, локально)</label> <input type="file" id="sub" accept=".vtt,.srt,text/vtt" aria-label="Файл субтитров"><div id="subList" class="sub-list" role="list" aria-label="Реплики субтитров"></div></div>` });
    import('../studios/more.js').then((M) => M.studioLink(CW.root, 'video')).catch(() => {});
    const v = $(b, '#v'), msg = (t) => ($(b, '#m').textContent = t); let player = null; const amb = ambilight(v, $(b, '#ambH'));
    $(b, '#amb').addEventListener('change', (e) => { if (e.target.checked && REDUCE()) { e.target.checked = false; return msg('ambilight выключен: включено «уменьшить движение»'); } amb.set(e.target.checked); }, { signal: sig });
    $(b, '#cm').addEventListener('change', (e) => scene?.setDim?.(e.target.checked ? .85 : 0), { signal: sig });
    /* субтитры с переходом к реплике (WEB 55): SRT/VTT → список; клик ставит currentTime на начало реплики; дорожка <track> строится из тех же реплик */
    const hhmm = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`; let cues = [], trk = null;
    const parseSub = (t) => { const out = []; for (const blk of t.replace(/\r/g, '').replace(/^\ufeff/, '').split(/\n\n+/)) { const ls = blk.split('\n'), i = ls.findIndex((l) => /-->/.test(l)); if (i < 0) continue; const m = ls[i].match(/(?:(\d+):)?(\d+):(\d+)[.,](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[.,](\d+)/); if (!m) continue; const sec = (h, mi, s, ms) => (+h || 0) * 3600 + +mi * 60 + +s + +String(ms).padEnd(3, '0').slice(0, 3) / 1000; out.push({ a: sec(m[1], m[2], m[3], m[4]), b: sec(m[5], m[6], m[7], m[8]), t: ls.slice(i + 1).join(' ').replace(/<[^>]+>/g, '').trim() }); } return out; };
    const vtt = (cs) => 'WEBVTT\n\n' + cs.map((c) => { const f = (x) => new Date(x * 1000).toISOString().slice(11, 23); return `${f(c.a)} --> ${f(c.b)}\n${c.t}`; }).join('\n\n');
    const buildTrack = (name) => { trk?.remove(); trk = document.createElement('track'); trk.kind = 'subtitles'; trk.label = name; trk.srclang = 'ru'; trk.default = true; trk.src = URL.createObjectURL(new Blob([vtt(cues)], { type: 'text/vtt' })); v.append(trk); trk.track.mode = 'showing'; };
    const subs = { get cues() { return cues; }, set(cs, name) { cues = cs; drawSub(); if (cs.length) buildTrack(name || 'субтитры'); else { trk?.remove(); trk = null; } }, parse: parseSub };
    const drawSub = () => { $(b, '#subList').innerHTML = cues.map((c, i) => `<button type="button" class="sub-c" data-i="${i}"><span class="mono">${hhmm(c.a)}</span> ${esc(c.t)}</button>`).join(''); };
    $(b, '#sub').addEventListener('change', async (e) => { const f = e.target.files[0]; if (!f) return; cues = parseSub(await f.text()); if (!cues.length) { msg('субтитры не распознаны (нужны строки «00:00:01,000 --> 00:00:03,000»)'); drawSub(); return; } drawSub(); msg('реплик: ' + cues.length); buildTrack(f.name); }, { signal: sig });
    $(b, '#subList').addEventListener('click', (e) => { const c = e.target.closest('.sub-c'); if (!c) return; const q = cues[+c.dataset.i]; v.currentTime = q.a; v.play?.().catch?.(() => {}); }, { signal: sig });
    v.addEventListener('timeupdate', () => { const t = v.currentTime, i = cues.findIndex((c) => t >= c.a && t < c.b); $(b, '#subList').querySelectorAll('.sub-c').forEach((x, k) => x.classList.toggle('on', k === i)); }, { signal: sig });
    const load = async () => { await Promise.all([loadScript('./vendor/media-chrome/media-chrome.iife.js'), loadScript('./vendor/shaka/shaka-player.compiled.js')]); };
    /* «продолжить просмотр» (3.3.7): позиция в Dexie.watch; ключ = URL или имя+размер локального файла */
    let wkey = null, wtitle = '', wurl = '', lastSave = 0;
    const saveW = (force) => { if (!wkey || !v.duration || !isFinite(v.duration)) return; const n = Date.now(); if (!force && n - lastSave < 5000) return; lastSave = n; db.watch.put({ key: wkey, title: wtitle, url: wurl, pos: v.currentTime, dur: v.duration, ts: n }).catch(() => {}); };
    const resume = async () => { if (!wkey) return; const w = await db.watch.get(wkey); if (w && w.pos > 5 && (!v.duration || w.pos < v.duration - 5)) { v.currentTime = w.pos; msg('продолжено с ' + Math.floor(w.pos / 60) + ':' + String(Math.floor(w.pos % 60)).padStart(2, '0')); } };
    v.addEventListener('timeupdate', () => saveW(false), { signal: sig }); v.addEventListener('pause', () => saveW(true), { signal: sig }); v.addEventListener('loadedmetadata', resume, { signal: sig });
    const play = async (url, key, title) => { wkey = key || url; wtitle = title || url.slice(0, 80); wurl = /^https?:/i.test(url) ? url : ''; try { await load(); if (/\.(m3u8|mpd)(\?|$)/i.test(url) && window.shaka?.Player.isBrowserSupported()) { player ||= new shaka.Player(); await player.attach(v); await player.load(url); } else v.src = url; msg('источник: ' + url.slice(0, 80)); } catch (e) { msg('FAIL: ' + (e.message || e.code || e)); } };
    load().catch((e) => msg('не загрузились плеер-модули: ' + e.message));
    { const o = sessionStorage.getItem('nox.cinema.open'); if (o) { sessionStorage.removeItem('nox.cinema.open'); $(b, '#u').value = o; play(o); } }
    $(b, '#go').addEventListener('click', () => { const u = $(b, '#u').value.trim(); if (u) play(u); }, { signal: sig });
    $(b, '#f').addEventListener('change', (e) => { const x = e.target.files[0]; if (x) play(URL.createObjectURL(x), 'file:' + x.name + ':' + x.size, x.name); }, { signal: sig });
    import('../studios/cinema-pro.js').then((m) => m.cinemaPro({ b, v, sig, msg, scene, key: () => wkey, play, subs, saveW, amb, openFile: (k) => $(b, '#f').click(), esc })).catch((e) => msg('PRO-панель не загрузилась: ' + e.message));
    sig.addEventListener('abort', () => { saveW(true); amb.destroy(); scene?.setDim?.(0); player?.destroy(); const back = ROUTES.find((r) => r.id === 'cinema')?.cue; scene?.setCue?.(back); });
  },
  async advisors(el) {
    const b = el.querySelector('.cb'); b.innerHTML = '<p class="dim">загрузка…</p>';
    const r = await call('./data/advisors_free.json');
    const list = r.data?.providers;
    /* ref18: HUD в центре (ядро и орбы советников), волны слева, карточки ниже */
    b.innerHTML = list ? `<div class="adv18"><aside class="panel adv-w" aria-label="Волны"><h2>Волны</h2>${list.map((p) => `<div><b>Волна ${p.prio}</b><small>${esc(p.role)} · ${p.rpm} rpm</small></div>`).join('')}</aside>
      <div class="adv-hud" role="img" aria-label="Пул советников: ${list.length}"><i class="adv-core">NOX<small>${list.length} в каталоге</small></i>${list.map((p, i) => { const a = i / list.length * 2 * Math.PI - Math.PI / 2; return `<i class="adv-orb" style="left:${(50 + 40 * Math.cos(a)).toFixed(1)}%;top:${(50 + 40 * Math.sin(a)).toFixed(1)}%">${p.prio}</i>`; }).join('')}</div>
      <section class="panel adv-l"><h2>Пул советников (статический файл WORLD)</h2><nox-state status="HOLD" reason="это конфигурация, а не живой статус: ключи проверяются на сервере (api_key_env), доступность не измерялась" source="data/advisors_free.json"></nox-state>
      <p class="dim">Живой монитор ходов — в чате (виджет «Советники»). Здесь только каталог: ключи в файле не хранятся, только имена переменных окружения.</p>
      <div class="tiles">${list.map((p) => `<div class="panel"><b>Советник ${p.prio}</b> <small class="dim">волна ${p.prio}</small><br><span class="dim">модель: только владельцу (Система → Модели)</span><br><span class="dim">роль: ${esc(p.role)} · ${p.rpm} rpm · ${p.daily}/сут</span><br><span class="dim">обучается на данных: ${p.trains_on_data ? 'ДА (только публичное)' : 'нет'}</span></div>`).join('')}</div></section></div>` : holdCard('Советники', r.cls.reason);
  },
  async favorites(el, sig) { const b = el.querySelector('.cb'); await tb.ready(b); (await import('../c1/favorites.js')).mount(b, sig, tb); },
  /* Заметки и Входящее — одна страница с вкладками (маршрут inbox открывает вкладку «Входящее») */
  async notes(el, sig, ctx) { const b = el.querySelector('.cb'); await tb.ready(b); (await import('../c1/notes.js')).mount(b, sig, tb, ctx.route.title, { tab: ctx.route.id === 'inbox' ? 'inbox' : 'notes' }); },
  async editor(el, sig) {
    const b = el.querySelector('.cb'); await tb.ready(b); b.innerHTML = tb.reskin(`<div style="display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr))"><section class="panel"><h2 style="font-size:16px">Markdown (локально)</h2><wa-textarea id="src" rows="16" resize="auto" label="Текст"></wa-textarea><p class="dim">Автосохранение в браузере (nox.editor). Tiptap/CodeMirror — следующий заход.</p></section><section class="panel"><h2 style="font-size:16px">Просмотр</h2><div id="pv" class="md"></div></section></div>`);
    const t = $(b, '#src'), pv = $(b, '#pv'), upd = () => { LS.s('nox.editor', t.value); pv.innerHTML = DOMPurify.sanitize(marked.parse(t.value || '')); };
    t.value = LS.g('nox.editor', ''); upd(); t.addEventListener('input', upd, { signal: sig });
  },
  async training(el, sig, ctx) { const m = await import('./training.js'); return m.mount(el, sig, ctx); },
  async events(el, sig, ctx) {
    if (ctx.route.id === 'events') return (await import('../tz/feed.js')).mount(el.querySelector('.cb'), sig, tb);
    const b = el.querySelector('.cb'), j = LS.g('nox.journal', []).slice(-50).reverse(); await tb.ready(b);
    /* ref15: гистограмма активности за 14 суток и фильтр типов — только из реальных записей */
    const at = (x) => +new Date(x?.ts || x?.at || x?.t || 0) || 0, kind = (x) => String(x?.type || x?.kind || x?.category || x?.action || x?.a || 'запись').slice(0, 24);
    const d0 = new Date().setHours(0, 0, 0, 0), days = Array(14).fill(0); for (const x of j) { const t = at(x); if (!t) continue; const k = t >= d0 ? 13 : 13 - Math.ceil((d0 - t) / 864e5); if (k >= 0) days[k]++; }
    const max = Math.max(...days), types = [...new Set(j.map(kind))];
    const hist = `<section class="panel j15" aria-label="Активность за 14 суток"><h2>Активность · 14 суток</h2><div class="j15-b">${days.map((n, i) => `<i style="--h:${max ? n / max * 100 : 0}%" title="${n}"><span>${new Date(d0 - (13 - i) * 864e5).getDate()}</span></i>`).join('')}</div>${max ? '' : '<p class="dim">Нет данных</p>'}${types.length ? `<div class="seg">${['все', ...types].map((t, i) => `<button type="button" class="c1-chip" data-jt="${i ? esc(t) : ''}" aria-pressed="${!i}">${esc(t)}</button>`).join('')}</div>` : ''}</section>`;
    b.innerHTML = tb.header(ctx.route.title, 'T7 · журнал') + `<div class="page-body mt-0"><div class="container-xl">${hist}${tb.grid([tb.card('Журнал действий (локально)', 'nox.journal · последние 50', j.length ? tb.table(['Запись'], j.map((x) => [`<span class="mono small">${esc(JSON.stringify(x).slice(0, 220))}</span>`])) : tb.empty('Пусто', 'действий с согласием ещё не было'), { actions: `<nox-state status="${j.length ? 'LIVE' : 'NA'}" source="localStorage nox.journal" compact></nox-state>` }), sourceCard('n', 'Уведомления сервера', '/v7/state/notify')], 'col-lg-6')}</div></div>`; fillSources(b, sig);
    b.querySelector('.j15 .seg')?.addEventListener('click', (e) => { const c = e.target.closest('[data-jt]'); if (!c) return; for (const x of c.parentNode.children) x.setAttribute('aria-pressed', x === c); b.querySelectorAll('tbody tr').forEach((tr, i) => { if (j[i]) tr.hidden = !!c.dataset.jt && kind(j[i]) !== c.dataset.jt; }); }, { signal: sig });
  }
};
function toastUndo(fn) { import('../kits/toast.js').then((m) => m.toastUndo('Удалено', fn)); }
const scripts = {};
function loadScript(src) { return scripts[src] ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('не загрузился ' + src)); document.head.append(s); }); }

export async function mount(el, ctx) {
  /* D-B P0: Память 2.0 и Проекты — отдельные модули (добавлено) */
  if (['skills', 'research', 'legal'].includes(ctx.route.id)) return (await import(`../p1b/${ctx.route.id}.js`)).mount(el, ctx);   // D-B P1
  if (ctx.route.id === 'memory' || ctx.route.id === 'projects') return (await import(ctx.route.id === 'memory' ? './memory.js' : './projects.js')).mount(el, ctx);
  const { route } = ctx, cfg = SECTIONS[route.id] || { cards: () => [holdCard(route.title, 'нет конфигурации раздела')] };
  const ac = new AbortController(), sig = ac.signal; 
  /* готовые наборы (ТЗ §25.0): системный дашборд = Tabler (kits/dash.js), Ателье = Flowbite (kits/atelier.js) */
  if (['hw', 'status', 'dispatcher', 'system'].includes(route.id)) { el.innerHTML = '<div class="page"><div></div></div>'; import('../kits/dash.js').then((m) => m.mount(el.querySelector('.page > div'), route, sig)).catch((e) => { el.querySelector('.page > div').textContent = 'HOLD: набор не загрузился — ' + e.message; }); return () => ac.abort(); }
  const cards = !!cfg.cards && !cfg.legacy, own = cards || ['favorites', 'events', 'notes', 'cinema', 'voice', 'training'].includes(cfg.custom);
  el.innerHTML = own ? '<div class="page"><div class="cb"></div></div>' : `<div class="page"><div class="page-h"><h1>${esc(route.title)}</h1><span class="chip dim mono">${route.tpl} · ${esc(TEMPLATES[route.tpl] || '')}</span></div><div class="cb"></div></div>`;
  if (cards) { const cb = el.querySelector('.cb'); await tb.ready(cb); cb.innerHTML = tb.header(route.title, `${route.tpl} · ${TEMPLATES[route.tpl] || ''}`) + `<div class="page-body mt-0"><div class="container-xl">${route.id === 'me' ? '<div id="acc" class="mb-3"></div>' : ''}${grid(cfg.cards(ctx))}</div></div>`; if (route.id === 'me') import('../kits/account.js').then((m) => { cb.querySelector('#acc').innerHTML = tb.grid(m.hub(), 'col-lg-6'); m.bindHub(cb); }); }
  if (cards) el.querySelectorAll('.cb [class^="col"]:empty').forEach((n) => n.remove());
  const noData = () => { const cb = el.querySelector('.cb'); if (cards && !sig.aborted && !cb.querySelector('.card,.panel,#acc')) cb.insertAdjacentHTML('beforeend', '<p class="dim">Для этого раздела пока нет источника данных.</p>'); };
  if (cfg.custom) { const r = CUSTOM[cfg.custom](el, sig, ctx); r?.catch?.(() => {}); } else { fillSources(el, sig).then(noData); cfg.after?.(el, sig); }
  /* Дизайнер-2: Пульт-герой (E-08) над карточками источников */
  if (['hw', 'status', 'dispatcher', 'system'].includes(route.id)) { import('../worlds.js').then((w) => w.ensureD2Css()); import('../ds2/pult.js').then((m) => m.mountPult(el.querySelector('.cb'), route.id, sig)).catch(() => {}); }
  if (['hw', 'status', 'dispatcher', 'system'].includes(route.id)) import('../ds2/livefields.js').then((m) => m.mountLiveFields(el.querySelector('.page'), route.id, sig)).catch(() => {});
  return () => ac.abort();
}
