/* Крошечное хранилище «ключ → значение» для рисунков и досок студий (они больше, чем вмещает localStorage). */
(function (w) {
  var db = new Promise(function (ok, no) { var r = indexedDB.open('nox-studio', 1); r.onupgradeneeded = function () { r.result.createObjectStore('s'); }; r.onsuccess = function () { ok(r.result); }; r.onerror = function () { no(r.error); }; });
  var tx = function (mode, fn) { return db.then(function (d) { return new Promise(function (ok, no) { var t = d.transaction('s', mode), q = fn(t.objectStore('s')); t.oncomplete = function () { ok(q.result); }; t.onerror = function () { no(t.error); }; }); }).catch(function () { return undefined; }); };
  w.noxKv = { get: function (k) { return tx('readonly', function (s) { return s.get(k); }); }, set: function (k, v) { return tx('readwrite', function (s) { return s.put(v, k); }); } };
})(window);
