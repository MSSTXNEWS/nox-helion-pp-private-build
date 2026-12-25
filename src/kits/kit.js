/* NOX · загрузчик ГОТОВЫХ UI-наборов (ТЗ §25.0): Tabler 1.8.2 / Flowbite 5.0 (Tailwind 4 локально) / Preline 5.1 из vendor/kits.
   CSS наборов изолирован префиксом (.kit-t / .kit-f) — оболочка и токены не затрагиваются. Блоки — <template data-block> дословно из демо наборов. */
const BASE = new URL('../../vendor/kits/', import.meta.url).href, cache = {};
const once = (k, f) => (cache[k] ||= f());
export const kitCss = (name) => once('css:' + name, () => Promise.all([`${name}/${name === "tabler" ? "tabler" : "flowbite"}.scoped.css`, '../../src/kits/eclipse.css'].map((h) => new Promise((ok) => {
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL(h, BASE).href; l.onload = l.onerror = ok; document.head.append(l); }))));
export const kitJs = (path) => once('js:' + path, () => new Promise((ok) => { const s = document.createElement('script'); s.src = BASE + path; s.onload = s.onerror = ok; document.head.append(s); }));
const lib = (file) => once('b:' + file, async () => { const d = new DOMParser().parseFromString(await (await fetch(BASE + 'blocks/' + file)).text(), 'text/html'); return Object.fromEntries([...d.querySelectorAll('template[data-block]')].map((t) => [t.dataset.block, t.innerHTML])); });
/** готовый блок: block('tabler','stat-tile') → строка HTML */
export const block = async (kit, name) => (await lib(kit + '-blocks.html'))[name];
/** корневой контейнер набора: .kit-t (Tabler, data-bs-theme=dark) или .kit-f (Flowbite) */
export async function kitRoot(el, name) { await kitCss(name); el.classList.add(name === 'tabler' ? 'kit-t' : 'kit-f', 'kit'); if (name === 'tabler') el.dataset.bsTheme = (document.documentElement.dataset.noxScheme || 'day') === 'day' ? 'light' : 'dark'; return el; }   /* §10.1: тема набора из схемы (worlds.js синхронизирует при смене) */
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
/** набор блоков: const K = await kit('flowbite', ['toggle',…]); K.c('toggle','input') → классы элемента внутри готового блока (классы берём из блока, не пишем руками) */
export async function kit(name, names) {
  const o = {}; await Promise.all(names.map(async (n) => { const t = document.createElement('template'); t.innerHTML = (await block(name, n)).trim(); o[n] = t.content; }));
  return { html: (n) => [...o[n].children].map((e) => e.outerHTML).join(''), c: (n, sel = '') => (sel ? o[n].querySelector(sel) : o[n].firstElementChild)?.className || '', q: (n, sel) => o[n].querySelector(sel)?.outerHTML || '', all: (n, sel) => [...o[n].querySelectorAll(sel)].map((e) => e.className) };
}
