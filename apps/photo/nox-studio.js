/* NOX · раскладка ref21 поверх miniPaint: демо-картина (наша графика) настоящими слоями, образцы, библиотека, панель кисти. */
(function () {
  var SW = ['#f4e2bd', '#e8b465', '#d98b3a', '#b9622a', '#8e3d1c', '#5c2414', '#c8553d', '#8c1f17', '#d9c3a0', '#b09a7c', '#8a7862', '#63574a', '#453d35', '#2b2622', '#191614', '#0b0a09', '#ffd9a0', '#f0a860', '#c97b45', '#a35a34', '#7a4a36', '#5e4a3e', '#c9b06a', '#8f7a3e', '#e9d8c0', '#cdb293', '#a98d72', '#d0773f', '#9c4a22', '#6b3318', '#f7c77a', '#b88a4a'];
  var LIB = ['spire', 'ziggurat_dusk', 'bastion_dusk', 'voice', 'studio', 'wall_dusk', 'throne_dusk', 'forge'];
  var P = '../../vendor/pics/';
  var W = 1920, H = 1200; /* родной размер картин: без пересжатия */
  function canvas() { var c = document.createElement('canvas'); c.width = W; c.height = H; return c; }
  function layer(name, c, done) {
    var im = new Image();
    im.onload = function () { window.Layers.insert({ type: 'image', name: name, data: im, x: 0, y: 0, width: W, height: H, width_original: W, height_original: H }, false); if (done) setTimeout(done, 700); };
    im.src = c.toDataURL('image/png');
  }
  function art(name, done) {
    var im = new Image();
    im.onload = function () {
      var c = canvas(), g = c.getContext('2d'), k = Math.max(W / im.width, H / im.height);
      g.filter = 'sepia(.4) saturate(1.2) brightness(1.1)';
      g.drawImage(im, (W - im.width * k) / 2, (H - im.height * k) / 2, im.width * k, im.height * k);
      var haze = canvas(), h = haze.getContext('2d'); h.scale(W / 1200, H / 800);
      [[360, 340, 420, 'rgba(255,200,130,.42)'], [900, 560, 520, 'rgba(214,150,120,.24)'], [120, 700, 460, 'rgba(30,38,44,.55)']].forEach(function (s) {
        var r = h.createRadialGradient(s[0], s[1], 0, s[0], s[1], s[2]); r.addColorStop(0, s[3]); r.addColorStop(1, s[3].replace(/[\d.]+\)$/, '0)')); h.fillStyle = r; h.fillRect(0, 0, 1200, 800);
      });
      var lt = canvas(), l = lt.getContext('2d'); l.scale(W / 1200, H / 800); l.shadowColor = '#ff9c40'; l.shadowBlur = 22; l.fillStyle = '#ffdca0';
      [[470, 420, 6], [492, 421, 6], [330, 368, 3], [344, 368, 3]].forEach(function (p) { l.beginPath(); l.arc(p[0], p[1], p[2], 0, 7); l.fill(); });
      layer('NOX демо · картина', c, function () { layer('NOX демо · дымка', haze, function () { layer('NOX демо · огни', lt, done); }); });
    };
    im.src = P + name + '.webp';
  }
  function set(input, v) { if (!input) return; input.value = v; input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true })); }
  function color(c) { set(document.getElementById('color_hex'), c); }
  function size(s) {
    var item = Array.prototype.filter.call(document.querySelectorAll('#action_attributes .item'), function (i) { return /Размер|Size/.test(i.textContent); })[0];
    if (item) set(item.querySelector('input'), s);
  }
  /* Ретина: буфер экранного холста = CSS-размер × devicePixelRatio, для miniPaint размеры остаются логическими. */
  function hidpi() {
    var cv = document.getElementById('canvas_minipaint'); if (!cv || cv.nxHd) return; cv.nxHd = 1;
    var g = cv.getContext('2d'), C = CanvasRenderingContext2D.prototype, E = HTMLCanvasElement.prototype;
    var W0 = Object.getOwnPropertyDescriptor(E, 'width'), H0 = Object.getOwnPropertyDescriptor(E, 'height');
    function d() { return Math.min(3, Math.max(1, window.devicePixelRatio || 1)); }
    var k = d(), lw = cv.width, lh = cv.height;
    function base() { C.setTransform.call(g, k, 0, 0, k, 0, 0); g.imageSmoothingQuality = 'high'; }
    function apply() { k = d(); W0.set.call(cv, Math.round(lw * k)); H0.set.call(cv, Math.round(lh * k)); cv.style.width = lw + 'px'; cv.style.height = lh + 'px'; base(); }
    Object.defineProperty(cv, 'width', { configurable: true, get: function () { return lw; }, set: function (v) { lw = +v; apply(); } });
    Object.defineProperty(cv, 'height', { configurable: true, get: function () { return lh; }, set: function (v) { lh = +v; apply(); } });
    g.setTransform = function (a, b, c, e, f, h) { if (typeof a === 'object') { h = a.f; f = a.e; e = a.d; c = a.c; b = a.b; a = a.a; } C.setTransform.call(g, a * k, b * k, c * k, e * k, f * k, h * k); };
    g.getTransform = function () { var m = C.getTransform.call(g); return new DOMMatrix([m.a / k, m.b / k, m.c / k, m.d / k, m.e / k, m.f / k]); };
    g.resetTransform = function () { base(); };
    g.reset = function () { C.reset.call(g); base(); };
    g.getImageData = function (x, y, w, h) { return C.getImageData.call(g, Math.floor(x * k), Math.floor(y * k), w, h); };
    /* кеш слоёв miniPaint рисуется в логическом размере и мылил бы картинку */
    var R = window.Layers.renderer; if (R && R.get_render_cache_plan) R.get_render_cache_plan = function () { return null; };
    apply(); window.Layers.Base_gui.prepare_canvas(); window.AppConfig.need_render = true;
    matchMedia('(resolution: ' + d() + 'dppx)').addEventListener('change', function () { apply(); window.AppConfig.need_render = true; });
  }
  /* свой файл поверх нетронутого демо открывается отдельным документом в исходном разрешении */
  function ownFile() {
    var F = window.FileOpen; if (!F || F.nxOwn) return; F.nxOwn = 1; var open = F.open_files;
    F.open_files = function (items, o) {
      var A = window.AppConfig, L = window.Layers, l = A.layers.slice();
      var demo = l.some(function (x) { return /^NOX демо/.test(x.name); }) && l.every(function (x) { return /^NOX демо/.test(x.name) || (x.name === 'Ваши штрихи' && !x.type); }) && l.some(function (x) { return !x.type; });
      if (!demo) return open.call(F, items, o);
      return l.filter(function (x) { return x.type; }).reduce(function (p, x) { return p.then(function () { return L.delete(x.id, true); }); }, Promise.resolve()).then(function () {
        var S = window.State; if (S && S.action_history) { S.action_history.length = 0; S.action_history_index = 0; } return open.call(F, items, o); });
    };
  }
  /* экспорт JPG/WEBP по умолчанию с максимальным качеством (пользователь может снизить) */
  function maxQuality() {
    new MutationObserver(function () {
      var q = document.getElementById('pop_data_quality'); if (!q || q.nxQ) return; q.nxQ = 1;
      if (window.FileSave) window.FileSave.set_dialog_quality(100);
    }).observe(document.body, { childList: true, subtree: true });
  }
  function block(cls, title, html) { var d = document.createElement('div'); d.className = cls + ' block'; d.innerHTML = '<h2 class="toggle">' + title + '</h2><div class="content">' + html + '</div>'; return d; }
  function panels() {
    var side = document.querySelector('.sidebar_right'), colors = side.querySelector('.colors');
    var sw = block('nx-sw', 'Образцы', SW.map(function (c) { return '<button type="button" style="background:' + c + '" data-c="' + c + '" aria-label="Цвет ' + c + '"></button>'; }).join(''));
    var lib = block('nx-lib', 'Библиотека картин', LIB.map(function (n) { return '<button type="button" data-l="' + n + '" style="background-image:url(' + P + 't/' + n + '.webp)" aria-label="Картина ' + n + '" title="' + n + ' — наша графика, новые слои"></button>'; }).join(''));
    side.insertBefore(sw, colors); side.insertBefore(lib, colors);
    sw.querySelectorAll('[data-c]').forEach(function (b) { b.style.setProperty('background', b.dataset.c, 'important'); });
    var pk = document.getElementById('toggle_color_picker_section_button'); if (pk && pk.getAttribute('aria-pressed') === 'true') pk.click();
    side.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; if (b.dataset.c) color(b.dataset.c); if (b.dataset.l) art(b.dataset.l); });
    var br = document.createElement('div'); br.className = 'nx-brush';
    br.innerHTML = '<header>Кисть<button type="button" aria-label="Свернуть">–</button></header><div>' + [[8, 100], [18, 100], [30, 100], [14, 0], [30, 0], [60, 0], [4, 100], [46, 50], [90, 0], [120, 0]].map(function (p) { return '<button type="button" data-s="' + p[0] + '"><i style="width:' + Math.min(24, 4 + p[0] / 4) + 'px;height:' + Math.min(24, 4 + p[0] / 4) + 'px;background:radial-gradient(#fff ' + p[1] * 0.68 + '%,transparent 72%)"></i>' + p[0] + '</button>'; }).join('') + '</div><canvas width="220" height="60"></canvas>';
    (document.querySelector('.wrapper') || document.body).appendChild(br); /* внутри обёртки, чтобы меню было выше панели */
    var g = br.querySelector('canvas').getContext('2d');
    g.lineCap = 'round'; g.lineWidth = 14; g.strokeStyle = '#f7e2c0'; g.shadowColor = '#f7e2c0'; g.shadowBlur = 8;
    g.beginPath(); g.moveTo(20, 36); g.bezierCurveTo(70, 0, 130, 62, 200, 24); g.stroke();
    br.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; if (b.dataset.s) size(+b.dataset.s); else br.classList.toggle('min'); });
  }
  var tries = 0;
  (function wait() {
    if (!window.Layers || !window.AppConfig || !document.getElementById('color_hex')) { if (tries++ < 100) setTimeout(wait, 150); return; }
    panels(); hidpi(); ownFile(); maxQuality();
    var A = window.AppConfig;
    if (A.layers.length !== 1 || A.layers[0].type) return; /* есть работа пользователя — ничего не добавляем */
    var first = A.layers[0].id;
    A.WIDTH = W; A.HEIGHT = H; if (window.Layers.Base_gui) window.Layers.Base_gui.prepare_canvas();
    art('spire', function () {
      window.Layers.insert({ name: 'Ваши штрихи' });
      setTimeout(function () {
      try { window.Layers.delete(first, true); } catch (e) { /* пустой исходный слой остаётся */ }
      var ORD = ['NOX демо · картина', 'NOX демо · дымка', 'NOX демо · огни', 'Ваши штрихи'];
      A.layers.forEach(function (l) { var i = ORD.indexOf(l.name); if (i >= 0) l.order = i + 2; });
      if (window.Layers.Base_gui && window.Layers.Base_gui.GUI_layers) window.Layers.Base_gui.GUI_layers.render_layers();
      color('#f7c77a'); A.need_render = true;
      setTimeout(function () { var fit = Array.prototype.filter.call(document.querySelectorAll('button'), function (b) { return b.textContent.trim() === 'Вписать'; })[0]; if (fit) fit.click(); var G = window.Layers.Base_gui; if (G && G.GUI_preview) G.GUI_preview.zoom_auto(); }, 300);
      }, 700);
    });
  })();
})();
