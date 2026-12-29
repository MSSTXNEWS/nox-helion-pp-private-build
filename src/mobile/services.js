/* NOX · mobile/services.js (Дизайнер D-B, P0 мобайл §9.3 М1/М2/М4/М7/М9): bottom-sheet «Сервисы» (группы + поиск Fuse + рейка групп Swiper), лист «ИИ» (Консилиум/профили/роли), лист «Роли Писателя W01–W18»,
   «Входящее», «Установить NOX». Все разделы берутся из ROUTES (новые маршруты D-A подхватываются сами) — ни одного раздела «только через ☰». Лист = <nox-sheet> (wa-drawer bottom). */
import Fuse from '../../vendor/fuse.mjs';
import '../components/nox-sheet.js';
import { ROUTES, byId } from '../routes.js';
import { icon } from '../icons.js';
import { ROLES, CATS, ROLES_NOTE } from '../studios/writer-roles.js';
import { PROFILES } from '../consilium/model.js';
import { showMenu } from '../canon.js';

const V = new URL('../../vendor/', import.meta.url).href;
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const GROUPS = [['studios', 'Студии'], ['ai', 'ИИ'], ['work', 'Работа'], ['data', 'Данные'], ['sys', 'Система']];
const MAP = {
  studios: ['studios', 'writer', 'photo', 'video', 'music', 'design', 'studio', 'translate', 'legal', 'atelier', 'cinema', 'voice', 'draw', 'code', 'editor', 'services'],
  ai: ['chat', 'consilium', 'advisors', 'persona', 'brain', 'research', 'skills'],
  work: ['board', 'projects', 'notes', 'inbox', 'widgets', 'tools', 'constructor', 'favorites', 'history', 'books', 'docs'],
  data: ['memory', 'downloads', 'training', 'evidence', 'world', 'atlas', 'journal', 'events', 'search'],
  sys: ['dispatcher', 'hw', 'status', 'system', 'pc', 'security', 'release', 'install', 'settings', 'scene', 'effects', 'me']
};
const CUE = { media: 'studios', chat: 'ai', work: 'work', data: 'data', system: 'sys', settings: 'sys' };
export const groupOf = (r) => Object.keys(MAP).find((k) => MAP[k].includes(r.id)) || CUE[r.cue] || 'work';
export const grouped = () => { const o = Object.fromEntries(GROUPS.map(([k]) => [k, []])); ROUTES.filter((r) => r.area !== 'logo').forEach((r) => o[groupOf(r)].push(r)); GROUPS.forEach(([k]) => { const order = MAP[k]; o[k].sort((a, b) => { const i = order.indexOf(a.id), j = order.indexOf(b.id); return (i < 0 ? 99 : i) - (j < 0 ? 99 : j); }); }); return o; };

/* Swiper (MIT, vendor/swiper): рейка чипов с инерцией; грузится при первом открытии листа */
let swP = null;
const loadSwiper = () => swP ??= new Promise((ok) => {
  if (window.Swiper) return ok(window.Swiper);
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = V + 'swiper/swiper-bundle.min.css'; document.head.append(l);
  const s = document.createElement('script'); s.src = V + 'swiper/swiper-bundle.min.js'; s.onload = () => ok(window.Swiper); s.onerror = () => { swP = null; ok(null); }; document.head.append(s);
});
const rail = async (el) => { const S = await loadSwiper(); if (S && el.isConnected) new S(el, { slidesPerView: 'auto', spaceBetween: 8, freeMode: true, resistanceRatio: .5, a11y: false, touchStartPreventDefault: false }); };
const railHtml = (items, cur) => `<div class="swiper sv-rail"><div class="swiper-wrapper">${items.map(([k, t]) => `<button type="button" class="swiper-slide sv-chip" data-k="${k}" aria-pressed="${k === cur}">${esc(t)}</button>`).join('')}</div></div>`;

const sheets = {};
function sheet(id, label, html, snap = 'full') {
  let s = sheets[id]; if (!s) { s = sheets[id] = document.createElement('nox-sheet'); s.id = 'sh-' + id; s.className = 'sv'; document.body.append(s); }
  s.setAttribute('label', label); s.setAttribute('snap', snap); s.snap = snap; s.body.innerHTML = html; return s;
}
const closeAll = () => Object.values(sheets).forEach((s) => s.hide());
const live = (t) => { const l = document.getElementById('live'); if (l) l.textContent = t; };

/* ---------- Установить NOX (М9) ---------- */
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone;
export async function installNox() {
  const e = window.__noxInstall; if (!e) return false;
  e.prompt(); const r = await e.userChoice; if (r.outcome === 'accepted') window.__noxInstall = null; document.dispatchEvent(new CustomEvent('nox:installable')); return r.outcome === 'accepted';
}
const installState = () => standalone() ? ['disabled', 'Уже установлено (открыто как приложение)'] : window.__noxInstall ? ['', 'Установить на главный экран'] : ['disabled', 'Браузер не предложил установку (iOS: «Поделиться» → «На экран Домой»)'];

/* ---------- лист «Сервисы» (М1 + М2 + М9) ---------- */
const tile = (r) => `<a class="sv-t" href="#/${r.id}" data-id="${r.id}"><span class="sv-i">${icon(r.icon, 22)}</span><span class="sv-l">${esc(r.label.length > 15 ? r.title.split(/[(·]/)[0].trim() : r.label)}</span></a>`;
const KW = { palette: 'палитра команд поиск ctrl k', capture: 'входящее быстрый захват заметка', roles: 'роли писатель w01 w18 промпт', profiles: 'профили консилиум fast deep pro mega max', install: 'установить pwa приложение', radial: 'радиальное меню орб', server: 'сервер адрес связь подключение' };
const act = (a, ic, t, sub, dis = '') => `<button type="button" class="sv-t sv-a" data-act="${a}" data-kw="${KW[a]}" ${dis ? `disabled title="${esc(sub)}"` : ''}><span class="sv-i">${icon(ic, 22)}</span><span class="sv-l">${t}</span>${dis ? `<small>${esc(sub)}</small>` : ''}</button>`;
export async function openServices(focus = false) {
  const G = grouped(), [ist, itx] = installState(), self = [];
  const sec = ([k, t]) => G[k].length ? `<section class="sv-g" data-g="${k}"><h3>${t} <small>${G[k].length}</small></h3><div class="sv-grid">${G[k].map(tile).join('')}</div></section>` : '';
  const s = sheet('svc', 'Сервисы', `<div class="sv-in">
    <wa-input class="sv-q" type="search" clearable placeholder="Найти раздел, студию, роль…" aria-label="Поиск по разделам"><span slot="start">${icon('search', 16)}</span></wa-input>
    ${railHtml([['all', 'Все'], ...GROUPS, ['act', 'Действия']], 'all')}
    <section class="sv-g" data-g="act"><h3>Действия</h3><div class="sv-grid">
      ${act('palette', 'command', 'Палитра команд')}${act('capture', 'notes', 'Входящее')}${act('roles', 'edit', 'Роли W01–W18')}${act('profiles', 'users-group', 'Профили консилиума')}${window.__NOX_ANDROID ? '' : act('install', 'package', 'Установить NOX', itx, ist)}${act('radial', 'sun', 'Радиальное меню')}${window.__NOX_ANDROID ? act('server', 'settings', 'Адрес сервера') : ''}</div></section>
    ${GROUPS.map(sec).join('')}<p class="sv-none" hidden>Ничего не найдено. Проверьте написание или откройте палитру команд.</p></div>`);
  const b = s.body; self.push(...G.studios);
  const fuse = new Fuse(ROUTES.filter((r) => r.area !== 'logo').map((r) => ({ id: r.id, t: r.title, l: r.label, g: GROUPS.find((x) => x[0] === groupOf(r))[1] })), { keys: ['t', 'l', 'id', 'g'], threshold: .36, ignoreLocation: true });
  const apply = () => { const q = (b.querySelector('.sv-q').value || '').trim(), cur = b.querySelector('.sv-chip[aria-pressed="true"]')?.dataset.k || 'all', hit = q ? new Set(fuse.search(q).map((x) => x.item.id)) : null; let n = 0;
    b.querySelectorAll('.sv-g').forEach((g) => { const gk = g.dataset.g; let v = 0; g.querySelectorAll('.sv-t').forEach((t) => { const ok = (!hit || (t.dataset.id ? hit.has(t.dataset.id) : (t.dataset.kw || t.textContent).toLowerCase().includes(q.toLowerCase()))) && (cur === 'all' || cur === gk); t.hidden = !ok; if (ok) v++; }); g.hidden = !v; n += v; });
    b.querySelector('.sv-none').hidden = n > 0; };
  if (!s._wired) { s._wired = 1; s.addEventListener('click', (e) => {
      const c = e.target.closest('.sv-chip'); if (c) { c.parentNode.querySelectorAll('.sv-chip').forEach((x) => x.setAttribute('aria-pressed', x === c)); s._apply?.(); return; }
      const a = e.target.closest('[data-act]'); if (a && !a.disabled) { const k = a.dataset.act; if (k === 'install') installNox().then((ok) => ok && live('NOX установлен')); else { s.hide(); if (k === 'palette') setTimeout(() => document.dispatchEvent(new CustomEvent('nox:palette')), 120); else if (k === 'capture') setTimeout(() => document.dispatchEvent(new CustomEvent('nox:capture')), 120); else if (k === 'roles') setTimeout(openRoles, 160); else if (k === 'profiles') setTimeout(() => openAI(), 160); else if (k === 'radial') showMenu('radial'); else if (k === 'server') setTimeout(() => document.dispatchEvent(new CustomEvent('nox:server')), 160); } return; }
      if (e.target.closest('a.sv-t')) s.hide(); });
    s.addEventListener('input', (e) => { if (e.target.classList?.contains('sv-q')) s._apply?.(); }); }
  s._apply = apply; apply(); rail(b.querySelector('.sv-rail')); s.show();
  if (focus) setTimeout(() => b.querySelector('.sv-q')?.focus(), 250);
  return s;
}

/* ---------- лист «ИИ» (М7 + профили Консилиума, М4) ---------- */
const cfgGet = () => { try { return JSON.parse(localStorage.getItem('nox.consilium.cfg')) || {}; } catch { return {}; } };
export function openAI() {
  const c = cfgGet(), cur = PROFILES.find((p) => p.models === c.models && p.waves === c.waves)?.id || '';
  const L = ['consilium', 'advisors', 'persona', 'brain', 'research', 'skills', 'chat'].map(byId).filter(Boolean);
  const s = sheet('ai', 'ИИ · Консилиум', `<div class="sv-in"><h3>Профиль консилиума <small>${cur ? PROFILES.find((p) => p.id === cur).label : 'свой'}</small></h3>
    <div class="sv-seg" role="group" aria-label="Профили консилиума">${PROFILES.map((p) => `<button type="button" data-prof="${p.id}" aria-pressed="${p.id === cur}"><b>${esc(p.label)}</b><small>${p.models}×${p.waves}</small></button>`).join('')}</div>
    <p class="sv-note">Профиль сохраняется локально и применяется на странице «Консилиум». Исполнение — на сервере (без сервера — HOLD).</p>
    <h3>Разделы ИИ</h3><div class="sv-grid">${L.map(tile).join('')}${act('roles', 'edit', 'Роли Писателя W01–W18')}</div></div>`, 'half');
  if (!s._wired) { s._wired = 1; s.addEventListener('click', (e) => {
    const p = e.target.closest('[data-prof]'); if (p) { const pr = PROFILES.find((x) => x.id === p.dataset.prof), n = { ...cfgGet(), models: pr.models, waves: pr.waves }; localStorage.setItem('nox.consilium.cfg', JSON.stringify(n)); s.querySelectorAll('[data-prof]').forEach((x) => x.setAttribute('aria-pressed', x === p)); live('Профиль консилиума: ' + pr.label); return; }
    if (e.target.closest('[data-act="roles"]')) { s.hide(); setTimeout(openRoles, 160); return; } if (e.target.closest('a.sv-t')) s.hide(); }); }
  s.show(); return s;
}

/* ---------- лист «Роли Писателя W01–W18» (М4) ---------- */
export function openRoles() {
  const prompt = (r) => r[3], pick = (id) => ROLES.find((r) => r[0] === id);
  const s = sheet('roles', 'Роли Писателя W01–W18', `<div class="sv-in">${railHtml([['all', 'Все'], ...CATS.map((c) => [c, c])], 'all')}
    <div class="sv-roles">${ROLES.map((r) => `<button type="button" class="sv-chip sv-r" data-role="${r[0]}" data-cat="${r[1]}"><b>${r[0]}</b> ${esc(r[2])}</button>`).join('')}</div>
    <div class="sv-card" hidden><b class="sv-ct"></b><p class="sv-cp"></p><div class="sv-row"><button type="button" class="sv-btn" data-do="copy">Копировать промпт</button><button type="button" class="sv-btn" data-do="cons">В Консилиум</button><button type="button" class="sv-btn" data-do="ed">В Редактор</button></div></div>
    <p class="sv-note">${esc(ROLES_NOTE)}. Исполнение роли — сервер (HOLD): здесь готовится промпт, не пишется текст.</p></div>`);
  if (!s._wired) { s._wired = 1; let role = null; s.addEventListener('click', async (e) => {
    const c = e.target.closest('.sv-rail .sv-chip'); if (c) { c.parentNode.querySelectorAll('.sv-chip').forEach((x) => x.setAttribute('aria-pressed', x === c)); s.querySelectorAll('.sv-r').forEach((x) => { x.hidden = c.dataset.k !== 'all' && x.dataset.cat !== c.dataset.k; }); return; }
    const r = e.target.closest('.sv-r'); if (r) { role = pick(r.dataset.role); s.querySelectorAll('.sv-r').forEach((x) => x.setAttribute('aria-pressed', x === r)); const k = s.querySelector('.sv-card'); k.hidden = false; k.querySelector('.sv-ct').textContent = `${role[0]} · ${role[2]}`; k.querySelector('.sv-cp').textContent = prompt(role); k.scrollIntoView({ block: 'nearest' }); return; }
    const d = e.target.closest('[data-do]')?.dataset.do; if (!d || !role) return;
    if (d === 'copy') { try { await navigator.clipboard.writeText(prompt(role)); live('Промпт скопирован'); e.target.textContent = 'Скопировано'; } catch { e.target.textContent = 'Не удалось скопировать'; } }
    if (d === 'cons') { localStorage.setItem('nox.consilium.draft', prompt(role)); s.hide(); location.hash = '#/consilium'; }
    if (d === 'ed') { localStorage.setItem('nox.editor.tab', 'wr'); localStorage.setItem('nox.writer.role', role[0]); s.hide(); location.hash = '#/editor'; } }); }
  rail(s.querySelector('.sv-rail')); s.show(); return s;
}
export { closeAll, loadSwiper };
