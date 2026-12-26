/* NOX · P1: единая шапка раздела (DEF-009/016) + «Ждут сервер (N)» одним блоком (DEF-003). Правит DOM после отрисовки страницы, страницы не трогает. */
const TCODE = /^\s*(T\d{1,2}|NOX HELION|pkg[\w-]*)\s*·\s*/i;
export function heads(view) {
  view.querySelectorAll('.page-pretitle:not([data-p1])').forEach((p) => { p.dataset.p1 = '1'; const t = p.textContent.replace(TCODE, '').replace(/\s*·\s*T\d{1,2}\b/i, '').replace(/^(NOX HELION|T\d{1,2})$/i, '').trim(); p.textContent = t ? t[0].toUpperCase() + t.slice(1) : ''; p.hidden = !t; });
  view.querySelectorAll('.ws-h:not([data-p1])').forEach((h) => { h.dataset.p1 = '1'; const st = [...h.querySelectorAll(':scope > nox-state')]; if (st.length < 2) return;   // несколько бейджей → один чип + «ещё N»
    const b = document.createElement('button'); b.type = 'button'; b.className = 'p1-more'; b.textContent = `+${st.length - 1}`; b.title = 'Показать остальные статусы'; b.setAttribute('aria-expanded', 'false'); st[0].after(b);
    b.addEventListener('click', () => { const o = h.toggleAttribute('data-more'); b.setAttribute('aria-expanded', String(o)); }); st.slice(1).forEach((s) => s.classList.add('p1-st-x')); });
  view.querySelectorAll('.row-cards:not([data-p1h])').forEach((row) => { const tiles = [...row.querySelectorAll(':scope > div > .card.card-sm')].filter((c) => /(^|\s)HOLD\b|ждёт сервер/i.test(c.textContent)); if (tiles.length < 2) return; row.dataset.p1h = '1';
    const items = tiles.map((c) => { const l = [...c.querySelectorAll('.text-secondary')].pop()?.textContent.replace(/\s*·\s*HOLD/i, '').replace(/\s*·\s*ждёт сервер/i, '').trim() || c.textContent.trim().replace(/\s+/g, ' '); return `<li>${l.replace(/[<&]/g, '')}</li>`; });
    const w = document.createElement('div'); w.className = 'col-12'; w.innerHTML = `<div class="card card-sm p1-wait"><div class="card-body"><b class="p1-wait-t">Появится с сервером (${tiles.length})</b><ul class="p1-wait-l">${items.join('')}</ul><span class="text-secondary small">Сервер не подключён — замеров нет, ничего не выдумываем.</span></div></div>`;
    tiles.forEach((c) => c.parentElement.remove()); row.append(w); });
}
