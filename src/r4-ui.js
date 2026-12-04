/* NOX · РЕЗОНАНС — round 4: числовые ссылки [n] в тексте ответа → кнопки-цитаты + карточка источника при hover/focus (паттерн Perplexity / AI Elements Inline Citation).
   Источники — только те, что реально есть в блоке «Источники» этого ответа (title/host/href из карточки); favicon по сети НЕ запрашивается (приватность) — буква-плашка.
   DOM строится createElement/textContent (без innerHTML из данных) — после DOMPurify ничего небезопасного не добавляется. */
const SKIP = 'a,code,pre,button,.src-row,.mermaid-host,.cb-code,.cite,svg,.ed';
const mk = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

/** [1] → <sup class="cite"><button>1</button></sup>, только если в этом ответе есть источник с таким номером. Возвращает число заменённых ссылок. */
export function linkCitations(el) {
  const chips = [...el.querySelectorAll('.src-row .src-chip')]; const body = el.querySelector('.card-b'); if (!chips.length || !body) return 0;
  const nodes = []; const w = document.createTreeWalker(body, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (/\[\d{1,2}\]/.test(n.data) && !n.parentElement.closest(SKIP) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT) });
  while (w.nextNode()) nodes.push(w.currentNode); let n = 0;
  for (const t of nodes) {
    const parts = t.data.split(/(\[\d{1,2}\])/); if (parts.length < 3) continue; const frag = document.createDocumentFragment(); let any = false;
    for (const p of parts) { const m = /^\[(\d{1,2})\]$/.exec(p); const k = m && +m[1];
      if (k && k >= 1 && k <= chips.length) { const sup = mk('sup', 'cite'); const b = mk('button', 'cite-b', String(k)); b.type = 'button'; b.dataset.n = String(k); b.setAttribute('aria-label', 'Источник ' + k + ': ' + (chips[k - 1].querySelector('.src-t')?.textContent || '')); sup.append(b); frag.append(sup); any = true; n++; }
      else if (p) frag.append(document.createTextNode(p)); }
    if (any) t.replaceWith(frag);
  }
  return n;
}

let pop, popFor = null, showT = 0, hideT = 0, warm = 0;
function ensurePop() { if (pop) return pop; pop = mk('div', 'srcpop r4-ui'); pop.setAttribute('role', 'tooltip'); pop.id = 'srcpop'; pop.hidden = true; document.body.append(pop); pop.addEventListener('pointerenter', () => clearTimeout(hideT)); pop.addEventListener('pointerleave', () => hide()); return pop; }
function infoOf(target) {
  const root = target.closest('.msg'); const chips = root ? [...root.querySelectorAll('.src-row .src-chip')] : []; let chip = target.classList.contains('src-chip') ? target : chips[+(target.dataset.n || 0) - 1]; if (!chip) return null;
  const n = chips.indexOf(chip) + 1; const title = chip.querySelector('.src-t')?.textContent || chip.textContent; const host = chip.querySelector('.src-h')?.textContent || ''; return { chip, n, title, host, href: chip.getAttribute('href') || '' };
}
function show(target) {
  const i = infoOf(target); if (!i) return; const p = ensurePop(); clearTimeout(hideT); popFor = target;
  p.replaceChildren(); const top = mk('div', 'sp-top'); const fav = mk('span', 'sp-fav', (i.host || i.title || '?').replace(/^www\./, '')[0].toUpperCase()); fav.setAttribute('aria-hidden', 'true');
  top.append(fav, mk('span', 'sp-host', i.host || 'без ссылки'), mk('span', 'sp-n', '[' + i.n + ']')); p.append(top, mk('div', 'sp-t', i.title), mk('div', 'sp-f', i.href ? 'Откроется в новой вкладке · данные только из этого ответа' : 'Ссылка не указана в ответе'));
  p.hidden = false; target.setAttribute('aria-describedby', 'srcpop');
  const r = target.getBoundingClientRect(), pr = p.getBoundingClientRect(); const x = Math.max(8, Math.min(r.left + r.width / 2 - pr.width / 2, innerWidth - pr.width - 8)); const up = r.top - pr.height - 8 > 8;
  p.style.left = x + 'px'; p.style.top = (up ? r.top - pr.height - 8 : r.bottom + 8) + 'px'; p.dataset.side = up ? 'top' : 'bottom'; p.classList.remove('in'); void p.offsetWidth; p.classList.add('in');
}
function hide(now) { clearTimeout(showT); clearTimeout(hideT); hideT = setTimeout(() => { if (!pop) return; pop.hidden = true; popFor?.removeAttribute('aria-describedby'); popFor = null; warm = performance.now(); }, now ? 0 : 140); }
/** делегирование на корне чата: .src-chip и .cite-b; задержка 350 мс, после первого показа — мгновенно (Radix skipDelay) */
export function installSrcPop(root) {
  const on = (t) => t?.closest?.('.src-chip,.cite-b'); const sched = (t) => { clearTimeout(showT); clearTimeout(hideT); showT = setTimeout(() => show(t), performance.now() - warm < 900 || popFor ? 0 : 350); };
  root.addEventListener('pointerover', (e) => { const t = on(e.target); if (t && e.pointerType !== 'touch' && t !== popFor) sched(t); });
  root.addEventListener('pointerout', (e) => { const t = on(e.target); if (t && !t.contains(e.relatedTarget)) hide(); });
  root.addEventListener('focusin', (e) => { const t = on(e.target); if (t) { clearTimeout(hideT); show(t); } });
  root.addEventListener('focusout', (e) => { if (on(e.target)) hide(true); });
  root.addEventListener('keydown', (e) => { if (e.key === 'Escape' && pop && !pop.hidden) { hide(true); } });
  root.addEventListener('click', (e) => { const b = e.target.closest('.cite-b'); if (!b) return; const i = infoOf(b); if (!i) return; i.chip.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); i.chip.classList.remove('flash'); void i.chip.offsetWidth; i.chip.classList.add('flash'); i.chip.focus?.({ preventScroll: true }); });
}
