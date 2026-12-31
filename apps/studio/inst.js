/* NOX · колонка приборов студии (ref04/05/13/15–18/20/21/30/31). Всё настоящее: часы и астрономия, замеры браузера,
   собственный учёт работы в студиях, гистограмма открытой картины и рабочие инструменты. Выдуманных чисел нет. */
import { SPEC } from './spec.js';

var app = document.getElementById('app');
var V = '../../vendor/';
var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('inst.css', import.meta.url).href; document.head.append(css);
var BY = {}; SPEC.forEach(function (s) { BY[s.id] = s; });
var calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
var AMB = '#e8a254', PALE = '#ffd9a6', INK = '#f3e9dc', MUTE = '#b9a28c', LINE = 'rgba(232,162,84,.22)', RED = '#c8553d';
var TAU = Math.PI * 2, RAD = Math.PI / 180;

var el = function (t, cls, html) { var e = document.createElement(t); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
var load = function (k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } };
var keep = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* хранилище недоступно */ } };
var p2 = function (n) { return String(n).padStart(2, '0'); };
var dayKey = function (d) { return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()); };
var dur = function (s) { s = Math.round(s); return s < 60 ? s + ' с' : s < 3600 ? Math.floor(s / 60) + ' мин' : Math.floor(s / 3600) + ' ч ' + Math.floor(s % 3600 / 60) + ' мин'; };
var bytes = function (n) { return n < 1024 ? n + ' Б' : n < 1048576 ? (n / 1024).toFixed(1) + ' КБ' : n < 1073741824 ? (n / 1048576).toFixed(1) + ' МБ' : (n / 1073741824).toFixed(1) + ' ГБ'; };

/* чёткий холст под плотность экрана; повторяющийся такт живёт, пока прибор на странице */
function canvas(host, h) {
  var c = el('canvas'); c.style.height = h + 'px'; host.append(c);
  var x = c.getContext('2d');
  return { c: c, x: x, h: h, begin: function () { var w = c.clientWidth || 228, q = Math.min(2, devicePixelRatio || 1); if (c.width !== Math.round(w * q)) { c.width = Math.round(w * q); c.height = Math.round(h * q); } x.setTransform(q, 0, 0, q, 0, 0); x.clearRect(0, 0, w, h); this.w = w; return w; } };
}
function every(node, ms, fn) {
  var seen = false;
  var run = function () { if (node.isConnected) seen = true; else if (seen) return clearInterval(t); else return; if (!document.hidden) fn(); };
  var t = setInterval(run, calm ? Math.max(ms, 1000) : ms);
  setTimeout(run, 0);
}
function arc(x, cx, cy, r, a, b, color, w) { x.beginPath(); x.arc(cx, cy, r, a, b); x.strokeStyle = color; x.lineWidth = w; x.stroke(); }
function text(x, s, px, py, size, color, align, weight) { x.fillStyle = color || INK; x.font = (weight || 400) + ' ' + (size || 11) + 'px system-ui'; x.textAlign = align || 'left'; x.textBaseline = 'middle'; x.fillText(s, px, py); }

/* ── учёт работы: секунды по дням и студиям, только пока вкладка видна ── */
var cur = function () { var id = decodeURIComponent(location.hash.slice(1)); return BY[id] ? id : null; };
function tick(sec) {
  var id = cur(); if (!id || document.hidden) return;
  var u = load('nox.use', {}), k = dayKey(new Date());
  (u[k] || (u[k] = {}))[id] = (u[k][id] || 0) + sec;
  Object.keys(u).sort().slice(0, -60).forEach(function (old) { delete u[old]; });
  keep('nox.use', u);
}
setInterval(function () { tick(5); }, 5000);
var totals = function () { var t = {}; var u = load('nox.use', {}); Object.keys(u).forEach(function (d) { Object.keys(u[d]).forEach(function (id) { if (BY[id]) t[id] = (t[id] || 0) + u[d][id]; }); }); return t; };

/* ── астрономия ── */
function sunAt(d) {
  var n = d.getTime() / 864e5 + 2440587.5 - 2451545, L = (280.46 + .9856474 * n) % 360, g = ((357.528 + .9856003 * n) % 360) * RAD;
  var l = (L + 1.915 * Math.sin(g) + .02 * Math.sin(2 * g)) * RAD, e = (23.439 - 4e-7 * n) * RAD;
  var ra = Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l)), dec = Math.asin(Math.sin(e) * Math.sin(l));
  var gmst = (280.46061837 + 360.98564736629 * n) % 360, lon = ((ra / RAD - gmst) % 360 + 540) % 360 - 180;
  return { lat: dec / RAD, lon: lon };
}
var landP;
function landDots() {
  return landP || (landP = Promise.all([import(V + 'world/topojson.bundle.js'), fetch(V + 'world/countries-110m.json').then(function (r) { return r.json(); })]).then(function (a) {
    var fc = a[0].feature(a[1], a[1].objects.countries), c = document.createElement('canvas'); c.width = 360; c.height = 180;
    var x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = '#fff';
    fc.features.forEach(function (f) {
      var polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      polys.forEach(function (p) { x.beginPath(); p.forEach(function (ring) { var prev = null; ring.forEach(function (q, i) { var lon = q[0]; if (prev != null) { while (lon - prev > 180) lon -= 360; while (lon - prev < -180) lon += 360; } prev = lon; x[i ? 'lineTo' : 'moveTo'](lon + 180, 90 - q[1]); }); }); x.fill('evenodd'); });
    });
    var d = x.getImageData(0, 0, 360, 180).data, out = [];
    for (var lat = -57; lat < 84; lat += 2.8) { var step = 2.8 / Math.max(.25, Math.cos(lat * RAD)); for (var lon = -180; lon < 180; lon += step) if (d[((Math.floor(90 - lat) * 360) + Math.floor(lon + 180)) * 4 + 3] > 127) out.push([lat * RAD, lon * RAD]); }
    return out;
  }));
}

/* ── приборы: имя → [заголовок, построитель(body, ctx)] ── */
var I = {};

I.clock = ['Часы', function (b) {
  var cv = canvas(b, 172), cap = el('p', 'in-cap'); b.append(cap);
  every(b, 1000, function () {
    var w = cv.begin(), x = cv.x, cx = w / 2, cy = 86, d = new Date(), s = d.getSeconds(), m = d.getMinutes() + s / 60, h = d.getHours() + m / 60;
    for (var i = 0; i < 60; i++) { var a = i / 60 * TAU - TAU / 4, r = i % 5 ? 76 : 71; x.beginPath(); x.moveTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); x.lineTo(cx + Math.cos(a) * 81, cy + Math.sin(a) * 81); x.strokeStyle = i <= s ? AMB : 'rgba(232,162,84,.28)'; x.lineWidth = i % 5 ? 1.5 : 2.5; x.stroke(); }
    arc(x, cx, cy, 64, 0, TAU, LINE, 5); arc(x, cx, cy, 64, -TAU / 4, -TAU / 4 + m / 60 * TAU, AMB, 5);
    arc(x, cx, cy, 55, 0, TAU, LINE, 3); arc(x, cx, cy, 55, -TAU / 4, -TAU / 4 + (h % 12) / 12 * TAU, RED, 3);
    text(x, p2(d.getHours()) + ':' + p2(d.getMinutes()), cx, cy - 4, 28, INK, 'center', 600);
    text(x, p2(s), cx, cy + 22, 12, AMB, 'center');
    cap.textContent = d.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' });
  });
}];

I.globe = ['Земля сейчас', function (b) {
  var cv = canvas(b, 188), cap = el('p', 'in-cap'); b.append(cap);
  var home = -new Date().getTimezoneOffset() / 4, rot = home, dots = [], drag = null;
  landDots().then(function (d) { dots = d; });
  cv.c.onpointerdown = function (e) { drag = e.clientX; cv.c.setPointerCapture(e.pointerId); };
  cv.c.onpointermove = function (e) { if (drag != null) { rot -= (e.clientX - drag) * .7; drag = e.clientX; } };
  cv.c.onpointerup = function () { drag = null; };
  every(b, 90, function () {
    var w = cv.begin(), x = cv.x, cx = w / 2, cy = 94, R = 84, s = sunAt(new Date()), la = s.lat * RAD, lo = s.lon * RAD, tilt = 18 * RAD;
    if (drag == null && !calm) rot += .5;
    var g = x.createRadialGradient(cx - 26, cy - 30, 8, cx, cy, R); g.addColorStop(0, '#3a2718'); g.addColorStop(1, '#0d0907');
    x.beginPath(); x.arc(cx, cy, R, 0, TAU); x.fillStyle = g; x.fill();
    var l0 = rot * RAD;
    dots.forEach(function (p) {
      var cl = Math.cos(p[0]), X = cl * Math.sin(p[1] - l0), y0 = Math.sin(p[0]), z0 = cl * Math.cos(p[1] - l0);
      var Y = y0 * Math.cos(tilt) - z0 * Math.sin(tilt), Z = y0 * Math.sin(tilt) + z0 * Math.cos(tilt); if (Z < 0) return;
      var day = Math.sin(p[0]) * Math.sin(la) + cl * Math.cos(la) * Math.cos(p[1] - lo);
      x.fillStyle = day > .12 ? PALE : day > -.05 ? AMB : '#a06c42';
      var r = 1 + Z * .8; x.fillRect(cx + X * R - r / 2, cy - Y * R - r / 2, r, r);
    });
    arc(x, cx, cy, R, 0, TAU, 'rgba(232,162,84,.6)', 1); arc(x, cx, cy, R + 7, l0 % TAU, l0 % TAU + 2.2, LINE, 2);
    cap.textContent = 'Солнце в зените: ' + Math.abs(s.lat).toFixed(0) + '° ' + (s.lat < 0 ? 'ю. ш.' : 'с. ш.') + ', ' + Math.abs(s.lon).toFixed(0) + '° ' + (s.lon < 0 ? 'з. д.' : 'в. д.');
  });
}];

I.world = ['Время в городах', function (b) {
  var C = [['Мадрид', 'Europe/Madrid'], ['Москва', 'Europe/Moscow'], ['Дубай', 'Asia/Dubai'], ['Токио', 'Asia/Tokyo'], ['Нью-Йорк', 'America/New_York']];
  var cv = canvas(b, C.length * 25);
  every(b, 5000, function () {
    var w = cv.begin(), x = cv.x, now = new Date();
    C.forEach(function (c, i) {
      var t = new Intl.DateTimeFormat('ru-RU', { timeZone: c[1], hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(now), h = +t.slice(0, 2) + +t.slice(3) / 60, y = i * 25 + 8;
      text(x, c[0], 0, y, 12, INK); text(x, t, w, y, 13, h >= 7 && h < 20 ? PALE : MUTE, 'right', 600);
      x.fillStyle = '#2b1f16'; x.fillRect(0, y + 10, w, 3); x.fillStyle = 'rgba(232,162,84,.45)'; x.fillRect(w * 7 / 24, y + 10, w * 13 / 24, 3);
      x.fillStyle = INK; x.fillRect(w * h / 24 - 1, y + 8, 3, 7);
    });
  });
}];

I.moon = ['Луна', function (b) {
  var cv = canvas(b, 84);
  every(b, 60000, function () {
    var w = cv.begin(), x = cv.x, P = 29.530589, age = ((Date.now() / 864e5 + 2440587.5 - 2451550.1) % P + P) % P, f = age / P, lit = (1 - Math.cos(f * TAU)) / 2, cx = 42, cy = 42, r = 34;
    x.beginPath(); x.arc(cx, cy, r, 0, TAU); x.fillStyle = '#2b211a'; x.fill();
    var k = Math.cos(f * TAU), right = f < .5;
    x.beginPath(); x.arc(cx, cy, r, -TAU / 4, TAU / 4, !right);
    x.ellipse(cx, cy, Math.abs(k) * r, r, 0, TAU / 4, -TAU / 4, right ? k > 0 : k < 0); x.fillStyle = PALE; x.fill();
    var name = age < 1 || age > P - 1 ? 'Новолуние' : Math.abs(f - .5) < .034 ? 'Полнолуние' : Math.abs(f - .25) < .034 ? 'Первая четверть' : Math.abs(f - .75) < .034 ? 'Последняя четверть' : f < .5 ? 'Растущая' : 'Убывающая';
    var full = Math.round(((.5 - f + 1) % 1) * P);
    text(x, name, 90, 22, 13, INK, 'left', 600); text(x, 'освещено ' + Math.round(lit * 100) + '%', 90, 43, 11, MUTE);
    text(x, full ? 'полная через ' + full + ' дн.' : 'полная сегодня', 90, 62, 11, AMB); void w;
  });
}];

I.monitor = ['Отрисовка и устройство', function (b) {
  var cv = canvas(b, 74), dl = el('dl', 'in-kv'); b.append(dl);
  var hist = [], n = 0, last = performance.now(), worst = 0, prev = last, batt = '';
  var seen = false;
  (function frame(t) { if (b.isConnected) seen = true; else if (seen) return; n++; worst = Math.max(worst, t - prev); prev = t; requestAnimationFrame(frame); })(last);
  if (navigator.getBattery) navigator.getBattery().then(function (x) { var f = function () { batt = Math.round(x.level * 100) + '%' + (x.charging ? ', заряжается' : ''); }; x.onlevelchange = x.onchargingchange = f; f(); });
  every(b, 1000, function () {
    var now = performance.now(), fps = Math.round(n * 1000 / Math.max(1, now - last)), ms = Math.round(worst); n = 0; worst = 0; last = now;
    hist.push(fps); if (hist.length > 60) hist.shift();
    var w = cv.begin(), x = cv.x, top = Math.max(60, Math.max.apply(null, hist));
    for (var i = 0; i < 4; i++) { x.fillStyle = LINE; x.fillRect(0, 6 + i * 20, w, 1); }
    x.beginPath(); hist.forEach(function (v, j) { var px = w - (hist.length - 1 - j) * (w / 59), py = 70 - v / top * 62; x[j ? 'lineTo' : 'moveTo'](px, py); });
    x.strokeStyle = AMB; x.lineWidth = 1.6; x.stroke(); x.lineTo(w, 72); x.lineTo(w - (hist.length - 1) * (w / 59), 72); x.fillStyle = 'rgba(232,162,84,.18)'; x.fill();
    text(x, fps + ' кадр/с', 4, 14, 14, INK, 'left', 600);
    var m = performance.memory, c = navigator.connection;
    var rows = [['Самый долгий кадр', ms + ' мс'], m && ['Память вкладки', bytes(m.usedJSHeapSize)], ['Потоки процессора', navigator.hardwareConcurrency], ['Экран', screen.width + ' × ' + screen.height], c && c.downlink && ['Канал связи', c.downlink + ' Мбит/с'], batt && ['Батарея', batt], ['Сеть', navigator.onLine ? 'есть' : 'нет, работаем локально']].filter(Boolean);
    dl.innerHTML = rows.map(function (r) { return '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>'; }).join('');
  });
}];

I.store = ['Что хранит браузер', function (b) {
  var cv = canvas(b, 116), cap = el('p', 'in-cap'); b.append(cap);
  var G = [['Работы в студиях', /^nox\.std\./, AMB], ['История шагов', /^nox\.hist\./, '#b9622a'], ['Задачи и заметки', /^nox\.(studio|note|chat)/, PALE], ['Учёт времени', /^nox\.use$/, RED], ['Настройки', /./, '#7a6450']];
  every(b, 4000, function () {
    var sum = G.map(function () { return 0; }), all = 0;
    for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i), v = (k.length + (localStorage.getItem(k) || '').length) * 2; var j = G.findIndex(function (g) { return g[1].test(k); }); sum[j] += v; all += v; }
    var w = cv.begin(), x = cv.x, a = -TAU / 4, cx = 45, cy = 58;
    arc(x, cx, cy, 37, 0, TAU, LINE, 10);
    sum.forEach(function (v, i) { if (!v || !all) return; var e = a + v / all * TAU; arc(x, cx, cy, 37, a, e, G[i][2], 10); a = e; });
    text(x, bytes(all), cx, cy, 12, INK, 'center', 600);
    G.forEach(function (g, i) { var y = 18 + i * 20; x.fillStyle = g[2]; x.fillRect(94, y - 4, 8, 8); text(x, g[0], 107, y, 10, sum[i] ? INK : MUTE); }); void w;
  });
  if (navigator.storage && navigator.storage.estimate) navigator.storage.estimate().then(function (e) { cap.textContent = 'Занято с кэшем ' + bytes(e.usage) + ' из доступных ' + bytes(e.quota); });
}];

I.week = ['Ваше время в студиях', function (b) {
  var cv = canvas(b, 96), cap = el('p', 'in-cap'); b.append(cap);
  every(b, 5000, function () {
    var w = cv.begin(), x = cv.x, u = load('nox.use', {}), days = [], sum = 0;
    for (var i = 13; i >= 0; i--) { var d = new Date(Date.now() - i * 864e5), s = Object.values(u[dayKey(d)] || {}).reduce(function (a, c) { return a + c; }, 0); days.push([d, s]); sum += s; }
    var top = Math.max(60, Math.max.apply(null, days.map(function (d) { return d[1]; }))), bw = w / 14;
    days.forEach(function (d, i) {
      x.fillStyle = 'rgba(232,162,84,.12)'; x.fillRect(i * bw + 2, 4, bw - 4, 72);
      var h = d[1] / top * 72; x.fillStyle = i === 13 ? PALE : AMB; x.fillRect(i * bw + 2, 76 - h, bw - 4, h);
      text(x, String(d[0].getDate()), i * bw + bw / 2, 87, 9, i === 13 ? INK : MUTE, 'center');
    });
    cap.textContent = 'За 14 дней: ' + dur(sum);
  });
}];

I.top = ['Где вы работали', function (b) {
  var box = el('ol', 'in-list'); b.append(box);
  every(b, 5000, function () {
    var t = totals(), ids = Object.keys(t).sort(function (a, c) { return t[c] - t[a]; }).slice(0, 5), max = t[ids[0]] || 1;
    box.innerHTML = ids.length ? ids.map(function (id) { return '<li><a href="#' + id + '"><span>' + BY[id].n + '</span><em>' + dur(t[id]) + '</em><i style="width:' + Math.max(4, t[id] / max * 100) + '%"></i></a></li>'; }).join('') : '<li class="in-cap">Первые секунды уже считаются</li>';
  });
}];

I.radar = ['Освоено студий', function (b) {
  var A = [['Таблицы', ['table', 'dash', 'kanban']], ['Тексты', ['doc', 'slides']], ['Холсты', ['draw', 'crop', 'scene3d', 'gallery']], ['Схемы', ['flow', 'graph', 'forge', 'nodes', 'map', 'gantt', 'cal']], ['Код', ['code', 'calc']], ['Медиа', ['wave', 'player', 'app']]];
  var cv = canvas(b, 168), cap = el('p', 'in-cap'); b.append(cap);
  every(b, 5000, function () {
    var w = cv.begin(), x = cv.x, t = totals(), cx = w / 2, cy = 84, R = 46;
    var v = A.map(function (a) { var all = SPEC.filter(function (s) { return a[1].indexOf(s.e) >= 0; }); return [all.filter(function (s) { return t[s.id]; }).length, all.length]; });
    var pt = function (i, r) { var an = i / 6 * TAU - TAU / 4; return [cx + Math.cos(an) * r, cy + Math.sin(an) * r]; };
    var poly = function (f) { x.beginPath(); for (var i = 0; i < 6; i++) { var p = pt(i, f(i)); x[i ? 'lineTo' : 'moveTo'](p[0], p[1]); } x.closePath(); };
    [1, .66, .33].forEach(function (k) { poly(function () { return R * k; }); x.strokeStyle = LINE; x.lineWidth = 1; x.stroke(); });
    /* радиус — корень из доли, чтобы первые открытые студии были видны; точные числа подписаны */
    poly(function (i) { return R * Math.sqrt(v[i][0] / v[i][1]); }); x.fillStyle = 'rgba(232,162,84,.34)'; x.fill(); x.strokeStyle = AMB; x.lineWidth = 2; x.stroke();
    A.forEach(function (a, i) { var p = pt(i, R + 14), al = p[0] > cx + 8 ? 'left' : p[0] < cx - 8 ? 'right' : 'center'; text(x, a[0] + ' ' + v[i][0] + '/' + v[i][1], p[0], p[1], 10, v[i][0] ? INK : MUTE, al); });
    cap.textContent = 'Открыто ' + Object.keys(t).length + ' из ' + SPEC.length;
  });
}];

I.month = ['Календарь', function (b) {
  var head = el('div', 'in-row'), name = el('b'), grid = el('div', 'in-cal'), off = 0;
  var go = function (d) { off += d; draw(); };
  var prev = el('button', '', '‹'), next = el('button', '', '›'); prev.type = next.type = 'button'; prev.onclick = function () { go(-1); }; next.onclick = function () { go(1); };
  prev.ariaLabel = 'Предыдущий месяц'; next.ariaLabel = 'Следующий месяц';
  head.append(prev, name, next); b.append(head, grid);
  function draw() {
    var now = new Date(), f = new Date(now.getFullYear(), now.getMonth() + off, 1), u = load('nox.use', {}), n = new Date(f.getFullYear(), f.getMonth() + 1, 0).getDate();
    name.textContent = f.toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }).replace(' г.', '');
    var h = ['пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс'].map(function (d) { return '<small>' + d + '</small>'; }).join('') + '<span></span>'.repeat((f.getDay() + 6) % 7);
    for (var i = 1; i <= n; i++) { var k = dayKey(new Date(f.getFullYear(), f.getMonth(), i)); h += '<span class="' + (k === dayKey(now) ? 'now ' : '') + (u[k] ? 'used' : '') + '">' + i + '</span>'; }
    grid.innerHTML = h;
  }
  draw();
}];

var sound;
var audio = function () { if (!sound) { var a = new AudioContext(), an = a.createAnalyser(); an.fftSize = 256; an.smoothingTimeConstant = .82; an.connect(a.destination); sound = { a: a, an: an }; } sound.a.resume(); return sound; };
function beep(f, d, type, vol) { var s = audio(), o = s.a.createOscillator(), g = s.a.createGain(), t = s.a.currentTime; o.type = type || 'triangle'; o.frequency.value = f; g.gain.setValueAtTime(vol || .18, t); g.gain.exponentialRampToValueAtTime(.001, t + d); o.connect(g); g.connect(s.an); o.start(t); o.stop(t + d); }

I.timer = ['Таймер', function (b) {
  var cv = canvas(b, 118), row = el('div', 'in-row'), total = load('nox.timer', 1500), left = total, run = false, last = 0;
  var btn = function (t, fn) { var x = el('button', '', t); x.type = 'button'; x.onclick = fn; row.append(x); return x; };
  var go = btn('Пуск', function () { run = !run; if (left <= 0) left = total; last = Date.now(); go.textContent = run ? 'Пауза' : 'Пуск'; if (run) audio(); });
  [5, 15, 25].forEach(function (m) { btn(m + ' мин', function () { total = left = m * 60; keep('nox.timer', total); run = false; go.textContent = 'Пуск'; }); });
  b.append(row);
  every(b, 200, function () {
    if (run) { var n = Date.now(); left -= (n - last) / 1000; last = n; if (left <= 0) { left = 0; run = false; go.textContent = 'Пуск'; beep(880, .6); beep(1320, .9, 'sine'); } }
    var w = cv.begin(), x = cv.x, cx = w / 2;
    arc(x, cx, 59, 50, 0, TAU, LINE, 8); if (left > 0) arc(x, cx, 59, 50, -TAU / 4, -TAU / 4 + left / total * TAU, AMB, 8);
    var s = Math.ceil(left); text(x, p2(Math.floor(s / 60)) + ':' + p2(s % 60), cx, 59, 22, INK, 'center', 600);
  });
}];

I.synth = ['Клавиши и спектр', function (b) {
  var cv = canvas(b, 76), keys = el('div', 'in-keys'), row = el('div', 'in-row'), wave = 'triangle';
  var N = ['до', 'ре', 'ми', 'фа', 'соль', 'ля', 'си', 'до²'], F = [261.63, 293.66, 329.63, 349.23, 392, 440, 493.88, 523.25];
  F.forEach(function (f, i) { var k = el('button', '', N[i]); k.type = 'button'; k.onpointerdown = function () { beep(f, 1.1, wave); }; k.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') beep(f, 1.1, wave); }; keys.append(k); });
  var sel = el('select', '', '<option value="triangle">Мягкий</option><option value="sine">Чистый</option><option value="square">Квадрат</option><option value="sawtooth">Пила</option>'); sel.ariaLabel = 'Тембр'; sel.onchange = function () { wave = sel.value; };
  var bpm = el('input'); bpm.type = 'number'; bpm.min = 40; bpm.max = 220; bpm.value = 96; bpm.ariaLabel = 'Темп, ударов в минуту';
  var met = el('button', '', 'Метроном'), mt = null, beat = 0; met.type = 'button';
  var stop = function () { clearTimeout(mt); mt = null; met.ariaPressed = 'false'; };
  var loop = function () { if (!b.isConnected) return stop(); beep(beat++ % 4 ? 900 : 1500, .06, 'square', .09); mt = setTimeout(loop, 60000 / Math.min(220, Math.max(40, +bpm.value || 96))); };
  met.onclick = function () { if (mt) return stop(); met.ariaPressed = 'true'; beat = 0; loop(); };
  row.append(sel, bpm, met); b.append(keys, row);
  var data = new Uint8Array(128);
  every(b, 60, function () {
    var w = cv.begin(), x = cv.x, n = 36; if (sound) sound.an.getByteFrequencyData(data);
    for (var i = 0; i < n; i++) { var v = (data[i] || 0) / 255, h = Math.max(2, v * 70); x.fillStyle = v > .7 ? PALE : v > .02 ? AMB : 'rgba(232,162,84,.3)'; x.fillRect(i * w / n, 74 - h, w / n - 2, h); }
    if (!sound) text(x, 'нажмите клавишу — здесь пойдёт спектр', w / 2, 34, 10, MUTE, 'center');
  });
}];

var mathP;
I.calc = ['Счёт и перевод величин', function (b) {
  var inp = el('input'), out = el('output', 'in-out', ''), log = el('div', 'in-log'), keys = el('div', 'in-pad');
  inp.placeholder = '12 km to mile'; inp.ariaLabel = 'Выражение или перевод величин';
  var math, run = function () {
    (mathP || (mathP = import(V + 'mathjs/mathjs.bundle.js').then(function (M) { return M.create(M.all); }))).then(function (m) {
      math = m; if (!inp.value.trim()) { out.textContent = ''; return; }
      try { var r = math.evaluate(inp.value); out.textContent = typeof r === 'function' || r === undefined ? '' : '= ' + math.format(r, { precision: 8 }); } catch (e) { out.textContent = 'продолжайте ввод…'; }
    });
  };
  inp.oninput = run;
  inp.onkeydown = function (e) { if (e.key === 'Enter' && out.textContent[0] === '=') { var r = el('button', '', ''); r.type = 'button'; var q = inp.value; r.textContent = q + ' ' + out.textContent; r.onclick = function () { inp.value = q; run(); }; log.prepend(r); while (log.children.length > 3) log.lastChild.remove(); } };
  '7 8 9 ÷ 4 5 6 × 1 2 3 − 0 . C +'.split(' ').forEach(function (k) { var x = el('button', '', k); x.type = 'button'; x.onclick = function () { inp.value = k === 'C' ? '' : inp.value + ({ '÷': '/', '×': '*', '−': '-' }[k] || k); run(); }; keys.append(x); });
  b.append(inp, out, keys, log);
}];

var artUrl = function () { var s = app.querySelector('.stu'), m = s && s.style.getPropertyValue('--art').match(/url\("(.+)"\)/); return m ? m[1] : ''; };
I.histo = ['Гистограмма подложки', function (b) {
  var cv = canvas(b, 84), pal = el('div', 'in-pal'), cap = el('p', 'in-cap'), src = '', data; b.append(pal, cap);
  every(b, 700, function () {
    var u = artUrl(); if (u && u !== src) { src = u; var img = new Image(); img.onload = function () {
      var c = document.createElement('canvas'); c.width = 160; c.height = 90; var x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, 160, 90);
      var d = x.getImageData(0, 0, 160, 90).data, r = new Array(64).fill(0), g = r.slice(), bl = r.slice(), bins = {};
      for (var i = 0; i < d.length; i += 4) { r[d[i] >> 2]++; g[d[i + 1] >> 2]++; bl[d[i + 2] >> 2]++; var k = (d[i] >> 5) + ',' + (d[i + 1] >> 5) + ',' + (d[i + 2] >> 5); var e = bins[k] || (bins[k] = [0, 0, 0, 0]); e[0]++; e[1] += d[i]; e[2] += d[i + 1]; e[3] += d[i + 2]; }
      data = [r, g, bl];
      var top = Object.values(bins).sort(function (a, c) { return c[0] - a[0]; }).slice(0, 8).map(function (e) { return '#' + [1, 2, 3].map(function (j) { return p2(Math.round(e[j] / e[0]).toString(16)); }).join(''); });
      pal.innerHTML = ''; top.forEach(function (h) { var s = el('button'); s.type = 'button'; s.style.background = h; s.title = 'Скопировать ' + h; s.ariaLabel = s.title; s.onclick = function () { if (navigator.clipboard) navigator.clipboard.writeText(h).catch(function () {}); cap.textContent = 'Цвет ' + h; }; pal.append(s); });
      cap.textContent = 'Главные цвета — нажмите, чтобы скопировать';
      draw();
    }; img.src = u; }
  });
  function draw() {
    var w = cv.begin(), x = cv.x, top = Math.max.apply(null, data[0].concat(data[1], data[2]).map(Math.sqrt));
    [['#c8553d', 0], ['#c9b06a', 1], ['#8a7862', 2]].forEach(function (c) { x.beginPath(); x.moveTo(0, 82); data[c[1]].forEach(function (v, i) { x.lineTo(i / 63 * w, 82 - Math.sqrt(v) / top * 78); }); x.lineTo(w, 82); x.globalAlpha = .55; x.fillStyle = c[0]; x.fill(); x.globalAlpha = 1; });
  }
}];

I.contrast = ['Контраст цветов', function (b) {
  var a = el('input'), c = el('input'), row = el('div', 'in-row'), demo = el('div', 'in-demo', 'Заголовок NOX<small>мелкий текст для проверки</small>'), cap = el('p', 'in-cap');
  a.type = c.type = 'color'; a.value = load('nox.contrast.a', '#f3e9dc'); c.value = load('nox.contrast.b', '#2a1a10'); a.ariaLabel = 'Цвет текста'; c.ariaLabel = 'Цвет фона';
  var lum = function (h) { return [1, 3, 5].reduce(function (s, i, n) { var v = parseInt(h.substr(i, 2), 16) / 255; v = v <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); return s + v * [.2126, .7152, .0722][n]; }, 0); };
  var draw = function () { var x = lum(a.value), y = lum(c.value), k = (Math.max(x, y) + .05) / (Math.min(x, y) + .05); demo.style.color = a.value; demo.style.background = c.value; cap.textContent = k.toFixed(1) + ' : 1 — ' + (k >= 7 ? 'отлично читается' : k >= 4.5 ? 'годится для текста' : k >= 3 ? 'только для крупного' : 'плохо читается'); keep('nox.contrast.a', a.value); keep('nox.contrast.b', c.value); };
  a.oninput = c.oninput = draw; row.append(el('span', 'in-cap', 'Текст'), a, el('span', 'in-cap', 'Фон'), c); b.append(row, demo, cap); draw();
}];

I.dice = ['Кости и жребий', function (b) {
  var cv = canvas(b, 70), row = el('div', 'in-row'), rolls = [], last = null;
  [4, 6, 8, 12, 20, 100].forEach(function (n) { var x = el('button', '', 'd' + n); x.type = 'button'; x.onclick = function () { last = [1 + crypto.getRandomValues(new Uint32Array(1))[0] % n, n]; rolls.push(last[0] / n); if (rolls.length > 24) rolls.shift(); draw(); }; row.append(x); });
  b.append(row);
  function draw() {
    var w = cv.begin(), x = cv.x;
    x.save(); x.translate(34, 35); x.beginPath(); for (var i = 0; i < 6; i++) { var a = i / 6 * TAU - TAU / 4; x[i ? 'lineTo' : 'moveTo'](Math.cos(a) * 31, Math.sin(a) * 31); } x.closePath(); x.fillStyle = 'rgba(232,162,84,.14)'; x.fill(); x.strokeStyle = AMB; x.lineWidth = 2; x.stroke(); x.restore();
    text(x, last ? String(last[0]) : '?', 34, 35, 22, INK, 'center', 700);
    if (!rolls.length) text(x, 'бросьте кость', 80, 35, 11, MUTE);
    rolls.forEach(function (v, i) { x.fillStyle = i === rolls.length - 1 ? PALE : AMB; x.fillRect(78 + i * ((w - 78) / 24), 62 - v * 52, (w - 78) / 24 - 2, v * 52); });
  }
  setTimeout(draw, 0);
}];

/* набор по семейству раскладки (референс), первыми — приборы по делу для этого движка */
var SET = {
  hud: ['globe', 'monitor', 'radar', 'store', 'week'], ring: ['clock', 'globe', 'timer', 'radar', 'month'], dash: ['week', 'top', 'store', 'monitor', 'radar'],
  wall: ['synth', 'globe', 'monitor', 'world', 'moon'], tiles: ['clock', 'month', 'timer', 'world', 'top'], game: ['dice', 'synth', 'radar', 'timer', 'monitor'],
  ps: ['histo', 'contrast', 'clock', 'week', 'top'], dune: ['moon', 'globe', 'histo', 'contrast', 'world'], arena: ['radar', 'week', 'world', 'clock', 'store'],
  feed: ['monitor', 'world', 'week', 'top', 'globe'], nodes: ['calc', 'monitor', 'store', 'radar'], shelf: ['month', 'top', 'timer', 'week', 'moon']
};
var ROW = { dash: ['week', 'top', 'store'], wall: ['world', 'week', 'moon'] };
var LEAD = { wave: 'synth', draw: 'histo', crop: 'histo', scene3d: 'contrast', table: 'calc', calc: 'calc', slides: 'contrast', doc: 'timer', gantt: 'month', cal: 'month', map: 'globe', code: 'monitor' };

function build(shell) {
  var id = cur(), s = BY[id]; shell.dataset.inst = '1';
  if (!s || s.e === 'app') return;
  var fam = shell.dataset.fam || 'ps', names = (SET[fam] || SET.ps).slice();
  var lead = LEAD[s.e]; if (lead) names = [lead].concat(names.filter(function (n) { return n !== lead; })).slice(0, 5);
  var side = el('aside', 'inst'); side.setAttribute('aria-label', 'Приборы'); side.dataset.fam = fam;
  side.dataset.side = /^(feed|ring|arena|ps|dune|shelf|dash|wall)$/.test(fam) ? 'left' : 'right';
  if (fam === 'dash' || fam === 'wall') side.dataset.side = 'right';
  var dock = shell.querySelector('.dock'), row = ROW[fam];
  if (row) names = names.filter(function (n) { return row.indexOf(n) < 0; });
  var put = function (host, n, i, first) { var p = el('section', 'in in-' + n, '<h2>' + I[n][0] + '</h2>'), body = el('div'); p.style.animationDelay = i * 70 + 'ms'; p.append(body); if (first) host.prepend(p); else host.append(p); I[n][1](body); };
  /* широкий ряд дока в ref13/14/20 и ref06/30 — это карточки с графиками, а не только списки */
  if (row) row.slice().reverse().forEach(function (n, i) { put(dock, n, i, true); });
  names.forEach(function (n, i) { put(side, n, i); });
  app.append(side);
}
/* ждём, пока ref21.js присвоит семейство раскладки (для разделов без референса — не дольше секунды) */
function check() {
  var s = app.querySelector('.shell:not([data-inst])'); if (!s || s.dataset.wait) return;
  s.dataset.wait = '1'; var n = 0;
  (function wait() { if (!s.isConnected) return; if (!s.dataset.fam && n++ < 20) return void setTimeout(wait, 50); tick(1); build(s); })();
}
new MutationObserver(check).observe(app, { childList: true });
check();

/* кадрирование: стандартный голубой cropper приводим к янтарю NOX */
new MutationObserver(function () {
  app.querySelectorAll('.nx-crop :is(cropper-handle,cropper-crosshair,cropper-grid):not([data-nx])').forEach(function (h) {
    h.dataset.nx = '1';
    var move = h.getAttribute('action') === 'move' || h.getAttribute('action') === 'select';
    h.setAttribute('theme-color', move ? 'rgba(232,162,84,0)' : h.tagName === 'CROPPER-HANDLE' ? '#f0b56c' : 'rgba(255,217,166,.55)');
  });
}).observe(app, { childList: true, subtree: true });
