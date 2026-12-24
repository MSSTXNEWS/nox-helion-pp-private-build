/* H02. R3-025: крошки по таблице маршрутов и защита несохранённого при переходе по хэшу.
   Владелец экрана вызывает NOXx.setDirty(ключ, сохранить, сбросить) при изменениях и NOXx.clearDirty() после сохранения. */
(()=>{
const W=window,D=document,X=W.NOXx=W.NOXx||{};
const bar=D.createElement('nav');bar.id='h02-crumbs';bar.setAttribute('aria-label','Путь');bar.hidden=true;
D.body.appendChild(bar);
let dirty=null,last=location.hash;
function render(){
 const raw=(()=>{try{return decodeURIComponent(location.hash||'')}catch(e){return''}})();
 if(!raw.startsWith('#/')){bar.hidden=true;bar.innerHTML='';return}
 const parts=raw.slice(2).split('/').filter(Boolean);
 const items=[{t:'Главная',h:'#home'}];let acc='#/';
 parts.forEach((p,i)=>{acc+=(i?'/':'')+p;const a=X.byRoute?X.byRoute(acc):null;items.push({t:a?a.title:p,h:a?acc:''})});
 bar.innerHTML='';const ol=D.createElement('ol');
 items.forEach((it,i)=>{const li=D.createElement('li');const last=i===items.length-1;
  if(it.h&&!last){const a=D.createElement('a');a.href=it.h;a.textContent=it.t;li.appendChild(a)}
  else{const s=D.createElement('span');s.textContent=it.t;if(last)s.setAttribute('aria-current','page');li.appendChild(s)}
  ol.appendChild(li)});
 bar.appendChild(ol);bar.hidden=false;
}
X.setDirty=(key,save,reset)=>{dirty={key:String(key||'раздел'),save,reset}};
X.clearDirty=()=>{dirty=null};
/* переход с несохранёнными данными: откат хэша, затем Сохранить / Не сохранять / Отмена */
W.addEventListener('hashchange',async()=>{
 if(!dirty){last=location.hash;render();return}
 const target=location.hash,d=dirty;
 history.replaceState(null,'',last||location.pathname+location.search);
 const r=X.dirty?await X.dirty(d.key,d.save,d.reset):'cancel';
 if(r==='cancel')return;
 dirty=null;last=target;location.hash=target;
},true);
W.addEventListener('hashchange',()=>{if(!dirty)render()});
render();
X.crumbs=render;
})();
