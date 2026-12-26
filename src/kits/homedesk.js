/* W1-01 ПУЛЬС ДНЯ + W1-02 GRIDSTACK-СТОЛ главной. Готовое: Tabler table-card (tb.card) + GridStack 14 (vendor/gridstack). Только карточки поверх сцены. */
import * as tb from './tb.js';
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const day0 = new Date().setHours(0, 0, 0, 0), today = (a) => (Array.isArray(a) ? a : []).filter((x) => (x.ts || 0) >= day0);
const pulse = () => { const j = today(J('nox.journal', [])), n = today(J('nox.notes', [])), c = today(J('nox.chat.threads', [])).filter((t) => t.title !== 'Новый диалог');
  const rows = [['диалоги', c.length, 'chat'], ['заметки', n.length, 'notes'], ['действия журнала', j.length, 'journal']].filter((r) => r[1]);
  if (Date.now() < +localStorage.getItem('nox.pulse.snooze')) return '<div class="text-secondary">Пульс отложен на 4 часа.</div>';
  if (!rows.length) return '<div class="fw-medium">Пусто за сегодня</div><div class="small text-secondary">Записей в этом браузере сегодня нет — не выдумываем.</div>';
  return `<div class="list-group list-group-flush">${rows.map(([t, v, h]) => `<a class="list-group-item list-group-item-action d-flex" href="#/${h}"><span>${t}</span><b class="ms-auto num">${v}</b></a>`).join('')}</div>
    <div class="small text-secondary mt-2">Почему показано: есть локальные записи за сегодня (${esc(new Date().toLocaleDateString('ru-RU'))}). Источник — этот браузер, не сервер.</div>`; };
const esc = tb.esc, K = 'nox.home.layout', DEF = { hmCont: [0, 0, 4, 3], hmRecent: [4, 0, 4, 3], hmFav: [8, 0, 4, 3], hmDev: [0, 3, 4, 5], hmPulse: [4, 3, 4, 3], hmDay: [8, 3, 4, 3], hmAway: [4, 6, 4, 4], hmMorn: [8, 6, 4, 4], hmRem: [0, 8, 4, 7] };
export async function desk(el) {
  const g = el.querySelector('.hm-grid'); if (!g) return () => {}; await tb.ready(g); const sch = () => { g.dataset.bsTheme = (document.documentElement.dataset.noxScheme || 'day') === 'day' ? 'light' : 'dark'; }; sch(); const onS = () => sch(); document.addEventListener('nox:scheme', onS); g.classList.add('kit-t', 'kit', 'grid-stack');
  const saved = J(K, {}), cards = [...g.children]; cards.forEach((c) => { c.removeAttribute('class'); });
  const mk = (id, title, body, snooze) => { const [x, y, w, h0] = saved[id] || DEF[id], h = id === 'hmRem' ? Math.max(h0, DEF[id][3]) : h0, it = document.createElement('div'); it.className = 'grid-stack-item'; Object.assign(it.dataset, { gsId: id });
    it.setAttribute('gs-x', x); it.setAttribute('gs-y', y); it.setAttribute('gs-w', w); it.setAttribute('gs-h', h);
    const t = document.createElement('template'); t.innerHTML = tb.card(title, '', '', { actions: snooze ? '<button type="button" class="btn btn-sm" data-snooze>отложить</button>' : '' }).trim(); const c = t.content.firstElementChild, b = c.querySelector('.card-body'); typeof body === 'string' ? (b.innerHTML = body) : b.replaceChildren(...body);
    c.classList.add('h-100'); b.style.overflow = 'auto'; const w2 = document.createElement('div'); w2.className = 'grid-stack-item-content'; w2.append(c); it.append(w2); return it; };
  const parts = cards.map((c) => [c.id, c.querySelector('.hud-l')?.textContent || '', [...c.childNodes].filter((n) => !n.classList?.contains('hud-l'))]);
  g.replaceChildren(...parts.map(([id, t, b]) => mk(id, t, b)), mk('hmPulse', 'Пульс дня', pulse(), true), mk('hmAway', 'Пока вас не было', '<span class="text-secondary">…</span>'), mk('hmMorn', 'Утренний бриф', '<span class="text-secondary">…</span>'), mk('hmRem', 'Напоминания', '<span class="text-secondary">…</span>'));
  import('./presence-cards.js').then((m) => m.fill(g)).catch(() => {});
  await new Promise((ok, no) => { if (window.GridStack) return ok(); const s = document.createElement('script'); s.src = './vendor/gridstack/gridstack-all.js'; s.onload = ok; s.onerror = no; document.head.append(s); });
  if (!document.getElementById('gsCss')) { const l = document.createElement('link'); l.id = 'gsCss'; l.rel = 'stylesheet'; l.href = './vendor/gridstack/gridstack.min.css'; document.head.append(l); }
  const gs = window.GridStack.init({ column: 12, cellHeight: 50, margin: 6, float: false, handle: '.card-header', columnOpts: { breakpoints: [{ w: 700, c: 1 }] } }, g);
  gs.on('change', () => { const o = {}; gs.getGridItems().forEach((i) => { const n = i.gridstackNode; o[n.id || i.dataset.gsId] = [n.x, n.y, n.w, n.h]; }); if (gs.getColumn() === 12) localStorage.setItem(K, JSON.stringify(o)); });
  g.addEventListener('click', (e) => { if (e.target.closest('[data-snooze]')) { localStorage.setItem('nox.pulse.snooze', Date.now() + 4 * 36e5); e.target.closest('.card').querySelector('.card-body').innerHTML = pulse(); } });
  return () => { document.removeEventListener('nox:scheme', onS); gs.destroy(false); };
}
