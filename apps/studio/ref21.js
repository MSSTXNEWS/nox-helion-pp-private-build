/* NOX · ref21/24 для шаблона студий: меню, образцы, библиотека картин, слои подложки, плавающий навигатор.
   Картина на холсте — наша демонстрационная графика, не данные пользователя; инструменты студии не меняются. */
var PICS = ['spire', 'studio', 'bastion_dusk', 'ziggurat_dusk', 'voice', 'wall_dusk', 'throne_dusk', 'forge', 'video', 'writer', 'music', 'spire_giedi', 'city_giedi', 'rings'];
var NAMES = { spire: 'Шпиль', studio: 'Зал мастерской', bastion_dusk: 'Бастион на закате', ziggurat_dusk: 'Зиккурат', voice: 'Кольцо-врата', wall_dusk: 'Великая стена', throne_dusk: 'Тронный зал', forge: 'Кузница', video: 'Аллея обелисков', writer: 'Дюны писца', music: 'Зал эха', spire_giedi: 'Шпиль Гиеди', city_giedi: 'Город Гиеди', rings: 'Кольца' };
var SW = ['#f4e2bd', '#e8b465', '#d98b3a', '#b9622a', '#8e3d1c', '#5c2414', '#c8553d', '#8c1f17', '#d9c3a0', '#b09a7c', '#8a7862', '#63574a', '#453d35', '#2b2622', '#191614', '#0b0a09', '#ffd9a0', '#f0a860', '#c97b45', '#a35a34', '#7a4a36', '#5e4a3e', '#c9b06a', '#8f7a3e'];
var url = function (n, t) { return new URL('../../vendor/pics/' + (t ? 't/' : '') + n + '.webp', import.meta.url).href; };
var hash = function (s) { return Array.from(s).reduce(function (a, c) { return (a * 31 + c.charCodeAt(0)) >>> 0; }, 7); };
function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }

function dress(shell) {
  shell.dataset.r21 = '1';
  var id = decodeURIComponent(location.hash.slice(1)) || 'STD';
  var pic = PICS[hash(id) % PICS.length];
  var $ = function (s) { return shell.querySelector(s); };
  var stu = $('.stu'), hero = $('.nx-hero'), dock = $('.dock');
  var setPic = function (n) { pic = n; stu.style.setProperty('--art', 'url("' + url(n) + '")'); var th = $('.r21-nav i'); if (th) th.style.backgroundImage = 'url("' + url(n, 1) + '")'; var cap = $('.r21-tab'); if (cap) cap.textContent = 'Подложка «' + NAMES[n] + '» · наша графика'; };

  var menu = el('nav', 'r21-menu');
  menu.setAttribute('aria-label', 'Меню студии');
  [['Экспорт', /Экспорт|Скачать|Сохранить|Отдельно/], ['Импорт', /Импорт/], ['Отменить', /Шаг назад|Отменить|Заново/], ['Вид', /Во весь экран/], ['Сетка', /Направля/], ['Подложка', /Подложка/], ['Окна', /Панели/]].forEach(function (m) {
    var b = el('button', '', m[0]); b.type = 'button';
    b.onclick = function () { var t = Array.prototype.find.call(shell.querySelectorAll('.s-rail button'), function (x) { return m[1].test(x.title.replace(/\u00ad/g, '')); }); if (t) t.click(); };
    menu.append(b);
  });
  hero.append(menu);

  var pan = function (title, body, cls) { var d = el('details', 'pan ' + cls, '<summary>' + title + '</summary>' + body); d.open = true; return d; };
  var sw = pan('Образцы', '<div class="r21-sw">' + SW.map(function (c) { return '<button type="button" data-c="' + c + '" style="background:' + c + '!important" aria-label="Цвет ' + c + '"></button>'; }).join('') + '</div>', 'r21-p1');
  var lib = pan('Библиотека картин', '<div class="r21-lib">' + PICS.slice(0, 8).map(function (n) { return '<button type="button" data-l="' + n + '" style="background-image:url(' + url(n, 1) + ')!important" aria-label="Картина ' + NAMES[n] + '" title="' + NAMES[n] + '"></button>'; }).join('') + '</div>', 'r21-p2');
  var lay = pan('Слои подложки', '<ul class="r21-layers">' + [['work', 'Ваш лист'], ['haze', 'Дымка'], ['art', 'Картина (демо)']].map(function (l) { return '<li><button type="button" data-v="' + l[0] + '" aria-pressed="true" aria-label="Видимость: ' + l[1] + '"></button><i class="' + l[0] + '"></i><span>' + l[1] + '</span></li>'; }).join('') + '</ul>', 'r21-p3');
  dock.prepend(sw, lib, lay);
  dock.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    if (b.dataset.c) {
      shell.style.setProperty('--acc', b.dataset.c);
      shell.querySelectorAll('.s-param input[type=color], .work input[type=color]').forEach(function (i) { i.value = b.dataset.c; i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); });
    }
    if (b.dataset.l) setPic(b.dataset.l);
    if (b.dataset.v) { var on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); shell.classList.toggle('no-' + b.dataset.v, !on); }
  });

  var tab = el('div', 'r21-tab'); stu.append(tab);
  var nav = el('div', 'r21-nav', '<header>Навигатор<button type="button" aria-label="Свернуть">–</button></header><i></i><label>Затемнение<input type="range" min="0" max="85" value="12"></label><label>Масштаб<input type="range" min="100" max="220" value="100"></label>');
  var rg = nav.querySelectorAll('input');
  rg[0].oninput = function () { stu.style.setProperty('--dim', rg[0].value / 100); };
  rg[1].oninput = function () { stu.style.setProperty('--zoom', rg[1].value / 100); };
  var min = false; try { min = localStorage.getItem('nox.r21.nav') === '1'; } catch (e) { /* открыт */ }
  nav.classList.toggle('min', min);
  nav.querySelector('button').onclick = function () { min = nav.classList.toggle('min'); try { localStorage.setItem('nox.r21.nav', min ? 1 : 0); } catch (e) { /* без памяти */ } };
  dock.prepend(nav);
  setPic(pic);
}
/* Панель «Приборы» (ref03–06, 13–18, 20, 30, 31): кольцо и график только из настоящего состояния раздела, иначе «Нет данных». */
var read = function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
function count(v) { var x; try { x = JSON.parse(v); } catch (e) { return null; } return Array.isArray(x) ? x.flat().length : x && typeof x === 'object' ? Object.values(x).flat().length : typeof x === 'string' ? (x.replace(/<[^>]+>/g, ' ').match(/\S+/g) || []).length : null; }
/* доля заполненного: таблица — непустые ячейки, документ — разделы с текстом, доска — карточки в последней колонке */
function share(state, cols) {
  if (typeof state === 'string') { var parts = state.split(/<h2>/).slice(1); return parts.length ? [parts.filter(function (p) { return p.replace(/^[^<]*<\/h2>/, '').replace(/<[^>]+>/g, '').trim(); }).length, parts.length, 'разделов с текстом'] : null; }
  if (!Array.isArray(state) || !state.length) return null;
  if (state.every(Array.isArray)) { var all = state.flat().length; return all ? [state[state.length - 1].length, all, 'в последней колонке'] : null; }
  var keys = Object.keys(Object.assign.apply(null, [{}].concat(state))).filter(function (k) { return /^f\d+$/.test(k); });
  if (!keys.length) return null;
  var full = 0; state.forEach(function (r) { keys.forEach(function (k) { if (r[k] !== '' && r[k] != null) full++; }); });
  return [full, state.length * Math.max(cols, keys.length), 'ячеек заполнено'];
}
function gauges(shell, id) {
  var d = el('details', 'pan r21-p4', '<summary>Приборы</summary><div class="r21-g"></div>'); d.open = true;
  shell.querySelector('.dock').prepend(d);
  var box = d.lastElementChild;
  var draw = function () {
    if (!shell.isConnected) { removeEventListener('nx:state', later); return; }
    var sh = share(read('nx.std.' + id), shell.querySelectorAll('.tabulator-col[tabulator-field^="f"]').length), hist = read('nx.hist.' + id) || [];
    var pts = hist.map(function (h) { return count(h.v) || 0; }), max = Math.max.apply(null, pts.concat(1));
    var p = sh ? sh[0] / sh[1] : 0, L = 2 * Math.PI * 24;
    var ring = '<figure><svg viewBox="0 0 60 60" role="img" aria-label="' + (sh ? sh[2] + ': ' + Math.round(p * 100) + '%' : 'Нет данных') + '"><circle cx="30" cy="30" r="24" class="t"/><circle cx="30" cy="30" r="24" class="v" stroke-dasharray="' + (p * L).toFixed(1) + ' ' + L.toFixed(1) + '"/><circle cx="30" cy="30" r="29" class="o"/><text x="30" y="34">' + (sh ? Math.round(p * 100) + '%' : '—') + '</text></svg><figcaption>' + (sh ? sh[2] : 'Нет данных') + '</figcaption></figure>';
    var chart = pts.length > 1 && pts.some(Boolean)
      ? '<figure class="w"><svg viewBox="0 0 120 48" preserveAspectRatio="none" role="img" aria-label="Элементов по шагам истории">' + pts.map(function (v, i) { var w = 120 / pts.length, h = Math.max(1.5, v / max * 46); return '<rect x="' + (i * w + .5).toFixed(1) + '" y="' + (48 - h).toFixed(1) + '" width="' + Math.min(14, w - 1).toFixed(1) + '" height="' + h.toFixed(1) + '" style="animation-delay:' + i * 40 + 'ms"/>'; }).join('') + '</svg><figcaption>элементов по шагам · сейчас ' + pts[pts.length - 1] + '</figcaption></figure>'
      : '<figure class="w"><p class="muted">Нет данных</p><figcaption>график появится после первых правок</figcaption></figure>';
    box.innerHTML = ring + chart;
    d.classList.toggle('in-empty', !sh && !pts.some(Boolean));
  };
  var t, later = function () { clearTimeout(t); t = setTimeout(draw, 250); };
  addEventListener('nx:state', later); draw();
}
var app = document.getElementById('app');
function check() { var s = app.querySelector('.shell:not([data-r21])'); if (s) dress(s); }
new MutationObserver(check).observe(app, { childList: true });
check();

/* Личный референс раздела (data/refmap.json) → семейство раскладки, стили в refs.css. Синий/неон референсов переведён в графит-янтарь. */
var FAM = { '02': 'tiles', '22': 'feed', '05': 'hud', '15': 'hud', '16': 'hud', '17': 'hud', '18': 'hud', '31': 'ring', '01': 'ring', '04': 'ring',
  '06': 'wall', '30': 'wall', '03': 'wall', '11': 'shelf', '07': 'shelf', '08': 'shelf', '09': 'shelf', '10': 'shelf', '19': 'game',
  '13': 'dash', '20': 'dash', '14': 'dash', '12': 'dash', '23': 'nodes', '26': 'dune', '27': 'dune', '28': 'dune', '29': 'arena', '21': 'ps', '24': 'ps' };
var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('refs.css', import.meta.url).href; document.head.append(css);
var REF = fetch(new URL('../../data/refmap.json', import.meta.url)).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; });
function family() {
  var s = app.querySelector('.shell:not([data-fam])'); if (!s) return;
  s.dataset.fam = '';
  var id = decodeURIComponent(location.hash.slice(1));
  REF.then(function (m) {
    var n = ((m[id] && m[id].ref) || '').slice(3, 5); if (!FAM[n] || !s.isConnected) return;
    s.dataset.ref = n; s.dataset.fam = FAM[n];
    /* встроенные инструменты ведут данные у себя — приборам там нечего показывать */
    var w = s.querySelector('.work'), dials = function () { var box = w.firstElementChild; if (!box || !box.dataset.engine) return false; if (!/^(app|code)$/.test(box.dataset.engine)) gauges(s, id); return true; };
    if (/^(dash|hud|wall|ring)$/.test(FAM[n]) && !dials()) { var mo = new MutationObserver(function () { if (dials()) mo.disconnect(); }); mo.observe(w, { childList: true, subtree: true }); }
    /* «вернуться к начатому» (ref11): соседние студии крупными плитками открыты сразу */
    if (FAM[n] === 'shelf') {
      var t = s.querySelector('.s-tabs [data-tab="nb"]'); if (t) t.click();
      s.querySelectorAll('.strip a').forEach(function (a, i) { a.style.backgroundImage = 'linear-gradient(transparent 35%,rgba(14,9,6,.92)),url("' + url(PICS[(hash(a.getAttribute('href')) + i) % PICS.length], 1) + '")'; });
    }
  });
}
new MutationObserver(family).observe(app, { childList: true });
family();
