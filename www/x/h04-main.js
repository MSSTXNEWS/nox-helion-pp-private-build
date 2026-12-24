/* H04 — телефон, листы, клавиатура, офлайн, пуши (заглушка подписки), ярлыки PWA.
   Файл подключает H01 (x/h04-main.js). Всё, что H04 добавляет, лежит здесь; H04-стили — x/h04-main.css.
   Текст пользователя и сервера — только textContent. */
(()=>{
const NX=window.NOXx=window.NOXx||{};
NX.LONG_PRESS_MS=350;                       /* R3-091: долгое нажатие */

/* 1. nav.css (картинки рейки и дока) гарантированно подключён — H01 может не добавить его в index.html */
if(!document.querySelector('link[href="nav.css"]')){const l=document.createElement('link');l.rel='stylesheet';l.href='nav.css';document.head.appendChild(l)}

/* 2. --kb: высота клавиатуры через visualViewport (R3-112, H04-часть) */
const vv=window.visualViewport;
const setKb=()=>{if(!vv)return;const kb=Math.max(0,innerHeight-vv.height-vv.offsetTop);document.documentElement.style.setProperty('--kb',Math.round(kb)+'px')};
if(vv){vv.addEventListener('resize',setKb);vv.addEventListener('scroll',setKb)}
setKb();

/* 3. Баннер «Нет сети» (R1-PWA-02): текст без внешних ресурсов */
const net=document.createElement('div');net.className='h4-net';net.setAttribute('role','status');net.hidden=navigator.onLine!==false;
net.textContent='Нет сети. Показана сохранённая оболочка Цитадели; данные сервера — «Нет данных».';
document.body.appendChild(net);
const netSync=()=>{net.hidden=navigator.onLine!==false};
addEventListener('online',netSync);addEventListener('offline',netSync);

/* 4. Нижний лист NOXx.sheet({title, content, snap:'peek'|'half'|'full'}) — элемент <dialog> (R1-MOB-04, R3-114) */
const HEIGHTS={peek:'96px',half:'50dvh',full:'92dvh'};
const ORDER=['peek','half','full'];
NX.sheet=function(o){
 o=o||{};
 const d=document.createElement('dialog');d.className='h4-sheet';
 let snap=ORDER.includes(o.snap)?o.snap:'half';d.dataset.snap=snap;
 const grip=document.createElement('div');grip.className='h4-grip';grip.setAttribute('aria-hidden','true');
 const head=document.createElement('header');head.className='h4-head';
 const h=document.createElement('h2');h.textContent=typeof o.title==='string'?o.title:'';
 const close=document.createElement('button');close.type='button';close.className='h4-close';close.textContent='Закрыть';
 head.append(h,close);
 const body=document.createElement('div');body.className='h4-body';
 if(o.content instanceof Node)body.append(o.content);else body.textContent=typeof o.content==='string'?o.content:'';
 d.append(grip,head,body);
 document.body.appendChild(d);
 const shut=()=>{if(d.open)d.close()};
 close.onclick=shut;
 d.addEventListener('close',()=>{d.remove();dispatchEvent(new CustomEvent('nox:layer',{detail:{layer:'h4-sheet',open:false}}))});
 /* закрытие по фону */
 d.addEventListener('click',e=>{if(e.target!==d)return;const r=d.getBoundingClientRect();
  if(e.clientY<r.top||e.clientY>r.bottom)shut()});
 /* перетаскивание за ручку: вниз — меньше или закрыть, вверх — больше */
 let y0=null;
 grip.addEventListener('pointerdown',e=>{y0=e.clientY;grip.setPointerCapture(e.pointerId)});
 grip.addEventListener('pointerup',e=>{if(y0===null)return;const dy=e.clientY-y0;y0=null;const i=ORDER.indexOf(snap);
  if(dy>120){if(i===0)shut();else setSnap(ORDER[i-1])}else if(dy<-60&&i<ORDER.length-1)setSnap(ORDER[i+1])});
 const setSnap=s=>{snap=s;d.dataset.snap=s;d.style.height=HEIGHTS[s]};
 setSnap(snap);
 try{d.showModal()}catch(_){d.setAttribute('open','')}
 dispatchEvent(new CustomEvent('nox:layer',{detail:{layer:'h4-sheet',open:true}}));
 return{el:d,close:shut,setSnap};
};

/* 5. Подписка на Web Push (R1-PWA-03, R3-095): без VAPID-ключа от сервера — HOLD; разрешение только по клику */
NX.push={
 state(){
  if(!('Notification' in window)||!('serviceWorker' in navigator)||!('PushManager' in window))return{state:'hold',reason:'браузер не поддерживает Web Push'};
  return{state:'hold',reason:'нет публичного ключа VAPID от сервера; владелец ключи не вводит, ищем альтернативу без ключей'};
 },
 enable(){/* вызывается только из обработчика клика; сейчас всегда HOLD */return this.state()}
};

/* 6. Ярлыки PWA: ?open=… (из manifest.webmanifest) */
const p=new URLSearchParams(location.search);const open=p.get('open');
if(open){
 const clean=()=>{const u=new URL(location.href);u.searchParams.delete('open');history.replaceState(history.state,'',u.pathname+(u.search||'')+u.hash)};
 const map={reso:()=>window.go&&window.go('reso'),tasks:()=>window.go&&window.go('widgets'),weather:()=>window.go&&window.go('home'),stop:()=>window.NOXbus&&window.NOXbus.stop&&window.NOXbus.stop()};
 if(map[open]){setTimeout(()=>map[open](),0)}
 clean();
}
})();
