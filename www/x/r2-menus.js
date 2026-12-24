/* R2 · тонкий адаптер меню на @zag-js (MIT, vendor/zag): dialog — выезжающие панели, menu — радиальное меню.
   Кто и когда открывает (наведение, край, клики) решают прежние menus.js, x/h02-edges.js, x/h02-catmenu.js, dock.js:
   они зовут NOXx.r2.set(id,open). Классы body и hidden сохранены: по ним стоят стили и стек Esc/«назад» в pwa.js.
   Без vendor/zag прежние файлы работают по-старому. */
(()=>{
const Z=window.ZAG,D=document,B=D.body;
if(!Z)return;
const X=window.NOXx=window.NOXx||{};
const {VanillaMachine,normalizeProps,spreadProps}=Z;
const byId=i=>D.getElementById(i);
const attrs=p=>Object.fromEntries(Object.entries(p).filter(([k])=>k==='role'||k==='data-state'||k==='tabindex'));
const PANELS={
  ml:{is:()=>B.classList.contains('menus'),dom:v=>B.classList.toggle('menus',v)},
  mt:{is:()=>B.classList.contains('h2m-t'),dom:v=>edge('t',v)},
  mb:{is:()=>B.classList.contains('h2m-b'),dom:v=>edge('b',v)},
  h2cat:{is:()=>{const s=byId('h2cat');return!!s&&!s.hidden},dom:v=>{const s=byId('h2cat');if(s)s.hidden=!v;B.classList.toggle('h2c-on',v)}}
};
function edge(w,v){
  if(v){B.classList.remove(w==='t'?'h2m-b':'h2m-t');B.classList.add('h2m','h2m-'+w)}
  else{B.classList.remove('h2m-'+w);if(!B.classList.contains('h2m-t')&&!B.classList.contains('h2m-b'))B.classList.remove('h2m')}
}
const reg={};
/* панели h02 создаются позже (x/h02-main.js), поэтому машина заводится при первом обращении */
function get(id){
  if(reg[id])return reg[id];
  const o=PANELS[id],el=byId(id);if(!o||!el)return null;
  const p={open:false};
  const outside=id==='mt'||id==='mb';
  const svc=new VanillaMachine(Z.dialog.machine,{
    id:'r2-'+id,ids:{content:id},modal:false,trapFocus:false,preventScroll:false,restoreFocus:false,
    closeOnEscape:false,/* Esc ведёт pwa.js: один слой за нажатие */
    closeOnInteractOutside:outside,
    onRequestDismiss:e=>e.preventDefault(),
    onFocusOutside:e=>e.preventDefault(),
    onPointerDownOutside:e=>{const t=e.detail.originalEvent.target;if(t.closest&&t.closest('#mt,#mb,.h2e'))e.preventDefault()},
    onInteractOutside:e=>{if(!e.defaultPrevented&&o.is())set(id,false)}/* клик мимо — закрыть */
  });
  const paint=()=>spreadProps(el,attrs(Z.dialog.connect(svc.service,normalizeProps).getContentProps()));
  svc.subscribe(paint);svc.start();paint();
  p.sync=v=>{if(v===p.open)return;p.open=v;svc.service.send({type:v?'OPEN':'CLOSE'})};
  return reg[id]=p;
}
function set(id,v){
  const o=PANELS[id];if(!o)return;v=!!v;
  if(v&&(id==='mt'||id==='mb')){const other=id==='mt'?'mb':'mt';if(o&&PANELS[other].is())set(other,false)}
  const p=get(id);o.dom(v);if(p)p.sync(v);
}
/* внешний код (pwa.js, more.js, refs.js, wow.js) меняет классы напрямую — машина следует за ним */
const follow=()=>Object.keys(PANELS).forEach(id=>{const v=PANELS[id].is();if(v||reg[id]){const p=get(id);p&&p.sync(v)}});
const mo=new MutationObserver(follow);
mo.observe(B,{attributes:true,attributeFilter:['class']});
const watchCat=()=>{const s=byId('h2cat');if(s)mo.observe(s,{attributes:true,attributeFilter:['hidden']});return!!s};
if(!watchCat()){const w=new MutationObserver(()=>{if(watchCat())w.disconnect()});w.observe(B,{childList:true})}
/* радиальное меню: кнопки и дугу строит dock.js, клавиатуру и выбор ведёт zag menu */
let rad=null,seq=0;
function radial(fan,pick){
  shutRadial();
  const uid='h4-radial-'+(++seq);
  const svc=new VanillaMachine(Z.menu.machine,{id:uid,ids:{content:uid},'aria-label':'Быстрые разделы',closeOnSelect:true,
    onSelect:d=>pick(d.value)});
  const api=()=>Z.menu.connect(svc.service,normalizeProps);
  const paint=()=>{
    const {style,hidden,...content}=api().getContentProps();
    spreadProps(fan,content);
    fan.querySelectorAll('button[data-route]').forEach(b=>spreadProps(b,api().getItemProps({value:b.dataset.route})));
  };
  const off=svc.subscribe(paint);
  svc.start();api().setOpen(true);paint();
  rad={svc,off};
}
function shutRadial(){if(!rad)return;const r=rad;rad=null;r.svc.stop()}
X.r2={set,radial,shutRadial,isOpen:id=>!!(reg[id]&&reg[id].open)};
})();
