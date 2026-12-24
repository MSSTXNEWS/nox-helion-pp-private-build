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
