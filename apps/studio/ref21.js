/* NOX · ref21/24 для шаблона студий: меню, образцы, библиотека картин, слои подложки, плавающий навигатор.
   Картина на холсте — наша демонстрационная графика, не данные пользователя; инструменты студии не меняются. */
var PICS = ['spire', 'studio', 'bastion_dusk', 'ziggurat_dusk', 'voice', 'wall_dusk', 'throne_dusk', 'forge', 'video', 'writer', 'music', 'spire_giedi', 'city_giedi', 'rings'];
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
  var setPic = function (n) { pic = n; stu.style.setProperty('--art', 'url("' + url(n) + '")'); var th = $('.r21-nav i'); if (th) th.style.backgroundImage = 'url("' + url(n, 1) + '")'; var cap = $('.r21-tab'); if (cap) cap.textContent = 'демо-холст NOX · ' + n + '.nox — наша графика'; };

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
  var lib = pan('Библиотека картин', '<div class="r21-lib">' + PICS.slice(0, 8).map(function (n) { return '<button type="button" data-l="' + n + '" style="background-image:url(' + url(n, 1) + ')!important" aria-label="Картина ' + n + '" title="' + n + '"></button>'; }).join('') + '</div>', 'r21-p2');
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
  stu.append(nav);
  setPic(pic);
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
    /* «вернуться к начатому» (ref11): соседние студии крупными плитками открыты сразу */
    if (FAM[n] === 'shelf') {
      var t = s.querySelector('.s-tabs [data-tab="nb"]'); if (t) t.click();
      s.querySelectorAll('.strip a').forEach(function (a, i) { a.style.backgroundImage = 'linear-gradient(transparent 35%,rgba(14,9,6,.92)),url("' + url(PICS[(hash(a.getAttribute('href')) + i) % PICS.length], 1) + '")'; });
    }
  });
}
new MutationObserver(family).observe(app, { childList: true });
family();
