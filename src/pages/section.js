/* Разделы T1–T8 (22 шт.): одна честная страница на раздел, конфиг SECTIONS ниже.
   Правило: данные только из эндпоинтов MAP.md; нет бэкенда/данных → HOLD с причиной, ничего не имитируется.
   Локальные функции (заметки, избранное, редактор, голос-устройства, эффекты, кинотеатр) работают без сервера и помечены как «локально». */
import { call } from '../api.js';
import { TEMPLATES, ROUTES } from '../routes.js';
import { CUES } from '../scene.js';
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { ambilight } from '../lib/ambilight.js';
import { REDUCE, db } from '../lib/db.js';
import * as notes from '../lib/notes-store.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS = { g(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const $ = (el, s) => el.querySelector(s);
const OLD = (f) => `<span class="dim">старая страница: <a href="${f}" target="_blank" rel="noopener">${f}</a> (прямая ссылка остаётся)</span>`;
const S2 = 'панель S2 выключена (старые /api/* → 503 по MAP.md); бэкенда на S1 нет';

/* ---- карточка источника: nox-state + краткое содержимое только при LIVE ---- */
function kv(d) {
  if (d == null) return '';
  const o = d.data && typeof d.data === 'object' ? d.data : d;
  if (Array.isArray(o)) return `<p class="dim">записей: ${o.length}</p>` + (o.length ? `<ul class="mono" style="margin:6px 0 0;padding-left:18px">${o.slice(0, 8).map((x) => `<li>${esc(typeof x === 'object' ? JSON.stringify(x).slice(0, 140) : x)}</li>`).join('')}</ul>` : '');
  const rows = Object.entries(o).filter(([k]) => k !== 'status').slice(0, 14);
  return rows.length ? `<dl style="display:grid;grid-template-columns:max-content 1fr;gap:3px 14px;margin:8px 0 0">${rows.map(([k, v]) => `<dt class="dim mono">${esc(k)}</dt><dd class="mono" style="margin:0;overflow-wrap:anywhere">${esc(typeof v === 'object' ? JSON.stringify(v).slice(0, 160) : v)}</dd>`).join('')}</dl>` : '';
}
function sourceCard(id, title, ep, { method = 'GET', body, note = '' } = {}) {
  return `<section class="panel" data-ep="${id}" data-url="${esc(ep)}" data-method="${method}" ${body ? `data-body='${esc(JSON.stringify(body))}'` : ''}>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">${esc(title)}</h2><nox-state compact></nox-state><span class="mono dim">${esc(method)} ${esc(ep)}</span></div>
    ${note ? `<p class="dim" style="margin:6px 0 0">${note}</p>` : ''}<div class="body"></div></section>`;
}
async function fillSources(el, signal) {
  await Promise.all([...el.querySelectorAll('[data-ep]')].map(async (c) => {
    const body = c.dataset.body ? JSON.parse(c.dataset.body) : undefined;
    const r = await call(c.dataset.url, { method: c.dataset.method, body });
    if (signal.aborted) return;
    c.querySelector('nox-state').apply(r.cls);
    const b = c.querySelector('.body');
    b.innerHTML = r.cls.status === 'LIVE' ? kv(r.data) : `<p class="hold-note" style="margin:8px 0 0">${esc(r.cls.status)}: ${esc(r.cls.reason)}</p>`;
  }));
}
const holdCard = (title, reason, extra = '') => `<section class="panel"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">${esc(title)}</h2><nox-state status="HOLD" reason="${esc(reason)}" source="MAP.md"></nox-state></div><p class="hold-note" style="margin:8px 0 0">${esc(reason)}</p>${extra ? `<p style="margin:8px 0 0">${extra}</p>` : ''}</section>`;
const grid = (cards, min = 320) => `<div style="display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(min(${min}px,100%),1fr))">${cards.join('')}</div>`;

/* ---- конфиг разделов ---- */
const SECTIONS = {
  constructor: { cards: () => [holdCard('Конструктор вселенной (studio)', S2, OLD('studio.html')), holdCard('Граф узлов', 'готовая библиотека графа (litegraph / 3d-force-graph) ещё не вендорена; без данных узлов граф не рисуется', '')] },
  atelier: { cards: () => [sourceCard('g', 'Генератор графики', '/v7/graphics/status', { note: 'Мастер-промпт, позитив/негатив/общий, ползунок режима. POST /v7/graphics/submit → NOX_IMG; генератор на S2/ПК (нет на S1) — отправка отключена.' }),
    `<section class="panel"><h2 style="font-size:16px">Промпты (3 поля)</h2><wa-textarea label="Позитивный" rows="2" resize="auto"></wa-textarea><wa-textarea label="Негативный" rows="2" resize="auto"></wa-textarea><wa-textarea label="Общий (мастер)" rows="2" resize="auto"></wa-textarea><p style="margin-top:10px"><wa-button disabled>Отправить</wa-button> <nox-state status="HOLD" reason="POST /v7/graphics/submit: генератор на S2/ПК, нет на S1" source="/v7/graphics/submit"></nox-state></p></section>`] },
  board: { cards: () => [sourceCard('q', 'Очередь задач (канбан)', '/v7/state/act_queue', { note: 'Перемещение карточек = POST /v7/act/move (квитанция-заявка, исполняет ACT task_runner). Пока HOLD: drag отключён.' }), sourceCard('c', 'Календарь', '/v7/state/act_calendar')] },
  music: { cards: () => [holdCard('Студия / плейлисты', S2, OLD('studio.html')), `<section class="panel"><h2 style="font-size:16px">Локальный плеер</h2><p class="dim">Файл читается только в браузере, на сервер не уходит.</p><input type="file" accept="audio/*" id="mf" aria-label="Выбрать аудио"><audio id="ma" controls style="width:100%;margin-top:10px"></audio></section>`], after(el, sig) { const f = $(el, '#mf'); f?.addEventListener('change', () => { const x = f.files[0]; if (x) $(el, '#ma').src = URL.createObjectURL(x); }, { signal: sig }); } },
  dispatcher: { cards: () => [sourceCard('d', 'Службы (DSP)', '/v7/state/dsp_state'), sourceCard('h', 'Апстримы', '/v7/health')] },
  downloads: { cards: () => [holdCard('Загрузки', S2, OLD('downloads.html'))] },
  training: { cards: () => [sourceCard('m', 'Итоги ночи (morning_report)', '/api/nox/morning', { note: 'Обучение на паузе — честно: данные покажутся, только если SLP sleep_cycle их отдаёт.' })] },
  memory: { cards: () => [sourceCard('f', 'Факты памяти', '/memory/api', { method: 'POST', body: { op: 'list' }, note: 'Провенанс «откуда я это знаю» требует MEM provenance.install_hook, иначе HOLD.' })] },
  hw: { cards: (ctx) => [sourceCard('h', 'Тело сервера (health)', '/v7/health', { note: 'Телеметрия CPU/GPU/VRAM сервера: отдельного эндпоинта в MAP.md нет → «н/д» (не рисуем выдуманные графики).' }),
    `<section class="panel"><div style="display:flex;gap:10px;align-items:center"><h2 style="font-size:16px">Это устройство (браузер)</h2><nox-state status="LIVE" source="navigator" label="локально"></nox-state></div>${kv({ 'ядра CPU': navigator.hardwareConcurrency ?? 'н/д', 'память, ГБ (≈)': navigator.deviceMemory ?? 'н/д', 'сцена': ctx.scene?.ok ? `${ctx.scene.level} · ${ctx.scene.fps || '—'} к/с` : 'недоступна', 'GPU': gpu() })}</section>`] },
  status: { cards: () => [sourceCard('h', '/v7/health', '/v7/health'), sourceCard('m', 'Настроение', '/v7/state/mood_ui'), sourceCard('p', 'Присутствие', '/presence/state')] },
  me: { cards: () => [sourceCard('a', 'Атлас (self_atlas)', '/v7/state/self_atlas'), sourceCard('p', 'Фаза', '/v7/state/phase'), sourceCard('m', 'Настроение', '/v7/state/mood_ui'), sourceCard('t', 'TRAITS', '/api/traits', { note: 'Папки TRAITS нет → HOLD с точкой подключения NoxTraitsPanel.mount (vendor/v7/traits).' })] },
  system: { cards: () => [sourceCard('e', 'Оценка (eval_top)', '/v7/state/eval_top'), sourceCard('a', 'Атлас', '/v7/state/self_atlas'), sourceCard('h', 'Health', '/v7/health')] },
  projects: { cards: () => [holdCard('Проекты', S2, OLD('projects.html'))] },
  install: { cards: () => [holdCard('Установка / версия / откат', S2 + '. Откат пойдёт через <nox-consent> (категория «ключи/удаление»)', OLD('install.html')), sourceCard('h', 'Версия (health)', '/v7/health')] },
  effects: { custom: 'effects' }, voice: { custom: 'voice' }, cinema: { custom: 'cinema' }, advisors: { custom: 'advisors' },
  favorites: { custom: 'favorites' }, notes: { custom: 'notes' }, editor: { custom: 'editor' }, events: { custom: 'events' }, journal: { custom: 'events' }
};
function gpu() { try { const g = document.createElement('canvas').getContext('webgl'); const e = g?.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'н/д'; } catch { return 'н/д'; } }

/* ---- локальные страницы ---- */
const CUSTOM = {
  effects(el, sig, { scene }) {
    el.querySelector('.cb').innerHTML = `<section class="panel"><h2 style="font-size:16px">Положения камеры (cue)</h2><p class="dim">Раздел = положение солнца и затемнение. Клик — перелёт.</p><div class="tiles" id="cues">${Object.keys(CUES).map((k) => `<button type="button" class="tile" data-cue="${k}" style="--h:var(--w-hue)" aria-pressed="${scene?.cue === k}"><b>${k}</b><small>dim ${CUES[k].dim ?? '—'}</small></button>`).join('')}</div></section>
      <section class="panel" style="margin-top:14px"><h2 style="font-size:16px">Качество</h2><div class="tiles" id="q">${[['auto', 'АВТО'], ['eco', 'ECO'], ['on', 'BALANCED'], ['high', 'MAX']].map(([i, n]) => `<button type="button" class="tile" data-q="${i}" style="--h:var(--w-hue)" aria-pressed="${(localStorage.getItem('nox.quality') || 'auto') === i}"><b>${n}</b></button>`).join('')}</div><p class="mono dim" style="margin-top:10px">Каталог шейдерных эффектов (Paper Shaders) — следующий заход; сейчас только токены миров.</p></section>`;
    el.addEventListener('click', (e) => {
      const c = e.target.closest('[data-cue]'); if (c) { scene?.setCue?.(c.dataset.cue); el.querySelectorAll('[data-cue]').forEach((t) => t.setAttribute('aria-pressed', String(t === c))); }
      const q = e.target.closest('[data-q]'); if (q) { localStorage.setItem('nox.quality', q.dataset.q); document.dispatchEvent(new CustomEvent('nox:quality', { detail: q.dataset.q })); el.querySelectorAll('[data-q]').forEach((t) => t.setAttribute('aria-pressed', String(t === q))); }
    }, { signal: sig });
    const back = ROUTES.find((r) => r.id === 'effects')?.cue; sig.addEventListener('abort', () => scene?.setCue?.(back));
  },
  async voice(el, sig) {
    const b = el.querySelector('.cb'); let devs = [], err = '';
    const load = async () => { try { devs = await navigator.mediaDevices.enumerateDevices(); err = ''; } catch (e) { err = String(e.message || e); } draw(); };
    const draw = () => { b.innerHTML = `<section class="panel"><div style="display:flex;gap:10px;align-items:center"><h2 style="font-size:16px">Устройства (локально)</h2><nox-state status="${err ? 'FAIL' : 'LIVE'}" reason="${esc(err)}" source="navigator.mediaDevices"></nox-state></div>
      <div class="tiles" style="margin-top:10px">${devs.map((d) => `<div class="panel"><b>${esc(d.kind)}</b><br><span class="dim">${esc(d.label || 'имя скрыто до разрешения микрофона')}</span></div>`).join('') || '<p class="dim">н/д</p>'}</div>
      <p style="margin-top:10px"><wa-button id="perm">Разрешить микрофон (показать имена)</wa-button></p></section>
      ${holdCard('Push-to-talk / барж-ин', 'POST /voice/barge → WOW voice_server :8098 не подключён к этой оболочке; передача звука не включается без согласия и сервера')}`; $(b, '#perm')?.addEventListener('click', async () => { try { (await navigator.mediaDevices.getUserMedia({ audio: true })).getTracks().forEach((t) => t.stop()); } catch (e) { err = String(e.message); } load(); }); };
    load();
  },
  cinema(el, sig, { scene }) {
    const b = el.querySelector('.cb'); scene?.setCue?.('media');
    b.innerHTML = `<section class="panel"><h2 style="font-size:16px">Плеер</h2><p class="dim">Media Chrome + Shaka (HLS/DASH/mp4). Источник — URL или локальный файл; на сервер не уходит.</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px"><wa-input id="u" class="sr-label" label="Адрес видео (URL)" placeholder="https://…/manifest.m3u8 или .mpd/.mp4" style="flex:1;min-width:220px"></wa-input><wa-button id="go">Открыть</wa-button><input type="file" id="f" accept="video/*" aria-label="Файл"></div>
      <div id="ambH"><media-controller style="width:100%;aspect-ratio:16/9;max-height:60vh;background:#000"><video slot="media" id="v" crossorigin="anonymous" playsinline></video><media-control-bar><media-play-button></media-play-button><media-mute-button></media-mute-button><media-volume-range></media-volume-range><media-time-range></media-time-range><media-time-display show-duration></media-time-display><media-pip-button></media-pip-button><media-fullscreen-button></media-fullscreen-button></media-control-bar></media-controller></div>
      <div style="display:flex;gap:16px;flex-wrap:wrap;margin-top:10px"><wa-switch id="amb">Ambilight (свет от кадра)</wa-switch><wa-switch id="cm">Кино-режим (сцена гаснет)</wa-switch></div>
      <div class="sub-box"><label class="dim" for="sub">Субтитры (.vtt / .srt, локально)</label> <input type="file" id="sub" accept=".vtt,.srt,text/vtt" aria-label="Файл субтитров"><div id="subList" class="sub-list" role="list" aria-label="Реплики субтитров"></div></div>
      <p id="m" class="mono dim"></p></section>
      <section class="panel" id="shelf" style="margin-top:14px" aria-label="Продолжить просмотр"></section>
      <section class="panel" id="srvlib" style="margin-top:14px" aria-label="Медиатека сервера"></section>`;
    const v = $(b, '#v'), msg = (t) => ($(b, '#m').textContent = t); let player = null; const amb = ambilight(v, $(b, '#ambH'));
    $(b, '#amb').addEventListener('change', (e) => { if (e.target.checked && REDUCE()) { e.target.checked = false; return msg('ambilight выключен: включено «уменьшить движение»'); } amb.set(e.target.checked); }, { signal: sig });
    $(b, '#cm').addEventListener('change', (e) => scene?.setDim?.(e.target.checked ? .85 : 0), { signal: sig });
    /* субтитры с переходом к реплике (WEB 55): SRT/VTT → список; клик ставит currentTime на начало реплики; дорожка <track> строится из тех же реплик */
    const hhmm = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`; let cues = [], trk = null;
    const parseSub = (t) => { const out = []; for (const blk of t.replace(/\r/g, '').replace(/^\ufeff/, '').split(/\n\n+/)) { const ls = blk.split('\n'), i = ls.findIndex((l) => /-->/.test(l)); if (i < 0) continue; const m = ls[i].match(/(?:(\d+):)?(\d+):(\d+)[.,](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[.,](\d+)/); if (!m) continue; const sec = (h, mi, s, ms) => (+h || 0) * 3600 + +mi * 60 + +s + +String(ms).padEnd(3, '0').slice(0, 3) / 1000; out.push({ a: sec(m[1], m[2], m[3], m[4]), b: sec(m[5], m[6], m[7], m[8]), t: ls.slice(i + 1).join(' ').replace(/<[^>]+>/g, '').trim() }); } return out; };
    const vtt = (cs) => 'WEBVTT\n\n' + cs.map((c) => { const f = (x) => new Date(x * 1000).toISOString().slice(11, 23); return `${f(c.a)} --> ${f(c.b)}\n${c.t}`; }).join('\n\n');
    const drawSub = () => { $(b, '#subList').innerHTML = cues.map((c, i) => `<button type="button" class="sub-c" role="listitem" data-i="${i}"><span class="mono">${hhmm(c.a)}</span> ${esc(c.t)}</button>`).join(''); };
    $(b, '#sub').addEventListener('change', async (e) => { const f = e.target.files[0]; if (!f) return; cues = parseSub(await f.text()); if (!cues.length) { msg('субтитры не распознаны (нужны строки «00:00:01,000 --> 00:00:03,000»)'); drawSub(); return; } drawSub(); msg('реплик: ' + cues.length); trk?.remove(); trk = document.createElement('track'); trk.kind = 'subtitles'; trk.label = f.name; trk.srclang = 'ru'; trk.default = true; trk.src = URL.createObjectURL(new Blob([vtt(cues)], { type: 'text/vtt' })); v.append(trk); }, { signal: sig });
    $(b, '#subList').addEventListener('click', (e) => { const c = e.target.closest('.sub-c'); if (!c) return; const q = cues[+c.dataset.i]; v.currentTime = q.a; v.play?.().catch?.(() => {}); }, { signal: sig });
    v.addEventListener('timeupdate', () => { const t = v.currentTime, i = cues.findIndex((c) => t >= c.a && t < c.b); $(b, '#subList').querySelectorAll('.sub-c').forEach((x, k) => x.classList.toggle('on', k === i)); }, { signal: sig });
    const load = async () => { await Promise.all([loadScript('./vendor/media-chrome/media-chrome.iife.js'), loadScript('./vendor/shaka/shaka-player.compiled.js')]); };
    /* «продолжить просмотр» (3.3.7): позиция в Dexie.watch; ключ = URL или имя+размер локального файла */
    let wkey = null, wtitle = '', wurl = '', lastSave = 0;
    const saveW = (force) => { if (!wkey || !v.duration || !isFinite(v.duration)) return; const n = Date.now(); if (!force && n - lastSave < 5000) return; lastSave = n; db.watch.put({ key: wkey, title: wtitle, url: wurl, pos: v.currentTime, dur: v.duration, ts: n }).catch(() => {}); };
    const resume = async () => { if (!wkey) return; const w = await db.watch.get(wkey); if (w && w.pos > 5 && (!v.duration || w.pos < v.duration - 5)) { v.currentTime = w.pos; msg('продолжено с ' + Math.floor(w.pos / 60) + ':' + String(Math.floor(w.pos % 60)).padStart(2, '0')); } };
    v.addEventListener('timeupdate', () => saveW(false), { signal: sig }); v.addEventListener('pause', () => saveW(true), { signal: sig }); v.addEventListener('loadedmetadata', resume, { signal: sig });
    const play = async (url, key, title) => { wkey = key || url; wtitle = title || url.slice(0, 80); wurl = /^https?:/i.test(url) ? url : ''; try { await load(); if (/\.(m3u8|mpd)(\?|$)/i.test(url) && window.shaka?.Player.isBrowserSupported()) { player ||= new shaka.Player(); await player.attach(v); await player.load(url); } else v.src = url; msg('источник: ' + url.slice(0, 80)); } catch (e) { msg('FAIL: ' + (e.message || e.code || e)); } };
    /* «Продолжить просмотр» (I48/F22): реальная история из Dexie.watch; сервер-медиатека — /v7/media/catalog (эндпоинта пока нет → честный HOLD) */
    const fmt = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
    const drawShelf = async () => {
      const W = (await db.watch.orderBy('ts').reverse().limit(8).toArray().catch(() => [])), box = $(b, '#shelf');
      box.innerHTML = `<h2 style="font-size:16px">Продолжить просмотр</h2>` + (W.length ? `<ul style="list-style:none;padding:0;margin:8px 0 0;display:grid;gap:6px">${W.map((w) => `<li style="display:flex;gap:8px;align-items:center"><button type="button" class="tile" data-w="${esc(w.key)}" style="flex:1;text-align:left"><b>${esc(w.title)}</b><small class="dim">${fmt(w.pos)} из ${fmt(w.dur)}${w.url ? '' : ' · локальный файл: выберите его снова (позиция подхватится)'}</small><progress max="${Math.round(w.dur)}" value="${Math.round(w.pos)}" style="width:100%;height:4px" aria-label="Просмотрено"></progress></button><wa-button size="s" appearance="plain" data-wd="${esc(w.key)}" aria-label="Убрать из списка">убрать</wa-button></li>`).join('')}</ul>` : '<p class="dim" style="margin:6px 0 0">Пусто: позиции появятся после первого просмотра (хранятся только в этом браузере).</p>');
      box._w = W;
    };
    $(b, '#shelf').addEventListener('click', async (e) => { const d = e.target.closest('[data-wd]'); if (d) { await db.watch.delete(d.dataset.wd); drawShelf(); return; } const t = e.target.closest('[data-w]'); if (!t) return; const w = (e.currentTarget._w || []).find((x) => x.key === t.dataset.w); if (w?.url) { $(b, '#u').value = w.url; play(w.url, w.key, w.title); } else $(b, '#f').click(); }, { signal: sig });
    drawShelf(); v.addEventListener('pause', () => setTimeout(drawShelf, 300), { signal: sig });
    (async () => {
      const box = $(b, '#srvlib'); box.innerHTML = '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">Медиатека сервера</h2><nox-state compact id="ls"></nox-state></div><div class="lb"></div>';
      const r = await call('/v7/media/catalog'); if (sig.aborted) return; $(box, '#ls').apply(r.cls); const lb = $(box, '.lb'), items = Array.isArray(r.data?.items) ? r.data.items.filter((x) => x && typeof x.title === 'string' && /^https?:\/\//i.test(x.url || '')) : null;
      if (r.cls.status === 'LIVE' && items) lb.innerHTML = items.length ? `<div class="tiles" style="margin-top:8px">${items.slice(0, 60).map((x, i) => `<button type="button" class="tile" data-i="${i}"><b>${esc(x.title)}</b><small class="dim">${esc(x.kind || '')}</small></button>`).join('')}</div>` : '<p class="dim">Каталог пуст.</p>';
      else lb.innerHTML = `<p class="hold-note" style="margin:8px 0 0">${esc(r.cls.status)}: ${esc(r.cls.reason)}. Нужен серверный эндпоинт <code>GET /v7/media/catalog</code> → <code>{items:[{id,title,url,kind}]}</code> (авторизованный медиасервер). Пока источник видео — URL или локальный файл выше.</p>`;
      lb.addEventListener('click', (e) => { const t = e.target.closest('[data-i]'); const x = items?.[+t?.dataset.i]; if (x) { $(b, '#u').value = x.url; play(x.url, 'srv:' + (x.id || x.url), x.title); } }, { signal: sig });
    })();
    load().catch((e) => msg('не загрузились плеер-модули: ' + e.message));
    { const o = sessionStorage.getItem('nox.cinema.open'); if (o) { sessionStorage.removeItem('nox.cinema.open'); $(b, '#u').value = o; play(o); } }
    $(b, '#go').addEventListener('click', () => { const u = $(b, '#u').value.trim(); if (u) play(u); }, { signal: sig });
    $(b, '#f').addEventListener('change', (e) => { const x = e.target.files[0]; if (x) play(URL.createObjectURL(x), 'file:' + x.name + ':' + x.size, x.name); }, { signal: sig });
    sig.addEventListener('abort', () => { saveW(true); amb.destroy(); scene?.setDim?.(0); player?.destroy(); const back = ROUTES.find((r) => r.id === 'cinema')?.cue; scene?.setCue?.(back); });
  },
  async advisors(el) {
    const b = el.querySelector('.cb'); b.innerHTML = '<p class="dim">загрузка…</p>';
    const r = await call('./data/advisors_free.json');
    const list = r.data?.providers;
    b.innerHTML = list ? `<section class="panel"><div style="display:flex;gap:10px;align-items:center"><h2 style="font-size:16px">Пул советников (статический файл WORLD)</h2><nox-state status="HOLD" reason="это конфигурация, а не живой статус: ключи проверяются на сервере (api_key_env), доступность не измерялась" source="data/advisors_free.json"></nox-state></div>
      <p class="dim">Живой монитор ходов — в чате (виджет «Советники»). Здесь только каталог: ключи в файле не хранятся, только имена переменных окружения.</p>
      <div class="tiles" style="margin-top:10px">${list.map((p) => `<div class="panel"><b>${esc(p.name)}</b> <small class="dim">prio ${p.prio}</small><br><span class="mono">${esc(p.model || '(первая из /models)')}</span><br><span class="dim">роль: ${esc(p.role)} · ${p.rpm} rpm · ${p.daily}/сут</span><br><span class="dim">обучается на данных: ${p.trains_on_data ? 'ДА (только публичное)' : 'нет'}</span></div>`).join('')}</div></section>` : holdCard('Советники', r.cls.reason);
  },
  favorites(el, sig) {
    const b = el.querySelector('.cb'), get = () => LS.g('nox.fav', []);
    const draw = () => { const f = get(); b.innerHTML = `<section class="panel"><p class="dim">Закрепляйте разделы звездой. Хранится локально в браузере (nox.fav). Порядок — стрелками.</p>
      <ul style="list-style:none;padding:0;margin:0;display:grid;gap:8px">${f.map((id, i) => { const r = ROUTES.find((x) => x.id === id); return r ? `<li class="panel" data-flip="${id}" data-id="${id}" style="display:flex;gap:8px;align-items:center"><a href="#/${r.id}" style="flex:1">${esc(r.title)}</a><wa-button size="s" data-up="${i}" aria-label="Выше">↑</wa-button><wa-button size="s" data-dn="${i}" aria-label="Ниже">↓</wa-button><wa-button size="s" data-rm="${id}">убрать</wa-button></li>` : ''; }).join('') || '<li class="dim">пусто</li>'}</ul>
      <h2 style="font-size:16px;margin-top:16px">Добавить</h2><div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">${ROUTES.filter((r) => r.id !== 'home' && r.id !== 'search' && !f.includes(r.id)).map((r) => `<wa-button size="s" appearance="outlined" data-add="${r.id}">★ ${esc(r.label)}</wa-button>`).join('')}</div></section>`; };
    b.addEventListener('click', (e) => { const t = e.target.closest('[data-add],[data-rm],[data-up],[data-dn]'); if (!t) return; const f = get(), d = t.dataset;
      if (d.add) f.push(d.add); if (d.rm) f.splice(f.indexOf(d.rm), 1);
      if (d.up != null && +d.up > 0) [f[+d.up - 1], f[+d.up]] = [f[+d.up], f[+d.up - 1]];
      if (d.dn != null && +d.dn < f.length - 1) [f[+d.dn + 1], f[+d.dn]] = [f[+d.dn], f[+d.dn + 1]];
      LS.s('nox.fav', f); (window.noxFx ? window.noxFx.flip(b, draw) : draw()); }, { signal: sig }); draw();
  },
  notes(el, sig) {
    /* общее хранилище с правой панелью чата (lib/notes-store.js); сервер: /api/notes (HOLD, если эндпоинта нет) */
    const b = el.querySelector('.cb');
    const draw = () => { const n = notes.list(), S = notes.syncState, keep = $(b, '#nt')?.value || ''; b.innerHTML = `<section class="panel"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px">Заметки</h2><nox-state id="ns" status="${S.status === 'LOCAL' ? 'NA' : S.status}" reason="${esc(S.reason || 'локально, сервер не опрошен')}" source="/api/notes" compact></nox-state><a href="#/chat" class="dim">панель заметок рядом с чатом: Alt+N</a></div>
      <p class="dim">Быстрые заметки: хранятся в этом браузере (nox.notes) и синхронизируются с сервером через /api/notes, если он отвечает. Те же заметки — в правой панели чата.</p>
      <wa-textarea id="nt" rows="3" resize="auto" label="Новая заметка" maxlength="4000"></wa-textarea><p><wa-button id="add" variant="brand">Сохранить</wa-button> <wa-button id="syn" appearance="outlined">Синхронизировать</wa-button></p>
      <ul style="list-style:none;padding:0;display:grid;gap:8px">${n.map((x) => `<li class="panel"><div style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(x.t)}</div><small class="dim">${new Date(x.ts).toLocaleString('ru-RU')}</small> <wa-button size="s" data-del="${esc(x.id)}">удалить</wa-button></li>`).join('') || '<li class="dim">заметок нет</li>'}</ul></section>`; if (keep) $(b, '#nt').value = keep; };
    b.addEventListener('click', (e) => { if (e.target.closest('#add')) { const t = $(b, '#nt').value.trim(); if (t) notes.add({ t, src: 'notes' }); }
      if (e.target.closest('#syn')) notes.sync();
      const d = e.target.closest('[data-del]'); if (d) { const r = notes.remove(d.dataset.del); if (r) toastUndo(() => notes.restore(r)); } }, { signal: sig });
    const off = notes.onChange(draw); sig.addEventListener('abort', off); draw(); notes.sync();
  },
  editor(el, sig) {
    const b = el.querySelector('.cb'); b.innerHTML = `<div style="display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr))"><section class="panel"><h2 style="font-size:16px">Markdown (локально)</h2><wa-textarea id="src" rows="16" resize="auto" label="Текст"></wa-textarea><p class="dim">Автосохранение в браузере (nox.editor). Tiptap/CodeMirror — следующий заход.</p></section><section class="panel"><h2 style="font-size:16px">Просмотр</h2><div id="pv" class="md"></div></section></div>`;
    const t = $(b, '#src'), pv = $(b, '#pv'), upd = () => { LS.s('nox.editor', t.value); pv.innerHTML = DOMPurify.sanitize(marked.parse(t.value || '')); };
    t.value = LS.g('nox.editor', ''); upd(); t.addEventListener('input', upd, { signal: sig });
  },
  events(el, sig) {
    const b = el.querySelector('.cb'), j = LS.g('nox.journal', []).slice(-50).reverse();
    b.innerHTML = `<div style="display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr))"><section class="panel"><div style="display:flex;gap:10px;align-items:center"><h2 style="font-size:16px">Журнал действий (локально)</h2><nox-state status="${j.length ? 'LIVE' : 'NA'}" source="localStorage nox.journal" reason="${j.length ? '' : 'действий с согласием ещё не было'}"></nox-state></div><ul class="mono" style="padding-left:18px">${j.map((x) => `<li>${esc(JSON.stringify(x).slice(0, 220))}</li>`).join('') || '<li class="dim">пусто</li>'}</ul></section>${sourceCard('n', 'Уведомления сервера', '/v7/state/notify')}</div>`;
  }
};
function toastUndo(fn) {
  const t = document.createElement('wa-callout'); t.setAttribute('variant', 'neutral');
  t.style.cssText = 'position:fixed;left:50%;bottom:90px;transform:translateX(-50%);z-index:50'; t.innerHTML = 'Удалено. <wa-button size="s" id="u">Отменить</wa-button>';
  document.body.append(t); const k = setTimeout(() => t.remove(), 7000); t.querySelector('#u').onclick = () => { clearTimeout(k); t.remove(); fn(); };
}
const scripts = {};
function loadScript(src) { return scripts[src] ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('не загрузился ' + src)); document.head.append(s); }); }

export function mount(el, ctx) {
  const { route } = ctx, cfg = SECTIONS[route.id] || { cards: () => [holdCard(route.title, 'нет конфигурации раздела')] };
  const ac = new AbortController(), sig = ac.signal;
  el.innerHTML = `<div class="page"><div class="page-h"><h1>${esc(route.title)}</h1><span class="chip dim mono">${route.tpl} · ${esc(TEMPLATES[route.tpl] || '')}</span></div><div class="cb">${cfg.cards ? grid(cfg.cards(ctx)) : ''}</div></div>`;
  if (cfg.custom) { const r = CUSTOM[cfg.custom](el, sig, ctx); r?.catch?.(() => {}); } else { fillSources(el, sig); cfg.after?.(el, sig); }
  return () => ac.abort();
}
