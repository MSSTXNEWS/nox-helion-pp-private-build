/* Плотные дашборды на ECharts (ref12–20, ref30–31). Только настоящие замеры этого браузера;
   серверные панели без источника — «Нет данных». Текст из хранилища выводится только через textContent. */
(()=>{
const d=document.getElementById('dash'),dg=d&&d.querySelector('.dg'),M=window.NOXmetrics;if(!dg||!M)return;
let MU='#655645',FG='#1d1610';
const ink=()=>{const v=getComputedStyle(d);MU=v.getPropertyValue('--mu').trim()||MU;FG=v.getPropertyValue('--fg').trim()||FG};
const C=['#c2571c','#ff9d3d','#8a5a34','#ffc46b','#9c2f1f','#6b6257'];
const load=(k,x)=>{try{return JSON.parse(localStorage.getItem(k))??x}catch(e){return x}};
const kb=n=>Math.round(n/102.4)/10;
const res=()=>performance.getEntriesByType('resource');
const TYPE=n=>{const e=(n.split('?')[0].match(/\.(\w+)$/)||[])[1]||'';return e==='js'||e==='mjs'?'Скрипты':e==='css'?'Стили':/^(jpg|jpeg|png|webp|svg|gif)$/.test(e)?'Картинки':/^(mp4|webm|mp3|wav)$/.test(e)?'Видео и звук':'Прочее'};
const byType=()=>{const o={};res().forEach(r=>{const t=TYPE(r.name),x=o[t]||(o[t]={n:0,ms:0,b:0});x.n++;x.ms+=r.duration;x.b+=r.decodedBodySize||r.encodedBodySize||0});return Object.entries(o)};
const lsKeys=()=>{const a=[];for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);a.push([k,(k.length+(localStorage.getItem(k)||'').length)*2])}return a.sort((x,y)=>y[1]-x[1]).slice(0,8)};
const stamps=()=>load('nox.m.ev',[]).filter(e=>e&&!e.demo&&e.at).map(e=>e.at);
const axis=()=>({axisLine:{lineStyle:{color:'#8a7a6a55'}},axisLabel:{color:MU,fontSize:10},splitLine:{lineStyle:{color:'#8a7a6a22'}}});
const base=o=>Object.assign({color:C,backgroundColor:'transparent',animationDurationUpdate:600,tooltip:{confine:true,renderMode:'richText'}},o);
const hbar=rows=>base({grid:{left:4,right:14,top:4,bottom:18,containLabel:true},xAxis:{type:'value',...axis()},yAxis:{type:'category',inverse:true,data:rows.map(r=>r[0]),...axis()},series:[{type:'bar',data:rows.map(r=>r[1]),itemStyle:{borderRadius:3}}]});
/* [название, класс сетки, построитель, данные для экспорта] */
const P=[
['Размер файлов, КБ','d2 half',()=>base({series:[{type:'pie',radius:['42%','72%'],padAngle:2,label:{color:MU,fontSize:10},data:byType().map(([name,x])=>({name,value:kb(x.b)}))}]}),()=>byType().map(([n,x])=>[n,kb(x.b)])],
['Загрузка по типам, мс','d2 half',()=>hbar(byType().map(([n,x])=>[n,Math.round(x.ms/x.n)])),()=>byType().map(([n,x])=>[n,Math.round(x.ms/x.n)])],
['Самые долгие файлы, мс','d2 w6',()=>hbar(res().slice().sort((a,b)=>b.duration-a.duration).slice(0,7).map(r=>[r.name.split('/').pop().split('?')[0].slice(0,22),Math.round(r.duration)])),()=>res().map(r=>[r.name.split('/').pop(),Math.round(r.duration)])],
['Хранилище по ключам, КБ','d2',()=>hbar(lsKeys().map(([k,v])=>[k.slice(0,20),kb(v)])),()=>lsKeys().map(([k,v])=>[k,kb(v)])],
['Хронология загрузки','d2 w6',()=>base({grid:{left:40,right:10,top:8,bottom:20},xAxis:{type:'value',name:'с',...axis()},yAxis:{type:'value',name:'мс',...axis()},series:[{type:'scatter',symbolSize:7,data:res().map(r=>[Math.round(r.startTime/10)/100,Math.round(r.duration)])}]}),()=>res().map(r=>[Math.round(r.startTime),Math.round(r.duration)])],
['Мои события по часам','d2 w6',()=>{const days=['пн','вт','ср','чт','пт','сб','вс'],g={};stamps().forEach(t=>{const x=new Date(t),k=x.getHours()+','+((x.getDay()+6)%7);g[k]=(g[k]||0)+1});const data=Object.entries(g).map(([k,v])=>[...k.split(',').map(Number),v]);return base({title:data.length?undefined:{text:'Событий пока нет',left:'center',top:'middle',textStyle:{color:MU,fontSize:12,fontWeight:400}},grid:{left:28,right:8,top:6,bottom:20},xAxis:{type:'category',data:Array.from({length:24},(_,i)=>i),...axis()},yAxis:{type:'category',data:days,...axis()},visualMap:{show:false,min:0,max:Math.max(1,...data.map(x=>x[2])),inRange:{color:['#c2571c55','#c2571c','#ffc46b']}},series:[{type:'heatmap',data}]})},()=>stamps().map(t=>[new Date(t).toISOString(),1])],
['Состав интерфейса','d2',()=>{const a=[['Кнопки','button'],['Поля','input,textarea,select'],['Разделы','section'],['Картинки','img,video'],['Холсты','canvas']].map(([n,s])=>[n,document.querySelectorAll(s).length]);return hbar(a)},()=>[['элементов',document.getElementsByTagName('*').length]]]];
const boxes=P.map(([title,cls,mk,rows])=>{const p=document.createElement('div');p.className='pn '+cls;p.dataset.k=title;p.innerHTML=`<h3>${title}<i>это устройство</i></h3><div class="ec" role="img" aria-label="${title}"></div>`;dg.appendChild(p);return{p,mk,rows,title}});
/* герой: «горный» рельеф настоящих замеров кадров — минимум, среднее и максимум по отрезкам из 15 кадров */
const land=dg.querySelector('.p-land');
const ridges=()=>{const f=M.frames,out=[[],[],[]];for(let i=f.length%15;i+15<=f.length;i+=15){const a=f.slice(i,i+15);out[0].push(Math.round(Math.max(...a)));out[1].push(Math.round(a.reduce((s,x)=>s+x,0)/15*10)/10);out[2].push(Math.round(Math.min(...a)*10)/10)}return out};
const hero=()=>{const r=ridges(),n=r[0].length,x=Array.from({length:Math.max(n,2)},(_,i)=>i+1);
 return base({color:[C[4],C[0],C[3]],legend:{right:4,top:0,itemWidth:10,itemHeight:6,textStyle:{color:MU,fontSize:10}},title:n?undefined:{text:'Идёт замер…',left:'center',top:'middle',textStyle:{color:MU,fontSize:12,fontWeight:400}},
  tooltip:{trigger:'axis',confine:true,renderMode:'richText'},grid:{left:4,right:8,top:24,bottom:4,containLabel:true},xAxis:{type:'category',boundaryGap:false,data:x,...axis(),axisLabel:{show:false},axisTick:{show:false}},yAxis:{type:'value',...axis()},
  series:['Худший','Средний','Лучший'].map((name,i)=>({name,type:'line',smooth:.45,symbol:n<2?'circle':'none',data:r[i],lineStyle:{width:i===1?2:1},areaStyle:{opacity:[.22,.45,.8][i]}}))})};
const figs=()=>{const box=land&&land.querySelector('.s1-fig');if(!box)return;const f=M.frames.slice(-900),n=f.length;
 const v=[['кадров/с',M.fps()],['средний, мс',n?Math.round(f.reduce((s,x)=>s+x,0)/n):null],['худший, мс',n?Math.round(Math.max(...f)):null],['дольше 50 мс',n?Math.round(f.filter(x=>x>50).length/n*100)+'%':null]];
 box.textContent='';v.forEach(([t,x])=>{const e=document.createElement('div'),b=document.createElement('b'),s=document.createElement('span');b.textContent=x==null?'—':x;s.textContent=t;e.append(b,s);box.appendChild(e)})};
if(land){boxes.push({p:land,mk:hero,title:'Отзывчивость, мс на кадр',rows:()=>ridges()[1].map((v,i)=>[i+1,v])});figs();let k=0;setInterval(()=>{if(!d.offsetParent||document.hidden)return;figs();k++;const c=charts.find(c=>c.p===land),cl=document.body.className;
 /* пока в рельефе меньше 20 отрезков — обновляем каждый раз; в экономном режиме реже (раз в 10 с), на паузе не трогаем */
 const few=c&&c.ch.getOption().series[0].data.length<20;if(c&&(few&&!/paused|covered/.test(cl)||!/\b(paused|covered)\b/.test(cl)&&(!/eco\b/.test(cl)||k%5===0))){ink();c.ch.setOption(hero(),true)}},2000)}
const panel=(title,mark)=>{const p=document.createElement('div');p.className='pn d2';p.dataset.k=title;p.innerHTML=`<h3>${title}<i>${mark}</i></h3>`;dg.appendChild(p);return p};
/* серверные панели */
['Радар способностей','Поток токенов','Ходы модели по часам'].forEach(n=>{const e=document.createElement('p');e.className='d2-no';e.textContent='Нет данных: источник на сервере не подключён.';panel(n,'нет связи').appendChild(e)});
const list=(title,items)=>{const p=panel(title,'это устройство'),ul=document.createElement('ul');p.appendChild(ul);
 const fill=()=>{ul.textContent='';const a=items();(a.length?a:[['Пусто','']]).slice(0,6).forEach(([t,v])=>{const li=document.createElement('li'),s=document.createElement('span'),b=document.createElement('b');s.textContent=t;b.textContent=v;li.append(s,b);ul.appendChild(li)})};fill();return fill};
const fills=[list('Расписание',()=>[...load('nox.m.sched',[]).map(x=>[x.v[0],[x.v[1],x.v[2]].filter(Boolean).join(' ')]),...load('nox.m.rem',[]).map(x=>[x.t,new Date(x.at).toLocaleTimeString('ru-RU')])]),
 list('Проверки устройства',()=>[['Сеть браузера',navigator.onLine?'есть':'нет'],['Квота сайта',M.quota?(M.used/M.quota>.8?'почти полна':'в норме'):'нет данных'],['Ошибки скриптов за 5 мин',String(M.bins.reduce((s,b)=>s+b[5],0))],['Уведомления',window.Notification?({granted:'разрешены',denied:'запрещены'}[Notification.permission]||'не спрошены'):'нет в браузере']])];
const SETS={'Размер файлов, КБ':'Тело NOX Отчёты','Загрузка по типам, мс':'Тело NOX','Самые долгие файлы, мс':'Тело NOX Отчёты','Хранилище по ключам, КБ':'Тело NOX','Хронология загрузки':'Отчёты','Мои события по часам':'Работа Отчёты','Состав интерфейса':'Тело NOX','Радар способностей':'Тело NOX','Поток токенов':'Тело NOX Отчёты','Ходы модели по часам':'Работа Отчёты','Расписание':'Работа','Проверки устройства':'Отчёты'};
dg.querySelectorAll('.d2').forEach(p=>p.dataset.sets=SETS[p.dataset.k]||'');
const bar=document.createElement('div');bar.className='d2-bar';bar.innerHTML=[['upd','Обновить'],['csv','Экспорт CSV'],['json','Экспорт JSON'],['reset','Порядок по умолчанию']].map(([k,n])=>`<button data-x="${k}" data-lv="1">${n}</button>`).join('');dg.before(bar);
/* полоса мелких модулей: значения и искры только из настоящих замеров */
const mini=document.createElement('div');mini.className='d2-mini';bar.after(mini);
const heap=()=>{const m=M.heap();return m?Math.round(m.used/1048576):null};
const MINI=[['Кадры/с',()=>M.fps()],['Память, МБ',heap],['Записи, КБ',()=>kb(M.lsBytes())],['Файлов',()=>res().length],['Объём, МБ',()=>Math.round(res().reduce((s,r)=>s+(r.decodedBodySize||0),0)/104857.6)/10],['Задачи',()=>M.counts()[0][1]],['События',()=>stamps().length],['Сеанс, мин',()=>Math.floor((Date.now()-M.t0)/60000)],['Ядер ЦП',()=>navigator.hardwareConcurrency||null,true],['Карта, VRAM',()=>null,true]].map(([n,f,flat])=>{const el=document.createElement('div');el.innerHTML=`<span>${n}</span><b></b><svg viewBox="0 0 60 18" preserveAspectRatio="none" aria-hidden="true"><polyline/></svg>`;mini.appendChild(el);return{el,f,flat,h:[]}});
const tick=()=>MINI.forEach(m=>{const v=m.f();m.el.querySelector('b').textContent=v==null?'Нет данных':v;if(v!=null&&!m.flat){m.h.push(v);if(m.h.length>20)m.h.shift()}
 const lo=Math.min(...m.h),r=Math.max(...m.h)-lo||1;m.el.querySelector('polyline').setAttribute('points',m.h.length>1?m.h.map((y,i)=>(i*60/(m.h.length-1)).toFixed(1)+','+(16-(y-lo)/r*14).toFixed(1)).join(' '):'')});
tick();setInterval(()=>{if(d.offsetParent&&!document.hidden){tick();fills.forEach(f=>f())}},2000);
const charts=[];
const redraw=()=>{ink();charts.forEach(c=>c.ch.setOption(c.mk(),true))};
bar.onclick=e=>{const x=e.target.dataset.x;if(!x)return;
 if(x==='upd'){redraw();tick();fills.forEach(f=>f());window.NOXev&&window.NOXev();window.NOXx?.toast?.('Обновлено в '+new Date().toLocaleTimeString('ru-RU'))}
 if(x==='reset'){localStorage.removeItem(ORDER);location.reload()}
 if(x==='csv'||x==='json'){const rows=boxes.flatMap(b=>b.rows().map(([t,v])=>({панель:b.title,точка:t,значение:v})));
  const q=s=>'"'+String(s).replace(/^[=+\-@]/,"'$&").replace(/"/g,'""')+'"';
  const t=x==='json'?JSON.stringify(rows,null,1):'\ufeffпанель;точка;значение\n'+rows.map(r=>Object.values(r).map(q).join(';')).join('\n');window.NOXdownload('dashboard.'+x,'data:text/plain;charset=utf-8,'+encodeURIComponent(t))}};
/* группы по референсам (ref03, ref12, ref14): пульт с героем в центре, загрузка, мои дела, сервер. Порядок — в DOM, чтобы перетаскивание работало;
   размеры ячеек — в x/s1-dash.css по атрибуту data-s1 */
const ORDER='nox.dash.order.s1';
const GROUPS=[['Пульт','это устройство',[['dial','p-dial'],['hero','p-land'],['rings','p-rings'],['checks','Проверки устройства'],['tasks','h2-num'],['acts','p-heat'],['bars','p-bars'],['ev','p-ev']]],
 ['Загрузка интерфейса','это устройство',[['size','Размер файлов, КБ'],['types','Загрузка по типам, мс'],['slow','Самые долгие файлы, мс'],['line','Хронология загрузки'],['ui','Состав интерфейса'],['keys','Хранилище по ключам, КБ']]],
 ['Мои дела и управление','это устройство',[['hours','Мои события по часам'],['sched','Расписание'],['cat','p-tab'],['ctl','p-ctl'],['knobs','p-kn']]],
 ['Сервер NOX','нет связи',[['srv','h2-srv'],['swarm','p-sl'],['map','p-map'],['radar','Радар способностей'],['flow','Поток токенов'],['turns','Ходы модели по часам'],['spend','p-area'],['okq','h2-ok'],['feed','p-feed']]]];
const keyOf=p=>p.dataset.id||p.dataset.k||[...p.classList].find(c=>c.startsWith('p-'))||'';
const arrange=()=>{const by=new Map([...dg.children].map(p=>[keyOf(p),p]));dg.classList.add('s1');
 GROUPS.forEach(([name,mark,items],i)=>{let h=by.get('s1-g'+i);if(!h){h=document.createElement('div');h.className='s1-h';h.dataset.id='s1-g'+i;const t=document.createElement('h3'),m=document.createElement('i');t.textContent=name;m.textContent=mark;h.append(t,m)}dg.appendChild(h);
  items.forEach(([slot,key])=>{const p=by.get(key);if(!p)return;p.dataset.id=key;p.dataset.s1=slot;dg.appendChild(p)})});
 [...dg.children].forEach(p=>{if(!p.dataset.s1&&!p.classList.contains('s1-h'))dg.appendChild(p)})};
const ready=new Promise(r=>document.readyState==='loading'?addEventListener('DOMContentLoaded',r,{once:true}):r()).then(arrange);
let started=false,near=false;
const start=()=>{if(started||document.body.dataset.view!=='dash'&&!near)return;started=true;
 window.NOXneed('echarts/echarts.min.js').then(()=>{ink();boxes.forEach(({p,mk})=>{const el=p.querySelector('.ec'),ch=echarts.init(el);ch.setOption(mk());charts.push({p,ch,mk});new ResizeObserver(()=>el.clientWidth&&el.clientHeight&&ch.resize()).observe(el)});
  new MutationObserver(redraw).observe(document.body,{attributes:true,attributeFilter:['data-theme','data-color']});
  setInterval(()=>{if(/\b(paused|covered|eco)\b/.test(document.body.className)||document.hidden||!d.offsetParent)return;redraw()},15000)}).catch(()=>bar.insertAdjacentText('beforeend',' Графики не загрузились.'));
 Promise.all([window.NOXneed('sortable/Sortable.min.js'),ready]).then(()=>{[...dg.children].forEach((p,i)=>p.dataset.id=p.dataset.id||keyOf(p)||i);
  Sortable.create(dg,{handle:'h3',animation:200,dataIdAttr:'data-id',store:{get:()=>(localStorage.getItem(ORDER)||'').split('|').filter(Boolean),set:s=>localStorage.setItem(ORDER,s.toArray().join('|'))}})}).catch(()=>{})};
new MutationObserver(start).observe(document.body,{attributes:true,attributeFilter:['data-view']});start();
new IntersectionObserver((es,o)=>{if(es.some(e=>e.isIntersecting)){near=true;o.disconnect();start()}},{rootMargin:'400px'}).observe(d);
})();
