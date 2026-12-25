/* Колонка 5: музыка (media-chrome, MIT), курсы (ЦБ РФ, CoinGecko), нефть (виджет TradingView), погода (Open-Meteo). Нет источника → «нет данных». */
import '../vendor/media-chrome/media-chrome.iife.js';
const card = (t, html) => { const s = document.createElement('section'); s.className = 'rzw'; s.innerHTML = `<header><b>${t}</b></header><div class="rzw-b">${html}</div>`; return s; };
const j = async (u) => { const r = await fetch(u, { cache: 'no-store' }); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); };
const f = (n, d = 2) => Number.isFinite(n) ? n.toLocaleString('ru-RU', { maximumFractionDigits: d }) : 'нет данных';
export function mount(col) {
  if (!col || col.querySelector('#rzMus')) return;
  const mus = card('Музыка', '<label class="rzc rz-file">Выбрать музыку<input hidden type="file" id="rzMus" accept="audio/*" multiple aria-label="Выбрать музыку"></label><media-controller audio style="width:100%"><audio slot="media" id="rzAu"></audio><media-control-bar style="width:100%"><media-play-button></media-play-button><media-time-range></media-time-range><media-mute-button></media-mute-button></media-control-bar></media-controller><small id="rzTr" class="dim">выберите файлы</small>');
  const sym = [['FX_IDC:USDRUB', 'Доллар'], ['FX_IDC:EURRUB', 'Евро'], ['BITSTAMP:BTCUSD', 'Биткоин'], ['BITSTAMP:ETHUSD', 'Эфир'], ['COINBASE:SOLUSD', 'Солана'], ['OANDA:BCOUSD', 'Brent']];
  const cfg = { colorTheme: 'dark', isTransparent: true, showSymbolLogo: true, width: '100%', height: '100%', locale: 'ru', symbolsGroups: [{ name: 'Курсы', symbols: sym.map(([name, displayName]) => ({ name, displayName })) }] };
  const fx = card('Курсы и нефть', `<iframe class="rz-ext" title="Курсы (TradingView)" style="height:330px" allowtransparency="true" src="https://s.tradingview.com/embed-widget/market-quotes/?locale=ru#${encodeURIComponent(JSON.stringify(cfg))}"></iframe><small class="dim">Urals: нет данных</small>`);
  const wx = card('Погода', '<span id="rzWx">разрешите доступ к местоположению…</span>');
  col.prepend(wx, fx, mus);
  servers(col);
  const hl = card('Самопочинка 24/7', '<span id="rzHl">нет данных</span>'); col.querySelector('#rzG').closest('section').before(hl);
  const health = async () => { let h = null; try { h = await j('./health.json'); if (Date.now() / 1000 - h.ts > 200) h = null; } catch { h = null; }
    hl.querySelector('#rzHl').textContent = !h ? 'нет данных' : (h.bad.length ? '⚠ ' + h.bad.join('; ') : '● всё отвечает · чат ' + (h.chat_s ?? '—') + ' с') + (h.fixed.length ? ' · ' + h.fixed.at(-1) : ''); };
  health(); setInterval(health, 20000);
  const au = mus.querySelector('#rzAu'), tr = mus.querySelector('#rzTr'); let list = [], i = 0;
  const play = (k) => { if (!list.length) return; i = k % list.length; au.src = URL.createObjectURL(list[i]); tr.textContent = list[i].name; au.play().catch(() => {}); };
  mus.querySelector('#rzMus').onchange = (e) => { list = [...e.target.files]; play(0); }; au.onended = () => play(i + 1);
  const box = wx.querySelector('#rzWx');
  const show = (lat, lon, name) => {
    box.innerHTML = `<span class="rz-city"></span><iframe class="rz-ext" title="Погода (Windy)" style="height:250px" src="https://embed.windy.com/embed.html?type=forecast&location=coordinates&detail=true&detailLat=${+lat}&detailLon=${+lon}&metricTemp=%C2%B0C&metricRain=mm&metricWind=m%2Fs"></iframe><button type="button" class="rz-chg">сменить город</button>`;
    box.querySelector('.rz-city').textContent = name; box.querySelector('.rz-chg').onclick = ask;
  };
  const ask = () => {
    box.innerHTML = '<form class="rz-form"><input class="rz-find" placeholder="Ваш город" aria-label="Город"><button class="rzc">OK</button></form>';
    box.querySelector('form').onsubmit = async (e) => { e.preventDefault(); const q = e.target.querySelector('input').value.trim(); if (!q) return;
      try { const g = (await j(`https://geocoding-api.open-meteo.com/v1/search?count=1&language=ru&name=${encodeURIComponent(q)}`)).results?.[0]; if (!g) { e.target.querySelector('input').value = ''; e.target.querySelector('input').placeholder = 'не найден'; return; }
        const v = { lat: g.latitude.toFixed(2), lon: g.longitude.toFixed(2), name: g.name.replace(/[<>&"]/g, '') }; try { localStorage.setItem('nox.city', JSON.stringify(v)); } catch { /* без памяти */ } show(v.lat, v.lon, v.name); } catch { box.textContent = 'нет данных'; } };
  };
  let saved = null; try { saved = JSON.parse(localStorage.getItem('nox.city')); } catch { /* нет */ }
  if (saved) show(saved.lat, saved.lon, saved.name);
  else if (navigator.geolocation) navigator.geolocation.getCurrentPosition((p) => show(p.coords.latitude.toFixed(2), p.coords.longitude.toFixed(2), 'Моё место'), ask, { timeout: 8000 });
  else ask();
}

/* спидометры: готовый ECharts gauge (Apache-2.0); данные — metrics.json с K1, без выдуманных значений */
function servers(col) {
  const box = card('Сервер NOX · отчёт', '<div id="rzG" class="rzg"></div><table class="rzt rz-rep"><tbody id="rzN"><tr><td>нет данных</td></tr></tbody></table>');
  const note = [...col.children].find((n) => n.querySelector('#ntHost')), rt = [...col.children].find((n) => n.querySelector('#rzFx')), w = [...col.children].find((n) => n.querySelector('#rzWx')); if (note) col.prepend(note); if (note && w) note.after(w); if (w && rt) w.after(rt); if (rt) rt.after(box); else col.append(box);
  const G = [['gpu', 'GPU %'], ['vramp', 'VRAM %'], ['cpu', 'CPU %'], ['ramp', 'ОЗУ %'], ['diskp', 'Диск %'], ['temp', 'GPU °C']];
  const sc = document.createElement('script'); sc.src = './vendor/echarts/echarts.min.js';
  sc.onload = () => {
    const ch = G.map(([k, t]) => { const d = document.createElement('div'); box.querySelector('#rzG').append(d); const c = window.echarts.init(d);
      c.setOption({ series: [{ type: 'gauge', radius: '98%', center: ['50%', '56%'], startAngle: 215, endAngle: -35, min: 0, max: 100, progress: { show: true, width: 4, itemStyle: { color: '#ff7a2f', shadowBlur: 8, shadowColor: '#ff7a2f' } }, axisLine: { lineStyle: { width: 4, color: [[1, 'rgba(255,190,150,.16)']] } }, axisTick: { distance: -9, length: 3, lineStyle: { color: '#c98a6a' } }, splitLine: { show: false }, axisLabel: { show: false }, pointer: { width: 3, length: '60%', itemStyle: { color: '#ffd2a8' } }, title: { offsetCenter: [0, '80%'], fontSize: 9, color: '#c9a898' }, detail: { offsetCenter: [0, '40%'], fontSize: 11, color: '#f3e3da', formatter: (v) => (v < 0 ? '—' : Math.round(v)) }, data: [{ value: -1, name: t }] }] }); return [k, t, c]; });
    new ResizeObserver(() => ch.forEach(([, , c]) => c.resize())).observe(box.querySelector('#rzG'));
    const tick = async () => {
      let m = null; try { m = await j('./metrics.json'); if (Date.now() / 1000 - m.ts > 30) m = null; } catch { m = null; }
      if (m) { m.vramp = 100 * m.vram / m.vram_t; m.ramp = 100 * m.ram / m.ram_t; m.diskp = 100 * m.disk / m.disk_t; }
      for (const [k, t, c] of ch) c.setOption({ series: [{ data: [{ value: Number.isFinite(m?.[k]) ? m[k] : -1, name: t }] }] });
      box.querySelector('#rzN').innerHTML = (m ? [['Задач в очереди', f(m.queue, 0)], ['Черновиков роя готово', f(m.drafts, 0)], ['VRAM, ГБ', `${f(m.vram, 1)} / ${f(m.vram_t, 0)}`], ['ОЗУ, ГБ', `${f(m.ram, 0)} / ${f(m.ram_t, 0)}`], ['Нагрузка CPU', f(m.load, 1)], ['Мощность GPU, Вт', f(m.power, 0)], ['Модели (порт)', Object.entries(m.models || {}).map(([p, ok]) => `<span title="${ok ? 'порт отвечает' : 'не отвечает'}">${ok ? '●' : '○'}${p}</span>`).join(' ')]] : [['Сервер', 'нет данных']]).map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');
    };
    tick(); setInterval(tick, 5000);
  };
  document.head.append(sc);
}
