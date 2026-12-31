// NOX · доводка до референсов, группа 5: декоративные HUD-модули без цифр (свой SVG/canvas), всё движется.
// ref07 главная/CRM, ref09 настройки, ref10 сервисы, ref13 бизнес, ref16 умный дом, ref20 карточки, ref21 вики, ref25 телефон, ref31 нексус/пространства.
const view = () => document.getElementById('view');
const phone = matchMedia('(max-width: 759px)');
const H = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const ND = '<small class="r5-nd">Нет данных</small>';
let n = 0;

/* ---------- набор графики ---------- */
const rnd = (seed) => () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const svg = (w, h, body, cls = '') => `<svg class="r5-svg ${cls}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">${body}</svg>`;
function area(seed = 3, color = '#e8a254') {
  const r = rnd(seed + 11); let d = 'M0 60', y = 55; for (let x = 8; x <= 320; x += 8) { y = Math.max(8, Math.min(72, y + (r() - .5) * 30)); d += ` L${x} ${y.toFixed(1)}`; }
  const id = 'r5g' + (++n);
  return svg(320, 80, `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".65"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs><g class="r5-br"><path d="${d} V80 H0Z" fill="url(#${id})"/><path class="r5-dash" d="${d}" fill="none" stroke="${color}" stroke-width="1.6"/></g>`);
}
function bars(seed = 5, k = 24, color = '#e8a254') {
  const r = rnd(seed + 7); let b = '';
  for (let i = 0; i < k; i++) { const h = 12 + r() * 62; b += `<rect class="r5-bar" style="animation-delay:${(-r() * 3).toFixed(2)}s" x="${i * 320 / k + 2}" y="${80 - h}" width="${320 / k - 4}" height="${h}" fill="${i % 5 === 3 ? '#a5342a' : color}"/>`; }
  return svg(320, 80, b);
}
const ring = (p = 62, color = '#e8a254', label = '') => `<div class="r5-ring"><svg viewBox="0 0 80 80" aria-hidden="true"><circle cx="40" cy="40" r="36" class="t"/><circle cx="40" cy="40" r="29" class="b"/><circle cx="40" cy="40" r="29" class="v" pathLength="100" stroke="${color}" stroke-dasharray="${p} 100"/></svg>${label ? `<span>${label}</span>` : ''}</div>`;
const lines = (seed = 2, k = 5) => { const r = rnd(seed + 3); return `<div class="r5-lines">${Array.from({ length: k }, (_, i) => `<p><i class="d${i % 3}"></i><b style="width:${30 + r() * 55 | 0}%"></b><em style="width:${10 + r() * 18 | 0}%;animation-delay:${-i * .7}s"></em></p>`).join('')}</div>`; };
const card = (cls, title, body, note = true) => `<section class="r5-c ${cls}"><h3>${title}${note ? ND : ''}</h3>${body}</section>`;
function hudCircle(size = 420) {
  const c = size / 2; let ticks = '';
  for (let i = 0; i < 90; i++) { const a = i * 4 * Math.PI / 180, r1 = c * .93, r2 = c * (i % 5 ? .89 : .85); ticks += `<line x1="${c + r1 * Math.cos(a)}" y1="${c + r1 * Math.sin(a)}" x2="${c + r2 * Math.cos(a)}" y2="${c + r2 * Math.sin(a)}"/>`; }
  const arc = (r, dash, w, col, cls, s) => `<circle class="${cls}" style="animation-duration:${s}s" cx="${c}" cy="${c}" r="${c * r}" fill="none" stroke="${col}" stroke-width="${w}" stroke-dasharray="${dash}"/>`;
  return `<svg class="r5-hud" viewBox="0 0 ${size} ${size}" aria-hidden="true"><g stroke="#c9a57a" stroke-width="1" opacity=".75">${ticks}</g>${arc(.99, '2 6', 2, '#8a6a42', 'spin', 80)}${arc(.8, `${c * 1.2} ${c * .35}`, 9, '#d9d2c4', 'spin rev', 46)}${arc(.73, '4 5', 7, '#e8a254', 'spin', 30)}${arc(.62, `${c * .9} ${c * .5}`, 2, '#f3c77a', 'spin rev', 22)}${arc(.52, '1 4', 12, '#8a6a42', 'spin', 60)}${arc(.4, `${c * .6} ${c * .2}`, 5, '#c4533f', 'spin rev', 16)}${arc(.3, '', 1, '#f3c77a', '', 9)}${arc(.2, '14 6', 3, '#d9d2c4', 'spin', 12)}<circle cx="${c}" cy="${c}" r="${c * .09}" fill="#050302" stroke="#f3c77a" stroke-width="2" class="r5-pulse"/><path d="M0 ${c}H${c * .36}M${c * 1.64} ${c}H${size}M${c} 0V${c * .12}M${c} ${c * 1.88}V${size}" stroke="#c9a57a" opacity=".6"/></svg>`;
}
function globe(seed = 9) {
  const r = rnd(seed); let g = '<circle cx="60" cy="60" r="52" fill="#1a0f0a" stroke="#e8a254"/>';
  for (let i = 1; i < 5; i++) g += `<ellipse class="r5-mer" style="animation-delay:${-i * 2}s" cx="60" cy="60" rx="52" ry="52" fill="none" stroke="#8a6a42"/><ellipse cx="60" cy="60" rx="52" ry="${52 - i * 12}" fill="none" stroke="#8a6a4266"/>`;
  for (let i = 0; i < 90; i++) { const a = r() * 6.28, d = Math.sqrt(r()) * 48; g += `<circle cx="${60 + d * Math.cos(a)}" cy="${60 + d * Math.sin(a)}" r="${r() * 1.6 + .4}" fill="#f3a45a"/>`; }
  return `<svg class="r5-globe" viewBox="0 0 120 120" aria-hidden="true">${g}</svg>`;
}
const sun = () => '<i class="r5-sun" aria-hidden="true"></i>';

/* ---------- ref13: брокерская панель для бизнес-разделов ---------- */
function broker(page, title, seed) {
  if (page.querySelector('.r5-broker')) return void side3(page, seed);
  const head = page.querySelector('.page-h');
  const top = H(`<div class="r5-broker r5-top" aria-label="${title}: обзор">
    ${card('r5-ava', 'Профиль', `<div class="r5-face">${sun()}</div>${lines(seed, 4)}`)}
    ${card('r5-w2', 'Динамика', area(seed) + bars(seed + 1, 40, '#8a5a22'))}
    ${card('', 'Структура', `<div class="r5-rings">${ring(68)}${ring(41, '#c4533f')}${ring(83, '#d9d2c4')}</div>${lines(seed + 2, 3)}`)}
    ${card('', 'Объём', bars(seed + 4) + area(seed + 5, '#c4533f'))}</div>`);
  head ? head.after(top) : page.prepend(top);
  page.append(H(`<div class="r5-broker r5-bot">
    ${card('', 'Поток', area(seed + 8, '#c4533f') + lines(seed + 8, 3))}
    ${card('', 'Распределение', `<div class="r5-rings">${ring(55, '#f3c77a')}${ring(72, '#a5342a')}</div>${bars(seed + 9, 18, '#c9a57a')}`)}
    ${card('r5-w2', 'Периоды', bars(seed + 10, 48) + area(seed + 11))}
    ${card('', 'Лента', lines(seed + 12, 6))}</div>`));
  page.classList.add('r5-biz');
}

/* третья колонка панелей рядом с рабочей формой — плотность как в ref13 */
function side3(page, seed) {
  const crud = page.querySelector('.nx-crud, table.nx-t'); if (!crud || page.querySelector('.r5-col3')) return;
  const col = H(`<aside class="r5-col3">${card('', 'Сигналы', area(seed + 21, '#c4533f') + lines(seed + 21, 4))}${card('', 'Доли', `<div class="r5-rings">${ring(36)}${ring(64, '#d9d2c4')}${ring(52, '#c4533f')}</div>`)}${card('', 'Нагрузка', bars(seed + 22, 26) + lines(seed + 22, 3))}</aside>`);
  page.append(col); page.classList.add('r5-3');
  const place = () => { const c = page.querySelector('.nx-crud, table.nx-t'); if (c && col.isConnected) { let y = 0, e = c; while (e && e !== page) { y += e.offsetTop; e = e.offsetParent; } col.style.top = (c.getBoundingClientRect().top - page.getBoundingClientRect().top) + 'px'; } };
  place(); setTimeout(place, 600);
}

/* ---------- ref07: стена живых плиток CRM ---------- */
const TI = { u: '<circle cx="24" cy="16" r="8"/><path d="M8 42c2-12 30-12 32 0"/>', m: '<path d="M6 12h36v24H6zM6 12l18 14 18-14"/>', c: '<path d="M8 10h32v30H8zM8 18h32M16 6v8M32 6v8"/>', b: '<path d="M12 34V22a12 12 0 0 1 24 0v12l4 4H8zM20 42h8"/>', p: '<path d="M12 6h9l4 11-6 4c3 7 6 10 13 13l4-6 10 5v8c-18 4-38-18-34-35z"/>', s: '<circle cx="24" cy="24" r="7"/><path d="M24 4v8M24 36v8M4 24h8M36 24h8M10 10l6 6M32 32l6 6M38 10l-6 6M16 32l-6 6"/>', n: '<path d="M10 6h22l8 8v28H10zM16 20h18M16 28h18M16 36h12"/>', k: '<path d="M8 8h10v30H8zM22 8h10v20H22zM36 8h6v34h-6z"/>' };
const ico = (k) => `<svg viewBox="0 0 48 48" aria-hidden="true">${TI[k]}</svg>`;
const pic = (p) => `style="background-image:url(vendor/pics/${p}.webp)"`;
function crm(page) {
  if (page.querySelector('.r5-wall')) return;
  const t = (cls, inner, label, href = '', extra = '') => href ? `<a class="r5-t ${cls}" href="${href}" ${extra}>${inner}<small>${label}</small></a>` : `<button type="button" class="r5-t ${cls}" data-r5-add ${extra}>${inner}<small>${label}</small></button>`;
  const wall = H(`<div class="r5-wall">
    <div class="r5-grp">${t('w2 o', ico('u'), 'Новый контакт')}${t('g', ico('m'), 'Почта', '#/inbox')}${t('pic', '', 'Резонанс', '#/chat', pic('chat'))}${t('r', ico('b'), 'Напоминания', '#/agenda')}${t('s', ico('p'), 'Голос', '#/voice')}${t('h2 w2 pic', '', 'Общение', '#/chat', pic('spire'))}${t('w2 p', ico('c'), 'Календарь', '#/app-calendar')}</div>
    <div class="r5-grp">${t('w2 s', area(31, '#f3c77a'), 'Ритм связи · Нет данных', '#/journal')}${t('o', ico('n'), 'Заметки', '#/notes')}${t('g', ico('k'), 'Доска', '#/board')}${t('w2 h2 pic', '', 'Страны и языки', '#/world', pic('bridge'))}${t('r', ico('s'), 'Настройки', '#/settings')}${t('p', ico('m'), 'Дайджест', '#/digest')}</div>
    <div class="r5-grp">${t('pic', '', 'Память', '#/memory', pic('memory'))}${t('r', ico('n'), 'Вики', '#/wiki')}${t('w2 g', bars(33, 16, '#d9d2c4'), 'Активность · Нет данных', '#/journal')}${t('o', ico('c'), 'Повестка', '#/agenda')}${t('s', ico('b'), 'События', '#/events')}${t('w2 h2 pic', '', 'Проекты', '#/projects', pic('projects'))}${t('g', ico('u'), 'Роли', '#/nexus')}${t('p', ico('k'), 'OKR', '#/okr')}</div></div>`);
  wall.addEventListener('click', (e) => { if (e.target.closest('[data-r5-add]')) { const i = page.querySelector('form input, .nx-form input'); i?.scrollIntoView({ block: 'center' }); i?.focus(); } });
  const after = page.querySelector('#tzCr') || page.querySelector('.page-h');
  after ? after.after(wall) : page.prepend(wall);
  page.prepend(userChip(), fish());
  page.classList.add('r5-crm');
}

/* ---------- ref21: вики как графический редактор ---------- */
function paint(cv) {
  const x = cv.getContext('2d'), W = 900, Ht = 520, K = Math.min(4, Math.max(2, (devicePixelRatio || 1) * 2)), r = rnd(77);
  cv.width = W * K; cv.height = Ht * K; x.setTransform(K, 0, 0, K, 0, 0); /* без мыла: холст растягивается по блоку */
  const g = x.createLinearGradient(0, 0, 0, Ht); g.addColorStop(0, '#6e6a66'); g.addColorStop(.55, '#d6a878'); g.addColorStop(1, '#2a1a12'); x.fillStyle = g; x.fillRect(0, 0, W, Ht);
  const sg = x.createRadialGradient(330, 250, 4, 330, 250, 190); sg.addColorStop(0, '#fff0cfee'); sg.addColorStop(1, '#fff0cf00'); x.fillStyle = sg; x.fillRect(0, 0, W, Ht);
  const ridge = (base, amp, col, step) => { x.fillStyle = col; x.beginPath(); x.moveTo(0, Ht); let y = base; for (let i = 0; i <= W; i += step) { y = base + (r() - .5) * amp; x.lineTo(i, y); x.lineTo(i + step * .6, y + r() * 14); } x.lineTo(W, Ht); x.fill(); };
  ridge(300, 70, '#9c755c', 40); ridge(350, 90, '#6f4d3d', 34);
  x.fillStyle = '#4a332a'; for (let i = 0; i < 15; i++) { const px = 590 + i * 13 + r() * 8, h = 90 + r() * 170; x.fillRect(px, 360 - h, 9 + r() * 14, h); x.beginPath(); x.moveTo(px, 360 - h); x.lineTo(px + 6, 340 - h); x.lineTo(px + 12, 360 - h); x.fill(); }
  const cliff = (pts, col) => { x.fillStyle = col; x.beginPath(); pts.forEach(([a, b], i) => (i ? x.lineTo(a, b) : x.moveTo(a, b))); x.fill(); };
  cliff([[0, 90], [60, 110], [110, 250], [180, 300], [210, 420], [330, 520], [0, 520]], '#241812');
  cliff([[900, 60], [820, 130], [790, 300], [700, 350], [640, 440], [520, 520], [900, 520]], '#2e1f18');
  for (let i = 0; i < 2600; i++) { x.fillStyle = r() > .5 ? '#ffffff0b' : '#00000016'; x.fillRect(r() * W, 280 + r() * 240, 2 + r() * 8, 1 + r() * 2); }
  x.fillStyle = '#ffd9a0'; x.fillRect(372, 338, 26, 6); x.fillRect(402, 334, 10, 4);
}
function wiki(page) {
  const box = page.querySelector('.nx-wiki'); if (!box || page.querySelector('.r5-ps')) return;
  const tools = ['M5 4l14 8-6 2-3 6z', 'M4 6h16v12H4z', 'M12 4c5 2 9 7 6 11s-9 3-9-1-3-4 3-10z', 'M4 20l10-10 4 4L8 20zM14 10l4-4 3 3-3 5', 'M4 19c3 0 3-5 6-5s2 3 0 5-4 1-6 0zM10 13L19 4', 'M5 19h14M8 15l8-11 4 3-8 11H8z', 'M6 5h12M12 5v15', 'M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l5 5', 'M7 12V5h2v6V3h2v8V4h2v8V6h2v10c0 5-8 6-10 1l-3-5z', 'M4 4h10v10H4zM10 10h10v10H10z'];
  const sw = ['#000', '#fff', '#a5342a', '#c4533f', '#e8a254', '#f3c77a', '#f3d9b8', '#c9a57a', '#8a6a42', '#8a5a22', '#6f4d3d', '#4a332a', '#2a1a12', '#d9d2c4', '#9a948a', '#6e6a66', '#4b4844', '#2b2927'];
  const ps = H(`<div class="r5-ps"><div class="r5-menu" aria-hidden="true">${['Файл', 'Правка', 'Страница', 'Слой', 'Текст', 'Связи', 'Фильтр', 'Вид', 'Окно'].map((m) => `<span>${m}</span>`).join('')}</div>
    <div class="r5-opts" aria-hidden="true"><i></i><b></b><i></i><b></b><i></i><b></b><i></i></div>
    <div class="r5-tools" aria-hidden="true">${tools.concat(tools.slice(0, 6)).map((d, i) => `<svg viewBox="0 0 24 24"${i === 4 ? ' class="on"' : ''}><path d="${d}"/></svg>`).join('')}<u></u></div>
    <div class="r5-canvas"><canvas></canvas>
      <div class="r5-float r5-f1" aria-hidden="true"><h4>Кисть</h4><div class="r5-brushes">${Array.from({ length: 24 }, (_, i) => `<i style="--s:${6 + (i * 7) % 15}px;--o:${i % 3 ? .5 : 1}"></i>`).join('')}</div><p></p><p></p><p></p><svg viewBox="0 0 160 40"><path class="r5-dash" d="M8 28C40 0 60 40 90 22s40-6 62-8" fill="none" stroke="#f6ecde" stroke-width="7" stroke-linecap="round"/></svg></div>
      <div class="r5-float r5-f2" aria-hidden="true"><h4>Параметры кисти</h4><div class="r5-brushes">${Array.from({ length: 18 }, (_, i) => `<i style="--s:${5 + (i * 5) % 16}px;--o:1"></i>`).join('')}</div><p></p><p></p></div>
    </div>
    <div class="r5-dock"><div class="r5-pan"><h4>Образцы</h4><div class="r5-sw">${Array.from({ length: 90 }, (_, i) => `<i style="background:${sw[(i * 7 + (i / 18 | 0) * 3) % sw.length]}"></i>`).join('')}</div></div>
      <div class="r5-pan r5-side"><h4>Страницы</h4></div>
      <div class="r5-pan"><h4>Слои</h4>${['Связи', 'Заголовок', 'Текст', 'Цитаты', 'Картинки', 'Фон'].map((l, i) => `<p class="r5-layer${i === 2 ? ' on' : ''}"><i></i><s style="--h:${i * 9}deg"></s>${l}</p>`).join('')}</div></div></div>`);
  box.before(ps);
  const aside = box.querySelector('aside'), main = box.querySelector('#wp');
  if (aside) ps.querySelector('.r5-side').append(aside); if (main) ps.querySelector('.r5-canvas').append(main);
  paint(ps.querySelector('canvas')); page.classList.add('r5-wikip');
}

/* ---------- ref20: инфокарта для обучающих карточек ---------- */
function cards(page) {
  if (page.querySelector('.r5-kit')) return;
  const num = (re) => (page.textContent.match(re) || [])[1];
  const total = num(/Всего:\s*(\d+)/), due = num(/к повтору:\s*(\d+)/);
  const m = (v, l) => `<div class="r5-m">${ico('n')}<b>${v ?? '—'}</b><small>${l}</small></div>`;
  const kit = H(`<div class="r5-kit">
    <section class="r5-c r5-title"><h2>ПАМЯТЬ <em>КИТ</em></h2><p>Повторение по алгоритму FSRS-6 в этом браузере.</p>${lines(41, 3)}</section>
    ${card('r5-glance', 'Сводка', `<div class="r5-ms">${m(total, 'всего')}${m(due, 'к повтору')}${m(null, 'точность')}${m(null, 'серия дней')}</div>`, false)}
    ${card('r5-about', 'Колода', `<div class="r5-face">${sun()}</div>${lines(42, 6)}`)}
    ${card('r5-aud', 'Обзор колоды', `<div class="r5-2">${lines(43, 6)}<div class="r5-rings">${ring(72, '#e8a254')}</div></div>${bars(44, 6, '#e8a254')}`)}
    ${card('r5-eng', 'Повторы по дням', `<div class="r5-2">${area(45)}<div class="r5-ms">${m(null, 'удержание')}${m(null, 'интервал')}</div></div>`)}
    ${card('', 'Инструменты', lines(46, 5))}${card('', 'Темы', lines(47, 5))}
    ${card('', 'География тем', globe(48))}</div>`);
  const head = page.querySelector('.page-h'); head ? head.after(kit) : page.prepend(kit);
  page.classList.add('r5-cardsp');
}

/* ---------- ref31: круговой HUD (нексус, пространства) ---------- */
const side = (s, names) => names.map((nm, i) => card('r5-hp', nm, i % 3 === 0 ? globe(s + i) : i % 3 === 1 ? area(s + i, '#e8a254') + lines(s + i, 3) : bars(s + i, 36, '#c9a57a') + lines(s + i, 2))).join('');
const hudWall = (s) => H(`<div class="r5-hudw"><div>${side(s, ['Контур', 'Маршруты', 'Узлы'])}</div><div class="r5-core">${hudCircle(520)}<div class="r5-under">${[0, 1, 2, 3, 4].map((i) => ring(30 + i * 13, i % 2 ? '#c4533f' : '#e8a254')).join('')}</div>${bars(s + 20, 70, '#8a6a42')}</div><div>${side(s + 7, ['Спектр', 'Сигнал', 'Журнал связи'])}</div></div>`);
function nexus(page) {
  if (page.querySelector('.r5-hudw')) return;
  const wall = hudWall(51), head = page.querySelector('.page-h'); head ? head.after(wall) : page.prepend(wall);
}
function spaces(root) {
  if (root.querySelector('.r5-hudw')) return;
  const wall = hudWall(61); wall.insertAdjacentHTML('afterbegin', '<div class="r5-hudh"><b>Пространства</b><span>Нет данных</span><a href="#/atlas">← Атлас</a></div>');
  root.prepend(wall); root.classList.add('r5-only');
}

/* ---------- ref16: пульт умного дома ---------- */
function smart(root) {
  if (root.querySelector('.r5-home')) return;
  /* устройств нет: ячейки и ручки — только оформление, не нажимаются */
  const keys = (k) => `<div class="r5-keys" aria-hidden="true">${Array.from({ length: k }, (_, i) => `<span><i></i>${String(i + 1).padStart(2, '0')}</span>`).join('')}</div>`;
  const dial = (s) => `<div class="r5-dialbox">${hudCircle(200)}<input type="range" disabled aria-label="Модуль ${s}: нет устройства" value="${20 + s * 17}"></div>`;
  const sliders = (k) => `<div class="r5-sl">${Array.from({ length: k }, (_, i) => `<label><span>${['Свет', 'Тепло', 'Звук', 'Шторы', 'Вода', 'Воздух'][i % 6]}</span><input type="range" disabled value="${(i * 29 + 25) % 100}"><i class="r5-dot"></i></label>`).join('')}</div>`;
  const knobs = () => `<div class="r5-rings">${ring(70, '#e8667a')}${ring(45)}${ring(85, '#c4533f')}${ring(60, '#d9d2c4')}</div>`;
  const m = (cls, t, b) => card('r5-mod ' + cls, t, b);
  root.prepend(H(`<div class="r5-home"><div class="r5-hudh"><b>Умный дом</b><span>Нет данных · устройства не подключены</span><a href="#/atlas">← Атлас</a></div>
    ${m('', 'Камеры', keys(11))}${m('r5-big', 'Контур 01', dial(1))}${m('', 'Комнаты', keys(11))}${m('', 'Сцены', lines(71, 7))}
    ${m('', 'Основные', sliders(6))}${m('r5-w2', 'Расписание', area(72, '#c4533f') + bars(73, 60, '#8a6a42'))}${m('', 'Группы', knobs() + sliders(2))}
    ${m('', 'Контур 02', dial(2))}${m('r5-w2', 'Цепи', `<div class="r5-2">${keys(8)}${sliders(4)}</div>`)}${m('', 'Контур 03', dial(3))}</div>`));
  root.classList.add('r5-only');
}

/* ---------- ref29: над плацем — скала-изваяние, помост и фигуры на переднем плане ---------- */
function atlas(page) {
  const a = page.querySelector('.at-arena'); if (!a || a.firstElementChild) return;
  const r = rnd(29);
  const man = (x, y, h, c) => `<path d="M${x} ${y - h}a${h * .1} ${h * .1} 0 1 1 .1 0M${x - h * .17} ${y}L${x - h * .1} ${y - h * .72}Q${x} ${y - h * .9} ${x + h * .1} ${y - h * .72}L${x + h * .17} ${y}Z" fill="${c}"/>`;
  let crowd = ''; for (let i = -6; i <= 6; i++) if (i) crowd += man(520 + i * 17 + r() * 5, 488 + r() * 6, 30 + r() * 8, '#060606');
  a.innerHTML = `<svg viewBox="0 140 1040 380" preserveAspectRatio="xMidYMax slice" aria-hidden="true" style="display:block;position:absolute;inset:0;width:100%;height:100%">
    <path d="M506 262L450 520H590L534 262Z" fill="#cfcfcf" opacity=".16"/>
    <g transform="translate(520 520) scale(.72) translate(-520 -520)"><path d="M356 520L388 476H652L684 520Z" fill="#b9b9b9"/><path d="M388 476h264l-6-9H394Z" fill="#e4e4e4"/><path d="M356 520h328v-6H360Z" fill="#777"/>${crowd}${man(520, 478, 58, '#050505')}<path d="M549 478l4-46 10-8 9 10 6 44Z" fill="#fafafa"/><circle cx="563" cy="419" r="6" fill="#fafafa"/></g>
    <g class="r5-haze"><ellipse cx="260" cy="250" rx="260" ry="26" fill="#fff" opacity=".05"/><ellipse cx="820" cy="270" rx="280" ry="30" fill="#fff" opacity=".04"/></g></svg>`;
  a.style.position = 'relative';
}

/* ---------- ref09/ref10/ref07: настройки, сервисы, главная ---------- */
const clock = () => new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
const userChip = () => H('<a class="r5-user" href="#/me"><span>Создатель</span><i class="r5-sun"></i></a>');
const fish = () => H(`<div class="r5-orn" aria-hidden="true">${hudCircle(260)}</div>`);
function settings(page) {
  const nav = page.querySelector('#tzSet'); if (!nav || page.querySelector('.r5-set')) return;
  const tl = (cls, inner, label, href, extra = '') => `<a class="r5-t ${cls}" href="${href}" ${extra}>${inner}<small>${label}</small></a>`;
  const d = new Date();
  const extra = H(`<div class="r5-set">
    <div class="r5-grp">${tl('w2 s', `<b class="r5-big">${d.getDate()}</b><em>${d.toLocaleDateString('ru-RU', { weekday: 'long', month: 'long' })}</em>`, 'Повестка', '#/agenda')}${tl('w2 g', area(81, '#f3c77a'), 'Нагрузка · Нет данных', '#/status')}${tl('w2 h2 pic', `<b class="r5-big" data-r5-clock>${clock()}</b>`, 'Сцена дня', '#/scene', pic('throne'))}${tl('o', ico('u'), 'Профиль', '#/me')}${tl('r', ico('b'), 'События', '#/events')}</div>
    <div class="r5-grp">${tl('w2 pic', '', 'Память', '#/memory', pic('memory'))}${tl('g', ico('s'), 'Система', '#/system')}${tl('s', ico('m'), 'Почта', '#/inbox')}${tl('w2 pic', '', 'Голос', '#/voice', pic('voice'))}${tl('w2 pic', '', 'Студии', '#/studios', pic('studios'))}${tl('p', ico('k'), 'Виджеты', '#/widgets')}${tl('o', ico('n'), 'Журнал', '#/journal')}</div></div>`);
  nav.closest('.tz-set').append(extra); page.classList.add('r5-setp');
  page.prepend(userChip(), fish());
}
function services(page) {
  if (page.querySelector('.r5-shelf') || !page.textContent.includes('Выбор для вас')) return;
  const tl = (p, l, href) => `<a class="r5-ap" href="${href}"><i ${pic(p)}></i><span>${l}</span></a>`;
  page.append(H(`<div class="r5-shelf"><div class="r5-ban" ${pic('video')}><h2>Кино, музыка и творчество</h2><p>Локальные студии NOX — работают в этом браузере.</p></div>
    <div class="r5-row">${[['video', 'Видео', '#/video'], ['music', 'Музыка', '#/music'], ['writer', 'Писатель', '#/writer'], ['photo', 'Фото', '#/photo'], ['code', 'Код', '#/code'], ['translate', 'Перевод', '#/translate'], ['voice', 'Голос', '#/voice'], ['research', 'Поиск', '#/research']].map((a) => tl(...a)).join('')}</div></div>`));
  const h = [...page.querySelectorAll('h2,h3')].find((e) => e.textContent.trim() === 'Выбор для вас');
  const grid = h && (h.nextElementSibling || h.parentElement.nextElementSibling);
  if (grid && grid.children.length >= 3 && grid.children.length < 8) {
    [['writer', 'Писатель', '#/writer'], ['consilium', 'Консилиум', '#/consilium'], ['code', 'Код-студия', '#/code']].slice(0, 8 - grid.children.length).forEach((a) => grid.append(H(`<a class="r5-ap r5-in" href="${a[2]}"><i ${pic(a[0])}></i><span>${a[1]}</span></a>`)));
    grid.classList.add('r5-pick');
  }
  page.classList.add('r5-srv');
}
function home() {
  const tiles = view().querySelector('.home .hm-tiles'); if (!tiles || tiles.querySelector('.r5-g4')) return;
  const t = (cls, inner, label, href, extra = '') => `<a class="r5-t ${cls}" href="${href}" ${extra}>${inner}<small>${label}</small></a>`;
  tiles.append(H(`<div class="hm-group r5-g4"><h2>Система</h2><div class="r5-grp">${t('w2 s', `<b class="r5-big" data-r5-clock>${clock()}</b><em>${new Date().toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' })}</em>`, 'Повестка', '#/agenda')}${t('o', ico('s'), 'Настройки', '#/settings')}${t('r', ico('b'), 'События', '#/events')}${t('w2 g', area(91, '#f3c77a'), 'Нагрузка · Нет данных', '#/status')}${t('w2 pic', '', 'Студии', '#/studios', pic('studios'))}${t('p', ico('m'), 'Почта', '#/inbox')}${t('g', ico('u'), 'Профиль', '#/me')}</div></div>`));
}
setInterval(() => { const c = clock(); document.querySelectorAll('[data-r5-clock]').forEach((e) => { if (e.textContent !== c) e.textContent = c; }); }, 10000);

/* ---------- телефон (ref25): герой-карточка с чёрным солнцем и волной на каждой странице ---------- */
function mHero(page, seed) {
  if (page.querySelector(':scope > .r5-mh')) return;
  const h1 = page.querySelector('.page-h h1, h1, .page-title'); const title = h1?.textContent.trim(); if (!title) return;
  page.prepend(H(`<div class="r5-mh"><section class="r5-c r5-mhero">${sun()}<h2></h2>${area(seed)}</section>
    <div class="r5-2"><section class="r5-c"><h3>Ритм${ND}</h3>${bars(seed + 1, 14)}</section><section class="r5-c"><h3>Охват${ND}</h3><div class="r5-rings">${ring(64)}${ring(38, '#c4533f')}</div></section></div></div>`));
  page.querySelector('.r5-mhero h2').textContent = title; page.classList.add('r5-mob');
}
function mChat() {
  const col = view().querySelector('nox-chat .col-chat') || view().querySelector('.col-chat'); if (!col || col.querySelector('.r5-chud')) return;
  col.append(H(`<div class="r5-chud" aria-hidden="true">${hudCircle(280)}</div>`));
}

/* ---------- запуск ---------- */
const DESK = { home, crm: (p) => crm(p), finance: (p) => broker(p, 'Финзаметки', 3), okr: (p) => broker(p, 'Цели', 13), decide: (p) => broker(p, 'Решения', 23), cards, wiki, nexus, settings, services, atlas };
/* пока роутер не сменил содержимое, на экране ещё прошлая страница — её не трогаем */
let ready = null; const cur = () => location.hash.replace(/^#\/?/, '').split('?')[0];
document.addEventListener('nox:route-ready', () => { ready = cur(); });
addEventListener('hashchange', () => { ready = null; });
setTimeout(() => { ready ??= cur(); }, 2500);
function apply() {
  const v = view(); if (!v || ready !== cur()) return;
  const path = location.hash.replace(/^#\/?/, '').split('?')[0] || 'home', id = path.split('/')[0];
  document.body.dataset.r5 = path.replace('/', '-');
  const page = v.querySelector('.page');
  try {
    if (path === 'atlas/spaces' || path === 'p/spaces') return void (v.firstElementChild?.children.length && spaces(v.firstElementChild));
    if (path === 'atlas/smart-home' || path === 'p/smart-home') return void (v.firstElementChild?.children.length && smart(v.firstElementChild));
    if (phone.matches) {
      if (id === 'atlas' && page) return atlas(page);
      if (id === 'chat') return mChat();
      if (['crm', 'finance', 'okr', 'decide', 'cards', 'nexus', 'wiki', 'settings'].includes(id) && page) mHero(page, id.length * 7 + 1);
      return;
    }
    if (id === 'home') return home();
    if (DESK[id] && page) DESK[id](page);
  } catch (e) { console.warn('r90_5', e); }
}
let t = 0; const soon = () => { clearTimeout(t); t = setTimeout(apply, 120); };
document.addEventListener('nox:route-ready', soon); addEventListener('hashchange', soon); phone.addEventListener('change', () => location.reload());
setInterval(apply, 900); soon();
