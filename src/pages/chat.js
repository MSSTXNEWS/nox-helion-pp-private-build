/* РЕЗОНАНС — страница-обёртка над <nox-chat> (шаблон T1). Стили чата грузятся один раз.
   Дизайнер-2: переключатель компоновки A/B/C (canon.LAYOUTS, без перезагрузки и потери черновика) + хук «Как думал» (<nox-cascade>, только по событию nox:cascade с реальными стадиями). */
import '../components/nox-chat.js';
import '../components/nox-cascade.js';
import { stagesFromFrame } from '../components/nox-cascade.js';
import { LAYOUTS, getLayout, setLayout } from '../canon.js';
import { ensureD2Css } from '../worlds.js';
let css, css2;
/* Резонанс: <nox-chat> остаётся вне .kit-f (preflight набора ломает кнопки/чипы чата); колонки получают карточный скин «Затмение» (kits/ws.css .rz-kit) */
function kitSkin(el) { if (!document.querySelector('link[data-ws]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.ws = 1; l.href = new URL('../kits/ws.css', import.meta.url).href; document.head.append(l); } const apply = () => el.querySelectorAll('nox-chat .col').forEach((c) => c.classList.add('rz-kit')); new MutationObserver(apply).observe(el, { childList: true, subtree: true }); apply(); }
export function mount(el) {
  kitSkin(el);
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('../chat.css', import.meta.url).href; document.head.append(css); }
  ensureD2Css();
  if (!css2) { css2 = document.createElement('link'); css2.rel = 'stylesheet'; css2.href = new URL('../chat2.css', import.meta.url).href; document.head.append(css2); }
  el.style.overflow = 'hidden'; el.style.position = 'relative';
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
  return () => { clearInterval(tm); pac?.abort(); ac.abort(); el.style.overflow = ''; el.style.position = ''; };
}
