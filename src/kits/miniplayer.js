/* NOX · сквозной мини-плеер Музыки (P1a-1). Аудио живёт здесь (нативный <audio>, вне страницы музыки) — переход между экранами не прерывает звук.
   Треки: Dexie db.tracks (Blob, только этот браузер) — те же, что в «Музыке». Состояние: localStorage nox.mp {id,t,vol}. Сервера нет → ничего не имитируется.
   Контракт со страницей «Музыка» (точечные события): nox:music:claim (страница заиграла — бар паузится), nox:music:track {id}, nox:music:handoff {id,time,playing} (уход со страницы — бар подхватывает). */
import { db, esc } from '../lib/db.js';
import { icon } from '../icons.js';
const K = 'nox.mp', ORD = 'nox.music.order', J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const fmt = (s) => (isFinite(s) ? `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}` : '0:00');
let au, bar, st = J(K, {}), cur = null, url = '', inited = false;
const save = () => { try { localStorage.setItem(K, JSON.stringify({ id: cur?.id ?? st.id, t: au ? au.currentTime : st.t, vol: au?.volume ?? st.vol ?? .8 })); } catch { /* */ } };
const order = () => J(ORD, []);
const all = async () => { const o = order(); return (await db.tracks.orderBy('addedAt').toArray()).sort((a, b) => (o.indexOf(a.id) + 1 || 1e9) - (o.indexOf(b.id) + 1 || 1e9) || a.addedAt - b.addedAt); };
const onMusic = () => /^#\/music(\/|\?|$)/.test(location.hash);
const $ = (s) => bar.querySelector(s);
function paint() {
  const dk = document.querySelector('nox-dock')?.getBoundingClientRect(); if (dk && dk.height) bar.style.setProperty('--mp-dock', Math.max(0, innerHeight - dk.top) + 'px');
  const has = !!cur; bar.hidden = !has || (onMusic() && au.paused); document.documentElement.style.setProperty('--mp-h', bar.hidden ? '0px' : bar.offsetHeight + 'px');
  if (!has) return; $('.mp-t').textContent = cur.title; $('.mp-t').title = cur.title;
  const pl = !au.paused; $('[data-a=pp]').innerHTML = icon(pl ? 'player-pause' : 'player-play', 18); $('[data-a=pp]').setAttribute('aria-label', pl ? 'Пауза' : 'Играть'); bar.dataset.playing = pl ? '1' : '0';
}
function tick() { if (!cur) return; const d = au.duration || 0, r = $('.mp-r'); $('.mp-tm').textContent = `${fmt(au.currentTime)} / ${fmt(d)}`; if (document.activeElement !== r) { r.max = d || 0; r.value = au.currentTime; } r.setAttribute('aria-valuetext', `${fmt(au.currentTime)} из ${fmt(d)}`); }
async function load(id, t = 0, play = false) {
  const tr = await db.tracks.get(id); if (!tr) { cur = null; paint(); return false; }
  cur = tr; if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(tr.blob); au.src = url; au.currentTime = 0;
  au.addEventListener('loadedmetadata', function f() { au.removeEventListener('loadedmetadata', f); if (t) au.currentTime = Math.min(t, au.duration || t); tick(); }, { once: true });
  if (play) await au.play().catch(() => {}); meta(); paint(); save(); return true;
}
function meta() { if (!('mediaSession' in navigator) || !cur) return; try { navigator.mediaSession.metadata = new MediaMetadata({ title: cur.title, artist: 'NOX · Музыка' }); } catch { /* */ } }
async function step(d) { const L = await all(), i = L.findIndex((t) => t.id === cur?.id), n = L[i + d]; if (n) load(n.id, 0, true); else if (d > 0) { au.pause(); au.currentTime = 0; } }
export function initMiniPlayer() {
  if (inited) return; inited = true;
  au = new Audio(); au.preload = 'metadata'; au.volume = st.vol ?? .8;
  bar = document.createElement('section'); bar.className = 'mp'; bar.hidden = true; bar.setAttribute('aria-label', 'Мини-плеер Музыки');
  bar.innerHTML = `<div class="mp-b"><button type="button" data-a="pv" aria-label="Предыдущий">${icon('player-skip-back', 16)}</button><button type="button" data-a="pp" class="mp-pp" aria-label="Играть">${icon('player-play', 18)}</button><button type="button" data-a="nx" aria-label="Следующий">${icon('player-skip-forward', 16)}</button></div>
    <a class="mp-t" href="#/music" title="Открыть Музыку"></a><input class="mp-r" type="range" min="0" max="0" step="0.5" value="0" aria-label="Позиция в треке"><span class="mp-tm font-mono" role="timer">0:00 / 0:00</span>
    <input class="mp-v" type="range" min="0" max="1" step="0.01" value="${au.volume}" aria-label="Громкость"><button type="button" data-a="x" aria-label="Закрыть плеер" title="Остановить и скрыть">${icon('x', 16)}</button>`;
  document.body.append(bar); if (!document.querySelector('link[data-mp]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.mp = 1; l.href = new URL('./miniplayer.css', import.meta.url).href; document.head.append(l); }
  bar.addEventListener('click', (e) => { const a = e.target.closest('[data-a]')?.dataset.a; if (!a) return; if (a === 'pp') (au.paused ? au.play().catch(() => {}) : au.pause()); if (a === 'pv') (au.currentTime > 3 ? (au.currentTime = 0) : step(-1)); if (a === 'nx') step(1); if (a === 'x') { au.pause(); cur = null; st = {}; localStorage.removeItem(K); paint(); } });
  $('.mp-r').addEventListener('input', (e) => { au.currentTime = +e.target.value; tick(); }); $('.mp-v').addEventListener('input', (e) => { au.volume = +e.target.value; save(); });
  ['play', 'pause'].forEach((n) => au.addEventListener(n, () => { paint(); save(); })); au.addEventListener('timeupdate', () => { tick(); if (Math.round(au.currentTime) % 3 === 0) save(); }); au.addEventListener('ended', () => step(1)); au.addEventListener('durationchange', tick);
  if ('mediaSession' in navigator) { const h = (n, f) => { try { navigator.mediaSession.setActionHandler(n, f); } catch { /* */ } }; h('play', () => au.play()); h('pause', () => au.pause()); h('previoustrack', () => step(-1)); h('nexttrack', () => step(1)); }
  addEventListener('hashchange', paint); addEventListener('beforeunload', save); addEventListener('resize', paint);
  /* контракт со страницей «Музыка» */
  document.addEventListener('nox:music:claim', () => { if (!au.paused) au.pause(); save(); });
  document.addEventListener('nox:music:track', (e) => { st = { ...st, id: e.detail?.id, t: 0 }; save(); });
  document.addEventListener('nox:music:handoff', async (e) => { const d = e.detail || {}; if (d.id == null) return; await load(d.id, d.time || 0, !!d.playing); });
  if (st.id != null) load(st.id, st.t || 0, false);
  window.noxMini = { get track() { return cur; }, get playing() { return !au.paused; }, pause: () => au.pause() };
}
