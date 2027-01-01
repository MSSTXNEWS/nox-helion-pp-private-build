/* Адаптер: движок Excalidraw + заготовка листа студии + автосохранение своей доски. ?k=ID&t=заготовка */
(function () {
  var q = new URLSearchParams(location.search), key = 'board.' + q.get('k'), tpl = q.get('t'), n = 0;
  var INK = '#c98d52', TXT = '#3a2410' /* тёмная тема Excalidraw инвертирует цвета */;
  var el = function (type, x, y, w, h, o) { n++; return Object.assign({ id: 'nx' + n, type: type, x: x, y: y, width: w, height: h, angle: 0, strokeColor: INK, backgroundColor: 'transparent', fillStyle: 'solid', strokeWidth: 2, strokeStyle: 'solid', roughness: 0, opacity: 100, groupIds: [], frameId: null, roundness: null, seed: n, version: 1, versionNonce: n, isDeleted: false, boundElements: null, updated: 1, link: null, locked: true }, o || {}); };
  var rect = function (x, y, w, h, o) { return el('rectangle', x, y, w, h, o); };
  var line = function (x1, y1, x2, y2, o) { return el('line', x1, y1, x2 - x1, y2 - y1, Object.assign({ points: [[0, 0], [x2 - x1, y2 - y1]] }, o)); };
  var text = function (x, y, s) { return el('text', x, y, s.length * 9, 20, { text: s, originalText: s, fontSize: 16, fontFamily: 2, textAlign: 'left', verticalAlign: 'top', containerId: null, lineHeight: 1.25, autoResize: true, strokeColor: TXT }); };
  var T = {
    storyboard: function () { var a = []; for (var j = 0; j < 2; j++) for (var i = 0; i < 3; i++) { a.push(rect(i * 340, j * 270, 320, 180), text(i * 340, j * 270 + 188, 'Кадр ' + (j * 3 + i + 1))); } return a; },
    panels: function () { return [rect(0, 0, 560, 560), rect(580, 0, 300, 270), rect(580, 290, 300, 270), rect(0, 580, 880, 260)]; },
    strip: function () { var a = []; for (var i = 0; i < 4; i++) a.push(rect(0, i * 420, 600, 400), text(12, i * 420 + 12, 'Экран ' + (i + 1))); return a; },
    board: function () { var a = []; for (var i = 0; i < 8; i++) for (var j = 0; j < 8; j++) a.push(rect(i * 70, j * 70, 70, 70, { backgroundColor: (i + j) % 2 ? '#2e1d13' : '#4a3020', strokeWidth: 1 })); return a; },
    hex: function () { var a = [], r = 45; for (var i = 0; i < 11; i++) for (var j = 0; j < 7; j++) { var cx = i * r * 1.5, cy = j * r * 1.732 + (i % 2) * r * .866, p = []; for (var k = 0; k <= 6; k++) p.push([r * Math.cos(k * Math.PI / 3), r * Math.sin(k * Math.PI / 3)]); var x0 = p[0][0], y0 = p[0][1]; a.push(el('line', cx + x0, cy + y0, r * 2, r * 1.732, { points: p.map(function (v) { return [v[0] - x0, v[1] - y0]; }) })); } return a; },
    grid: function () { var a = []; for (var x = 0; x <= 900; x += 45) a.push(line(x, 0, x, 630, { strokeWidth: 1, opacity: 35 })); for (var y = 0; y <= 630; y += 45) a.push(line(0, y, 900, y, { strokeWidth: 1, opacity: 35 })); return a; },
    blueprint: function () { var a = []; for (var x = 0; x <= 900; x += 60) a.push(line(x, 0, x, 600, { strokeWidth: 1, opacity: 30, strokeStyle: 'dashed' })); for (var y = 0; y <= 600; y += 60) a.push(line(0, y, 900, y, { strokeWidth: 1, opacity: 30, strokeStyle: 'dashed' })); a.push(rect(620, 500, 280, 100), text(632, 512, 'Чертёж · масштаб · лист')); return a; },
    phone: function () { var a = []; [0, 340, 680].forEach(function (x, i) { a.push(rect(x, 0, 290, 600, { roundness: { type: 3 } }), rect(x + 100, 14, 90, 12, { roundness: { type: 3 } }), text(x, 612, 'Экран ' + (i + 1))); }); return a; },
    mood: function () { return [[0, 0, 360, 340], [380, 0, 230, 160], [630, 0, 230, 340], [380, 180, 230, 380], [0, 360, 360, 200], [630, 360, 230, 200]].map(function (r) { return rect(r[0], r[1], r[2], r[3], { strokeStyle: 'dashed' }); }); }
  };
  noxKv.get(key).then(function (d) {
    var timer, api, last = '';
    var inst = NoxExcalidraw.mount(document.getElementById('root'), {
      theme: 'dark',
      initial: d ? { elements: d.elements, files: d.files, appState: { viewBackgroundColor: d.bg || '#ffffff' } } : { elements: (T[tpl] || function () { return []; })(), appState: { viewBackgroundColor: '#ffffff', currentItemStrokeColor: '#1e1e1e' } },
      onChange: function (els, app, files) {
        clearTimeout(timer);
        timer = setTimeout(function () { var live = els.filter(function (e) { return !e.isDeleted; }), sig = app.viewBackgroundColor + live.map(function (e) { return e.id + ':' + e.version; }).join(); if (sig === last) return; last = sig; noxKv.set(key, { elements: live, files: files, bg: app.viewBackgroundColor }); }, 500);
      }
    });
    (function fit(i) { api = inst.api(); if (api && api.getSceneElements().length) return api.scrollToContent(api.getSceneElements(), { fitToViewport: true, viewportZoomFactor: .85 }); if (i < 30) setTimeout(function () { fit(i + 1); }, 150); })(0);
  });
})();
