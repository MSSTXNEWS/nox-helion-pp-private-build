/* NOX · стеклянные плитки: тонкий адаптер (ESM, без зависимостей). Подключает glass-tiles.css, ставит общий SVG-фильтр рефракции (только Chromium),
   держит не более --gt-max-live стеклянных слоёв одновременно (IntersectionObserver), ведёт блик за курсором. Принципы раскладки — Windows-Store/Dodo/VK; чужих знаков нет.
   Контракт данных элемента каталога (всё необязательно):
     image:   { src, alt?, w?, h? }   — НАСТОЯЩЕЕ фото/картинка (src: ./ / https: data:image/). Заглушки сюда не класть.
     preview: { hue?, glyph?, icon? } — генеративное превью (градиент+глиф); рисуется с пометкой «превью», за фото не выдаётся.
     price:   { amount, currency?, label? } — слот цены; рисуется ТОЛЬКО если поле есть (ТЗ маркета запрещает цену — решение владельца ждёт).
     pill:    строка статуса/кнопки (по умолчанию статус); progress: 0..1 — полоса прогресса. */
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const GT_CSS = new URL('./glass-tiles.css', import.meta.url).href;
const SAFE_SRC = /^(\.{0,2}\/|https:\/\/|data:image\/(png|jpe?g|webp|avif|gif|svg\+xml)[;,])/i;
export function ensureCss() { if (typeof document === 'undefined' || document.getElementById('gt-css') || document.querySelector('link[href$="glass-tiles.css"]')) return; const l = document.createElement('link'); l.id = 'gt-css'; l.rel = 'stylesheet'; l.href = GT_CSS; document.head.appendChild(l); }
const isChromium = () => typeof navigator !== 'undefined' && !!navigator.userAgentData?.brands?.some((b) => /Chromium/i.test(b.brand)) && CSS_OK('url(#x) blur(1px)');
const CSS_OK = (v) => typeof CSS !== 'undefined' && CSS.supports && (CSS.supports('backdrop-filter', v) || CSS.supports('-webkit-backdrop-filter', v));
const NO_GLASS = () => !CSS_OK('blur(1px)') || matchMedia('(prefers-reduced-transparency:reduce)').matches;

/* медиа: фото (если контракт image выполнен) либо превью (градиент+глиф), помеченное data-kind */
export function gtMedia(o) {
  const im = o.image && typeof o.image.src === 'string' && SAFE_SRC.test(o.image.src) ? o.image : null;
  if (im) return `<span class="gt-media" data-kind="image"><img src="${esc(im.src)}" alt="${esc(im.alt ?? '')}" loading="lazy" decoding="async"${im.w ? ` width="${+im.w}"` : ''}${im.h ? ` height="${+im.h}"` : ''}>${o.glyph ? '' : ''}</span>`;
  return `<span class="gt-media" data-kind="preview">${o.glyph ?? ''}</span>`;
}
export function priceHtml(p) { if (!p || p.amount == null || Number.isNaN(+p.amount)) return ''; const t = p.label || new Intl.NumberFormat('ru-RU', p.currency ? { style: 'currency', currency: p.currency, maximumFractionDigits: 0 } : {}).format(+p.amount); return `<span class="gt-price">${esc(t)}</span>`; }
/* gtTile({tag,cls,size:'w|l|t|s',hue,title,sub,glyph,image,price,pill,badge,progress,attrs,label,hero,desc}) → HTML */
export function gtTile(o) {
  const tag = o.tag || 'button', size = o.size ? ' gt-' + o.size : '';
  return `<${tag} class="gt${size}${o.hero ? ' gt-hero gt-refract' : ''}${o.cls ? ' ' + o.cls : ''}" style="--hu:${+o.hue || 0}"${tag === 'button' ? ' type="button"' : ''} ${o.attrs || ''}${o.label ? ` aria-label="${esc(o.label)}"` : ''}>${o.badge ? `<span class="gt-bdg">${esc(o.badge)}</span>` : ''}${gtMedia(o)}<span class="gt-cap"><b>${esc(o.title)}</b>${o.sub ? `<small>${esc(o.sub)}</small>` : ''}${o.desc ? `<p>${esc(o.desc)}</p>` : ''}${o.price || o.pill ? `<span class="gt-row">${priceHtml(o.price)}${o.pill ? `<span class="gt-pill">${esc(o.pill)}</span>` : ''}</span>` : ''}</span>${o.progress != null ? `<span class="gt-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(o.progress * 100)}"><i style="width:${Math.round(o.progress * 100)}%"></i></span>` : ''}</${tag}>`;
}
export const gtGrid = (html, cls = '') => `<div class="gt-grid${cls ? ' ' + cls : ''}">${html}</div>`;
export const gtQuick = (items) => `<div class="gt-quick" role="group">${items.map((i) => `<${i.href ? 'a href="' + esc(i.href) + '"' : 'button type="button"'} class="gt-q" ${i.attrs || ''}><span class="gt" style="--hu:${+i.hue || 0}">${i.glyph || ''}</span><b>${esc(i.title)}</b></${i.href ? 'a' : 'button'}>`).join('')}</div>`;

let live = 0, io = null, inited = false;
function filterSvg() {
  if (document.getElementById('gt-svg')) return;
  /* карта смещения: радиальный градиент (края преломляют сильнее центра) — data-URI, без внешних ресурсов */
  const map = `data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><defs><radialGradient id="g"><stop offset=".55" stop-color="#808080"/><stop offset="1" stop-color="#f08080"/></radialGradient></defs><rect width="256" height="256" fill="url(#g)"/></svg>')}`;
  document.body.insertAdjacentHTML('beforeend', `<svg id="gt-svg" width="0" height="0" style="position:absolute;pointer-events:none" aria-hidden="true" focusable="false"><filter id="gt-refract" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feImage href="${map}" result="m" x="0" y="0" width="100%" height="100%" preserveAspectRatio="none"/><feDisplacementMap in="SourceGraphic" in2="m" scale="14" xChannelSelector="R" yChannelSelector="G"/></filter></svg>`);
}
function track(el) { io.observe(el); }
export function initGlass(root = document) {
  ensureCss();
  if (NO_GLASS()) return;
  if (!inited) {
    inited = true; const refr = isChromium(); if (refr) filterSvg();
    const max = () => +getComputedStyle(document.documentElement).getPropertyValue('--gt-max-live') || 18;
    io = new IntersectionObserver((es) => { live = document.querySelectorAll('.gt[data-glass]').length; for (const e of es) { const el = e.target; if (e.isIntersecting && !el.dataset.glass && live < max()) { el.dataset.glass = refr && el.classList.contains('gt-refract') ? 'refract' : '1'; live++; } else if (!e.isIntersecting && el.dataset.glass) { delete el.dataset.glass; live--; } } }, { rootMargin: '80px' });
    let raf = 0; addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse' || raf) return; raf = requestAnimationFrame(() => { raf = 0; const t = e.target.closest?.('.gt'); if (!t) return; const r = t.getBoundingClientRect(); t.style.setProperty('--gx', (e.clientX - r.left) + 'px'); t.style.setProperty('--gy', (e.clientY - r.top) + 'px'); }); }, { passive: true });
    addEventListener('error', (e) => { const im = e.target; if (im?.tagName === 'IMG' && im.closest('.gt-media')) { const m = im.parentElement; m.dataset.kind = 'preview'; im.remove(); } }, true);  /* битое фото → превью, не пустота */
    new MutationObserver((ms) => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) { if (n.matches?.('.gt')) track(n); n.querySelectorAll?.('.gt').forEach(track); } }).observe(document.body, { childList: true, subtree: true });
  }
  root.querySelectorAll('.gt').forEach(track);
}
