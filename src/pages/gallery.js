/* NOX · Фото-галерея (#/photo/gallery) по ref08 и тексту «полками по категориям, ещё N, карточка 320×380».
   Готовое: PhotoSwipe 5.4.4 (MIT, просмотр), justified-layout 4.1.0 (MIT, «ещё N»), Swiper (полки на телефоне), Dexie, augmented-ui + src/glass.css.
   Снимки лежат только в этом браузере; «Картины NOX» — наша графика из vendor/pics. */
import Dexie from '../../vendor/dexie/dexie.mjs';
import { esc, fmtBytes, loadScript } from '../lib/db.js';
import { tilt } from '../studios/media-fx.js';

const gdb = new Dexie('nox-gallery'); gdb.version(1).stores({ photos: '++id, addedAt' });
const V = new URL('../../vendor/', import.meta.url).href, pic = (n, t) => `${V}pics/${t ? 't/' : ''}${n}.webp`;
const ART = [['spire', 'Шпиль'], ['throne', 'Тронный зал'], ['canyon_night', 'Каньон'], ['bastion_dusk', 'Бастион в сумерках'], ['city_giedi', 'Город'], ['colonnade_night', 'Колоннада'], ['arena_night', 'Арена'], ['gate_night', 'Врата'], ['ziggurat_dusk', 'Зиккурат'], ['forge', 'Кузня'], ['wall_dusk', 'Стена'], ['bridge', 'Мост'], ['parade', 'Парад'], ['rings', 'Кольца'], ['studios', 'Мастерские'], ['voice', 'Голос']];
const GL = 'data-augmented-ui="tl-clip br-clip border"';
const css = (href) => { if (!document.querySelector(`link[href="${href}"]`)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; document.head.append(l); } };

export async function mount(host) {
  [V + 'augmented-ui/augmented-ui.min.css', new URL('../glass.css', import.meta.url).href, V + 'photoswipe/photoswipe.css', V + 'swiper/swiper-bundle.min.css', new URL('./gallery.css', import.meta.url).href].forEach(css);
  const { default: Lightbox } = await import('../../vendor/photoswipe/photoswipe-lightbox.esm.min.js');
  const narrow = matchMedia('(max-width: 759px)'), still = matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.createElement('div'); root.className = 'gal'; root.setAttribute('data-noart', '');
  root.innerHTML = `<nav class="gal-nav gl" ${GL} aria-label="Галерея"><button type="button" data-v="home" aria-current="page">Главная</button><button type="button" data-v="mine">Мои фото</button><button type="button" data-v="nox">Картины NOX</button><a href="#/photo">Фото-студия</a><input type="search" placeholder="Поиск по названию…" aria-label="Поиск по названию"></nav>
    <header class="gal-h"><h1>Галерея</h1><button type="button" class="gal-add gl gl-hot" ${GL}>+ Добавить фото</button><input type="file" accept="image/*" multiple hidden><p role="status"></p></header>
    <div class="gal-body"></div><div class="gal-card gl" ${GL} hidden></div>`;
  host.append(root); host.style.overflow = 'auto';
  const $ = (s) => root.querySelector(s), body = $('.gal-body'), card = $('.gal-card'), file = $('input[type=file]'), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  let urls = [], mine = [], view = 'home', q = '', hero = 0, swipers = [], timer = 0;
  const art = ART.map(([n, t]) => ({ key: 'a-' + n, name: t, src: pic(n), thumb: pic(n, 1), w: 1600, h: 1000, nox: true }));
  async function load() {
    urls.forEach(URL.revokeObjectURL); urls = [];
    const u = (b) => { const x = URL.createObjectURL(b); urls.push(x); return x; };
    mine = (await gdb.photos.orderBy('addedAt').reverse().toArray()).map((p) => ({ key: 'u-' + p.id, id: p.id, name: p.name, src: u(p.blob), thumb: u(p.thumb || p.blob), w: p.w, h: p.h, size: p.size, at: p.addedAt }));
  }
  /* настоящие размеры своих картин — по загруженной миниатюре */
  art.forEach((a) => { const i = new Image(); i.onload = () => { a.w = i.naturalWidth; a.h = i.naturalHeight; }; i.src = a.src; });
  const fit = (L) => L.filter((p) => !q || p.name.toLowerCase().includes(q));
  const shelves = () => (mine.length ? [
    ['recent', 'Недавние', fit(mine)], ['wide', 'Горизонтальные', fit(mine.filter((p) => p.w >= p.h))], ['tall', 'Вертикальные', fit(mine.filter((p) => p.w < p.h))], ['nox', 'Картины NOX', fit(art)]] : [['recent', 'Мои фото', []], ['nox', 'Картины NOX', fit(art)]]);
  const meta = (p) => p.nox ? 'графика NOX' : `${p.w}×${p.h} · ${fmtBytes(p.size)}`;
  const item = (p) => `<button type="button" class="gal-i" data-k="${p.key}"><img src="${p.thumb}" alt="" loading="lazy" decoding="async"><b>${esc(p.name)}</b><small>${meta(p)}</small></button>`;
  const byKey = (k) => mine.find((p) => p.key === k) || art.find((p) => p.key === k);
  const empty = `<div class="gal-empty gl" ${GL}><b>Нет данных</b><span>Добавьте фото или перетащите файлы сюда — они останутся в этом браузере.</span></div>`;
  const PER = () => (narrow.matches ? 12 : 9);
  const shelf = ([id, title, L]) => `<section class="gal-shelf"><h2>${title}${L.length > PER() ? `<button type="button" data-more="${id}">ещё ${L.length - PER()}</button>` : ''}</h2>${L.length ? `<div class="swiper"><div class="swiper-wrapper">${L.slice(0, PER()).map((p) => `<div class="swiper-slide">${item(p)}</div>`).join('')}</div></div>` : empty}</section>`;
  const collections = () => { const m = new Map(); for (const p of fit(mine)) { const k = new Date(p.at).toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }); (m.get(k) || m.set(k, []).get(k)).push(p); }
    const C = [...[...m].map(([k, L]) => [k, L, 'm:' + k]), ['Залы', art.slice(1, 8).filter((_, i) => i % 2 === 0), 'nox'], ['Пейзажи', [art[0], art[2], art[4], art[11]], 'nox']];
    return `<section class="gal-coll"><h2>Коллекции</h2><div>${C.slice(0, 6).map(([t, L, go]) => `<button type="button" data-more="${esc(go)}"><span>${L.slice(0, 4).map((p) => `<img src="${p.thumb}" alt="" loading="lazy">`).join('')}</span>${esc(t)}</button>`).join('')}</div></section>`; };
  const heroList = () => (mine.length ? [...mine.slice(0, 3), ...art.slice(0, 2)] : art.slice(0, 5));
  const heroBox = () => { const H = heroList(), p = H[hero % H.length]; return `<div class="gal-hero"><div class="gal-th">${H.map((x, i) => `<button type="button" data-h="${i}" aria-label="${esc(x.name)}" aria-pressed="${i === hero % H.length}"><img src="${x.thumb}" alt=""></button>`).join('')}</div><button type="button" class="gal-big" data-k="${p.key}"><img src="${p.src}" alt=""><span><b>${esc(p.name)}</b><small>${meta(p)}</small></span></button></div>`; };
  async function draw() {
    card.hidden = true; swipers.forEach((s) => s.destroy()); swipers = [];
    root.querySelectorAll('[data-v]').forEach((b) => (b.dataset.v === view ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current')));
    if (view === 'home') {
      body.className = 'gal-body gal-home';
      body.innerHTML = `<div class="gal-col gal-first">${heroBox()}${collections()}</div>${shelves().map(shelf).join('')}`;
      if (narrow.matches) { await loadScript(V + 'swiper/swiper-bundle.min.js'); body.querySelectorAll('.swiper').forEach((e) => swipers.push(new window.Swiper(e, { slidesPerView: 2.6, spaceBetween: 8, freeMode: true }))); }
    } else {
      const month = view.startsWith('m:') ? view.slice(2) : null;
      const [title, L] = month ? [month, fit(mine).filter((p) => new Date(p.at).toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }) === month)] : view === 'mine' ? ['Мои фото', fit(mine)] : (shelves().find((s) => s[0] === view) || ['nox', 'Картины NOX', fit(art)]).slice(1);
      body.className = 'gal-body gal-all';
      body.innerHTML = `<h2><button type="button" data-v="home">‹ Назад</button>${esc(title)} <small>${L.length}</small></h2>${L.length ? '<div class="gal-j"></div>' : empty}`;
      const box = body.querySelector('.gal-j'); if (!box) return;
      if (!window.require?.('justified-layout')) await loadScript(V + 'justified-layout/justified-layout.min.js');
      const g = window.require('justified-layout')(L.map((p) => ({ width: p.w, height: p.h })), { containerWidth: box.clientWidth, targetRowHeight: narrow.matches ? 130 : 230, boxSpacing: 8, containerPadding: 0 });
      box.style.height = g.containerHeight + 'px';
      box.innerHTML = g.boxes.map((b, i) => `<button type="button" class="gal-i gal-jb" data-k="${L[i].key}" style="left:${b.left}px;top:${b.top}px;width:${b.width}px;height:${b.height}px" aria-label="${esc(L[i].name)}"><img src="${L[i].thumb}" alt="" loading="lazy"></button>`).join('');
    }
  }
  function open(k) {
    const scope = k.startsWith('a-') ? art : mine, i = scope.findIndex((p) => p.key === k); if (i < 0) return;
    const lb = new Lightbox({ dataSource: scope.map((p) => ({ src: p.src, width: p.w, height: p.h, alt: p.name, msrc: p.thumb })), pswpModule: () => import('../../vendor/photoswipe/photoswipe.esm.min.js'), showHideAnimationType: still.matches ? 'none' : 'fade', closeTitle: 'Закрыть', zoomTitle: 'Увеличить', arrowPrevTitle: 'Назад', arrowNextTitle: 'Вперёд', errorMsg: 'Не открывается' });
    lb.init(); lb.loadAndOpen(i); swLb = lb;
  }
  let swLb = null;
  function showCard(el) {
    const p = byKey(el.dataset.k); if (!p) return; const r = el.getBoundingClientRect();
    card.innerHTML = `<img src="${p.src}" alt=""><b>${esc(p.name)}</b><small>${meta(p)}</small><div><button type="button" data-open="${p.key}">Открыть</button><a href="${p.src}" download="${esc(p.nox ? p.key.slice(2) + '.webp' : p.name)}">Скачать</a>${p.nox ? '' : `<button type="button" data-del="${p.id}">Удалить</button>`}</div>`;
    card.hidden = false; card.style.left = Math.max(8, Math.min(innerWidth - 328, r.right + 8 > innerWidth - 328 ? r.left - 328 : r.right + 8)) + 'px'; card.style.top = Math.max(8, Math.min(innerHeight - 388, r.top - 60)) + 'px';
  }
  async function add(files) {
    let n = 0; for (const f of files) { if (!f.type.startsWith('image/')) continue;
      try { const bm = await createImageBitmap(f), k = Math.min(1, 480 / Math.max(bm.width, bm.height)), c = new OffscreenCanvas(Math.round(bm.width * k), Math.round(bm.height * k)); c.getContext('2d').drawImage(bm, 0, 0, c.width, c.height);
        const thumb = await c.convertToBlob({ type: 'image/webp', quality: .86 }); await gdb.photos.add({ name: f.name.replace(/\.\w+$/, ''), blob: f, thumb, w: bm.width, h: bm.height, size: f.size, addedAt: Date.now() }); n++; } catch { $('.gal-h p').textContent = `«${f.name}»: браузер не читает этот формат`; } }
    if (n) $('.gal-h p').textContent = `Добавлено: ${n}`; await load(); draw();
  }
  on($('.gal-add'), 'click', () => file.click()); on(file, 'change', () => { add([...file.files]); file.value = ''; });
  on(root, 'dragover', (e) => e.preventDefault()); on(root, 'drop', (e) => { e.preventDefault(); add([...e.dataTransfer.files]); });
  on($('input[type=search]'), 'input', (e) => { q = e.target.value.trim().toLowerCase(); draw(); });
  on(root, 'click', async (e) => {
    const t = e.target.closest('[data-h],[data-more],[data-v],[data-open],[data-del],[data-k]'); if (!t) return;
    if (t.dataset.h != null) { hero = +t.dataset.h; draw(); } else if (t.dataset.more) { view = t.dataset.more; draw(); } else if (t.dataset.v) { view = t.dataset.v; draw(); }
    else if (t.dataset.open) { card.hidden = true; open(t.dataset.open); }
    else if (t.dataset.del) { const p = await gdb.photos.get(+t.dataset.del); if (!p || !confirm(`Удалить «${p.name}» из галереи этого браузера?`)) return; await gdb.photos.delete(p.id); card.hidden = true; await load(); draw(); }
    else open(t.dataset.k);
  });
  on(root, 'pointerover', (e) => { if (e.pointerType !== 'mouse' || narrow.matches) return; if (e.target.closest('.gal-card')) return clearTimeout(timer); const el = e.target.closest('.gal-i'); clearTimeout(timer); timer = setTimeout(() => (el ? showCard(el) : (card.hidden = true)), el ? 380 : 220); });
  on(host, 'scroll', () => { card.hidden = true; });
  on(document, 'keydown', (e) => { if (e.key === 'Escape') card.hidden = true; });
  on(narrow, 'change', draw);
  await load(); await draw();
  const untilt = await tilt(root, '.gal-big');
  return () => { untilt(); ac.abort(); clearTimeout(timer); swipers.forEach((s) => s.destroy()); try { swLb?.pswp?.close(); swLb?.destroy(); } catch { /* */ } urls.forEach(URL.revokeObjectURL); root.remove(); };
}
