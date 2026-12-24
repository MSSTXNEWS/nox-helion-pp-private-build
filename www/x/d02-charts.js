/* D02 · адаптер графиков дашборда поверх готовой библиотеки ECharts (Apache-2.0, vendor/echarts/).
   Своя логика только здесь: подгрузка, перевод данных в опцию, пустое состояние «Нет данных», ресайз.
   Использование: <div class="d02-chart" data-d02="line"></div> + NOXd02.render(el, {labels:[...], series:[{name, data:[...]}]}).
   Без реальных данных (пустой/нечисловой набор) график не рисуется — показывается «Нет данных». */
(function () {
  'use strict';
  var ECHARTS_SRC = 'vendor/echarts/echarts.min.js';
  var loading = null;
  var live = new WeakMap(); // el -> {chart, ro}

  function ensure() {
    if (window.echarts) return Promise.resolve(window.echarts);
    if (loading) return loading;
    loading = (window.NOXneed
      ? window.NOXneed('echarts/echarts.min.js')
      : new Promise(function (res, rej) {
          var s = document.createElement('script');
          s.src = ECHARTS_SRC;
          s.onload = res;
          s.onerror = rej;
          document.head.appendChild(s);
        })
    ).then(function () { return window.echarts; }, function () { loading = null; return null; });
    return loading;
  }

  function numbers(arr) {
    return Array.isArray(arr) ? arr.map(function (v) { return typeof v === 'number' && isFinite(v) ? v : null; }) : [];
  }

  // Есть ли хоть одно реальное число
  function hasData(cfg) {
    if (cfg && cfg.kind === 'gauge') return typeof cfg.value === 'number' && isFinite(cfg.value);
    if (!cfg || !Array.isArray(cfg.series)) return false;
    return cfg.series.some(function (s) { return numbers(s.data).some(function (v) { return v !== null; }); });
  }

  function empty(el) {
    dispose(el);
    el.classList.add('d02-empty');
    el.replaceChildren();
    var p = document.createElement('p');
    p.className = 'd02-nodata';
    p.textContent = 'Нет данных';
    el.appendChild(p);
  }

  // Перевод в опцию ECharts: только стандартные поля, без своих рисовалок
  function toOption(kind, cfg) {
    var txt = getComputedStyle(document.body).color || '#222';
    var base = { backgroundColor: 'transparent', textStyle: { color: txt }, animation: true, tooltip: { trigger: kind === 'pie' ? 'item' : 'axis' } };
    if (kind === 'pie') {
      var s0 = cfg.series[0];
      return Object.assign(base, { series: [{ type: 'pie', radius: ['40%', '70%'], data: (cfg.labels || []).map(function (n, i) {
        return { name: String(n), value: numbers(s0.data)[i] };
      }).filter(function (d) { return d.value !== null; }) }] });
    }
    if (kind === 'gauge') {
      return Object.assign(base, { series: [{ type: 'gauge', progress: { show: true }, detail: { valueAnimation: true }, data: [{ value: cfg.value, name: cfg.name || '' }] }] });
    }
    var type = kind === 'bar' ? 'bar' : 'line';
    return Object.assign(base, {
      grid: { left: 40, right: 16, top: 24, bottom: 28, containLabel: true },
      legend: { show: cfg.series.length > 1, textStyle: { color: txt } },
      xAxis: { type: 'category', data: (cfg.labels || []).map(String), boundaryGap: type === 'bar' },
      yAxis: { type: 'value' },
      series: cfg.series.map(function (s) {
        return { name: String(s.name || ''), type: type, smooth: type === 'line', showSymbol: false, data: numbers(s.data) };
      })
    });
  }

  function dispose(el) {
    var rec = live.get(el);
    if (!rec) return;
    if (rec.ro) rec.ro.disconnect();
    if (rec.chart) rec.chart.dispose();
    live.delete(el);
  }

  // render(el, cfg): el.dataset.d02 задаёт вид (line | bar | pie | gauge), по умолчанию line
  function render(el, cfg) {
    if (!el) return Promise.resolve(false);
    var kind = el.dataset.d02 || (cfg && cfg.kind) || 'line';
    var data = Object.assign({ kind: kind }, cfg || {});
    el.classList.remove('d02-empty');
    if (!hasData(data)) { empty(el); return Promise.resolve(false); }
    return ensure().then(function (echarts) {
      if (!echarts) { empty(el); return false; }
      dispose(el);
      var chart = echarts.init(el);
      chart.setOption(toOption(kind, data));
      var ro = new ResizeObserver(function () { if (el.clientWidth && el.clientHeight) chart.resize(); });
      ro.observe(el);
      live.set(el, { chart: chart, ro: ro });
      return true;
    });
  }

  // Все контейнеры .d02-chart на странице; данные — из el.__d02 (объект cfg) либо data-d02-data (JSON)
  function scan(root) {
    (root || document).querySelectorAll('.d02-chart').forEach(function (el) {
      var cfg = el.__d02;
      if (!cfg && el.dataset.d02Data) { try { cfg = JSON.parse(el.dataset.d02Data); } catch (e) { cfg = null; } }
      render(el, cfg || null);
    });
  }

  window.NOXd02 = { render: render, scan: scan, dispose: dispose, hasData: hasData };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { scan(); });
})();
