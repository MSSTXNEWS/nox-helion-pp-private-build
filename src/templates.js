/* NOX · РЕЗОНАНС — ШАБЛОНЫ КАРТОЧЕК ОТВЕТА (round 4). Ответ — богатая карточка по одному из 5 шаблонов; шаблон выбирается ПО ФОРМЕ ответа.
   Шаблоны:  explainer (Объяснение: hero-фото + текст + диаграмма + ключевые тезисы) · compare (Сравнение: A vs B, колонки таблицы, ✓/✗) ·
             data (Данные: крупные цифры + график/диаграмма + вывод + CSV/источники) · steps (Шаги: нумерованные карточки, фото шага) · summary (Сводка: фото + тезисы + ряд источников).
   Принцип «только то, что есть»: ничего не выдумывается. Цифры-плитки берутся из текста ответа (число+единица), тезисы — из <strong> ответа, hero — из реального фото, диаграмма/график — из блоков.
   Нет куска — нет и слота (ни пустой рамки, ни заглушки). Стрим: раскладка — CSS по data-tpl на существующих блоках (DOM потока не перестраивается); плитки/тезисы живут ВНЕ .card-b (.tpl-top),
   тяжёлая декорация (колонки сравнения) — один раз по завершении. Ручной выбор: auto → 5 шаблонов → проза (чип «вид»). Чистый JS, без зависимостей. */
import { mountArticle } from './article-card.js';
import { mountMiniMap } from './mini-map.js';
export const TPL = {
  explainer: { ru: 'Объяснение', icon: 'bulb' }, compare: { ru: 'Сравнение', icon: 'layout-kanban' }, data: { ru: 'Данные', icon: 'chart-line' },
  steps: { ru: 'Шаги', icon: 'list-check' }, research: { ru: 'Исследование', icon: 'search' }, places: { ru: 'Места', icon: 'pin' }, summary: { ru: 'Сводка', icon: 'sparkles' }
};
export const TPL_ORDER = ['auto', 'explainer', 'compare', 'data', 'steps', 'research', 'places', 'summary', 'prose'];     // цикл чипа «вид»
export const tplLabel = (p) => (p === 'auto' ? 'Авто' : p === 'prose' ? 'Проза' : TPL[p]?.ru || p);
const UNIT = '%|млн|млрд|трлн|тыс\\.?|раз(?:а)?|×|x|ms|мс|ГБ|МБ|ТБ|GB|MB|TB|₽|руб\\.?|\\$|€|км|кг';
const FIG = new RegExp(`((?<![\\p{L}\\d])[−+-]?\\d{1,3}(?:[\\s\\u00a0]\\d{3})*(?:[.,]\\d+)?|\\d+(?:[.,]\\d+)?)\\s?(${UNIT})(?![\\p{L}])`, 'giu');
const STOP = /^(на|до|от|с|со|в|во|к|по|из|за|при|около|почти|это|и|а|но|или|составил[аои]?|составляет|—|–|-|стал[аои]?|был[аои]?|равн[аоы]\S*|лет)$/i;
const VS = /(?:\bvs\.?\b|\bversus\b|\sпротив\s|сравн|отличи|разниц|что лучше|или\b.{0,30}\?)/i;
const NEWS = /(новост|сообщил|сообщает|по данным|заявил|согласно|исследовани|обзор|за последн|на \d{1,2} (?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)|reuters|ТАСС|РИА)/i;
const plain = (s) => String(s || '').replace(/```[\s\S]*?```/g, ' ').replace(/[*_`>#|]/g, ' ').replace(/!\[[^\]]*\]\([^)]*\)/g, ' ').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\s+/g, ' ').trim();

/** числа с единицами из ТЕКСТА ответа → [{value, unit, label}] (≤3, крупные/первые). Ничего не придумывается: нет числа с единицей — нет плиток. */
export function extractStats(text, max = 3, keepEmpty = false) {
  const t = String(text || '').replace(/```[\s\S]*?```/g, ' '); const out = []; const seen = new Set();
  for (const line of t.split(/\n+/)) {
    const clean = plain(line); if (!clean || /^\s*\|?[-: |]+$/.test(line)) continue; FIG.lastIndex = 0; let m;
    while ((m = FIG.exec(clean)) && out.length < 12) {
      const value = m[1].replace(/\s/g, ' '), unit = m[2]; const key = value + unit; if (seen.has(key)) continue; seen.add(key);
      const clause = clean.slice(0, m.index).split(/[.;,:—–!?]|\s-\s|\(/).pop().trim(); let w = clause.split(/\s+/).filter(Boolean); while (w.length && STOP.test(w[w.length - 1])) w.pop(); while (w.length && STOP.test(w[0])) w.shift();
      let label = w.slice(0, 4).join(' ');
      if (label.length < 3) { const aw = clean.slice(m.index + m[0].length, m.index + m[0].length + 48).replace(/^[\s,:—–-]+/, '').split(/[.;,—–(]/)[0].split(/\s+/).filter(Boolean); while (aw.length && STOP.test(aw[0])) aw.shift(); label = aw.slice(0, 4).join(' '); }
      out.push({ value, unit, label: label.replace(/^[\s,.:;—–-]+|[\s,.:;—–-]+$/g, ''), n: parseFloat(value.replace(/ /g, '').replace(',', '.')) || 0 });
    }
  }
  return (keepEmpty ? out : out.filter((s) => s.label)).slice(0, max);
}
/** Места с РЕАЛЬНЫМИ координатами из текста ответа → [{name, lat, lon}] (≤12). Пара «lat, lon» с ≥3 знаками после точки и в допустимых границах; иначе места нет.
 *  Название — текст перед координатами в той же строке/пункте (до тире/двоеточия/скобки), иначе «Место N». Адреса без координат карту не строят (геокодера нет — ничего не угадываем). */
const COORD = /(?<![\d.])([-−]?\d{1,2}\.\d{3,8})\s*°?\s*[NС]?\s*[,;\s]\s*([-−]?\d{1,3}\.\d{3,8})\s*°?\s*[EВ]?(?![\d.])/g;
export function extractPlaces(text, max = 12) {
  const out = []; const seen = new Set(); const t = String(text || '').replace(/```[\s\S]*?```/g, (m) => m.replace(/^```\w*\n?|```$/g, ''));
  const cue = /(координат|широт|долгот|\blat\b|\blon\b|\bgps\b|геопозиц|на карте|местоположен)/i.test(t);
  for (const line of t.split(/\n+/)) {
    COORD.lastIndex = 0; let m; while ((m = COORD.exec(line)) && out.length < max) {
      if (!(cue || /[°NСEВ]/.test(m[0]) || /[—–:(]\s*$/.test(line.slice(0, m.index)))) continue; /* голые пары чисел без географического признака местами не считаются */
      const lat = parseFloat(m[1].replace('−', '-')), lon = parseFloat(m[2].replace('−', '-')); if (!(Math.abs(lat) <= 90 && Math.abs(lon) <= 180)) continue;
      const key = lat.toFixed(4) + ',' + lon.toFixed(4); if (seen.has(key)) continue; seen.add(key);
      let name = plain(line.slice(0, m.index)).replace(/^[\s\d.)•*-]+/, '').split(/\s[—–-]\s|:\s|\(/)[0].replace(/[\s,.:;—–-]+$/g, '').trim();
      if (!name || name.length > 70) name = `Место ${out.length + 1}`; out.push({ name, lat, lon });
    }
  }
  return out;
}
/** тезисы: жирные фразы из текста ответа (≤4, 3–60 симв.) */
export function keyPoints(card, max = 4) {
  const out = []; const seen = new Set(); for (const s of card.querySelectorAll('.cb-prose strong, .cb-prose b')) { const t = s.textContent.trim().replace(/[:.]$/, ''); if (t.length < 3 || t.length > 60 || seen.has(t.toLowerCase())) continue; seen.add(t.toLowerCase()); out.push(t); if (out.length >= max) break; } return out;
}
/** признаки ответа (из карточки в DOM + исходного текста) — вход чистого селектора */
export function featuresOf(card, text = '', title = '') {
  const q = (s) => card.querySelectorAll(s); const tables = [...q('.cb[data-type="table"] table')]; const prose = [...q('.cb-prose')];
  const mer = [...q('.cb[data-type="diagram"] pre, .cb[data-type="diagram"] .mermaid-host')].map((e) => e.textContent.trim().slice(0, 40));
  let ol = 0; for (const p of prose) for (const o of p.querySelectorAll(':scope > ol')) ol = Math.max(ol, o.children.length);
  const body = plain(text); let pct = 0; for (const _ of body.matchAll(/\d+(?:[.,]\d+)?\s?%/g)) pct++;
  const sections = prose.reduce((n, p) => n + p.querySelectorAll(':scope > h3, :scope > h4').length, 0);
  return { chars: body.length, title: title || '', nTable: tables.length, tableCols: tables.length ? Math.max(...tables.map((t) => t.rows[0]?.cells.length || 0)) : 0, nChart: q('.cb[data-type="chart"]').length,
    nDiagram: q('.cb[data-type="diagram"]').length, pie: mer.some((m) => /^pie\b/i.test(m)) || /```mermaid\s*\n\s*pie\b/.test(text), nPhoto: q('.cb[data-type="photo"] figure').length, nSources: q('.cb[data-type="sources"]').length,
    nCallout: q('.cb[data-type="callout"]').length, nCode: q('.cb[data-type="code"]').length, olItems: ol, pct, sections, vs: VS.test(title + ' ' + body.slice(0, 300)), figs: extractStats(text, 3).length, places: extractPlaces(text).length,
    nSrcItems: q('.cb[data-type="sources"] .src-chip').length, cites: new Set((String(text).match(/\[(\d{1,2})\]/g) || [])).size, newsy: NEWS.test(title + ' ' + body.slice(0, 600)) };
}
/** ЧИСТЫЙ детерминированный селектор по признакам → {template|null, reason, signals}. null = обычная карточка/сухой текст.
 *  Честность визуала: график/данные — только при реальном графике/диаграмме/таблице или ≥3 процентах; одно число — не график; максимум ОДИН визуал (приоритет: сравнение > данные > исследование > шаги > объяснение > сводка). */
export function selectTemplate(f) {
  const sig = Object.fromEntries(Object.entries({ vs: f.vs, table: f.nTable, cols: f.tableCols, chart: f.nChart, diagram: f.nDiagram, pct: f.pct, figs: f.figs, steps: f.olItems, src: f.nSrcItems || f.nSources, cites: f.cites, news: f.newsy, photo: f.nPhoto, places: f.places }).filter(([, v]) => v));
  const ret = (template, reason) => ({ template, reason, signals: sig });
  if (f.vs && (f.nTable || (f.sections >= 2 && f.sections <= 4))) return ret('compare', f.nTable ? 'есть таблица и сравнительный запрос' : '2–4 раздела и сравнительный запрос');
  if (f.nTable && f.tableCols >= 3 && f.tableCols <= 4 && f.vs && !f.nChart) return ret('compare', 'таблица 3–4 столбца при сравнительном запросе');
  if (f.nChart) return ret('data', 'в ответе есть график');
  if (f.pie) return ret('data', 'в ответе есть круговая диаграмма');
  if (f.pct >= 3) return ret('data', `в тексте ${f.pct} значений в процентах`);
  if (f.figs >= 2 && (f.nDiagram || f.nTable)) return ret('data', 'несколько чисел и диаграмма/таблица');
  if (f.places >= 2) return ret('places', `${f.places} места с валидными координатами`);
  if ((f.nSrcItems >= 3 && (f.cites >= 3 || f.newsy)) || f.cites >= 5) return ret('research', f.cites >= 5 ? `${f.cites} ссылок [n] на источники` : `${f.nSrcItems} источников и ${f.cites >= 3 ? 'ссылки [n]' : 'новостные признаки'}`);
  if (f.olItems >= 3 || (f.olItems >= 2 && /^(как|инструкц|шаг|план|пошагов)/i.test(f.title))) return ret('steps', `нумерованный список из ${f.olItems} шагов`);
  if ((f.nDiagram || f.nPhoto) && f.chars >= 350) return ret('explainer', f.nDiagram ? 'диаграмма и развёрнутый текст' : 'фото и развёрнутый текст');
  if (f.nPhoto || f.nSources || f.nCallout) return ret('summary', f.nPhoto ? 'есть фото' : f.nSources ? 'есть источники' : 'есть вынесенный вывод');
  return ret(null, 'сухой ответ: визуал не нужен — данных для него нет');
}
export const chooseTemplate = (f) => selectTemplate(f).template;

const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** плитки/тезисы вне .card-b (поток не трогаем); перерисовка только при смене содержимого */
function paintTop(card, tpl, text) {
  let top = card.querySelector(':scope > .tpl-top'); const stats = tpl === 'data' ? extractStats(text, 3) : []; let kp = tpl === 'explainer' || tpl === 'summary' ? keyPoints(card, 4) : [];
  if (tpl === 'research') { const chips = [...card.querySelectorAll('.cb[data-type="sources"] .src-chip')]; const hosts = new Set(chips.map((c) => c.querySelector('.src-h')?.textContent).filter(Boolean)); if (chips.length) kp = [`Источников: ${chips.length}`, ...(hosts.size ? [`Сайтов: ${hosts.size}`] : []), ...keyPoints(card, 2)]; }
  const sig = tpl + '|' + stats.map((s) => s.value + s.unit + s.label).join(';') + '|' + kp.join(';');
  if (!stats.length && !kp.length) { top?.remove(); return; }
  if (!top) { top = el('div', 'tpl-top'); const b = card.querySelector(':scope > .card-b'); card.insertBefore(top, b); }
  if (top.dataset.sig === sig) return; top.dataset.sig = sig;
  top.replaceChildren();
  if (stats.length) { const ul = el('ul', 'tpl-stats'); ul.setAttribute('aria-label', 'Ключевые цифры ответа'); for (const s of stats) { const li = el('li'); const v = el('b', 'tpl-v'); v.textContent = s.value.replace(/ /g, ' ') + (s.unit.length > 1 ? ' ' : '') + s.unit; const l = el('span', 'tpl-l'); l.textContent = s.label; li.append(v, l); ul.append(li); } top.append(ul); }
  if (kp.length) { const ul = el('ul', 'tpl-kp'); ul.setAttribute('aria-label', 'Ключевые тезисы'); for (const k of kp) { const li = el('li'); li.textContent = k; ul.append(li); } top.append(ul); }
}
/** сравнение: ✓/✗ в ячейках → иконки; колонки A/B/C в шапке таблицы (один раз) */
function decorateCompare(card) {
  for (const t of card.querySelectorAll('.cb[data-type="table"] table:not([data-cmp])')) {
    t.dataset.cmp = '1'; const heads = [...(t.rows[0]?.cells || [])]; heads.forEach((h, i) => { if (i > 0 && !h.querySelector('.cmp-k')) h.insertAdjacentHTML('afterbegin', `<span class="cmp-k" aria-hidden="true">${String.fromCharCode(64 + i)}</span>`); });
    for (const td of t.querySelectorAll('tbody td')) { const v = td.textContent.trim().toLowerCase(); if (/^(да|yes|✓|✔|\+|есть)$/.test(v)) td.classList.add('cmp-y'); else if (/^(нет|no|✗|✘|✕|-|—|–|нету)$/.test(v)) td.classList.add('cmp-n'); }
  }
}
/**
 * Применить шаблон к карточке. pref: 'auto' | имя шаблона | 'prose'. final=false во время стрима (липкий выбор: не мигает между шаблонами).
 * Возвращает фактический шаблон (или null).
 */
export function applyTemplate(card, { text = '', title = '', pref = 'auto', final = true } = {}) {
  const cur = card.dataset.tpl || ''; let tpl;
  if (pref === 'prose') { tpl = null; card.dataset.tplWhy = 'выбрано вручную: проза'; } else if (pref && pref !== 'auto') { tpl = pref; card.dataset.tplWhy = 'выбрано вручную'; }
  else { const sel = selectTemplate(featuresOf(card, text, title)); tpl = sel.template; card.dataset.tplWhy = sel.reason; if (!final && cur && !tpl) tpl = cur; if (!final && cur && tpl && tpl !== cur && card.dataset.tplLock) tpl = cur; }
  if (tpl) { card.dataset.tpl = tpl; if (!final && pref === 'auto') card.dataset.tplLock = '1'; } else { delete card.dataset.tpl; card.querySelector(':scope > .tpl-top')?.remove(); }
  if (final) delete card.dataset.tplLock;
  card.dataset.tplPref = pref || 'auto';
  if (tpl) { paintTop(card, tpl, text); if (tpl === 'compare') decorateCompare(card); }
  if (tpl === 'places') mountMiniMap(card, extractPlaces(text)).catch(() => {}); else if (card.querySelector(':scope > .tpl-map')) mountMiniMap(card, []);
  if (final) mountArticle(card, { text, tpl });
  // hero: первое фото — «обложка» только в explainer/summary; признак ставим на блок (CSS), слота при отсутствии фото нет
  card.querySelectorAll('.cb[data-type="photo"]').forEach((b, i) => b.classList.toggle('tpl-hero', i === 0 && (tpl === 'explainer' || tpl === 'summary')));
  return tpl;
}
