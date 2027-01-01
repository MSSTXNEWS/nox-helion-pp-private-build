/* <nox-chat> · РЕЗОНАНС по канону §10: 5 колонок — проекты | быстрые команды | чат | заготовки | виджеты (монитор «Советники»).
   Раскладка: ≥1180 px — две wa-split-panel (кластеры слева/справа тянутся); уже — лента+ввод, остальные колонки в wa-drawer.
   Образец разметки: prompt-kit / assistant-ui (React) → реализовано на web-components + Web Awesome. Markdown: marked 18 + DOMPurify 3.
   Протокол хода — из сборки web_unify: POST /api/turn (NDJSON meta/delta/level/error/done), STOP: POST /api/turn/stop, история GET /api/conv/<id>.
   ЧЕСТНО: нет сервера → OFFLINE в ленте, ничего не имитируется. «Совет» (ступень 4) шлёт mode:'council' на /api/turn (бэкенд-консилиум подключён); нет сервера → честный OFFLINE/HOLD. */
import { need } from '../lib/need.js';
import { why as errWhy } from '../ai.js';
import { mountVList } from '../kits/vlist.js';   /* P4 DEF-107 */
import { marked } from '../../vendor/marked.esm.js';
import './nox-suggest.js';
import '../../vendor/katex/katex.min.js';                 // формулы в ответах (KaTeX, MIT)
import hljs from '../../vendor/hljs/hljs.mjs';          // подсветка кода в ответах (highlight.js, BSD-3)
import '../../vendor/deep-chat/deepChat.bundle.js';
import './nox-cascade.js';
import { createStore } from '../cards/protocol.js';
import { renderCard, renderNext } from '../cards/ui-cards.js';
import { traceFromTurn } from './nox-cascade.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { streamTurn, stopTurn, call, poll, classify } from '../api.js';
import { WORLDS, getWorld, setWorld } from '../worlds.js';
import { NoxConsent } from './nox-consent.js';
import { icon } from '../icons.js';
import { glyph } from '../pages/nox-kit.js';
import { orb } from '../consilium/cloud.js';
import { mountGlobe } from './rz-globe.js';
/* свои значки быстрых команд (палитра nox-kit) */
const CMD_G = { status: 'status', new: 'chat', clear: 'cmdX', stop: 'cmdStop', export: 'cmdDown', exportmd: 'docs', compact: 'cmdFold', summary: 'notes', pins: 'favorites', find: 'cmdFind', top: 'cmdUp', bottom: 'cmdBottom', live: 'status', cores: 'brain', models: 'consilium', ctx: 'memory', idle: 'history', ledger: 'journal', ping: 'voice', memory: 'memory', council: 'consilium', board: 'board', journal: 'journal', hw: 'widgets', world: 'services', layout: 'studios', focus: 'cmdFind', help: 'books' };
const cmdGlyph = (id) => glyph(CMD_G[id] || 'chat');
import { enhanceMessage, actionBar, userHtml, installChatTools, liveIndicator, toast } from '../chat-extras.js';

marked.setOptions({ gfm: true, breaks: true });
DOMPurify.addHook('afterSanitizeAttributes', (n) => { if (n.tagName === 'A') { n.setAttribute('target', '_blank'); n.setAttribute('rel', 'noopener noreferrer'); } });
const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS = { j(k, d) { try { return JSON.parse(localStorage.getItem(k) ?? 'null') ?? d; } catch { return d; } }, w(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } }, g(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, v); } catch { /* нет хранилища */ } } };
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 9));

/* 4 ступени глубины → mode протокола сборки (fast|auto|deep|council). Четвёртая — консилиум (бэкенд работает). */
export const DEPTHS = [
  { id: 'instant', label: 'Мгновенно', mode: 'fast',    hint: 'быстрый тир, ответ сразу' },
  { id: 'think',   label: 'Обдуманно', mode: 'auto',    hint: 'роутер выбирает сам' },
  { id: 'deep',    label: 'Глубоко',   mode: 'deep',    hint: 'основная модель, без спешки' },
  { id: 'council', label: 'Совет',     mode: 'council', hint: 'консилиум советников (волнами), свод' }
];
const RU = { status: 'Статус', new: 'Новый', clear: 'Очистить', world: 'Мир', stop: 'Стоп', export: 'Экспорт', exportmd: 'В Markdown', memory: 'Память', live: 'Сигналы', cores: 'Ядра', models: 'Модели', ctx: 'Контекст', idle: 'Простой', ledger: 'Журнал', ping: 'Пинг', compact: 'Сжать', summary: 'Свод', pins: 'Закрепы', find: 'Поиск', top: 'В начало', bottom: 'В конец', layout: 'Раскладка', focus: 'Фокус', council: 'Консилиум', board: 'Доска', journal: 'События', hw: 'Железо', help: 'Список' };
const LEVEL_RU = { glm: 'GLM', nox: 'NOX (ЯДРО)', fast: 'БЫСТРЫЙ' };
const levelLabel = (d) => { if (!d) return 'УРОВЕНЬ НЕ ПЕРЕДАН'; let t = d.level ? 'УРОВЕНЬ: ' + (LEVEL_RU[d.level] || String(d.level).toUpperCase()) : 'УРОВЕНЬ НЕ ПЕРЕДАН'; if (d.backend === 'core' && d.fallback) t += ' · RTE НЕДОСТУПЕН, ХОД ЧЕРЕЗ ЯДРО'; return t; };

const TEMPLATE = `
<div class="ch-bar" part="bar">
  <div class="ch-tg" role="group" aria-label="Колонки">
    <wa-button appearance="plain" size="s" data-tg="projects" aria-label="Проекты и диалоги">${icon('folders', 18)}</wa-button>
    <wa-button appearance="plain" size="s" data-tg="commands" aria-label="Быстрые команды">${icon('command', 18)}</wa-button>
    <wa-button appearance="plain" size="s" data-tg="templates" aria-label="Советник">${icon('pin', 18)}</wa-button>
    <wa-button appearance="plain" size="s" data-tg="widgets" aria-label="Заметки и пульт">${icon('layout-dashboard', 18)}</wa-button>
  </div>
</div>
<div class="ch-desk"></div>
<div class="ch-sheets"></div>`;

export class NoxChat extends HTMLElement {
  cid = ''; busy = false; ctl = null; turnId = ''; msgs = []; threads = []; draftProvider = null; ghost = ''; ghostTimer = 0; draftOffUntil = 0;
  advLog = []; cols = {};
  /* P5 DEF-105: состояние ЭКЗЕМПЛЯРА. Атрибут pane="2" = второе окно (только лента+ввод, свои ключи localStorage, свой диалог); compact = раскладка «узко» при половине ширины. */
  static observedAttributes = ['compact'];
  attributeChangedCallback() { if (this.isConnected && this.#mq) this.#layout(); }
  get pane() { return this.getAttribute('pane') || ''; }
  #k(base) { return this.pane ? base + '.' + this.pane : base; }
  connectedCallback() {
    this.innerHTML = TEMPLATE; this.cid = LS.g(this.#k('nox.wow.cur'), '') || (LS.s(this.#k('nox.wow.cur'), uid()), LS.g(this.#k('nox.wow.cur')));
    this.threads = LS.j('nox.chat.threads', []); if (this.pane) this.classList.add('is-pane'); if (!this.threads.find((t) => t.id === this.cid)) { this.threads.unshift({ id: this.cid, title: 'Новый диалог', project: '', ts: Date.now() }); this.#saveThreads(); }
    this.#buildCols(); this.#layout(); this.#mq = matchMedia('(min-width:1180px)'); this.#mq.addEventListener('change', () => this.#layout());
    this.querySelectorAll('[data-tg]').forEach((b) => b.addEventListener('click', () => { const d = this.drawers?.[b.dataset.tg]; if (d) d.open = !d.open; else this.#flash(b.dataset.tg); }));
    this.draftProvider = (text) => this.#httpDraft(text);
    this.#onStop = () => this.stop(); document.addEventListener('nox:stop', this.#onStop);
    this.#stopPoll = []; if (!this.pane) this.#mountPult();
    this.#onMood = (e) => this.#mood(e.detail); document.addEventListener('nox:mood', this.#onMood); if (window.__noxMood) this.#mood(window.__noxMood);
    this.#loadConv(); this.#renderThreads(); if (!this.pane) { this.#renderTpl(); this.#renderCmds(); this.#renderAdv(); } installChatTools(this);
    this.#onLay = () => this.#layout(); document.addEventListener('nox:layout', this.#onLay);
    this.$('#feed').addEventListener('scroll', () => { clearTimeout(this.#scT); this.#scT = setTimeout(() => { const f = this.$('#feed'); LS.w('nox.chat.scroll.' + this.cid, { top: f.scrollTop, bottom: f.scrollHeight - f.scrollTop - f.clientHeight < 60 }); }, 250); }, { passive: true });
  }
  #scT = 0; #pultAc = null;
  /* блокнот: готовый Tiptap 3 из vendor (как в «Редакторе»), HTML в localStorage nox.chat.notes.html */
  #mountNotes(c) { const host = c.querySelector('#ntHost'), inf = c.querySelector('#ntInfo'), bar = c.querySelector('#ntBar');
    import('../../vendor/tiptap/tiptap.js').then(({ Editor, StarterKit, Placeholder, TaskList, TaskItem, Highlight }) => {
      host.textContent = ''; let t = 0; const old = LS.g('nox.chat.notes', ''); const init = LS.g('nox.chat.notes.html', '') || (old ? '<p>' + esc(old).replace(/\n/g, '</p><p>') + '</p>' : '');
      const ed = new Editor({ element: host, extensions: [StarterKit, Placeholder.configure({ placeholder: 'Заметки…' }), TaskList, TaskItem.configure({ nested: true }), Highlight], content: init, editorProps: { attributes: { class: 'ed-prose rz-prose', 'aria-label': 'Блокнот заметок' } },
        onUpdate: () => { clearTimeout(t); t = setTimeout(() => { LS.s('nox.chat.notes.html', ed.getHTML()); const n = ed.getText().trim(); inf.textContent = (n ? n.length + ' симв. · ' : '') + 'Tiptap · локально'; }, 300); document.dispatchEvent(new CustomEvent('nox:typing')); },
        onSelectionUpdate: () => mark(), onTransaction: () => mark() });
      const act = { bold: (x) => x.toggleBold(), italic: (x) => x.toggleItalic(), heading: (x) => x.toggleHeading({ level: 3 }), bulletList: (x) => x.toggleBulletList(), taskList: (x) => x.toggleTaskList(), highlight: (x) => x.toggleHighlight() };
      const mark = () => bar.querySelectorAll('[data-t]').forEach((b) => b.setAttribute('aria-pressed', String(ed.isActive(b.dataset.t))));
      bar.addEventListener('click', (e) => { const b = e.target.closest('[data-t]'); if (b) act[b.dataset.t](ed.chain().focus()).run(); });
      this.notesEd = ed;
    }).catch((e) => { host.textContent = 'Редактор не загрузился: ' + (e.message || e); });
  }
  #mountPult() { const host = this.cols.widgets?.querySelector('#pultHost'); if (!host) return; this.#pultAc = new AbortController(); import('../ds2/pult-rz.js').then((m) => m.mountResonancePult(host, this.#pultAc.signal)).catch((e) => { host.textContent = 'Пульт не загрузился: ' + (e.message || e); }); }
  /** слэш-команды для советника (единый источник с кнопками колонки 2) */
  slashList() { return this.#cmds().map((c) => ['/' + c.id, c.label]); }
  /** ghost-черновик советника: хвост, который Tab допишет в поле; пусто — снять */
  setSuggestGhost(s) { const t = this.$('#inp'); if (!t) return; s = s || ''; if (s === this.ghost) return; if (this.ghost && this.ghostFrom === 'draft' && s) return; this.ghost = s; this.ghostFrom = s ? 'suggest' : ''; this.#drawGhost(); }
  /* публичные действия для панели под сообщением (канон WEB V29.3 №02, 14–16, 18) */
  notify(t) { toast(t); }
  quote(text, pre = '') { const i = this.$('#inp'); const q = String(text).trim().split('\n').map((l) => '> ' + l).join('\n'); i.value = (i.value ? i.value.replace(/\s*$/, '\n\n') : '') + q + '\n\n' + pre; i.dispatchEvent(new Event('input')); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }
  pin(i) { const m = this.msgs[i]; if (!m) return; m.pin = !m.pin; this.#cache(); const el = this.$(`#feed [data-i="${i}"]`); el?.replaceWith(this.#msgEl(m, i)); this.notify(m.pin ? 'Сообщение закреплено' : 'Закрепление снято'); }
  branch(i) { if (this.busy || !this.msgs[i]) return null; const keep = this.msgs.slice(0, i + 1).map((m) => ({ ...m, pin: !!m.pin })); const id = uid(); const src = this.threads.find((t) => t.id === this.cid); LS.w('nox.chat.msgs.' + id, keep); this.threads.unshift({ id, title: 'Ветка: ' + (src?.title || 'диалог').slice(0, 36), project: src?.project || '', ts: Date.now(), from: this.cid }); this.#saveThreads(); this.switchThread(id); return id; }
  pins() { return this.msgs.map((m, i) => ({ m, i })).filter((x) => x.m.pin); }

  #onLay; #mq; #onStop; #onMood; #stopPoll = [];
  disconnectedCallback() { this.#pultAc?.abort(); document.removeEventListener('nox:stop', this.#onStop); document.removeEventListener('nox:layout', this.#onLay); document.removeEventListener('nox:mood', this.#onMood); this.#stopPoll.forEach((s) => s()); this.ctl?.abort(); }
  $(sel) { return this.querySelector(sel); }
  #flash(name) { const c = this.cols[name]; c?.animate([{ outlineColor: 'transparent' }, { outlineColor: 'var(--nox-accent)' }, { outlineColor: 'transparent' }], { duration: 700 }); }
  setDraftProvider(fn) { this.draftProvider = fn; this.ghost = ''; this.#drawGhost(); }

  /* ---------- колонки ---------- */
  #buildCols() {
    const mk = (name, title, html, extra = '') => { const s = document.createElement('section'); s.className = 'col'; s.dataset.noart = ''; s.dataset.col = name; s.setAttribute('aria-label', title); s.innerHTML = `<header class="col-h"><span class="col-t">${title}</span>${extra}</header><div class="col-b">${html}</div>`; return s; };
    if (this.pane) { this.cols.chat = this.#buildChat(); return; }
    this.cols.projects = mk('projects', 'Диалоги и проекты',
      `<wa-input class="srch sr-label" id="thSearch" size="s" label="Поиск по диалогам" placeholder="Поиск по диалогам" with-clear></wa-input><div id="thList" class="th-list" role="group" aria-label="Диалоги"></div>
       <div class="row"><wa-button size="s" id="thNew" variant="brand" appearance="outlined"><span slot="start">${icon('plus', 16)}</span>Новый диалог</wa-button></div>
       <div class="note"><nox-state status="HOLD" reason="серверный список диалогов не подключён: показан список этого браузера; сообщения читаются с /api/conv/&lt;id&gt;" source="localStorage nox.chat.threads" label="Список"></nox-state></div>`);
    this.cols.commands = mk('commands', 'Быстрые команды', `<div id="cmdList" class="cmd-list" role="group" aria-label="Быстрые команды: выполняются сразу, в чат не попадают"></div><div id="cmdOut" class="cmd-out" aria-live="polite">Результат команды — здесь, в чат не попадает.</div>`);
    this.cols.chat = this.#buildChat();
    this.cols.templates = mk('templates', 'Заготовки', `<div class="row rz-add"><wa-input id="tplIn" class="sr-label" size="s" label="Новая заготовка" placeholder="Своя фраза"></wa-input><wa-button id="tplAdd" size="s" appearance="outlined" aria-label="Добавить заготовку">${icon('plus', 16)}</wa-button></div><div id="tplList" class="tpl-list"></div><section class="rzw"><header><b>Советник по чату</b><kbd>Tab</kbd></header><div class="rzw-b"><div id="rzTips" class="rz-tips"><small class="dim">напишите в чат — предложу продолжение</small></div></div></section><details class="rzw" open><summary><b>Заготовки</b></summary><div class="rzw-b"><div id="rzAdvise"></div></div></details>`);
    const card = (t, st, body) => `<section class="rzw"><header><b>${t}</b>${st}</header><div class="rzw-b">${body}</div></section>`;
    this.cols.widgets = mk('widgets', 'Виджеты',
      card('Мир', '', '<div class="rz-globe" id="rzGlobe" role="img" aria-label="Глобус"></div>') +
      card('Ядро', '', '<span id="rzBody">проверяю…</span> · <span class="mono" id="rzDlg">—</span><nox-state id="advState" hidden></nox-state><div id="advHint" hidden></div><ol id="advLog" hidden></ol><span id="rzMood" hidden></span>') +
      card('Блокнот', '<span class="mono dim" id="ntInfo"></span>', '<div class="rz-tb" id="ntBar" role="toolbar" aria-label="Форматирование"><button type="button" data-t="bold" aria-label="Жирный"><b>B</b></button><button type="button" data-t="italic" aria-label="Курсив"><i>I</i></button><button type="button" data-t="bulletList" aria-label="Список">•</button><button type="button" data-t="taskList" aria-label="Задачи">☑</button></div><div class="rz-ed" data-noart id="ntHost">загрузка…</div>'));
    import('../rz-widgets.js').then((m) => m.mount(this.cols.widgets.querySelector('.col-b'))).catch(() => {});
    this.#mountNotes(this.cols.widgets);
    { const ac = new AbortController(); this.#stopPoll.push(() => ac.abort()); setTimeout(() => { const h = this.cols.widgets.querySelector('#rzGlobe'); if (h && this.classList.contains('rz31')) mountGlobe(h, ac.signal); else h?.closest('section')?.remove(); }, 1500); }
    const tick = async () => { const w = this.cols.widgets, core = w.querySelector('#rzBody').closest('section'); try { const r = await call('/api/nox/status', { timeout: 5000 }); const d = r.data || {}; w.querySelector('#rzBody').textContent = r.cls.status === 'LIVE' && d.ok ? `ядро на связи · ${d.core?.ms ?? '—'} мс` : `${r.cls.status} · ${r.cls.reason || 'нет данных'}`; core.hidden = !(r.cls.status === 'LIVE' && d.ok); } catch { core.hidden = true; }
      w.querySelector('#rzDlg').textContent = `id ${String(this.cid || '').slice(0, 8)} · сообщений: ${(this.msgs || []).length}`; };
    setTimeout(tick, 600); this.#stopPoll.push((() => { const t = setInterval(tick, 8000); return () => clearInterval(t); })());
    const wire = (c, fn) => fn(c);
    wire(this.cols.projects, (c) => { c.querySelector('#thNew').addEventListener('click', () => this.newThread()); c.querySelector('#thSearch').addEventListener('input', () => this.#renderThreads()); });
    wire(this.cols.templates, (c) => { const add = () => { const i = c.querySelector('#tplIn'), v = (i.value || '').trim(); if (!v) return need(i, 'Введите текст шаблона'); const a = LS.j('nox.chat.tpl', []); a.push({ id: uid(), text: v, pinned: false, ts: Date.now() }); LS.w('nox.chat.tpl', a); i.value = ''; this.#renderTpl(); }; c.querySelector('#tplAdd').addEventListener('click', add); c.querySelector('#tplIn').addEventListener('keydown', (e) => { if (e.key === 'Enter') add(); }); });
  }
  #layout() {
    const wide = (this.#mq?.matches ?? matchMedia('(min-width:1180px)').matches) && !this.hasAttribute('compact') && !this.pane, desk = this.$('[class$="-desk"]'), sh = this.$('.ch-sheets'), C = this.cols;
    this.classList.toggle('wide', wide);
    /* ПК (ref31): свои имена классов колонок (rzk вместо col, rz-desk вместо ch-desk), чтобы старые декоративные слои не ложились поверх; узкий экран — как было */
    this.classList.toggle('rz31', wide); for (const c of Object.values(C)) { c.classList.toggle('rzk', wide); c.classList.toggle('col', !wide); const g = wide && c !== C.chat && c !== C.widgets; c.classList.toggle('gl', g); g ? c.setAttribute('data-augmented-ui', 'tl-clip br-clip border') : c.removeAttribute('data-augmented-ui'); }
    desk.className = wide ? 'rz-desk' : 'ch-desk';
    this.querySelector('.ch-tg')?.toggleAttribute('hidden', wide || !!this.pane);
    if (wide) {
      sh.replaceChildren(); this.drawers = null;
      desk.innerHTML = `<wa-split-panel class="sp-out" position-in-pixels="400" primary="start" snap="320px 400px 480px">
        <div slot="start" class="cluster cl-left"></div>
        <wa-split-panel slot="end" class="sp-in" position-in-pixels="460" primary="end" snap="380px 460px 540px">
          <div slot="start" class="ch-mid"></div><div slot="end" class="cluster cl-right"></div></wa-split-panel></wa-split-panel>`;
      desk.querySelector('.cl-left').append(C.projects, C.commands); desk.querySelector('.ch-mid').append(C.chat); desk.querySelector('.cl-right').append(C.templates, C.widgets);
      const W = innerWidth, k = { b: 0.88, c: 1.1 }[document.documentElement.dataset.noxLayout] || 1, side = (W >= 1800 ? [480, 600] : W >= 1560 ? [440, 540] : [W >= 1360 ? 390 : 340, W >= 1360 ? 470 : 390]).map((v) => Math.round(v * k)); desk.querySelector('.sp-out').setAttribute('position-in-pixels', side[0]); desk.querySelector('.sp-in').setAttribute('position-in-pixels', side[1]);
      const L = document.documentElement.dataset.noxLayout || 'a', SZ = { b: [250, 250], c: [270, 290] }[L]; if (SZ) { const si = desk.querySelector('.sp-in'); desk.querySelector('.sp-out').setAttribute('position-in-pixels', SZ[0]); si.setAttribute('position-in-pixels', SZ[1]); }
      const sp = desk.querySelector('.sp-out'); sp.addEventListener('wa-reposition', () => LS.s('nox.chat.splitL', String(sp.positionInPixels || '')));
    } else {
      desk.innerHTML = '<div class="ch-mid solo"></div>'; desk.querySelector('.ch-mid').append(C.chat);
      this.drawers = {}; sh.replaceChildren();
      for (const [name, place] of this.pane ? [] : [['projects', 'start'], ['commands', 'start'], ['templates', 'end'], ['widgets', 'end']]) {
        const d = document.createElement('wa-drawer'); d.placement = place; d.label = C[name].getAttribute('aria-label'); d.lightDismiss = true; d.className = 'ch-drawer'; d.append(C[name]); sh.append(d); this.drawers[name] = d;
      }
    }
  }

  /* ---------- центральная колонка ---------- */
  /* центр — готовый компонент Deep Chat (MIT); здесь только тонкий адаптер к /api/turn */
  #deep(s) {
    const dc = document.createElement('deep-chat'); this.dc = dc; s.classList.add('dc');
    dc.style.cssText = 'display:block;width:100%;flex:1;min-height:0;border:0;background:transparent;font-size:13px';
    const bubble = { maxWidth: '92%', padding: '6px 10px', marginTop: '4px', borderRadius: '10px', color: 'inherit' };
    dc.messageStyles = { default: { shared: { bubble }, user: { bubble: { background: 'color-mix(in oklab, var(--nox-accent) 22%, transparent)', border: '1px solid var(--nox-accent)', color: 'inherit' } }, ai: { bubble: { background: 'rgba(127,127,127,.14)', color: 'inherit' } } } };
    dc.textInput = { placeholder: { text: 'Сообщение…' }, styles: { container: { width: 'calc(100% - 56px)', marginRight: '40px', background: 'rgba(127,127,127,.12)', border: '1px solid rgba(127,127,127,.35)', color: 'inherit', borderRadius: '10px' }, text: { color: 'inherit' } } };
    window.hljs ||= hljs; dc.remarkable = { math: true, highlight: (code, lang) => (lang && hljs.getLanguage(lang) ? hljs.highlight(code, { language: lang }).value : '') };   // свой config отключает авто-подсветку Deep Chat, поэтому highlight задан явно
    dc.errorMessages = { displayServiceErrorMessages: true };
    if (document.documentElement.dataset.noxScheme !== 'day') dc.auxiliaryStyle = '#text-input,.message-bubble{color:#f3e3da!important}';
    dc.avatars = { ai: { src: orb(), styles: { avatar: { width: '30px', height: '30px' } } }, user: { src: orb('#b2402c'), styles: { avatar: { width: '30px', height: '30px' } } } };
    dc.introMessage = { text: 'Напишите сообщение. Ответ придёт от ядра NOX.' };
    dc.connect = { stream: true, handler: (body, signals) => this.#turn(body, signals) };
    dc.onComponentRender = () => { const r = dc.shadowRoot; if (r && !r.querySelector('link[data-hl]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.hl = 1; l.href = new URL('../../vendor/hljs/theme.css', import.meta.url).href; r.append(l); } this.#syncDeep(); };
    const box = document.createElement('div'); box.className = 'dcbox'; box.append(dc); s.querySelector('header').after(box);
    const HINTS = ['Раскрой подробнее: причины, варианты, примеры', 'Дай 3 варианта и выбери лучший', 'Проверь на ошибки и слабые места', 'Составь пошаговый план'];
    const put = (t) => { const i = dc.shadowRoot?.querySelector('#text-input'); if (!i) return; i.classList.remove('text-input-placeholder'); i.textContent = t; i.dispatchEvent(new InputEvent('input', { bubbles: true })); i.focus(); };
    dc.addEventListener('keydown', (e) => { if (e.key === 'Tab' && !e.shiftKey) { e.preventDefault(); put(this.tips?.[0] || HINTS[0]); } }, true);
    /* черновик из студии или переводчика: показать в видимом поле Deep Chat */
    const dk = this.#k('nox.chat.draft'), dv = LS.g(dk, '');
    if (dv) { let n = 0; const w = setInterval(() => { const i = dc.shadowRoot?.querySelector('#text-input'); if (i) { put(dv); LS.s(dk, ''); clearInterval(w); } else if (++n > 60) clearInterval(w); }, 250); this.#stopPoll.push(() => clearInterval(w)); }
    const adv = async () => { const h = this.querySelector('#rzTips'); if (!h) return; let d = null; try { const r = await fetch('./advice.json', { cache: 'no-store' }); if (r.ok) d = await r.json(); } catch { d = null; }
      const tips = d && d.cid === String(this.cid) && Array.isArray(d.tips) ? d.tips : null; this.tips = tips; const key = tips ? tips.join('|') : '';
      if (h.dataset.k === key) return; h.dataset.k = key; h.replaceChildren();
      if (!tips) { const e = document.createElement('small'); e.className = 'dim'; e.textContent = 'напишите в чат — предложу продолжение'; return h.append(e); }
      tips.forEach((t, i) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'rzc'; b.textContent = (i ? '' : '⇥ ') + t; b.onclick = () => put(t); h.append(b); }); };
    const at = setInterval(adv, 4000); this.#stopPoll.push(() => clearInterval(at));
    const TAGS = [['Уточни', 'Уточни ответ'], ['Проще', 'Объясни проще'], ['Подробнее', 'Раскрой подробнее'], ['Короче', 'Сделай короче'], ['Продолжить', 'Продолжи'], ['Иначе', 'Предложи другой вариант'], ['Пример', 'Приведи пример'], ['План', 'Составь пошаговый план'], ['Проверь', 'Проверь ответ на ошибки'], ['Итог', 'Подведи краткий итог']];
    const tg = document.createElement('div'); tg.className = 'rz-tags'; tg.innerHTML = TAGS.map(([n, t]) => `<button type="button" data-t="${t}">${n}</button>`).join(''); box.after(tg);
    tg.onclick = (e) => { const b = e.target.closest('[data-t]'); if (b && !this.busy) dc.submitUserMessage({ text: b.dataset.t }); };
    const PRE = { 'Дело': ['Составь план на сегодня по задаче: ', 'Разбей на задачи с приоритетами: ', 'Напиши деловое письмо: '], 'Текст': ['Перепиши ясно и коротко: ', 'Переведи на английский: ', 'Сделай пост для соцсетей о: '], 'Идеи': ['Дай 10 идей на тему: ', 'Найди слабые места в идее: ', 'Сравни варианты: '], 'Код': ['Найди ошибку в коде: ', 'Напиши функцию, которая ', 'Объясни этот код: '], 'Право': ['Составь возражение на: ', 'Разбери документ по пунктам: '], 'NOX': ['Что сейчас делает рой?', 'Покажи состояние тела', 'Что улучшить в NOX в первую очередь?'] };
    setTimeout(() => { const h = this.querySelector('#rzAdvise'); if (!h) return;
      h.innerHTML = '<input type="search" class="rz-find" placeholder="Найти заготовку" aria-label="Найти заготовку">' + Object.entries(PRE).map(([g, a]) => `<div class="rz-g"><b>${g}</b>${a.map((t) => `<span class="rz-pr"><button type="button" class="rzc" data-put="${t}">${t}</button><button type="button" class="rz-pin" data-pinp="${t}" title="Закрепить">📌</button></span>`).join('')}</div>`).join('');
      h.querySelector('.rz-find').oninput = (e) => { const q = e.target.value.toLowerCase(); for (const r of h.querySelectorAll('.rz-pr')) r.hidden = !r.textContent.toLowerCase().includes(q); for (const g of h.querySelectorAll('.rz-g')) g.hidden = !g.querySelector('.rz-pr:not([hidden])'); };
      h.onclick = (e) => { const b = e.target.closest('[data-put]'); if (b) return put(b.dataset.put); const p = e.target.closest('[data-pinp]'); if (p) { const a = LS.j('nox.chat.tpl', []); a.push({ id: uid(), text: p.dataset.pinp, pinned: true, ts: Date.now() }); LS.w('nox.chat.tpl', a); this.#renderTpl(); } };
    }, 0);
  }
  async #turn(body, signals) {
    const text = String(body?.messages?.at(-1)?.text || '').trim(); if (!text) return signals.onClose();
    signals.onOpen();
    if (text.startsWith('/') && await this.#runSlash(text)) { signals.onResponse({ text: 'Команда выполнена, результат в «Быстрых командах».' }); return signals.onClose(); }
    // вопросы о рое/задачах/сервере модель не видит: отвечают датчики (metrics.json), без выдуманных чисел
    if (text.length < 120 && /(скольк|статус|загрузк|состояни)/i.test(text) && /(задач|очеред|рой|роя|роем|сервер|видеокарт)/i.test(text)) {
      let m = null; try { const r = await fetch('./metrics.json', { cache: 'no-store' }); if (r.ok) m = await r.json(); if (m && Date.now() / 1000 - m.ts > 60) m = null; } catch { m = null; }
      const n = (v) => (Number.isFinite(v) ? Math.round(v).toLocaleString('ru-RU') : 'нет данных');
      const ans = m ? `По датчикам сервера:\n- задач в очереди: ${n(m.queue)}\n- черновиков роя готово: ${n(m.drafts)}\n- видеокарта: ${n(m.gpu)} %, память ${n(m.vram)} из ${n(m.vram_t)} ГБ\n- модели отвечают на портах: ${Object.entries(m.models || {}).filter(([, ok]) => ok).map(([p]) => p).join(', ') || 'нет'}\n\nЧисло исполнителей роя датчики не считают.` : 'Датчики сервера сейчас не отвечают: нет данных.';
      this.msgs.push({ role: 'user', content: text, ts: Date.now() }, { role: 'assistant', content: ans, via: 'датчики', ts: Date.now() }); this.#cache?.(); signals.onResponse({ text: ans }); return signals.onClose();
    }
    // время и дата берутся из часов устройства, а не из модели
    if (text.length < 60 && /(сколько (сейчас )?времени|сколько сейчас|который час|какое сегодня число|какой сегодня день)/i.test(text)) {
      const now = new Date(), ans = 'Сейчас ' + now.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }) + ', ' + now.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) + ' (по часам этого устройства).';
      this.msgs.push({ role: 'user', content: text, ts: Date.now() }, { role: 'assistant', content: ans, via: 'часы', ts: Date.now() }); this.#cache?.(); signals.onResponse({ text: ans }); return signals.onClose();
    }
    this.#cardActions(); this.#tray(null); const cs = createStore(); const d = DEPTHS[this.depth ?? 2]; const am = { role: 'assistant', content: '', via: '', ts: Date.now() };
    this.msgs.push({ role: 'user', content: text, ts: Date.now() }, am); this.#setBusy(true); this.ctl = new AbortController();
    signals.stopClicked.listener = () => this.stop();
    let late = false; const wd = setTimeout(() => { if (!am.content) { late = true; this.ctl?.abort(); } }, 60000);
    try {
      const done = await streamTurn({ cid: this.cid, message: text, mode: DEPTHS[0].mode, length: 'normal', signal: this.ctl.signal,
        onMeta: (f) => { this.turnId = f.turn_id || this.turnId; if (Array.isArray(f.advisors)) this.#adv(f.advisors); },
        onDelta: (t) => { am.content += t; signals.onResponse({ text: t }); }, onCard: (f) => { if (cs.push(f)) { am.cards = cs.cards; this.#tray(am); } } });
      if (Array.isArray(done.next_actions)) { am.next = done.next_actions; this.#tray(am); }
      am.turn_id = done.turn_id || this.turnId;
      if (!am.content) { am.content = 'Ответа нет.'; signals.onResponse({ text: am.content }); }
      this.querySelector('#chSrv').apply({ status: 'LIVE', reason: '', source: '/api/turn', ts: Date.now() }); this.#advTurn(text, am, d, done);
      if ((this.depth ?? 2) > 0) this.#refine(text, am, d);
    } catch (e) {
      /* нет ручки, токена или связи — уточнять нечем */
      if ((this.depth ?? 2) > 0 && e.name !== 'AbortError' && ![401, 404, 405, 501, 503].includes(e.http) && !(e instanceof TypeError)) this.#refine(text, am, d);
      const why = late ? 'ядро не ответило за 60 с (модель перегружена). Повторите позже' : e.name === 'AbortError' ? 'остановлено' : errWhy(e); if (!am.content && typeof e.partial === 'string') am.content = e.partial;
      
      /* текстом в ленту: error-кадр deep-chat не показывал причину; STOP пользователя — не сбой */
      const user = e.name === 'AbortError' && !late, line = user ? 'Остановлено.' : 'Ошибка: ' + why;
      signals.onResponse({ text: (am.content ? '\n\n' : '') + line }); am.content += (am.content ? '\n\n' : '') + line;
      this.querySelector('#chSrv').apply({ status: user ? 'NA' : 'FAIL', reason: why, source: '/api/turn', ts: Date.now() }); this.#advTurn(text, am, d, null, user ? 'NA' : 'FAIL');
      if (user) queueMicrotask(() => setTimeout(() => this.#syncDeep(), 60));
    } finally { clearTimeout(wd); this.#setBusy(false); this.ctl = null; signals.onClose(); this.#cache(); this.#head(); this.#renderThreads(); }
  }
  /* уточнение после быстрого ответа: фоном, ввод не блокируется; ответ заменяется на глубокий */
  #refine(text, am, d) {
    const cid = this.cid;
    this.chain = (this.chain || Promise.resolve()).then(async () => {
      let out = '';
      try { await streamTurn({ cid, message: 'Уточни и улучши свой ответ на сообщение: ' + text, mode: d.mode, length: 'normal', onDelta: (t) => { out += t; } }); } catch (e) { out = ''; this.#out('Каскад не уточнил ответ: ' + (e.message || 'ошибка')); }
      if (!out || this.cid !== cid) return;
      am.content = out + '\n\n_уточнено каскадом_'; this.#cache();
      const wait = () => { if (this.busy) return setTimeout(wait, 500); if (this.cid !== cid) return; const k = this.msgs.indexOf(am); try { this.dc.updateMessage({ role: 'ai', text: am.content }, k); } catch { this.#syncDeep(); } }; wait();
    });
  }

  #syncDeep() { const dc = this.dc; if (!dc?.addMessage || this.busy) return; this.#tray((this.msgs || []).filter((m) => m.role === 'assistant').at(-1)); try { dc.clearMessages(true); const out = []; let re = false; for (const m of this.msgs || []) { if (m.role === 'user' && String(m.content).startsWith('Уточни и улучши свой ответ на сообщение:')) { re = true; continue; } if (re && m.role !== 'user' && out.at(-1)?.role === 'ai') out.pop(); re = false; if (m.content) out.push({ role: m.role === 'user' ? 'user' : 'ai', text: String(m.content) }); } for (const m of out) dc.addMessage(m); /* при первом монтировании Deep Chat ещё инициализируется и сообщения теряются — повторяем, пока история не появится */ if (out.length && !dc.getMessages?.().length && (this.syncTry = (this.syncTry || 0) + 1) < 25) setTimeout(() => this.#syncDeep(), 300); else this.syncTry = 0; } catch { /* ещё не отрисован */ } }

  #buildChat() {
    const s = document.createElement('section'); s.className = 'col col-chat'; s.dataset.noart = ''; s.dataset.col = 'chat'; s.setAttribute('aria-label', this.pane ? 'Чат, второе окно' : 'Чат');
    s.innerHTML = `
      <header class="chat-h" data-noart><div class="chat-t"><b id="chTitle">Новый диалог</b><span class="mono dim" id="chCid"></span></div>
        <div class="chat-st"><nox-state id="chSrv" status="NA" label="Ответчик" reason="ещё не было ходов"></nox-state>
        <wa-button id="chStop" size="s" variant="danger" appearance="outlined" hidden aria-label="Остановить ответ">${icon('player-stop', 16)}<span style="margin-left:6px">STOP</span></wa-button>
        ${this.pane ? `<select id="paneThread" class="pane-th" aria-label="Диалог второго окна"></select><button type="button" id="paneNew" class="pane-b" aria-label="Новый диалог во втором окне" title="Новый диалог">+</button><button type="button" id="paneX" class="pane-b" aria-label="Закрыть второе окно" title="Закрыть второе окно">✕</button>`
          : `<button type="button" id="chSplit" class="pane-b pane-split" aria-label="Второе окно чата" aria-pressed="false" title="Второе окно: два диалога рядом">${icon('layout-sidebar-right', 16)}</button>`}</div></header>
      <div id="feed" data-noart class="feed" role="log" aria-live="polite" aria-label="Лента сообщений"></div>
      <div class="composer">
        <div class="depth" role="group" aria-label="Глубина ответа">
          <wa-slider id="depth" min="0" max="3" step="1" value="1" with-markers with-tooltip label="Глубина" aria-label="Глубина ответа: Мгновенно, Обдуманно, Глубоко, Совет"></wa-slider>
          <div class="depth-l" id="depthL">${DEPTHS.map((d, i) => `<button type="button" class="dl" data-i="${i}" title="${d.hint}">${d.label}${d.hold ? ' <span class="hold-dot" aria-hidden="true"></span>' : ''}</button>`).join('')}</div>
          <div class="depth-note" id="depthNote" role="status"></div>
        </div>
        <div class="inwrap"><div class="ghost" id="ghost" aria-hidden="true"></div>
          <textarea id="inp" rows="1" placeholder="Сообщение…" aria-label="Сообщение"></textarea>
          <wa-button id="send" variant="brand" size="m" aria-label="Отправить">${icon('send', 18)}<span class="sr-only">Отправить</span></wa-button></div>
        <div class="in-foot"><nox-state id="draftState" status="HOLD" reason="источник подсказок (mini-nox) ещё не опрашивался" source="POST /api/draft (предложенный контракт)" label="Черновик (mini-nox)" compact></nox-state>
          <span class="dim" id="inHint"></span></div>
      </div>`;
    const $ = (q) => s.querySelector(q), inp = $('#inp');
    const depth = $('#depth'); depth.value = LS.g('nox.depth.v2', '2'); this.#depthUi(+depth.value);
    depth.addEventListener('input', () => this.#depthUi(+depth.value)); depth.addEventListener('change', () => this.#depthUi(+depth.value));
    $('#depthL').addEventListener('click', (e) => { const b = e.target.closest('.dl'); if (b) { depth.value = b.dataset.i; this.#depthUi(+b.dataset.i); } });
    $('#send').addEventListener('click', () => this.send()); $('#chStop').addEventListener('click', () => this.stop());
    $('#paneThread')?.addEventListener('focus', () => { this.#saveThreads(); this.#renderThreads(); }); $('#paneThread')?.addEventListener('change', (e) => this.switchThread(e.target.value)); $('#paneNew')?.addEventListener('click', () => this.newThread());
    $('#paneX')?.addEventListener('click', () => this.dispatchEvent(new CustomEvent('nox:pane-close', { bubbles: true })));
    $('#chSplit')?.addEventListener('click', () => this.dispatchEvent(new CustomEvent('nox:pane-toggle', { bubbles: true })));
    inp.value = LS.g(this.#k('nox.chat.draft'), ''); this.#autosize();
    inp.addEventListener('input', () => { LS.s(this.#k('nox.chat.draft'), inp.value); this.#autosize(); this.ghost = ''; this.#drawGhost(); this.#scheduleGhost(); document.dispatchEvent(new CustomEvent('nox:typing')); });
    inp.addEventListener('scroll', () => { $('#ghost').scrollTop = inp.scrollTop; });
    inp.addEventListener('keydown', (e) => {
      if (e.key === 'Tab' && !e.shiftKey && this.ghost && inp.selectionStart === inp.value.length) { e.preventDefault(); inp.value += this.ghost; this.ghost = ''; this.ghostFrom = ''; this.#drawGhost(); this.#autosize(); inp.dispatchEvent(new CustomEvent('nox:ghost-accepted')); inp.dispatchEvent(new Event('input')); return; }
      if (e.key === 'Escape' && this.ghost) { this.ghost = ''; this.ghostFrom = ''; this.#drawGhost(); inp.dispatchEvent(new CustomEvent('nox:ghost-accepted')); return; }
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); this.send(); }
    });
    this.#deep(s);
    return s;
  }
  #depthUi(i) {
    const d = DEPTHS[i] || DEPTHS[2]; LS.s('nox.depth.v2', String(i)); this.depth = i;
    this.querySelectorAll('#depthL .dl').forEach((b) => b.setAttribute('aria-pressed', String(+b.dataset.i === i)));
    const n = this.querySelector('#depthNote'); if (n) n.innerHTML = d.hold ? `<nox-state status="HOLD" reason="${esc(d.hold)}" source="CR-021" compact></nox-state> ${esc(d.hold)}` : esc(d.hint);
  }
  #autosize() { const t = this.querySelector('#inp'); if (!t) return; t.style.height = 'auto'; t.style.height = Math.min(220, t.scrollHeight) + 'px'; this.#drawGhost(); }

  /* ---------- серый черновик + Tab (C04): механизм готов; источник — mini-nox (контракт предложен, без сервера = HOLD) ---------- */
  #drawGhost() {
    const g = this.querySelector('#ghost'), t = this.querySelector('#inp'); if (!g || !t) return;
    g.style.height = t.style.height; g.innerHTML = `<span class="gh-hidden">${esc(t.value)}</span><span class="gh-text">${esc(this.ghost)}</span>`; t.placeholder = this.ghost ? '' : 'Сообщение…';
    if (this.ghost) { g.style.bottom = 'auto'; g.style.height = 'auto'; const need = Math.min(220, g.offsetHeight); g.style.bottom = ''; if (need > t.offsetHeight) t.style.height = need + 'px'; g.style.height = t.style.height; }
    this.querySelector('#inHint').textContent = this.ghost ? (this.ghostFrom === 'suggest' ? 'Tab — принять черновик советника' : 'Tab — принять подсказку') : 'Enter · Shift+Enter · /';
  }
  #scheduleGhost() {
    clearTimeout(this.ghostTimer); const t = this.querySelector('#inp'); const v = t.value;
    if (v.length < 8 || v.startsWith('/') || Date.now() < this.draftOffUntil || !this.draftProvider) return;
    this.ghostTimer = setTimeout(async () => {
      if (t.value !== v) return; const st = this.querySelector('#draftState');
      try { const s = await this.draftProvider(v, this.cid); if (t.value === v && s && !this.ghost) { this.ghost = s; this.ghostFrom = 'draft'; this.#drawGhost(); } }
      catch (e) { this.draftOffUntil = Date.now() + 300000; st?.apply({ status: 'HOLD', reason: String(e.message || e), source: 'POST /api/draft', ts: Date.now() }); }
    }, 650);
  }
  async #httpDraft(text) {
    const r = await call('/api/draft', { method: 'POST', body: { conversation_id: this.cid, text }, timeout: 4000 }); const st = this.querySelector('#draftState');
    st?.apply(r);
    const s = r.data && typeof r.data.suggestion === 'string' ? r.data.suggestion : ''; if (r.cls.status !== 'LIVE') throw new Error(r.cls.reason || r.cls.status); return s.startsWith(text) ? s.slice(text.length) : s;
  }

  /* ---------- диалоги/история ---------- */
  #saveThreads() { const st = LS.j('nox.chat.threads', []), mine = new Map(this.threads.map((t) => [t.id, t])); const merged = [...this.threads, ...st.filter((t) => !mine.has(t.id))].sort((a, b) => (b.ts || 0) - (a.ts || 0)); this.threads = merged.slice(0, 300); LS.w('nox.chat.threads', this.threads); }
  newThread() { if (this.busy) return; this.cid = uid(); LS.s(this.#k('nox.wow.cur'), this.cid); this.threads.unshift({ id: this.cid, title: 'Новый диалог', project: '', ts: Date.now() }); this.#saveThreads(); this.msgs = []; this.#renderFeed(); this.#renderThreads(); this.#head(); this.drawers?.projects && (this.drawers.projects.open = false); }
  switchThread(id) { if (this.busy || id === this.cid) return; if ([...document.querySelectorAll('nox-chat')].some((c) => c !== this && c.cid === id)) { toast('Этот диалог открыт в соседнем окне'); this.#renderThreads(); return; } this.cid = id; LS.s(this.#k('nox.wow.cur'), id); this.msgs = []; this.#renderFeed(); this.#loadConv(); this.#renderThreads(); if (this.drawers?.projects) this.drawers.projects.open = false; }
  #head() { const t = this.threads.find((x) => x.id === this.cid); this.querySelector('#chTitle').textContent = t?.title || 'Диалог'; this.querySelector('#chCid').textContent = ' · ' + this.cid.slice(0, 6); const w = this.querySelector('#wConv'); if (w) w.textContent = `id ${this.cid.slice(0, 8)}\nсообщений: ${this.msgs.length}\nглубина: ${DEPTHS[this.depth ?? 2].label}`; }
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
    const pk = this.$('#paneThread'); if (pk) { pk.innerHTML = this.threads.slice(0, 60).map((t) => `<option value="${t.id}"${t.id === this.cid ? ' selected' : ''}>${esc(t.title)}</option>`).join(''); }
    const q = (this.$('#thSearch')?.value || '').toLowerCase(), box = this.$('#thList'); if (!box) return; const groups = {};
    const last = (t) => String((t.id === this.cid ? this.msgs : LS.j('nox.chat.msgs.' + t.id, [])).findLast?.((m) => m.role === 'assistant' && m.content)?.content || '').replace(/[#*_`>]+/g, '').replace(/\s+/g, ' ').trim().slice(0, 90);
    for (const t of this.threads) { t.last = last(t); if (q && !(t.title + ' ' + t.project + ' ' + t.last).toLowerCase().includes(q)) continue; (groups[t.project || 'Без проекта'] ??= []).push(t); }
    box.innerHTML = Object.entries(groups).map(([g, a]) => `<div class="th-g">${esc(g)}</div>` + a.map((t) => `<button type="button" class="th" data-id="${t.id}" aria-current="${t.id === this.cid}"><span>${esc(t.title)}</span>${t.last ? `<small class="th-last">${esc(t.last)}</small>` : ''}<time class="dim">${new Date(t.ts).toLocaleDateString('ru-RU')}</time></button>`).join('')).join('') || '<div class="dim">нет диалогов</div>';
    box.querySelectorAll('.th').forEach((b) => b.addEventListener('click', () => this.switchThread(b.dataset.id)));
  }

  /* ---------- лента ---------- */
  #renderFeed() { queueMicrotask(() => this.#syncDeep()); const f = this.$('#feed'); if (!f) return; this.vl?.destroy(); this.vl = null; this.vc = null; f.replaceChildren(); const sv = LS.j('nox.chat.scroll.' + this.cid, null); if (!this.msgs.length) f.innerHTML = '<div class="empty"><b>Диалог пуст.</b><br>Напишите сообщение. Ответ придёт от реального ядра NOX; если связи нет — вы увидите это, а не имитацию.</div>'; else if (this.msgs.length > 200) { this.vl = mountVList(f, { count: this.msgs.length, make: (i) => { const m = this.msgs[i], k = [m.pin, m.fb, m.pending, m.content.length, m.via, !!m.state].join('|'), c = (this.vc ??= new Map()).get(i); if (c && c.k === k) return c.el; const el = this.#msgEl(m, i); this.vc.set(i, { k, el }); if (this.vc.size > 80) this.vc.delete(this.vc.keys().next().value); return el; } }); const go = () => { f.scrollTop = sv && !sv.bottom ? sv.top : f.scrollHeight; }; go(); requestAnimationFrame(() => { go(); requestAnimationFrame(go); }); let mv = 0; ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach((ev) => f.addEventListener(ev, () => { mv = 1; }, { once: true, passive: true })); [150, 400, 800, 1500].forEach((t) => setTimeout(() => { if (!mv && this.vl) go(); }, t)); } else this.msgs.forEach((m, i) => f.append(this.#msgEl(m, i))); f.scrollTop = sv && !sv.bottom ? sv.top : f.scrollHeight; this.refreshFind?.(); }
  #msgEl(m, i) {
    const el = document.createElement('article'); el.className = 'msg ' + m.role; el.dataset.i = i;
    if (m.pin) el.classList.add('pinned');
    if (m.role === 'user') { el.innerHTML = `<div class="bub">${userHtml(m.content)}</div>`; el.append(actionBar(m, i, this)); return el; }
    if (m.pending) el.classList.add('crown');
    el.innerHTML = `<div class="bub md">${m.pending && !m.content ? '<wa-spinner></wa-spinner> <span class="dim">думает…</span> ' + liveIndicator(m) : md(m.content)}</div>
      <div class="meta"><span class="via mono">${esc(m.via || '')}</span>${m.state ? `<nox-state status="${m.state.status}" reason="${esc(m.state.reason)}" source="${esc(m.state.source || '/api/turn')}" compact></nox-state>` : ''}
      ${m.pending ? '' : `<span class="fb"><wa-button size="s" appearance="plain" data-fb="up" aria-label="Хороший ответ" aria-pressed="${m.fb === 1}">${icon('thumb-up', 16)}<span class="sr-only">Хороший ответ</span></wa-button><wa-button size="s" appearance="plain" data-fb="down" aria-label="Плохой ответ" aria-pressed="${m.fb === -1}">${icon('thumb-down', 16)}<span class="sr-only">Плохой ответ</span></wa-button></span>`}</div>`;
    el.querySelectorAll('[data-fb]').forEach((b) => b.addEventListener('click', () => this.#feedback(m, b.dataset.fb === 'up' ? 1 : -1, el)));
    if (!m.pending) { const tr = traceFromTurn(m.turn); if (tr) { const c = document.createElement('nox-cascade'); c.trace = tr; el.querySelector('.meta')?.after(c); } el.append(actionBar(m, i, this)); enhanceMessage(el, m).catch((e) => { el.dataset.enhanceError = String(e.message || e); }); }
    if (m.cards?.length) { const h = document.createElement('div'); h.className = 'nc-host'; h.append(...m.cards.map(renderCard)); el.append(h); }
    if (m.next?.length) el.append(renderNext(m.next, (t) => { const i = this.$('#inp'); i.value = t; i.focus?.(); this.#autosize(); }));
    return el;
  }
  async #feedback(m, v, el) {   // 👍/👎 = мгновенный сигнал обучения (канон §5): пишем локально + пробуем сервер (контракт POST /api/feedback — предложение)
    m.fb = m.fb === v ? 0 : v; const a = LS.j('nox.feedback', []); a.push({ cid: this.cid, ts: Date.now(), v: m.fb, text: (m.content || '').slice(0, 200) }); LS.w('nox.feedback', a.slice(-500)); this.#cache();
    const r = await call('/api/feedback', { method: 'POST', body: { conversation_id: this.cid, turn_id: m.turn_id || null, value: m.fb }, timeout: 4000 });
    m.state = r.cls.status === 'LIVE' ? null : { status: 'HOLD', reason: 'оценка сохранена в браузере; сервер: ' + (r.cls.reason || r.cls.status), source: '/api/feedback' };
    const ne = this.#msgEl(m, +el.dataset.i); el.replaceWith(ne); if (r.cls.status === 'LIVE' && m.fb) ne.querySelector(`[data-fb="${m.fb === 1 ? 'up' : 'down'}"]`)?.classList.add('flash-ok');   /* вспышка — только после подтверждённой квитанции (WEB 70/78) */
  }
  #paint(el, m) { const b = el.querySelector('.bub'); b.innerHTML = md(m.content) + `<div class="live-ind"><span class="caret" aria-hidden="true"></span>${liveIndicator(m)}</div>`; const f = this.$('#feed'); if (f.scrollHeight - f.scrollTop - f.clientHeight < 140) f.scrollTop = f.scrollHeight; }

  /* ---------- отправка / STOP ---------- */
  /* карточки последнего ответа — панель под лентой Deep Chat (внутри его shadow DOM стили карточек не действуют) */
  #tray(m) { const box = this.querySelector('.dcbox'); if (!box) return; let h = this.querySelector('.nc-tray'); if (!m?.cards?.length && !m?.next?.length) { h?.remove(); return; } if (!h) { h = document.createElement('div'); h.className = 'nc-host nc-tray'; box.after(h); } h.replaceChildren(...(m.cards || []).map(renderCard)); if (m.next?.length) h.append(renderNext(m.next, (t) => this.#put(t))); }
  #put(t) { const i = this.querySelector('deep-chat')?.shadowRoot?.querySelector('#text-input'); if (!i) return; i.classList.remove('text-input-placeholder'); i.textContent = t; i.dispatchEvent(new InputEvent('input', { bubbles: true })); i.focus(); }
  #cardActions() { if (this.cardBound) return; this.cardBound = true; this.addEventListener('nox:card-action', (e) => { const { action } = e.detail; if (action === 'stop' || action === 'deny') { if (action === 'stop') this.stop(); this.notify(action === 'stop' ? 'STOP отправлен' : 'Отклонено'); return; } this.notify('HOLD: сервер пока не принимает это действие (' + action + ')'); }); }
  async send() {
    this.#cardActions(); const inp = this.$('#inp'); let text = inp.value.trim(); if (!text || this.busy) return;
    if (text.startsWith('/')) { if (await this.#runSlash(text)) { inp.value = ''; LS.s(this.#k('nox.chat.draft'), ''); this.#autosize(); return; } }
    const d = DEPTHS[this.depth ?? 2]; this.ghost = ''; this.#drawGhost(); this.clearDraftOnSend?.(text);
    this.msgs.push({ role: 'user', content: text, ts: Date.now() }); const am = { role: 'assistant', content: '', pending: true, via: '', ts: Date.now() }; this.msgs.push(am);
    inp.value = ''; LS.s(this.#k('nox.chat.draft'), ''); this.#autosize(); this.#renderFeed(); this.#setBusy(true); this.ctl = new AbortController();
    const el = this.$('#feed').lastElementChild; let raf = 0, last = 0; const repaint = () => { if (raf) return; /* длинный ответ: перерисовка реже (O(n²) разбор markdown) — шаг растёт с длиной, 16…450 мс */ const gap = Math.min(450, Math.max(0, am.content.length / 350)); raf = setTimeout(() => { raf = 0; last = performance.now(); am.pending = !am.content; if (am.content) this.#paint(el, am); }, Math.max(0, gap - (performance.now() - last))); };
    let level = null, meta = null; const cs = createStore();
    try {
      const done = await streamTurn({ cid: this.cid, message: this.roleWrap ? this.roleWrap(text) : text, mode: (this.pultPayload?.().options.council ? 'council' : d.mode), length: this.pultPayload?.().length || 'normal', options: this.pultPayload?.().options, signal: this.ctl.signal,
        onMeta: (f) => { meta = f; this.turnId = f.turn_id || this.turnId; if (Array.isArray(f.advisors)) this.#adv(f.advisors); }, onLevel: (lv, f) => { level = f; },
        onDelta: (t) => { am.content += t; repaint(); }, onCard: (f) => { if (!cs.push(f)) return; am.cards = cs.cards; let h = el.querySelector('.nc-host'); if (!h) { h = document.createElement('div'); h.className = 'nc-host'; el.append(h); } h.replaceChildren(...cs.cards.map(renderCard)); } });
      am.next = Array.isArray(done.next_actions) ? done.next_actions : undefined;
      am.pending = false; am.turn_id = done.turn_id || this.turnId; am.via = levelLabel({ ...(level || {}), level: done.level || level?.level, backend: done.backend, fallback: done.fallback }) + ' · ' + (d.hold ? 'СОВЕТ → ВЫПОЛНЕНО КАК ГЛУБОКО' : d.label.toUpperCase());
      if (done.nox) am.via = `${done.nox.via || ''} ${done.nox.tier || ''} ${done.nox.mode || ''}`.trim() + ' · ' + (d.hold ? 'СОВЕТ → ВЫПОЛНЕНО КАК ГЛУБОКО' : d.label.toUpperCase());
      if (d.hold) am.state = { status: 'HOLD', reason: d.hold, source: 'CR-021' };
      if (done.status === 'stopped') am.via += ' · ОСТАНОВЛЕНО';
      this.querySelector('#chSrv').apply({ status: 'LIVE', reason: '', source: '/api/turn', ts: Date.now() });
      am.turn = { mode: d.mode, depth: d.label, meta, level, done,
        advisors: (meta && Array.isArray(meta.advisors)) ? meta.advisors : (done && Array.isArray(done.advisors) ? done.advisors : null),
        summary: (done && (done.summary || done.svod || done.council_summary)) || null };
      this.#advTurn(text, am, d, done);
    } catch (e) {
      am.pending = false; const aborted = e.name === 'AbortError';
      am.content = (e.partial || am.content || '') ; am.via = aborted ? 'ОСТАНОВЛЕНО' : 'ОШИБКА';
      const net = !e.http && !aborted; am.state = { status: aborted ? 'NA' : net ? 'OFFLINE' : e.http === 503 ? 'HOLD' : 'FAIL', reason: aborted ? 'остановлено пользователем' : (net ? 'нет связи с сервером: ' : '') + (e.message || 'ошибка'), source: '/api/turn' };
      if (!am.content && !aborted) am.content = '_Ответа нет._ ' + am.state.reason;
      am.turn = { mode: d.mode, depth: d.label, meta, level, done: null, advisors: null, summary: null, error: am.state };
      this.querySelector('#chSrv').apply({ ...am.state, ts: Date.now() }); this.#advTurn(text, am, d, null, am.state.status);
    } finally { clearTimeout(raf); this.#setBusy(false); this.ctl = null; el.replaceWith(this.#msgEl(am, this.msgs.indexOf(am))); this.#cache(); this.#head(); }
  }
  #setBusy(b) { this.busy = b; this.$('#chStop').hidden = !b; this.$('#send').disabled = b; this.classList.toggle('busy', b); document.dispatchEvent(new CustomEvent('nox:busy', { detail: b })); }
  async stop() {
    const was = this.busy; this.ctl?.abort(); const r = await stopTurn(this.cid, this.turnId);
    document.dispatchEvent(new CustomEvent('nox:stop-done', { detail: { ok: was || (r.cls.status === 'LIVE' && r.data?.ok !== false), receipt: r.data || null } }));
    return r;
  }

  /* ---------- быстрые команды: выполняются сразу, в чат не попадают ---------- */
  #cmds() { return [
    { id: 'status', label: 'Статус тела', icon: 'heart-rate-monitor', run: async () => { const r = await call('/v7/health'); const c = r.cls; return `${c.status}${c.reason ? ' — ' + c.reason : ''} · ${c.ms ?? '—'} мс` + (r.data && typeof r.data === 'object' ? '\n' + Object.keys(r.data).slice(0, 12).join(', ') : ''); } },
    { id: 'new', label: 'Новый диалог', icon: 'plus', run: () => { this.newThread(); return 'Создан новый диалог.'; } },
    { id: 'clear', label: 'Очистить ввод', icon: 'x', run: () => { const i = this.$('#inp'); i.value = ''; LS.s(this.#k('nox.chat.draft'), ''); this.ghost = ''; this.#autosize(); return 'Ввод очищен.'; } },
    { id: 'world', label: 'Следующий мир', icon: 'color-swatch', run: () => { const i = WORLDS.findIndex((w) => w.id === getWorld()); const n = WORLDS[(i + 1) % WORLDS.length]; setWorld(n.id); return 'Мир: ' + n.name; } },
    { id: 'stop', label: 'STOP', icon: 'player-stop', run: async () => { await this.stop(); return 'STOP отправлен.'; } },
    { id: 'export', label: 'Экспорт диалога', icon: 'download', run: () => { const b = new Blob([JSON.stringify({ cid: this.cid, exported: new Date().toISOString(), messages: this.msgs }, null, 2)], { type: 'application/json' }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `nox-${this.cid.slice(0, 6)}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); return `Экспортировано сообщений: ${this.msgs.length}`; } },
    { id: 'exportmd', label: 'Экспорт в Markdown', icon: 'file-text', run: () => { const md = `# Диалог ${this.cid.slice(0, 6)}\n\n_Экспорт ${new Date().toISOString()}_\n\n` + this.msgs.map((m) => `## ${m.role === 'user' ? 'Вы' : 'NOX'} · ${new Date(m.ts || Date.now()).toLocaleString('ru-RU')}${m.pin ? ' · закреплено' : ''}\n\n${m.content}\n`).join('\n'); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([md], { type: 'text/markdown' })); a.download = `nox-${this.cid.slice(0, 6)}.md`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); return `Экспортировано в Markdown: ${this.msgs.length}`; } },
    { id: 'memory', label: 'К памяти', icon: 'database', run: () => { location.hash = '#/memory'; return 'Открываю «Память».'; } },
    { id: 'live', srv: 1, label: 'Живые сигналы ядра (/live/signals): присутствие, каскад, ядра, контекст', run: async () => { const { r, d } = await this.#sig(); return d ? `LIVE · ${r.cls.ms ?? '—'} мс\n` + Object.keys(d).join(', ') : this.#na(r); } },
    { id: 'cores', srv: 1, label: 'Ядра и память: попадания long/working/task', run: async () => { const { r, d } = await this.#sig(); return d?.cores ? 'LIVE · cores: ' + JSON.stringify(d.cores) : this.#na(r, 'поля cores нет'); } },
    { id: 'models', srv: 1, label: 'Модели по ролям (hot/warming/down); имена — HOLD', run: async () => { const { r, d } = await this.#sig(); return d?.advisors ? 'LIVE · ' + Object.entries(d.advisors).map(([k, v]) => `${k}=${v}`).join(' ') : this.#na(r, 'поля advisors нет'); } },
    { id: 'ctx', srv: 1, label: 'Заполнение контекста', run: async () => { const { r, d } = await this.#sig(), c = d?.context; return c && c.limit ? `LIVE · контекст ${c.filled ?? '—'} / ${c.limit}${c.reserve != null ? ' · резерв ' + c.reserve : ''}` : this.#na(r, 'поля context нет'); } },
    { id: 'idle', srv: 1, label: 'Простой / активность', run: async () => { const { r, d } = await this.#sig(); return d?.idle ? 'LIVE · idle: ' + JSON.stringify(d.idle) : this.#na(r, 'поля idle нет'); } },
    { id: 'ledger', srv: 1, label: 'Хвост журнала (ts/kind/hash)', run: async () => { const { r, d } = await this.#sig(), l = d?.ledger_tail; return Array.isArray(l) ? `LIVE · записей: ${l.length}\n` + l.slice(-5).map((x) => JSON.stringify(x)).join('\n') : this.#na(r, 'поля ledger_tail нет'); } },
    { id: 'ping', srv: 1, label: 'Задержка /v7/health', run: async () => { const r = await call('/v7/health'); return `${r.cls.status} · ${r.net ? 'нет связи' : r.ms + ' мс'}${r.cls.reason ? ' — ' + r.cls.reason : ''}`; } },
    { id: 'compact', srv: 1, label: 'Сжать контекст', run: async () => { const r = await call('/api/conv/' + encodeURIComponent(this.cid) + '/compact', { method: 'POST', body: {}, timeout: 8000 }); return r.cls.status === 'LIVE' ? 'LIVE · контекст сжат' : `${r.cls.status} · ${r.cls.reason || 'эндпоинт не подтверждён'}`; } },
    { id: 'summary', srv: 1, label: 'Свод диалога', run: async () => { const r = await call('/api/conv/' + encodeURIComponent(this.cid) + '/summary', { method: 'POST', body: {}, timeout: 8000 }); const t = r.data && (r.data.summary || r.data.text); return r.cls.status === 'LIVE' ? 'LIVE · ' + (t || 'свод без текста') : `${r.cls.status} · ${r.cls.reason || 'эндпоинт не подтверждён'}`; } },
    { id: 'pins', label: 'Закреплённые сообщения', run: () => { const p = this.pins(); return p.length ? `Закреплено: ${p.length}\n` + p.map((x) => '· ' + String(x.m.content).slice(0, 60)).join('\n') : 'Закреплённых нет.'; } },
    { id: 'find', label: 'Поиск по диалогу', run: () => { this.$('#chFind')?.click(); return 'Поиск по диалогу.'; } },
    { id: 'top', label: 'В начало ленты', run: () => { const f = this.$('#feed'); f.scrollTop = 0; return 'Начало ленты.'; } },
    { id: 'bottom', label: 'В конец ленты', run: () => { const f = this.$('#feed'); f.scrollTop = f.scrollHeight; return 'Конец ленты.'; } },
    { id: 'layout', label: 'Компоновка A → B → C', run: () => { const c = window.noxCanon; if (!c) return 'noxCanon не загружен.'; const o = ['a', 'b', 'c'], n = o[(o.indexOf(c.getLayout()) + 1) % 3]; c.setLayout(n); return 'Компоновка: ' + n.toUpperCase(); } },
    { id: 'focus', label: 'Режим концентрации', run: () => { const c = window.noxCanon, on = document.documentElement.dataset.noxFocus !== '1'; c?.setFocus(on); return 'Концентрация: ' + (on ? 'вкл' : 'выкл'); } },
    { id: 'council', label: 'К консилиуму', run: () => { location.hash = '#/consilium'; return 'Открываю «Консилиум».'; } },
    { id: 'board', label: 'К доске', run: () => { location.hash = '#/board'; return 'Открываю «Доску».'; } },
    { id: 'journal', label: 'К журналу событий', run: () => { location.hash = '#/journal'; return 'Открываю журнал.'; } },
    { id: 'hw', label: 'К CPU/GPU/VRAM', run: () => { location.hash = '#/hw'; return 'Открываю «CPU/GPU/VRAM».'; } },
    { id: 'help', label: 'Список команд', run: () => this.#cmds().map((c) => '/' + c.id + ' — ' + c.label).join('\n') }
  ]; }
  async #sig() { const r = await call('/live/signals'); const d = r.cls.status === 'LIVE' ? (r.data?.data && typeof r.data.data === 'object' ? r.data.data : r.data) : null; return { r, d }; }
  #na(r, why = '') { return r.cls.status === 'LIVE' ? 'н/д — ' + why : `${r.cls.status} · ${r.cls.reason || 'нет данных'}`; }
  #renderCmds() { const box = this.$('#cmdList'), all = this.#cmds(), main = ['status', 'new', 'clear', 'world', 'stop', 'export', 'memory'];
    const btn = (c, i) => `<button type="button" class="rzc" data-cmd="${c.id}" title="/${c.id} — ${esc(c.label)}" style="--i:${i}">${cmdGlyph(c.id)}<span>${esc(c.label)}</span></button>`;
    const SEC = [['Диалог', ['status', 'new', 'clear', 'stop', 'export', 'exportmd', 'compact', 'summary', 'pins', 'find', 'top', 'bottom']], ['Ядро', ['live', 'cores', 'models', 'ctx', 'idle', 'ledger', 'ping']], ['Переходы', ['memory', 'council', 'board', 'journal', 'hw']], ['Вид', ['world', 'layout', 'focus', 'help']]];
    box.innerHTML = SEC.map(([t, ids], i) => `<wa-details class="cmd-sec" summary="${t}" appearance="plain"${i === 0 || i === 2 ? ' open' : ''}><div class="cmd-list">${ids.map((id) => all.find((c) => c.id === id)).filter(Boolean).map(btn).join('')}</div></wa-details>`).join('');
    if (this.classList.contains('rz31')) box.querySelectorAll('.cmd-sec .cmd-list').forEach((l) => { for (const [k, v] of [['display', 'grid'], ['grid-template-columns', 'repeat(2,minmax(0,1fr))'], ['gap', '4px'], ['width', '100%']]) l.style.setProperty(k, v, 'important'); });
    // команды по /live/signals показываются только когда эндпоинт действительно отвечает
    const sig = ['live', 'cores', 'models', 'ctx', 'idle', 'ledger'].map((id) => box.querySelector(`[data-cmd="${id}"]`)).filter(Boolean); sig.forEach((b) => { b.hidden = true; });
    this.#sig().then(({ d }) => { if (d) sig.forEach((b) => { b.hidden = false; }); }).catch(() => {});
    box.addEventListener('click', async (e) => { const b = e.target.closest('[data-cmd]'); if (!b) return; const c = this.#cmds().find((x) => x.id === b.dataset.cmd); b.setAttribute('aria-busy', 'true'); let t; try { t = await c.run(); } catch (er) { t = 'FAIL · ' + (er.message || er); } b.removeAttribute('aria-busy'); const st = (/^(LIVE|HOLD|OFFLINE|FAIL)\b/.exec(String(t)) || [])[1]; if (st && st !== 'LIVE') b.dataset.st = st; else delete b.dataset.st; this.#out(t, c.id, st); }); }
  #out(t, id = '', st = '') { const o = this.$('#cmdOut'); if (!o) { toast(String(t).slice(0, 160)); return; } o.dataset.st = st || ''; o.textContent = (id ? '/' + id + (st ? ' · ' + st : '') + '\n' : '') + t; o.animate([{ background: 'var(--nox-accent-soft)' }, { background: 'transparent' }], { duration: 900 }); }
  async #runSlash(text) { const name = text.slice(1).split(/\s+/)[0].toLowerCase(), c = this.#cmds().find((x) => x.id === name); if (!c) { this.#out(`Команда «/${name}» не найдена. Доступны: ${this.#cmds().map((x) => '/' + x.id).join(' ')}`); if (this.drawers?.commands) this.drawers.commands.open = true; return true; } const t = await c.run(); this.#out(t, c.id, (/^(LIVE|HOLD|OFFLINE|FAIL)\b/.exec(String(t)) || [])[1]); return true; }

  /* ---------- заготовки ---------- */
  #renderTpl() { const box = this.$('#tplList'); let a = LS.j('nox.chat.tpl', []); a.sort((x, y) => (y.pinned - x.pinned) || (y.ts - x.ts));
    box.innerHTML = a.length ? a.map((t) => `<div class="tpl" data-id="${t.id}"><button type="button" class="tpl-use" title="Вставить в ввод">${esc(t.text)}</button><wa-button size="s" appearance="plain" data-pin aria-pressed="${!!t.pinned}" aria-label="Закрепить">${icon('pin', 15)}</wa-button><wa-button size="s" appearance="plain" data-del aria-label="Удалить">${icon('x', 15)}</wa-button></div>`).join('') : '<div class="dim">Пока пусто. Добавьте свою заготовку или закрепите подсказку советников.</div>';
    box.onclick = (e) => { const row = e.target.closest('.tpl'); if (!row) return; const all = LS.j('nox.chat.tpl', []), t = all.find((x) => x.id === row.dataset.id); if (!t) return;
      if (e.target.closest('.tpl-use')) { const i = this.$('#inp'); i.value = (i.value ? i.value + '\n' : '') + t.text; i.dispatchEvent(new Event('input')); i.focus(); if (this.drawers?.templates) this.drawers.templates.open = false; }
      else if (e.target.closest('[data-pin]')) { t.pinned = !t.pinned; LS.w('nox.chat.tpl', all); this.#renderTpl(); }
      else if (e.target.closest('[data-del]')) { LS.w('nox.chat.tpl', all.filter((x) => x.id !== t.id)); this.#renderTpl(); NoxConsent.toastUndo('Заготовка удалена', async () => { LS.w('nox.chat.tpl', all); this.#renderTpl(); }); } }; }

  /* ---------- монитор «Советники»: только реальные кадры хода; нет данных → HOLD ---------- */
  #adv(list) { this.advLog.unshift({ ts: Date.now(), kind: 'советники', text: list.map((a) => a.name || a.id || a.role || String(a)).join(', ') }); this.$('#advState')?.apply({ status: 'LIVE', source: '/api/turn meta.advisors', ts: Date.now() }); this.#renderAdv(); }
  #advTurn(text, am, d, done, errStatus) { this.advLog.unshift({ ts: Date.now(), kind: errStatus ? errStatus : 'ход', text: `${d.label}: «${text.slice(0, 40)}» → ${am.via}`, prompt: text }); this.advLog = this.advLog.slice(0, 30); this.#renderAdv(); }
  #renderAdv() { const ol = this.$('#advLog'); if (!ol) return;
    ol.innerHTML = this.advLog.map((l, i) => `<li><time class="mono">${new Date(l.ts).toLocaleTimeString('ru-RU')}</time> <span class="k">${esc(l.kind)}</span> ${esc(l.text)} ${l.prompt ? `<wa-button size="s" appearance="plain" data-pin-adv="${i}" aria-label="Закрепить запрос в заготовках">${icon('pin', 14)}<span class="sr-only">Закрепить запрос в заготовках</span></wa-button>` : ''}</li>`).join('') || '<li class="dim">Журнал пуст: ходов в этой сессии не было.</li>';
    ol.onclick = (e) => { const b = e.target.closest('[data-pin-adv]'); if (!b) return; const l = this.advLog[+b.dataset.pinAdv], a = LS.j('nox.chat.tpl', []); a.push({ id: uid(), text: l.prompt, pinned: true, ts: Date.now() }); LS.w('nox.chat.tpl', a); this.#renderTpl(); this.#out('Закреплено в заготовках.'); }; }
  #mood(r) { const el = this.$('#wMood'); if (!el) return; const d = r.data?.data;
    if (r.cls.status !== 'LIVE' || !d || !d.scene) { el.innerHTML = `н/д <nox-state status="${r.cls.status === 'LIVE' ? 'NA' : r.cls.status}" reason="${esc(r.cls.reason || 'нет данных настроения')}" source="/v7/state/mood_ui" compact></nox-state>`; return; }
    el.innerHTML = `${esc(d.label || d.mood || 'настроение')} <nox-state status="LIVE" source="/v7/state/mood_ui" compact></nox-state>`; }
}
customElements.define('nox-chat', NoxChat);
