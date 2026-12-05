/* NOX mobile: лента «Мир» в духе ВК. Истории-полка, посты встык (линия 1px), карточка-статья с адаптивным выбором шаблона.
   Только реальные данные: сводка дня, заметки/тексты Писателя, задачи доски. Подсказки помечены «подсказка», это не новости и не данные сервера. */
import { $, $$, esc, ic, LS, ago, state, sheet, route, ACTS, tbl, md, share, toast } from './core.js';
import { call } from './api.js';
import { scene, scenePip } from './scenes.js';

const words = (t) => (String(t).trim().match(/\S+/g) || []).length;
const mins = (t) => Math.max(1, Math.round(words(t) / 180));
const firstLine = (t) => String(t).trim().split(/\n+/)[0].replace(/^#+\s*/, '').replace(/[*_`>]/g, '').trim();
const titleOf = (t) => { const f = firstLine(t); if (f.length <= 90) return f; const s = f.split(/(?<=[.!?…])\s/)[0]; return (s.length <= 90 ? s : s.slice(0, 87).trimEnd() + '…'); };
const leadOf = (t) => { const rest = String(t).trim().split(/\n+/).slice(1).join(' ').replace(/^[-*\d.)\s]+/, '').replace(/[*_`>#]/g, '').trim(); const base = rest || String(t).replace(/[*_`>#]/g, ''); return base.length > 160 ? base.slice(0, 157).trimEnd() + '…' : base; };
const listItems = (t) => String(t).split(/\n/).map((l) => l.trim()).filter((l) => /^([-*•]|\d+[.)])\s+/.test(l)).map((l) => l.replace(/^([-*•]|\d+[.)])\s+/, ''));

/* Адаптивный выбор шаблона карточки (MOB «карточка-статья»): по длине, структуре и наличию обложки.
   hero  — лонгрид (>=90 слов или есть заголовки): обложка сверху, заголовок, лид, «N мин»;
   list  — >=3 пунктов списка: чек-карточка с первыми пунктами;
   quote — короткая мысль (<=30 слов) или в кавычках: крупная типографика на сцене;
   split — средний текст (31-89 слов): квадратная сцена слева, заголовок и лид справа. */
export function pickTemplate(text) {
  const w = words(text), li = listItems(text).length, hasH = /^#{1,3}\s/m.test(text);
  if (li >= 3 && li >= w / 14) return 'list';
  if (w >= 90 || hasH) return 'hero';
  if (w <= 30 || /^["«“].+["»”]$/s.test(String(text).trim())) return 'quote';
  return 'split';
}
const key = (p) => p.id || p.sub + p.body.slice(0, 40);

function cardHTML(p) {
  const tpl = p.tpl || pickTemplate(p.body), seed = key(p), t = esc(titleOf(p.body));
  if (tpl === 'hero') return `<button class="art-c hero-c" data-act="read" data-k="${esc(p.k)}" aria-label="Открыть статью: ${t}"><span class="cover">${scene(seed, { h: 170 })}<em class="mt">${mins(p.body)} мин чтения</em></span><span class="tt">${t}</span><span class="ld">${esc(leadOf(p.body))}</span></button>`;
  if (tpl === 'list') { const it = listItems(p.body); return `<button class="art-c list-c" data-act="read" data-k="${esc(p.k)}" aria-label="Открыть список: ${t}"><span class="tt">${t}</span><ul>${it.slice(0, 4).map((x) => `<li>${esc(x.length > 70 ? x.slice(0, 67) + '…' : x)}</li>`).join('')}</ul>${it.length > 4 ? `<span class="more">и ещё ${it.length - 4}</span>` : ''}</button>`; }
  if (tpl === 'quote') return `<button class="art-c quote-c" data-act="read" data-k="${esc(p.k)}" aria-label="Открыть: ${t}">${scene(seed, { palette: 'night', kind: 'nebula', h: 150 })}<q>${esc(String(p.body).trim().replace(/^["«“]|["»”]$/g, '').slice(0, 220))}</q></button>`;
  return `<button class="art-c split-c" data-act="read" data-k="${esc(p.k)}" aria-label="Открыть: ${t}"><span class="th">${scene(seed, { h: 200 })}</span><span class="tx"><span class="tt">${t}</span><span class="ld">${esc(leadOf(p.body))}</span><span class="mt2">${mins(p.body)} мин · ${words(p.body)} слов</span></span></button>`;
}

export async function collect() {
  const [m, notes] = await Promise.all([call('/api/nox/morning'), (await tbl('notes')).toArray()]);
  const posts = [], txt = m.data && (m.data.text || m.data.summary);
  if (txt) posts.push({ k: 'morning', who: 'NOX · ИИ', sub: 'сводка дня · с сервера', body: String(txt), mark: 'ИИ', pal: 'night' });
  notes.sort((a, b) => b.ts - a.ts).forEach((n) => posts.push({ k: 'n' + n.id, id: n.id, who: 'Вы', sub: (words(n.text) > 30 ? 'текст · ' : 'заметка · ') + ago(n.ts), body: n.text, ts: n.ts, mark: 'Я', own: true }));
  const b = LS.get('nox.board', {}); const cur = [...(b['В работе'] || []), ...(b['К делу'] || [])];
  if (cur.length) posts.push({ k: 'board', who: 'Доска', sub: 'ваши задачи', body: 'Что в работе\n' + cur.slice(0, 8).map((x) => '- ' + x).join('\n'), mark: '✓', tpl: cur.length >= 3 ? 'list' : undefined });
  return { m, posts };
}
const TIPS = [
  { k: 't1', who: 'NOX', sub: 'подсказка', body: 'Продиктуйте мысль на Пульте, и она станет заметкой. Заметки длиннее нескольких абзацев сами превращаются в карточки-статьи с обложкой.', mark: 'ИИ' },
  { k: 't2', who: 'NOX', sub: 'подсказка', body: '«Не знаю» лучше выдумки. Если сервер молчит, вы увидите честную пометку «нет связи», а не придуманный ответ.', mark: 'ИИ' }
];

const STORIES = (m, posts) => {
  const notes = posts.filter((p) => p.own).length, b = LS.get('nox.board', {}), wip = (b['В работе'] || []).length;
  return [
    { id: 's-sum', t: 'Сводка', pal: 'dawn', new: m.cls.status === 'LIVE', go: '#/world', body: m.cls.status === 'LIVE' ? String((m.data.text || m.data.summary) || '') : 'Сводка недоступна: ' + m.cls.reason },
    { id: 's-notes', t: 'Заметки', pal: 'violet', new: notes > 0, body: notes ? `Заметок на устройстве: ${notes}. Они ниже в ленте.` : 'Заметок пока нет. Создайте на Пульте кнопкой «Заметка».' },
    { id: 's-board', t: 'Доска', pal: 'lagoon', new: wip > 0, body: wip ? `В работе: ${wip}.` : 'В работе пока ничего. Откройте вкладку «Доска».' },
    { id: 's-write', t: 'Писатель', pal: 'rose', go: '#/studio/writer', body: 'Студия писателя: тема, тон, длина, затем документ.' },
    { id: 's-voice', t: 'Голос', pal: 'dawn', go: '#/ai', body: 'Голосовой диалог с орбом. Я ИИ, не человек.' }
  ];
};

let POSTS = [];
export function renderFeed(w, data) {
  const { m, posts } = data; POSTS = posts.length ? posts : [];
  const all = [...posts, ...(posts.length < 3 ? TIPS : [])];
  POSTS = all;
  const st = STORIES(m, posts);
  w.innerHTML = `<div class="shelf" role="list" aria-label="Истории">${st.map((s) => `<button class="stv2" role="listitem" data-act="story" data-i="${esc(s.id)}"><span class="ring ${s.new ? 'new' : ''}"><span class="in">${scenePip(s.id, s.pal)}</span></span><small>${s.t}</small></button>`).join('')}</div>` +
    (m.cls.status !== 'LIVE' ? `<div class="pad" style="padding-bottom:12px">${state(m.cls.status, 'сводка дня: ' + m.cls.reason)}</div>` : '') +
    `<div class="feed2">${all.map((p) => `<article class="post2"><header class="ph2"><span class="ava2${p.own ? ' me' : ''}">${p.own ? '' : scenePip('a' + p.who, p.pal === 'night' ? 'night' : undefined)}<b>${esc(p.mark || p.who[0])}</b></span><span><b>${esc(p.who)}</b><small>${esc(p.sub)}</small></span></header>${cardHTML(p)}<div class="act2"><button data-act="copy" data-t="${esc(p.body)}" aria-label="Копировать">${ic('copy')}</button><button data-act="share" data-t="${esc(p.body)}" aria-label="Поделиться">${ic('note')}</button><button data-act="read" data-k="${esc(p.k)}" class="r" aria-label="Открыть">${ic('next')}</button></div></article>`).join('')}</div>`;
  window.__stories = st;
}
ACTS.story = (a) => {
  const s = (window.__stories || []).find((x) => x.id === a.dataset.i); if (!s) return;
  sheet(`<div class="story">${scene(s.id, { palette: s.pal, h: 220, cls: 'big' })}<h3>${esc(s.t)}</h3><p>${esc(s.body)}</p>${s.go ? `<button class="btn p" data-go="${s.go}" style="width:100%">Открыть</button>` : ''}</div>`);
};
ACTS.read = async (a) => {
  const p = POSTS.find((x) => x.k === a.dataset.k); if (!p) return;
  const s = sheet(`<article class="reader"><div class="rc">${scene(key(p), { h: 160, palette: p.pal })}</div><h3>${esc(titleOf(p.body))}</h3><small class="mut">${esc(p.who)} · ${esc(p.sub)} · ${mins(p.body)} мин</small><div class="rb" id="rb"><p>${esc(p.body)}</p></div><div class="row2" style="margin-top:12px"><button class="btn s" data-act="copy" data-t="${esc(p.body)}">Копировать</button><button class="btn p" data-act="share" data-t="${esc(p.body)}">Поделиться</button></div></article>`);
  const rb = $('#rb', s); if (rb) rb.innerHTML = await md(p.body);
};

/* ===== Мир: лента + доска + события (переопределяет маршрут из views.js: импортируется после него) ===== */
export async function worldFeed(v) { const w = $('#wb', v); const d = await collect(); renderFeed(w, d); }
