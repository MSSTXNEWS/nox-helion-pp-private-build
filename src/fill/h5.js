/* h5 · HUD-панель на страницах виджетов, статуса и CPU/GPU.
   Только реальные локальные значения: часы, батарея, хранилище (оценка браузера), сеть,
   число ядер, FPS (замер кадров), память JS-кучи (Chrome), записи IndexedDB.
   Где данных нет — анимированное пустое кольцо с подписью «Нет данных». Чисел не выдумываем. */
if (!window.__h5) {
  window.__h5 = true;
  const ROUTES = /^(widgets|status|hw)(\/|$)/;
  const NS = 'http://www.w3.org/2000/svg';
  const $ = (root, s) => root.querySelector(s);
  const fmt = (n, d = 0) => Number.isFinite(n) ? n.toLocaleString('ru-RU', { maximumFractionDigits: d, minimumFractionDigits: d }) : '—';
  const gb = (b) => fmt(b / 1073741824, 1) + ' ГБ';

  const ringHtml = (k, label, unit = '') => `
    <div class="h5-ring" data-k="${k}">
      <svg viewBox="0 0 120 120" aria-hidden="true">
        <circle class="h5-trk" cx="60" cy="60" r="50" pathLength="100"/>
        <circle class="h5-tick" cx="60" cy="60" r="56" pathLength="100"/>
        <circle class="h5-val" cx="60" cy="60" r="50" pathLength="100" stroke-dasharray="0 100"/>
      </svg>
      <div class="h5-c"><b data-v>—</b><span>${unit}</span></div>
      <small>${label}</small>
      <em class="h5-na" hidden>Нет данных</em>
    </div>`;

  const markup = `
    <section class="h5" aria-label="Панель HUD (локальные данные)">
      <header class="h5-top">
        <div class="h5-clock">
          <div class="h5-time" data-k="time">--:--:--</div>
          <div class="h5-date" data-k="date"></div>
          <div class="h5-sub">ЛОКАЛЬНОЕ ВРЕМЯ · ЧАСЫ БРАУЗЕРА</div>
        </div>
        <div class="h5-chip" data-k="net">сеть: —</div>
      </header>
      <figure class="h5-panel h5-land">
        <figcaption>ЛАНДШАФТ · кадры и память этой вкладки <span data-k="landn">—</span></figcaption>
        <div class="h5-chart h5-chart-land" data-k="land" role="img" aria-label="График площадей: замеры кадров в секунду и JS-кучи"></div>
        <p class="h5-nodata" data-k="land-na">Нет данных</p>
      </figure>
      <div class="h5-duo">
        <figure class="h5-panel h5-globe">
          <figcaption>ГЛОБУС · часовой пояс браузера <span data-k="tz">—</span></figcaption>
          <div class="h5-chart h5-chart-globe" data-k="globe" role="img" aria-label="Глобус, повёрнутый к долготе часового пояса"></div>
          <p class="h5-nodata" data-k="globe-na" hidden>Нет данных</p>
          <div class="h5-geo"><span data-k="geo">Положение: Нет данных</span><button type="button" data-geo>Показать моё место</button></div>
        </figure>
        <figure class="h5-panel h5-radar">
          <figcaption>РАДАР · показатели из браузера, % <span data-k="radn">—</span></figcaption>
          <div class="h5-chart h5-chart-radar" data-k="radar" role="img" aria-label="Радар показателей браузера"></div>
          <p class="h5-nodata" data-k="radar-na">Нет данных</p>
          <p class="h5-note" data-k="radar-miss"></p>
        </figure>
      </div>
      <div class="h5-rings">
        ${ringHtml('sec', 'СЕКУНДЫ', 'с')}
        ${ringHtml('bat', 'БАТАРЕЯ', '%')}
        ${ringHtml('sto', 'ХРАНИЛИЩЕ · оценка', '%')}
        ${ringHtml('cores', 'ЯДЕР CPU', 'яд.')}
        ${ringHtml('heap', 'JS-КУЧА (Chrome)', '%')}
        ${ringHtml('fps', 'КАДРОВ/С', 'fps')}
        ${ringHtml('gpu', 'GPU · загрузка', '%')}
        ${ringHtml('cputemp', 'CPU · темп.', '°C')}
        ${ringHtml('vram', 'VRAM', 'ГБ')}
      </div>
      <div class="h5-row">
        <figure class="h5-panel h5-spark">
          <figcaption>FPS · замер кадров <span data-k="fpsnow">—</span></figcaption>
          <svg viewBox="0 0 300 90" preserveAspectRatio="none" aria-hidden="true">
            <g class="h5-grid"><line x1="0" y1="22" x2="300" y2="22"/><line x1="0" y1="45" x2="300" y2="45"/><line x1="0" y1="68" x2="300" y2="68"/></g>
            <polyline class="h5-line" data-k="fpsline" points=""/>
            <rect class="h5-scan" x="0" y="0" width="2" height="90"/>
          </svg>
        </figure>
        <figure class="h5-panel h5-bars">
          <figcaption>IndexedDB · записи по базам <span data-k="idbn">—</span></figcaption>
          <div class="h5-bar-wrap" data-k="idb"><p class="h5-na-line">Нет данных</p></div>
        </figure>
        <figure class="h5-panel h5-list">
          <figcaption>Это устройство · из браузера</figcaption>
          <dl>
            <dt>Ядра CPU</dt><dd data-k="l-cores">—</dd>
            <dt>Память (оценка)</dt><dd data-k="l-mem">—</dd>
            <dt>Экран</dt><dd data-k="l-scr">—</dd>
            <dt>Сеть</dt><dd data-k="l-conn">—</dd>
            <dt>Хранилище</dt><dd data-k="l-sto">—</dd>
            <dt>Кадров/с</dt><dd data-k="l-fps">—</dd>
          </dl>
        </figure>
      </div>
    </section>`;

  let root = null, hist = [], frames = 0, last = performance.now(), fpsVal = null;
  // реальные замеры для графиков: [время, fps, % кучи]; копятся с загрузки вкладки
  const samples = [], radarVals = { sto: null, bat: null };
  let charts = [], globe = null, spin = 0, built = null, geo = null;
  const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const AMB = '#e0a04a', AMB_HI = '#f3c77a', DIM = '#9a8b74', LINE = '#3d3a36', INK = '#f1e6d2', RED = '#c2543a';
  const MONO = 'ui-monospace, Menlo, monospace';
  const script = (src) => new Promise((ok, no) => { const e = document.createElement('script'); e.src = src; e.onload = ok; e.onerror = () => { e.remove(); no(new Error(src)); }; document.head.append(e); });
  let libs = {};
  const lib = (key, src) => libs[key] ||= (window[key] ? Promise.resolve(window[key]) : script(src).then(() => window[key]));
  const na = (k, show, text) => { const e = root && $(root, `[data-k="${k}-na"]`); if (e) { e.hidden = !show; if (text) e.textContent = text; } const c = root && $(root, `[data-k="${k}"]`); if (c) c.classList.toggle('h5-off', show); };
  const heapPct = () => { const m = performance.memory; return m?.jsHeapSizeLimit ? m.usedJSHeapSize / m.jsHeapSizeLimit * 100 : null; };

  const radarAxes = () => {
    const c = navigator.connection, h = heapPct();
    return [
      ['Кадры / пик', fpsVal == null ? null : fpsVal / Math.max(60, ...hist) * 100],
      ['Хранилище', radarVals.sto],
      ['JS-куча', h],
      ['Батарея', radarVals.bat],
      ['Канал / 10 Мбит', Number.isFinite(c?.downlink) && navigator.onLine ? Math.min(100, c.downlink * 10) : null],
      ['Память / 8 ГБ', navigator.deviceMemory ? Math.min(100, navigator.deviceMemory / 8 * 100) : null]
    ];
  };

  const draw = () => {
    if (!built) return;
    const { land, radar } = built;
    if (land) {
      const ok = samples.length >= 2;
      na('land', !ok, ok ? '' : 'Нет данных · идёт первый замер');
      if (ok) {
        const hasHeap = samples.some((v) => v[2] != null);
        land.setOption({ series: [{ data: samples.map((v) => [v[0], v[1]]) }, { data: hasHeap ? samples.map((v) => [v[0], v[2] == null ? null : +v[2].toFixed(2)]) : [] }] });
        set('landn', `${samples.length} замеров${hasHeap ? '' : ' · JS-куча: Нет данных'}`);
      }
    }
    if (radar) {
      const all = radarAxes(), have = all.filter((a) => a[1] != null), miss = all.filter((a) => a[1] == null).map((a) => a[0]);
      const ok = have.length >= 3;
      na('radar', !ok);
      set('radn', `${have.length} из ${all.length}`);
      set('radar-miss', miss.length ? `Нет данных: ${miss.join(', ')}` : '');
      if (ok) radar.setOption({ radar: { indicator: have.map((a) => ({ name: `${a[0]}\n${fmt(a[1], a[1] < 10 ? 1 : 0)}%`, max: 100 })) }, series: [{ data: [{ value: have.map((a) => +a[1].toFixed(1)) }] }] });
    }
  };

  const buildCharts = async (host) => {
    let ec;
    try { ec = await lib('echarts', './vendor/echarts/echarts.min.js'); } catch { na('land', true); na('radar', true); return; }
    if (root !== host || !host.isConnected) return;
    const land = ec.init($(host, '[data-k="land"]'), null, { renderer: 'canvas' });
    const radar = ec.init($(host, '[data-k="radar"]'), null, { renderer: 'canvas' });
    const area = (c, top) => ({ type: 'line', smooth: 0.35, showSymbol: false, lineStyle: { color: c, width: 2 }, itemStyle: { color: c }, areaStyle: { color: new ec.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: top }, { offset: 1, color: 'rgba(20,16,12,0)' }]) } });
    const axis = { axisLabel: { color: DIM, fontSize: 10, fontFamily: MONO, hideOverlap: true }, splitLine: { lineStyle: { color: LINE } }, axisLine: { lineStyle: { color: LINE } } };
    land.setOption({
      animation: !still(), animationDurationUpdate: 700, grid: { left: 36, right: 40, top: 30, bottom: 24 },
      legend: { top: 0, right: 0, textStyle: { color: DIM, fontSize: 10, fontFamily: MONO } },
      tooltip: { trigger: 'axis', backgroundColor: '#1b1612', borderColor: AMB, textStyle: { color: INK, fontSize: 11 } },
      xAxis: { type: 'time', ...axis, splitLine: { show: false } },
      yAxis: [{ type: 'value', min: 0, ...axis }, { type: 'value', min: 0, scale: true, ...axis, splitLine: { show: false }, axisLabel: { ...axis.axisLabel, formatter: '{value}%' } }],
      series: [{ name: 'кадров/с', ...area(AMB, 'rgba(224,160,74,.55)') }, { name: 'JS-куча, %', yAxisIndex: 1, ...area(RED, 'rgba(194,84,58,.45)') }]
    });
    radar.setOption({
      animation: !still(),
      radar: { indicator: [{ name: '', max: 100 }, { name: '', max: 100 }, { name: '', max: 100 }], radius: '62%', axisName: { color: DIM, fontSize: 10, fontFamily: MONO }, splitLine: { lineStyle: { color: LINE } }, splitArea: { areaStyle: { color: ['rgba(224,160,74,.03)', 'rgba(224,160,74,.09)'] } }, axisLine: { lineStyle: { color: LINE } } },
      series: [{ type: 'radar', symbolSize: 5, lineStyle: { color: AMB, width: 2 }, itemStyle: { color: AMB_HI }, areaStyle: { color: 'rgba(224,160,74,.32)' }, data: [] }]
    });
    charts = [land, radar];
    built = { land, radar };
    draw();
  };

  const tzOffsetH = () => -new Date().getTimezoneOffset() / 60;
  const showGeo = () => {
    if (!geo) return;
    set('geo', `Положение: ${fmt(geo.lat, 1)}°, ${fmt(geo.lng, 1)}° (геолокация браузера)`);
    const b = root && $(root, '[data-geo]'); if (b) b.hidden = true;
    if (globe) { globe.pointsData([geo]).ringsData(still() ? [] : [geo]); globe.pointOfView({ lat: geo.lat, lng: geo.lng, altitude: 2 }, still() ? 0 : 900); }
  };
  const askGeo = () => {
    if (!navigator.geolocation) { set('geo', 'Положение: Нет данных (браузер не даёт)'); return; }
    set('geo', 'Положение: запрос…');
    navigator.geolocation.getCurrentPosition((p) => { geo = { lat: p.coords.latitude, lng: p.coords.longitude }; showGeo(); }, () => set('geo', 'Положение: Нет данных (доступ не дан)'), { timeout: 8000, maximumAge: 6e5 });
  };

  const buildGlobe = async (host) => {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone, off = tzOffsetH();
    set('tz', `${tz || 'Нет данных'} · UTC${off >= 0 ? '+' : ''}${fmt(off, off % 1 ? 1 : 0)}`);
    try {
      const [Globe, topo, world] = await Promise.all([
        lib('Globe', './vendor/globe/globe.gl.min.js'),
        import('../../vendor/world/topojson.bundle.js'),
        fetch('./vendor/world/countries-110m.json').then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      ]);
      const box = root === host && $(host, '[data-k="globe"]'); if (!box || !host.isConnected) return;
      const g = new Globe(box, { animateIn: false, rendererConfig: { antialias: true, alpha: true } });
      g.width(box.clientWidth).height(box.clientHeight).backgroundColor('rgba(0,0,0,0)').showAtmosphere(true).atmosphereColor(AMB).atmosphereAltitude(0.12).showGraticules(true)
        .polygonsData(topo.feature(world, world.objects.countries).features.filter((f) => f.id !== '010')).polygonCapColor(() => 'rgba(224,160,74,.55)').polygonSideColor(() => 'rgba(0,0,0,0)').polygonStrokeColor(() => AMB_HI).polygonAltitude(0.008).polygonsTransitionDuration(0)
        .pointColor(() => '#ff6a3d').pointAltitude(0.12).pointRadius(1.1).ringColor(() => '#f3c77a').ringMaxRadius(7).ringPropagationSpeed(2).ringRepeatPeriod(1200);
      const mat = g.globeMaterial(); mat.color.set('#1d1915'); mat.emissive?.set('#120e0a');
      g.pointOfView({ lat: 25, lng: off * 15, altitude: 2 }, 0);
      const ctl = g.controls(); ctl.enableZoom = false; ctl.autoRotate = !still(); ctl.autoRotateSpeed = 0.5;
      g.renderer().setPixelRatio(Math.min(1.5, devicePixelRatio));
      globe = g;
      if (geo) showGeo();
      else navigator.permissions?.query({ name: 'geolocation' }).then((p) => { if (p.state === 'granted' && root === host) askGeo(); }).catch(() => {});
    } catch (e) { console.warn('h5 globe', e); na('globe', true, 'Нет данных · 3D недоступно в этом браузере'); }
  };

  const destroy = () => {
    charts.forEach((c) => c.dispose()); charts = []; built = null;
    try { globe?._destructor(); globe?.renderer().dispose(); globe?.renderer().forceContextLoss(); } catch { /* уже освобождено */ }
    globe = null; clearTimeout(spin);
  };
  const resize = () => {
    charts.forEach((c) => c.resize());
    const box = root && $(root, '[data-k="globe"]'); if (globe && box?.clientWidth) globe.width(box.clientWidth).height(box.clientHeight);
  };
  addEventListener('resize', resize);
  const set = (k, v) => { const e = root && $(root, `[data-k="${k}"]`); if (e) e.textContent = v; };
  const ring = (k, pct) => {
    const r = root && root.querySelector(`.h5-ring[data-k="${k}"]`); if (!r) return;
    const empty = pct == null || !Number.isFinite(pct);
    r.classList.toggle('h5-empty', empty);
    r.querySelector('.h5-na').hidden = !empty;
    r.querySelector('.h5-val').setAttribute('stroke-dasharray', empty ? '0 100' : `${Math.max(0, Math.min(100, pct))} 100`);
    r.querySelector('[data-v]').textContent = empty ? '—' : fmt(pct, pct % 1 ? 1 : 0);
  };

  // FPS: замер кадров реальным rAF, без выдуманных значений
  const frame = (t) => {
    frames++;
    if (t - last >= 1000) {
      fpsVal = Math.round(frames * 1000 / (t - last)); frames = 0; last = t;
      hist.push(fpsVal); if (hist.length > 60) hist.shift();
      if (!document.hidden) { samples.push([Date.now(), fpsVal, heapPct()]); if (samples.length > 180) samples.shift(); }
    }
    requestAnimationFrame(frame);
  };

  const drawFps = () => {
    const peak = Math.max(60, ...hist);
    const pts = hist.map((v, i) => `${(i * 300 / 59).toFixed(1)},${(88 - (v / peak) * 80).toFixed(1)}`).join(' ');
    const line = root && root.querySelector('[data-k="fpsline"]'); if (line) line.setAttribute('points', pts);
    if (fpsVal != null) {
      ring('fps', Math.round(fpsVal / peak * 100));
      root.querySelector('.h5-ring[data-k="fps"] [data-v]').textContent = fmt(fpsVal);
      set('fpsnow', fmt(fpsVal) + ' fps'); set('l-fps', fmt(fpsVal));
    }
  };

  const tick = () => {
    if (!root || !root.isConnected) return;
    const d = new Date();
    const p = (n) => String(n).padStart(2, '0');
    set('time', `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`);
    set('date', d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', weekday: 'long' }));
    ring('sec', (d.getSeconds() + d.getMilliseconds() / 1000) / 60 * 100);
    root.querySelector('.h5-ring[data-k="sec"] [data-v]').textContent = String(d.getSeconds());
    drawFps();
    const c = navigator.connection;
    const online = navigator.onLine;
    set('net', `сеть: ${online ? 'онлайн' : 'офлайн'}${c?.effectiveType ? ' · ' + c.effectiveType : ''}`);
    set('l-conn', `${online ? 'онлайн' : 'офлайн'}${c?.effectiveType ? ', ' + c.effectiveType : ''}${Number.isFinite(c?.downlink) ? ', ' + fmt(c.downlink, 1) + ' Мбит/с' : ''}`);
    const hc = navigator.hardwareConcurrency;
    ring('cores', null);
    if (Number.isFinite(hc)) {
      const r = root.querySelector('.h5-ring[data-k="cores"]');
      r.classList.remove('h5-empty'); r.querySelector('.h5-na').hidden = true;
      r.querySelector('.h5-val').setAttribute('stroke-dasharray', `${(100 / hc - 1.6).toFixed(2)} 1.6`);
      r.querySelector('.h5-val').setAttribute('stroke-dashoffset', '0');
      r.querySelector('[data-v]').textContent = String(hc);
      set('l-cores', String(hc));
    }
    const pm = performance.memory;
    if (pm?.jsHeapSizeLimit) {
      ring('heap', pm.usedJSHeapSize / pm.jsHeapSizeLimit * 100);
      set('l-mem', `${gb(pm.usedJSHeapSize)} из ${gb(pm.jsHeapSizeLimit)} (куча JS)`);
    } else set('l-mem', navigator.deviceMemory ? `≈ ${navigator.deviceMemory} ГБ (браузер округляет)` : 'Нет данных');
    set('l-scr', `${screen.width}×${screen.height} · ${devicePixelRatio}×`);
    // Нет датчиков в браузере: GPU, температура CPU и VRAM остаются пустыми кольцами
    ring('gpu', null); ring('cputemp', null); ring('vram', null);
    draw();
  };

  const storage = async () => {
    try {
      const e = await navigator.storage?.estimate?.();
      if (!e?.quota) return;
      ring('sto', e.usage / e.quota * 100);
      radarVals.sto = e.usage / e.quota * 100;
      set('l-sto', `${gb(e.usage)} из ${gb(e.quota)} (оценка браузера)`);
    } catch { /* нет оценки — кольцо остаётся пустым */ }
  };

  const battery = async () => {
    if (!navigator.getBattery) return;
    try {
      const b = await navigator.getBattery();
      const upd = () => { radarVals.bat = b.level * 100; ring('bat', b.level * 100); };
      upd(); b.addEventListener('levelchange', upd);
      b.addEventListener('chargingchange', () => set('net', `сеть: ${navigator.onLine ? 'онлайн' : 'офлайн'} · ${b.charging ? 'заряжается' : 'от батареи'}`));
    } catch { /* батарея недоступна */ }
  };

  const countDb = (name) => new Promise((ok) => {
    const req = indexedDB.open(name);
    req.onerror = () => ok(null);
    req.onsuccess = () => {
      const db = req.result, stores = [...db.objectStoreNames];
      if (!stores.length) { db.close(); return ok(0); }
      let n = 0, left = stores.length;
      const tx = db.transaction(stores, 'readonly');
      stores.forEach((s) => {
        const q = tx.objectStore(s).count();
        q.onsuccess = () => { n += q.result; if (--left === 0) { db.close(); ok(n); } };
        q.onerror = () => { if (--left === 0) { db.close(); ok(n); } };
      });
    };
  });

  const idb = async () => {
    const box = root && root.querySelector('[data-k="idb"]'); if (!box) return;
    if (!indexedDB?.databases) { box.innerHTML = '<p class="h5-na-line">Нет данных</p>'; set('idbn', '—'); return; }
    const list = (await indexedDB.databases()).filter((d) => d.name).slice(0, 10);
    if (!list.length) { box.innerHTML = '<p class="h5-na-line">Баз нет</p>'; set('idbn', '0'); return; }
    const rows = [];
    for (const d of list) rows.push({ name: d.name, n: await countDb(d.name) });
    const max = Math.max(1, ...rows.map((r) => r.n ?? 0));
    const total = rows.reduce((a, r) => a + (r.n ?? 0), 0);
    box.textContent = '';
    rows.forEach((r) => {
      const row = document.createElement('div'); row.className = 'h5-bar';
      const lab = document.createElement('span'); lab.textContent = r.name;
      const bar = document.createElement('i'); bar.style.setProperty('--h', r.n == null ? '0%' : `${(r.n / max * 100).toFixed(1)}%`);
      const val = document.createElement('b'); val.textContent = r.n == null ? 'н/д' : fmt(r.n);
      row.append(lab, bar, val); box.append(row);
    });
    set('idbn', `${fmt(total)} всего`);
  };

  const mount = () => {
    const view = document.getElementById('view');
    if (!view) return;
    const key = location.hash.replace(/^#\/?/, '').split('?')[0];
    const on = ROUTES.test(key);
    if (!on) { destroy(); root?.remove(); root = null; return; }
    if (root && view.contains(root)) return;
    destroy();
    view.insertAdjacentHTML('afterbegin', markup);
    root = view.querySelector('.h5');
    $(root, '[data-geo]').addEventListener('click', askGeo);
    tick(); storage(); battery(); idb();
    buildCharts(root); buildGlobe(root);
  };

  requestAnimationFrame(frame);
  setInterval(tick, 1000);
  setInterval(() => { storage(); idb(); }, 20000);
  addEventListener('hashchange', mount);
  document.addEventListener('nox:route-ready', mount);
  // роутер перерисовывает #view: возвращаем панель, если её стёрли
  new MutationObserver(() => { if (!root || !root.isConnected) mount(); })
    .observe(document.body, { childList: true, subtree: true });
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', mount); else mount();
}
