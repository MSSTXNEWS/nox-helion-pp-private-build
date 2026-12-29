/* NOX · рейки и доки приложений (ref21/ref23/ref30, PG17/PG09/PG25). Только рабочие функции, всё хранится на этом устройстве.
   Приложение сообщает о готовности событием nx:ready (редактор/просмотрщик в detail). */
(function () {
  'use strict';
  var body = document.body, app = (body.className.match(/nx-p-([a-z0-9-]+)/) || [])[1];
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var get = function (k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } };
  var set = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  var uid = function () { return 'x' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); };
  var when = function (t) { return new Date(t).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }); };
  var dl = function (name, text, mime) { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: (mime || 'text/plain') + ';charset=utf-8' })); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 3000); };
  var sha = function (t) { return crypto.subtle ? crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)).then(function (b) { return Array.prototype.map.call(new Uint8Array(b), function (x) { return x.toString(16).padStart(2, '0'); }).join(''); }) : Promise.resolve(''); };
  function panel(side, title) {
    var p = document.createElement('aside'); p.className = 'nxr nxr-' + side; p.setAttribute('aria-label', title);
    p.innerHTML = '<h2>' + esc(title) + '</h2><div class="nxr-b"></div>';
    body.appendChild(p); body.classList.add('has-' + side);
    var t = document.createElement('button'); t.type = 'button'; t.className = 'nxr-t nxr-t-' + side; t.textContent = title; t.setAttribute('aria-expanded', 'false');
    t.onclick = function () { var open = !p.classList.contains('open'); document.querySelectorAll('.nxr').forEach(function (x) { x.classList.remove('open'); }); document.querySelectorAll('.nxr-t').forEach(function (x) { x.setAttribute('aria-expanded', 'false'); }); p.classList.toggle('open', open); t.setAttribute('aria-expanded', String(open)); };
    body.appendChild(t);
    return p.lastChild;
  }
  var ready = function (f) { window.addEventListener('nx:ready', function (e) { f(e.detail); }, { once: true }); };

  /* ---------- Код: файлы слева, структура/проверка/квитанции справа ---------- */
  if (app === 'code') ready(function (ed) {
    var left = panel('l', 'Файлы'), right = panel('r', 'Структура и квитанции');
    var files = get('nox.code.files', []), cur = get('nox.code.cur', '');
    var lang = function (n) { return ({ js: 'javascript', mjs: 'javascript', ts: 'typescript', json: 'json', html: 'html', css: 'css', md: 'markdown', py: 'python', sh: 'shell' })[(n.split('.').pop() || '').toLowerCase()] || 'plaintext'; };
    var file = function () { return files.find(function (f) { return f.id === cur; }); };
    if (!file()) { if (!files.length) files.push({ id: uid(), name: 'script.js', text: ed.getValue() }); cur = files[0].id; }
    var receipts = get('nox.code.receipts', []);
    function drawL() {
      left.innerHTML = '<ul>' + files.map(function (f) { return '<li><button type="button" data-f="' + f.id + '" aria-pressed="' + (f.id === cur) + '">' + esc(f.name) + '</button><button type="button" class="nxr-x" data-rm="' + f.id + '" aria-label="Удалить ' + esc(f.name) + '">×</button></li>'; }).join('') + '</ul><input data-new placeholder="имя.js" aria-label="Имя нового файла"><button type="button" data-add>Новый файл</button><label class="nxr-btn">Открыть с диска<input type="file" data-up hidden></label><button type="button" data-dl>Скачать</button>';
    }
    function drawR() {
      var lines = ed.getValue().split('\n'), out = [];
      lines.forEach(function (l, i) { var m = l.match(/^\s*(?:export\s+)?(?:async\s+)?(?:function\*?|class|def)\s+([\w$]+)|^\s*(?:export\s+)?(?:const|let|var)\s+([\w$]+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[\w$]+)\s*=>|^(#{1,3})\s+(.+)/); if (m) out.push([i + 1, m[1] || m[2] || m[4]]); });
      var mk = window.monaco ? monaco.editor.getModelMarkers({ resource: ed.getModel().uri }) : [];
      right.innerHTML = '<h3>Символы</h3>' + (out.length ? '<ul>' + out.slice(0, 80).map(function (s) { return '<li><button type="button" data-ln="' + s[0] + '">' + esc(s[1]) + ' <small>:' + s[0] + '</small></button></li>'; }).join('') + '</ul>' : '<p>Нет функций и классов.</p>')
        + '<h3>Замечания редактора</h3>' + (mk.length ? '<ul>' + mk.slice(0, 20).map(function (m) { return '<li><button type="button" data-ln="' + m.startLineNumber + '">' + m.startLineNumber + ': ' + esc(m.message) + '</button></li>'; }).join('') + '</ul>' : '<p>Замечаний нет.</p>')
        + '<h3>Квитанции</h3><button type="button" data-snap>Зафиксировать версию</button>' + (receipts.length ? '<ul>' + receipts.slice(0, 12).map(function (r) { return '<li><button type="button" data-back="' + r.id + '" title="Вернуть эту версию">' + when(r.ts) + ' · ' + esc(r.name) + '<small>sha ' + r.sha.slice(0, 10) + '</small></button></li>'; }).join('') + '</ul>' : '<p>Версий нет.</p>');
    }
    function open(id) { cur = id; set('nox.code.cur', cur); var f = file(); ed.setValue(f.text || ''); if (window.monaco) monaco.editor.setModelLanguage(ed.getModel(), lang(f.name)); drawL(); drawR(); }
    var t; ed.onDidChangeModelContent(function () { var f = file(); if (f) f.text = ed.getValue(); clearTimeout(t); t = setTimeout(function () { set('nox.code.files', files); drawR(); }, 600); });
    if (window.monaco) monaco.editor.onDidChangeMarkers(function () { clearTimeout(t); t = setTimeout(drawR, 300); });
    left.onclick = function (e) {
      var f = e.target.closest('[data-f]'), rm = e.target.closest('[data-rm]');
      if (f) return open(f.dataset.f);
      if (rm) { if (files.length < 2) return; var x = files.find(function (a) { return a.id === rm.dataset.rm; }); if (!confirm('Удалить файл «' + x.name + '» из этого браузера?')) return; files = files.filter(function (a) { return a !== x; }); set('nox.code.files', files); return open(cur === x.id ? files[0].id : cur); }
      if (e.target.closest('[data-add]')) { var i = left.querySelector('[data-new]'), n = i.value.trim(); if (!n) { i.focus(); i.placeholder = 'введите имя файла'; return; } var nf = { id: uid(), name: n, text: '' }; files.push(nf); set('nox.code.files', files); return open(nf.id); }
      if (e.target.closest('[data-dl]')) dl(file().name, ed.getValue());
    };
    left.onchange = function (e) { var f = e.target.files && e.target.files[0]; if (!f) return; if (f.size > 1048576) { alert('Файл больше 1 МБ'); return; } f.text().then(function (text) { var nf = { id: uid(), name: f.name, text: text }; files.push(nf); set('nox.code.files', files); open(nf.id); }); };
    right.onclick = function (e) {
      var l = e.target.closest('[data-ln]'), b = e.target.closest('[data-back]');
      if (l) { ed.revealLineInCenter(+l.dataset.ln); ed.setPosition({ lineNumber: +l.dataset.ln, column: 1 }); ed.focus(); }
      if (e.target.closest('[data-snap]')) { var text = ed.getValue(), name = file().name; sha(text).then(function (h) { receipts.unshift({ id: uid(), ts: Date.now(), name: name, sha: h || 'нет', text: text }); receipts = receipts.slice(0, 20); set('nox.code.receipts', receipts); drawR(); }); }
      if (b) { var r = receipts.find(function (a) { return a.id === b.dataset.back; }); if (r) { ed.executeEdits('receipt', [{ range: ed.getModel().getFullModelRange(), text: r.text }]); } }
    };
    open(cur);
  });

  /* ---------- Диаграммы: палитра фигур слева, сохранённые схемы и экспорт справа ---------- */
  if (app === 'diagrams') {
    var src = document.getElementById('src');
    var left = panel('l', 'Фигуры'), right = panel('r', 'Схемы');
    var SH = [['Блок', 'N["Блок"]'], ['Скруглённый', 'N("Шаг")'], ['Старт / конец', 'N(["Старт"])'], ['Решение', 'N{"Условие?"}'], ['База данных', 'N[("Данные")]'], ['Круг', 'N(("Узел"))'], ['Стрелка', 'A --> B'], ['Стрелка с подписью', 'A -->|да| B'], ['Пунктир', 'A -.-> B'], ['Группа', 'subgraph Группа\n    N["Внутри"]\n  end']];
    left.innerHTML = SH.map(function (s, i) { return '<button type="button" data-s="' + i + '">' + s[0] + '</button>'; }).join('') + '<h3>Заготовки</h3><button type="button" data-t="flow">Блок-схема</button><button type="button" data-t="seq">Последовательность</button>';
    var put = function (text) { src.value = text; src.dispatchEvent(new Event('input')); };
    left.onclick = function (e) {
      var s = e.target.closest('[data-s]'), t = e.target.closest('[data-t]');
      if (t) { if (src.value.trim() && !confirm('Заменить текущий код заготовкой?')) return; return put(t.dataset.t === 'flow' ? 'flowchart TD\n  A(["Старт"]) --> B["Действие"]\n  B --> C{"Готово?"}\n  C -->|да| D(["Конец"])\n  C -->|нет| B' : 'sequenceDiagram\n  Я->>NOX: вопрос\n  NOX-->>Я: ответ'); }
      if (!s) return; var used = (src.value.match(/\bN\d+\b/g) || []).map(function (x) { return +x.slice(1); }), id = 'N' + (Math.max.apply(null, [0].concat(used)) + 1);
      var line = SH[+s.dataset.s][1].replace(/(^|\s)N(?=[\[\(\{])/, '$1' + id), v = src.value.replace(/\s+$/, ''); if (!v) v = 'flowchart TD';
      if (/^\s*sequenceDiagram/.test(v)) return alert('Фигуры — для блок-схем (flowchart).');
      put(v + '\n  ' + line);
    };
    var saved = get('nox.diag.saved', []);
    var draw = function () { right.innerHTML = '<button type="button" data-save>Сохранить схему</button><button type="button" data-svg>Скачать SVG</button><button type="button" data-mmd>Скачать код</button>' + (saved.length ? '<ul>' + saved.map(function (x) { return '<li><button type="button" data-o="' + x.id + '">' + when(x.ts) + '<small>' + esc(x.text.split('\n').slice(0, 2).join(' ').slice(0, 40)) + '</small></button><button type="button" class="nxr-x" data-rm="' + x.id + '" aria-label="Удалить">×</button></li>'; }).join('') + '</ul>' : '<p>Сохранённых схем нет.</p>'); };
    right.onclick = function (e) {
      var o = e.target.closest('[data-o]'), rm = e.target.closest('[data-rm]');
      if (e.target.closest('[data-save]')) { if (!src.value.trim()) return src.focus(); saved.unshift({ id: uid(), ts: Date.now(), text: src.value }); saved = saved.slice(0, 30); set('nox.diag.saved', saved); draw(); }
      if (o) put(saved.find(function (x) { return x.id === o.dataset.o; }).text);
      if (rm) { saved = saved.filter(function (x) { return x.id !== rm.dataset.rm; }); set('nox.diag.saved', saved); draw(); }
      if (e.target.closest('[data-svg]')) { var svg = document.querySelector('#svg svg'); if (!svg) return alert('Схема ещё не построена.'); dl('diagram.svg', svg.outerHTML, 'image/svg+xml'); }
      if (e.target.closest('[data-mmd]')) { if (!src.value.trim()) return src.focus(); dl('diagram.mmd', src.value); }
    };
    var was = get('nox.diag.cur', ''); if (was && !src.value) put(was);
    src.addEventListener('input', function () { set('nox.diag.cur', src.value); });
    draw();
  }

  /* ---------- PDF: миниатюры слева, аннотации по страницам справа ---------- */
  if (app === 'pdf') ready(function (viewer) {
    var left = panel('l', 'Страницы'), right = panel('r', 'Заметки'), doc = null, key = '', page = 1, io = null;
    left.innerHTML = '<p>Откройте PDF — здесь появятся миниатюры.</p>';
    function notes() { return get('nox.pdf.notes.' + key, []); }
    function drawR() {
      if (!doc) { right.innerHTML = '<p>Нет открытого файла.</p>'; return; }
      var L = notes().sort(function (a, b) { return a.page - b.page || a.ts - b.ts; });
      right.innerHTML = '<p>Страница ' + page + '</p><textarea data-n rows="3" placeholder="Заметка к этой странице" aria-label="Заметка к странице"></textarea><button type="button" data-add>Добавить</button><button type="button" data-exp>Экспорт заметок</button>' + (L.length ? '<ul>' + L.map(function (n) { return '<li><button type="button" data-p="' + n.page + '">стр. ' + n.page + '<small>' + esc(n.text) + '</small></button><button type="button" class="nxr-x" data-rm="' + n.id + '" aria-label="Удалить">×</button></li>'; }).join('') + '</ul>' : '<p>Заметок нет. Файл не меняется: заметки лежат отдельно в браузере.</p>');
    }
    function mark() { left.querySelectorAll('[data-p]').forEach(function (b) { b.setAttribute('aria-current', String(+b.dataset.p === page)); }); }
    viewer.eventBus.on('pagechanging', function (e) { page = e.pageNumber; mark(); var t = right.querySelector('[data-n]'); if (!t || !t.value) drawR(); });
    window.addEventListener('nx:doc', function (e) {
      doc = e.detail.doc; key = e.detail.name + '|' + e.detail.size; page = 1; if (io) io.disconnect();
      left.innerHTML = Array.from({ length: doc.numPages }, function (_, i) { return '<button type="button" class="nxr-th" data-p="' + (i + 1) + '"><canvas width="0" height="0"></canvas><small>' + (i + 1) + '</small></button>'; }).join('');
      var d = doc; io = new IntersectionObserver(function (es) { es.forEach(function (en) { if (!en.isIntersecting || en.target.dataset.done || d !== doc) return; en.target.dataset.done = '1'; d.getPage(+en.target.dataset.p).then(function (pg) { var v = pg.getViewport({ scale: 1 }), s = 120 * Math.min(2, devicePixelRatio || 1) / v.width, vp = pg.getViewport({ scale: s }), c = en.target.querySelector('canvas'); c.width = vp.width; c.height = vp.height; pg.render({ canvasContext: c.getContext('2d'), viewport: vp }); }); }); }, { root: left.parentNode, rootMargin: '200px' });
      left.querySelectorAll('[data-p]').forEach(function (b) { io.observe(b); }); mark(); drawR();
    });
    var go = function (e) { var b = e.target.closest('[data-p]'); if (b && doc) { document.getElementById('out').hidden = true; viewer.currentPageNumber = +b.dataset.p; page = +b.dataset.p; mark(); } return b; };
    left.onclick = go;
    right.onclick = function (e) {
      var rm = e.target.closest('[data-rm]');
      if (e.target.closest('[data-add]')) { var t = right.querySelector('[data-n]'); if (!t.value.trim()) return t.focus(); var L = notes(); L.push({ id: uid(), page: page, text: t.value.trim(), ts: Date.now() }); set('nox.pdf.notes.' + key, L); drawR(); return; }
      if (rm) { set('nox.pdf.notes.' + key, notes().filter(function (n) { return n.id !== rm.dataset.rm; })); drawR(); return; }
      if (e.target.closest('[data-exp]')) { dl('pdf-notes.md', '# Заметки: ' + key.split('|')[0] + '\n\n' + notes().map(function (n) { return '- стр. ' + n.page + ': ' + n.text; }).join('\n'), 'text/markdown'); return; }
      if (go(e)) drawR();
    };
    drawR();
  });

  /* ---------- Читалка: библиотека обложек слева ---------- */
  if (app === 'reader') ready(function (api) {
    var left = panel('l', 'Библиотека'), DB = null;
    var open = function () { return DB ? Promise.resolve(DB) : new Promise(function (ok, no) { var r = indexedDB.open('nox-reader', 1); r.onupgradeneeded = function () { r.result.createObjectStore('books', { keyPath: 'id' }); }; r.onsuccess = function () { DB = r.result; ok(DB); }; r.onerror = function () { no(r.error); }; }); };
    var req = function (mode, f) { return open().then(function (d) { return new Promise(function (ok, no) { var r = f(d.transaction('books', mode).objectStore('books')); r.onsuccess = function () { ok(r.result); }; r.onerror = function () { no(r.error); }; }); }); };
    function draw() {
      req('readonly', function (s) { return s.getAll(); }).then(function (L) {
        L.sort(function (a, b) { return b.ts - a.ts; });
        left.innerHTML = L.length ? L.map(function (b) { return '<div class="nxr-bk"><button type="button" data-o="' + b.id + '">' + (b.cover ? '<img src="' + b.cover + '" alt="">' : '<span class="nxr-nc">' + esc(b.title.slice(0, 40)) + '</span>') + '<small>' + esc(b.title) + '</small></button><button type="button" class="nxr-x" data-rm="' + b.id + '" aria-label="Убрать из библиотеки">×</button></div>'; }).join('') : '<p>Пусто. Открытые EPUB остаются здесь, на этом устройстве.</p>';
      }).catch(function () { left.innerHTML = '<p>Нет данных: хранилище браузера недоступно.</p>'; });
    }
    window.addEventListener('nx:book', function (e) {
      var d = e.detail; if (d.fromLib || d.size > 30 * 1048576) return;
      var id = d.name + '|' + d.size, rec = { id: id, ts: Date.now(), title: d.name.replace(/\.epub$/i, ''), cover: '', data: d.data };
      d.book.loaded.metadata.then(function (m) { if (m.title) rec.title = m.title; return d.book.coverUrl(); }).then(function (u) { return u ? fetch(u).then(function (r) { return r.blob(); }).then(function (bl) { return createImageBitmap(bl); }).then(function (bm) { var c = document.createElement('canvas'); c.width = 160; c.height = Math.round(160 * bm.height / bm.width); c.getContext('2d').drawImage(bm, 0, 0, c.width, c.height); rec.cover = c.toDataURL('image/jpeg', .8); }) : null; }).catch(function () {}).then(function () { return req('readwrite', function (s) { return s.put(rec); }); }).then(draw).catch(function () {});
    });
    left.onclick = function (e) {
      var o = e.target.closest('[data-o]'), rm = e.target.closest('[data-rm]');
      if (o) req('readonly', function (s) { return s.get(o.dataset.o); }).then(function (b) { if (b) api.openBuffer(b.data.slice(0), b.title); });
      if (rm && confirm('Убрать книгу из библиотеки этого браузера?')) req('readwrite', function (s) { return s.delete(rm.dataset.rm); }).then(draw);
    };
    draw();
  });

  /* ---------- Документы: список слева, версии и экспорт справа ---------- */
  if (app === 'docs') ready(function (ed) {
    var left = panel('l', 'Документы'), right = panel('r', 'Версии и экспорт');
    var docs = get('nox.appdocs', []), cur = get('nox.appdocs.cur', '');
    var doc = function () { return docs.find(function (d) { return d.id === cur; }); };
    var title = function () { var t = ed.getText().trim().split('\n')[0]; return t ? t.slice(0, 40) : 'Без названия'; };
    if (!doc()) { if (!docs.length) docs.push({ id: uid(), html: ed.getHTML(), title: 'Без названия', ts: Date.now(), v: [] }); cur = docs[0].id; }
    var drawL = function () { left.innerHTML = '<button type="button" data-new>Новый документ</button><ul>' + docs.map(function (d) { return '<li><button type="button" data-d="' + d.id + '" aria-pressed="' + (d.id === cur) + '">' + esc(d.title) + '<small>' + when(d.ts) + '</small></button><button type="button" class="nxr-x" data-rm="' + d.id + '" aria-label="Удалить">×</button></li>'; }).join('') + '</ul>'; };
    var drawR = function () { var v = doc().v || []; right.innerHTML = '<button type="button" data-ver>Сохранить версию</button>' + (v.length ? '<ul>' + v.map(function (x, i) { return '<li><button type="button" data-back="' + i + '" title="Вернуть">' + when(x.ts) + '<small>' + x.len + ' симв.</small></button></li>'; }).join('') + '</ul>' : '<p>Версий нет.</p>') + '<h3>Экспорт</h3><button type="button" data-x="html">HTML</button><button type="button" data-x="txt">Текст</button><button type="button" data-x="json">JSON</button><button type="button" data-x="print">Печать / PDF</button>'; };
    var load = function (id) { cur = id; set('nox.appdocs.cur', cur); ed.commands.setContent(doc().html || '<p></p>', false); drawL(); drawR(); };
    var t; ed.on('update', function () { var d = doc(); d.html = ed.getHTML(); d.title = title(); d.ts = Date.now(); clearTimeout(t); t = setTimeout(function () { set('nox.appdocs', docs); drawL(); }, 500); });
    addEventListener('pagehide', function () { set('nox.appdocs', docs); });
    left.onclick = function (e) {
      var d = e.target.closest('[data-d]'), rm = e.target.closest('[data-rm]');
      if (e.target.closest('[data-new]')) { var n = { id: uid(), html: '<p></p>', title: 'Без названия', ts: Date.now(), v: [] }; docs.unshift(n); set('nox.appdocs', docs); load(n.id); }
      else if (d) load(d.dataset.d);
      else if (rm && docs.length > 1 && confirm('Удалить документ из этого браузера?')) { docs = docs.filter(function (x) { return x.id !== rm.dataset.rm; }); set('nox.appdocs', docs); load(doc() ? cur : docs[0].id); }
    };
    right.onclick = function (e) {
      var b = e.target.closest('[data-back]'), x = e.target.closest('[data-x]'), d = doc();
      if (e.target.closest('[data-ver]')) { d.v = [{ ts: Date.now(), html: ed.getHTML(), len: ed.getText().length }].concat(d.v || []).slice(0, 15); set('nox.appdocs', docs); drawR(); }
      if (b) { ed.commands.setContent(d.v[+b.dataset.back].html, true); }
      if (x) { var k = x.dataset.x; if (k === 'print') print(); else if (k === 'html') dl('document.html', '<!DOCTYPE html><meta charset="utf-8">' + ed.getHTML(), 'text/html'); else if (k === 'txt') dl('document.txt', ed.getText()); else dl('document.json', JSON.stringify(ed.getJSON(), null, 1), 'application/json'); }
    };
    load(cur);
  });

  /* ---------- Презентации: миниатюры слайдов слева ---------- */
  if (app === 'presentations') ready(function (deck) {
    var left = panel('l', 'Слайды'), src = document.getElementById('src');
    var parts = function () { return src.value.split(/^---\s*$/m).map(function (s) { return s.replace(/^\n+|\n+$/g, ''); }); };
    var put = function (p, i) { src.value = p.join('\n\n---\n\n'); src.dispatchEvent(new Event('input')); if (i != null) deck.slide(i); draw(); };
    function draw() {
      var p = parts(), h = deck.getIndices().h || 0, empty = !src.value.trim();
      left.innerHTML = (empty ? '<p>Слайдов нет.</p>' : p.map(function (t, i) { var s = document.querySelectorAll('.slides > section')[i]; return '<button type="button" class="nxr-sl" data-i="' + i + '" aria-current="' + (i === h) + '"><span>' + (s ? s.innerHTML : esc(t)) + '</span><small>' + (i + 1) + '</small></button>'; }).join('')) + '<button type="button" data-add>+ Слайд</button>' + (empty ? '' : '<button type="button" data-up>Текущий выше</button><button type="button" data-down>Текущий ниже</button><button type="button" data-del>Удалить текущий</button>');
      left.querySelectorAll('.nxr-sl span [id]').forEach(function (n) { n.removeAttribute('id'); });
    }
    var t; src.addEventListener('input', function () { clearTimeout(t); t = setTimeout(draw, 250); }); deck.on('slidechanged', draw);
    left.onclick = function (e) {
      var s = e.target.closest('[data-i]'), p = parts(), h = deck.getIndices().h || 0;
      if (s) { deck.slide(+s.dataset.i); return draw(); }
      if (e.target.closest('[data-add]')) { if (!src.value.trim()) return put(['# Новый слайд'], 0); p.splice(h + 1, 0, '# Новый слайд'); return put(p, h + 1); }
      var move = function (d) { var j = h + d; if (j < 0 || j >= p.length) return; var x = p[h]; p[h] = p[j]; p[j] = x; put(p, j); };
      if (e.target.closest('[data-up]')) move(-1);
      if (e.target.closest('[data-down]')) move(1);
      if (e.target.closest('[data-del]')) { var old = src.value; if (!confirm('Удалить слайд ' + (h + 1) + '?')) return; p.splice(h, 1); put(p, Math.max(0, h - 1)); void old; }
    };
    draw();
  });

  /* ---------- Календарь: события сохраняются, мини-график загрузки ---------- */
  if (app === 'calendar') ready(function (cal) {
    var right = panel('r', 'Загрузка');
    var store = get('nox.cal.events', []);
    store.forEach(function (e) { cal.addEvent(e); });
    var ymd = function (d) { var z = function (n) { return String(n).padStart(2, '0'); }; return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()); };
    var save = function () { set('nox.cal.events', cal.getEvents().map(function (e) { return { id: e.id, title: e.title, start: e.startStr, end: e.endStr || undefined, allDay: e.allDay }; })); draw(); };
    function draw() {
      var ev = cal.getEvents(), days = [], d0 = new Date(); d0.setHours(0, 0, 0, 0);
      for (var i = 0; i < 14; i++) { var a = new Date(d0); a.setDate(a.getDate() + i); var b = new Date(a); b.setDate(b.getDate() + 1); days.push({ d: a, n: ev.filter(function (e) { var end = e.end || new Date(+e.start + (e.allDay ? 864e5 : 36e5)); return e.start < b && end > a; }).length }); }
      var max = Math.max.apply(null, days.map(function (x) { return x.n; }).concat([1])), total = days.reduce(function (s, x) { return s + x.n; }, 0);
      var next = ev.filter(function (e) { return e.start >= d0; }).sort(function (a, b) { return a.start - b.start; }).slice(0, 6);
      right.innerHTML = '<h3>14 дней вперёд</h3><div class="nxr-load" role="img" aria-label="Событий за 14 дней: ' + total + '">' + days.map(function (x) { return '<i style="--h:' + (x.n / max * 100) + '%" title="' + x.d.toLocaleDateString('ru-RU') + ': ' + x.n + '"><span>' + x.d.getDate() + '</span></i>'; }).join('') + '</div>' + (total ? '' : '<p>Нет данных: событий нет.</p>') + '<button type="button" data-add>Новое событие</button><h3>Ближайшие</h3>' + (next.length ? '<ul>' + next.map(function (e) { return '<li><button type="button" data-go="' + ymd(e.start) + '">' + e.start.toLocaleDateString('ru-RU') + '<small>' + esc(e.title) + '</small></button><button type="button" class="nxr-x" data-rm="' + esc(e.id) + '" aria-label="Удалить">×</button></li>'; }).join('') + '</ul>' : '<p>Пусто.</p>');
    }
    var add = function (start, end, allDay) { var t = prompt('Название события'); if (!t || !t.trim()) return; cal.addEvent({ id: uid(), title: t.trim(), start: start, end: end, allDay: allDay }); save(); };
    cal.on('select', function (s) { add(s.start, s.end, s.allDay); cal.unselect(); });
    cal.on('eventDrop', save); cal.on('eventResize', save);
    cal.on('eventClick', function (i) { if (confirm('Удалить «' + i.event.title + '»?')) { i.event.remove(); save(); } });
    right.onclick = function (e) {
      var g = e.target.closest('[data-go]'), rm = e.target.closest('[data-rm]');
      if (g) cal.gotoDate(g.dataset.go);
      if (rm) { var ev = cal.getEventById(rm.dataset.rm); if (ev && confirm('Удалить «' + ev.title + '»?')) { ev.remove(); save(); } }
      if (e.target.closest('[data-add]')) add(new Date(new Date().setHours(0, 0, 0, 0)), null, true);
    };
    setTimeout(function () { cal.updateSize(); }, 60);
    draw();
  });
})();
