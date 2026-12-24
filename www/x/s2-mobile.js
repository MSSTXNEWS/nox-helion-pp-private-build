/* S2 — тонкий адаптер: NOXx.sheet на телефоне (≤600px) → pure-web-bottom-sheet (MIT). Шире — прежний лист H04.
   Системное «назад» (Android/жест) закрывает верхний лист. Текст — только textContent. */
(()=>{
const NX=window.NOXx=window.NOXx||{};
const phone=matchMedia('(max-width:600px)');
import(new URL('vendor/bottom-sheet/browser.min.js',document.baseURI)).then(m=>{
 m.registerSheetElements();
 const old=NX.sheet, stack=[];
 const mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
 NX.sheet=function(o){
  if(!phone.matches&&old)return old(o);
  o=o||{};
  const d=mk('dialog','s2-dlg'),mgr=mk('bottom-sheet-dialog-manager'),sh=mk('bottom-sheet');
  sh.setAttribute('swipe-to-dismiss','');sh.setAttribute('nested-scroll','');sh.tabIndex=0;
  const PCT={peek:'20%',half:'55%',full:'100%'};
  const want=PCT[o.snap]?o.snap:'half';
  for(const k of ['full','half','peek']){const p=mk('div');p.slot='snap';p.style.setProperty('--snap',PCT[k]);if(k===want)p.className='initial';sh.append(p)}
  const head=mk('div','s2-head');head.slot='header';
  const x=mk('button','','Закрыть');x.type='button';
  head.append(mk('h2','',typeof o.title==='string'?o.title:''),x);
  const body=mk('div','s2-body');
  if(o.content instanceof Node)body.append(o.content);else body.textContent=typeof o.content==='string'?o.content:'';
  sh.append(head,body);d.append(sh);mgr.append(d);document.body.append(mgr);
  const shut=()=>{if(d.open)d.close()};
  x.onclick=shut;
  d.addEventListener('close',()=>{mgr.remove();const i=stack.indexOf(shut);if(i>=0)stack.splice(i,1);dispatchEvent(new CustomEvent('nox:layer',{detail:{layer:'h4-sheet',open:false}}))});
  d.showModal();stack.push(shut);
  dispatchEvent(new CustomEvent('nox:layer',{detail:{layer:'h4-sheet',open:true}}));
  const setSnap=k=>{const i=['peek','half','full'].indexOf(k);if(i>=0&&sh.snapToPoint)sh.snapToPoint(i+1)};
  return{el:d,close:shut,setSnap};
 };
 /* кнопка «назад» в APK: Capacitor App-плагина нет, поэтому слушаем Escape и popstate */
 addEventListener('popstate',()=>{const f=stack[stack.length-1];if(f)f()});
}).catch(e=>console.warn('S2: нижний лист не загружен, работает прежний',e));
})();
