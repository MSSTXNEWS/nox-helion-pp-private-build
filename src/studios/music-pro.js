/* NOX · Музыка PRO: локальные проф-функции поверх music.js (WaveSurfer 8.1). Без сервера.
   ПЕТЛИ (A/B, сохранённые регионы на трек, Dexie) · СКОРОСТЬ без смены тона · ГОРЯЧИЕ КЛАВИШИ (Пробел, ←/→ ±5, Shift ±10, L петля, M, ↑/↓, N/P, S, R, [ ]) · ОЧЕРЕДЬ + shuffle/repeat · ПЛЕЙЛИСТЫ (создать/переместить/удалить с UNDO)
   · МИКШЕР: 5-полосный эквалайзер + предусилитель + баланс (Web Audio BiquadFilter) · АНАЛИЗАТОР (AnalyserNode, столбики DOM — без лишнего canvas) · ОБЛОЖКА и теги из метаданных (ID3v2/FLAC/MP4).
   HOLD: стемы, генерация музыки, серверная библиотека (NOX_MUSIC :8102). */
import { pdb, uid, esc, LS, proCss, undo } from './pro-db.js';
import { REDUCE } from '../lib/db.js';
const FREQS = [60, 250, 1000, 4000, 12000], PRESETS = { 'Плоско': [0, 0, 0, 0, 0], 'Бас+': [7, 3, 0, -1, -2], 'Голос': [-3, 0, 4, 3, -1], 'Яркий': [-2, -1, 1, 4, 6], 'Ночь': [3, 1, -2, -3, -4] };
const dec = (u, enc) => new TextDecoder(enc === 1 ? 'utf-16' : enc === 2 ? 'utf-16be' : enc === 3 ? 'utf-8' : 'latin1').decode(u).replace(/\0+$/g, '').replace(/^﻿/, '');
const sync = (u, i) => (u[i] << 21) | (u[i + 1] << 14) | (u[i + 2] << 7) | u[i + 3];
const be32 = (u, i) => ((u[i] << 24) | (u[i + 1] << 16) | (u[i + 2] << 8) | u[i + 3]) >>> 0;
function nul(u, i, enc) { if (enc === 1 || enc === 2) { while (i < u.length - 1 && !(u[i] === 0 && u[i + 1] === 0)) i += 2; return i; } while (i < u.length && u[i] !== 0) i++; return i; }
/* метаданные: ID3v2.2/2.3/2.4, FLAC (Vorbis comment + PICTURE), MP4 (covr, ©nam, ©ART) */
export async function readMeta(file) {
  const o = {}; try {
    const head = new Uint8Array(await file.slice(0, 12).arrayBuffer());
    if (head[0] === 0x49 && head[1] === 0x44 && head[2] === 0x33) {
      const size = Math.min(sync(head, 6) + 10, 14e6), u = new Uint8Array(await file.slice(0, size).arrayBuffer()), v = u[3]; let i = 10;
      if (v >= 3 && (u[5] & 0x40)) i += v === 4 ? sync(u, 10) : be32(u, 10) + 4;
      while (i + (v === 2 ? 6 : 10) <= u.length) {
        const id = String.fromCharCode(...u.slice(i, i + (v === 2 ? 3 : 4))); if (!/^[A-Z0-9]{3,4}$/.test(id)) break;
        const L = v === 2 ? (u[i + 3] << 16) | (u[i + 4] << 8) | u[i + 5] : v === 4 ? sync(u, i + 4) : be32(u, i + 4), s = i + (v === 2 ? 6 : 10), f = u.slice(s, s + L); i = s + L; if (!L) continue;
        if (['TIT2', 'TT2'].includes(id)) o.title = dec(f.slice(1), f[0]); else if (['TPE1', 'TP1'].includes(id)) o.artist = dec(f.slice(1), f[0]); else if (['TALB', 'TAL'].includes(id)) o.album = dec(f.slice(1), f[0]);
        else if (['APIC', 'PIC'].includes(id) && !o.cover) { const enc = f[0]; let p = 1, mime; if (id === 'PIC') { mime = 'image/' + dec(f.slice(1, 4), 0).toLowerCase().replace('jpg', 'jpeg'); p = 4; } else { const e = nul(f, 1, 0); mime = dec(f.slice(1, e), 0) || 'image/jpeg'; p = e + 1; } p++; const e2 = nul(f, p, enc); p = e2 + (enc === 1 || enc === 2 ? 2 : 1); if (/^image\//.test(mime) || mime === 'image/') o.cover = new Blob([f.slice(p)], { type: mime.startsWith('image/') && mime.length > 6 ? mime : 'image/jpeg' }); }
      }
    } else if (head[0] === 0x66 && head[1] === 0x4C && head[2] === 0x61 && head[3] === 0x43) {
      const u = new Uint8Array(await file.slice(0, 14e6).arrayBuffer()); let i = 4;
      while (i + 4 < u.length) { const last = u[i] & 0x80, t = u[i] & 0x7f, L = (u[i + 1] << 16) | (u[i + 2] << 8) | u[i + 3], s = i + 4, f = u.slice(s, s + L); i = s + L;
        if (t === 4) { const le = (p) => f[p] | (f[p + 1] << 8) | (f[p + 2] << 16) | (f[p + 3] << 24); let p = 4 + le(0); const n = le(p); p += 4; for (let k = 0; k < n && p < f.length; k++) { const l = le(p); p += 4; const kv = dec(f.slice(p, p + l), 3), q = kv.indexOf('='), K = kv.slice(0, q).toUpperCase(), V = kv.slice(q + 1); if (K === 'TITLE') o.title = V; if (K === 'ARTIST') o.artist = V; if (K === 'ALBUM') o.album = V; p += l; } }
        if (t === 6 && !o.cover) { let p = 4; const ml = be32(f, p); p += 4; const mime = dec(f.slice(p, p + ml), 0); p += ml; const dl = be32(f, p); p += 4 + dl + 16; const l = be32(f, p); p += 4; o.cover = new Blob([f.slice(p, p + l)], { type: mime || 'image/jpeg' }); }
        if (last) break; }
    } else if (head[4] === 0x66 && head[5] === 0x74 && head[6] === 0x79 && head[7] === 0x70) {
      const u = new Uint8Array(await file.slice(0, 6e6).arrayBuffer()), find = (a, from = 0) => { outer: for (let i = from; i < u.length - a.length; i++) { for (let k = 0; k < a.length; k++) if (u[i + k] !== a[k]) continue outer; return i; } return -1; };
      const A = (s) => [...s].map((c) => c.charCodeAt(0)), atomText = (name) => { const i = find(name); if (i < 0) return ''; const d = find(A('data'), i); return d < 0 ? '' : dec(u.slice(d + 12, d - 4 + be32(u, d - 4)), 3); };
      o.title = atomText([0xA9, 110, 97, 109]) || undefined; o.artist = atomText([0xA9, 65, 82, 84]) || undefined;
      const c = find(A('covr')); if (c > 0) { const d = find(A('data'), c); if (d > 0) { const l = be32(u, d - 4), img = u.slice(d + 12, d - 4 + l); o.cover = new Blob([img], { type: img[0] === 0x89 ? 'image/png' : 'image/jpeg' }); } }
    }
  } catch { /* битые теги — не мешают */ }
  Object.keys(o).forEach((k) => (o[k] === undefined || o[k] === '') && delete o[k]); return o;
}
export function musicPro(C) {
  const { el, $, ws, regions, db, fmt, msg, ac } = C; let tab = 'loops', actx = null, an = null, srcN = null, pre, pan, bands = [], raf = 0, tmr = 0, loops = [], curT = null, urls = new Map(), dead = false;
  const st = { eq: LS.g('nox.music.eq', [0, 0, 0, 0, 0]), pre: LS.g('nox.music.pre', 0), pan: LS.g('nox.music.pan', 0), rate: LS.g('nox.music.rate', 1), shuffle: LS.g('nox.music.shuffle', false), repeat: LS.g('nox.music.repeat', 'off'), q: LS.g('nox.music.queue', []) };
  const sv = () => { LS.s('nox.music.eq', st.eq); LS.s('nox.music.pre', st.pre); LS.s('nox.music.pan', st.pan); LS.s('nox.music.rate', st.rate); LS.s('nox.music.shuffle', st.shuffle); LS.s('nox.music.repeat', st.repeat); LS.s('nox.music.queue', st.q); };
  const url = (blob, key) => { if (!blob) return ''; if (!urls.has(key)) urls.set(key, URL.createObjectURL(blob)); return urls.get(key); };
  const P = { get shuffle() { return st.shuffle; }, get repeat() { return st.repeat; } };
  const cv = $('#msW').closest('.ws-c') || $('#msW').parentElement;
  const mp = document.createElement('section'); mp.className = 'px-pro px-root'; cv.append(mp);
  mp.innerHTML = `<div class="px-tabs" role="tablist" aria-label="Инструменты музыки">${[['loops', 'Петли'], ['mix', 'Микшер'], ['queue', 'Очередь'], ['pls', 'Плейлисты']].map(([k, t]) => `<button type="button" role="tab" data-tab="${k}" aria-selected="${k === tab}">${t}</button>`).join('')}<span class="px-sp"></span><span class="px-note" id="pxMu"></span></div><div class="px-body" id="pxB"></div><wa-details id="pxSrv" class="px-srv" summary="Появится с сервером (4)"></wa-details>`;
  C.insp.classList.add('px-root'); $('#msL')?.closest('aside')?.classList.add('px-root'); cv.classList.add('px-root'); const body = mp.querySelector('#pxB'), note = (t) => { mp.querySelector('#pxMu').textContent = t; };
  /* карточка трека (обложка + теги) в инспекторе */
  const card = document.createElement('div'); card.className = 'px-cover'; card.innerHTML = '<div class="px-cv0" id="pxCv" aria-hidden="true">♪</div><div class="px-meta"><b id="pxTt">—</b><span id="pxAr" class="px-note"></span><span id="pxAl" class="px-note"></span></div>'; C.insp.prepend(card);
  /* подсказка клавиш + режимы */
  C.insp.insertAdjacentHTML('beforeend', `<div class="px-modes"><div class="px-seg" role="group" aria-label="Режимы"><button type="button" id="pxSh" aria-pressed="${st.shuffle}" title="Перемешать (S)">⤮ вперемешку</button><button type="button" id="pxRp" title="Повтор (R)">↻ ${({ off: 'нет', one: 'трек', all: 'все' }[st.repeat] || st.repeat)}</button></div><label class="px-note" for="pxRate">Скорость <b id="pxRv">${st.rate}×</b></label><input id="pxRate" class="px-rng" type="range" min="0.5" max="2" step="0.05" value="${st.rate}" aria-label="Скорость воспроизведения"><details class="px-keys"><summary>Горячие клавиши</summary><p class="px-note">Пробел — пауза · ←/→ ±5 с · Shift+←/→ ±10 с · L — петля · A/B — границы петли · M — звук · ↑/↓ — громкость · N/P — след./пред. · S — shuffle · R — повтор · [ ] — скорость</p></details></div>`);
  /* ---- метаданные/обложка ---- */
  const coverNow = (t) => { const c = $('#pxCv'); c.innerHTML = t?.cover ? `<img src="${url(t.cover, 'c' + t.id)}" alt="Обложка: ${esc(t.title)}">` : '♪'; $('#pxTt').textContent = t?.title || '—'; $('#pxAr').textContent = t?.artist || ''; $('#pxAl').textContent = t?.album || ''; if ('mediaSession' in navigator && t) { try { navigator.mediaSession.metadata = new MediaMetadata({ title: t.title, artist: t.artist || '', album: t.album || '', artwork: t.cover ? [{ src: url(t.cover, 'c' + t.id), sizes: '512x512', type: t.cover.type }] : [] }); } catch { /* */ } } };
  P.meta = async (f) => { const m = await readMeta(f); return { ...(m.artist ? { artist: m.artist } : {}), ...(m.album ? { album: m.album } : {}), ...(m.cover ? { cover: m.cover } : {}), metaDone: 1, ...(m.title ? { title: m.title } : {}) }; };
  P.thumb = (t) => (t.cover ? `<img class="px-th" src="${url(t.cover, 'c' + t.id)}" alt="" loading="lazy">` : '');
  P.sub = (t) => esc(t.artist || '');
  P.onTrack = async (t) => { curT = t; if (!t.metaDone && t.blob) { const m = await P.meta(t.blob); await db.tracks.update(t.id, m); Object.assign(t, m); C.list(); } coverNow(t); await loadLoops(); draw(); };
  /* ---- петли ---- */
  const loadLoops = async () => { loops = curT ? await pdb.loops.where('trackKey').equals(String(curT.id)).sortBy('start') : []; };
  const mkRegion = (s, e) => { regions.clearRegions(); regions.addRegion({ start: s, end: e, color: 'rgba(255,158,77,.25)', drag: true, resize: true }); };
  const setLoop = (on) => { const sw = $('#msLoop'); sw.checked = on; sw.dispatchEvent(new Event('change', { bubbles: true })); };
  let A = null;
  const cur = () => ws.getCurrentTime();
  P.hot = {
    a: () => { A = cur(); note('A = ' + fmt(A)); }, b: () => { if (A == null) return note('сначала A'); const e = cur(); if (e - A < .2) return note('B должна быть позже A'); mkRegion(A, e); setLoop(true); note(`петля ${fmt(A)}–${fmt(e)}`); }
  };
  const saveLoop = async () => { const r = C.getLoop(); if (!curT || !r) return note('сначала выделите участок на волне или задайте A/B'); await pdb.loops.put({ id: uid(), trackKey: String(curT.id), start: r.start, end: r.end, name: `Петля ${loops.length + 1}`, ts: Date.now() }); await loadLoops(); draw(); note('петля сохранена'); };
  /* ---- Web Audio: микшер/эквалайзер/анализатор ---- */
  const graph = () => { if (actx) return true; try { actx = new AudioContext(); srcN = actx.createMediaElementSource(ws.getMediaElement()); pre = actx.createGain(); pan = actx.createStereoPanner(); an = actx.createAnalyser(); an.fftSize = 256; an.smoothingTimeConstant = .78;
      bands = FREQS.map((f, i) => { const n = actx.createBiquadFilter(); n.type = i === 0 ? 'lowshelf' : i === 4 ? 'highshelf' : 'peaking'; n.frequency.value = f; n.Q.value = 1; n.gain.value = st.eq[i]; return n; });
      srcN.connect(pre); let p = pre; bands.forEach((n) => { p.connect(n); p = n; }); p.connect(pan); pan.connect(an); an.connect(actx.destination); applyMix(); return true; } catch (e) { msg('микшер недоступен: ' + e.message); actx = null; return false; } };
  const applyMix = () => { if (!actx) return; pre.gain.value = 10 ** (st.pre / 20); pan.pan.value = st.pan; bands.forEach((n, i) => { n.gain.value = st.eq[i]; }); };
  const bars = () => { const h = $('#msV'); if (!h.children.length) h.innerHTML = '<i></i>'.repeat(32); return [...h.children]; };
  const lvl = () => mp.querySelector('#pxLv');
  P.viz = () => { cancelAnimationFrame(raf); clearInterval(tmr); if (dead || !graph()) return; actx.resume?.(); const bs = bars(), f = new Uint8Array(an.frequencyBinCount), tdd = new Uint8Array(an.fftSize);
    const tick = () => { an.getByteFrequencyData(f); const n = f.length - 2; bs.forEach((b, i) => { const a = Math.floor(1 + n * (i / 32) ** 1.7), z = Math.max(a + 1, Math.floor(1 + n * ((i + 1) / 32) ** 1.7)); let m = 0; for (let k = a; k < z; k++) m = Math.max(m, f[k]); b.style.transform = `scaleY(${Math.max(.03, m / 255).toFixed(3)})`; });
      const L = lvl(); if (L) { an.getByteTimeDomainData(tdd); let s = 0; for (const v of tdd) s += ((v - 128) / 128) ** 2; L.style.setProperty('--lv', Math.min(1, Math.sqrt(s / tdd.length) * 2.4).toFixed(3)); } };
    if (REDUCE()) { tmr = setInterval(() => { tick(); if (!ws.isPlaying()) clearInterval(tmr); }, 250); return; }
    const loop = () => { tick(); if (ws.isPlaying() && !dead) raf = requestAnimationFrame(loop); else bs.forEach((b) => { b.style.transform = 'scaleY(.03)'; }); }; loop(); };
  /* ---- очередь / плейлисты ---- */
  P.enqueue = (id) => { st.q.push(id); sv(); if (tab === 'queue') draw(); note('в очереди: ' + st.q.length); };
  P.popQueue = () => { const id = st.q.shift(); sv(); if (tab === 'queue') draw(); return id; };
  P.ask = (title, val = '') => new Promise((ok) => { const d = document.createElement('dialog'); d.className = 'px-root px-dlg'; d.innerHTML = `<form method="dialog"><label>${esc(title)}<input class="px-in" name="v" value="${esc(val)}" maxlength="60" autofocus></label><div class="px-ac"><wa-button size="s" variant="brand" type="submit" value="ok">OK</wa-button><wa-button size="s" appearance="outlined" value="no" formnovalidate>Отмена</wa-button></div></form>`; document.body.append(d);
    const fin = (v) => { d.close(); d.remove(); ok(v); }; d.querySelector('form').addEventListener('submit', (e) => { e.preventDefault(); fin(d.querySelector('input').value); }); d.querySelector('[value=no]').addEventListener('click', () => fin('')); d.addEventListener('cancel', () => fin('')); d.showModal(); d.querySelector('input').focus(); });
  const tracks = () => db.tracks.orderBy('addedAt').toArray();
  /* ---- вкладки ---- */
  const secLoops = () => `<div class="px-row"><wa-button size="s" appearance="outlined" data-act="A">A · начало</wa-button><wa-button size="s" appearance="outlined" data-act="B">B · конец → петля</wa-button><wa-button size="s" variant="brand" data-act="save">Сохранить петлю</wa-button><wa-button size="s" appearance="outlined" data-act="loop">Петля вкл/выкл (L)</wa-button></div>
    ${curT ? (loops.length ? `<div class="px-hl">${loops.map((l) => `<div class="px-hi" data-id="${l.id}"><button type="button" class="px-hb" data-lp="${l.id}" title="Зациклить участок"><b>▶ ${esc(l.name)}</b><span class="px-note">${fmt(l.start)} – ${fmt(l.end)} · ${(l.end - l.start).toFixed(1)} с</span></button><button type="button" data-lr="${l.id}" aria-label="Переименовать">✎</button><button type="button" data-lx="${l.id}" aria-label="Удалить петлю">✕</button></div>`).join('')}</div>` : '<p class="px-empty">Выделите участок на волне мышью (или A/B) и нажмите «Сохранить петлю» — петли хранятся на трек.</p>') : '<p class="px-empty">Выберите трек.</p>'}`;
  const eqUi = () => `<div class="px-eq" role="group" aria-label="Эквалайзер">${FREQS.map((f, i) => `<label class="px-band"><b>${st.eq[i] > 0 ? '+' : ''}${st.eq[i]}</b><input type="range" min="-12" max="12" step="1" value="${st.eq[i]}" data-eq="${i}" orient="vertical" aria-label="${f >= 1000 ? f / 1000 + ' кГц' : f + ' Гц'}"><span>${f >= 1000 ? f / 1000 + 'k' : f}</span></label>`).join('')}</div>
    <div class="px-row">${Object.keys(PRESETS).map((k) => `<button type="button" class="px-chip" data-pr="${k}">${k}</button>`).join('')}</div>
    <div class="px-row"><label class="px-note">Предусилитель <b id="pxPv">${st.pre} дБ</b><input type="range" class="px-rng" min="-12" max="12" step="1" value="${st.pre}" data-pre aria-label="Предусилитель, дБ"></label><label class="px-note">Баланс <b id="pxBv">${st.pan > 0 ? 'R' + st.pan : st.pan < 0 ? 'L' + -st.pan : 'центр'}</b><input type="range" class="px-rng" min="-1" max="1" step="0.1" value="${st.pan}" data-pan aria-label="Баланс L/R"></label></div><div class="px-lvl" id="pxLv" role="img" aria-label="Уровень сигнала"><i></i></div><p class="px-note">Эквалайзер и анализатор работают от реального звука через Web Audio (локально). Нет звука — столбики лежат.</p>`;
  const secQueue = async () => { const T = await tracks(), byId = (id) => T.find((t) => t.id === id); return `<div class="px-row"><span class="px-note">Очередь играет раньше плейлиста. «＋» у трека в списке — добавить.</span><wa-button size="s" appearance="outlined" data-act="qclr">Очистить</wa-button></div>${st.q.length ? `<div class="px-hl">${st.q.map((id, i) => { const t = byId(id); return t ? `<div class="px-hi"><button type="button" class="px-hb" data-qp="${i}" title="Играть сейчас"><b>${i + 1}. ${esc(t.title)}</b><span class="px-note">${esc(t.artist || '')}</span></button><button type="button" data-qu="${i}" aria-label="Выше">↑</button><button type="button" data-qd="${i}" aria-label="Ниже">↓</button><button type="button" data-qx="${i}" aria-label="Убрать">✕</button></div>` : ''; }).join('')}</div>` : '<p class="px-empty">Очередь пуста.</p>'}`; };
  const secPls = async () => { const T = await tracks(), names = [...new Set(T.map((t) => t.pl).filter(Boolean))]; return `<div class="px-row"><wa-button size="s" variant="brand" data-act="plnew">+ Плейлист</wa-button>${curT ? `<label class="px-note">Текущий трек в: <select class="px-in" data-plmv><option value="">— без плейлиста —</option>${names.map((n) => `<option ${curT.pl === n ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></label>` : ''}</div>${names.length ? `<div class="px-hl">${names.map((n) => `<div class="px-hi"><span class="px-hb"><b>${esc(n)}</b><span class="px-note">${T.filter((t) => t.pl === n).length} трек.</span></span><button type="button" data-plq="${esc(n)}" title="Весь плейлист в очередь">＋ очередь</button><button type="button" data-plx="${esc(n)}" aria-label="Удалить плейлист (треки останутся)">✕</button></div>`).join('')}</div>` : '<p class="px-empty">Плейлистов нет. Создайте — текущий трек попадёт в него.</p>'}`; };
  const secSrv = () => `<div class="px-grid">${[['Разделение на стемы', 'идёт на сервере (NOX_MUSIC :8102)'], ['Генерация музыки', 'идёт на сервере (NOX_MUSIC :8102)'], ['Серверная библиотека', 'NOX_MUSIC :8102 не подключён к этой оболочке'], ['Привязка короны сцены к звуку', 'не реализована в ядре сцены']].map(([a, r]) => `<article class="px-card"><b>${a}</b><p class="px-note">HOLD · ${r}</p><wa-button size="s" appearance="outlined" disabled title="HOLD: ${r}">Недоступно</wa-button></article>`).join('')}</div>`;
  async function draw() { mp.querySelectorAll('[data-tab]').forEach((t) => t.setAttribute('aria-selected', String(t.dataset.tab === tab))); const h = { loops: secLoops, mix: () => `<div id="pxMix">${eqUi()}</div>`, queue: secQueue, pls: secPls }[tab]?.() ?? secLoops(); const sv = mp.querySelector('#pxSrv'); if (sv && !sv.dataset.f) { sv.dataset.f = '1'; sv.innerHTML = secSrv(); } body.innerHTML = await h; $('#pxSh')?.setAttribute('aria-pressed', st.shuffle); const r = $('#pxRp'); if (r) r.textContent = '↻ ' + ({ off: 'нет', one: 'трек', all: 'все' }[st.repeat] || st.repeat); }
  mp.addEventListener('click', async (e) => { const t = e.target.closest('button,wa-button'); if (!t) return; const d = t.dataset;
    if (d.tab) { tab = d.tab; draw(); if (tab === 'mix') { graph(); } return; }
    if (d.act === 'A') P.hot.a(); if (d.act === 'B') P.hot.b(); if (d.act === 'save') saveLoop(); if (d.act === 'loop') setLoop(!$('#msLoop').checked);
    if (d.lp) { const l = loops.find((x) => x.id === d.lp); mkRegion(l.start, l.end); setLoop(true); ws.setTime(l.start); ws.play(); }
    if (d.lr) { const l = loops.find((x) => x.id === d.lr), n = (await P.ask('Название петли', l.name)).trim(); if (n) { l.name = n; await pdb.loops.put(l); draw(); } }
    if (d.lx) { const l = loops.find((x) => x.id === d.lx); await pdb.loops.delete(l.id); await loadLoops(); draw(); undo('Петля удалена', async () => { await pdb.loops.put(l); await loadLoops(); draw(); }); }
    if (d.pr) { st.eq = [...PRESETS[d.pr]]; sv(); graph(); applyMix(); draw(); }
    if (d.act === 'qclr') { const old = st.q; st.q = []; sv(); draw(); if (old.length) undo('Очередь очищена', () => { st.q = old; sv(); draw(); }); }
    if (d.qp != null) { const id = st.q.splice(+d.qp, 1)[0]; sv(); C.play(id); draw(); }
    if (d.qu != null && +d.qu > 0) { const i = +d.qu; [st.q[i - 1], st.q[i]] = [st.q[i], st.q[i - 1]]; sv(); draw(); }
    if (d.qd != null && +d.qd < st.q.length - 1) { const i = +d.qd; [st.q[i + 1], st.q[i]] = [st.q[i], st.q[i + 1]]; sv(); draw(); }
    if (d.qx != null) { const [x] = st.q.splice(+d.qx, 1); sv(); draw(); undo('Убрано из очереди', () => { st.q.splice(+d.qx, 0, x); sv(); draw(); }); }
    if (d.act === 'plnew') { const n = (await P.ask('Название плейлиста')).trim(); if (n) { if (curT) { await db.tracks.update(curT.id, { pl: n }); curT.pl = n; } C.setPl?.(n); C.list(); draw(); } }
    if (d.plq) { (await tracks()).filter((x) => x.pl === d.plq).forEach((x) => st.q.push(x.id)); sv(); note('плейлист добавлен в очередь'); }
    if (d.plx) { const T = (await tracks()).filter((x) => x.pl === d.plx); await Promise.all(T.map((x) => db.tracks.update(x.id, { pl: undefined }))); C.list(); draw(); undo('Плейлист удалён', async () => { await Promise.all(T.map((x) => db.tracks.update(x.id, { pl: d.plx }))); C.list(); draw(); }); }
  }, { signal: ac.signal });
  mp.addEventListener('input', (e) => { const x = e.target; if (x.dataset.eq != null) { st.eq[+x.dataset.eq] = +x.value; x.closest('label').querySelector('b').textContent = (x.value > 0 ? '+' : '') + x.value; sv(); graph(); applyMix(); } if (x.dataset.pre != null) { st.pre = +x.value; $('#pxPv').textContent = st.pre + ' дБ'; sv(); graph(); applyMix(); } if (x.dataset.pan != null) { st.pan = +x.value; $('#pxBv').textContent = st.pan > 0 ? 'R' + st.pan : st.pan < 0 ? 'L' + -st.pan : 'центр'; sv(); graph(); applyMix(); } }, { signal: ac.signal });
  mp.addEventListener('change', async (e) => { if (e.target.dataset.plmv != null && curT) { await db.tracks.update(curT.id, { pl: e.target.value || undefined }); curT.pl = e.target.value || undefined; C.list(); draw(); } }, { signal: ac.signal });
  /* режимы/скорость в инспекторе */
  const setRate = (r) => { st.rate = Math.max(.5, Math.min(2, +(+r).toFixed(2))); ws.setPlaybackRate(st.rate, true); $('#pxRate').value = st.rate; $('#pxRv').textContent = st.rate + '×'; sv(); };
  C.insp.addEventListener('input', (e) => { if (e.target.id === 'pxRate') setRate(e.target.value); }, { signal: ac.signal });
  C.insp.addEventListener('click', (e) => { const b = e.target.closest('#pxSh,#pxRp'); if (!b) return; if (b.id === 'pxSh') st.shuffle = !st.shuffle; else st.repeat = { off: 'all', all: 'one', one: 'off' }[st.repeat]; sv(); $('#pxSh').setAttribute('aria-pressed', st.shuffle); $('#pxRp').textContent = '↻ ' + ({ off: 'нет', one: 'трек', all: 'все' }[st.repeat] || st.repeat); }, { signal: ac.signal });
  /* ---- горячие клавиши ---- */
  document.addEventListener('keydown', (e) => { if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return; const t = e.target; if (t.closest?.('input:not([type=range]),textarea,select,[contenteditable],wa-input,wa-textarea,dialog')) return; if (t.closest?.('button,wa-button') && e.code === 'Space') return; const k = e.key.toLowerCase(), has = !!C.cur();
    const s = e.shiftKey ? 10 : 5; let h = true;
    if (e.code === 'Space') { has && ws.playPause(); } else if (e.key === 'ArrowRight') { has && ws.skip(s); } else if (e.key === 'ArrowLeft') { has && ws.skip(-s); }
    else if (e.key === 'ArrowUp') { ws.setVolume(Math.min(1, ws.getVolume() + .05)); $('#msVol').value = ws.getVolume(); } else if (e.key === 'ArrowDown') { ws.setVolume(Math.max(0, ws.getVolume() - .05)); $('#msVol').value = ws.getVolume(); }
    else if (k === 'l' || k === 'д') setLoop(!$('#msLoop').checked); else if (k === 'a' || k === 'ф') P.hot.a(); else if (k === 'b' || k === 'и') P.hot.b(); else if (k === 'm' || k === 'ь') ws.setMuted(!ws.getMuted());
    else if (k === 'n' || k === 'т') C.next(1); else if (k === 'p' || k === 'з') C.next(-1); else if (k === 's' || k === 'ы') $('#pxSh').click(); else if (k === 'r' || k === 'к') $('#pxRp').click();
    else if (e.key === '[') setRate(st.rate - .05); else if (e.key === ']') setRate(st.rate + .05); else h = false;
    if (h) e.preventDefault(); }, { signal: ac.signal });
  ws.on('play', () => P.viz()); ws.on('ready', () => { try { ws.setPlaybackRate(st.rate, true); } catch { /* */ } });
  P.pickNext = async (d, auto) => { if (auto && st.repeat === 'one') { ws.setTime(0); ws.play(); return true; } if (d > 0) { const q = P.popQueue(); if (q) { C.play(q); return true; } }
    const L = C.sorted(await tracks()).filter((t) => !C.pl() || t.pl === C.pl()), i = L.findIndex((t) => t.id === curT?.id);
    if (d > 0 && st.shuffle && L.length > 1) { let r; do { r = L[Math.floor(Math.random() * L.length)]; } while (r.id === curT?.id); C.play(r.id); return true; }
    if (i >= 0 && L[i + d]) { C.play(L[i + d].id); return true; } if (d > 0 && st.repeat === 'all' && L.length) { C.play(L[0].id); return true; } return false; };
  P.destroy = () => { dead = true; cancelAnimationFrame(raf); clearInterval(tmr); urls.forEach((u) => URL.revokeObjectURL(u)); try { actx?.close(); } catch { /* */ } };
  proCss().then(() => { draw(); });
  return P;
}
