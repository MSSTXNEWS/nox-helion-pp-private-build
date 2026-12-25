/* NOX · орб присутствия (пакет 2.5) и центр уведомлений (пакет 2.8).
   ОРБ: состояние ТОЛЬКО из GET /presence/state (спит / слушает / думает / отвечает). Нет данных → нейтральный «н/д», без анимации. Анимация — Motion (дыхание) + CSS @property свечение.
   Событие nox:presence {state} → сцена слегка приглушается при «думает» (корона не врёт: только по данным).
   ЦЕНТР УВЕДОМЛЕНИЙ: wa-drawer + бейдж-счётчик на колокольчике. Источники: /v7/state/notify (сервер), localStorage nox.journal (действия с согласием). «Доставлено» не показываем без ответа. Push скрыт без VAPID (/v7/push/vapid). */
import { call, poll } from '../api.js';
import { icon } from '../icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS = { j(k, d) { try { return JSON.parse(localStorage.getItem(k) ?? 'null') ?? d; } catch { return d; } }, w(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const MAP = { sleep: 'sleep', sleeping: 'sleep', idle: 'sleep', спит: 'sleep', listen: 'listen', listening: 'listen', слушает: 'listen', think: 'think', thinking: 'think', думает: 'think', speak: 'speak', speaking: 'speak', responding: 'speak', отвечает: 'speak' };
const RU = { sleep: 'спит', listen: 'слушает', think: 'думает', speak: 'отвечает', na: 'н/д' };

export class NoxOrb extends HTMLElement {
  connectedCallback() {
    this.setAttribute('role', 'img'); this.dataset.s = 'na'; this.innerHTML = '<span class="orb-core"></span><span class="orb-txt">н/д</span>'; this.setAttribute('aria-label', 'Присутствие: н/д'); this.title = 'Присутствие: н/д (нет данных /presence/state)';
    this.stop = poll('/presence/state', (r) => {
      const d = r.cls.status === 'LIVE' && r.data ? (r.data.data && typeof r.data.data === 'object' ? r.data.data : r.data) : null, raw = d && String(d.state ?? d.status ?? d.mode ?? '').toLowerCase(), s = MAP[raw] || 'na';
      if (this.dataset.s !== s) { this.dataset.s = s; document.dispatchEvent(new CustomEvent('nox:presence', { detail: { state: s } })); this.#pulse(s); }
      this.querySelector('.orb-txt').textContent = RU[s]; this.setAttribute('aria-label', 'Присутствие: ' + RU[s]);
      this.title = s === 'na' ? `Присутствие: н/д (${r.cls.status}: ${r.cls.reason || 'нет данных'})` : `Присутствие: ${RU[s]} · /presence/state · ${r.ms} мс`;
    }, 8000);
  }
  #pulse(s) { if (s === 'na' || matchMedia('(prefers-reduced-motion: reduce)').matches) return; const m = window.Motion; m?.animate?.(this.querySelector('.orb-core'), { scale: s === 'sleep' ? [1, .85] : [1, 1.35, 1] }, { duration: s === 'speak' ? .5 : 1.2, repeat: s === 'sleep' ? 0 : 3 }); }
  disconnectedCallback() { this.stop?.(); }
}
customElements.define('nox-orb', NoxOrb);

export class NoxNotify extends HTMLElement {
  #items = []; #seen = new Set(LS.j('nox.notify.seen', []));
  connectedCallback() {
    this.innerHTML = `<wa-drawer id="ntD" label="Центр уведомлений" placement="end" light-dismiss><div id="ntB"></div><div slot="footer" style="display:flex;gap:8px;flex-wrap:wrap"><wa-button id="ntAll" size="s" appearance="outlined">Прочитано</wa-button><wa-button size="s" href="#/events" appearance="plain" id="ntGo">Журнал событий</wa-button></div></wa-drawer>`;
    this.dr = this.querySelector('#ntD'); document.addEventListener('nox:notify', () => this.open());
    const mq = matchMedia('(max-width:759px)'), pl = () => { this.dr.placement = mq.matches ? 'bottom' : 'end'; }; pl(); mq.addEventListener('change', pl);   // F2/W8-42: на телефоне — bottom-sheet
    this.querySelector('#ntAll').addEventListener('click', () => { this.#items.forEach((i) => this.#seen.add(i.id)); LS.w('nox.notify.seen', [...this.#seen].slice(-300)); this.#draw(); });
    this.querySelector('#ntGo').addEventListener('click', () => { this.dr.open = false; });
    this.querySelector('#ntB').classList.add('kit-t', 'kit'); this.querySelector('#ntB').dataset.bsTheme = 'dark'; import('../kits/kit.js').then((k) => k.kitCss('tabler'));   // W1-07: Tabler list-group
    this.querySelector('#ntB').addEventListener('click', (e) => { if (e.target.closest('[data-unhide]')) { LS.w('nox.notify.hidden', []); this.#draw(); return; } const h = e.target.closest('[data-hide]'); if (!h) return; const id = h.dataset.hide, set = (a) => { LS.w('nox.notify.hidden', a); this.#draw(); }; set([...LS.j('nox.notify.hidden', []), id]); import('../kits/toast.js').then((m) => m.toastUndo('Уведомление скрыто', () => set(LS.j('nox.notify.hidden', []).filter((x) => x !== id)))); });
    this.stop = poll('/v7/state/notify', (r) => { this.srv = r; this.#merge(); }, 20000); addEventListener('storage', () => this.#merge()); document.addEventListener('nox:journal', () => this.#merge());
    this.vap = call('/v7/push/vapid').then((r) => { this.vapid = r.cls.status === 'LIVE'; });
  }
  #merge() {
    const r = this.srv, d = r?.cls.status === 'LIVE' ? r.data : null, arr = d ? (Array.isArray(d) ? d : d.items || d.events || d.data?.items || d.data || []) : [];
    const srv = (Array.isArray(arr) ? arr : []).map((x, i) => ({ id: 's:' + (x.id ?? x.ts ?? i), src: 'сервер', ts: x.ts ?? x.time ?? null, title: x.title ?? x.text ?? x.message ?? JSON.stringify(x).slice(0, 120), why: x.reason ?? x.why ?? '' }));
    const loc = LS.j('nox.journal', []).slice(-20).map((x) => ({ id: 'j:' + (x.ts ?? x.id), src: 'журнал', ts: x.ts ?? null, title: x.title || x.action || x.category || 'действие', why: x.preview || x.receipt || '' }));
    this.#items = [...srv, ...loc].sort((a, b) => (b.ts || 0) - (a.ts || 0)); this.#draw();
  }
  #draw() {
    const hid = LS.j('nox.notify.hidden', []), items = this.#items.filter((i) => !hid.includes(i.id)), unread = items.filter((i) => !this.#seen.has(i.id)).length, host = document.querySelector('[data-route="events"]')?.parentElement;
    if (host) { host.style.position = 'relative'; let b = host.querySelector('.nt-badge'); if (!b) { b = document.createElement('span'); b.className = 'nt-badge'; b.setAttribute('aria-live', 'polite'); host.append(b); } b.hidden = !unread; b.textContent = unread > 99 ? '99+' : unread; b.setAttribute('aria-label', unread + ' непрочитанных'); }
    const st = this.srv?.cls;
    this.querySelector('#ntB').innerHTML = `<p class="dim" style="font-size:12px"><nox-state status="${st?.status || 'NA'}" reason="${esc(st?.reason || 'ещё не опрошено')}" source="/v7/state/notify" compact></nox-state> сервер · локально журнал действий. Push: ${this.vapid ? 'доступен (VAPID)' : 'скрыт — сервер не отдаёт VAPID-ключ'}.</p>` +
      (items.length ? this.#groups(items) : '<p class="dim">Уведомлений нет.</p>') + (hid.length ? `<p class="mt-2"><button type="button" class="btn btn-sm" data-unhide="1">Вернуть скрытые (${hid.length})</button></p>` : '');
  }
  /* W8-36: группировка по дням и источнику-причине, «почему показано», возврат скрытого (обратимо только скрытие — журнал не откатывается) */
  #groups(items) {
    const day = (t) => { if (!t) return 'Без даты'; const d = new Date(t), n = new Date(), k = (x) => x.toDateString(); return k(d) === k(n) ? 'Сегодня' : k(d) === k(new Date(n - 864e5)) ? 'Вчера' : d.toLocaleDateString('ru', { day: 'numeric', month: 'long' }); }, by = {};
    items.forEach((i) => { const g = day(i.ts), s = i.src; ((by[g] ||= {})[s] ||= []).push(i); });
    const WHY = { 'сервер': 'прислано сервером в /v7/state/notify', 'журнал': 'записано журналом действий этого браузера' };
    return Object.entries(by).map(([g, srcs]) => `<h3 class="h5 mt-3 mb-1">${esc(g)}</h3>` + Object.entries(srcs).map(([sr, arr]) => `<div class="small text-secondary mb-1" style="font-weight:600">${esc(sr)} · ${arr.length}</div><div class="list-group list-group-flush mb-2" role="list">${arr.map((i) => `<div role="listitem" class="list-group-item d-flex align-items-start gap-2 ${this.#seen.has(i.id) ? '' : 'border-start border-warning border-3'}"><div class="min-w-0"><div class="fw-medium">${esc(i.title)}</div><div class="small text-secondary">${i.ts ? new Date(i.ts).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' }) : 'время н/д'} · показано: ${esc(WHY[i.src] || i.src)}</div><div class="small text-secondary">причина: ${esc(String(i.why || 'источник причину не указал'))}</div></div><button type="button" class="btn btn-sm ms-auto" data-hide="${esc(i.id)}">скрыть</button></div>`).join('')}</div>`).join('')).join('');
  }
  open() { this.#merge(); this.dr.open = true; }
  disconnectedCallback() { this.stop?.(); }
}
customElements.define('nox-notify', NoxNotify);
