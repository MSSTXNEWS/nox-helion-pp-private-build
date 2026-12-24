/* Окна студий (ref21–24): параметры сверху у каждой, список слоёв в правой панели там, где есть холст. Только вид и уже имеющиеся объекты. */
(()=>{
const sh=document.getElementById('sheet');if(!sh)return;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const load=k=>{try{return JSON.parse(localStorage.getItem('nox.sp.'+k))||{}}catch(e){return {}}},save=(k,v)=>{try{localStorage.setItem('nox.sp.'+k,JSON.stringify(v))}catch(e){}};
const R=(k,n,min,max,val,step=1)=>`<label>${n}<input type="range" data-sp="${k}" min="${min}" max="${max}" step="${step}" value="${val}"></label>`;
const kind=st=>st.querySelector('.rd-ed')?'doc':st.querySelector('.rd-flow')?'flow':st.querySelector('.rd-gjs,.rd-ex,.m2-view,canvas.m2-cv,.m2-seq')?'canvas':st.querySelector('textarea,.rd-code')?'text':'list';
const SET={doc:()=>R('fs','Кегль',12,24,15)+R('lh','Интервал',1.2,2.2,1.6,.1)+R('w','Ширина листа, %',50,100,100),
 flow:()=>R('h','Высота холста',280,720,420,20)+'<button type="button" data-z="zout" aria-label="Отдалить">−</button><button type="button" data-z="zin" aria-label="Приблизить">+</button>'+R('fs','Подписи',12,20,14),
 canvas:()=>R('w','Ширина холста, %',50,100,100),
 text:()=>R('fs','Кегль',12,22,14)+R('h','Высота поля',160,600,300,20),
 list:()=>R('fs','Кегль',12,20,14)+R('w','Ширина, %',50,100,100)};
function css(st,v){const s=st.style;[['fs',v.fs&&v.fs+'px'],['lh',v.lh],['w',v.w&&v.w+'%'],['h',v.h&&v.h+'px']].forEach(([k,x])=>{st.classList.toggle('sp-'+k,!!x);x?s.setProperty('--sp-'+k,x):s.removeProperty('--sp-'+k)})}
function top(box,st,name){if(st.querySelector(':scope>.sp-top'))return;
 const own=st.querySelector('.sp-top');if(own)return;
 const k=kind(st),v=load(name),t=document.createElement('div');t.className='sp-top';t.setAttribute('role','group');t.setAttribute('aria-label','Параметры');
 t.innerHTML=SET[k]()+'<button type="button" data-dock aria-pressed="true">Панель справа</button>';
 t.querySelectorAll('[data-sp]').forEach(i=>{if(v[i.dataset.sp])i.value=v[i.dataset.sp]});css(st,v);
 t.addEventListener('input',e=>{const p=e.target.dataset.sp;if(!p)return;e.stopPropagation();v[p]=e.target.value;save(name,v);css(st,v)});
 t.addEventListener('change',e=>e.stopPropagation());
 t.addEventListener('click',e=>{e.stopPropagation();const x=e.target.closest('button');if(!x)return;
  if(x.dataset.z)st.querySelector(`[data-a=${x.dataset.z}]`)?.click();
  if(x.hasAttribute('data-dock')){const off=box.classList.toggle('sp-nodock');x.setAttribute('aria-pressed',!off)}});
 st.prepend(t)}
/* слои: Konva — список самого редактора; схемы — узлы; конструктор сайтов — блоки; дорожки музыки и видео */
function items(st){
 const a=[...st.querySelectorAll('.rd-layers button')];
 if(st.querySelector('.rd-stage'))return a.map(b=>({n:b.textContent.trim(),on:b.classList.contains('on'),go:()=>b.click()}));
 const f=st.querySelector('.rd-flow');if(f)return [...f.querySelectorAll('.drawflow-node')].map(n=>({n:n.querySelector('input[df-name]')?.value||'Узел',on:n.classList.contains('selected'),go:()=>{const i=n.querySelector('input[df-name]');i.scrollIntoView({block:'nearest'});i.focus()}}));
 const g=st.querySelector('.rd-gjs');if(g){const ed=window.grapesjs?.editors?.find(x=>g.contains(x.getContainer())||x.getContainer()===g);if(!ed)return [];const sel=ed.getSelected();return ed.getWrapper().components().map(c=>({n:c.getName(),on:c===sel,go:()=>ed.select(c)}))}
 const ex=st.querySelector('.rd-ex');if(ex){const a=ex.noxApi?.api?.();if(!a)return [];const sel=a.getAppState().selectedElementIds||{},N={rectangle:'Прямоугольник',ellipse:'Эллипс',diamond:'Ромб',arrow:'Стрелка',line:'Линия',freedraw:'Карандаш',text:'Текст',image:'Картинка',frame:'Рамка'};
  return a.getSceneElements().map((o,i)=>({n:(N[o.type]||o.type)+(o.text?' «'+o.text.slice(0,16)+'»':' '+(i+1)),on:!!sel[o.id],go:()=>a.updateScene({appState:{selectedElementIds:{[o.id]:true}}})})).reverse()}
 const tr=[...st.querySelectorAll('.m2-seq>b,.m2-tl>*,.m2-strip>*')];
 return tr.map((e,i)=>({n:(e.querySelector('b,span,small,label')?.textContent||e.textContent).trim().slice(0,24)||'Дорожка '+(i+1),go:()=>e.scrollIntoView({block:'nearest',inline:'nearest'})}))}
function layers(box,st){const side=box.querySelector(':scope>.rf-side');if(!side||!st.querySelector('.rd-stage,.rd-flow,.rd-gjs,.rd-ex,.m2-seq,.m2-tl'))return;
 let s=side.querySelector('.sp-layers');if(!s){s=document.createElement('section');s.className='sp-layers';s.innerHTML='<h3>Слои</h3><ol></ol>';side.prepend(s);s.addEventListener('click',e=>{e.stopPropagation();const b=e.target.closest('[data-i]');if(b)s._l[+b.dataset.i]?.go()})}
 const l=items(st),key=JSON.stringify(l.map(x=>[x.n,!!x.on]));s._l=l;if(s.dataset.k===key)return;s.dataset.k=key;
 s.querySelector('ol').innerHTML=l.length?l.map((x,i)=>`<li><button type="button" data-i="${i}" class="${x.on?'on':''}">${esc(x.n)}</button></li>`).join(''):'<li>Слоёв пока нет</li>'}
let timer=0;
const studios=()=>new Set([...document.querySelectorAll('#studios .tl')].map(t=>t.dataset.t));
function run(){timer=0;if(sh.hidden)return;const box=sh.querySelector('.box'),st=box?.querySelector(':scope>.m2-st'),name=box?.querySelector('header2 h2')?.textContent;
 if(!st||!name||!st.children.length||st.querySelector(':scope>.m2-n:only-child')||!(sh.classList.contains('rf-studio')||studios().has(name)))return;
 top(box,st,name);layers(box,st)}
sh.addEventListener('nox-ex',()=>{if(!timer)timer=setTimeout(run,250)});
new MutationObserver(()=>{if(!timer)timer=setTimeout(run,250)}).observe(sh,{childList:true,subtree:true,attributes:true,attributeFilter:['class','hidden']});
})();
