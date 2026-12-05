/* NOX · Мини-карта шаблона «Места». Готовый движок: Apache ECharts (vendor/echarts) + контуры стран world-atlas/Natural Earth 1:110m (vendor/world, public domain/ISC). Без CDN, без сети.
   Честно: это контурная карта БЕЗ улиц. Подробные тайлы OpenStreetMap (ODbL, обязательная атрибуция, хостинг тайлов) и MapLibre GL + PMTiles не подключены — РЕШЕНИЕ ВЛАДЕЛЬЦА.
   Доступность: карта = role=img с описанием; полноценный аналог — нумерованный список мест с координатами и ссылкой «OSM» (открывается по клику пользователя). */
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let engineP;
const loadEcharts = () => new Promise((ok, no) => { if (window.echarts) return ok(window.echarts); const s = document.createElement('script'); s.src = new URL('../vendor/echarts/echarts.min.js', import.meta.url).href; s.onload = () => ok(window.echarts); s.onerror = () => no(new Error('ECharts не загрузился')); document.head.append(s); });
const engine = () => (engineP ||= Promise.all([loadEcharts(), fetch(new URL('../vendor/world/countries-110m.json', import.meta.url)).then((r) => r.json()), import('../vendor/world/topojson.bundle.js')]).then(([E, topo, tj]) => { if (!E.getMap('nox-mini-world')) E.registerMap('nox-mini-world', tj.feature(topo, topo.objects.countries)); return E; }));
/** вид по границам точек: центр + масштаб (карта показывает ширину ≈ 416°/zoom при высоте 180°/zoom) */
export function fitView(places) {
  const la = places.map((p) => p.lat), lo = places.map((p) => p.lon), sLat = Math.max(Math.max(...la) - Math.min(...la), 4), sLon = Math.max(Math.max(...lo) - Math.min(...lo), 6);
  return { center: [(Math.max(...lo) + Math.min(...lo)) / 2, (Math.max(...la) + Math.min(...la)) / 2], zoom: Math.max(1, Math.min(14, 0.6 * Math.min(180 / sLat, 416 / sLon))) };
}
export const osmUrl = (p) => `https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lon}#map=14/${p.lat}/${p.lon}`;
const fmtC = (p) => `${p.lat.toFixed(4)}, ${p.lon.toFixed(4)}`;
/** Рисует карту и список в контейнер карточки; повторный вызов с теми же местами — без перерисовки. */
export async function mountMiniMap(card, places) {
  const sig = places.map((p) => p.lat + ',' + p.lon).join(';'); let box = card.querySelector(':scope > .tpl-map');
  if (!places.length) { box?._chart?.dispose(); box?.remove(); return; } if (box && box.dataset.sig === sig) return;
  if (!box) { box = document.createElement('section'); box.className = 'tpl-map'; box.setAttribute('aria-label', 'Карта мест'); card.insertBefore(box, card.querySelector(':scope > .card-b')); } box.dataset.sig = sig; box._chart?.dispose();
  box.innerHTML = `<div class="tpl-map-c" role="img" aria-label="Контурная карта: ${places.length} ${places.length < 5 ? 'места' : 'мест'}. Подробный список ниже."></div><ol class="tpl-map-l">${places.map((p, i) => `<li><span class="tpl-map-n" aria-hidden="true">${i + 1}</span><span class="tpl-map-t"><b>${esc(p.name)}</b> <span class="mono">${fmtC(p)}</span></span><a class="tpl-map-a" href="${osmUrl(p)}" target="_blank" rel="noopener noreferrer" aria-label="Открыть «${esc(p.name)}» на OpenStreetMap (новая вкладка)">OSM ↗</a></li>`).join('')}</ol><p class="tpl-map-note">Контуры: Natural Earth 1:110m (общественное достояние), world-atlas (ISC). Это карта без улиц; подробные тайлы OpenStreetMap (ODbL, нужна атрибуция) и MapLibre/PMTiles не подключены: решение владельца.</p>`;
  let E; try { E = await engine(); } catch (e) { box.querySelector('.tpl-map-c').innerHTML = `<p class="tpl-map-note">Карта недоступна (${esc(e.message)}). Список мест ниже — полный.</p>`; return; }
  if (!box.isConnected) return;
  const cs = getComputedStyle(document.documentElement), col = (v, d) => cs.getPropertyValue(v).trim() || d, reduce = matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
  const v = fitView(places), ch = E.init(box.querySelector('.tpl-map-c'), null, { renderer: 'canvas' }); box._chart = ch;
  ch.setOption({ animation: !reduce, backgroundColor: 'transparent',
    geo: { map: 'nox-mini-world', roam: false, center: v.center, zoom: v.zoom, itemStyle: { areaColor: col('--nox-surface-2', '#2a2a30'), borderColor: col('--nox-line-strong', '#777'), borderWidth: 0.6 }, emphasis: { disabled: true }, silent: true },
    series: [{ type: 'scatter', coordinateSystem: 'geo', symbolSize: places.length > 2 ? 16 : 20, data: places.map((p, i) => ({ name: p.name, value: [p.lon, p.lat, i + 1] })), itemStyle: { color: col('--nox-accent', '#e9b465'), borderColor: '#111', borderWidth: 1 }, label: { show: true, formatter: (d) => String(d.value[2]), color: '#111', fontWeight: 700, fontSize: 11 }, silent: true }] });
  const ro = new ResizeObserver(() => { if (!box.isConnected) { ch.dispose(); return; } ch.resize(); }); ro.observe(box); const old = ch.dispose.bind(ch); let gone = false; ch.dispose = () => { if (gone) return; gone = true; ro.disconnect(); old(); };
}
