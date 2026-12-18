/* <nox-market> — Маркет приложений NOX (ТЗ v2). Тулбар сверху · скролл-тело · нижнее меню.
   Без зависимостей. Данные через provider.load(); по умолчанию макет (mock). Модерация: поле item.moderation==='blocked' не отображается (на сервере — основной фильтр). */
import { mockCatalog } from './mock-catalog.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const IC = {
  home: '<path d="M4 11l8-7 8 7M6 10v10h12V10"/>', apps: '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
  themes: '<path d="M12 3l2.6 5.6 6 .8-4.4 4.2 1.1 6L12 16.7 6.7 19.6l1.1-6L3.4 9.4l6-.8z"/>', feed: '<path d="M5 6h14M5 12h14M5 18h9"/>', lib: '<path d="M5 4v16M10 4v16M15 5l4 15"/>',
  search: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4-4"/>', user: '<circle cx="12" cy="9" r="3.5"/><path d="M5 20c1-4 4-5.5 7-5.5s6 1.5 7 5.5"/>', filter: '<path d="M4 6h16M7 12h10M10 18h4"/>',
  l: '<path d="M14 6l-6 6 6 6"/>', r: '<path d="M10 6l6 6-6 6"/>'
};
const svg = (k) => `<svg viewBox="0 0 24 24" aria-hidden="true">${IC[k]}</svg>`;
const TABS = [['home', 'Главная', 'home'], ['apps', 'Приложения', 'apps'], ['themes', 'Подборки', 'themes'], ['feed', 'Лента', 'feed'], ['lib', 'Библиотека', 'lib']];
const statusText = (a) => (a.status === 'installed' ? 'Установлено' : a.status === 'mock' ? 'Макет' : a.price === 0 ? 'Бесплатно' : a.price == null ? 'Нет данных' : String(a.price));

class NoxMarket extends HTMLElement {
  provider = null; data = null; tab = 'home'; chip = 'Все'; q = '';
  connectedCallback() {
    this.provider ||= { load: async () => mockCatalog() };
    this.innerHTML = `<header class="mk-tb" role="banner"><a class="mk-logo" href="#/market" aria-label="NOX Маркет">NOX<span> · <b>Маркет</b></span></a>
      <form class="mk-search" role="search"><span aria-hidden="true">${svg('search').replace('<svg', '<svg width="20" height="20" stroke="currentColor" fill="none" stroke-width="1.75"')}</span><input type="search" aria-label="Поиск по маркету" placeholder="Ищите приложения, подборки, ленту" autocomplete="off"></form>
      <button class="mk-ib" data-a="filter" aria-label="Фильтры">${svg('filter').replace('<svg', '<svg width="22" height="22" stroke="currentColor" fill="none" stroke-width="1.75"')}</button>
      <button class="mk-ib" data-a="profile" aria-label="Профиль">${svg('user').replace('<svg', '<svg width="22" height="22" stroke="currentColor" fill="none" stroke-width="1.75"')}</button></header>
      <div class="mk-off" role="status" hidden>Нет сети — показана сохранённая версия</div>
      <main class="mk-body" tabindex="-1"><div class="mk-wrap"></div></main>
      <nav class="mk-nav" aria-label="Разделы маркета">${TABS.map(([id, l, i]) => `<button data-tab="${id}" ${id === 'home' ? 'aria-current="page"' : ''}>${svg(i)}<span>${l}</span></button>`).join('')}</nav>`;
    this.body = this.querySelector('.mk-body'); this.wrap = this.querySelector('.mk-wrap'); this.off = this.querySelector('.mk-off');
    this.addEventListener('click', (e) => this.onClick(e));
    this.querySelector('.mk-search').addEventListener('submit', (e) => { e.preventDefault(); this.q = this.querySelector('input').value.trim().toLowerCase(); this.tab = 'apps'; this.syncNav(); this.render(); });
    this.querySelector('input').addEventListener('input', (e) => { if (!e.target.value) { this.q = ''; this.render(); } });
    this.addEventListener('pointerover', (e) => this.hover(e)); this.addEventListener('pointerout', (e) => { if (e.pointerType === 'mouse' && !e.relatedTarget?.closest?.('.mk-pop,.mk-tile')) this.closePop(); });
    this.addEventListener('contextmenu', (e) => { if (e.target.closest('.mk-tile') && e.pointerType === 'touch') e.preventDefault(); });
    let t; this.addEventListener('pointerdown', (e) => { const el = e.target.closest('.mk-tile'); if (el && e.pointerType !== 'mouse') t = setTimeout(() => this.pop(el), 450); });
    ['pointerup', 'pointermove', 'pointercancel'].forEach((ev) => this.addEventListener(ev, () => clearTimeout(t)));
    this.addEventListener('keydown', (e) => { if (e.key === 'Escape') { this.closePop(); this.closeApp(); } });
    this._net = () => { this.off.hidden = navigator.onLine; }; addEventListener('online', this._net); addEventListener('offline', this._net); this._net();
    this.load();
  }
  disconnectedCallback() { removeEventListener('online', this._net); removeEventListener('offline', this._net); }
  async load() {
    this.skeleton(); this.ac?.abort(); this.ac = new AbortController();
    try { const d = await this.provider.load(this.ac.signal); this.data = d; this.render(); }
    catch (err) { if (err.name === 'AbortError') return; this.wrap.innerHTML = `<div class="mk-state" role="alert"><p>Не удалось загрузить каталог.</p><button class="mk-btn" data-a="retry">Повторить</button></div>`; }
  }
  skeleton() { this.wrap.setAttribute('aria-busy', 'true'); this.wrap.innerHTML = `<div class="mk-sk hero"></div><div style="display:flex;gap:14px;overflow:hidden">${'<div class="mk-sk tile"></div>'.repeat(8)}</div>`; }
  ok(a) { return a.moderation !== 'blocked'; }
  all() { return (this.data?.shelves || []).flatMap((s) => s.items).filter((a) => this.ok(a)); }
  tile(a) { const l = (String(a.name).match(/\d+/) || [esc(a.name).slice(0, 1)])[0]; return `<button class="mk-tile" data-app="${esc(a.id)}" style="--hu:${a.hue ?? 220}" aria-label="${esc(a.name)}, ${esc(a.genre)}, ${statusText(a)}">${(a.badges || []).slice(0, 1).map((b) => `<span class="mk-bdg">${esc(b)}</span>`).join('')}<span class="mk-ico"><i>${l}</i></span><span class="mk-tm"><b>${esc(a.name)}</b><small>${esc(a.genre)}</small><span class="mk-st">${statusText(a)}</span></span></button>`; }
  shelf(s) { const items = s.items.filter((a) => this.ok(a)); if (!items.length) return ''; return `<section class="mk-shelf" aria-labelledby="sh-${s.id}"><div class="mk-shelf-h"><h3 id="sh-${s.id}">${esc(s.title)}</h3><button class="go" data-a="more" data-id="${s.id}" aria-label="Все: ${esc(s.title)}">›</button><span class="sp"></span><button class="mk-ib" data-scroll="-1" aria-label="Назад">${svg('l')}</button><button class="mk-ib" data-scroll="1" aria-label="Вперёд">${svg('r')}</button></div><div class="mk-track" role="list" tabindex="0" aria-label="${esc(s.title)}">${items.map((a) => `<div role="listitem" style="display:contents">${this.tile(a)}</div>`).join('')}</div></section>`; }
  hero() { const h = this.data.hero || []; if (!h.length) return ''; return `<section class="mk-hero" aria-roledescription="карусель" aria-label="Витрина"><button class="mk-arr l" data-hero="-1" aria-label="Предыдущий слайд">${svg('l')}</button><div class="mk-hero-track" tabindex="0">${h.map((s, i) => `<article class="mk-slide" data-i="${i}" style="--hu:${s.hue ?? 220}">${s.mock ? '<span class="mk-mock">макет</span>' : ''}<h2>${esc(s.title)}</h2><p>${esc(s.text)}</p><button class="mk-btn" data-app="${esc(s.appId)}">Подробнее</button></article>`).join('')}</div><button class="mk-arr r" data-hero="1" aria-label="Следующий слайд">${svg('r')}</button><div class="mk-dots">${h.map((_, i) => `<button data-dot="${i}" aria-label="Слайд ${i + 1}" ${i ? '' : 'aria-current="true"'}></button>`).join('')}</div></section>`; }
  chips() { return `<div class="mk-chips" role="group" aria-label="Категории">${(this.data.chips || []).map((c) => `<button class="mk-chip" data-chip="${esc(c)}" aria-pressed="${c === this.chip}">${esc(c)}</button>`).join('')}</div>`; }
  cols() { return `<div class="mk-cols">${(this.data.collections || []).map((c) => `<a class="mk-col" href="#/market/collection/${esc(c.id)}" data-a="col" style="--hu:${c.hue ?? 220}">${esc(c.title)}</a>`).join('')}</div>`; }
  feed(from = 0, to = 20) { const f = this.data.feed || []; return f.slice(from, to).map((p) => `<article class="mk-post"><span class="mk-ico" style="--hu:${p.hue ?? 220}"><i>${esc(p.title).slice(0, 1)}</i></span><div><b>${esc(p.title)}</b><p>${esc(p.text)}</p></div></article>`).join(''); }
  empty(t) { return `<div class="mk-state"><p>${t}</p></div>`; }
  render() {
    if (!this.data) return; this.wrap.removeAttribute('aria-busy'); const d = this.data; let h = '';
    const t = this.tab;
    if (t === 'home') h = this.hero() + this.chips() + d.shelves.slice(0, 2).map((s) => this.shelf(s)).join('') + this.cols() + d.shelves.slice(2).map((s) => this.shelf(s)).join('') + `<section><h3 class="mk-h1" style="font-size:20px">Лента</h3><div class="mk-feed">${this.feed(0, 5)}</div></section>`;
    else if (t === 'apps') { let it = this.all(); if (this.chip !== 'Все') it = it.filter((a) => a.genre === this.chip); if (this.q) it = it.filter((a) => (a.name + ' ' + a.genre).toLowerCase().includes(this.q)); h = `<h1 class="mk-h1">Приложения</h1>${this.chips()}` + (it.length ? `<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--mk-tile),1fr));gap:14px">${it.map((a) => this.tile(a).replace('class="mk-tile"', 'class="mk-tile" style="flex:none"')).join('')}</div>` : this.empty(this.q ? 'Ничего не найдено' : 'В этой категории пока нет приложений')); }
    else if (t === 'themes') h = `<h1 class="mk-h1">Подборки</h1>${this.cols()}` + d.shelves.map((s) => this.shelf(s)).join('');
    else if (t === 'feed') { h = `<h1 class="mk-h1">Лента</h1><div class="mk-feed">${this.feed(0, 20)}</div><div class="mk-more" style="height:1px"></div>`; this.feedN = 20; }
    else if (t === 'lib') h = `<h1 class="mk-h1">Библиотека</h1>` + this.empty('Установленных приложений нет. Загрузки и обновления появятся здесь.');
    this.wrap.innerHTML = h; this.body.scrollTop = 0; this.bind();
  }
  bind() {
    const ht = this.wrap.querySelector('.mk-hero-track'); if (ht) { ht.addEventListener('scroll', () => { const i = Math.round(ht.scrollLeft / (ht.firstElementChild.offsetWidth + 14)); this.wrap.querySelectorAll('.mk-dots button').forEach((b, k) => b.setAttribute('aria-current', k === i)); }, { passive: true }); this.heroTimer && clearInterval(this.heroTimer); if (!matchMedia('(prefers-reduced-motion:reduce)').matches) { this.heroTimer = setInterval(() => { if (!this.matches(':hover,:focus-within') && this.tab === 'home') this.heroGo(1, true); }, 7000); } }
    const m = this.wrap.querySelector('.mk-more'); if (m) { this.io?.disconnect(); this.io = new IntersectionObserver(([e]) => { if (e.isIntersecting && this.feedN < (this.data.feed || []).length) { m.previousElementSibling.insertAdjacentHTML('beforeend', this.feed(this.feedN, this.feedN + 15)); this.feedN += 15; } }, { root: this.body, rootMargin: '600px' }); this.io.observe(m); }
  }
  heroGo(d, wrap) { const ht = this.wrap.querySelector('.mk-hero-track'); if (!ht) return; const w = ht.firstElementChild.offsetWidth + 14; const max = ht.scrollWidth - ht.clientWidth; let x = ht.scrollLeft + d * w; if (wrap && x > max + 4) x = 0; ht.scrollTo({ left: x, behavior: 'smooth' }); }
  syncNav() { this.querySelectorAll('.mk-nav button').forEach((b) => (b.dataset.tab === this.tab ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'))); }
  onClick(e) {
    const t = e.target;
    const tab = t.closest('[data-tab]'); if (tab) { this.tab = tab.dataset.tab; this.closeApp(); this.syncNav(); this.render(); return; }
    const chip = t.closest('[data-chip]'); if (chip) { this.chip = chip.dataset.chip; this.render(); return; }
    const sc = t.closest('[data-scroll]'); if (sc) { const tr = sc.closest('.mk-shelf').querySelector('.mk-track'); tr.scrollBy({ left: +sc.dataset.scroll * tr.clientWidth * .85, behavior: 'smooth' }); return; }
    const hg = t.closest('[data-hero]'); if (hg) { this.heroGo(+hg.dataset.hero); return; }
    const dot = t.closest('[data-dot]'); if (dot) { const ht = this.wrap.querySelector('.mk-hero-track'); ht.scrollTo({ left: +dot.dataset.dot * (ht.firstElementChild.offsetWidth + 14), behavior: 'smooth' }); return; }
    const app = t.closest('[data-app]'); if (app && !t.closest('.mk-pop [data-a]')) { this.openApp(app.dataset.app); return; }
    const a = t.closest('[data-a]')?.dataset.a;
    if (a === 'retry') this.load(); else if (a === 'more') { this.tab = 'apps'; this.syncNav(); this.render(); } else if (a === 'col') { e.preventDefault(); this.tab = 'apps'; this.syncNav(); this.render(); }
    else if (a === 'install') this.toast('Макет: установка не подключена (нужно решение владельца)'); else if (a === 'filter') this.toast('Фильтры: в разработке'); else if (a === 'profile') this.toast('Профиль: подключение к NOX — по решению владельца'); else if (a === 'close') this.closeApp(); else if (a === 'more-pop') { this.closePop(); this.openApp(t.closest('[data-id]').dataset.id); }
    if (!t.closest('.mk-pop,.mk-tile')) this.closePop();
  }
  find(id) { return this.all().find((a) => a.id === id) || null; }
  hover(e) { if (e.pointerType !== 'mouse') return; const el = e.target.closest('.mk-tile'); if (el && !this.pe) { clearTimeout(this.ht); this.ht = setTimeout(() => this.pop(el), 500); } if (!el) clearTimeout(this.ht); }
  pop(el) { this.closePop(); const a = this.find(el.dataset.app); if (!a) return; const r = el.getBoundingClientRect(); const p = document.createElement('div'); p.className = 'mk-pop'; p.dataset.id = a.id; p.setAttribute('role', 'dialog'); p.setAttribute('aria-label', a.name);
    p.innerHTML = `<b>${esc(a.name)}</b><small style="color:var(--mk-dim)">${esc(a.genre)}</small><span>${esc(a.desc || 'Описания нет')}</span><button class="mk-btn" data-a="install">Установить</button><button class="mk-btn ghost" data-a="more-pop">Дополнительно…</button>`;
    p.style.left = Math.max(8, Math.min(innerWidth - 308, r.right + 8 > innerWidth - 308 ? r.left - 308 : r.right + 8)) + 'px'; p.style.top = Math.max(8, Math.min(innerHeight - 240, r.top)) + 'px'; this.appendChild(p); this.pe = p; p.addEventListener('pointerleave', () => this.closePop()); }
  closePop() { clearTimeout(this.ht); this.pe?.remove(); this.pe = null; }
  openApp(id) { const a = this.find(id); this.closeApp(); const s = document.createElement('section'); s.className = 'mk-app'; s.setAttribute('aria-label', 'Приложение');
    s.innerHTML = a ? `<div class="mk-wrap" style="max-width:900px"><button class="mk-btn ghost" data-a="close">‹ Назад</button><div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap"><span class="mk-ico" style="--hu:${a.hue ?? 220};width:120px;border-radius:24px;aspect-ratio:1"><i>${(String(a.name).match(/\d+/) || [esc(a.name).slice(0, 1)])[0]}</i></span><div><h1 class="mk-h1">${esc(a.name)}</h1><small style="color:var(--mk-dim)">${esc(a.genre)} · ${statusText(a)}</small></div></div><button class="mk-btn" data-a="install">Установить</button><section><h3>Описание</h3><p>${esc(a.desc || 'Нет данных')}</p></section><section><h3>Рейтинг и отзывы</h3><p style="color:var(--mk-dim)">Нет данных. Показываем только реальные отзывы и установки.</p></section></div>` : `<div class="mk-wrap">${this.empty('Приложение не найдено')}<button class="mk-btn ghost" data-a="close">Назад</button></div>`;
    this.appendChild(s); s.querySelector('button')?.focus(); }
  closeApp() { this.querySelector('.mk-app')?.remove(); }
  toast(m) { this.querySelector('.mk-toast')?.remove(); const t = document.createElement('div'); t.className = 'mk-toast'; t.setAttribute('role', 'status'); t.textContent = m; this.appendChild(t); setTimeout(() => t.remove(), 3200); }
}
if (!customElements.get('nox-market')) customElements.define('nox-market', NoxMarket);
export { NoxMarket };
