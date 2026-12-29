/* NOX · отрисовка 8 карточек. Ничего не выдумывает: нет поля — «н/д» (UNKNOWN != 0).
   Действия не выполняет сама: шлёт событие nox:card-action {card, id, action, data}; обработчик — вызывающая сторона. */
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';

if (typeof document !== 'undefined' && !document.getElementById('nox-cards-css')) {
  const l = document.createElement('link'); l.id = 'nox-cards-css'; l.rel = 'stylesheet'; l.href = new URL('./ui-cards.css', import.meta.url).href; document.head.append(l);
}
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const md = (t) => DOMPurify.sanitize(marked.parse(String(t || '')), { USE_PROFILES: { html: true } });
const na = (v, unit = '') => (v === undefined || v === null || v === '' ? 'н/д' : esc(v) + unit);
const list = (a, f = esc) => (Array.isArray(a) && a.length ? '<ul>' + a.map((x) => `<li>${f(x)}</li>`).join('') + '</ul>' : '');
const btn = (action, label, extra = '', attrs = '') => `<button type="button" class="nc-b ${extra}" data-a="${action}" ${attrs}>${esc(label)}</button>`;
const safeUrl = (u) => (/^(https?:|blob:|\/(?!\/)|\.\/)/i.test(String(u || '')) ? String(u) : '');
const BADGES = { fact: 'ФАКТ S03', web: 'ВЕБ-ФАКТ', code: 'ПРОВЕРЕНО КОДОМ', hypothesis: 'ГИПОТЕЗА', unknown: 'НЕ ЗНАЮ' };

const R = {
  'card.answer': ['Ответ', (d) => `<div class="md">${md(d.text)}</div>${(d.badges || []).length ? '<div class="nc-badges">' + d.badges.map((b) => { const k = BADGES[b.kind] ? b.kind : 'unknown', u = safeUrl(b.url); const t = `[${BADGES[k]}]${b.label ? ' ' + esc(b.label) : ''}`; return u ? `<a class="nc-badge ${k}" href="${esc(u)}" target="_blank" rel="noopener">${t}</a>` : `<span class="nc-badge ${k}">${t}</span>`; }).join('') + '</div>' : ''}`],
  'card.council_trace': ['След консилиума', (d) => `${list(d.members, (m) => `<b>${na(m.name)}</b> · вес ${na(m.weight)}${m.note ? ' — ' + esc(m.note) : ''}`)}${d.verified ? `<p>Проверено исполнением: ${esc(d.verified)}</p>` : ''}${d.critic ? `<p>Возражение критика: ${esc(d.critic)}</p>` : ''}${d.variants ? '<div class="nc-cols">' + d.variants.map((v) => `<div><h5>${esc(v.title)}</h5><p>${esc(v.text)}</p></div>`).join('') + '</div>' : ''}`, true],
  'card.vibe_diff': ['Код и изменения', (d) => `<div class="nc-badges">${(d.checks || []).map((c) => `<span class="nc-badge ${c.ok === true ? 'code' : c.ok === false ? 'bad' : 'unknown'}">${esc(c.name)}: ${c.ok === true ? 'прошло' : c.ok === false ? 'не прошло' : 'н/д'}</span>`).join('')}</div>${d.diff ? '<pre class="nc-diff">' + String(d.diff).split('\n').map((l) => `<span class="${/^\+/.test(l) ? 'add' : /^-/.test(l) ? 'del' : /^@@/.test(l) ? 'hunk' : ''}">${esc(l) || ' '}</span>`).join('') + '</pre>' : ''}${d.preview_html ? `<iframe class="nc-preview" sandbox="allow-scripts" title="Превью" srcdoc="${esc(d.preview_html)}"></iframe>` : ''}<div class="nc-row">${btn('apply', 'Применить', 'main')}${btn('rollback', 'Откатить')}</div>`],
  'card.action_gate': ['Подтверждение действия', (d) => `<p><b>${na(d.summary)}</b></p><pre>${na(d.command)}</pre><h5>Три риска</h5>${list(d.risks) || '<p>н/д</p>'}<p>Точка отката: ${na(d.rollback_ref)} · Лимит: ${na(d.limit)}</p><div class="nc-row">${btn('allow', 'Разрешить', 'main', d.command && d.rollback_ref && d.risks?.length ? '' : 'disabled title="Нет команды, рисков или точки отката"')}${btn('deny', 'Отклонить')}${btn('stop', 'STOP', 'stop')}</div>`],
  'card.horizon_abc': ['Горизонт A / B / C', (d) => `<div class="nc-cols">${(d.scenarios || []).map((s) => `<div><h5>${esc(s.id)} · ${esc(s.title)}</h5><p>${esc(s.text)}</p><p class="dim">Срок: ${na(s.deadline)} · Обратимость: ${na(s.reversible)}<br>Триггер: ${na(s.trigger)}</p></div>`).join('')}</div>${d.blind_spots ? '<h5>Слепые зоны</h5>' + list(d.blind_spots) : ''}`],
  'card.memory_ops': ['Память', (d) => `<table><tr><th>Что</th><th>Факт</th><th>С</th><th>Источник</th><th></th></tr>${(d.facts || []).map((f) => `<tr><td>${esc({ recalled: 'поднято', written: 'записано', revoked: 'отозвано' }[f.op] || f.op)}</td><td>${esc(f.text)}</td><td>${na(f.valid_from)}</td><td>${na(f.source)}</td><td>${f.id ? btn('forget', 'Забыть', 'stop', `data-fact="${esc(f.id)}"`) : ''}</td></tr>`).join('')}</table>`],
  'card.k1_telemetry': ['Тело K1', (d) => `<div class="nc-tel">${[['GPU', d.gpu, ' %'], ['VRAM', d.vram_gb, ' ГБ'], ['RAM', d.ram_gb, ' ГБ'], ['SSD', d.ssd_gb, ' ГБ'], ['Темп.', d.temp_c, ' °C'], ['Рой', d.swarm, '']].map(([n, v, u]) => `<div><b>${na(v, u)}</b><span>${n}</span></div>`).join('')}</div><p class="dim">Замер: ${na(d.measured_at)}</p>`],
  'card.artifact': ['Файлы и медиа', (d) => `${d.audio && safeUrl(d.audio) ? `<audio controls preload="none" src="${esc(safeUrl(d.audio))}"></audio>` : ''}${d.table ? '<table>' + d.table.map((r) => '<tr>' + r.map((c) => `<td>${esc(c)}</td>`).join('') + '</tr>').join('') + '</table>' : ''}${list(d.files, (f) => (safeUrl(f.url) ? `<a href="${esc(safeUrl(f.url))}" download>${esc(f.name)}</a>` : esc(f.name) + ' (нет ссылки)'))}`]
};

export function renderCard(c) {
  const [title, body, fold] = R[c.type];
  const el = document.createElement(fold ? 'details' : 'section');
  el.className = 'nc ' + c.type.replace('card.', 'nc-') + (c.done ? '' : ' live'); el.dataset.id = c.id;
  el.innerHTML = `<${fold ? 'summary' : 'h4'}>${title}</${fold ? 'summary' : 'h4'}>${body(c.data)}`;
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-a]'); if (!b || b.disabled) return;
    el.dispatchEvent(new CustomEvent('nox:card-action', { bubbles: true, detail: { card: c.type, id: c.id, action: b.dataset.a, fact: b.dataset.fact, data: c.data } }));
  });
  return el;
}

/** до 5 следующих действий (OM-ADV-001): по нажатию только копирует/подставляет в ввод */
export function renderNext(actions, onPick) {
  const el = document.createElement('div'); el.className = 'nc-next';
  (actions || []).slice(0, 5).forEach((a) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'nc-b';
    b.title = [a.rationale, a.prerequisites && 'Условия: ' + a.prerequisites, a.risk && 'Риск: ' + a.risk, a.status].filter(Boolean).join('\n');
    b.textContent = a.label || a.command; b.addEventListener('click', () => onPick(a.command || a.label)); el.append(b);
  });
  return el;
}
export function renderCards(host, cards) { host.replaceChildren(...cards.map(renderCard)); }
