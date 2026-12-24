/* чат: markdown (marked + DOMPurify), копировать/повторить; телефон: вкладки и свайп по колонкам Резонанса, свайп вниз закрывает окно */
(()=>{
const log=document.getElementById('log'),reso=document.getElementById('reso');
if(log&&window.NOXneed)Promise.all([NOXneed('marked/marked.umd.js'),NOXneed('dompurify/purify.min.js')]).then(()=>{
 const html=t=>DOMPurify.sanitize(marked.parse(t,{breaks:true,gfm:true}),{FORBID_TAGS:['img','style','form','input','button','iframe','video','audio','source','svg'],FORBID_ATTR:['style','id']});
 const render=()=>{for(const m of log.querySelectorAll(':scope>.msg:not(.m2-card)')){if(m.querySelector(':scope>.md'))continue;const raw=m.textContent;if(!raw.trim())continue;
   const d=document.createElement('div');d.className='md';d.innerHTML=html(raw);d.querySelectorAll('a').forEach(a=>{a.target='_blank';a.rel='noopener noreferrer'});
   const act=document.createElement('span');act.className='acts';act.innerHTML=[['copy','Копировать'],['quote','Цитировать'],['pin','Закрепить'],...(m.classList.contains('me')?[['again','Повторить']]:[])].map(([c,n])=>`<button type="button" data-c="${c}" data-lv="1" aria-label="${n}" title="${n}"></button>`).join('');
   m.dataset.raw=raw;m.replaceChildren(d,act)}pins()};
 const bar=document.createElement('div');bar.className='pins';bar.setAttribute('aria-label','Закреплённые');log.before(bar);
 const short=t=>t.replace(/\s+/g,' ').trim().slice(0,70);
 function pins(){const l=[...log.querySelectorAll(':scope>.msg.pinned')],k=l.map(m=>m.dataset.raw).join('\u0001');if(bar.dataset.k===k)return;bar.dataset.k=k;
  bar.replaceChildren(...l.map(m=>{const b=document.createElement('button');b.type='button';b.dataset.lv='1';b.textContent='📌 '+short(m.dataset.raw||'');b.onclick=()=>m.scrollIntoView({block:'nearest'});return b}))}
 new MutationObserver(render).observe(log,{childList:true,subtree:true});render();
 log.addEventListener('click',e=>{const b=e.target.closest('[data-c]');if(!b)return;const m=b.closest('.msg'),raw=m.dataset.raw||m.textContent;
  if(b.dataset.c==='copy'){navigator.clipboard?.writeText(raw).catch(()=>{});b.classList.add('ok');setTimeout(()=>b.classList.remove('ok'),1200)}
  else if(b.dataset.c==='pin'){m.classList.toggle('pinned');pins();log.dispatchEvent(new Event('pinned'));m.append(document.createTextNode(''))}
  else if(b.dataset.c==='quote'){const i=log.parentElement.querySelector('form.ask input');if(i){i.value='> «'+short(raw)+'» — ';i.focus()}}
  else{const f=log.parentElement.querySelector('form.ask'),i=f&&f.querySelector('input');if(!i)return;i.value=raw;f.requestSubmit()}})}).catch(()=>{});
/* команды чата */
const HELP='/help — эта справка\n/clear — новый диалог\n/stop — STOP\n/export — диалог в отчёты';
document.addEventListener('submit',e=>{const f=e.target;if(!f.matches('#reso form.ask'))return;const i=f.querySelector('input'),v=(i?.value||'').trim();if(!v.startsWith('/'))return;e.preventDefault();e.stopImmediatePropagation();i.value='';
 const note=t=>{const d=document.createElement('div');d.className='msg';d.textContent=t;log.appendChild(d);log.scrollTop=1e9};
 if(v==='/clear')document.getElementById('nd')?.click();else if(v==='/stop')window.NOXrun('STOP');else if(v==='/export')window.NOXrun('экспорт диалога');else note(v==='/help'?HELP:'Нет такой команды.\n'+HELP)},true);
const box=reso&&reso.querySelector('.reso');
if(box){const cols=[...box.querySelectorAll(':scope>.col')],tabs=document.createElement('div');tabs.className='rtabs';tabs.setAttribute('role','tablist');
 tabs.innerHTML=['Диалоги','Команды','Чат','Заготовки','Виджеты'].map((n,i)=>`<button type="button" role="tab" data-lv="1" data-i="${i}">${n}</button>`).join('');box.before(tabs);
 const mark=i=>[...tabs.children].forEach((b,k)=>b.setAttribute('aria-selected',k===i));
 const show=(i,smooth)=>{const c=cols[i];if(!c)return;box.scrollTo({left:c.offsetLeft-box.offsetLeft,behavior:smooth?'smooth':'auto'});mark(i)};
 const mid=matchMedia('(min-width:701px) and (max-width:1180px)');
 const drawer=i=>{cols.forEach((c,k)=>c.classList.toggle('open',k===i&&i!==2));box.classList.toggle('drawn',i!==2);mark(i)};
 tabs.onclick=e=>{const b=e.target.closest('[data-i]');if(!b)return;const i=+b.dataset.i;if(mid.matches)drawer(cols[i].classList.contains('open')?2:i);else show(i,true)};
 mid.addEventListener('change',()=>drawer(2));
 addEventListener('keydown',e=>{if(e.key==='Escape'&&mid.matches)drawer(2)});
 box.addEventListener('click',e=>{if(mid.matches&&box.classList.contains('drawn')&&!e.target.closest('.col.open'))drawer(2)});
 box.addEventListener('scroll',()=>{const x=box.scrollLeft;let best=0;cols.forEach((c,i)=>{if(Math.abs(c.offsetLeft-box.offsetLeft-x)<Math.abs(cols[best].offsetLeft-box.offsetLeft-x))best=i});mark(best)},{passive:true});
 let first=false;new IntersectionObserver(e=>{if(e[0].isIntersecting&&!first&&innerWidth<=700){first=true;show(2)}}).observe(box);mark(2)}
/* свайп вниз по шапке окна */
const sh=document.getElementById('sheet');let y0=null;
sh&&sh.addEventListener('touchstart',e=>{y0=e.target.closest('header2')?e.touches[0].clientY:null},{passive:true});
sh&&sh.addEventListener('touchend',e=>{if(y0!==null&&e.changedTouches[0].clientY-y0>90)sh.hidden=true;y0=null},{passive:true});
})();

/* долгое нажатие (и правая кнопка) на плитке: быстрые действия */
(()=>{
const SEL='.tl[data-t],.st-t,.vk-sv button:not(.all)';let timer=0,x=0,y=0,fired=false,menu=null;
const close=()=>{menu?.remove();menu=null};
const name=t=>t.dataset.t||(t.innerText||t.textContent).trim().split('\n')[0].trim();
function open(t){close();const n=name(t);menu=document.createElement('div');menu.id='hold';menu.setAttribute('role','menu');menu.setAttribute('aria-label',n);
 const fav=()=>{try{return JSON.parse(localStorage.getItem('nox.pg.fav'))||[]}catch(e){return []}};
 menu.innerHTML='<div><h3></h3>'+[['open','Открыть'],['ask','Спросить в Резонансе'],['fav',fav().includes(n)?'Убрать из избранного':'В избранное'],['x','Отмена']].map(([k,v])=>`<button type="button" role="menuitem" data-lv="1" data-h="${k}">${v}</button>`).join('')+'</div>';
 menu.querySelector('h3').textContent=n;document.body.appendChild(menu);
 menu.onclick=e=>{const k=e.target.dataset.h;if(!k&&e.target!==menu)return;close();
  if(k==='open')t.click();
  if(k==='ask'){window.go('reso');const i=document.querySelector('#reso form.ask input');if(i){i.value=n+': ';setTimeout(()=>i.focus(),300)}}
  if(k==='fav'){let v=fav();v=v.includes(n)?v.filter(z=>z!==n):[n,...v];try{localStorage.setItem('nox.pg.fav',JSON.stringify(v))}catch(e){}}};
 menu.querySelector('button').focus()}
document.addEventListener('pointerdown',e=>{const t=e.target.closest(SEL);fired=false;if(!t||e.button)return;x=e.clientX;y=e.clientY;timer=setTimeout(()=>{fired=true;open(t)},400)},true);
document.addEventListener('pointermove',e=>{if(timer&&Math.hypot(e.clientX-x,e.clientY-y)>10)clearTimeout(timer)},true);
['pointerup','pointercancel','scroll'].forEach(n=>document.addEventListener(n,()=>clearTimeout(timer),true));
/* отпускание после долгого нажатия не должно открывать плитку */
document.addEventListener('click',e=>{if(fired&&!e.target.closest('#hold')){e.preventDefault();e.stopImmediatePropagation();fired=false}},true);
document.addEventListener('contextmenu',e=>{const t=e.target.closest(SEL);if(!t)return;e.preventDefault();clearTimeout(timer);if(!menu)open(t)},true);
addEventListener('keydown',e=>{if(e.key==='Escape')close()});
})();
