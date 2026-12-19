/* NOX · Страны и языки (3.7.1 world:countries, 3.2.4 languages/reference): справочник и карта, полностью локально.
   Готовое: ECharts 6 (карта, Apache-2.0), world-atlas 2 (границы Natural Earth 1:110m, ISC) + topojson-client (ISC) → vendor/world;
   имена/коды — i18n-iso-countries 7 (MIT), свёрнуты в data/countries.json (250 записей ISO 3166); языки — встроенный Intl (CLDR).
   Честно: данных о населении, столицах, валютах нет (источника без сети нет) — не показываются; «вероятный язык» = Intl.Locale.maximize (CLDR likely subtags), не официальный список. 110m: мелкие государства на карте не видны (они есть в списке). */
import { esc, loadScript } from '../lib/db.js';
const LANGS = 'ru en uk be kk uz ka hy az tr de fr es it pt nl pl cs sk bg sr hr sl ro hu el fi sv no da et lv lt he ar fa ur hi bn ta te th vi id ms zh ja ko mn sw am af la'.split(' ');
const flag = (a2) => String.fromCodePoint(...[...a2.toUpperCase()].map((c) => 0x1f1a5 + c.charCodeAt(0)));
export const likelyLang = (a2) => { try { return new Intl.Locale('und-' + a2).maximize().language; } catch { return ''; } };
export function searchCountries(list, q) { q = String(q || '').trim().toLowerCase(); if (!q) return list; return list.filter((c) => c.ru.toLowerCase().includes(q) || c.en.toLowerCase().includes(q) || c.a.toLowerCase() === q || c.c.toLowerCase() === q); }
export async function mount(el) {
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Страны и языки</h1><nox-state status="LIVE" reason="справочник и карта локально, без сети" source="world-atlas · i18n-iso-countries · Intl/CLDR"></nox-state></div>
  <section class="panel" aria-labelledby="wcH"><h2 id="wcH" class="nx-il-font-size-17px">Страны <span class="dim mono" id="wcN"></span></h2>
   <div class="wow-bar"><label class="dim" for="wcQ">Поиск (название, ISO-2/ISO-3)</label><input id="wcQ" class="mono nx-il-min-width-220px" maxlength="40"></div>
   <div class="wow-cols"><div><div id="wcMap" class="nx-il-height-380px nx-il-max-width-100" role="img" aria-label="Карта мира"></div></div>
   <div><ul id="wcL" class="nx-il-margin-0 nx-il-padding-0 nx-il-list-style-none nx-il-max-height-380px nx-il-overflow-auto"></ul></div></div>
   <dl id="wcD" class="mono nx-il-display-grid nx-il-grid-template-columns-max-content-1fr nx-il-gap-4px-16px nx-il-margin-10px-0-0" aria-live="polite"></dl></section>
  <section class="panel nx-il-margin-top-14px" aria-labelledby="wlH"><h2 id="wlH" class="nx-il-font-size-17px">Языки <span class="dim mono" id="wlN"></span></h2>
   <div class="wow-bar"><label class="dim" for="wlQ">Поиск</label><input id="wlQ" class="mono nx-il-min-width-200px" maxlength="40"></div>
   <div class="nx-il-overflow-auto"><table class="mono nx-il-border-collapse-collapse nx-il-font-size-13px"><caption class="sr-only">Языки: код, название, самоназвание, письмо, направление</caption><thead><tr><th scope="col" align="left">Код</th><th scope="col" align="left">Название</th><th scope="col" align="left">Самоназвание</th><th scope="col" align="left">Письмо</th><th scope="col" align="left">Направление</th></tr></thead><tbody id="wlT"></tbody></table></div></section>
  <section class="panel nx-il-margin-top-14px"><nox-state status="HOLD" reason="население, столицы, валюты, официальные языки, статьи-справки: нет проверенного офлайн-источника в пакете (SOURCE_REQUIRED)" source="inventory 3.7.1"></nox-state></section></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  const [list, topo, tj] = await Promise.all([fetch('./data/countries.json').then((r) => r.json()), fetch('./vendor/world/countries-110m.json').then((r) => r.json()), import('../../vendor/world/topojson.bundle.js'), loadScript('./vendor/echarts/echarts.min.js')]);
  const byN = new Map(list.map((c) => [c.n.padStart(3, '0'), c])), gj = tj.feature(topo, topo.objects.countries); let sel = '';
  gj.features.forEach((f) => { const c = byN.get(String(f.id).padStart(3, '0')); f.properties.name = c ? c.ru : f.properties.name; f.properties.a2 = c?.a || ''; });
  window.echarts.registerMap('nox-world', gj); const ch = window.echarts.init($('#wcMap'), null, { renderer: 'canvas' }); const cs = getComputedStyle(document.documentElement), col = (v, d) => cs.getPropertyValue(v).trim() || d;
  const dn = { ru: new Intl.DisplayNames(['ru'], { type: 'language' }) };
  const draw = () => ch.setOption({ tooltip: { trigger: 'item', formatter: (p) => esc(p.name) }, series: [{ type: 'map', map: 'nox-world', roam: true, selectedMode: 'single', itemStyle: { areaColor: col('--nox-surface-2', '#222'), borderColor: col('--nox-line-strong', '#666') }, emphasis: { label: { show: false }, itemStyle: { areaColor: col('--nox-accent-soft', '#555') } }, select: { label: { show: false }, itemStyle: { areaColor: col('--nox-accent', '#e9b465') } }, data: sel ? [{ name: byN.get(sel)?.ru, selected: true }] : [] }] }, true);
  const show = (c) => { sel = c.n.padStart(3, '0'); const lg = likelyLang(c.a); $('#wcD').innerHTML = [['Название', `${flag(c.a)} ${esc(c.ru)}`], ['English', esc(c.en)], ['ISO 3166', `${c.a} · ${c.c} · ${c.n.padStart(3, '0')}`], ['Вероятный язык (CLDR)', lg ? `${esc(dn.ru.of(lg))} (${lg})` : 'н/д']].map(([k, v]) => `<dt class="dim">${k}</dt><dd class="nx-il-margin-0">${v}</dd>`).join(''); draw(); };
  const paintL = () => { const f = searchCountries(list, $('#wcQ').value).sort((a, b) => a.ru.localeCompare(b.ru, 'ru')); $('#wcN').textContent = `(${f.length} из ${list.length})`; $('#wcL').innerHTML = f.map((c) => `<li><button class="wow-item" data-n="${c.n}">${flag(c.a)} ${esc(c.ru)} <span class="dim">${c.a}</span></button></li>`).join('') || '<li class="dim">ничего не найдено</li>'; };
  on($('#wcQ'), 'input', paintL); on($('#wcL'), 'click', (e) => { const b = e.target.closest('[data-n]'); if (b) show(list.find((c) => c.n === b.dataset.n)); });
  ch.on('click', (p) => { const c = list.find((x) => x.ru === p.name); if (c) show(c); });
  const ro = new ResizeObserver(() => ch.resize()); ro.observe($('#wcMap'));
  const rows = LANGS.map((code) => { const loc = new Intl.Locale(code).maximize(), nat = new Intl.DisplayNames([code], { type: 'language' }).of(code), sc = loc.script ? new Intl.DisplayNames(['ru'], { type: 'script' }).of(loc.script) : '', rtl = ['ar', 'he', 'fa', 'ur'].includes(code); return { code, ru: dn.ru.of(code), nat, sc, dir: rtl ? 'справа налево' : 'слева направо' }; });
  const paintT = () => { const q = $('#wlQ').value.trim().toLowerCase(), f = rows.filter((r) => !q || r.code === q || r.ru.toLowerCase().includes(q) || r.nat.toLowerCase().includes(q)); $('#wlN').textContent = `(${f.length} из ${rows.length})`; $('#wlT').innerHTML = f.map((r) => `<tr><td class="nx-il-padding-2px-10px-2px-0">${r.code}</td><td class="nx-il-padding-2px-10px-2px-0">${esc(r.ru)}</td><td class="nx-il-padding-2px-10px-2px-0" lang="${r.code}">${esc(r.nat)}</td><td class="nx-il-padding-2px-10px-2px-0">${esc(r.sc)}</td><td>${r.dir}</td></tr>`).join(''); };
  on($('#wlQ'), 'input', paintT); paintL(); paintT(); draw();
  return () => { ac.abort(); ro.disconnect(); ch.dispose(); };
}
