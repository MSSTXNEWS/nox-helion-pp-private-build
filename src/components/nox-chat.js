/* <nox-chat> · РЕЗОНАНС по канону §10: 5 колонок — проекты | быстрые команды | чат | заготовки | виджеты (монитор «Советники»).
   Раскладка: ≥1180 px — две wa-split-panel (кластеры слева/справа тянутся); уже — лента+ввод, остальные колонки в wa-drawer.
   Образец разметки: prompt-kit / assistant-ui (React) → реализовано на web-components + Web Awesome. Markdown: marked 18 + DOMPurify 3.
   Протокол хода — из сборки web_unify: POST /api/turn (NDJSON meta/delta/level/error/done), STOP: POST /api/turn/stop, история GET /api/conv/<id>.
   ЧЕСТНО: нет сервера → OFFLINE в ленте, ничего не имитируется. «Совет» (ступень 4) шлёт mode:'council' на /api/turn (бэкенд-консилиум подключён); нет сервера → честный OFFLINE/HOLD. */
import { md, esc } from '../md.js';
import { streamTurn, stopTurn, call, poll, classify } from '../api.js';
import { WORLDS, getWorld, setWorld } from '../worlds.js';
import { NoxConsent } from './nox-consent.js';
import { icon } from '../icons.js';
import { enhanceMessage, actionBar, userHtml, installChatTools, liveIndicator, toast } from '../chat-extras.js';
import { cardify, chipsHtml } from '../cards.js';
import { StreamRenderer } from '../stream-render.js';
import { Cascade, paintCascade } from '../cascade.js';
import { followups, followupsHtml } from '../followups.js';
import { ArtifactPanel } from '../artifact-panel.js';
import { getScheme, effective, cycleScheme } from '../scheme.js';
import { registerActions, installCmdk, bindActs, openMenu, byId as actById, kbdHtml, kbdText } from '../cmdk.js';
import { linkCitations, installSrcPop } from '../r4-ui.js';
import { applyTemplate, TPL_ORDER, tplLabel } from '../templates.js';
import '../icons-extra.js';
import { ICONS } from '../icons.js';
const P = (d) => `<path stroke="none" d="M0 0h24v24H0z" fill="none" /><path d="${d}" />`;
Object.assign(ICONS, { dots: ICONS.dots || P('M5 12m-1 0a1 1 0 1 0 2 0a1 1 0 1 0 -2 0M12 12m-1 0a1 1 0 1 0 2 0a1 1 0 1 0 -2 0M19 12m-1 0a1 1 0 1 0 2 0a1 1 0 1 0 -2 0'), gauge: ICONS.gauge || P('M3 12a9 9 0 1 0 18 0a9 9 0 0 0 -18 0M12 12l3.5 -3.5M12 7v1M7 12h1M17 12h-1'), 'chevron-up': ICONS['chevron-up'] || P('M6 15l6 -6l6 6') });
import { orbSet, weightOf } from '../orb.js';
import '../sun.js';

const LS = { j(k, d) { try { return JSON.parse(localStorage.getItem(k) ?? 'null') ?? d; } catch { return d; } }, w(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } }, g(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, v); } catch { /* нет хранилища */ } } };
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 9));

/* 4 ступени глубины → mode протокола сборки (fast|auto|deep|council). Четвёртая — консилиум (бэкенд работает). */
export const DEPTHS = [
  { id: 'instant', label: 'Мгновенно', mode: 'fast',    hint: 'быстрый тир, ответ сразу' },
  { id: 'think',   label: 'Обдуманно', mode: 'auto',    hint: 'роутер выбирает сам' },
  { id: 'deep',    label: 'Глубоко',   mode: 'deep',    hint: 'основная модель, без спешки' },
  { id: 'council', label: 'Совет',     mode: 'council', hint: 'консилиум советников (волнами), свод' }
];
const LEVEL_RU = { glm: 'GLM', nox: 'NOX (ЯДРО)', fast: 'БЫСТРЫЙ' };
const levelLabel = (d) => { if (!d) return 'УРОВЕНЬ НЕ ПЕРЕДАН'; let t = d.level ? 'УРОВЕНЬ: ' + (LEVEL_RU[d.level] || String(d.level).toUpperCase()) : 'УРОВЕНЬ НЕ ПЕРЕДАН'; if (d.backend === 'core' && d.fallback) t += ' · RTE НЕДОСТУПЕН, ХОД ЧЕРЕЗ ЯДРО'; return t; };

const DENS_ICON = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 10h16M4 14h16M4 18h16"/></svg>';
const JUMP_ICON = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6"/></svg>';
const SUGGEST = [
  ['sparkles', 'Объясни со схемой', 'Почему небо голубое? Объясни просто и нарисуй схему'],
  ['layout-kanban', 'Сравни в таблице', 'Сравни Python и Rust в таблице: скорость, безопасность, порог входа'],
  ['terminal', 'Код с разбором', 'Напиши функцию на Python для чисел Фибоначчи и разбери её по шагам'],
  ['chart-line', 'Данные и график', 'Покажи на графике рост вклада 12% годовых за 10 лет']
];
const WINDOW = 60;   // сообщений в ленте за раз; выше — «Показать ранее» (и автодогрузка при прокрутке вверх)
const TEMPLATE = `
<a href="#inp" class="skip-in" id="skipIn">К вводу сообщения</a>
<div class="ch-bar" part="bar">
  <div class="ch-tg" role="group" aria-label="Колонки">
    <wa-button appearance="plain" size="s" data-tg="projects">${icon('folders', 18)}<span class="sr-only">Проекты и диалоги</span></wa-button>
    <wa-button appearance="plain" size="s" data-tg="commands">${icon('command', 18)}<span class="sr-only">Быстрые команды</span></wa-button>
    <wa-button appearance="plain" size="s" data-tg="templates">${icon('pin', 18)}<span class="sr-only">Заготовки</span></wa-button>
    <wa-button appearance="plain" size="s" data-tg="widgets">${icon('layout-dashboard', 18)}<span class="sr-only">Виджеты и советники</span></wa-button>
  </div>
</div>
<div class="ch-desk"></div>
<div class="ch-sheets"></div>`;

export class NoxChat extends HTMLElement {
  cid = ''; busy = false; ctl = null; turnId = ''; msgs = []; threads = []; draftProvider = null; ghost = ''; ghostTimer = 0; draftOffUntil = 0;
  advLog = []; cols = {};
  connectedCallback() {
    this.innerHTML = TEMPLATE; this.cid = LS.g('nox.wow.cur', '') || (LS.s('nox.wow.cur', uid()), LS.g('nox.wow.cur'));
    this.threads = LS.j('nox.chat.threads', []); if (!this.threads.find((t) => t.id === this.cid)) { this.threads.unshift({ id: this.cid, title: 'Новый диалог', project: '', ts: Date.now() }); this.#saveThreads(); }
    this.$('#skipIn').addEventListener('click', (e) => { e.preventDefault(); this.$('#inp')?.focus(); });
    this.#buildCols(); this.#layout(); this.#mq = matchMedia('(min-width:900px)'); this.#mq.addEventListener('change', () => this.#layout()); this.#mqP = matchMedia('(max-width:760px)'); this.#mqP.addEventListener('change', () => this.#layout());
    this.querySelectorAll('[data-tg]').forEach((b) => b.addEventListener('click', () => { const d = this.drawers?.[b.dataset.tg]; if (d) d.open = !d.open; else this.#flash(b.dataset.tg); }));
    this.draftProvider = (text) => this.#httpDraft(text);
    this.#onStop = () => this.stop(); document.addEventListener('nox:stop', this.#onStop);
    this.#stopPoll = [poll('/v7/health', (r) => { this.$('#wHealth')?.apply(r); }, 20000), ];
    this.#onMood = (e) => this.#mood(e.detail); document.addEventListener('nox:mood', this.#onMood); if (window.__noxMood) this.#mood(window.__noxMood);
    this.#loadConv(); this.#renderThreads(); this.#renderTpl(); this.#renderCmds(); this.#renderAdv(); installChatTools(this);
    this.#onLay = () => this.#layout(); document.addEventListener('nox:layout', this.#onLay);
    this.#initPrefs(); this.#initScroll(); this.#initR4();
  }
  #scT = 0;
  /* публичные действия для панели под сообщением (канон WEB V29.3 №02, 14–16, 18) */
  notify(t) { toast(t); }
  quote(text, pre = '') { const i = this.$('#inp'); const q = String(text).trim().split('\n').map((l) => '> ' + l).join('\n'); i.value = (i.value ? i.value.replace(/\s*$/, '\n\n') : '') + q + '\n\n' + pre; i.dispatchEvent(new Event('input')); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
  pin(i) { const m = this.msgs[i]; if (!m) return; m.pin = !m.pin; this.#cache(); const el = this.$(`#feed [data-i="${i}"]`); el?.replaceWith(this.#msgEl(m, i)); this.notify(m.pin ? 'Сообщение закреплено' : 'Закрепление снято'); }
  /* ветки (канон V29.3 №09: «edit/regenerate создаёт новую ветку, не переписывает старую; оригинал не теряется») */
  #fork(count, title) {
    if (this.busy) return null; const keep = this.msgs.slice(0, count).filter((m) => !m.pending).map((m) => ({ ...m, pin: !!m.pin })); const id = uid(); const src = this.threads.find((t) => t.id === this.cid);
    LS.w('nox.chat.msgs.' + id, keep); this.threads.unshift({ id, title: (title || 'Ветка') + ': ' + (src?.title || 'диалог').slice(0, 34), project: src?.project || '', ts: Date.now(), from: this.cid, fork: count, needCtx: keep.length > 0 }); this.#saveThreads(); this.switchThread(id); return id;
  }
  branch(i) { if (!this.msgs[i]) return null; return this.#fork(i + 1, 'Ветка'); }
  regen(i) { const u = this.msgs[i - 1]; if (this.busy || !u || u.role !== 'user') return null; const id = this.#fork(i - 1, 'Заново'); if (id) { const inp = this.$('#inp'); inp.value = u.content; this.send(); } return id; }
  editMsg(i) {
    const m = this.msgs[i]; const el = this.$(`#feed [data-i="${i}"]`); if (this.busy || !m || m.role !== 'user' || !el || el.querySelector('.ed')) return;
    const bub = el.querySelector('.bub'); const ed = document.createElement('div'); ed.className = 'ed';
    ed.innerHTML = `<textarea rows="2" aria-label="Правка сообщения"></textarea><div class="ed-r"><span class="dim">Правка создаст новую ветку — оригинал останется.</span><button type="button" class="ed-b" data-x="cancel">Отмена</button><button type="button" class="ed-b ed-ok" data-x="ok">${icon('git-fork', 14)} Отправить в новой ветке</button></div>`;
    const ta = ed.querySelector('textarea'); ta.value = m.content; bub.hidden = true; bub.after(ed); const fit = () => { ta.style.height = 'auto'; ta.style.height = Math.min(260, ta.scrollHeight) + 'px'; }; fit(); ta.addEventListener('input', fit); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length);
    const close = () => { ed.remove(); bub.hidden = false; };
    const ok = () => { const t = ta.value.trim(); if (!t) return; if (t === m.content.trim()) { close(); this.notify('Текст не изменён'); return; } const id = this.#fork(i, 'Правка'); if (id) { const inp = this.$('#inp'); inp.value = t; this.send(); } };
    ed.addEventListener('click', (e) => { const b = e.target.closest('[data-x]'); if (!b) return; b.dataset.x === 'ok' ? ok() : close(); });
    ta.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); else if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); ok(); } });
  }
  ask(text) { if (this.busy) return; const inp = this.$('#inp'); inp.value = text; inp.dispatchEvent(new Event('input')); this.send(); }
  /* варианты одного места диалога: исходник + ветки, ответвлённые на этом же сообщении */
  #variants(i) {
    const cur = this.threads.find((t) => t.id === this.cid); let key = this.cid, base = cur;
    if (cur?.from && cur.fork === i) { key = cur.from; base = this.threads.find((t) => t.id === cur.from); }
    const kids = this.threads.filter((t) => t.from === key && t.fork === i).sort((a, b) => a.ts - b.ts); const list = [...(base ? [base] : []), ...kids.filter((t) => t !== base)];
    return list.length > 1 ? list : null;
  }
  pins() { return this.msgs.map((m, i) => ({ m, i })).filter((x) => x.m.pin); }

  #onLay; #mq; #mqP; #onStop; #onMood; #stopPoll = [];
  disconnectedCallback() { this.#offR4?.(); this.#offR4 = null; document.removeEventListener('nox:stop', this.#onStop); document.removeEventListener('nox:layout', this.#onLay); document.removeEventListener('nox:mood', this.#onMood); this.#stopPoll.forEach((s) => s()); this.ctl?.abort(); }
  $(sel) { return this.querySelector(sel); }
  #flash(name) { const c = this.cols[name]; c?.animate([{ outlineColor: 'transparent' }, { outlineColor: 'var(--nox-accent)' }, { outlineColor: 'transparent' }], { duration: 700 }); }
  setDraftProvider(fn) { this.draftProvider = fn; this.ghost = ''; this.#drawGhost(); }

  /* ---------- колонки ---------- */
  #buildCols() {
    const mk = (name, title, html, extra = '') => { const s = document.createElement('section'); s.className = 'col'; s.dataset.col = name; s.setAttribute('aria-label', title); s.innerHTML = `<header class="col-h"><span class="col-t">${title}</span>${extra}</header><div class="col-b">${html}</div>`; return s; };
    this.cols.projects = mk('projects', 'Диалоги и проекты',
      `<wa-input class="srch sr-label" id="thSearch" size="s" label="Поиск по диалогам" placeholder="Поиск по диалогам" with-clear></wa-input><div id="thList" class="th-list" role="group" aria-label="Диалоги"></div>
       <div class="row"><button type="button" class="nxb sec" id="thNew">${icon('plus', 16)}<span>Новый диалог</span></button></div>
       <div class="note"><nox-state status="HOLD" reason="серверный список диалогов не подключён: показан список этого браузера; сообщения читаются с /api/conv/&lt;id&gt;" source="localStorage nox.chat.threads" label="Список"></nox-state></div>`);
    this.cols.commands = mk('commands', 'Быстрые команды', `<div id="cmdList" class="cmd-list chips" role="group" aria-label="Быстрые команды"></div><div id="cmdOut" class="cmd-out" aria-live="polite">Результат команды — здесь, в чат не попадает.</div>
       <div class="note">Или в строке ввода: <code>/status /new /clear /world /stop /export /memory</code></div>`);
    this.cols.chat = this.#buildChat();
    this.cols.templates = mk('templates', 'Заготовки', `<div class="row"><wa-input id="tplIn" class="sr-label" size="s" label="Новая заготовка" placeholder="Новая заготовка" style="flex:1;min-width:0"></wa-input><button type="button" id="tplAdd" class="nxb sec icon" aria-label="Добавить заготовку">${icon('plus', 16)}</button></div><div id="tplList" class="tpl-list"></div>
       <div class="note">Клик — вставить в ввод. Закрепить — вверх списка.</div>`);
    this.cols.widgets = mk('widgets', 'Виджеты', `
       <wa-card class="notes-w" appearance="outlined"><div slot="header" class="nt-h"><b>Заметки</b><span class="nt-n" id="ntN">0</span></div>
         <div class="nt-new"><textarea id="ntIn" rows="2" class="nt-in" placeholder="Новая заметка…" aria-label="Текст новой заметки"></textarea><button type="button" id="ntAdd" class="nt-add">Добавить лист</button></div>
         <ol id="ntList" class="nt-list" aria-label="Заметки"></ol></wa-card>
       <wa-card class="adv" appearance="outlined"><div slot="header" class="adv-h"><b>Советники</b><nox-state id="advState" status="HOLD" reason="сервер не передаёт данные о советниках в ходе (CR-043); показаны только реальные кадры хода" source="/api/turn (meta/level/done)" compact></nox-state></div>
         <div id="advHint" class="adv-hint">Подсказка: н/д</div><ol id="advLog" class="adv-log" aria-label="Журнал ходов"></ol></wa-card>
       <wa-card appearance="outlined"><div slot="header"><b>Тело NOX</b></div><nox-state id="wHealth" src="" label="/v7/health"></nox-state></wa-card>
       <wa-card appearance="outlined"><div slot="header"><b>Настроение</b></div><div id="wMood">н/д</div></wa-card>
       <wa-card appearance="outlined"><div slot="header"><b>Диалог</b></div><div id="wConv" class="mono"></div></wa-card>`);
    const wire = (c, fn) => fn(c);
    wire(this.cols.projects, (c) => { c.querySelector('#thNew').addEventListener('click', () => this.newThread()); c.querySelector('#thSearch').addEventListener('input', () => this.#renderThreads()); });
    wire(this.cols.widgets, (c) => { /* заметки: листы блокнота; общий ключ nox.notes (его читает палитра), событие nox:note-create — из любого места UI */
      const K = 'nox.notes', list = c.querySelector('#ntList'), inp = c.querySelector('#ntIn'), cnt = c.querySelector('#ntN');
      const load = () => { const a = LS.j(K, []); return Array.isArray(a) ? a : []; };
      const draw = () => { const a = load(); cnt.textContent = String(a.length); list.innerHTML = a.length ? a.slice().reverse().slice(0, 40).map((n, i) => { const k = a.length - 1 - i; return `<li class="nt-sheet" style="--rot:${((k * 7) % 5 - 2) * .35}deg"><span class="nt-hole" aria-hidden="true"></span><time>${n.ts ? new Date(n.ts).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : ''}</time><p>${esc(String(n.t))}</p><button type="button" class="nt-del" data-k="${k}" aria-label="Удалить заметку">Удалить</button></li>`; }).join('') : '<li class="nt-empty">Пока нет заметок. Напишите выше, и лист появится здесь.</li>'; };
      const add = (t) => { t = String(t || '').trim(); if (!t) return false; const a = load(); a.push({ t: t.slice(0, 2000), ts: Date.now() }); LS.w(K, a); draw(); return true; };
      c.querySelector('#ntAdd').addEventListener('click', () => { if (add(inp.value)) inp.value = ''; inp.focus(); });
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); if (add(inp.value)) inp.value = ''; } });
      list.addEventListener('click', (e) => { const b = e.target.closest('.nt-del'); if (!b) return; const a = load(); a.splice(+b.dataset.k, 1); LS.w(K, a); draw(); });
      const onNote = (e) => { add(e.detail?.text ?? e.detail); };
      document.addEventListener('nox:note-create', onNote); this.ctl?.signal?.addEventListener?.('abort', () => document.removeEventListener('nox:note-create', onNote));
      draw(); if (/[?&]note=1/.test(location.hash)) queueMicrotask(() => { inp.focus(); inp.scrollIntoView?.({ block: 'nearest' }); });
    });
    wire(this.cols.templates, (c) => { const add = () => { const i = c.querySelector('#tplIn'), v = i.value.trim(); if (!v) return; const a = LS.j('nox.chat.tpl', []); a.push({ id: uid(), text: v, pinned: false, ts: Date.now() }); LS.w('nox.chat.tpl', a); i.value = ''; this.#renderTpl(); }; c.querySelector('#tplAdd').addEventListener('click', add); c.querySelector('#tplIn').addEventListener('keydown', (e) => { if (e.key === 'Enter') add(); }); });
  }
  #layout() {
    const wide = this.#mq?.matches ?? matchMedia('(min-width:900px)').matches, desk = this.$('.ch-desk'), sh = this.$('.ch-sheets'), C = this.cols;
    this.classList.toggle('wide', wide);
    this.querySelector('.ch-tg')?.toggleAttribute('hidden', wide);
    if (wide) {
      sh.replaceChildren(); this.drawers = null;
      desk.innerHTML = `<wa-split-panel class="sp-out" position-in-pixels="${innerWidth >= 1360 ? Math.round(Math.min(460, innerWidth * .27)) : Math.round(innerWidth * .26)}" primary="start" snap="150px 168px 280px 300px 220px 270px 380px 420px 460px">
        <div slot="start" class="cluster cl-left"></div>
        <wa-split-panel slot="end" class="sp-in" position-in-pixels="${innerWidth >= 1360 ? Math.round(Math.min(500, innerWidth * .3)) : Math.round(innerWidth * .26)}" primary="end" snap="0px 236px 300px 280px 320px 440px 500px">
          <div slot="start" class="ch-mid"></div><div slot="end" class="cluster cl-right"></div></wa-split-panel></wa-split-panel>`;
      desk.querySelector('.cl-left').append(C.projects, C.commands); desk.querySelector('.ch-mid').append(C.chat); desk.querySelector('.cl-right').append(C.templates, C.widgets);
      this.#setRail?.(LS.g('nox.chat.rail', '1') !== '0'); const L = document.documentElement.dataset.noxLayout || 'a', SZ = (innerWidth < 1180 ? null : { b: [250, 250], c: [270, 290] }[L]); if (SZ) { const si = desk.querySelector('.sp-in'); desk.querySelector('.sp-out').setAttribute('position-in-pixels', SZ[0]); si.setAttribute('position-in-pixels', SZ[1]); }
      const sp = desk.querySelector('.sp-out'); sp.addEventListener('wa-reposition', () => LS.s('nox.chat.splitL', String(sp.positionInPixels || '')));
    } else {
      desk.innerHTML = '<div class="ch-mid solo"></div>'; desk.querySelector('.ch-mid').append(C.chat);
      this.drawers = {}; sh.replaceChildren();
      for (const [name, place] of [['projects', 'start'], ['commands', 'start'], ['templates', 'end'], ['widgets', 'end']]) {
        const d = document.createElement('wa-drawer'); d.placement = matchMedia('(max-width:760px)').matches ? 'bottom' : place; d.label = C[name].getAttribute('aria-label'); d.lightDismiss = true; d.className = 'ch-drawer'; d.append(C[name]); sh.append(d); this.drawers[name] = d;
      }
      sh.append(this.#menuDrawer());
    }
  }

  /* ---------- меню «⋯» (телефон): все действия шапки + панели — плитками в нижнем листе ---------- */
  #menuDr = null;
  #menuDrawer() {
    if (this.#menuDr) return this.#menuDr;
    const d = document.createElement('wa-drawer'); d.placement = 'bottom'; d.label = 'Меню чата'; d.lightDismiss = true; d.className = 'ch-drawer ch-menu';
    const T = [['ui.palette', 'command', 'Палитра команд', '#hdCmd'], ['ui.density', 'list-details', 'Плотность текста', '#hdDens'], ['ui.scheme', 'sun', 'Тема', '#hdScheme'], ['chat.artifacts', 'layout-dashboard', 'Артефакты диалога', '#hdArt'], ['', 'search', 'Поиск по диалогу', '#chFind'], ['', 'plus', 'Новый диалог', 'new'], ['', 'folders', 'Диалоги и проекты', 'projects'], ['', 'command', 'Быстрые команды', 'commands'], ['', 'pin', 'Заготовки', 'templates'], ['', 'layout-dashboard', 'Виджеты и советники', 'widgets']];
    d.innerHTML = `<div class="mn-grid">${T.map((t, i) => `<button type="button" class="mn" data-i="${i}">${icon(t[1], 20)}<span>${t[2]}</span></button>`).join('')}</div>`;
    d.addEventListener('click', (e) => { const b = e.target.closest('.mn'); if (!b) return; const t = T[+b.dataset.i]; d.open = false; setTimeout(() => { if (t[3] === 'new') this.newThread(); else if (t[3][0] === '#') this.$(t[3])?.click(); else if (this.drawers?.[t[3]]) this.drawers[t[3]].open = true; }, 120); });
    return (this.#menuDr = d);
  }
  #openMenu() { const d = this.#menuDrawer(); if (!d.isConnected) this.$('.ch-sheets')?.append(d); d.open = true; }

  /* ---------- центральная колонка ---------- */
  #buildChat() {
    const s = document.createElement('section'); s.className = 'col col-chat'; s.dataset.col = 'chat'; s.setAttribute('aria-label', 'Чат');
    s.innerHTML = `
      <header class="chat-h"><div class="chat-t"><b id="chTitle">Новый диалог</b><span class="mono dim" id="chCid"></span></div>
        <div class="chat-st"><a class="hd-orb" href="#/self" aria-label="Нокс: функциональное состояние и экран /self"><nox-life-orb data-size="sm" id="chOrb"></nox-life-orb></a><nox-state id="chSrv" status="NA" label="Ответчик" reason="ещё не было ходов"></nox-state>
        <button type="button" class="hd-btn hd-opt hd-cmd" id="hdCmd" data-act="ui.palette" aria-label="Палитра команд">${icon('command', 16)}<span class="hd-k" aria-hidden="true"></span></button>
        <button type="button" class="hd-btn hd-opt" id="hdDens" data-act="ui.density" aria-label="Плотность: компактно / просторно" title="Плотность текста">${DENS_ICON}</button>
        <button type="button" class="hd-btn hd-opt" id="hdScheme" data-act="ui.scheme" aria-label="Тема: тёмная / светлая / авто" title="Тема">${icon('sun', 17)}</button>
        <button type="button" class="hd-btn hd-opt" id="hdArt" data-act="chat.artifacts" aria-label="Панель артефактов (схемы, графики, код, таблицы, фото)" aria-pressed="false" title="Артефакты диалога">${icon('list-details', 17)}</button>
        <button type="button" class="hd-btn" id="hdNotes" aria-label="Заметки" title="Заметки">${icon('notes', 17)}<span class="hd-nt">Заметки</span></button>
        <button type="button" class="hd-btn hd-opt wide-only" id="hdRail" aria-label="Правая панель (заготовки, виджеты)" aria-pressed="true" title="Правая панель">${icon('layout-sidebar-right', 17)}</button>
        <button type="button" id="chStop" class="nxb danger sm" hidden>${icon('player-stop', 16)}<span>STOP<span class="sr-only"> — остановить ответ</span></span></button>
        <button type="button" class="hd-btn hd-more" id="hdMore" aria-haspopup="dialog" aria-label="Меню чата: команды, тема, панели" title="Меню">${icon('dots', 18)}</button></div></header>
      <div id="feed" class="feed" role="log" aria-live="off" aria-label="Лента сообщений" tabindex="-1"></div><div id="srStatus" class="sr-only" role="status" aria-live="polite" aria-atomic="true"></div>
      <button type="button" class="jump" id="jump" hidden data-act="chat.latest" aria-label="К последнему сообщению">${JUMP_ICON}<span>К последнему</span><span class="jump-n" aria-hidden="true"></span><span class="jump-k" aria-hidden="true"></span></button>
      <div class="composer">
       <div class="dock">
        <div class="inwrap">
          <div class="depth" role="group" aria-label="Глубина ответа">
            <wa-slider id="depth" min="0" max="3" step="1" value="1" label="Глубина" aria-label="Глубина ответа: 4 ступени"></wa-slider>
            <button type="button" class="chip dchip" id="depthChip" title="Глубина ответа" aria-haspopup="true" aria-expanded="false" aria-controls="depthL">${icon('gauge', 15)}<span class="dchip-t" id="depthChipT">Обдуманно</span>${icon('chevron-up', 13)}</button>
            <div class="depth-l" id="depthL" hidden>${DEPTHS.map((d, i) => `<button type="button" class="dl chip" data-i="${i}" title="${d.hint}">${d.label}${d.hold ? ' <span class="hold-dot" aria-hidden="true"></span>' : ''}</button>`).join('')}<div class="depth-note" id="depthNote" role="status"></div></div>
          </div>
          <div class="ta"><div class="ghost" id="ghost" aria-hidden="true"></div>
            <textarea id="inp" rows="1" placeholder="Сообщение…" aria-label="Сообщение"></textarea></div>
          <wa-button id="send" variant="brand" size="m" data-state="send" title="Отправить (Enter)"><span class="mph" aria-hidden="true"><span class="mph-s">${icon('send', 18)}</span><span class="mph-x">${icon('player-stop', 18)}</span></span><span class="sr-only sr-t">Отправить</span></wa-button></div>
       </div>
        <div class="in-foot"><nox-state id="draftState" status="HOLD" reason="источник подсказок (mini-nox) ещё не опрашивался" source="POST /api/draft (предложенный контракт)" label="Черновик (mini-nox)"></nox-state>
          <span class="dim" id="inHint"></span></div>
      </div>`;
    const $ = (q) => s.querySelector(q), inp = $('#inp');
    const depth = $('#depth'); depth.value = LS.g('nox.depth', '1'); this.#depthUi(+depth.value);
    depth.addEventListener('input', () => this.#depthUi(+depth.value)); depth.addEventListener('change', () => this.#depthUi(+depth.value));
    const dl = $('#depthL'), dc = $('#depthChip'), dOpen = (o) => { dl.hidden = !o; dc.setAttribute('aria-expanded', String(o)); };
    dc.addEventListener('click', () => dOpen(dl.hidden)); s.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !dl.hidden) { dOpen(false); dc.focus(); } }); document.addEventListener('pointerdown', (e) => { if (!dl.hidden && !e.composedPath().includes($('.depth'))) dOpen(false); });
    dl.addEventListener('click', (e) => { const b = e.target.closest('.dl'); if (b) { depth.value = b.dataset.i; this.#depthUi(+b.dataset.i); dOpen(false); dc.focus(); } });
    $('#hdMore').addEventListener('click', () => this.#openMenu());
    $('#send').addEventListener('click', () => (this.busy ? this.stop() : this.send())); $('#chStop').addEventListener('click', () => this.stop());
    inp.value = LS.g('nox.chat.draft', ''); this.#autosize();
    inp.addEventListener('input', () => { LS.s('nox.chat.draft', inp.value); this.#autosize(); this.ghost = ''; this.#drawGhost(); this.#scheduleGhost(); document.dispatchEvent(new CustomEvent('nox:typing')); });
    inp.addEventListener('scroll', () => { $('#ghost').scrollTop = inp.scrollTop; });
    inp.addEventListener('keydown', (e) => {
      if (e.key === 'Tab' && !e.shiftKey && this.ghost && inp.selectionStart === inp.value.length) { e.preventDefault(); inp.value += this.ghost; this.ghost = ''; this.#drawGhost(); this.#autosize(); inp.dispatchEvent(new Event('input')); return; }
      if (e.key === 'Escape' && this.ghost) { this.ghost = ''; this.#drawGhost(); return; }
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); this.send(); }
    });
    this.panel = new ArtifactPanel(s);
    $('#hdArt').addEventListener('click', () => { if (this.panel.isOpen) this.panel.close(); else { const l = this.panel.collect(); const last = l[l.length - 1]; if (last) this.panel.open(last.cb, $('#hdArt')); else this.notify('В диалоге пока нет схем, графиков, кода, таблиц или фото'); } });
    new MutationObserver(() => $('#hdArt').setAttribute('aria-pressed', String(this.panel.isOpen))).observe(this.panel.el, { attributes: true, attributeFilter: ['hidden'] });
    return s;
  }
  #depthUi(i) {
    const d = DEPTHS[i] || DEPTHS[1]; LS.s('nox.depth', String(i)); this.depth = i;
    this.querySelector('#depthL')?.style.setProperty('--i', String(i)); this.querySelectorAll('#depthL .dl').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.i === i)));
    const ct = this.querySelector('#depthChipT'); if (ct) ct.textContent = d.label; const n = this.querySelector('#depthNote'); if (n) n.innerHTML = d.hold ? `<nox-state status="HOLD" reason="${esc(d.hold)}" source="CR-021" compact></nox-state> ${esc(d.hold)}` : esc(d.hint);
  }
  #autosize() { const t = this.querySelector('#inp'); if (!t) return; t.style.height = 'auto'; t.style.height = Math.min(88, t.scrollHeight) + 'px'; this.#drawGhost(); }

  /* ---------- серый черновик + Tab (C04): механизм готов; источник — mini-nox (контракт предложен, без сервера = HOLD) ---------- */
  #drawGhost() {
    const g = this.querySelector('#ghost'), t = this.querySelector('#inp'); if (!g || !t) return;
    g.style.height = t.style.height; g.innerHTML = `<span class="gh-hidden">${esc(t.value)}</span><span class="gh-text">${esc(this.ghost)}</span>`;
    this.querySelector('#inHint').textContent = this.ghost ? 'Tab — принять подсказку' : 'Enter — отправить · Shift+Enter — перенос · / — команда';
  }
  #scheduleGhost() {
    clearTimeout(this.ghostTimer); const t = this.querySelector('#inp'); const v = t.value;
    if (v.length < 8 || v.startsWith('/') || Date.now() < this.draftOffUntil || !this.draftProvider) return;
    this.ghostTimer = setTimeout(async () => {
      if (t.value !== v) return; const st = this.querySelector('#draftState');
      try { const s = await this.draftProvider(v, this.cid); if (t.value === v && s) { this.ghost = s; this.#drawGhost(); } }
      catch (e) { this.draftOffUntil = Date.now() + 300000; st?.apply({ status: 'HOLD', reason: String(e.message || e), source: 'POST /api/draft', ts: Date.now() }); }
    }, 650);
  }
  async #httpDraft(text) {
    const r = await call('/api/draft', { method: 'POST', body: { conversation_id: this.cid, text }, timeout: 4000 }); const st = this.querySelector('#draftState');
    st?.apply(r);
    const s = r.data && typeof r.data.suggestion === 'string' ? r.data.suggestion : ''; if (r.cls.status !== 'LIVE') throw new Error(r.cls.reason || r.cls.status); return s.startsWith(text) ? s.slice(text.length) : s;
  }

  /* ---------- диалоги/история ---------- */
  #saveThreads() { LS.w('nox.chat.threads', this.threads.slice(0, 300)); }
  newThread() { if (this.busy) return; this.cid = uid(); LS.s('nox.wow.cur', this.cid); this.threads.unshift({ id: this.cid, title: 'Новый диалог', project: '', ts: Date.now() }); this.#saveThreads(); this.msgs = []; this.#renderFeed(); this.#renderThreads(); this.#head(); this.drawers?.projects && (this.drawers.projects.open = false); }
  switchThread(id) { if (this.busy || id === this.cid) return; this.cid = id; LS.s('nox.wow.cur', id); this.msgs = []; this.#renderFeed(); this.#loadConv(); this.#renderThreads(); if (this.drawers?.projects) this.drawers.projects.open = false; }
  #head() { const t = this.threads.find((x) => x.id === this.cid); this.querySelector('#chTitle').textContent = t?.title || 'Диалог'; this.querySelector('#chCid').textContent = ' · ' + this.cid.slice(0, 6); const w = this.querySelector('#wConv'); if (w) w.textContent = `id ${this.cid.slice(0, 8)}\nсообщений: ${this.msgs.length}\nглубина: ${DEPTHS[this.depth ?? 1].label}`; }
  async #loadConv() {
    this.msgs = LS.j('nox.chat.msgs.' + this.cid, []); this.#renderFeed(); this.#head();
    const r = await call('/api/conv/' + encodeURIComponent(this.cid), { timeout: 6000 }); const srv = this.querySelector('#chSrv');
    if (r.cls.status === 'LIVE' && r.data?.known) {
      this.msgs = r.data.messages.filter((m) => m.role === 'user' || m.role === 'assistant').map((m) => ({ role: m.role, content: m.content, ts: Math.round((m.ts || 0) * 1000) || Date.now(), via: m.role === 'assistant' && (m.level || m.status === 'stopped') ? levelLabel({ level: m.level, levels: m.levels, backend: m.backend }) + (m.status === 'stopped' ? ' · ОСТАНОВЛЕНО' : '') : '' }));
      this.#cache(); this.#renderFeed(); this.#head();
    } else if (r.cls.status !== 'LIVE') srv?.apply({ ...r.cls, reason: (r.cls.reason || '') + (this.msgs.length ? ' · показан кэш браузера' : '') });
  }
  #cache() { LS.w('nox.chat.msgs.' + this.cid, this.msgs.slice(-80)); const t = this.threads.find((x) => x.id === this.cid); if (t) { t.ts = Date.now(); if (t.title === 'Новый диалог' && this.msgs[0]) t.title = this.msgs[0].content.replace(/\s+/g, ' ').slice(0, 44); this.#saveThreads(); this.#renderThreads(); } }
  #renderThreads() {
    const q = (this.$('#thSearch')?.value || '').toLowerCase(), box = this.$('#thList'); if (!box) return; const groups = {};
    for (const t of this.threads) { if (q && !(t.title + ' ' + t.project).toLowerCase().includes(q)) continue; (groups[t.project || 'Без проекта'] ??= []).push(t); }
    box.innerHTML = Object.entries(groups).map(([g, a]) => `<div class="th-g">${esc(g)}</div>` + a.map((t) => `<button type="button" class="th" data-id="${t.id}" aria-current="${t.id === this.cid}"><span>${esc(t.title)}</span><time class="dim">${new Date(t.ts).toLocaleDateString('ru-RU')}</time></button>`).join('')).join('') || '<div class="dim">нет диалогов</div>';
    box.querySelectorAll('.th').forEach((b) => b.addEventListener('click', () => this.switchThread(b.dataset.id)));
  }

  /* ---------- лента ---------- */
  #win = WINDOW;
  #renderFeed(keepWin) {
    const f = this.$('#feed'); if (!f) return; if (!keepWin) this.#win = WINDOW; f.replaceChildren();
    if (!this.msgs.length) { f.append(this.#emptyEl()); this.#syncJump(); this.refreshFind?.(); return; }
    const from = Math.max(0, this.msgs.length - this.#win); if (from > 0) f.append(this.#earlierEl(from));
    for (let i = from; i < this.msgs.length; i++) f.append(this.#msgEl(this.msgs[i], i));
    const sv = LS.j('nox.chat.scroll.' + this.cid, null); this.#stick = !(sv && !sv.bottom);
    f.scrollTop = f.querySelector(':scope > .empty') ? 0 : this.#stick ? f.scrollHeight : sv.top; if (this.#goto >= 0) { const g = f.querySelector(`[data-i="${this.#goto}"]`); this.#goto = -1; if (g) { this.#stick = false; g.scrollIntoView({ block: 'center' }); } } this.#watchLast(); this.#syncJump(); this.refreshFind?.();
  }
  #emptyEl() {
    const e = document.createElement('div'); e.className = 'empty';
    e.innerHTML = `<div class="aurora" aria-hidden="true"><i></i><i></i><i></i></div><nox-sun class="hero-life" size="76" src="/v7/health"></nox-sun><h2 class="hero-t">Чем займёмся?</h2><p class="hero-s">Ответ придёт карточкой: текст, схема, таблица, код, фото — по смыслу вопроса.</p>
      <div class="sug car" role="group" aria-roledescription="карусель" aria-label="Подсказки для начала" tabindex="0">${SUGGEST.map((x, k) => `<button type="button" data-k="${k}"><b>${icon(x[0], 15)}${esc(x[1])}</b><span>${esc(x[2])}</span></button>`).join('')}</div>
      <p class="fine">Ответ — от реального ядра NOX; если связи нет, вы увидите это, а не имитацию.</p>`;
    e.querySelector('.sug').addEventListener('click', (ev) => { const b = ev.target.closest('button'); if (!b) return; const i = this.$('#inp'); i.value = SUGGEST[+b.dataset.k][2]; i.dispatchEvent(new Event('input')); i.focus(); });
    return e;
  }
  #earlierEl(from) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'cb-btn earlier'; b.textContent = `Показать ранее (${from})`; b.addEventListener('click', () => this.#loadEarlier());
    this.#io?.disconnect(); this.#io = new IntersectionObserver((en) => { if (en[0].isIntersecting) this.#loadEarlier(); }, { root: this.$('#feed'), rootMargin: '300px 0px 0px 0px' }); queueMicrotask(() => b.isConnected && this.#io.observe(b)); return b;
  }
  #io = null;
  #loadEarlier() {   /* дорисовать более старые сообщения НАД текущими, не сдвигая видимое место */
    const f = this.$('#feed'); const first = f.querySelector('.msg'); if (!first) return; const have = +first.dataset.i; if (have <= 0) return;
    const from = Math.max(0, have - WINDOW), h0 = f.scrollHeight, t0 = f.scrollTop, btn = f.querySelector('.earlier'); const frag = document.createDocumentFragment();
    for (let i = from; i < have; i++) frag.append(this.#msgEl(this.msgs[i], i));
    this.#win = this.msgs.length - from; btn?.remove(); if (from > 0) frag.prepend(this.#earlierEl(from)); f.prepend(frag); f.scrollTop = t0 + (f.scrollHeight - h0);
  }

  /* ---------- прокрутка: свободно вверх к истории; автоприлипание к низу — только если пользователь у низа ---------- */
  #stick = true; #unseen = false;
  #nearBottom() { const f = this.$('#feed'); return f.scrollHeight - f.scrollTop - f.clientHeight < 90; }
  #initScroll() {
    const f = this.$('#feed'), j = this.$('#jump'); let t = 0;
    let last = 0; f.addEventListener('scroll', () => { const top = f.scrollTop, up = top < last - 2; last = top; if (up) this.#stick = this.#nearBottom(); else if (this.#nearBottom()) this.#stick = true; if (this.#stick) { this.#unseen = false; this.#unseenN = 0; } this.#syncJump(); clearTimeout(t); t = setTimeout(() => LS.w('nox.chat.scroll.' + this.cid, { top: f.scrollTop, bottom: this.#nearBottom() }), 250); }, { passive: true });
    f.addEventListener('wheel', (e) => { if (e.deltaY < 0) this.#stick = false; }, { passive: true });          // жест вверх = «я читаю историю»: стрим не тянет вниз
    f.addEventListener('touchmove', () => { if (!this.#nearBottom()) this.#stick = false; }, { passive: true });
    f.addEventListener('keydown', (e) => { if (['PageUp', 'ArrowUp', 'Home'].includes(e.key)) this.#stick = false; });
    j.addEventListener('click', () => { this.#stick = true; this.#unseen = false; this.#unseenN = 0; f.scrollTo({ top: f.scrollHeight, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches || f.scrollHeight - f.scrollTop > 5000 ? 'auto' : 'smooth' }); });
    new ResizeObserver(() => { if (f.querySelector(':scope > .empty')) f.scrollTop = 0; else if (this.#stick) f.scrollTop = f.scrollHeight; this.#syncJump(); }).observe(f);   // ресайз окна / рост композера не теряет низ
  }
  #ro2 = null; #roEl = null; #frF = 0; #frJ = 0;
  #watchLast() { const l = this.$('#feed')?.lastElementChild; if (!l || !l.classList.contains('msg') || l === this.#roEl) return; this.#ro2 ||= new ResizeObserver(() => { const f = this.$('#feed'); if (this.#stick && f) f.scrollTop = f.scrollHeight; }); this.#ro2.disconnect(); this.#ro2.observe(l); this.#roEl = l; }
  /* R3 perf: «следовать за низом» и индикатор «К последнему» — максимум ОДИН раз за кадр (rAF). Раньше каждый кадр потока читал scrollHeight синхронно → принудительный layout на каждый delta (~40% времени потока) */
  #follow() { if (this.#frF) return; this.#frF = requestAnimationFrame(() => { this.#frF = 0; this.#watchLast(); const f = this.$('#feed'); if (!f) return; if (this.#stick) f.scrollTop = f.scrollHeight; else if (this.busy) { this.#unseen = true; this.#syncJump(); } }); }
  #syncJump() { if (this.#frJ) return; this.#frJ = requestAnimationFrame(() => { this.#frJ = 0; const j = this.$('#jump'); if (!j) return; const far = !this.#nearBottom(); j.hidden = !far; const nw = far && this.#unseen; j.classList.toggle('new', nw); const jn = j.querySelector('.jump-n'); if (jn) { const t = nw ? (this.#unseenN > 0 ? String(this.#unseenN) : '•') : ''; if (jn.textContent !== t) { jn.textContent = t; j.setAttribute('aria-label', nw ? 'К последнему сообщению' + (this.#unseenN ? ', новых: ' + this.#unseenN : ', идёт ответ') : 'К последнему сообщению'); } } const c = this.$('.composer'); if (c) { const v = (c.offsetHeight + 10) + 'px'; if (this.#jv !== v) { this.#jv = v; j.style.setProperty('--rz-jump', v); } } }); }
  #jv = ''; #unseenN = 0; #offR4 = null;
  toLatest() { this.$('#jump')?.click(); }
  /* ---------- R4: реестр действий (палитра / «?» / меню / подсказки kbd читают ОДИН массив ACTIONS) ---------- */
  #initR4() {
    const c = this, last = (role) => { for (let i = c.msgs.length - 1; i >= 0; i--) if (c.msgs[i].role === role && !c.msgs[i].pending) return i; return -1; };
    const off0 = installCmdk(); document.documentElement.dataset.contrast = LS.g('nox.contrast', '') || document.documentElement.dataset.contrast || '';
    const click = (id) => () => c.$(id)?.click();
    const A = [
      { id: 'chat.new', label: 'Новый диалог', group: 'Диалог', icon: 'plus', kbd: 'alt+n', when: () => !c.busy, run: () => { c.newThread(); c.$('#inp')?.focus(); } },
      { id: 'chat.focus', label: 'Фокус на поле ввода', group: 'Диалог', icon: 'edit', kbd: '/', run: () => c.$('#inp')?.focus() },
      { id: 'chat.stop', label: 'Остановить ответ', group: 'Диалог', icon: 'player-stop', kbd: 'alt+s', when: () => c.busy, run: () => c.stop() },
      { id: 'chat.regen', label: 'Повторить последний ответ (новая ветка)', group: 'Диалог', icon: 'refresh', kbd: 'alt+r', when: () => !c.busy && last('assistant') > 0, run: () => c.regen(last('assistant')) },
      { id: 'chat.copy', label: 'Копировать последний ответ', group: 'Диалог', icon: 'copy', kbd: 'alt+c', when: () => last('assistant') >= 0, run: async () => { try { await navigator.clipboard.writeText(c.msgs[last('assistant')].content); c.notify('Ответ скопирован'); } catch { c.notify('Не удалось скопировать (нет доступа к буферу)'); } } },
      { id: 'chat.latest', label: 'К последнему сообщению', group: 'Диалог', icon: 'arrow-down', kbd: 'alt+ArrowDown', run: () => c.toLatest() },
      { id: 'chat.artifacts', label: 'Панель артефактов', group: 'Диалог', icon: 'list-details', kbd: 'alt+a', run: click('#hdArt') },
      { id: 'chat.rail', label: 'Правая панель', group: 'Диалог', icon: 'layout-sidebar-right', kbd: 'alt+p', run: click('#hdRail') },
      ...DEPTHS.map((d, i) => ({ id: 'chat.depth.' + i, label: 'Глубина ответа: ' + d.label, group: 'Диалог', icon: 'brain', kbd: 'alt+' + (i + 1), keywords: [d.hint], run: () => { const sl = c.$('#depth'); if (sl) { sl.value = i; c.#depthUi(i); } c.notify('Глубина: ' + d.label); } })),
      ...c.#cmds().filter((x) => !['new', 'stop', 'world', 'clear'].includes(x.id)).map((x) => ({ id: 'cmd.' + x.id, label: x.label, group: 'Команды', icon: x.icon, run: async () => c.#out(await x.run()) })),
      { id: 'chat.template', label: 'Вид ответа: следующий шаблон (авто → карточки → проза)', group: 'Диалог', icon: 'bulb', kbd: 'alt+v', when: () => last('assistant') >= 0, run: () => c.cycleTemplate(last('assistant')) },
      { id: 'ui.scheme', label: 'Тема: авто → тёмная → светлая', group: 'Вид', icon: 'sun', kbd: 'alt+t', run: () => { cycleScheme(); c.notify('Тема: ' + ({ auto: 'авто', dark: 'тёмная', light: 'светлая' }[getScheme()])); } },
      { id: 'ui.density', label: 'Плотность текста: компактно ⇄ просторно', group: 'Вид', icon: 'list-details', run: click('#hdDens') },
      { id: 'ui.contrast', label: 'Контраст: обычный ⇄ высокий', group: 'Вид', icon: 'contrast', keywords: ['доступность', 'prefers-contrast'], run: () => { const r = document.documentElement, v = r.dataset.contrast === 'high' ? 'normal' : 'high'; r.dataset.contrast = v; LS.s('nox.contrast', v); c.notify('Контраст: ' + (v === 'high' ? 'высокий' : 'обычный')); } },
      ...WORLDS.map((w, k) => ({ id: 'ui.world.' + w.id, label: 'Мир: ' + w.name, group: 'Вид', icon: 'color-swatch', kbd: 'g ' + (k + 1), keywords: [w.note], run: () => setWorld(w.id) })),
      ...[0, 1, 2, 3].map((k) => ({ id: 'fu.' + (k + 1), help: 'Продолжить подсказкой №' + (k + 1) + ' под ответом', label: () => 'Продолжить: ' + (c.$(`.fu-c[data-fu="${k}"] .fu-t`)?.textContent || '…'), group: 'Продолжение', icon: 'sparkles', kbd: String(k + 1), when: () => !c.busy && !!c.$(`.fu-c[data-fu="${k}"]`), run: () => c.$(`.fu-c[data-fu="${k}"]`).click() })),
      { id: 'msg.copy', label: 'Копировать сообщение', group: 'Сообщение', icon: 'copy', menu: 'msg', run: async (x) => { try { await navigator.clipboard.writeText(c.msgs[x.i].content); c.notify('Скопировано'); } catch { c.notify('Не удалось скопировать'); } } },
      { id: 'msg.quote', label: 'Цитировать в поле ввода', group: 'Сообщение', icon: 'edit', menu: 'msg', run: (x) => c.quote(c.msgs[x.i].content) },
      { id: 'msg.edit', label: 'Править (новая ветка)', group: 'Сообщение', icon: 'pencil', menu: 'msg', when: (x) => !c.busy && c.msgs[x?.i]?.role === 'user', run: (x) => c.editMsg(x.i) },
      { id: 'msg.regen', label: 'Повторить ответ (новая ветка)', group: 'Сообщение', icon: 'refresh', menu: 'msg', when: (x) => !c.busy && c.msgs[x?.i]?.role === 'assistant' && x.i > 0, run: (x) => c.regen(x.i) },
      { id: 'msg.branch', label: 'Ветка отсюда', group: 'Сообщение', icon: 'git-fork', menu: 'msg', when: (x) => !c.busy && !!c.msgs[x?.i], run: (x) => c.branch(x.i) },
      { id: 'msg.pin', label: 'Закрепить / открепить', group: 'Сообщение', icon: 'pin', menu: 'msg', when: (x) => !!c.msgs[x?.i], run: (x) => c.pin(x.i) }
    ];
    const off1 = registerActions(A, c);
    bindActs(c); const hk = c.$('#hdCmd .hd-k'); if (hk) hk.innerHTML = kbdHtml(actById('ui.palette')?.kbd); const jk = c.$('#jump .jump-k'); if (jk) jk.innerHTML = kbdHtml(actById('chat.latest')?.kbd);
    installSrcPop(c);
    const feed = c.$('#feed'); const onCtx = (e) => {
      if (e.shiftKey || e.target.closest('a,img,input,textarea,pre,code,.src-chip,.ed') || String(getSelection?.() || '')) return; const m = e.target.closest('.msg[data-i]'); if (!m) return;
      e.preventDefault(); openMenu(e.clientX || m.getBoundingClientRect().left + 40, e.clientY || m.getBoundingClientRect().top + 24, A.filter((a) => a.menu === 'msg'), { i: +m.dataset.i }, feed);
    };
    feed.addEventListener('contextmenu', onCtx);
    this.#offR4 = () => { off0(); off1(); feed.removeEventListener('contextmenu', onCtx); };
  }
  #initPrefs() {
    const apply = () => { const sc = getScheme(); this.dataset.density = LS.g('nox.chat.density', 'compact'); this.dataset.scheme = effective(); const b = this.$('#hdScheme'); if (b) { b.title = 'Тема: ' + ({ auto: 'авто (по системе)', dark: 'тёмная', light: 'светлая' }[sc]); b.innerHTML = icon(effective() === 'light' ? 'sun' : 'moon', 17); } };
    document.addEventListener('nox:scheme', apply);
    apply();
    this.$('#hdDens').addEventListener('click', () => { LS.s('nox.chat.density', LS.g('nox.chat.density', 'compact') === 'compact' ? 'cozy' : 'compact'); apply(); this.notify('Плотность: ' + (this.dataset.density === 'compact' ? 'компактно' : 'просторно')); });
    this.$('#hdScheme').addEventListener('click', () => { cycleScheme(); apply(); this.notify('Тема: ' + { auto: 'авто (по системе)', dark: 'тёмная', light: 'светлая' }[getScheme()]); });
    const rail = this.$('#hdRail'); const setRail = (on) => { this.classList.toggle('rail-off', !on); rail.setAttribute('aria-pressed', String(on)); const si = this.$('.sp-in'); if (si) { si.setAttribute('position-in-pixels', on ? String(innerWidth >= 1360 ? Math.round(Math.min(500, innerWidth * .3)) : Math.round(innerWidth * .26)) : '0'); si.position = undefined; } };
    this.$('#hdNotes')?.addEventListener('click', () => { if (this.classList.contains('rail-off') || !this.cols?.widgets?.offsetWidth) { LS.s('nox.chat.rail','1'); setRail(true); } setTimeout(() => (this.cols?.widgets || this).querySelector?.('#ntIn')?.focus(), 80); });
    rail.addEventListener('click', () => { const on = this.classList.contains('rail-off'); LS.s('nox.chat.rail', on ? '1' : '0'); setRail(on); });
    this.#setRail = setRail; if (this.#mq?.matches) setRail(LS.g('nox.chat.rail', '1') !== '0');
  }
  #setRail = null;

  /* ---------- лента ---------- */
  #msgEl(m, i) {
    const el = document.createElement('article'); el.className = 'msg ' + m.role; el.dataset.i = i;
    if (m.pin) el.classList.add('pinned');
    if (m.role === 'user') {
      el.innerHTML = `<div class="bub">${userHtml(m.content)}</div>`; el.append(actionBar(m, i, this));
      const vr = this.#variants(i); if (vr) { const k = vr.findIndex((t) => t.id === this.cid); const bar = document.createElement('div'); bar.className = 'vr'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Варианты сообщения (ветки)');
        bar.innerHTML = `<button type="button" data-d="-1" aria-label="Предыдущий вариант" ${k <= 0 ? 'disabled' : ''}>${icon('chevron-left', 14)}</button><span>${icon('git-fork', 13)} вариант ${k + 1} / ${vr.length}</span><button type="button" data-d="1" aria-label="Следующий вариант" ${k >= vr.length - 1 ? 'disabled' : ''}>${icon('chevron-right', 14)}</button>`;
        bar.addEventListener('click', (e) => { const b = e.target.closest('[data-d]'); if (!b || b.disabled) return; const t = vr[k + +b.dataset.d]; if (t) { this.#goto = i; this.switchThread(t.id); } }); el.append(bar); }
      return el; }
    if (m.pending) el.classList.add('crown');
    el.innerHTML = `<div class="rz-av" aria-hidden="true"></div><div class="rz-main"><section class="card" data-state="${m.pending ? 'streaming' : 'done'}" aria-label="Ответ NOX">
      <header class="card-h"><span class="card-k">NOX</span><h3 class="card-t" hidden></h3><span class="card-chips"></span><button type="button" class="tpl-chip" hidden></button></header>
      <div class="casc-slot"></div><div class="card-b bub md"></div></section>
      <div class="meta"><span class="via mono">${esc(m.via || '')}</span>${m.state ? `<nox-state status="${m.state.status}" reason="${esc(m.state.reason)}" source="${esc(m.state.source || '/api/turn')}" compact></nox-state>` : ''}
      ${m.pending ? '' : `<span class="fb"><wa-button size="s" appearance="plain" data-fb="up" aria-pressed="${m.fb === 1}">${icon('thumb-up', 16)}<span class="sr-only">Хороший ответ</span></wa-button><wa-button size="s" appearance="plain" data-fb="down" aria-pressed="${m.fb === -1}">${icon('thumb-down', 16)}<span class="sr-only">Плохой ответ</span></wa-button></span>`}</div></div>`;
    this.#fillCard(el, m); if (m.cascade) paintCascade(el.querySelector('.casc-slot'), m.cascade, { live: false }); if (!m.pending) linkCitations(el);
    el.querySelectorAll('[data-fb]').forEach((b) => b.addEventListener('click', () => this.#feedback(m, b.dataset.fb === 'up' ? 1 : -1, el)));
    if (!m.pending) { el.querySelector('.rz-main').append(actionBar(m, i, this)); enhanceMessage(el, m).catch((e) => { el.dataset.enhanceError = String(e.message || e); });
      if (m.ctx) el.querySelector('.meta').insertAdjacentHTML('beforeend', '<span class="chip" title="Ветка: серверу передан сжатый контекст предыдущих реплик, т. к. у новой ветки на сервере нет истории">↳ контекст ветки передан</span>');
      if (i === this.msgs.length - 1 && m.content && !m.state?.status?.match?.(/FAIL|OFFLINE/)) { const kinds = (el.querySelector('.card')?.dataset.kinds || '').split(' ').filter(Boolean); const list = followups(m, kinds, m.turn?.done); const html = followupsHtml(list, esc);
        if (html) { const box = document.createElement('div'); box.innerHTML = html; const row = box.firstElementChild; row.addEventListener('click', (e) => { const b = e.target.closest('[data-fu]'); if (b) this.ask(list[+b.dataset.fu].text); }); el.querySelector('.rz-main').append(row); } } }
    return el;
  }
  /* текст ответа → карточка: заголовок в шапку, остальное — типизированные блоки (cards.js). Работает и на каждом кадре стрима. */
  #fillCard(el, m) {
    const card = el.querySelector('.card'), body = card.querySelector('.card-b');
    if (m.pending && !m.content) { body.innerHTML = '<div class="sk" aria-hidden="true"><i></i><i></i><i></i></div><div class="live-ind"><span class="dim think">думает</span> ' + liveIndicator(m) + '</div>'; card.dataset.bare = '1'; return; }
    body.innerHTML = md(m.content); const model = cardify(body); const t = card.querySelector('.card-t');
    t.hidden = !model.title; t.textContent = model.title; card.dataset.bare = model.title ? '0' : '1'; card.dataset.kinds = model.blocks.map((b) => b.type).filter((x) => x !== 'prose').join(' ');
    const chips = card.querySelector('.card-chips'); const kinds = [...new Set(model.blocks.map((b) => b.type).filter((x) => x !== 'prose'))];
    chips.innerHTML = chipsHtml(kinds);
    el.dataset.model = JSON.stringify(model.blocks.map((b) => b.type)); this.#tpl(el, m, true);
    return model;
  }
  async #feedback(m, v, el) {   // 👍/👎 = мгновенный сигнал обучения (канон §5): пишем локально + пробуем сервер (контракт POST /api/feedback — предложение)
    m.fb = m.fb === v ? 0 : v; const a = LS.j('nox.feedback', []); a.push({ cid: this.cid, ts: Date.now(), v: m.fb, text: (m.content || '').slice(0, 200) }); LS.w('nox.feedback', a.slice(-500)); this.#cache();
    const r = await call('/api/feedback', { method: 'POST', body: { conversation_id: this.cid, turn_id: m.turn_id || null, value: m.fb }, timeout: 4000 });
    m.state = r.cls.status === 'LIVE' ? null : { status: 'HOLD', reason: 'оценка сохранена в браузере; сервер: ' + (r.cls.reason || r.cls.status), source: '/api/feedback' };
    const ne = this.#msgEl(m, +el.dataset.i); el.replaceWith(ne); if (r.cls.status === 'LIVE' && m.fb) ne.querySelector(`[data-fb="${m.fb === 1 ? 'up' : 'down'}"]`)?.classList.add('flash-ok');   /* вспышка — только после подтверждённой квитанции (WEB 70/78) */
  }
  /* поток: ИНКРЕМЕНТАЛЬНЫЙ рендер (stream-render.js) — завершённые блоки рисуются один раз, перерисовывается только хвост; незакрытый ``` — «строящийся блок» без мерцания */
  #paint(el, m) {
    const card = el.querySelector('.card'), body = card.querySelector('.card-b');
    if (!el._sr) { body.replaceChildren(); el._sr = new StreamRenderer(body, md); card.querySelector('.live-ind')?.remove(); }
    const model = el._sr.update(m.content); const t = card.querySelector('.card-t'); t.hidden = !model.title; t.textContent = model.title; card.dataset.bare = model.title ? '0' : '1';
    this.#chips(card, model.blocks.map((b) => b.type)); this.#tpl(el, m, false);
    let li = card.querySelector(':scope > .live-ind'); if (!li) { li = document.createElement('div'); li.className = 'live-ind'; card.append(li); }
    li.innerHTML = `<span class="caret" aria-hidden="true"></span>${liveIndicator(m)}`; this.#follow();
  }
  /* шаблон карточки (templates.js): авто по форме ответа либо ручной выбор m.tpl; чип «вид» цикл auto → 5 шаблонов → проза */
  #tpl(el, m, final) {
    const card = el.querySelector('.card'); if (!card || card.dataset.bare === undefined) return; const title = card.querySelector('.card-t')?.textContent || '';
    const tpl = applyTemplate(card, { text: m.content || '', title, pref: m.tpl || 'auto', final }); const chip = card.querySelector('.tpl-chip'); if (!chip) return;
    const rich = !!tpl || (card.dataset.kinds || '').trim() || (m.content || '').length > 300; chip.hidden = !(rich && (final || m.tpl));
    chip.textContent = 'вид: ' + (m.tpl && m.tpl !== 'auto' ? tplLabel(m.tpl) : tpl ? 'авто · ' + tplLabel(tpl) : 'авто'); const why = card.dataset.tplWhy ? ' Почему: ' + card.dataset.tplWhy + '.' : ''; chip.title = why.trim(); chip.setAttribute('aria-label', 'Вид ответа: ' + chip.textContent.slice(5) + '.' + why + ' Нажмите, чтобы сменить шаблон');
    if (!chip._w) { chip._w = 1; chip.addEventListener('click', () => this.cycleTemplate(+el.dataset.i)); }
  }
  cycleTemplate(i = this.msgs.length - 1) { const m = this.msgs[i]; if (!m || m.role !== 'assistant' || m.pending) return; const o = TPL_ORDER; m.tpl = o[(o.indexOf(m.tpl || 'auto') + 1) % o.length]; this.#cache();
    const el = this.$(`#feed [data-i="${i}"]`); if (el) { this.#tpl(el, m, true); this.notify('Вид ответа: ' + tplLabel(m.tpl)); el.querySelector('.tpl-chip')?.focus(); } }
  #chips(card, types) { const kinds = [...new Set(types.filter((x) => x !== 'prose'))]; const key = kinds.join(' '); if (card.dataset.kinds === key) return; card.dataset.kinds = key; card.querySelector('.card-chips').innerHTML = chipsHtml(kinds); }   /* R3: чипы перерисовываются только при смене набора видов (раньше — на каждый кадр) */

  /* ---------- отправка / STOP ---------- */
  async send() {
    const inp = this.$('#inp'); let text = inp.value.trim(); if (!text || this.busy) return;
    if (text.startsWith('/')) { if (await this.#runSlash(text)) { inp.value = ''; LS.s('nox.chat.draft', ''); this.#autosize(); return; } }
    const d = DEPTHS[this.depth ?? 1]; this.ghost = ''; this.#drawGhost(); this.clearDraftOnSend?.(text);
    this.msgs.push({ role: 'user', content: text, ts: Date.now() }); const am = { role: 'assistant', content: '', pending: true, via: '', ts: Date.now() }; this.msgs.push(am);
    inp.value = ''; LS.s('nox.chat.draft', ''); this.#autosize(); this.#renderFeed(true); this.#stick = true; this.$('#feed').scrollTop = this.$('#feed').scrollHeight; this.#setBusy(true); this.ctl = new AbortController(); orbSet(d.hold ? 'holding' : d.mode === 'council' ? 'council' : 'thinking', d.mode === 'council' ? .5 : .3, d.hold || '');
    const el = this.$('#feed').lastElementChild; el.querySelector('.card-b')?.setAttribute('aria-busy', 'true'); let tm = 0, rf = 0, last = 0; const repaint = () => { if (tm || rf) return; /* длинный ответ: перерисовка реже (O(n²) разбор markdown) — шаг растёт с длиной, 16…450 мс */ const gap = Math.min(450, Math.max(0, am.content.length / 350)); tm = setTimeout(() => { tm = 0; rf = requestAnimationFrame(() => { rf = 0; last = performance.now(); am.pending = !am.content; if (am.content) this.#paint(el, am); }); }, Math.max(0, gap - (performance.now() - last))); };
    let level = null, meta = null; const casc = new Cascade(); const slot = el.querySelector('.casc-slot'); let cN = 0, cT = 0; const cpaint = (force) => { if (force || casc.steps.length !== cN || performance.now() - cT > 700) { cN = casc.steps.length; cT = performance.now(); paintCascade(slot, casc.snapshot(), { live: true }); } };
    const th = this.threads.find((t) => t.id === this.cid); let wire = text; if (th?.needCtx) { const dg = this.#digest(this.msgs.length - 2); if (dg) { wire = dg + text; am.ctx = true; } th.needCtx = false; this.#saveThreads(); }
    try {
      const done = await streamTurn({ cid: this.cid, message: wire, mode: d.mode, signal: this.ctl.signal,
        onMeta: (f) => { meta = f; this.turnId = f.turn_id || f.rid || this.turnId; casc.meta(f); cpaint(); if (Array.isArray(f.advisors)) { this.#adv(f.advisors); orbSet(d.hold ? 'holding' : 'council', weightOf(f.advisors.length), 'советников: ' + f.advisors.length); } }, onLevel: (lv, f) => { level = f; casc.level(lv, f); cpaint(); },
        onDelta: (t) => { if (!am.content) orbSet('speaking', .5, ''); am.content += t; casc.delta(t); cpaint(); repaint(); } });
      casc.done(done);
      am.pending = false; am.turn_id = done.turn_id || this.turnId; am.via = levelLabel({ ...(level || {}), level: done.level || level?.level, backend: done.backend, fallback: done.fallback }) + ' · ' + (d.hold ? 'СОВЕТ → ВЫПОЛНЕНО КАК ГЛУБОКО' : d.label.toUpperCase());
      if (done.nox) am.via = `${done.nox.via || ''} ${done.nox.tier || ''} ${done.nox.mode || ''}`.trim() + ' · ' + (d.hold ? 'СОВЕТ → ВЫПОЛНЕНО КАК ГЛУБОКО' : d.label.toUpperCase());
      if (d.hold) am.state = { status: 'HOLD', reason: d.hold, source: 'CR-021' };
      if (done.status === 'stopped' || done.status === 'cancelled') { am.via += ' · ОСТАНОВЛЕНО'; if (!am.content) am.content = '_Ход остановлен до первого фрагмента ответа._'; }   /* R3: настоящий сервер при отмене шлёт done.status="cancelled" (serve_web_8080.sh/_finish_json), раньше это выглядело как обычный успех с пустой карточкой */
      this.querySelector('#chSrv').apply({ status: 'LIVE', reason: '', source: '/api/turn', ts: Date.now() });
      am.turn = { mode: d.mode, depth: d.label, meta, level, done,
        advisors: (meta && Array.isArray(meta.advisors)) ? meta.advisors : (done && Array.isArray(done.advisors) ? done.advisors : null),
        summary: (done && (done.summary || done.svod || done.council_summary)) || null };
      this.#advTurn(text, am, d, done);
    } catch (e) {
      am.pending = false; const aborted = e.name === 'AbortError';
      am.content = (e.partial || am.content || '') ; am.via = aborted ? 'ОСТАНОВЛЕНО' : 'ОШИБКА';
      const net = !e.http && !aborted; am.state = { status: aborted ? 'NA' : net ? 'OFFLINE' : e.http === 503 ? 'HOLD' : 'FAIL', reason: aborted ? 'остановлено пользователем' : (net ? 'нет связи с сервером' : e.http ? 'сервер ядра пока не подключён (код ' + e.http + ')' : (e.message || 'ошибка')), source: '/api/turn' };
      if (!am.content && !aborted) am.content = '_Ответа пока нет:_ ' + am.state.reason + '. Это честный статус, ответ не имитируется.';
      am.turn = { mode: d.mode, depth: d.label, meta, level, done: null, advisors: null, summary: null, error: am.state }; if (aborted) casc.done({ status: 'cancelled' }); else casc.error(am.state.reason);
      this.querySelector('#chSrv').apply({ ...am.state, ts: Date.now() }); this.#advTurn(text, am, d, null, am.state.status); orbSet(aborted ? 'idle' : am.state.status === 'HOLD' ? 'holding' : 'error', 0, am.state.reason);
    } finally { clearTimeout(tm); cancelAnimationFrame(rf); this.#setBusy(false); if (am.via && !/ОШИБКА/.test(am.via) && am.state?.status !== 'HOLD') orbSet('idle', 0, ''); this.ctl = null; if (!this.#stick) { this.#unseenN++; this.#unseen = true; } am.cascade = casc.snapshot(); const userOpen = el.querySelector('details.casc')?.dataset.user === 'open'; const ne = this.#msgEl(am, this.msgs.indexOf(am)); el.replaceWith(ne); this.#announce(am, ne); if (userOpen) { const dd = ne.querySelector('details.casc'); if (dd) { dd.open = true; dd.dataset.user = 'open'; } } this.#cache(); this.#head(); this.#follow(); setTimeout(() => this.#follow(), 600); }
  }
  /* ветка: у сервера нет истории нового conversation_id — передаём сжатый контекст предыдущих реплик (виден по чипу под ответом; контракт /api/turn не менялся) */
  #digest(end) { const a = this.msgs.slice(0, Math.max(0, end)).filter((m) => m.content && !m.pending).slice(-6); if (!a.length) return ''; return '[Контекст: продолжение ветки диалога. Предыдущие реплики:]\n' + a.map((m) => (m.role === 'user' ? 'Пользователь: ' : 'NOX: ') + m.content.replace(/\s+/g, ' ').slice(0, 500)).join('\n') + '\n[Конец контекста. Новое сообщение пользователя:]\n'; }
  #goto = -1;
  /* a11y: лента не читается скринридером кадр за кадром (aria-live=off); по завершению хода — одно короткое объявление */
  #announce(am, ne) { const sr = this.$('#srStatus'); if (!sr) return; const st = am.state?.status, t = ne?.querySelector('.card-t')?.textContent; sr.textContent = ''; setTimeout(() => { sr.textContent = am.via?.includes('ОСТАНОВЛЕНО') ? 'Ответ остановлен.' : (st === 'FAIL' || st === 'OFFLINE') ? 'Ошибка ответа: ' + (am.state.reason || '') : 'Ответ готов' + (t ? ': ' + t : '') + '.'; }, 60); }
  #setBusy(b) { this.busy = b; this.$('#chStop').hidden = !b; const sb = this.$('#send'); sb.dataset.state = b ? 'stop' : 'send'; const st = sb.querySelector('.sr-t'); if (st) st.textContent = b ? 'Остановить' : 'Отправить'; sb.title = b ? 'Остановить ответ (' + kbdText(actById('chat.stop')?.kbd || 'alt+s') + ')' : 'Отправить (Enter)'; this.classList.toggle('busy', b); document.dispatchEvent(new CustomEvent('nox:busy', { detail: b })); }
  async stop() {
    const was = this.busy; this.ctl?.abort(); const r = await stopTurn(this.cid, this.turnId);
    document.dispatchEvent(new CustomEvent('nox:stop-done', { detail: { ok: was || (r.cls.status === 'LIVE' && r.data?.ok !== false), receipt: r.data || null } }));
    return r;
  }

  /* ---------- быстрые команды: выполняются сразу, в чат не попадают ---------- */
  #cmds() { return [
    { id: 'status', label: 'Статус тела', icon: 'heart-rate-monitor', run: async () => { const r = await call('/v7/health'); const c = r.cls; return `${c.status}${c.reason ? ' — ' + c.reason : ''} · ${c.ms ?? '—'} мс` + (r.data && typeof r.data === 'object' ? '\n' + Object.keys(r.data).slice(0, 12).join(', ') : ''); } },
    { id: 'new', label: 'Новый диалог', icon: 'plus', run: () => { this.newThread(); return 'Создан новый диалог.'; } },
    { id: 'clear', label: 'Очистить ввод', icon: 'x', run: () => { const i = this.$('#inp'); i.value = ''; LS.s('nox.chat.draft', ''); this.ghost = ''; this.#autosize(); return 'Ввод очищен.'; } },
    { id: 'world', label: 'Следующий мир', icon: 'color-swatch', run: () => { const i = WORLDS.findIndex((w) => w.id === getWorld()); const n = WORLDS[(i + 1) % WORLDS.length]; setWorld(n.id); return 'Мир: ' + n.name; } },
    { id: 'stop', label: 'STOP', icon: 'player-stop', run: async () => { await this.stop(); return 'STOP отправлен.'; } },
    { id: 'export', label: 'Экспорт диалога', icon: 'download', run: () => { const b = new Blob([JSON.stringify({ cid: this.cid, exported: new Date().toISOString(), messages: this.msgs }, null, 2)], { type: 'application/json' }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `nox-${this.cid.slice(0, 6)}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); return `Экспортировано сообщений: ${this.msgs.length}`; } },
    { id: 'exportmd', label: 'Экспорт в Markdown', icon: 'file-text', run: () => { const md = `# Диалог ${this.cid.slice(0, 6)}\n\n_Экспорт ${new Date().toISOString()}_\n\n` + this.msgs.map((m) => `## ${m.role === 'user' ? 'Вы' : 'NOX'} · ${new Date(m.ts || Date.now()).toLocaleString('ru-RU')}${m.pin ? ' · закреплено' : ''}\n\n${m.content}\n`).join('\n'); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([md], { type: 'text/markdown' })); a.download = `nox-${this.cid.slice(0, 6)}.md`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); return `Экспортировано в Markdown: ${this.msgs.length}`; } },
    { id: 'memory', label: 'К памяти', icon: 'database', run: () => { location.hash = '#/memory'; return 'Открываю «Память».'; } }
  ]; }
  #renderCmds() { const box = this.$('#cmdList'); box.innerHTML = this.#cmds().map((c) => `<button type="button" class="chip" data-cmd="${c.id}">${icon(c.icon, 15)}<span>${c.label}</span></button>`).join('');
    box.addEventListener('click', async (e) => { const b = e.target.closest('[data-cmd]'); if (b) this.#out(await this.#cmds().find((c) => c.id === b.dataset.cmd).run()); }); }
  #out(t) { const o = this.$('#cmdOut'); o.textContent = t; o.animate([{ background: 'var(--nox-accent-soft)' }, { background: 'transparent' }], { duration: 900 }); }
  async #runSlash(text) { const name = text.slice(1).split(/\s+/)[0].toLowerCase(), c = this.#cmds().find((x) => x.id === name); if (!c) { this.#out(`Команда «/${name}» не найдена. Доступны: ${this.#cmds().map((x) => '/' + x.id).join(' ')}`); if (this.drawers?.commands) this.drawers.commands.open = true; return true; } this.#out(await c.run()); return true; }

  /* ---------- заготовки ---------- */
  #renderTpl() { const box = this.$('#tplList'); let a = LS.j('nox.chat.tpl', []); a.sort((x, y) => (y.pinned - x.pinned) || (y.ts - x.ts));
    box.innerHTML = a.length ? a.map((t) => `<div class="tpl" data-id="${t.id}"><button type="button" class="tpl-use" title="Вставить в ввод">${esc(t.text)}</button><wa-button size="s" appearance="plain" data-pin aria-pressed="${!!t.pinned}">${icon('pin', 15)}<span class="sr-only">Закрепить</span></wa-button><wa-button size="s" appearance="plain" data-del>${icon('x', 15)}<span class="sr-only">Удалить</span></wa-button></div>`).join('') : '<div class="dim">Пока пусто. Добавьте свою заготовку или закрепите подсказку советников.</div>';
    box.onclick = (e) => { const row = e.target.closest('.tpl'); if (!row) return; const all = LS.j('nox.chat.tpl', []), t = all.find((x) => x.id === row.dataset.id); if (!t) return;
      if (e.target.closest('.tpl-use')) { const i = this.$('#inp'); i.value = (i.value ? i.value + '\n' : '') + t.text; i.dispatchEvent(new Event('input')); i.focus(); if (this.drawers?.templates) this.drawers.templates.open = false; }
      else if (e.target.closest('[data-pin]')) { t.pinned = !t.pinned; LS.w('nox.chat.tpl', all); this.#renderTpl(); }
      else if (e.target.closest('[data-del]')) { LS.w('nox.chat.tpl', all.filter((x) => x.id !== t.id)); this.#renderTpl(); NoxConsent.toastUndo('Заготовка удалена', async () => { LS.w('nox.chat.tpl', all); this.#renderTpl(); }); } }; }

  /* ---------- монитор «Советники»: только реальные кадры хода; нет данных → HOLD ---------- */
  #adv(list) { this.advLog.unshift({ ts: Date.now(), kind: 'советники', text: list.map((a) => a.name || a.id || String(a)).join(', ') }); this.$('#advState')?.apply({ status: 'LIVE', source: '/api/turn meta.advisors', ts: Date.now() }); this.#renderAdv(); }
  #advTurn(text, am, d, done, errStatus) { this.advLog.unshift({ ts: Date.now(), kind: errStatus ? errStatus : 'ход', text: `${d.label}: «${text.slice(0, 40)}» → ${am.via}`, prompt: text }); this.advLog = this.advLog.slice(0, 30); this.#renderAdv(); }
  #renderAdv() { const ol = this.$('#advLog'); if (!ol) return;
    ol.innerHTML = this.advLog.map((l, i) => `<li><time class="mono">${new Date(l.ts).toLocaleTimeString('ru-RU')}</time> <span class="k">${esc(l.kind)}</span> ${esc(l.text)} ${l.prompt ? `<wa-button size="s" appearance="plain" data-pin-adv="${i}">${icon('pin', 14)}<span class="sr-only">Закрепить запрос в заготовках</span></wa-button>` : ''}</li>`).join('') || '<li class="dim">Журнал пуст: ходов в этой сессии не было.</li>';
    ol.onclick = (e) => { const b = e.target.closest('[data-pin-adv]'); if (!b) return; const l = this.advLog[+b.dataset.pinAdv], a = LS.j('nox.chat.tpl', []); a.push({ id: uid(), text: l.prompt, pinned: true, ts: Date.now() }); LS.w('nox.chat.tpl', a); this.#renderTpl(); this.#out('Закреплено в заготовках.'); }; }
  #mood(r) { const el = this.$('#wMood'); if (!el) return; const d = r.data?.data;
    if (r.cls.status !== 'LIVE' || !d || !d.scene) { el.innerHTML = `н/д <nox-state status="${r.cls.status === 'LIVE' ? 'NA' : r.cls.status}" reason="${esc(r.cls.reason || 'нет данных настроения')}" source="/v7/state/mood_ui" compact></nox-state>`; return; }
    el.innerHTML = `${esc(d.label || d.mood || 'настроение')} <nox-state status="LIVE" source="/v7/state/mood_ui" compact></nox-state>`; }
}
customElements.define('nox-chat', NoxChat);
