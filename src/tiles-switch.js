/* Выбор вида плиток <nox-market>: solid · warm · glass · touch.
   Внутренние значения (совместимы с DSN/ветками): vk=solid, dodo=warm, fluent=glass, mobile=touch.
   Вариант пишется ОДИН раз в <html data-tiles="…">; CSS (src/tiles-variants.css) выбирает вид по этому атрибуту,
   поэтому <nox-market>, создаваемый позже роутером, получает вид без MutationObserver и без перезапуска.
   Источники выбора по приоритету: ?tiles=… в адресе → localStorage → по умолчанию solid.
   Переключатель виден ТОЛЬКО если есть контейнер #nzSwitchHost (Настройки) или ?tiles=… в адресе.
   В продукте по умолчанию переключателя нет (DSN-002). Не использует .nz-grid. */
(function () {
  'use strict';
  var KEY = 'nox.tiles.variant';
  var VARIANTS = [
    { v: 'vk', label: 'solid' },
    { v: 'dodo', label: 'warm' },
    { v: 'fluent', label: 'glass' },
    { v: 'mobile', label: 'touch' }
  ];
  var IDS = VARIANTS.map(function (x) { return x.v; });
  var LABEL = {};
  VARIANTS.forEach(function (x) { LABEL[x.v] = x.label; });
  var live = null;

  function fromUrl() {
    try {
      var q = new URLSearchParams(location.search).get('tiles');
      return IDS.indexOf(q) > -1 ? q : null;
    } catch (e) { return null; }
  }
  function fromStore() {
    try {
      var s = localStorage.getItem(KEY);
      return IDS.indexOf(s) > -1 ? s : null;
    } catch (e) { return null; }
  }
  function current() { return fromUrl() || fromStore() || 'vk'; }

  function paint(v) {
    document.documentElement.setAttribute('data-tiles', v);
    var mk = document.querySelectorAll('nox-market');
    for (var k = 0; k < mk.length; k++) mk[k].setAttribute('data-variant', v);
    var btns = document.querySelectorAll('.nz-switch button[data-v]');
    for (var i = 0; i < btns.length; i++) {
      var on = btns[i].getAttribute('data-v') === v;
      btns[i].setAttribute('aria-checked', String(on));
      btns[i].setAttribute('tabindex', on ? '0' : '-1');
    }
  }

  function set(v, announce) {
    if (IDS.indexOf(v) < 0) return;
    try { localStorage.setItem(KEY, v); } catch (e) { /* приватный режим: вариант живёт до перезагрузки */ }
    paint(v);
    if (announce && live) live.textContent = 'Вид плиток: ' + LABEL[v];
  }

  function onKey(e) {
    var t = e.target;
    if (!t || t.tagName !== 'BUTTON' || !t.getAttribute('data-v')) return;
    var bs = [].slice.call(e.currentTarget.querySelectorAll('button[data-v]'));
    var n = bs.length, i = bs.indexOf(t), j;
    switch (e.key) {
      case 'ArrowRight': case 'ArrowDown': j = (i + 1) % n; break;
      case 'ArrowLeft': case 'ArrowUp': j = (i - 1 + n) % n; break;
      case 'Home': j = 0; break;
      case 'End': j = n - 1; break;
      default: return;
    }
    e.preventDefault();
    bs[j].focus();
    set(bs[j].getAttribute('data-v'), true);
  }

  function build(host) {
    var group = document.createElement('div');
    group.className = 'nz-switch';
    group.setAttribute('role', 'radiogroup');
    group.setAttribute('aria-label', 'Вид плиток');
    VARIANTS.forEach(function (x) {
      var b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('role', 'radio');
      b.setAttribute('data-v', x.v);
      b.textContent = x.label;
      b.addEventListener('click', function () { set(x.v, true); });
      group.appendChild(b);
    });
    group.addEventListener('keydown', onKey);
    var l = document.createElement('div');
    l.className = 'nz-switch-live';
    l.setAttribute('role', 'status');
    l.setAttribute('aria-live', 'polite');
    l.setAttribute('aria-atomic', 'true');
    host.appendChild(group);
    host.appendChild(l);
    live = l;
  }

  function mount() {
    var host = document.getElementById('nzSwitchHost');
    var forced = fromUrl() !== null;
    if (host && !host.querySelector('.nz-switch')) build(host);
    else if (!host && forced && !document.querySelector('.nz-switch')) build(document.body);
    if (document.querySelector('.nz-switch-live')) live = document.querySelector('.nz-switch-live');
    paint(current());
  }

  /* вариант применяется сразу (даже без переключателя) */
  paint(current());
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();

  window.noxTiles = { set: function (v) { set(v, true); }, get: current, variants: IDS.slice() };
})();
