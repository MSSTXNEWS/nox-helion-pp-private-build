/* H03 · R2-HOME-04: статус маршрутов и счётчики событий на главной.
   Источник: NOXbus.call('health.routes') (GET /v7/health/routes) и NOXbus.on('events').
   Ничего не выдумывается: без ответа сервера выводится «Нет данных», без маршрута — «HOLD». */
(()=>{
if(window.NOXh03&&window.NOXh03.health)return;
const LBL={ok:['Работает','●'],hold:['HOLD','◐'],auth:['Нет доступа','◐'],offline:['Нет связи','○'],error:['Ошибка','○'],'no-data':['Нет данных','○']};
const MAP={ok:'ok',live:'ok',up:'ok',hold:'hold',auth:'auth',offline:'offline',error:'error',down:'error'};
let ev={},box=null,timer=0;
const $=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const rows=d=>{if(Array.isArray(d))return d;if(d&&Array.isArray(d.routes))return d.routes;
 if(d&&typeof d==='object')return Object.entries(d).map(([id,v])=>typeof v==='object'&&v?{id,...v}:{id,status:v});return null};
const line=(key,id,count)=>{const[t,ic]=LBL[key];return `${ic} ${id} · ${t} · событий: ${typeof count==='number'?count:'Нет данных'}`};
function render(env){
 if(!box)return;box.textContent='';
 const head=$('p','h03-h-state','');head.setAttribute('role','status');box.appendChild(head);
 if(!env||env.state!=='ok'||!env.data){
  const k=env&&LBL[env.state]?env.state:'no-data';const[t,ic]=LBL[k];
  head.textContent=`${ic} ${t}${env&&env.reason?': '+env.reason:''}`;
  box.appendChild($('button','h03-retry','Повторить')).onclick=()=>refresh();return}
 const list=rows(env.data);
 if(!list||!list.length){head.textContent=LBL['no-data'][1]+' Нет данных';return}
 head.textContent='Маршруты: '+list.length;
 const ul=$('ul','h03-h-list');
 list.forEach(r=>{const id=String(r.id||r.route||'—');const k=MAP[String(r.status||r.state||'').toLowerCase()]||'no-data';
  ul.appendChild($('li','h03-h-'+k,line(k,id,ev&&typeof ev[id]==='number'?ev[id]:null)))});
 box.appendChild(ul);
}
function refresh(){
 if(!window.NOXbus||typeof NOXbus.call!=='function'){render(null);return}
 NOXbus.call('health.routes').then(render,()=>render(null));
}
function mount(){
 const st=document.getElementById('start');if(!st||document.getElementById('h03-health'))return;
 const sec=$('section','h03-health');sec.id='h03-health';sec.setAttribute('aria-label','Состояние маршрутов');
 sec.appendChild($('h2','',"Состояние системы"));box=$('div','h03-h-box');sec.appendChild(box);st.appendChild(sec);refresh();
}
if(window.NOXbus&&typeof NOXbus.on==='function')NOXbus.on('events',e=>{ev=e&&typeof e==='object'?e:{};if(box&&box.isConnected)refresh()});
timer=setInterval(()=>{if(!document.hidden)refresh()},30000);
window.NOXh03={health:{mount,refresh,render}};
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
})();
