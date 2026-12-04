/* NOX · <nox-article-card>: «шапка статьи» карточки ответа (DES-CARD-032). Лид (прямой вывод одной строкой, ТОЛЬКО если он есть в ответе), мета (источники, время чтения),
   блок «Факты» (3–6 мини-статов, только реальные числа из текста; нет фактов — нет блока) и поповеры источников [n] в тексте с переходом к чипу источника.
   Ничего не выдумывается: нет «Вывод:/Итог:/Коротко:» — нет лида; [n] без записи в списке источников честно помечается; даты нет (as_of приходит от сервера, клиент его не вычисляет). */
import { extractStats } from './templates.js';
const SAFE = /^https?:\/\//i;
const LEDE = /^\s*(?:[*_>#\s-]*)(?:вывод|итог|коротко|кратко|главное|tl;dr)(?:[*_\s]*)[:—–-]\s*(.+)$/i;
const clean = (s) => String(s).replace(/\[\d{1,2}\]/g, '').replace(/[*_`>#]/g, '').replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\s+/g, ' ').trim();
/** чистая функция: данные шапки из текста ответа и списка источников */
export function articleData(text, sources = [], { tpl = null } = {}) {
  let lede = ''; for (const line of String(text || '').replace(/```[\s\S]*?```/g, '').split(/\n+/)) { const m = LEDE.exec(line); if (m) { lede = clean(m[1]); if (lede.length > 220) lede = lede.slice(0, 217).replace(/\s+\S*$/, '') + '…'; break; } }
  const words = (String(text || '').replace(/```[\s\S]*?```/g, ' ').match(/[\p{L}\p{N}]+/gu) || []).length;
  const facts = tpl === 'data' ? [] : (() => { const f = extractStats(String(text).replace(/\[\d{1,2}\]/g, ''), 8, true); if (f.length < 3) return []; const lines = String(text).split(/\n+/); return f.map((x) => { const ln = lines.find((l) => l.replace(/\s/g, ' ').includes(x.value + (x.unit ? ' ' + x.unit : '')) || l.includes(x.value + x.unit)) || ''; const c = /\[(\d{1,2})\]/.exec(ln.slice(Math.max(0, ln.indexOf(x.value)))); let label = x.label; if (!label || /^\[?\d/.test(label)) { const k = ln.indexOf(x.value), pre = clean(ln.slice(0, k < 0 ? 0 : k)).split(/[.;!?]\s*/).pop().replace(/[\s—–:,-]+$/, ''); label = pre.split(/\s+/).slice(-4).join(' '); } return { value: x.value + (/^[%×x]$/i.test(x.unit) ? '' : ' ') + x.unit, label, src: c ? +c[1] : 0 }; }).filter((x) => x.label).slice(0, 6); })();
  return { lede, facts, meta: { sources: sources.length, mins: words >= 80 ? Math.max(1, Math.round(words / 180)) : 0 } };
}
const Base = globalThis.HTMLElement || class {};
export class NoxArticleCard extends Base {
  set data(d) { this._d = d; this.#render(); } get data() { return this._d; }
  #render() {
    const d = this._d || {}, has = d.lede || d.facts?.length; this.replaceChildren(); this.hidden = !has; if (!has) return;
    if (d.lede) { const p = document.createElement('p'); p.className = 'art-lede'; p.textContent = d.lede; this.append(p); }
    if (d.meta && (d.meta.sources || d.meta.mins)) { const m = document.createElement('p'); m.className = 'art-meta'; m.textContent = [d.meta.sources ? `источников: ${d.meta.sources}` : '', d.meta.mins ? `чтение ≈ ${d.meta.mins} мин` : ''].filter(Boolean).join(' · '); this.append(m); }
    if (d.facts?.length) { const ul = document.createElement('ul'); ul.className = 'art-facts'; ul.setAttribute('aria-label', 'Факты'); for (const f of d.facts) { const li = document.createElement('li'); const b = document.createElement('b'); b.textContent = f.value; const l = document.createElement('span'); l.textContent = f.label; li.append(b, l); if (f.src) { const c = document.createElement('button'); c.type = 'button'; c.className = 'cite'; c.dataset.n = f.src; c.textContent = `[${f.src}]`; c.setAttribute('aria-label', `Источник ${f.src}`); li.append(c); } ul.append(li); } this.append(ul); }
  }
}
if (globalThis.customElements && !customElements.get('nox-article-card')) customElements.define('nox-article-card', NoxArticleCard);

const chipsOf = (card) => [...card.querySelectorAll('.cb[data-type="sources"] .src-chip')];
const srcOf = (chip) => ({ title: chip.querySelector('.src-t')?.textContent || chip.textContent.trim(), host: chip.querySelector('.src-h')?.textContent || '', href: chip.tagName === 'A' && SAFE.test(chip.getAttribute('href') || '') ? chip.href : '' });
/** [n] в тексте → кнопки-цитаты (только если у ответа есть список источников; идемпотентно) */
export function citeify(card) {
  if (!chipsOf(card).length) return 0; let n = 0;
  for (const root of card.querySelectorAll('.cb-prose:not([data-cited])')) {
    root.dataset.cited = '1'; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (t) => (/\[\d{1,2}\]/.test(t.nodeValue) && !t.parentElement.closest('a,code,pre,button,.cite') ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT) }); const nodes = []; while (w.nextNode()) nodes.push(w.currentNode);
    for (const t of nodes) { const parts = t.nodeValue.split(/(\[\d{1,2}\])/), f = document.createDocumentFragment(); for (const p of parts) { const m = /^\[(\d{1,2})\]$/.exec(p); if (m) { const b = document.createElement('button'); b.type = 'button'; b.className = 'cite'; b.dataset.n = m[1]; b.textContent = p; b.setAttribute('aria-label', `Источник ${m[1]}`); b.setAttribute('aria-haspopup', 'dialog'); f.append(b); n++; } else if (p) f.append(document.createTextNode(p)); } t.replaceWith(f); }
  }
  return n;
}
function wire(card) {
  if (card._artWired) return; card._artWired = true; let pop = null, opener = null;
  const close = (ret = true) => { if (!pop) return; pop.remove(); pop = null; if (ret && opener?.isConnected) opener.focus(); opener = null; };
  card.addEventListener('click', (e) => {
    const b = e.target.closest('.cite'); if (!b) { if (pop && !e.target.closest('.art-pop')) close(false); return; }
    if (pop && opener === b) return close(); close(false); opener = b; const n = +b.dataset.n, chip = chipsOf(card)[n - 1], s = chip ? srcOf(chip) : null;
    pop = document.createElement('div'); pop.className = 'art-pop'; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', `Источник ${n}`); pop.tabIndex = -1;
    const h = document.createElement('p'); h.className = 'art-pop-t'; h.textContent = s ? s.title : `Источник [${n}] не найден в списке источников этого ответа`; pop.append(h);
    if (s?.host) { const x = document.createElement('p'); x.className = 'art-pop-h mono'; x.textContent = s.host; pop.append(x); }
    const bar = document.createElement('div'); bar.className = 'art-pop-b';
    if (s?.href) { const a = document.createElement('a'); a.href = s.href; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = 'Открыть источник ↗'; bar.append(a); }
    if (chip) { const g = document.createElement('button'); g.type = 'button'; g.textContent = 'К списку источников'; g.addEventListener('click', () => { close(false); chip.setAttribute('tabindex', '-1'); chip.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); chip.focus({ preventScroll: true }); chip.classList.add('src-hit'); setTimeout(() => chip.classList.remove('src-hit'), 1800); }); bar.append(g); }
    const x = document.createElement('button'); x.type = 'button'; x.textContent = 'Закрыть'; x.addEventListener('click', () => close()); bar.append(x); pop.append(bar);
    card.append(pop); const cr = card.getBoundingClientRect(), br = b.getBoundingClientRect(); pop.style.top = Math.round(br.bottom - cr.top + 6) + 'px'; pop.style.left = Math.max(8, Math.min(Math.round(br.left - cr.left), cr.width - 280)) + 'px'; pop.focus({ preventScroll: true });
  });
  card.addEventListener('keydown', (e) => { if (e.key === 'Escape' && pop) { e.stopPropagation(); close(); } });
}
/** Подключение к карточке (вызывается templates.applyTemplate на финале ответа) */
export function mountArticle(card, { text = '', tpl = null } = {}) {
  const chips = chipsOf(card), d = articleData(text, chips, { tpl }); if (tpl === 'research') d.meta.sources = 0; /* счётчик источников уже есть в плашках шаблона */ let el = card.querySelector(':scope > nox-article-card');
  if (!d.lede && !d.facts.length) el?.remove(); else { if (!el) { el = document.createElement('nox-article-card'); card.insertBefore(el, card.querySelector(':scope > .tpl-top') || card.querySelector(':scope > .card-b')); } el.data = d; if (d.lede) for (const p of card.querySelectorAll('.cb-prose > p:not([data-lede-src])')) if (LEDE.test(p.textContent)) { p.dataset.ledeSrc = '1'; break; } }
  const cited = citeify(card); if (cited || el || chips.length) { wire(card); card.dataset.art = '1'; } return { lede: !!d.lede, facts: d.facts.length, cites: cited };
}
