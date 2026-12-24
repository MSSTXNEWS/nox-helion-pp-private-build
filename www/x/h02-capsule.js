/* H02. Капсула статуса в верхней полосе (R2-NAV-03, R2-NAV-11). Без данных сервера не показывает ONLINE и не выдумывает цифры: везде «?». */
(()=>{
const W=window,D=document;
const trust=()=>D.getElementById('trust');
const HEALTH=['роли','VRAM','диск','очередь'];
function mount(){
  const t=trust();if(!t||t.querySelector('.cap'))return;
  const cap=D.createElement('span');cap.className='cap';cap.setAttribute('role','status');cap.setAttribute('aria-label','Здоровье: нет данных');
  HEALTH.forEach(n=>{const i=D.createElement('i');i.textContent=n+' ?';cap.appendChild(i)});
  const q=t.querySelector('.q');t.insertBefore(cap,q||null);
}
function setStatus(online,hold){
  const b=trust()?.querySelector('.s b');if(!b)return;
  b.textContent=online?'ONLINE':hold?'HOLD':'OFFLINE';
}
/* Статус берётся только из успешного конверта шины (NOXbus), иначе OFFLINE */
function listen(){
  const bus=W.NOXbus;
  if(!bus||typeof bus.on!=='function')return;
  bus.on('status',env=>{setStatus(!!(env&&(env.ok===true||env.state==='live')),env?.state==='hold')});
}
const boot=()=>{mount();setStatus(false);listen()};
if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',boot);else boot();
})();
/* H02, доделки: живая очередь и здоровье (R2-NAV-11), сжатие шапки (R2-NAV-03), 403 → скрыть (R1-API-04), кэш статуса с временем (R3-132) */
(()=>{
const W=window,D=document,B=W.NOXbus;if(!B||!B.on)return;
const cell=i=>D.querySelectorAll('#trust .cap i')[i];
const q=n=>{const c=cell(3);if(c){c.parentElement.style.display=n?'':'none';c.textContent='очередь '+n;c.parentElement.setAttribute('aria-label','Очередь команд на устройстве: '+n)}};
setTimeout(()=>B.queue&&B.queue().then(l=>q(l.length),()=>{}),800);
B.on('queue',d=>q(d&&d.count||0));
const t2=n=>String(n).padStart(2,'0');
B.on('status',env=>{const t=D.getElementById('trust');if(!t)return;
  if(env&&(env.ok===true||env.state==='live'||env.state==='ok')){const d=new Date(),v=t2(d.getHours())+':'+t2(d.getMinutes());try{localStorage.setItem('nox.status.at',v)}catch(e){}t.title=''}
  else{const v=localStorage.getItem('nox.status.at');if(v)t.title='Данные от '+v}
  const x=env&&env.data||{},vr=x.vram||x.gpu&&x.gpu.vram,dk=x.disk;
  if(typeof vr==='number'&&cell(1))cell(1).textContent='VRAM '+vr+'%';if(typeof dk==='number'&&cell(2))cell(2).textContent='диск '+dk+'%'});
B.on('forbidden',d=>{W.NOXx&&NOXx.deny&&d&&NOXx.deny(d.cap)});
let on=false;addEventListener('scroll',e=>{const t=e.target===D?D.scrollingElement:e.target;if(!t||t.id&&t.id!=='main'&&t.tagName!=='MAIN'&&t!==D.scrollingElement)return;const c=t.scrollTop>40;if(c!==on){on=c;D.body.classList.toggle('h2-compact',c)}},{capture:true,passive:true});
})();
