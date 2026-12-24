/* H03 · главная: чипы разделов, приветствие и пульс, «Сейчас в NOX», закреплённое, миры, «Активные сейчас», «Ещё на главной»,
   4 вида и материалы плиток, живая графика, долгое нажатие → карточка. Данные только из NOXbus и этого браузера. */
(()=>{
'use strict';
const st=document.getElementById('start');if(!st||st.querySelector('.h3n'))return;
const X=window.NOXx=window.NOXx||{};
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const btn=(x,fn,c)=>{const b=el('button',c||'',x);b.type='button';b.addEventListener('click',fn);return b};
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}};
const save=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const bus=()=>window.NOXbus;
const open=n=>{const t=$$('.tl[data-t]').find(x=>x.dataset.t===n);t?t.click():window.NOXpage&&NOXpage(n)};
const sec=(cls,title)=>{const s=el('section','h3n '+cls);if(title)s.append(el('h2','',title));return s};
const call=(cap,fn)=>{const B=bus();if(!B||!B.call)return;B.call(cap,{}).then(e=>{if(e&&e.state==='ok')fn(e.data)},()=>{})};
const list=d=>Array.isArray(d)?d:d&&(d.items||d.changes||d.events||d.processes||d.notifications)||[];
const label=x=>String(typeof x==='string'?x:x.title||x.name||x.text||x.what||'').slice(0,140);

/* чипы разделов: липкие, с подсветкой текущего */
const nav=el('div','h3n h3-chips');nav.setAttribute('role','navigation');nav.setAttribute('aria-label','Разделы главной');
/* приветствие по времени и пульс */
const hi=sec('h3-brief');
const hr=+new Intl.DateTimeFormat('ru-RU',{hour:'numeric',hourCycle:'h23'}).format(new Date());
const hello=el('h2','',hr<5?'Доброй ночи':hr<12?'Доброе утро':hr<18?'Добрый день':'Добрый вечер');
if(!customElements.get('nox-pulse'))customElements.define('nox-pulse',class extends HTMLElement{
 connectedCallback(){if(!this.firstChild)this.innerHTML='<svg viewBox="0 0 120 24" preserveAspectRatio="none" aria-hidden="true"><path d="M0 12H120"/></svg><small>Нет данных</small>'}
 set data(v){const a=(v||[]).filter(n=>isFinite(n)).slice(-40);if(a.length<2)return;const max=Math.max(...a,1);
  $('path',this).setAttribute('d',a.map((n,i)=>(i?'L':'M')+(i*120/(a.length-1)).toFixed(1)+' '+(22-n/max*20).toFixed(1)).join(''));$('small',this).textContent='События NOX'}
});
const pulse=document.createElement('nox-pulse'),did=el('div','h3-did');
did.append(el('p','mu','Нет данных: журнал NOX не получен.'));
const ini=el('label','h3-ini'),iniC=el('input');iniC.type='checkbox';iniC.checked=!!load('nox.initiatives',false);
const iniT=el('span','',''),paintIni=()=>{iniT.textContent='Инициативы NOX: '+(iniC.checked?'включены здесь; сервер ещё не подтверждает (HOLD)':'выключены')};
iniC.onchange=()=>{save('nox.initiatives',iniC.checked);paintIni()};paintIni();ini.append(iniC,iniT);
hi.append(hello,pulse,el('h3','','Что NOX делал, пока вас не было'),did,ini);
/* Сейчас в NOX: Swiper */
const now=sec('h3-now','Сейчас в NOX'),sw=el('div','swiper'),wr=el('div','swiper-wrapper');sw.append(wr);now.append(sw);
const slides=items=>{wr.replaceChildren(...(items.length?items:['Нет данных']).slice(0,3).map(t=>el('article','swiper-slide',t)));sw._s&&sw._s.update()};
slides([]);
const took=d=>{const l=list(d).map(label).filter(Boolean);if(!l.length)return;slides(l);did.replaceChildren(...l.slice(0,5).map(t=>el('p','',t)));
 const h=$('#start .st-hero strong,#start .st-hero h2');if(h&&h.textContent==='Событий нет')h.textContent=l[0]};
setTimeout(()=>{call('notify.list',took);call('changes.get',took)},1500);
if(window.NOXneed)Promise.all([NOXneed('swiper/swiper-bundle.min.js'),NOXneed('swiper/swiper-bundle.min.css')]).then(()=>{if(window.Swiper)sw._s=new Swiper(sw,{slidesPerView:1.15,spaceBetween:8})}).catch(()=>{});
let seen=[];const B=bus();B&&B.on&&B.on('events',d=>{took(d);seen.push(list(d).length);pulse.data=seen});
/* закреплённое */
const pin=sec('h3-pin','Закреплённое'),pl=el('div','h3-row');pin.append(pl);
const drawPins=()=>{const p=load('nox.pin',[]);pl.replaceChildren(...(p.length?p.map(n=>btn(n,()=>open(n))):[el('p','mu','Долгое нажатие на плитку → «Закрепить».')]))};
drawPins();addEventListener('storage',drawPins);addEventListener('nox:pin',drawPins);
/* миры: открывают раздел, тему не меняют */
const worlds=sec('h3-worlds','Миры'),wl=el('div','h3-row');
['helion','chronos','somnium'].forEach(w=>{const b=btn(w.toUpperCase(),()=>window.go&&go('worlds'));b.style.backgroundImage=`linear-gradient(#0000 40%,#000d),url(${w}.jpg)`;wl.append(b)});
worlds.append(wl);
/* активные сейчас */
const act=sec('h3-act','Активные сейчас'),al=el('div','h3-two');al.append(el('p','mu','Нет данных: список процессов не получен.'));act.append(al);
setTimeout(()=>call('system.processes',d=>{const l=list(d).map(label).filter(Boolean);if(l.length)al.replaceChildren(...l.slice(0,8).map(t=>el('p','',t)))}),2000);

/* 4 вида и материалы плиток */
const views=el('div','h3n h3-views');
const pick=(key,attr,opts)=>{const row=el('div','h3-row');opts.forEach(([v,n])=>row.append(btn(n,()=>{document.body.dataset[attr]=v;save(key,v);mark()})));
 const mark=()=>[...row.children].forEach((b,i)=>b.setAttribute('aria-pressed',opts[i][0]===(document.body.dataset[attr]||opts[0][0])));
 document.body.dataset[attr]=load(key,opts[0][0]);mark();return row};
views.append(el('h3','','Вид плиток'),pick('nox.view','view',[['vk','VK'],['dodo','Dodo'],['fluent','Fluent'],['mobile','Список']]),
 el('h3','','Материал'),pick('nox.material','material',[['solid','Плотный'],['warm','Тёплый'],['glass','Стекло'],['touch','Крупный']]),
 el('h3','','Раскладка'),pick('nox.home.mode','home',[['grid','Сетка'],['shelf','Полки']]));

/* «Ещё на главной»: до 600 px лишнее свёрнуто */
const more=btn('',()=>{const on=st.classList.toggle('h3-all');save('nox.home.all',on);paintMore()},'h3n h3-more');
const paintMore=()=>{more.textContent=st.classList.contains('h3-all')?'Свернуть главную ▴':'Ещё на главной ▾';more.setAttribute('aria-expanded',st.classList.contains('h3-all'))};
st.classList.toggle('h3-all',!!load('nox.home.all',false));paintMore();

/* порядок: чипы после поля вопроса; брифинг после «Продолжить» */
const ask=$('.st-ask',st);ask?ask.after(nav):st.prepend(nav);
const run=$('.st-run',st),sv=$('.vk-sv',st);
(run||sv||st.lastElementChild).after(more,hi,now,pin,worlds,act,views);
[['Сейчас','.st-hero'],['Приборы','.h4-rings'],['Сервисы','.vk-sv'],['Продолжить','.st-run'],['Брифинг','.h3-brief'],['Миры','.h3-worlds'],['Вид','.h3-views']].forEach(([n,q])=>{
 const b=btn(n,()=>{const t=$(q,st);if(!t)return;if(!t.offsetHeight){st.classList.add('h3-all');paintMore()}t.scrollIntoView({block:'start',behavior:'smooth'})});b.dataset.q=q;nav.append(b)});
const io=new IntersectionObserver(es=>es.forEach(e=>{if(!e.isIntersecting)return;$$('button',nav).forEach(b=>b.classList.toggle('on',e.target.matches(b.dataset.q)))}),{rootMargin:'-120px 0px -60% 0px'});
setTimeout(()=>$$('button',nav).forEach(b=>{const t=$(b.dataset.q,st);t&&io.observe(t)}),800);

/* живая графика плиток (не данные): общий цикл NOXx.live, не более 40 */
const G=['spark','pulse','orbit','wave','ring'];
const live=()=>$$('#start .vk-sv>div>button').forEach((b,i)=>{if($('.h3g',b)||i>=20)return;const g=el('b','h3g g-'+G[i%5]);g.setAttribute('aria-hidden','true');g.append(el('u'));b.append(g);X.live&&X.live(g)});
setTimeout(live,1200);

/* долгое нажатие 400 мс (мышь: наведение) → карточка: Открыть / Закрепить / Ещё */
X.card=name=>{
 const box=el('div','h3-card'),close=()=>box.closest('dialog')?.close(),p=load('nox.pin',[]);
 const tile=$$('.tl[data-t]').find(t=>t.dataset.t===name),sub=tile&&$('small',tile);
 if(sub)box.append(el('p','',sub.textContent));
 box.append(btn('Открыть',()=>{close();open(name)}));
 box.append(btn(p.includes(name)?'Открепить':'Закрепить',()=>{const q=load('nox.pin',[]),k=q.indexOf(name);k>=0?q.splice(k,1):q.push(name);save('nox.pin',q);dispatchEvent(new Event('nox:pin'));close()}));
 const rows=(X.actions?X.actions():[]).filter(a=>a.title===name).slice(0,6);
 box.append(btn('Ещё',function(){this.remove();rows.forEach(a=>{const r=btn(a.run?a.title+' · '+a.class:'HOLD: '+a.holdReason,()=>{close();a.run()});r.disabled=!a.run;box.append(r)});if(!rows.length)box.append(el('p','mu','Других действий в реестре нет'))}));
 X.sheet?X.sheet({title:name,content:box,snap:'half'}):open(name);
};
let timer=0,x=0,y=0,fired=false;
st.addEventListener('pointerdown',e=>{const t=e.target.closest('.vk-sv>div>button,.st-run button');fired=false;if(!t)return;x=e.clientX;y=e.clientY;
 timer=setTimeout(()=>{fired=true;X.card(($('span',t)||t).textContent.trim())},400)});
st.addEventListener('pointermove',e=>{if(Math.hypot(e.clientX-x,e.clientY-y)>10)clearTimeout(timer)},{passive:true});
['pointerup','pointercancel'].forEach(n=>st.addEventListener(n,()=>clearTimeout(timer)));
addEventListener('scroll',()=>clearTimeout(timer),{capture:true,passive:true});
addEventListener('click',e=>{if(fired&&e.target.closest('.vk-sv>div>button,.st-run button')){e.preventDefault();e.stopImmediatePropagation();fired=false}},true);
})();

/* H03, внутренние страницы: мини-шапка с графическими ссылками (R2-HOME-08), пресеты миров (R1-UX2-03),
   подпись локального списка ролей (R3-081), «Рядом в группе» (R3-024), Ctrl-клик — в новой вкладке. */
(()=>{
'use strict';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const L=[['Главная','helion','home'],['Резонанс','chat','reso'],['Роли','e_roles','rolesx'],['Студии','e_studios2','studios'],['Функции','forge','funcs'],['Миры','chronos','worlds'],['Дашборды','server','dash'],['Задачи','e_tasks2','widgets'],['Отчёты','e_board','reports'],['События','e_new','events'],['Погода','e_universe','p:Погода'],['Новости','know','p:Новости'],['Настройки','e_services','p:Настройки']];
const mount=()=>{
 const pg=document.getElementById('page');
 if(pg){const add=()=>{if(pg.hidden||$(':scope>.h3-mini',pg))return;const n=el('div','h3-mini');n.setAttribute('role','navigation');n.setAttribute('aria-label','Разделы');
   L.forEach(([t,i,to])=>{const b=el('button','',t);b.type='button';b.style.backgroundImage=`linear-gradient(#0003,#000c),url(${i}.jpg)`;
    b.onclick=()=>{if(to.startsWith('p:'))window.NOXpage&&NOXpage(to.slice(2));else{pg.querySelector('.pg-back,[data-close]')?.click();pg.hidden=true;window.go&&go(to)}};n.append(b)});
   pg.firstElementChild?pg.firstElementChild.after(n):pg.append(n)};
  new MutationObserver(add).observe(pg,{childList:true,attributes:true,attributeFilter:['hidden']});add()}
 const worlds=$('#worlds'),wl=$('#wl');
 if(worlds&&wl&&!$('.h3-presets',worlds)){
  const box=el('div','h3-presets');box.append(el('h3','','Пресеты миров'));const st=el('p','mu','');st.setAttribute('role','status');
  [['helion','Работа','поиск, задачи, память'],['chronos','Время','расписание, напоминания'],['somnium','Покой','сон, заметки'],['forge','Мастерская','код, сборка'],['synapse','Знания','библиотека, граф связей']].forEach(([w,n,tools])=>{
   const b=el('button','',w.toUpperCase()+' · '+n);b.type='button';b.onclick=()=>{if(typeof window.world==='function')window.world(w);try{localStorage.setItem('nox.world.preset',JSON.stringify({theme:w,voice:null,tools,memory:null}))}catch(e){}
    st.textContent='Тема применена. Инструменты: '+tools+'. Голос и память пресета — HOLD: сервер не подтвердил смену режима.'};box.append(b)});
  box.append(st);worlds.append(box)}
 const rx=$('#rolesx');if(rx&&!$('.h3-local',rx))($('h2',rx)||rx.firstElementChild).after(el('p','h3-local mu','Локальный список ролей: список с сервера не получен.'));
};
setTimeout(mount,1800);
const sheet=$('#sheet');
if(sheet)new MutationObserver(()=>{
 const h=sheet.querySelector('header2 h2');if(!h||$('.h3-near',sheet))return;
 const tile=$$('.tl[data-t]').find(t=>t.dataset.t===h.textContent),shelf=tile&&tile.closest('.shelf,.run');if(!shelf)return;
 const near=el('div','h3-near');near.append(el('h3','','Рядом в группе'));
 $$('.tl[data-t]:not([aria-hidden])',shelf).filter(t=>t!==tile).slice(0,6).forEach(t=>{const b=el('button','',t.dataset.t);b.type='button';b.onclick=()=>t.click();near.append(b)});
 if(near.children.length>1)sheet.querySelector('header2').parentElement.append(near);
}).observe(sheet,{childList:true,subtree:true});
document.addEventListener('click',e=>{const t=(e.ctrlKey||e.metaKey)&&e.target.closest('.tl[data-t]');if(!t)return;e.preventDefault();e.stopImmediatePropagation();
 window.open(location.pathname+'?tile='+encodeURIComponent(t.dataset.t),'_blank','noopener')},true);
const q=new URLSearchParams(location.search).get('tile');
if(q)setTimeout(()=>$$('.tl[data-t]').find(t=>t.dataset.t===q)?.click(),2500);
})();

/* H03 · R1-FUN-02: карта связей реестра (Cytoscape): группы ↔ сущности, «Связанное» и обратные ссылки. Связи только из разметки и реестра. */
(()=>{
'use strict';
const X=window.NOXx=window.NOXx||{},$$=(s,r=document)=>[...r.querySelectorAll(s)];
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
X.graph=()=>{
 const box=el('div','h3-graph'),cv=el('div','h3-cy'),info=el('div','h3-list'),names=new Map(),edges=[];
 [['#studios','Студии'],['#rolesx','Роли'],['#funcs','Функции']].forEach(([s,root])=>{
  $$(s+' .shelf').forEach(sh=>{const g=(sh.querySelector('h3')?.textContent||root).trim(),gid=root+': '+g;
   $$('.tl[data-t]:not([aria-hidden])',sh).forEach(t=>{const n=t.dataset.t;if(!names.has(gid))names.set(gid,1),edges.push([root,gid]);names.set(n,0);edges.push([gid,n])})});
  names.set(root,2)});
 box.append(cv,info);
 if(!X.sheet)return;
 X.sheet({title:'Карта связей',content:box,snap:'full'});
 const uniq=[...new Set(edges.map(e=>e.join('\u0001')))].map(k=>k.split('\u0001'));
 window.NOXneed('cytoscape/cytoscape.min.js').then(()=>{
  const cy=window.cytoscape({container:cv,elements:[...[...names].map(([id,k])=>({data:{id,k}})),...uniq.map(([a,b])=>({data:{source:a,target:b}}))],
   style:[{selector:'node',style:{'background-color':'#ff8a3d',label:'data(id)',color:'#ece8e2','font-size':10,width:12,height:12,'min-zoomed-font-size':7}},{selector:'node[k>0]',style:{width:22,height:22,'background-color':'#a2441a'}},{selector:'edge',style:{width:1,'line-color':'#ff8a3d55'}},{selector:'.dim',style:{opacity:.15}}],
   layout:{name:'cose',animate:false,padding:8},pixelRatio:1});
  const pick=id=>{const n=cy.getElementById(id);cy.elements().addClass('dim');n.closedNeighborhood().removeClass('dim');cy.center(n);
   info.replaceChildren(el('h3','',id));const tile=$$('.tl[data-t]').find(t=>t.dataset.t===id);
   if(tile){const o=el('button','','Открыть');o.type='button';o.onclick=()=>{box.closest('dialog')?.close();tile.click()};info.append(o)}
   info.append(el('p','mu','Связанное и обратные ссылки:'));n.neighborhood('node').forEach(m=>{const b=el('button','',m.id());b.type='button';b.onclick=()=>pick(m.id());info.append(b)})};
  cy.on('tap','node',e=>pick(e.target.id()));
 }).catch(()=>{cv.textContent='Граф не построен: библиотека не загрузилась.'});
};
const v=document.querySelector('#start .h3-views');
if(v){const b=el('button','h3-graphb','Карта связей');b.type='button';b.onclick=()=>X.graph();v.append(b)}
})();
