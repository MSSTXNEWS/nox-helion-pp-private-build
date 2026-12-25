/* Колонка 5: музыка (media-chrome, MIT), курсы (ЦБ РФ, CoinGecko), нефть (виджет TradingView), погода (Open-Meteo). Нет источника → «нет данных». */
import '../vendor/media-chrome/media-chrome.iife.js';
const card = (t, html) => { const s = document.createElement('section'); s.className = 'rzw'; s.innerHTML = `<header><b>${t}</b></header><div class="rzw-b">${html}</div>`; return s; };
const j = async (u) => { const r = await fetch(u, { cache: 'no-store' }); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); };
const f = (n, d = 2) => Number.isFinite(n) ? n.toLocaleString('ru-RU', { maximumFractionDigits: d }) : 'нет данных';
export function mount(col) {
  if (!col || col.querySelector('#rzMus')) return;
  const mus = card('Музыка', '<input type="file" id="rzMus" accept="audio/*" multiple aria-label="Выбрать музыку"><media-controller audio style="width:100%"><audio slot="media" id="rzAu"></audio><media-control-bar style="width:100%"><media-play-button></media-play-button><media-time-range></media-time-range><media-mute-button></media-mute-button></media-control-bar></media-controller><small id="rzTr" class="dim">выберите файлы</small>');
  const fx = card('Курсы', '<table class="rzt"><tbody id="rzFx"><tr><td>загрузка…</td></tr></tbody></table>');
  const oil = card('Нефть', '<iframe title="Brent (TradingView)" loading="lazy" style="width:100%;height:118px;border:0" src="https://s.tradingview.com/embed-widget/single-quote/?locale=ru#%7B%22symbol%22%3A%22TVC%3AUKOIL%22%2C%22colorTheme%22%3A%22dark%22%2C%22isTransparent%22%3Atrue%2C%22width%22%3A%22100%25%22%7D"></iframe><div>Urals: <b>нет данных</b> <small class="dim">(нет бесплатного источника)</small></div>');
  const wx = card('Погода', '<span id="rzWx">разрешите доступ к местоположению…</span>');
  col.prepend(wx, fx, oil, mus);
  const au = mus.querySelector('#rzAu'), tr = mus.querySelector('#rzTr'); let list = [], i = 0;
  const play = (k) => { if (!list.length) return; i = k % list.length; au.src = URL.createObjectURL(list[i]); tr.textContent = list[i].name; au.play().catch(() => {}); };
  mus.querySelector('#rzMus').onchange = (e) => { list = [...e.target.files]; play(0); }; au.onended = () => play(i + 1);
  const rates = async () => {
    const r = await Promise.allSettled([j('https://www.cbr-xml-daily.ru/daily_json.js'), j('https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,solana,ethereum&vs_currencies=usd')]);
    const c = r[0].value?.Valute, k = r[1].value;
    fx.querySelector('#rzFx').innerHTML = [['Доллар, ₽', f(c?.USD?.Value)], ['Евро, ₽', f(c?.EUR?.Value)], ['Биткоин, $', f(k?.bitcoin?.usd, 0)], ['Эфир, $', f(k?.ethereum?.usd)], ['Солана, $', f(k?.solana?.usd)]].map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');
  };
  rates(); setInterval(rates, 120000);
  const box = wx.querySelector('#rzWx');
  navigator.geolocation?.getCurrentPosition(async (p) => {
    try { const d = await j(`https://api.open-meteo.com/v1/forecast?latitude=${p.coords.latitude.toFixed(2)}&longitude=${p.coords.longitude.toFixed(2)}&current=temperature_2m,apparent_temperature,wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&wind_speed_unit=ms&timezone=auto&forecast_days=1`);
      box.innerHTML = `<b style="font-size:22px">${f(d.current.temperature_2m, 0)}°</b> ощущается ${f(d.current.apparent_temperature, 0)}°<br>${f(d.daily.temperature_2m_min[0], 0)}…${f(d.daily.temperature_2m_max[0], 0)}° · осадки ${d.daily.precipitation_probability_max[0]}% · ветер ${f(d.current.wind_speed_10m, 0)} м/с`; } catch { box.textContent = 'нет данных'; }
  }, () => { box.textContent = 'нет доступа к местоположению'; });
}
