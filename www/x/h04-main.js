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
 map.share=async()=>{try{const c=await caches.open('nox-share'),t=await(await c.match('./share/text'))?.text()||'',files=[];
  for(const k of await c.keys()){if(!/share\/file/.test(k.url))continue;const r=await c.match(k);files.push(new File([await r.blob()],decodeURIComponent(r.headers.get('x-name')||'file'),{type:r.headers.get('content-type')||''}))}
  await caches.delete('nox-share');let n=0;const put=()=>{const i=document.querySelector('#reso form.ask input'),H=window.NOXh05;
   if(!i||!H||!H.tools){if(++n<60)setTimeout(put,500);return}window.go&&window.go('reso');if(t)i.value=t;if(files.length)H.tools.addFiles(files)};put()}catch(e){}};
 if(map[open]){setTimeout(()=>map[open](),0)}
 clean();
}

/* 7. Приложение: установка, инструкция iOS, обновление, пуши, очередь, «открыть на компьютере», ядра */
const mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const act=(x,fn)=>{const b=mk('button','',x);b.type='button';b.addEventListener('click',fn);return b};
let installEv=null;
addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEv=e});
const ios=/iphone|ipad|ipod/i.test(navigator.userAgent);
const standalone=()=>matchMedia('(display-mode:standalone)').matches||navigator.standalone===true;
NX.appPanel=async()=>{
 const box=mk('div','h4-app'),state=mk('p','');state.setAttribute('role','status');
 box.append(mk('h3','','Установка'));
 if(standalone())box.append(mk('p','','Открыто как приложение.'));
 else if(installEv)box.append(act('Установить NOX на устройство',async()=>{const ev=installEv;installEv=null;ev.prompt();const r=await ev.userChoice;state.textContent=r.outcome==='accepted'?'Установка принята.':'Установка отменена.'}));
 else box.append(mk('p','',ios?'iPhone и iPad: в Safari нажмите «Поделиться», затем «На экран Домой».':'В меню браузера выберите «Установить приложение» или «Добавить на главный экран».'));
 box.append(mk('h3','','Уведомления'));
 box.append(mk('p','','Только блокирующие события, тихие часы 02:00–06:00 МСК. HOLD: '+NX.push.state().reason+'.'));
 box.append(act('Отключить уведомления',async()=>{
  try{const r=await navigator.serviceWorker?.getRegistration(),sub=await r?.pushManager?.getSubscription();
   if(sub){await sub.unsubscribe();state.textContent='Уведомления отключены.'}else state.textContent='Подписки нет: уведомления не приходят.'}
  catch(e){state.textContent='Не удалось проверить подписку.'}}));
 box.append(mk('h3','','Очередь без сети'));
 const q=mk('div');box.append(q);
 try{const l=window.NOXbus&&NOXbus.queue?await NOXbus.queue():[];
  if(!l.length)q.append(mk('p','','Очередь пуста.'));
  else{l.forEach(x=>q.append(mk('p','',String(x.cap||'команда'))));q.append(act('Отправить сейчас',async()=>{const r=await NOXbus.flush();state.textContent='Отправлено: '+(r.sent||0)+', осталось: '+(r.left||0)}))}
 }catch(e){q.append(mk('p','','Нет данных об очереди.'))}
 box.append(mk('h3','','На компьютере'));
 const url=location.origin+location.pathname+location.hash,qr=mk('div','h4-qr');
 box.append(act('Отправить ссылку раздела',async()=>{
  try{if(navigator.share)await navigator.share({title:'NOX',url});else{await navigator.clipboard.writeText(url);state.textContent='Ссылка скопирована.'}}catch(e){state.textContent=url}}));
 box.append(act('Показать QR-код',async()=>{
  try{await window.NOXneed('qrcode-generator/qrcode.js');const c=window.qrcode(0,'M');c.addData(url);c.make();
   const img=mk('img');img.alt='QR-код ссылки на этот раздел';img.src=c.createDataURL(5,8);qr.replaceChildren(img)}catch(e){qr.textContent=url}}),qr);
 box.append(mk('h3','','Ядра разума'));
 const cores=mk('div','h4-cores');
 ['CONSCIOUSNESS','ATLAS','VOICE','REFLECTION','CORE','NEXUS','FORGE'].forEach(n=>cores.append(act(n,()=>{state.textContent=n+': нет данных о состоянии ядра.'})));
 box.append(cores,state);
 NX.sheet({title:'Приложение NOX',content:box,snap:'full'});
};
/* кнопка на главной и значок очереди */
const openApp=act('Приложение: установка, уведомления, очередь',()=>NX.appPanel());openApp.className='h4-appb';
const start=document.getElementById('start');
if(start){const v=start.querySelector('.h3-more');v?v.before(openApp):start.append(openApp)}
const badge=act('',()=>NX.appPanel());badge.className='h4-queue';badge.hidden=true;document.body.append(badge);
const paintQ=n=>{badge.hidden=!n;badge.textContent='В очереди: '+n};
if(window.NOXbus){NOXbus.on&&NOXbus.on('queue',d=>paintQ(d&&d.count||0));NOXbus.queue&&NOXbus.queue().then(l=>paintQ(l.length),()=>{})}
/* новая версия приложения готова */
navigator.serviceWorker?.getRegistration().then(r=>{if(!r)return;r.addEventListener('updatefound',()=>{const w=r.installing;w&&w.addEventListener('statechange',()=>{
 if(w.state==='installed'&&navigator.serviceWorker.controller){const b=act('Доступна новая версия — обновить',()=>location.reload());b.className='h4-update';document.body.append(b)}})})}).catch(()=>{});

/* 8. Жесты: свайп от левого края открывает меню, потянуть вниз от верха — поиск */
let gx=0,gy=0,gs=0,atTop=false;
addEventListener('touchstart',e=>{const t=e.touches[0];gx=t.clientX;gy=t.clientY;gs=Date.now();const m=document.querySelector('main');atTop=(document.scrollingElement.scrollTop||0)<=0&&(!m||m.scrollTop<=0)},{passive:true});
addEventListener('touchend',e=>{
 if(Date.now()-gs>600||document.querySelector('dialog[open]'))return;const t=e.changedTouches[0],dx=t.clientX-gx,dy=t.clientY-gy;
 if(gx<=24&&dx>64&&Math.abs(dy)<40){NX.r2?NX.r2.set('ml',true):document.body.classList.add('menus');return}
 if(atTop&&dy>110&&Math.abs(dx)<40&&gy>60&&gy<220&&!e.target.closest('#sheet,#page,#log'))document.querySelector('#trust .q')?.click();
},{passive:true});
if(navigator.connection&&navigator.connection.saveData)document.body.classList.add('eco');
})();
