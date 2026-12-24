/* Дашборды по референсам владельца: плотные HUD-панели. Все значения настоящие (это устройство и этот браузер);
   серверные показатели без источника — «Нет данных». Пользовательский текст выводится только через textContent. */
(()=>{
const d=document.createElement('section');d.id='dash';d.className='view';
const pn=(t,mark,cls,body)=>`<div class="pn ${cls}"><h3>${t}<i>${mark}</i></h3>${body}</div>`;
const cv=(n,l)=>`<canvas data-c="${n}" role="img" aria-label="${l}"></canvas>`;
const HERE='это устройство',SRV='нет связи';
d.innerHTML=`<h2>Дашборды и управление</h2><div class="dg">
${pn('Время и сеанс',HERE,'p-dial',cv('dial','Кольца: часы, минуты, секунды, день недели'))}
${pn('Отзывчивость: мс на кадр',HERE,'p-land','<div class="s1-fig"></div><div class="ec" role="img" aria-label="Рельеф длительности кадров интерфейса"></div>')}
${pn('Ваши действия за сеанс',HERE,'p-heat',cv('heat','Тепловая сетка действий по пятисекундным отрезкам'))}
${pn('Хранилище и память',HERE,'p-rings',cv('rings','Кольца заполнения хранилища и памяти вкладки'))}
${pn('Расход токенов',SRV,'p-area','<div class="d02-chart" data-d02="line" title="Счётчик токенов отдаёт сервер"></div>')}
${pn('Мои записи',HERE,'p-bars',cv('bars','Столбцы: задачи и записи в этом браузере'))}
${pn('Каталог NOX',HERE,'p-tab','<table><tbody></tbody></table>')}
${pn('Роли и рой',SRV,'p-sl','<table><tbody>'+['Рой','Каскад','Очередь моделей','VRAM','Роли в работе'].map(n=>`<tr><td>${n}</td><td>Нет данных</td></tr>`).join('')+'</tbody></table>')}
${pn('Регуляторы',HERE,'p-kn','<div class="knobs">'+['Свет','Движение','Плитка'].map((n,i)=>`<label><span class="knob" style="--v:${[60,50,50][i]}"></span><input type="range" min="0" max="100" value="${[60,50,50][i]}" data-k="${i}" aria-label="${n}">${n}</label>`).join('')+'</div>')}
${pn('События',HERE,'p-ev','<ul></ul>')}
${pn('Управление','команды','p-ctl','<div class="ctl">'+['Статус служб','Свод за сутки','Отчёт','Новая задача','Очередь','К памяти','Следующий мир','Пауза анимации','STOP'].map(n=>`<button class="tap" data-run="${n}">${n}</button>`).join('')+'</div>')}
</div>`;
document.querySelector('#main .wrap').appendChild(d);
const load=(k,x)=>{try{return JSON.parse(localStorage.getItem(k))??x}catch(e){return x}},len=k=>{const v=load(k,[]);return Array.isArray(v)?v.length:0};
d.querySelectorAll('[data-k]').forEach(i=>i.oninput=()=>{const v=+i.value;i.previousElementSibling.style.setProperty('--v',v);const k=i.dataset.k;if(k==='0')document.documentElement.style.setProperty('--light',.6+v/150);if(k==='1')window.NOXspeed=v/50;if(k==='2')document.documentElement.style.setProperty('--tile',120+v*1.2+'px')});
d.addEventListener('click',e=>{const b=e.target.closest('[data-run]');if(b)window.NOXrun(b.dataset.run)});

/* ---- настоящие замеры, общие для dash.js и dash2.js ---- */
const t0=Date.now(),ACT=['клик','клавиша','прокрутка','раздел','окно','ошибка'],bins=[[0,0,0,0,0,0]];
const hit=i=>bins[bins.length-1][i]++;
addEventListener('pointerdown',()=>hit(0),{capture:true,passive:true});
addEventListener('keydown',()=>hit(1),{capture:true,passive:true});
let sc=0;addEventListener('scroll',()=>{if(Date.now()-sc>400){sc=Date.now();hit(2)}},{capture:true,passive:true});
addEventListener('error',()=>hit(5));
new MutationObserver(()=>hit(3)).observe(document.body,{attributes:true,attributeFilter:['data-view']});
const sh=document.getElementById('sheet');if(sh)new MutationObserver(()=>{if(!sh.hidden)hit(4)}).observe(sh,{attributes:true,attributeFilter:['hidden']});
setInterval(()=>{bins.push([0,0,0,0,0,0]);if(bins.length>60)bins.shift()},5000);
const frames=[];/* мс на кадр, пока дашборд на экране */
const M=window.NOXmetrics={t0,bins,frames,quota:null,used:null,
 lsBytes(){let n=0;for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);n+=(k.length+(localStorage.getItem(k)||'').length)*2}return n},
 heap(){const m=performance.memory;return m?{used:m.usedJSHeapSize,limit:m.jsHeapSizeLimit}:null},
 fps(){const a=frames.slice(-30);return a.length?Math.round(1000/(a.reduce((s,x)=>s+x,0)/a.length)):null},
 counts(){const t=load('nox.tasks',[]);return[['Открыто',t.filter(x=>!x[1]).length],['Готово',t.filter(x=>x[1]).length],['Очередь',len('nox.m.queue')],['Дела',len('nox.m.sched')],['Проекты',len('nox.m.proj')],['Напоминания',len('nox.m.rem')],['Загрузки',len('nox.m.dl')]]}};
const est=()=>navigator.storage&&navigator.storage.estimate&&navigator.storage.estimate().then(e=>{M.quota=e.quota;M.used=e.usage}).catch(()=>{});
est();setInterval(est,15000);

/* ---- таблица каталога и события ---- */
const table=()=>{const tb=d.querySelector('.p-tab tbody');if(!tb)return;/* при живом сервере панель занимает nox.js */tb.textContent='';[['Студии','#studios .tl[data-t]'],['Роли','#rolesx .tl[data-t]'],['Функции','#funcs .tl[data-t]'],['Сервисы','.card[data-go]'],['Миры','#worlds .card']].forEach(([n,s])=>{const c=document.querySelectorAll(s).length;const r=tb.insertRow();r.insertCell().textContent=n;r.insertCell().textContent=c||'Нет данных'})};
window.NOXev=()=>{const ul=d.querySelector('.p-ev ul');ul.textContent='';const l=load('nox.m.ev',[]).filter(x=>x&&!x.demo).slice(0,8);
 (l.length?l.map(x=>(x.at?new Date(x.at).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})+' · ':'')+x.t):['Событий на этом устройстве нет']).forEach(s=>{const li=document.createElement('li');li.textContent=s;ul.appendChild(li)})};
setTimeout(table,0);addEventListener('load',table);window.NOXev();setInterval(()=>{if(d.offsetParent&&!document.hidden){window.NOXev();table()}},4000);

/* ---- canvas ---- */
const cs=[...d.querySelectorAll('canvas')];let last=0,prev=0;window.NOXspeed=1;
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
const ink=(g,v)=>getComputedStyle(g.canvas).getPropertyValue(v).trim()||'#888';
const say=(g,w,h,s)=>{g.fillStyle=ink(g,'--mu');g.font='12px system-ui';g.textAlign='center';g.fillText(s,w/2,h/2)};
const draw={
dial(g,w,h){const cx=w/2,cy=h/2,R=Math.min(w,h)/2-6,n=new Date(),s=n.getSeconds()+(still?0:n.getMilliseconds()/1000);
  [[1,s/60,60],[.84,n.getMinutes()/60,60],[.68,n.getHours()/24,24],[.52,((n.getDay()+6)%7+1)/7,7]].forEach(([r,v,k],i)=>{g.lineWidth=i?5:2;
   for(let j=0;j<k;j++){g.globalAlpha=(j+.5)/k<=v?.95:.18;g.beginPath();g.arc(cx,cy,R*r,j/k*6.283-1.571,(j+.7)/k*6.283-1.571);g.stroke()}});
  g.globalAlpha=1;g.textAlign='center';g.fillStyle=ink(g,'--fg');g.font=`300 ${R*.22}px system-ui`;g.fillText(n.toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'}),cx,cy+R*.05);
  g.font='10px system-ui';g.fillStyle=ink(g,'--mu');g.fillText('сеанс '+Math.floor((Date.now()-t0)/60000)+' мин',cx,cy+R*.22)},
heat(g,w,h){const lw=64,R=ACT.length,sh_=h/R,n=60,s=(w-lw)/n;const col=g.fillStyle;const mx=Math.max(1,...bins.flat());
  for(let r=0;r<R;r++){for(let c=0;c<n;c++){const b=bins[bins.length-n+c],v=b?b[r]/mx:0;g.globalAlpha=b?.1+v*.9:.04;g.fillStyle=col;g.fillRect(lw+c*s,r*sh_+1,Math.max(1,s-1),sh_-2)}
   g.globalAlpha=1;g.fillStyle=ink(g,'--mu');g.font='10px system-ui';g.textAlign='left';g.fillText(ACT[r],2,r*sh_+sh_/2+3)}},
rings(g,w,h){const m=M.heap(),ls=M.lsBytes();
  [[M.quota?M.used/M.quota:null,'Квота сайта'],[m?m.used/m.limit:null,'Память вкладки'],[ls/(5*1048576),'Записи из 5 МБ']].forEach(([v,n],i)=>{const cx=w/6+i*w/3,cy=h/2-8,R=Math.max(8,Math.min(w/6-8,h/2-22));g.lineWidth=7;g.globalAlpha=.15;g.beginPath();g.arc(cx,cy,R,0,6.283);g.stroke();g.globalAlpha=1;
   if(v!=null){g.beginPath();g.arc(cx,cy,R,-1.571,-1.571+Math.max(.005,Math.min(1,v))*6.283);g.stroke()}
   g.textAlign='center';g.fillStyle=ink(g,'--fg');g.font='13px system-ui';g.fillText(v==null?'—':v*100<1?'<1%':Math.round(v*100)+'%',cx,cy+4);g.font='10px system-ui';g.fillStyle=ink(g,'--mu');g.fillText(v==null?'нет данных':n,cx,cy+R+18)})},
bars(g,w,h){const a=M.counts(),mx=Math.max(1,...a.map(x=>x[1])),s=h/a.length,col=g.fillStyle,l=82,bw=Math.max(10,w-l-28),bh=Math.max(3,Math.min(10,s-6));
  a.forEach(([n,v],i)=>{const y=i*s+s/2;g.fillStyle=col;g.globalAlpha=.16;g.fillRect(l,y-bh/2,bw,bh);g.globalAlpha=1;g.fillRect(l,y-bh/2,bw*v/mx,bh);g.font='11px system-ui';g.textAlign='left';g.fillStyle=ink(g,'--mu');g.fillText(n,0,y+4);g.textAlign='right';g.fillStyle=ink(g,'--fg');g.fillText(v,w,y+4)})}};
function frame(now){requestAnimationFrame(frame);
  const vis=!!d.offsetParent&&!document.hidden;if(vis&&prev&&now-prev<1000){frames.push(now-prev);if(frames.length>900)frames.shift()}prev=vis?now:0;
  if(!vis||now-last<(still?1000:66))return;last=now;
  const col=getComputedStyle(document.documentElement).getPropertyValue('--acc').trim();
  for(const c of cs){const r=c.getBoundingClientRect();if(!r.width||!r.height||r.bottom<0||r.top>innerHeight)continue;const k=devicePixelRatio>1?2:1;if(c.width!==Math.round(r.width*k)||c.height!==Math.round(r.height*k)){c.width=Math.round(r.width*k);c.height=Math.round(r.height*k)}
    const g=c.getContext('2d');g.setTransform(k,0,0,k,0,0);g.clearRect(0,0,r.width,r.height);g.strokeStyle=g.fillStyle=col;g.lineWidth=1;draw[c.dataset.c](g,r.width,r.height)}}
requestAnimationFrame(frame);
})();
