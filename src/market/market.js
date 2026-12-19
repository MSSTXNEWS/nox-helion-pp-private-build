import { applyCssVars } from '../lib/cssvars.js';
/* <nox-market> — Маркет приложений NOX (ТЗ v2). Тулбар сверху · скролл-тело · нижнее меню.
   Без зависимостей. Данные через provider.load(); по умолчанию реальный каталог (noxCatalog из реестра ROUTES). Макет (mock-catalog) включается только флагом ?mock=1. Модерация: поле item.moderation==='blocked' не отображается (на сервере — основной фильтр). */
import { noxCatalog } from './nox-catalog.js';
import { STATUS_LABEL } from './tiles-data.js';
import { sourceProvider } from './tiles-source.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/tiles-variants.css');
/* макет подгружается только при ?mock=1 (dynamic import, в обычной сборке не грузится) */
const USE_MOCK = /[?&]mock=1(?!\d)/.test(location.href);
import { icon } from '../icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const IC = {
  home: '<path d="M4 11l8-7 8 7M6 10v10h12V10"/>', apps: '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
  themes: '<path d="M12 3l2.6 5.6 6 .8-4.4 4.2 1.1 6L12 16.7 6.7 19.6l1.1-6L3.4 9.4l6-.8z"/>', feed: '<path d="M5 6h14M5 12h14M5 18h9"/>', lib: '<path d="M5 4v16M10 4v16M15 5l4 15"/>',
  search: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4-4"/>', user: '<circle cx="12" cy="9" r="3.5"/><path d="M5 20c1-4 4-5.5 7-5.5s6 1.5 7 5.5"/>', filter: '<path d="M4 6h16M7 12h10M10 18h4"/>',
  l: '<path d="M14 6l-6 6 6 6"/>', r: '<path d="M10 6l6 6-6 6"/>'
};
const svg = (k) => `<svg viewBox="0 0 24 24" aria-hidden="true">${IC[k]}</svg>`;
const TABS = [['home', 'Главная'], ['apps', 'Сервисы'], ['themes', 'Подборки'], ['feed', 'Лента'], ['lib', 'Библиотека']];
const statusText = (a) => STATUS_LABEL[a.status] || STATUS_LABEL['no-data']; /* статус — только из реального поля маршрута; цен и скидок нет */
const glyph = (a, n = 28) => (a.icon ? icon(a.icon, n) : `<i>${(String(a.name).match(/\d+/) || [esc(a.name).slice(0, 1)])[0]}</i>`);
/* Мини-приложения: разделы-страницы NOX с простым mount(el) монтируются прямо в странице сервиса (тот же origin, без iframe) */
const EMBED = ['layers', 'flow', 'vedit', 'persona', 'draw', 'ai'];
const REDUCED = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
const BEH = () => (REDUCED() ? 'auto' : 'smooth');

class NoxMarket extends HTMLElement {
  sc() { for (let e = this.parentElement; e; e = e.parentElement) { const o = getComputedStyle(e).overflowY; if (o === 'auto' || o === 'scroll') return e; } return null; }
  #unEmbed = null; provider = null; data = null; tab = 'home'; chip = 'Все'; q = '';
  connectedCallback() {
    this.setAttribute('data-variant', document.documentElement.getAttribute('data-tiles') || 'vk'); /* совместимость с a11y-tiles.css / контраст-правилами */
    this.provider ||= USE_MOCK ? { load: async () => (await import('./mock-catalog.js')).mockCatalog() } : sourceProvider(() => noxCatalog());
    this.innerHTML = `<div class="mk-off" role="status" hidden>Нет сети — показана сохранённая версия</div>
      <div class="mk-top"><div class="mk-seg" role="group" aria-label="Разделы маркета">${TABS.map(([id, l]) => `<button data-tab="${id}" ${id === 'home' ? 'aria-current="page"' : ''}>${l}</button>`).join('')}</div>
      <form class="mk-search" role="search"><span aria-hidden="true">${svg('search').replace('<svg', '<svg width="20" height="20" stroke="currentColor" fill="none" stroke-width="1.75"')}</span><input type="search" aria-label="Поиск по маркету" placeholder="Ищите приложения, подборки, ленту" autocomplete="off"></form></div>
      <div class="mk-wrap"></div>`;
    this.wrap = this.querySelector('.mk-wrap'); this.off = this.querySelector('.mk-off');
    this.addEventListener('click', (e) => this.onClick(e));
    this.querySelector('.mk-search').addEventListener('submit', (e) => { e.preventDefault(); this.q = this.querySelector('input').value.trim().toLowerCase(); this.tab = 'apps'; this.syncNav(); this.render(); });
    this.querySelector('input').addEventListener('input', (e) => { if (!e.target.value) { this.q = ''; this.render(); } });
    this.addEventListener('pointerover', (e) => this.hover(e)); this.addEventListener('pointerout', (e) => { if (e.pointerType === 'mouse' && !e.relatedTarget?.closest?.('.mk-pop,.mk-tile')) this.closePop(); });
    this.addEventListener('contextmenu', (e) => { if (e.target.closest('.mk-tile') && e.pointerType === 'touch') e.preventDefault(); });
    let t; this.addEventListener('pointerdown', (e) => { const el = e.target.closest('.mk-tile'); if (el && e.pointerType !== 'mouse') t = setTimeout(() => this.pop(el), 450); });
    ['pointerup', 'pointermove', 'pointercancel'].forEach((ev) => this.addEventListener(ev, () => clearTimeout(t)));
    this.addEventListener('keydown', (e) => { if (e.key === 'Escape') { this.closePop(); if (this.app) { this.app = null; this.render(); } } });
    this._net = () => { this.off.hidden = navigator.onLine; }; addEventListener('online', this._net); addEventListener('offline', this._net); this._net();
    this.load();
  }
  disconnectedCallback() { this.#unEmbed?.(); removeEventListener('online', this._net); removeEventListener('offline', this._net); }
  async load() {
    this.skeleton(); this.ac?.abort(); this.ac = new AbortController();
    try { const d = await this.provider.load(this.ac.signal); this.data = d; this.render(); }
    catch (err) { if (err.name === 'AbortError') return; this.wrap.innerHTML = `<div class="mk-state" role="alert"><p>Не удалось загрузить каталог.</p><button class="mk-btn" data-a="retry">Повторить</button></div>`; }
  }
  skeleton() { this.wrap.setAttribute('aria-busy', 'true'); this.wrap.innerHTML = `<div class="mk-sk hero"></div><div class="mk-skrow">${'<div class="mk-sk tile"></div>'.repeat(8)}</div>`; }
  ok(a) { return a.moderation !== 'blocked'; }
  all() { return (this.data?.shelves || []).flatMap((s) => s.items).filter((a) => this.ok(a)); }
  tile(a) { const has = !!a.icon; const href = a.href || '#/' + a.id; return `<div class="mk-cell"><button class="mk-tile" data-app="${esc(a.id)}" data-cv-hu="${a.hue ?? 220}" data-state="${has ? 'ok' : 'no-data'}" data-status="${esc(a.status || 'no-data')}" aria-label="${esc(a.name)}, ${esc(a.genre)}, ${statusText(a)}"><span class="mk-ico">${has ? glyph(a) : '<span class="mk-nodata">Нет данных</span>'}</span>${a.events != null ? `<span class="mk-cnt" aria-label="событий: ${a.events}">${a.events}</span>` : ''}<span class="mk-tm"><b>${esc(a.name)}</b><small>${esc(a.genre)}</small><span class="mk-st">${statusText(a)}</span></span></button><a class="mk-qa" href="${esc(href)}" aria-label="Открыть: ${esc(a.name)}">Открыть</a></div>`; }
  shelf(s) { const items = s.items.filter((a) => this.ok(a)); if (!items.length) return ''; return `<section class="mk-shelf" aria-labelledby="sh-${s.id}"><div class="mk-shelf-h"><h3 id="sh-${s.id}">${esc(s.title)}</h3><button class="go" data-a="more" data-id="${s.id}" aria-label="Все: ${esc(s.title)}">›</button><span class="sp"></span><button class="mk-ib" data-scroll="-1" aria-label="Назад">${svg('l')}</button><button class="mk-ib" data-scroll="1" aria-label="Вперёд">${svg('r')}</button></div><div class="mk-track" tabindex="0" role="group" aria-label="${esc(s.title)}">${items.map((a) => `${this.tile(a)}`).join('')}</div></section>`; }
  hero() { const h = this.data.hero || []; if (!h.length) return ''; return `<section class="mk-hero" aria-roledescription="карусель" aria-label="Сервисы NOX"><button class="mk-arr l" data-hero="-1" aria-label="Предыдущий слайд">${svg('l')}</button><div class="mk-hero-track" tabindex="0">${h.map((s, i) => `<article class="mk-slide" data-i="${i}" data-cv-hu="${s.hue ?? 220}">${s.mock ? '<span class="mk-mock">макет</span>' : ''}<h2>${esc(s.title)}</h2><p>${esc(s.text)}</p><button class="mk-btn" data-app="${esc(s.appId)}">Подробнее</button></article>`).join('')}</div><button class="mk-arr r" data-hero="1" aria-label="Следующий слайд">${svg('r')}</button><div class="mk-dots">${h.map((_, i) => `<button data-dot="${i}" aria-label="Слайд ${i + 1}" ${i ? '' : 'aria-current="true"'}></button>`).join('')}</div></section>`; }
  chips() { return `<div class="mk-chips" role="group" aria-label="Категории">${(this.data.chips || []).map((c) => `<button class="mk-chip" data-chip="${esc(c)}" aria-pressed="${c === this.chip}">${esc(c)}</button>`).join('')}</div>`; }
  cols() { if (!(this.data.collections || []).length) return ''; return `<div class="mk-cols">${(this.data.collections || []).map((c) => `<a class="mk-col" href="#/market/collection/${esc(c.id)}" data-a="col" data-cv-hu="${c.hue ?? 220}">${esc(c.title)}</a>`).join('')}</div>`; }
  feed(from = 0, to = 20) { const f = this.data.feed || []; return f.slice(from, to).map((p) => `<article class="mk-post"><span class="mk-ico" data-cv-hu="${p.hue ?? 220}"><i>${esc(p.title).slice(0, 1)}</i></span><div><b>${esc(p.title)}</b><p>${esc(p.text)}</p></div></article>`).join(''); }
  empty(t) { return `<div class="mk-state"><p>${t}</p></div>`; }
  render() {
    if (!this.data) return; this.wrap.removeAttribute('aria-busy'); const d = this.data; let h = '';
    const t = this.tab;
    if (this.app) { this.wrap.innerHTML = this.appScreen(this.app); applyCssVars(this.wrap); this.bind(); (this.sc() || document.scrollingElement).scrollTop = 0; this.wrap.querySelector('button')?.focus(); return; }
    if (t === 'home') h = this.hero() + this.chips() + d.shelves.slice(0, 2).map((s) => this.shelf(s)).join('') + this.cols() + d.shelves.slice(2).map((s) => this.shelf(s)).join('') + `<section><h3 class="mk-h2">Лента</h3>${(d.feed || []).length ? `<div class="mk-feed">${this.feed(0, 5)}</div>` : this.empty('Событий пока нет.')}</section>`;
    else if (t === 'apps') { let it = this.all(); if (this.chip !== 'Все') it = it.filter((a) => a.genre === this.chip); if (this.q) it = it.filter((a) => (a.name + ' ' + a.genre).toLowerCase().includes(this.q)); h = `<h1 class="mk-h1">Сервисы</h1>${this.chips()}` + (it.length ? `<div class="mk-grid">${it.map((a) => this.tile(a)).join('')}</div>` : this.empty(this.q ? 'Ничего не найдено' : 'В этой категории пока нет приложений')); }
    else if (t === 'themes') h = `<h1 class="mk-h1">Подборки</h1>${this.cols()}` + d.shelves.map((s) => this.shelf(s)).join('');
    else if (t === 'feed') { h = `<h1 class="mk-h1">Лента</h1>` + ((d.feed || []).length ? `<div class="mk-feed">${this.feed(0, 20)}</div><div class="mk-more"></div>` : this.empty('Событий пока нет. Лента заполнится, когда появятся реальные обновления.')); this.feedN = 20; }
    else if (t === 'lib') h = `<h1 class="mk-h1">Библиотека</h1>` + this.empty('Разделы NOX встроены и не требуют установки. Отдельных установленных приложений пока нет.') + '<p><a class="mk-btn ghost" href="#/downloads">Открыть «Загрузки»</a></p>';
    this.wrap.innerHTML = h; applyCssVars(this.wrap); (this.sc() || document.scrollingElement).scrollTop = 0; this.bind();
  }
  bind() {
    const ht = this.wrap.querySelector('.mk-hero-track'); if (ht) { ht.addEventListener('scroll', () => { const i = Math.round(ht.scrollLeft / (ht.firstElementChild.offsetWidth + 14)); this.wrap.querySelectorAll('.mk-dots button').forEach((b, k) => b.setAttribute('aria-current', k === i)); }, { passive: true }); this.heroTimer && clearInterval(this.heroTimer); if (!REDUCED()) { this.heroTimer = setInterval(() => { if (!this.matches(':hover,:focus-within') && this.tab === 'home') this.heroGo(1, true); }, 7000); } }
    const m = this.wrap.querySelector('.mk-more'); if (m) { this.io?.disconnect(); this.io = new IntersectionObserver(([e]) => { if (e.isIntersecting && this.feedN < (this.data.feed || []).length) { m.previousElementSibling.insertAdjacentHTML('beforeend', this.feed(this.feedN, this.feedN + 15)); applyCssVars(m.previousElementSibling); this.feedN += 15; } }, { root: this.sc(), rootMargin: '600px' }); this.io.observe(m); }
  }
  heroGo(d, wrap) { const ht = this.wrap.querySelector('.mk-hero-track'); if (!ht) return; const w = ht.firstElementChild.offsetWidth + 14; const max = ht.scrollWidth - ht.clientWidth; let x = ht.scrollLeft + d * w; if (wrap && x > max + 4) x = 0; ht.scrollTo({ left: x, behavior: BEH() }); }
  syncNav() { this.querySelectorAll('.mk-seg button').forEach((b) => (b.dataset.tab === this.tab ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'))); }
  onClick(e) {
    const t = e.target;
    const tab = t.closest('[data-tab]'); if (tab) { this.tab = tab.dataset.tab; this.app = null; this.syncNav(); this.render(); return; }
    const chip = t.closest('[data-chip]'); if (chip) { this.chip = chip.dataset.chip; this.render(); return; }
    const sc = t.closest('[data-scroll]'); if (sc) { const tr = sc.closest('.mk-shelf').querySelector('.mk-track'); tr.scrollBy({ left: +sc.dataset.scroll * tr.clientWidth * .85, behavior: BEH() }); return; }
    const hg = t.closest('[data-hero]'); if (hg) { this.heroGo(+hg.dataset.hero); return; }
    const dot = t.closest('[data-dot]'); if (dot) { const ht = this.wrap.querySelector('.mk-hero-track'); ht.scrollTo({ left: +dot.dataset.dot * (ht.firstElementChild.offsetWidth + 14), behavior: BEH() }); return; }
    const app = t.closest('[data-app]'); if (app && !t.closest('.mk-pop [data-a]')) { this.openApp(app.dataset.app); return; }
    const a = t.closest('[data-a]')?.dataset.a;
    if (a === 'retry') this.load(); else if (a === 'more') { this.tab = 'apps'; this.syncNav(); this.render(); } else if (a === 'col') { e.preventDefault(); this.tab = 'apps'; this.syncNav(); this.render(); }
    else if (a === 'embed') { const id = t.closest('[data-id]').dataset.id, box = this.querySelector('#mkEmbed'), btn = t.closest('[data-a]'); this.#unEmbed?.(); if (!box.hidden) { box.hidden = true; box.innerHTML = ''; btn.setAttribute('aria-expanded', 'false'); this.#unEmbed = null; return; }
      box.hidden = false; box.innerHTML = '<p class="mk-dim" role="status">Загрузка…</p>'; btn.setAttribute('aria-expanded', 'true');
      import('../pages/' + (id === 'status' || id === 'ai' ? id : id) + '.js').then(async (m) => { if (typeof m.mount !== 'function') { box.innerHTML = '<p class="mk-dim">Встроенный вид недоступен: откройте раздел.</p>'; return; } box.innerHTML = ''; const off = await m.mount(box, { route: { id } }); this.#unEmbed = typeof off === 'function' ? off : null; })
        .catch((e) => { box.innerHTML = '<p class="mk-dim" role="alert">Не удалось загрузить: ' + esc(String(e.message || e).slice(0, 100)) + '</p>'; }); }
    else if (a === 'pin') { const id = t.closest('[data-id]').dataset.id; let f = []; try { f = JSON.parse(localStorage.getItem('nox.fav')) || []; } catch { /* */ } f = f.includes(id) ? f.filter((x) => x !== id) : [...f, id]; try { localStorage.setItem('nox.fav', JSON.stringify(f)); } catch { this.toast('Хранилище недоступно'); } this.render(); }
    else if (a === 'copy') { const u = new URL(t.closest('[data-href]').dataset.href, location.href).href; (navigator.clipboard?.writeText(u) || Promise.reject()).then(() => this.toast('Ссылка скопирована'), () => this.toast('Не удалось скопировать')); } else if (a === 'close') { this.app = null; this.render(); } else if (a === 'more-pop') { this.closePop(); this.openApp(t.closest('[data-id]').dataset.id); }
    if (!t.closest('.mk-pop,.mk-tile')) this.closePop();
  }
  find(id) { return this.all().find((a) => a.id === id) || null; }
  hover(e) { if (e.pointerType !== 'mouse') return; const el = e.target.closest('.mk-tile'); if (el && !this.pe) { clearTimeout(this.ht); this.ht = setTimeout(() => this.pop(el), 500); } if (!el) clearTimeout(this.ht); }
  pop(el) { this.closePop(); const a = this.find(el.dataset.app); if (!a) return; const r = el.getBoundingClientRect(); const p = document.createElement('div'); p.className = 'mk-pop'; p.dataset.id = a.id; p.setAttribute('role', 'dialog'); p.setAttribute('aria-label', a.name);
    p.innerHTML = `<b>${esc(a.name)}</b><small class="mk-dim">${esc(a.genre)}</small><span>${esc(a.desc || 'Описания нет')}</span>${a.href ? `<a class="mk-btn" href="${esc(a.href)}">Открыть</a>` : `<button class="mk-btn" data-a="install">Установить</button>`}<button class="mk-btn ghost" data-a="more-pop">Дополнительно…</button>`;
    p.classList.add('nx-il-pop-pos'); p.style.setProperty('--pop-x', Math.max(8, Math.min(innerWidth - 308, r.right + 8 > innerWidth - 308 ? r.left - 308 : r.right + 8)) + 'px'); p.style.setProperty('--pop-y', Math.max(8, Math.min(innerHeight - 240, r.top)) + 'px'); this.appendChild(p); this.pe = p; p.addEventListener('pointerleave', () => this.closePop()); }
  closePop() { clearTimeout(this.ht); this.pe?.remove(); this.pe = null; }
  openApp(id) { this.app = id; this.render(); }
  appScreen(id) { const a = this.find(id);
    if (!a) return this.empty('Сервис не найден') + '<button class="mk-btn ghost" data-a="close">Назад</button>';
    const favs = (() => { try { return JSON.parse(localStorage.getItem('nox.fav')) || []; } catch { return []; } })(), pinned = favs.includes(a.id), href = a.href || '#/' + a.id;
    const rel = this.all().filter((x) => x.genre === a.genre && x.id !== a.id).slice(0, 6);
    return `<div class="mk-appv"><button class="mk-btn ghost" data-a="close">‹ Назад</button><div class="mk-apphead"><span class="mk-ico mk-bigico" data-cv-hu="${a.hue ?? 220}">${glyph(a, 56)}</span><div><h1 class="mk-h1">${esc(a.name)}</h1><small class="mk-dim">${esc(a.genre)} · <span class="mk-st" data-status="${esc(a.status || 'no-data')}">${statusText(a)}</span>${a.events != null ? ' · событий: ' + a.events : ''}</small></div></div>
      <div class="mk-qrow" role="group" aria-label="Быстрые действия"><a class="mk-btn" href="${esc(href)}">Открыть</a><button class="mk-btn ghost" data-a="pin" data-id="${esc(a.id)}" aria-pressed="${pinned}">${pinned ? 'Убрать из закреплённых' : 'Закрепить на главной'}</button><a class="mk-btn ghost" href="${esc(href)}" target="_blank" rel="noopener">В новой вкладке</a>${EMBED.includes(a.id) ? `<button class="mk-btn ghost" data-a="embed" data-id="${esc(a.id)}" aria-expanded="false">Встроенный вид</button>` : ''}<button class="mk-btn ghost" data-a="copy" data-href="${esc(href)}">Копировать ссылку</button></div>
      <div class="mk-embed" id="mkEmbed" hidden></div><section><h3>Описание</h3><p>${esc(a.desc || 'Нет данных')}</p></section>
      <section><h3>Состояние</h3><p class="mk-dim">${a.status === 'works' ? 'Раздел отвечает (по данным /v7/health/routes).' : a.status === 'hold' ? 'HOLD: раздел ждёт эндпоинта или решения.' : 'Нет данных: источник состояния не подключён.'}</p></section>
      ${rel.length ? `<section><h3>Рядом в группе «${esc(a.genre)}»</h3><div class="mk-chips">${rel.map((x) => `<button class="mk-chip" data-app="${esc(x.id)}">${esc(x.name)}</button>`).join('')}</div></section>` : ''}</div>`; }
  toast(m) { this.querySelector('.mk-toast')?.remove(); const t = document.createElement('div'); t.className = 'mk-toast'; t.setAttribute('role', 'status'); t.textContent = m; this.appendChild(t); setTimeout(() => t.remove(), 3200); }
}
if (!customElements.get('nox-market')) customElements.define('nox-market', NoxMarket);
export { NoxMarket };
