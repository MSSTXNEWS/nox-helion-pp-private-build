/* NOX · ds2/recipe.js (Дизайнер-2): рецепт интерфейса (Конструктор CON-*): только enum-значения, без HTML/JS. check2 = enum-проверка + матрица compat.js (одна альтернатива).
   Правил совместимости сверх ТЗ V6 не придумываем. */
import { WORLDS, COLORS, MATS, ATMS, SCHEMES, WORLD_MAT, getWorld, getColor, getMat, getAtm, getLayer, getScheme, setWorld, setColor, setMat, setAtm, setLayer, setScheme } from '../worlds.js';
import { LAYERS, check } from '../compat.js';
import { LAYOUTS, DENSITY, getLayout, setLayout, getDensity, setDensity } from '../canon.js';
export const ENUMS = {
  world: WORLDS.map((w) => w.id), scheme: SCHEMES.map((s) => s.id), color: COLORS.map((c) => c.id), mat: ['', ...MATS.map((m) => m.id)],
  atm: ['', ...ATMS.map((a) => a.id)], layer: LAYERS.map((l) => l.id), layout: LAYOUTS.map((l) => l[0]), density: DENSITY.map((d) => d[0])
};
export const current = () => ({ nox_recipe: 1, world: getWorld(), scheme: getScheme(), color: getColor(), mat: getMat(), atm: getAtm(), layer: getLayer(), layout: getLayout(), density: getDensity() });
/** строгий разбор: JSON-объект, только известные ключи, значения из enum; всё прочее — отказ с причиной */
export function parse(text) {
  let o; try { o = JSON.parse(text); } catch { return { ok: false, reasons: ['не JSON'] }; }
  if (!o || typeof o !== 'object' || Array.isArray(o) || o.nox_recipe !== 1) return { ok: false, reasons: ['это не рецепт NOX (nox_recipe: 1)'] };
  const r = { nox_recipe: 1 }, bad = [];
  for (const k of Object.keys(o)) { if (k === 'nox_recipe') continue; if (!(k in ENUMS)) bad.push('неизвестный ключ «' + String(k).slice(0, 20) + '»'); else if (typeof o[k] !== 'string' || !ENUMS[k].includes(o[k])) bad.push('недопустимое значение поля ' + k); else r[k] = o[k]; }
  return bad.length ? { ok: false, reasons: bad } : { ok: true, recipe: r };
}
export function check2(r, quality = 'on') {
  const base = check({ world: r.world || getWorld(), mat: r.mat || '', layer: r.layer || '', quality }, WORLD_MAT);
  return { ok: base.ok, reasons: base.reasons, alt: base.alt };
}
/** применить рецепт; несовместимое не применяется (возвращает причины) */
export function apply(r) {
  const c = check2(r); if (!c.ok) return c;
  setLayer(''); setMat(''); if (r.world) setWorld(r.world); if ('color' in r) setColor(r.color); if ('mat' in r) setMat(r.mat); if ('atm' in r) setAtm(r.atm); if ('layer' in r) setLayer(r.layer);
  if ('scheme' in r) setScheme(r.scheme); if (r.layout) setLayout(r.layout); if (r.density) setDensity(r.density); return { ok: true, reasons: [], alt: {} };
}
