/* H09 · Сводка и четыре отдельных раздела: погода, карта осадков, курсы, новости.
   Открытые источники без ключей: Open-Meteo (погода, воздух, геокодинг), RainViewer (радар), OpenStreetMap (подложка),
   cbr-xml-daily.ru (курс ЦБ на сегодня), api.frankfurter.app (EUR/USD, история), api.coingecko.com (BTC, история),
   новости — через шину NOXbus.call('feed.news') (/v7/feed, свои ленты пользователя).
   Нет ответа — «Нет данных» с временем попытки. Цифр не выдумываем. Текст из сети пишется только через textContent. */
(()=>{
'use strict';
const $1=(s,r=document)=>r.querySelector(s);
const el=(t,a={},...kids)=>{const n=document.createElement(t);for(const[k,v]of Object.entries(a)){if(k==='class')n.className=v;else if(k==='text')n.textContent=v;else n.setAttribute(k,v)}for(const k of kids)if(k!=null)n.append(k);return n};
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('nox.info.'+k))??d}catch(e){return d}};
const save=(k,v)=>{try{localStorage.setItem('nox.info.'+k,JSON.stringify(v))}catch(e){}};
const hm=t=>new Date(t).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'});
const isoDay=d=>d.toISOString().slice(0,10);

/* один запрос с таймаутом 8 с; возвращает {ok, data, ms, reason} и никогда не бросает исключение */
async function getJSON(url){const t0=performance.now(),c=new AbortController(),tm=setTimeout(()=>c.abort(),8000);
 try{const r=await fetch(url,{signal:c.signal,headers:{accept:'application/json'}});if(!r.ok)return{ok:false,reason:'Ошибка источника ('+r.status+')',ms:Math.round(performance.now()-t0)};
  return{ok:true,data:await r.json(),ms:Math.round(performance.now()-t0)}}
 catch(e){return{ok:false,reason:e.name==='AbortError'?'Таймаут 8 с':'Нет сети или источник закрыт',ms:Math.round(performance.now()-t0)}}
 finally{clearTimeout(tm)}}

/* каркас раздела: картинка-шапка, подпись времени, источник, «Повторить» */
function frame(id,title,pic,source,onRetry){
 const box=el('article',{class:'if wide',id});
 box.append(
  el('div',{class:'if-hero','aria-hidden':'true',style:`background-image:url(${pic}.jpg)`}),
  el('h3',{text:title}),
  el('p',{class:'if-meta'},
   el('span',{class:'if-time',text:'Обновлено: —'}),el('span',{text:' · Источник: '+source+' '}),
   el('span',{class:'if-ms'}),
   el('button',{class:'if-retry',type:'button',text:'Повторить'})));
 box.querySelector('.if-retry').onclick=()=>onRetry();
 box.append(el('div',{class:'ib'}));return box}
const ib=box=>box.querySelector('.ib');
const stamp=(box,ms)=>{box.querySelector('.if-time').textContent='Обновлено: '+hm(Date.now());box.querySelector('.if-ms').textContent='· задержка '+ms+' мс'};
const note=(box,text)=>{const b=ib(box);b.replaceChildren(el('p',{class:'ifn',text}))};
const NODATA='Нет данных: источник не ответил. В этой копии страницы внешние запросы могут быть закрыты.';

/* ---------- Погода (Open-Meteo) ---------- */
const WMO=c=>c===0?'Ясно':c<3?'Переменная облачность':c===3?'Пасмурно':c<50?'Туман':c<60?'Морось':c<70?'Дождь':c<80?'Снег':c<83?'Ливень':c<87?'Снегопад':'Гроза';
let city=load('city',{n:'Москва',la:55.75,lo:37.62}),zoom=6;
let sunInfo=null;
async function weather(box){note(box,'Загружаю…');
 const u=`https://api.open-meteo.com/v1/forecast?latitude=${city.la}&longitude=${city.lo}&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max&wind_speed_unit=ms&timezone=auto&forecast_days=7`;
 const r=await getJSON(u);
 if(!r.ok){note(box,NODATA+' ('+r.reason+')');sunInfo=null;box.querySelector('.if-meta .if-ms').textContent='· задержка '+r.ms+' мс';return}
 const d=r.data,c=d.current,y=d.daily,R=Math.round;
 const now=el('div',{class:'now'},el('strong',{text:R(c.temperature_2m)+'°'}),el('span',{},city.n+' · '+WMO(c.weather_code),el('br'),
  'ощущается '+R(c.apparent_temperature)+'° · ветер '+R(c.wind_speed_10m)+' м/с · влажность '+R(c.relative_humidity_2m)+'%'));
 const days=el('div',{class:'days'},...y.time.map((t,i)=>el('div',{},
  el('small',{text:new Date(t+'T12:00').toLocaleDateString('ru-RU',{weekday:'short'})}),
  el('b',{text:R(y.temperature_2m_max[i])+'°'}),el('span',{text:R(y.temperature_2m_min[i])+'°'}),
  el('small',{text:(y.precipitation_probability_max[i]??'Нет данных')+'%'}))));
 ib(box).replaceChildren(now,days);
 sunInfo=[y.sunrise[0].slice(11),y.sunset[0].slice(11),y.uv_index_max[0]];
 stamp(box,r.ms);air()}

/* воздух и солнце — отдельный блок Сводки */
async function air(){const box=$1('#if-air');if(!box)return;const b=ib(box);
 const r=await getJSON(`https://air-quality-api.open-meteo.com/v1/air-quality?latitude=${city.la}&longitude=${city.lo}&current=european_aqi,pm2_5`);
 const a=r.ok?r.data.current:null;
 const rows=[['Индекс воздуха (EU)',a&&a.european_aqi],['PM2.5, мкг/м³',a&&a.pm2_5],['Восход · закат',sunInfo&&sunInfo[0]+' · '+sunInfo[1]],['УФ-индекс',sunInfo&&sunInfo[2]]];
 if(!a&&!sunInfo){note(box,NODATA);return}
 b.replaceChildren(el('dl',{},...rows.flatMap(([k,v])=>[el('dt',{text:k}),el('dd',{text:v==null?'Нет данных':String(v)})])));}

/* ---------- Карта осадков: Leaflet + OSM + RainViewer, ползунок времени ---------- */
let lmap=null,frames=[],host='',layer=null;
async function radar(box){note(box,'Загружаю карту…');
 const m=await getJSON('https://api.rainviewer.com/public/weather-maps.json');
 if(!m.ok||!m.data?.radar?.past?.length){note(box,NODATA+' ('+m.reason+')');return}
 try{await window.NOXneed('leaflet/leaflet.css','leaflet/leaflet.js')}catch(e){note(box,'Нет данных: файл карты не загрузился');return}
 frames=m.data.radar.past;host=m.data.host;
 const mapDiv=el('div',{class:'map rd-map'}),range=el('input',{type:'range',min:'0',max:String(frames.length-1),value:String(frames.length-1),'aria-label':'Время радара'}),
  stampEl=el('p',{class:'ifn',text:''}),zoomBox=el('div',{class:'if-zoom'},el('button',{type:'button','data-z':'-1',text:'−','aria-label':'Дальше'}),el('button',{type:'button','data-z':'1',text:'+','aria-label':'Ближе'}));
 ib(box).replaceChildren(mapDiv,zoomBox,range,stampEl);
 lmap&&lmap.remove();
 lmap=L.map(mapDiv,{zoomControl:false,minZoom:3,maxZoom:7}).setView([city.la,city.lo],zoom);
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap'}).addTo(lmap);
 L.circleMarker([city.la,city.lo],{radius:7,color:'#ff9d3d'}).addTo(lmap).bindTooltip(city.n);
 const show=i=>{const f=frames[i];layer&&lmap.removeLayer(layer);layer=L.tileLayer(host+f.path+'/256/{z}/{x}/{y}/2/1_1.png',{opacity:.7,attribution:'RainViewer'}).addTo(lmap);
  stampEl.textContent='Осадки на '+hm(f.time*1000)+' · источник RainViewer'};
 range.oninput=()=>show(+range.value);show(frames.length-1);
 zoomBox.onclick=e=>{const b=e.target.closest('[data-z]');if(b){zoom=Math.min(7,Math.max(3,zoom+ +b.dataset.z));lmap.setZoom(zoom)}};
 setTimeout(()=>lmap&&lmap.invalidateSize(),300);
 stamp(box,m.ms)}

/* ---------- Курсы: ЦБ сегодня, Frankfurter EUR/USD, CoinGecko BTC, Brent — нет открытого источника без ключа ---------- */
let fxPeriod=7,fxChart=null;
const FX_PERIODS=[1,7,30];
async function fx(box){note(box,'Загружаю курсы…');
 const [cbr,eu,btc]=await Promise.all([getJSON('https://www.cbr-xml-daily.ru/daily_json.js'),
  getJSON('https://api.frankfurter.app/latest?from=EUR&to=USD'),getJSON('https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_last_updated_at=true')]);
 const rows=[];
 if(cbr.ok){const v=cbr.data.Valute.EUR;rows.push(['EUR/RUB (ЦБ)',(v.Value/v.Nominal).toFixed(2)+' ₽','ЦБ РФ, cbr-xml-daily.ru',new Date(cbr.data.Date).toLocaleDateString('ru-RU'),cbr.ms])}
 else rows.push(['EUR/RUB (ЦБ)','Нет данных','ЦБ РФ, cbr-xml-daily.ru','—',cbr.ms]);
 if(eu.ok&&eu.data.rates?.USD!=null)rows.push(['EUR/USD',eu.data.rates.USD.toFixed(4),'Frankfurter, api.frankfurter.app',eu.data.date,eu.ms]);
 else rows.push(['EUR/USD','Нет данных','Frankfurter, api.frankfurter.app','—',eu.ms]);
 if(btc.ok&&btc.data.bitcoin?.usd!=null)rows.push(['BTC/USD',Math.round(btc.data.bitcoin.usd).toLocaleString('ru-RU')+' $','CoinGecko, api.coingecko.com',btc.data.bitcoin.last_updated_at?hm(btc.data.bitcoin.last_updated_at*1000):'—',btc.ms]);
 else rows.push(['BTC/USD','Нет данных','CoinGecko, api.coingecko.com','—',btc.ms]);
 rows.push(['Brent','Нет данных','открытого источника без ключа нет','—',0]);
 const tbl=el('dl',{},...rows.flatMap(([k,v,s,t])=>[el('dt',{text:k+' · '+s}),el('dd',{text:v+(t!=='—'&&t!==undefined?' · '+t:'')})]));
 const periods=el('div',{class:'if-periods'},...FX_PERIODS.map(p=>el('button',{type:'button','data-p':String(p),text:p+' дн.'})));
 const chart=el('div',{class:'if-chart','aria-label':'График курса'});
 ib(box).replaceChildren(tbl,periods,chart,el('p',{class:'ifn',text:'EUR/RUB история ЦБ здесь не подключена: Нет данных.'}));
 periods.onclick=e=>{const b=e.target.closest('[data-p]');if(!b)return;fxPeriod=+b.dataset.p;fxHistory(box,chart)};
 stamp(box,Math.max(cbr.ms,eu.ms,btc.ms));
 fxHistory(box,chart)}
async function fxHistory(box,chart){
 const now=new Date(),start=new Date(now.getTime()-fxPeriod*864e5);
 const [eu,bt]=await Promise.all([getJSON(`https://api.frankfurter.app/${isoDay(start)}..${isoDay(now)}?from=EUR&to=USD`),
  getJSON(`https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=${fxPeriod}`)]);
 if(!window.echarts){try{await window.NOXneed('echarts/echarts.min.js')}catch(e){}}
 if(!window.echarts){chart.replaceChildren(el('p',{class:'ifn',text:'Нет данных: график не загрузился.'}));return}
 const ch=fxChart&&fxChart.getDom()===chart?fxChart:(fxChart=echarts.init(chart));
 const series=[];
 if(eu.ok&&eu.data.rates)series.push({name:'EUR/USD',type:'line',showSymbol:false,data:Object.entries(eu.data.rates).sort().map(([d,v])=>[d,v.USD])});
 if(bt.ok&&bt.data.prices)series.push({name:'BTC/USD',type:'line',showSymbol:false,yAxisIndex:1,data:bt.data.prices.map(([t,v])=>[new Date(t).toISOString().slice(0,10),Math.round(v)])});
 if(!series.length){chart.replaceChildren(el('p',{class:'ifn',text:'Нет данных за '+fxPeriod+' дн.'}));fxChart=null;return}
 ch.setOption({backgroundColor:'transparent',tooltip:{trigger:'axis'},legend:{textStyle:{color:'#ece8e2'}},
  xAxis:{type:'category',axisLabel:{color:'#a29a8f'}},yAxis:[{type:'value',scale:true,axisLabel:{color:'#a29a8f'}},{type:'value',scale:true,axisLabel:{color:'#a29a8f'}}],series},true);
 ch.resize()}

/* ---------- Новости: лента NOX через шину, свои RSS/Atom-ленты пользователя ---------- */
async function news(box){note(box,'Загружаю ленту…');
 const feeds=load('feeds',[]);
 const r=window.NOXbus?await NOXbus.call('feed.news',{feeds,limit:30}):{state:'hold',reason:'Шина не подключена',data:null,ms:0,source:null};
 const items=r.data?(Array.isArray(r.data.items)?r.data.items:Array.isArray(r.data)?r.data:[]):[];
 const filter=el('input',{type:'search',placeholder:'Фильтр по источнику',class:'if-filter','aria-label':'Фильтр по источнику'});
 const fIn=el('input',{type:'url',placeholder:'Адрес своей ленты RSS/Atom','aria-label':'Адрес своей ленты'});
 const fAdd=el('button',{type:'button',text:'Добавить ленту'});
 const list=el('ul',{});
 const paint=()=>{const q=filter.value.trim().toLowerCase();list.replaceChildren();
  const shown=items.filter(x=>!q||String(x.source||'').toLowerCase().includes(q));
  if(!shown.length){list.append(el('li',{class:'ifn',text:r.state==='ok'?'Нет данных: лента пуста':'Нет данных: '+(r.reason||'лента не ответила')}));return}
  shown.forEach(x=>{const a=el('a',{href:/^https?:\/\//.test(x.link||'')?x.link:'#',target:'_blank',rel:'noopener noreferrer',text:String(x.title||'Без заголовка')});
   list.append(el('li',{},a,el('small',{text:' · '+(x.source||'источник не указан')+(x.published?' · '+x.published:'')})))})};
 filter.oninput=paint;
 fAdd.onclick=()=>{const u=fIn.value.trim();if(!/^https?:\/\//.test(u))return;const f=load('feeds',[]);if(!f.includes(u))f.push(u);save('feeds',f);news(box)};
 ib(box).replaceChildren(filter,list,el('p',{class:'ifn',text:'Свои ленты: '+(feeds.length?feeds.join(', '):'не добавлены')}),el('div',{class:'if-feed-add'},fIn,fAdd));
 paint();
 box.querySelector('.if-meta .if-ms').textContent='· задержка '+(r.ms||0)+' мс';
 box.querySelector('.if-time').textContent='Обновлено: '+hm(Date.now())+(r.source?' · '+r.source:'');
 if(!window.NOXbus)note(box,'Шина не подключена: лента недоступна');}

/* ---------- Время в мире и калькулятор (без сети) ---------- */
const Z=[['Москва','Europe/Moscow'],['Лондон','Europe/London'],['Нью-Йорк','America/New_York'],['Дубай','Asia/Dubai'],['Пекин','Asia/Shanghai'],['Токио','Asia/Tokyo']];
function clock(){const b=ib($1('#if-time'));b.replaceChildren(el('dl',{},...Z.flatMap(([n,z])=>[el('dt',{text:n}),el('dd',{text:new Date().toLocaleTimeString('ru-RU',{timeZone:z,hour:'2-digit',minute:'2-digit'})})])))}
const calc=s=>{const t=s.replace(/,/g,'.').replace(/\s/g,'').match(/\d+(\.\d+)?|[-+*/()%]/g)||[];let i=0;
 const atom=()=>{let k=t[i++];if(k==='-')return-atom();if(k==='('){const v=add();i++;return v}let v=Number(k);if(t[i]==='%'){i++;v/=100}return v};
 const mul=()=>{let v=atom();while(t[i]==='*'||t[i]==='/'){const o=t[i++],r=atom();v=o==='*'?v*r:v/r}return v};
 const add=()=>{let v=mul();while(t[i]==='+'||t[i]==='-'){const o=t[i++],r=mul();v=o==='+'?v+r:v-r}return v};
 const v=add();return Number.isFinite(v)&&i>=t.length?String(+v.toFixed(8)).replace('.',','):'Ошибка'};

/* ---------- сборка Сводки: все блоки внутри #info, каждый раздел открывается отдельно ---------- */
const SEC=document.createElement('section');SEC.id='info';
const head=el('div',{class:'if-head'},el('h2',{text:'Сводка'}),el('button',{type:'button',class:'if-up',text:'Обновить всё'}));
const grid=el('div',{class:'if-grid'});
SEC.append(head,grid);
const wBox=frame('if-w','Погода','helion','Open-Meteo',()=>weather(wBox));
const cityForm=el('form',{class:'if-city'},el('input',{'aria-label':'Город',placeholder:'Город',value:city.n}),el('button',{type:'submit',text:'Показать'}));
wBox.querySelector('.if-hero').after(cityForm);
const mBox=frame('if-map','Карта осадков','chronos','RainViewer, OpenStreetMap',()=>radar(mBox));
const aBox=frame('if-air','Воздух и солнце','somnium','Open-Meteo',()=>air());
const fBox=frame('if-fx','Курсы','e_training','ЦБ РФ, Frankfurter, CoinGecko',()=>fx(fBox));
const nBox=frame('if-news','Новости','e_council','лента NOX (шина)',()=>news(nBox));
const tBox=el('article',{class:'if',id:'if-time'},el('h3',{text:'Время в мире'}),el('div',{class:'ib'}));
const cBox=el('article',{class:'if',id:'if-calc'},el('h3',{text:'Калькулятор'}),el('form',{},el('input',{'aria-label':'Выражение',placeholder:'1200*1,2',inputmode:'decimal'}),el('button',{text:'='})),el('output',{text:'0'}));
grid.append(wBox,mBox,aBox,fBox,nBox,tBox,cBox);
($1('#widgets')||$1('#main .wrap')).before(SEC);

cityForm.onsubmit=async e=>{e.preventDefault();const q=cityForm.querySelector('input').value.trim();if(!q)return;
 const r=await getJSON(`https://geocoding-api.open-meteo.com/v1/search?count=1&language=ru&name=${encodeURIComponent(q)}`);
 const g=r.ok?r.data.results?.[0]:null;if(!g){note(wBox,r.ok?'Город не найден':NODATA);return}
 city={n:g.name,la:g.latitude,lo:g.longitude};save('city',city);weather(wBox);radar(mBox)};
cityForm.querySelector('input').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();cityForm.requestSubmit()}};
cBox.querySelector('form').onsubmit=e=>{e.preventDefault();cBox.querySelector('output').textContent=calc(cBox.querySelector('input').value)};
head.querySelector('.if-up').onclick=()=>all();
clock();setInterval(clock,20000);
const all=()=>{weather(wBox);radar(mBox);fx(fBox);news(nBox)};
/* отдельный маршрут: раздел открывается только своим блоком */
window.NOXinfo={one:id=>({'if-w':()=>weather(wBox),'if-air':()=>air(),'if-map':()=>radar(mBox),'if-fx':()=>fx(fBox),'if-news':()=>news(nBox),'if-time':clock})[id]?.(),
 retry:id=>({'if-w':()=>weather(wBox),'if-map':()=>radar(mBox),'if-fx':()=>fx(fBox),'if-news':()=>news(nBox)})[id]?.()};
addEventListener('load',all);
})();
/* старые виджеты погоды, курсов и новостей ведут в «Сводку», а не висят пустыми (текст пишется через textContent) */
(()=>{const w=document.querySelector('#widgets');if(!w)return;
 const run=()=>w.querySelectorAll('p,small,span,div').forEach(p=>{if(p.children.length||!/источник не подключ/i.test(p.textContent)||p.dataset.if)return;p.dataset.if=1;
  const t=(p.closest('.w')?.querySelector('h3')?.firstChild?.textContent||'Погода').trim();p.textContent='Данные в разделе «'+t+'»';
  const b=document.createElement('button');b.className='if-go';b.textContent='Открыть';b.onclick=()=>window.NOXpage(t);p.after(b)});
 run();new MutationObserver(run).observe(w,{childList:true,subtree:true})})();
