/* H05 · Резонанс и чат: панель состояния, STOP, «К последнему», ввод через NOXbus.turn. Файл: citadel/x/h05-main.js.
   Порядок: h05-main.js может грузиться раньше h05-state.js и h05-stream.js, поэтому обращения к ним только во время работы. */
(()=>{
'use strict';
const H=window.NOXh05=window.NOXh05||{};
H.follow=true;
function el(tag,cls,text){
 const e=document.createElement(tag);
 if(cls)e.className=cls;
 if(text!=null)e.textContent=text;
 return e;
}
function mount(){
 const log=document.getElementById('log');
 const col=log&&log.closest('.col');
 if(!log||!col||col.querySelector('.h05-head'))return null;
 /* заглушка макета «Это макет…» убирается: её место занимает честное состояние */
 [...log.children].forEach(c=>{if(c.classList.contains('msg'))c.remove()});
 const head=el('div','h05-head');
 const state=el('div','h05-state');
 state.setAttribute('role','status');
 state.setAttribute('aria-live','polite');
 const mod=el('div','h05-mod','Модерация: нет данных');
 const lat=el('div','h05-lat','Первое слово: нет данных');
 const stop=el('button','h05-stop tap','STOP');
 stop.type='button';
 stop.setAttribute('aria-label','STOP: остановить ответ');
 const end=el('button','h05-end tap','К последнему');
 end.type='button';
 end.hidden=true;
 head.append(state,mod,lat,stop,end);
 log.before(head);
 stop.addEventListener('click',()=>H.stop&&H.stop());
 /* шапка: общий STOP */
 end.addEventListener('click',()=>{
  log.scrollTop=log.scrollHeight;
  H.follow=true;
  end.hidden=true;
 });
 log.addEventListener('scroll',()=>{
  H.follow=log.scrollHeight-log.scrollTop-log.clientHeight<40;
  end.hidden=H.follow;
 },{passive:true});
 return head;
}
/* отправка через NOXbus.turn: submit в #reso перехватывается в фазе capture; команды «/» остаются за chat.js */
document.addEventListener('submit',e=>{
 const f=e.target;
 if(!(f instanceof HTMLFormElement)||!f.matches('form.ask'))return;
 /* поле на главной передаёт вопрос в чат Резонанса */
 if(!f.matches('#reso form.ask')){
  e.preventDefault();e.stopImmediatePropagation();
  const a=f.querySelector('input'),t=a?a.value.trim():'',r=document.querySelector('#reso form.ask'),b=r&&r.querySelector('input');
  if(t&&b){a.value='';b.value=t;window.go&&window.go('reso');r.requestSubmit()}
  return;
 }
 const i=f.querySelector('input');
 const v=i?i.value.trim():'';
 if(!v||v.startsWith('/'))return;
 e.preventDefault();
 e.stopImmediatePropagation();
 if(H.send&&H.send(v)&&i)i.value='';
},true);
/* STOP на странице (#stop) не выводит фейковый ответ: перехват в фазе capture */
document.addEventListener('click',e=>{
 const s=e.target&&e.target.closest?e.target.closest('#stop,#trust .st2'):null;
 if(!s)return;
 e.preventDefault();
 e.stopImmediatePropagation();
 H.stop&&H.stop(true);
 window.go&&window.go('reso');
},true);
/* Ctrl/Cmd+Shift+. — STOP, только когда ход идёт */
document.addEventListener('keydown',e=>{
 if(!e.defaultPrevented&&(e.ctrlKey||e.metaKey)&&e.shiftKey&&(e.code==='Period'||e.key==='.'||e.key==='>')&&H.busy){
  e.preventDefault();
  H.stop&&H.stop();
 }
});
/* инструменты чата (поиск, черновик, экспорт, вложения) грузятся после панели: index.html их не подключает */
function loadTools(){
 for(const src of ['x/h05-tools.js?v=3','x/h05-more.js?v=6']){
  if(document.querySelector('script[data-h05-src="'+src+'"]'))continue;
  const s=document.createElement('script');
  s.src=src;s.async=false;s.dataset.h05Src=src;
  document.head.appendChild(s);
 }
}
function init(){
 const head=mount();
 if(!head)return;
 loadTools();
 H.showLat&&H.showLat();
 const B=window.NOXbus;
 if(!B){
  H.set&&H.set('HOLD','NOXbus','адаптер связи не подключён: сервер NOX не вызывается');
  return;
 }
 const apply=l=>{
  const r=H.fromLink?H.fromLink(l):['HOLD','связь неизвестна'];
  H.set&&H.set(r[0],'NOXbus.link',r[1]);
 };
 apply(typeof B.link==='function'?B.link():'offline');
 if(typeof B.on==='function'){
  /* link приходит при каждом опросе: меняем состояние только при смене связи, чтобы не стирать «Ошибка» и «Остановлено» */
  let last=typeof B.link==='function'?B.link():'offline';
  B.on('link',l=>{if(l.link!==last&&!H.busy){last=l.link;apply(l.link)}});
  B.on('stop',d=>{if(d&&d.text&&H.note)H.note(d.text)});
 }
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>setTimeout(init,0));
else setTimeout(init,0);
})();
