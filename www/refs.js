/* По референсам владельца: стартовый экран из живых плиток (Windows/Xbox/Steam), показатели на дашборде (мобильные панели) */
(()=>{
const q=s=>document.querySelector(s);
const tasks=()=>{try{return JSON.parse(localStorage.getItem('nox.tasks')||'[]').filter(t=>Array.isArray(t)?!t[1]:!t.done).length}catch(e){return 0}};
const G=[['Разговор и дело',[['reso','Резонанс','chat','l','Пять колонок'],['widgets','Задачи','e_tasks2','m',()=>tasks()?tasks()+' открыто':'Открытых нет'],['c-voice','Голос','e_voice','s'],['events','События','e_new','s','Нет данных'],['c-council','Консилиум','e_council','s'],['c-board','Доска','e_board','s'],['c-projects','Проекты','e_projects','w']]],
['Творчество',[['studios','Студии','e_studios2','l','24 студии'],['rolesx','Роли','e_roles','m','Каталог'],['c-atelier','Ателье','e_atelier','s'],['c-music','Музыка','e_music','s'],['c-cinema','Кинотеатр','e_cinema','s'],['c-worlds','Миры','e_worlds','s']]],
['Знания и система',[['dash','Дашборды','server','w','Нет данных · сервер не подключён'],['c-library','Библиотека','know','m'],['c-memory','Память','synapse','m'],['c-training','Обучение','e_training','s'],['c-mind','Самомодель','e_mind','s'],['reports','Отчёты','e_downloads','s'],['funcs','Функции','e_services','s'],['c-swarm','Рой','e_dispatch','w','Нет данных']]]];
const C=['#a8481b','#5c4324','#3b3f45','#6b2f2a','#1c1a18'];let k=0;
const tile=([to,n,a,size,info])=>{const t=typeof info==='function'?info():info||'';
 return `<button class="st-t sz-${size}${to==='reso'?' st-reso':''}" data-to="${to}" style="--c:${C[k++%C.length]}"><b style="background-image:url(${a}.jpg)"></b><span><strong>${n}</strong>${size==='s'?'':`<small>${t}</small>`}</span></button>`};
const st=document.createElement('section');st.id='start';
st.innerHTML=`<div class="st-head"><h1>NOX</h1><span class="st-clock"></span></div><div class="st-ask"></div><div class="st-groups">${G.map(([h,l])=>`<div class="st-g"><h2>${h}</h2><div class="st-grid">${l.map(tile).join('')}</div></div>`).join('')}</div>`;
const home=q('#home');home.before(st);
const ask=home.querySelector('form.ask');if(ask)st.querySelector('.st-ask').appendChild(ask);
home.querySelectorAll('video').forEach(v=>v.pause());
st.addEventListener('click',e=>{const b=e.target.closest('.st-t');if(!b)return;const to=b.dataset.to;if(document.getElementById(to)||document.getElementById('c-'+to))go(to);else NOXrun('открой '+b.textContent.trim().toLowerCase())});
const clock=()=>st.querySelector('.st-clock').textContent=new Date().toLocaleString('ru-RU',{weekday:'long',day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'});clock();setInterval(clock,30000);
/* дашборд: ряд показателей. Только настоящие значения: задачи из localStorage; остальное «Нет данных» (без выдуманных искр) */
const dg=q('#dash .dg');if(dg){const row=document.createElement('div');row.className='kpi';
 const K=[['Задачи в работе',()=>String(tasks())],['Ответ, с',()=>'Нет данных'],['Загрузка карты',()=>'Нет данных'],['Память',()=>'Нет данных']];
 row.innerHTML=K.map(([n,f])=>`<div class="k"><small>${n}</small><strong>${f()}</strong></div>`).join('');dg.before(row);
}
})();
/* №25 и №7/9/11: картинка «Сейчас в NOX», «Продолжить», категории, миры, левая рейка на компьютере */
(()=>{
const q=s=>document.querySelector(s),st=q('#start');if(!st)return;
const hero=document.createElement('div');hero.className='st-hero';
hero.innerHTML='<b class="raw" style="background-image:url(pics/cine_tower_grid.webp)"></b><div><small>Сейчас в NOX</small><strong>Событий нет</strong></div>';
st.querySelector('.st-ask').after(hero);
const DEF=[['Писатель','e_books'],['Дизайнер','e_atelier'],['Код','e_board'],['Видео','e_cinema'],['Музыка','e_music'],['Игры','e_dispatch'],['Данные','server'],['Голос','e_voice']];
const run=document.createElement('div');run.className='st-run';
run.innerHTML='<h2>Продолжить</h2><div>'+DEF.map(([n,a])=>`<button data-open="${n}"><i style="background-image:url(${a}.jpg)"></i><span>${n}</span></button>`).join('')+'</div>';
hero.after(run);
const groups=[...st.querySelectorAll('.st-g')];
const chips=document.createElement('div');chips.className='st-chips';
chips.innerHTML=['Все',...groups.map(g=>g.querySelector('h2').textContent)].map((n,i)=>`<button data-g="${i-1}"${i?'':' class="on"'}>${n}</button>`).join('');
run.after(chips);
const W=[['HELION','helion','helion'],['CHRONOS','chronos','chronos'],['SOMNIUM','somnium','somnium'],['FORGE','forge','forge'],['SYNAPSE','synapse','synapse']];
const worlds=document.createElement('div');worlds.className='st-worlds';
worlds.innerHTML='<h2>Миры</h2><div>'+W.map(([n,k,a])=>`<button data-world="${k}"><i style="background-image:url(${a}.jpg)"></i><span>${n}</span></button>`).join('')+'</div>';
st.appendChild(worlds);
st.addEventListener('click',e=>{const c=e.target.closest('[data-g]'),o=e.target.closest('[data-open]'),w=e.target.closest('[data-world]');
 if(c){chips.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b===c));groups.forEach((g,i)=>g.style.display=+c.dataset.g<0||+c.dataset.g===i?'':'none')}
 if(o){const t=q(`#studios .tl[data-t="${o.dataset.open}"]`);t?t.click():go('studios')}
 /* на главной темы не меняем (слово владельца): плитка мира ведёт в раздел «Миры» */
 if(w)window.go('worlds')});
const rail=document.createElement('div');rail.id='rail';rail.setAttribute('role','navigation');rail.setAttribute('aria-label','Разделы');
const RL=[['Главная','helion','home'],['Сервисы','e_services','funcs'],['Роли','e_roles','rolesx'],['Миры','e_worlds','worlds'],['Темы','e_universe','themes'],null,['Новое','e_new','new'],['Задачи','e_tasks2','widgets'],['Библиотека','know','c-library']];
rail.innerHTML=RL.map(x=>x?`<button data-r="${x[2]}"><i style="background-image:url(${x[1]}.jpg)"></i><span>${x[0]}</span></button>`:'<hr>').join('');
document.body.appendChild(rail);
rail.addEventListener('click',e=>{const b=e.target.closest('[data-r]');if(!b)return;const r=b.dataset.r;
 if(r==='themes'){e.stopPropagation();document.body.classList.toggle('menus')}else if(r==='new'){go('home');st.querySelector('.st-ask input')?.focus()}else go(r==='home'?'home':r)});
const g0=window.go;window.go=t=>{if(t==='home'){document.body.removeAttribute('data-view');g0(t);q('#main').scrollTo({top:0});return}g0(t)};
/* №12/14/15/17/18: в центре дашборда карта, справа кольцо, слева лента событий */
const dg=q('#dash .dg');if(dg){const map=document.createElement('div');map.className='pn p-map';
 map.innerHTML='<h3>Карта роя<i>нет связи</i></h3><p>Нет данных: карта появится после подключения сервера.</p>';
 const feed=document.createElement('div');feed.className='pn p-feed';feed.innerHTML='<h3>Лента событий<i>нет связи</i></h3><p>Событий нет. Появятся после подключения сервера.</p>';
 dg.prepend(feed,map);
 }
/* №21–24: окно студии — инструменты слева, холст, свойства справа, лента снизу */
const sh=q('#sheet');if(sh)new MutationObserver(()=>{const box=sh.querySelector('.box');if(sh.hidden||!box)return;
 const h=box.querySelector('header2');if(!h||box.querySelector(':scope>.rf-side'))return;
 const isStudio=/Студия|studio/i.test(h.querySelector('p')?.textContent||'');sh.classList.toggle('rf-studio',isStudio);if(!isStudio)return;
 setTimeout(()=>{if(box.querySelector(':scope>.rf-side'))return;const bar=box.querySelector('.m2-bar');const rail=document.createElement('div');rail.className='rf-rail';
  /* панель остаётся внутри тела окна: на нём висят обработчики */
  const body=box.querySelector(':scope>.m2-st');if(!bar||!body)return;rail.appendChild(bar);body.prepend(rail);
  const side=document.createElement('div');side.className='rf-side';const name=h.querySelector('h2').textContent;
  side.innerHTML=`<section><h3>Свойства</h3><dl><dt>Студия</dt><dd>${name}</dd><dt>Сервер</dt><dd>Нет данных</dd><dt>Ответ NOX</dt><dd>после подключения</dd></dl></section><section><h3>Версии</h3><p>Пока нет сохранённых версий</p></section>`;
  const tape=document.createElement('div');tape.className='rf-tape';tape.innerHTML='<small>Лента: история действий этого окна</small><ol></ol>';
  box.append(side,tape);
  box.addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.classList.contains('x'))return;const li=document.createElement('li');li.textContent=new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})+' · '+b.textContent.trim();tape.querySelector('ol').prepend(li)});},60)}).observe(sh,{attributes:true,childList:true,subtree:true});
})();
/* телефон по мотивам мобильного ВК: истории сверху, сетка «Сервисы», квадратные формы */
(()=>{
const st=document.querySelector('#start');if(!st||!matchMedia('(max-width:700px)').matches)return;
const S=[['HELION','helion','helion'],['CHRONOS','chronos','chronos'],['SOMNIUM','somnium','somnium'],['FORGE','forge','forge'],['SYNAPSE','synapse','synapse']];
const row=document.createElement('div');row.className='vk-st';
row.innerHTML=S.map((s,i)=>`<button data-i="${i}"><i style="background-image:url(${s[1]}.jpg)"></i><span>${s[0]}</span></button>`).join('');
st.querySelector('.st-ask').before(row);
const V=[['Задачи','e_tasks2','widgets'],['Роли','e_roles','rolesx'],['Студии','synapse','studios'],['Дашборды','e_mind','dash'],['Отчёты','know','reports'],['События','e_voice','events'],['Функции','e_services','funcs'],['Миры','e_worlds','worlds']];
const g=document.createElement('div');g.className='vk-sv';
g.innerHTML='<h2>Сервисы</h2><div>'+V.map(v=>`<button data-go="${v[2]}"><i style="background-image:url(${v[1]}.jpg)"></i><span>${v[0]}</span></button>`).join('')+'</div>';
st.querySelector('.st-hero').after(g);
const view=document.createElement('div');view.id='story';view.hidden=true;view.innerHTML='<div class="bars"></div><i></i><h3></h3><button aria-label="Закрыть">✕</button><p></p>';document.body.appendChild(view);
let n=0,tm;const show=i=>{clearTimeout(tm);if(i<0)i=0;if(i>=S.length){view.hidden=true;return}n=i;view.hidden=false;
 view.querySelector('.bars').innerHTML=S.map((_,k)=>`<b class="${k<i?'done':k===i?'run':''}"></b>`).join('');
 view.querySelector('i').style.backgroundImage=`url(${S[i][1]}.jpg)`;view.querySelector('h3').textContent=S[i][0];view.querySelector('p').textContent='Нажмите справа или слева, чтобы листать';tm=setTimeout(()=>show(i+1),5000)};
row.onclick=e=>{const b=e.target.closest('button');if(b)show(+b.dataset.i)};
view.onclick=e=>{if(e.target.closest('button')){clearTimeout(tm);view.hidden=true}else show(n+(e.clientX<innerWidth/3?-1:1))};
g.onclick=e=>{const b=e.target.closest('[data-go]');if(b)go(b.dataset.go)};
})();
/* ref25: на телефоне карточки с графиками. ref22: у «Резонанса» строка состояния и метки HUD */
(()=>{
const q=s=>document.querySelector(s);
const spark=(k,f)=>{let p='M0 40';for(let i=0;i<=20;i++)p+=` L${i*8} ${(22+12*Math.sin(i*.7+k)+6*Math.sin(i*1.9+k*3)).toFixed(1)}`;return `<svg viewBox="0 0 160 46" preserveAspectRatio="none"><path d="${p} L160 46 L0 46Z" fill="${f}33"/><path d="${p.replace('M0 40 L','M')}" fill="none" stroke="${f}" stroke-width="2"/></svg>`};
const tasks=()=>{try{return JSON.parse(localStorage.getItem('nox.tasks')||'[]').filter(t=>Array.isArray(t)?!t[1]:!t.done).length}catch(e){return 0}};
const hero=q('#start .st-hero');if(hero&&matchMedia('(max-width:700px)').matches){const m=document.createElement('div');m.className='m25';
 m.innerHTML=[['Задачи в работе',String(tasks()),'widgets'],['Ответ, с','Нет данных','reso'],['Загрузка карты','Нет данных','dash'],['Память','Нет данных','dash']].map(c=>`<button data-go="${c[2]}"><small>${c[0]}</small><b>${c[1]}</b></button>`).join('');
 hero.after(m);m.onclick=e=>{const b=e.target.closest('[data-go]');if(b)go(b.dataset.go)}}
const r=q('#reso');if(r){const h=document.createElement('div');h.className='r22';h.innerHTML='<span>ЛЕНТА</span><i></i><span class="r22-t"></span><span>NOX: нет связи</span>';
 (r.querySelector('h2')||r.firstElementChild).after(h);const t=()=>h.querySelector('.r22-t').textContent=new Date().toLocaleTimeString('ru-RU');t();setInterval(t,1000)}
})();
