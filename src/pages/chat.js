/* РЕЗОНАНС — страница-обёртка над <nox-chat> (шаблон T1). Стили чата грузятся один раз.
   Дизайнер-2: переключатель компоновки A/B/C (canon.LAYOUTS, без перезагрузки и потери черновика) + хук «Как думал» (<nox-cascade>, только по событию nox:cascade с реальными стадиями). */
import '../components/nox-chat.js';
import '../components/nox-cascade.js';
import { glyph } from './nox-kit.js';
import { stagesFromFrame } from '../components/nox-cascade.js';
import { LAYOUTS, getLayout, setLayout } from '../canon.js';
import { ensureD2Css } from '../worlds.js';
let css, css2, css3;
/* Резонанс: <nox-chat> остаётся вне .kit-f (preflight набора ломает кнопки/чипы чата); колонки получают карточный скин «Затмение» (kits/ws.css .rz-kit) */
function kitSkin(el) { if (!document.querySelector('link[data-ws]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.ws = 1; l.href = new URL('../kits/ws.css', import.meta.url).href; document.head.append(l); } const apply = () => el.querySelectorAll('nox-chat .col').forEach((c) => c.classList.add('rz-kit')); new MutationObserver(apply).observe(el, { childList: true, subtree: true }); apply(); }
/* центр по ref01/31: кольцо с чёрным солнцем — сам кадр пейзажа; поверх только часы сверху и четыре быстрых начала снизу. Пока есть сообщения, скрыт. */
const EYE_Q = [['План дня', 'Составь план дня: ', 'projects'], ['Разобрать', 'Разбери этот текст и выдели главное: ', 'docs'], ['Идея', 'Помоги продумать проект: ', 'services'], ['Решение', 'Проверь моё решение, доводы за и против: ', 'decide']];
function eye(chat) {
  const box = document.createElement('div'); box.className = 'rz-eye';
  box.innerHTML = `<div class="clk gl" data-augmented-ui="${AUG}" data-noart><b></b><small></small></div><div class="starts" data-noart>${EYE_Q.map(([n, t, g]) => `<button type="button" class="go gl gl-hot" data-augmented-ui="${AUG}" data-put="${t}">${glyph(g)}<span>${n}</span></button>`).join('')}</div>`;
  box.addEventListener('click', (e) => { const b = e.target.closest('[data-put]'); const i = chat.querySelector('deep-chat')?.shadowRoot?.querySelector('#text-input'); if (!b || !i) return; i.classList.remove('text-input-placeholder'); i.textContent = b.dataset.put; i.dispatchEvent(new InputEvent('input', { bubbles: true })); i.focus(); const sel = window.getSelection(); sel.selectAllChildren(i); sel.collapseToEnd(); });
  const tick = () => {
    const sr = chat.querySelector('deep-chat')?.shadowRoot; if (sr && !sr.getElementById('rz-dc') && chat.classList.contains('rz31')) { const st = document.createElement('style'); st.id = 'rz-dc'; st.textContent = DC_CSS; sr.append(st); }
    /* h2.css красит шапку и поле из @layer с !important — перебить можно только инлайном */
    if (chat.classList.contains('rz31')) chat.querySelectorAll('.col-chat :is(.chat-h,.composer)').forEach((n) => n.style.setProperty('background', 'rgba(14,10,8,.32)', 'important'));
    if (chat.classList.contains('rz31')) chat.querySelectorAll('.rzw:not(.gl)').forEach((w) => { w.classList.add('gl'); w.setAttribute('data-augmented-ui', AUG); });
    const host = chat.classList.contains('rz31') && chat.querySelector('.col-chat .dcbox'); if (!host) box.remove(); else if (box.parentElement !== host) host.prepend(box);
    const n = new Date(); box.querySelector('b').textContent = n.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }); box.querySelector('small').textContent = n.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });
    box.classList.toggle('dim', !!chat.msgs?.length);
    const rep = chat.classList.contains('rz31') && chat.querySelector('#rzN'); if (rep) rep.closest('.rzw').hidden = /^\s*нет данных\s*$/i.test(rep.textContent); /* без датчиков пустые приборы не показываем */
  };
  tick(); const t = setInterval(tick, 700);
  return () => { clearInterval(t); box.remove(); };
}
/* материал колонок — общий src/glass.css + augmented-ui; поле ввода и пузыри deep-chat внутри его Shadow DOM делаем прозрачными */
const AUG = 'tl-clip br-clip border';
function glass() {
  for (const [id, h] of [['aug-css', '../../vendor/augmented-ui/augmented-ui.min.css'], ['gl-css', '../glass.css']]) if (!document.getElementById(id)) { const l = document.createElement('link'); l.id = id; l.rel = 'stylesheet'; l.href = new URL(h, import.meta.url).href; document.head.append(l); }
}
const DC_CSS = `#chat-view,#container,#messages{background:transparent!important}#input{background:transparent!important}#text-input-container{background:rgba(14,10,8,.42)!important;border:1px solid rgba(255,226,180,.45)!important;border-radius:0!important;color:#f1e4d0!important}.user-message-text{background:rgba(232,150,70,.36)!important;color:#fff3dc!important}.ai-message-text{background:rgba(14,10,8,.5)!important;color:#f1e4d0!important}`;
export function mount(el) {
  glass();
  kitSkin(el);
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('../chat.css', import.meta.url).href; document.head.append(css); }
  ensureD2Css();
  if (!css2) { css2 = document.createElement('link'); css2.rel = 'stylesheet'; css2.href = new URL('../chat2.css', import.meta.url).href; document.head.append(css2); }
  el.style.overflow = 'hidden'; el.style.position = 'relative'; el.dataset.noart = ''; el.classList.add('rz-host');
  if (!css3) { css3 = document.createElement('link'); css3.rel = 'stylesheet'; css3.href = new URL('../chat-rz31.css', import.meta.url).href; document.head.append(css3); }
  el.innerHTML = `<wa-split-panel class="rz-two" position="100" disabled style="height:100%"><nox-chat slot="start" style="height:100%"></nox-chat><div slot="end" class="rz-pane2" hidden></div></wa-split-panel><div class="d2-lay" data-float role="group" aria-label="Компоновка Резонанса">${LAYOUTS.map(([id, n, d]) => `<button type="button" data-l="${id}" aria-pressed="${id === getLayout()}" title="${n} — ${d}" aria-label="${n}">${id.toUpperCase()}</button>`).join('')}</div>`;
  const ac = new AbortController(), sync = () => document.querySelectorAll('.d2-lay button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.l === getLayout())));
  /* переносим переключатель в шапку чата, когда <nox-chat> её отрисует (иначе остаётся плавающим) */
  const lay = el.querySelector('.d2-lay'); let tries = 0; const tm = setInterval(() => { const st = el.querySelectorAll('nox-chat .col-h')[1]; if (st) { lay.removeAttribute('data-float'); st.style.cssText += ';display:flex;align-items:center;justify-content:space-between;gap:8px'; st.append(lay); clearInterval(tm); } else if (++tries > 40) clearInterval(tm); }, 150);
  el.querySelector('.d2-lay')?.addEventListener('click', (e) => { const b = e.target.closest('[data-l]'); if (b) { setLayout(b.dataset.l); sync(); } }, { signal: ac.signal });
  document.addEventListener('nox:layout', sync, { signal: ac.signal });
  /* «Как думал»: только реальные стадии каскада (событие nox:cascade {stages} либо {frame}); нет данных — ничего не добавляем */
  document.addEventListener('nox:cascade', (e) => {
    const st = e.detail?.stages || stagesFromFrame(e.detail?.frame); if (!st?.length) return;
    const msgs = el.querySelectorAll('nox-chat .msg.assistant'), m = msgs[msgs.length - 1]; if (!m) return;
    let c = m.querySelector('nox-cascade'); if (!c) { c = document.createElement('nox-cascade'); m.append(c); } c.stages = st;
  }, { signal: ac.signal });
  const eyeOff = eye(el.querySelector('nox-chat'));
  /* кадры старого слоя art.js в колонках не нужны */
  const calm = () => el.querySelectorAll('nox-chat :is(.rzw,.rz-ed,.rz-g,.cmd-sec):not([data-noart])').forEach((n) => { n.dataset.noart = ''; });
  const mo = new MutationObserver(calm); mo.observe(el, { childList: true, subtree: true }); ac.signal.addEventListener('abort', () => mo.disconnect()); calm();
  import('../chat-wow.js').then((m) => m.chatWow(el, el.querySelector('nox-chat'), ac.signal));
  /* P5 DEF-105: второе окно = второй <nox-chat pane="2"> в wa-split-panel; состояние экземпляра (свой диалог, свои ключи), оба работают независимо */
  const sp = el.querySelector('.rz-two'), main = el.querySelector('nox-chat'), slot2 = el.querySelector('.rz-pane2'); let pac = null;
  const setPane = (on) => { const mq = matchMedia('(min-width:900px)'); if (on && !mq.matches) { toast2('Второе окно — на экране шире 900 px'); return; }
    if (on && !slot2.querySelector('nox-chat')) { const c = document.createElement('nox-chat'); c.setAttribute('pane', '2'); c.style.height = '100%'; slot2.append(c); pac = new AbortController();
      let t = 0; const tm2 = setInterval(() => { if (c.querySelector('#feed') || ++t > 30) { clearInterval(tm2); import('../chat-wow.js').then((m) => m.chatWow(el, c, pac.signal)).catch(() => {}); } }, 100); }
    slot2.hidden = !on; sp.toggleAttribute('disabled', !on); sp.position = on ? 50 : 100; sp.classList.toggle('two', on); main.toggleAttribute('compact', on); main.querySelector('#chSplit')?.setAttribute('aria-pressed', String(on));
    if (!on) { pac?.abort(); pac = null; slot2.replaceChildren(); } };
  const toast2 = (t) => import('../kits/nox-toast.js').then((m) => m.toast(t)).catch(() => {});
  el.addEventListener('nox:pane-toggle', (e) => { if (e.target === main) setPane(slot2.hidden); }, { signal: ac.signal });
  el.addEventListener('nox:pane-close', () => setPane(false), { signal: ac.signal });
  const mq9 = matchMedia('(min-width:900px)'); mq9.addEventListener('change', () => { if (!mq9.matches && !slot2.hidden) setPane(false); }, { signal: ac.signal });
  return () => { eyeOff(); el.classList.remove('rz-host'); clearInterval(tm); pac?.abort(); ac.abort(); el.style.overflow = ''; el.style.position = ''; };
}
