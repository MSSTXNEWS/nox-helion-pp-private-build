/* NOX · РЕЗОНАНС — единый реестр действий ACTIONS[] + палитра Cmd/Ctrl+K + оверлей «?» + меню (round 4; паттерн Raycast/Linear/shadcn Command).
   ОДИН массив питает: (1) палитру, (2) оверлей горячих клавиш, (3) контекстное меню сообщения и подсказки kbd у кнопок, (4) глобальный обработчик клавиш.
   Действие: { id, label, group, icon?, kbd?: 'mod+k' | 'alt+n' | 'g 1' | '?', keywords?, when?:()=>bool, run:(ctx)=>any, menu?:'msg' }.
   Доступность: native <dialog>.showModal() (фокус-ловушка, inert фона, Esc), role=combobox/listbox/option + aria-activedescendant, ↑↓ Home End Enter, возврат фокуса.
   Ванильный JS, без зависимостей. Анимации — только transform/opacity на токенах --dur-N и --ease-out. */
import { icon } from './icons.js';

export const ACTIONS = [];                                   // ← единственный источник правды
try { globalThis.__noxActions = ACTIONS; } catch { /* для отладки/тестов */ }
const owners = new Map();
export function registerActions(list, owner = Symbol('act')) {
  const ids = new Set(list.map((a) => a.id)); for (let i = ACTIONS.length - 1; i >= 0; i--) if (ids.has(ACTIONS[i].id)) ACTIONS.splice(i, 1);   // повторная регистрация заменяет
  list.forEach((a) => ACTIONS.push({ group: 'Разное', ...a })); owners.set(owner, ids);
  return () => { for (let i = ACTIONS.length - 1; i >= 0; i--) if (ids.has(ACTIONS[i].id)) ACTIONS.splice(i, 1); owners.delete(owner); };
}
export const byId = (id) => ACTIONS.find((a) => a.id === id);
const avail = (a, ctx) => { try { return !a.when || a.when(ctx); } catch { return false; } };
export const labelOf = (a) => { try { return typeof a.label === 'function' ? a.label() : a.label; } catch { return a.id; } };      // label может быть функцией (динамический текст, напр. чип продолжения)

/* ---------- клавиши ---------- */
const MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || '');
const KEYNAME = { mod: MAC ? '⌘' : 'Ctrl', shift: MAC ? '⇧' : 'Shift', alt: MAC ? '⌥' : 'Alt', esc: 'Esc', escape: 'Esc', arrowdown: '↓', arrowup: '↑', arrowleft: '←', arrowright: '→', enter: '↵' };
const keyLabel = (t) => KEYNAME[t.toLowerCase()] || (t.length === 1 ? t.toUpperCase() : t);
export const kbdParts = (spec) => String(spec || '').split(' ').map((step) => step.split('+').map(keyLabel));        // 'g 1' → [['G'],['1']]
export const kbdHtml = (spec) => !spec ? '' : '<span class="kbd-g">' + kbdParts(spec).map((step) => step.map((k) => `<kbd>${k.replace(/[&<>]/g, '')}</kbd>`).join('')).join('<span class="kbd-then" aria-hidden="true">›</span>') + '</span>';
export const kbdText = (spec) => kbdParts(spec).map((s) => s.join(MAC ? '' : '+')).join(' затем ');
function hit(e, step) {
  const t = step.split('+'), key = t.pop().toLowerCase(), m = new Set(t.map((x) => x.toLowerCase()));
  if (m.has('mod') !== (e.ctrlKey || e.metaKey) || m.has('alt') !== e.altKey) return false;
  if (key !== '?' && m.has('shift') !== e.shiftKey) return false;
  if (e.altKey) { const c = e.code || ''; return /^[a-z0-9]$/.test(key) ? c === (/\d/.test(key) ? 'Digit' : 'Key') + key.toUpperCase() : e.key.toLowerCase() === key; }    // Alt на macOS меняет e.key → сверяем физическую клавишу
  return e.key.toLowerCase() === key;
}
const typing = (e) => { const t = e.target; return t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.closest?.('wa-input,wa-textarea')); };

/* ---------- нечёткий поиск (подпоследовательность) с подсветкой ---------- */
export function fuzzy(q, text) {          // → {score, idx[]} | null
  q = q.toLowerCase(); const s = text.toLowerCase(); if (!q) return { score: 0, idx: [] };
  const at = s.indexOf(q); if (at >= 0) return { score: 1000 - at * 4 - (at && s[at - 1] !== ' ' ? 40 : 0) - s.length * .1, idx: [...Array(q.length)].map((_, i) => at + i) };
  if (q.length < 3) return null;                           // 1–2 буквы: только подстрока (иначе шум)
  for (let st = s.indexOf(q[0]); st >= 0; st = s.indexOf(q[0], st + 1)) {   // подпоследовательность с зазором ≤2 символа между буквами
    const idx = [st]; let j = 1, i = st + 1, run = 1, score = 10 + (st === 0 || s[st - 1] === ' ' ? 14 : 0);
    while (j < q.length) { let k = i; while (k < s.length && k - i <= 2 && s[k] !== q[j]) k++; if (k >= s.length || s[k] !== q[j]) break; run = k === i ? run + 1 : 1; score += 10 + run * 6; idx.push(k); i = k + 1; j++; }
    if (j === q.length) return { score: score - s.length * .1, idx };
  }
  return null;
}
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export function markHtml(text, idx) {
  if (!idx.length) return esc(text); const S = new Set(idx); let out = '', open = false;
  for (let i = 0; i < text.length; i++) { const on = S.has(i); if (on !== open) { out += on ? '<mark>' : '</mark>'; open = on; } out += esc(text[i]); }
  return out + (open ? '</mark>' : '');
}

/* ---------- недавние ---------- */
const RK = 'nox.cmdk.recent';
const recent = () => { try { return JSON.parse(localStorage.getItem(RK)) || []; } catch { return []; } };
const pushRecent = (id) => { try { localStorage.setItem(RK, JSON.stringify([id, ...recent().filter((x) => x !== id)].slice(0, 5))); } catch { /* нет хранилища */ } };

/* ---------- выполнение ---------- */
export async function runAction(a, ctx = {}) { if (!a || !avail(a, ctx)) return; pushRecent(a.id); try { return await a.run(ctx); } catch (e) { console.error('action', a.id, e); } }

/* ---------- палитра ---------- */
let dlg, inp, list, items = [], sel = 0, opener = null, seq = 0;
function build() {
  dlg = document.createElement('dialog'); dlg.className = 'cmdk r4-ui'; dlg.setAttribute('aria-label', 'Палитра команд');
  dlg.innerHTML = `<div class="ck-in">${icon('search', 16)}<input id="ckq" type="text" role="combobox" aria-expanded="true" aria-controls="ckl" aria-autocomplete="list" aria-label="Команда или действие" placeholder="Команда, мир, действие…" autocomplete="off" spellcheck="false"><kbd>Esc</kbd></div>
    <div class="ck-l" id="ckl" role="listbox" aria-label="Команды"></div>
    <div class="ck-f"><span><kbd>↑</kbd><kbd>↓</kbd> выбор</span><span><kbd>↵</kbd> выполнить</span><span><kbd>?</kbd> все клавиши</span><span class="ck-n" role="status" aria-live="polite"></span></div>`;
  document.body.append(dlg); inp = dlg.querySelector('#ckq'); list = dlg.querySelector('#ckl');
  inp.addEventListener('input', () => { sel = 0; render(); });
  dlg.addEventListener('keydown', (e) => {
    const n = items.length;
    if (e.key === 'ArrowDown') { sel = n ? (sel + 1) % n : 0; mark(); e.preventDefault(); }
    else if (e.key === 'ArrowUp') { sel = n ? (sel - 1 + n) % n : 0; mark(); e.preventDefault(); }
    else if (e.key === 'Home' && e.target === inp && !inp.value) { sel = 0; mark(); e.preventDefault(); }
    else if (e.key === 'End' && e.target === inp && !inp.value) { sel = Math.max(0, n - 1); mark(); e.preventDefault(); }
    else if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); exec(sel); }
    else if (e.key === 'Tab') { e.preventDefault(); inp.focus(); }                       // фокус-ловушка: единственный фокусируемый элемент — поле; список управляется стрелками (combobox)
  });
  list.addEventListener('click', (e) => { const o = e.target.closest('[role=option]'); if (o) exec(+o.dataset.i); });
  list.addEventListener('pointermove', (e) => { const o = e.target.closest('[role=option]'); if (o && +o.dataset.i !== sel) { sel = +o.dataset.i; mark(false); } });
  dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });          // клик по подложке
  dlg.addEventListener('close', () => { try { opener?.focus?.(); } catch { /* элемент ушёл */ } });
}
function compute(q) {
  const all = ACTIONS.filter((a) => !a.menu && avail(a)); q = q.trim();
  if (!q) { const r = recent().map((id) => all.find((a) => a.id === id)).filter(Boolean); const rs = new Set(r.map((a) => a.id)); return [...r.map((a) => ({ a, g: 'Недавние' })), ...all.filter((a) => !rs.has(a.id)).map((a) => ({ a, g: a.group }))]; }
  return all.map((a) => { const f = fuzzy(q, labelOf(a)); const k = !f && fuzzy(q, [a.group, ...(a.keywords || [])].join(' ')); return f ? { a, g: a.group, f } : k ? { a, g: a.group, f: { score: k.score - 500, idx: [] } } : null; }).filter(Boolean).sort((x, y) => y.f.score - x.f.score);
}
function render() {
  const q = inp.value; const res = compute(q); items = res; let html = '', g = null, i = 0;
  for (const r of res) {
    if (!q && r.g !== g) { if (g !== null) html += '</div>'; g = r.g; html += `<div role="group" aria-label="${esc(g)}"><div class="ck-g" aria-hidden="true">${esc(g)}</div>`; }
    html += `<div class="ck-o" role="option" id="cko${i}" data-i="${i}" aria-selected="false">${r.a.icon ? icon(r.a.icon, 15) : '<span class="ck-ni"></span>'}<span class="ck-t">${r.f ? markHtml(labelOf(r.a), r.f.idx) : esc(labelOf(r.a))}</span>${q ? `<span class="ck-gl">${esc(r.a.group)}</span>` : ''}${r.a.kbd ? kbdHtml(r.a.kbd) : ''}</div>`; i++;
  }
  if (!q && g !== null) html += '</div>';
  list.innerHTML = html || '<div class="ck-none" role="presentation">Ничего не найдено. Попробуйте другое слово.</div>';
  dlg.querySelector('.ck-n').textContent = res.length ? res.length + ' действ.' : 'нет совпадений'; mark();
}
function mark(scroll = true) {
  const os = list.querySelectorAll('[role=option]'); os.forEach((o, i) => o.setAttribute('aria-selected', String(i === sel)));
  const cur = os[sel]; if (cur) { inp.setAttribute('aria-activedescendant', cur.id); if (scroll) cur.scrollIntoView({ block: 'nearest' }); } else inp.removeAttribute('aria-activedescendant');
}
function exec(i) { const r = items[i]; if (!r) return; dlg.close(); setTimeout(() => runAction(r.a, { from: 'palette' }), 0); }
export function openPalette() {
  if (!dlg) build(); if (dlg.open) return; opener = document.activeElement; helpDlg?.open && helpDlg.close();
  inp.value = ''; sel = 0; render(); dlg.showModal(); inp.focus();
}
export const isPaletteOpen = () => !!dlg?.open;

/* ---------- оверлей «?» ---------- */
let helpDlg;
export function openHelp() {
  if (dlg?.open) dlg.close();
  if (!helpDlg) { helpDlg = document.createElement('dialog'); helpDlg.className = 'cmdk cmdk-help r4-ui'; helpDlg.setAttribute('aria-label', 'Горячие клавиши'); document.body.append(helpDlg);
    helpDlg.addEventListener('click', (e) => { if (e.target === helpDlg || e.target.closest('[data-x]')) helpDlg.close(); }); helpDlg.addEventListener('close', () => { try { opener?.focus?.(); } catch { /* — */ } }); }
  else if (helpDlg.open) { helpDlg.close(); return; }
  opener = document.activeElement; const groups = new Map();
  ACTIONS.filter((a) => a.kbd && !a.menu).forEach((a) => { if (!groups.has(a.group)) groups.set(a.group, []); groups.get(a.group).push(a); });
  helpDlg.innerHTML = `<div class="ck-in"><h2 class="ck-h">Горячие клавиши</h2><button type="button" class="ck-x" data-x aria-label="Закрыть">${icon('x', 15)}</button></div>
    <div class="ck-cols" tabindex="0" role="region" aria-label="Список горячих клавиш">${[...groups].map(([g, l]) => `<section aria-label="${esc(g)}"><h3>${esc(g)}</h3><dl>${l.map((a) => `<div${avail(a) ? '' : ' class="off" title="сейчас недоступно"'}><dt>${esc(a.help || labelOf(a))}</dt><dd>${kbdHtml(a.kbd)}</dd></div>`).join('')}</dl></section>`).join('')}</div>
    <div class="ck-f"><span>Список читается из того же реестра <code>ACTIONS[]</code>, что и палитра <kbd>${KEYNAME.mod}</kbd><kbd>K</kbd></span><span class="ck-n"><kbd>?</kbd> закрыть</span></div>`;
  helpDlg.showModal(); helpDlg.querySelector('[data-x]').focus();
}

/* ---------- контекстное меню (действия с menu:'msg' и т.п.) ---------- */
let menuEl;
export function closeMenu() { menuEl?.remove(); menuEl = null; }
export function openMenu(x, y, acts, ctx = {}, returnTo = null) {
  closeMenu(); const L = acts.filter((a) => avail(a, ctx)); if (!L.length) return;
  menuEl = document.createElement('div'); menuEl.className = 'cm-menu r4-ui'; menuEl.setAttribute('role', 'menu');
  menuEl.innerHTML = L.map((a, i) => `<button type="button" role="menuitem" tabindex="${i ? -1 : 0}" data-id="${esc(a.id)}">${a.icon ? icon(a.icon, 14) : ''}<span>${esc(labelOf(a))}</span>${a.kbd ? kbdHtml(a.kbd) : ''}</button>`).join('');
  document.body.append(menuEl); const r = menuEl.getBoundingClientRect();
  menuEl.style.left = Math.max(6, Math.min(x, innerWidth - r.width - 6)) + 'px'; menuEl.style.top = Math.max(6, Math.min(y, innerHeight - r.height - 6)) + 'px';
  const bs = [...menuEl.children]; bs[0].focus();
  menuEl.addEventListener('keydown', (e) => {
    const i = bs.indexOf(document.activeElement); const go = (n) => { bs.forEach((b) => (b.tabIndex = -1)); bs[n].tabIndex = 0; bs[n].focus(); e.preventDefault(); };
    if (e.key === 'ArrowDown') go((i + 1) % bs.length); else if (e.key === 'ArrowUp') go((i - 1 + bs.length) % bs.length); else if (e.key === 'Home') go(0); else if (e.key === 'End') go(bs.length - 1);
    else if (e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); closeMenu(); returnTo?.focus?.(); }
  });
  menuEl.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; const a = byId(b.dataset.id); closeMenu(); returnTo?.focus?.(); runAction(a, ctx); });
  setTimeout(() => document.addEventListener('pointerdown', (e) => { if (menuEl && !menuEl.contains(e.target)) closeMenu(); }, { once: true, capture: true }), 0);
}

/* ---------- кнопка ← реестр: подсказка с kbd берётся из ACTIONS ---------- */
export function bindActs(root) {
  root.querySelectorAll('[data-act]').forEach((el) => { const a = byId(el.dataset.act); if (!a) return; const base = el.dataset.label || labelOf(a); el.title = a.kbd ? `${base} (${kbdText(a.kbd)})` : base; if (a.kbd && !el.hasAttribute('aria-keyshortcuts')) el.setAttribute('aria-keyshortcuts', a.kbd.split(' ')[0].replace(/mod/i, MAC ? 'Meta' : 'Control').replace(/alt/i, 'Alt').replace(/shift/i, 'Shift')); });
}

/* ---------- глобальный обработчик (capture: палитра R4 первой; старый <nox-palette> остаётся как «поиск по всему приложению») ---------- */
let installed = 0, buf = [], bufT = 0;
function onKey(e) {
  if (e.defaultPrevented || e.isComposing) return;
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === 'k') { e.preventDefault(); e.stopPropagation(); (dlg?.open ? dlg.close() : openPalette()); return; }
  if (dlg?.open || (helpDlg?.open && e.key !== '?')) return;
  const ty = typing(e);
  if (!ty && e.key === '?' && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); openHelp(); return; }
  clearTimeout(bufT); bufT = setTimeout(() => { buf = []; }, 800);
  for (const a of ACTIONS) {
    if (!a.kbd || a.menu || !avail(a)) continue; const steps = a.kbd.split(' ');
    const guarded = steps[0].includes('mod') || steps[0].includes('alt') || /^esc/i.test(steps[0]); if (ty && !guarded) continue;
    if (steps.length === 1) { if (!buf.length && hit(e, steps[0])) { e.preventDefault(); if (helpDlg?.open) helpDlg.close(); runAction(a, { from: 'key' }); buf = []; return; } }
    else if (buf.length === steps.length - 1 && buf.every((k, i) => k === steps[i].toLowerCase()) && hit(e, steps[steps.length - 1])) { e.preventDefault(); runAction(a, { from: 'key' }); buf = []; return; }
  }
  const k = e.key.toLowerCase(); buf = !ty && !buf.length && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && ACTIONS.some((a) => a.kbd?.startsWith(k + ' ')) ? [k] : [];
}
export function installCmdk() {
  if (!installed++) { addEventListener('keydown', onKey, true); offCore = registerActions([
    { id: 'ui.palette', label: 'Палитра команд', group: 'Общее', icon: 'command', kbd: 'mod+k', run: () => openPalette() },
    { id: 'ui.shortcuts', label: 'Горячие клавиши', group: 'Общее', icon: 'keyboard', kbd: '?', run: () => openHelp() },
    { id: 'ui.search', label: 'Поиск по всему приложению…', group: 'Общее', icon: 'search', keywords: ['разделы', 'память', 'файлы'], when: () => !!customElements.get('nox-palette'), run: () => document.dispatchEvent(new CustomEvent('nox:palette')) }
  ], 'cmdk-core'); }
  let done = false;
  return () => { if (done) return; done = true; if (!--installed) { removeEventListener('keydown', onKey, true); offCore?.(); } };
}
let offCore = null;
