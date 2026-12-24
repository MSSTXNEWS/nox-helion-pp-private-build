/* Все разделы: реестр по аудиту разделов (47 маршрутов веба) и «Сводке». Каждый раздел открывается отдельной страницей. Персоны не входят. */
(()=>{
const Q=s=>document.querySelector(s),QA=s=>[...document.querySelectorAll(s)],esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const G=[
['Сводка',[['Погода','helion','i:if-w'],['Карта осадков','chronos','i:if-map'],['Воздух и солнце','somnium','i:if-air'],['Курсы','e_training','i:if-fx'],['Новости','e_council','i:if-news'],['Время в мире','e_universe','i:if-time'],['Календарь','e_tasks2','cal'],['Калькулятор','e_board','i:if-calc']]],
['Разговор',[['Резонанс','chat','go:reso'],['Консилиум','e_council','open'],['Голос','e_voice','open'],['Заметки','e_books','notes'],['История','know','hist'],['Избранное','forge','fav'],['Поиск','know','find'],['Советники','e_council','srv:нужен статус советников с сервера']]],
['Работа',[['Задачи','e_tasks2','go:widgets'],['Брифинг','e_dispatch','brief'],['Доска','e_board','open'],['Доска мира','e_worlds','world'],['Проекты','e_projects','open'],['Диспетчер','e_dispatch','open'],['Расписание','tasks','open'],['События','e_voice','go:events'],['Журнал событий','e_new','log'],['Отчёты','e_projects','go:reports'],['Виджеты','e_board','go:widgets']]],
['Знания',[['Память','synapse','open'],['Библиотека','know','open'],['Книги','e_books','open'],['Анализ документа','e_books','doc'],['Граф доказательств','synapse','srv:нужен серверный граф доказательств'],['Страны и языки','e_worlds','lang'],['Обучение','e_training','open'],['Самомодель','e_mind','open']]],
['Ядра',[['Центр HELION','helion','hub'],['CONSCIOUSNESS','helion','core:CONSCIOUSNESS'],['ATLAS','e_worlds','core:ATLAS'],['VOICE','e_voice','core:VOICE'],['REFLECTION','e_mind','core:REFLECTION'],['CORE','chronos','core:CORE'],['NEXUS','synapse','core:NEXUS'],['FORGE','forge','core:FORGE']]],
['Творчество',[['Студии','studios','go:studios'],['Конструктор','e_universe','open:Конструктор вселенной'],['Ателье','e_atelier','open'],['Кинотеатр','e_cinema','open'],['Музыка','e_music','open'],['Холст','e_board','open'],['Редактор','e_books','open:Писатель'],['Бренд','e_atelier','open'],['Код-студия','chat','open:Код'],['Инструменты','e_board','go:funcs'],['Эффекты','forge','fx']]],
['Система',[['Статус NOX','server','srv:нужен ответ /api/nox/status'],['CPU · GPU · VRAM','server','srv:нужны показания сервера'],['Система','server','srv:нужны данные системы с сервера'],['Панели мозга','e_mind','srv:нужны данные сервера'],['Мониторинг','server','open'],['Центр загрузок','e_downloads','open'],['Установка','e_install','open'],['Безопасность','e_dispatch','srv:нужна очередь подтверждений с сервера'],['PC Control','e_install','srv:нужен NOX Companion на компьютере'],['Я и устройство','chronos','me'],['Настройки','e_universe','set'],['Правда о сборке','tasks','about'],['Роли','e_roles','go:rolesx'],['Функции','e_services','go:funcs']]]];
const ALL=G.flatMap(g=>g[1]);
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('nox.pg.'+k))??d}catch(e){return d}},save=(k,v)=>{try{localStorage.setItem('nox.pg.'+k,JSON.stringify(v))}catch(e){}};
const pg=document.createElement('div');pg.id='page';pg.hidden=true;pg.setAttribute('role','dialog');
pg.innerHTML='<div class="pg-hero"><i></i><button class="pg-back" aria-label="Назад">‹</button><h2></h2><button class="pg-fav" aria-label="В избранное">★</button></div><div class="pg-body"></div>';
document.body.appendChild(pg);const body=pg.querySelector('.pg-body');let moved=null,cur='',trail=[];/* откуда пришли: «‹» возвращает туда */
const restore=()=>{if(moved){moved[1].appendChild(moved[0]);moved=null}};
const close=()=>{restore();pg.hidden=true;cur='';trail=[]};
const show=(title,pic)=>{restore();cur=title;pg.hidden=false;pg.querySelector('h2').textContent=title;pg.querySelector('.pg-hero i').style.backgroundImage=`url(${pic}.jpg)`;pg.querySelector('.pg-fav').classList.toggle('on',load('fav',[]).includes(title));body.innerHTML='';body.scrollTop=0;document.body.classList.remove('menus')};
const card=h=>`<article class="if">${h}</article>`;
const links=l=>'<div class="pg-grid">'+l.map(([n,a])=>`<button data-pg="${esc(n)}"><i style="background-image:url(${a}.jpg)"></i><span>${esc(n)}</span></button>`).join('')+'</div>';
const R={
 index(){show('Все разделы','synapse');body.innerHTML='<input class="pg-q" placeholder="Найти раздел" aria-label="Найти раздел">'+G.map(([g,l])=>`<section class="pg-g"><h3>${g}</h3>${links(l)}</section>`).join('');
  body.querySelector('.pg-q').oninput=e=>{const q=e.target.value.toLowerCase();body.querySelectorAll('[data-pg]').forEach(b=>b.hidden=!b.dataset.pg.toLowerCase().includes(q));body.querySelectorAll('.pg-g').forEach(s=>s.hidden=!s.querySelector('[data-pg]:not([hidden])'))}},
 hub(){show('Центр HELION','helion');window.NOXx?.cores?.renderHub(body)},
 brief(){show('Брифинг','e_dispatch');window.NOXx?.attention?.briefing(body)},
 cal(){let d=new Date();const H=['1-1','1-2','1-3','1-4','1-5','1-6','1-7','1-8','2-23','3-8','5-1','5-9','6-12','11-4'];const draw=()=>{const y=d.getFullYear(),m=d.getMonth(),f=(new Date(y,m,1).getDay()+6)%7,n=new Date(y,m+1,0).getDate(),t=new Date();
   let h=['пн','вт','ср','чт','пт','сб','вс'].map(x=>`<small>${x}</small>`).join('')+'<span></span>'.repeat(f);for(let i=1;i<=n;i++){const w=(f+i-1)%7;h+=`<span class="${H.includes(m+1+'-'+i)?'hol':w>4?'we':''}${t.toDateString()===new Date(y,m,i).toDateString()?' today':''}">${i}</span>`}
   body.innerHTML=card(`<div class="cal-h"><button data-m="-1">‹</button><b>${d.toLocaleDateString('ru-RU',{month:'long',year:'numeric'})}</b><button data-m="1">›</button></div><div class="cal">${h}</div><p class="ifn">Выделены праздники РФ по дате, без переносов.</p>`);
   body.querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>{d=new Date(y,m+ +b.dataset.m,1);draw()})};draw()},
 hist(){const h=load('hist',[]);body.innerHTML=card(h.length?'<h3>Открытые разделы</h3>'+links(h.map(n=>ALL.find(a=>a[0]===n)).filter(Boolean)):'<p class="ifn">Пока пусто.</p>')},
 fav(){const f=load('fav',[]);body.innerHTML=card(f.length?links(f.map(n=>ALL.find(a=>a[0]===n)).filter(Boolean)):'<p class="ifn">Нажмите ★ на странице раздела, и он появится здесь.</p>')},
 notes(){window.NOXx?.notes?window.NOXx.notes.render(body):(body.innerHTML=card('<p class="ifn">Нет данных: модуль заметок не загрузился.</p>'))},
 world(){window.NOXx?.world?window.NOXx.world.render(body):(body.innerHTML=card('<p class="ifn">Нет данных: модуль доски не загрузился.</p>'))},
 find(){R.index();pg.querySelector('h2').textContent='Поиск';body.querySelector('.pg-q').focus()},
 log(){const o=QA('#events .row,#events li,#toasts .toast').map(e=>e.textContent.replace(/принято/i,'').trim()).filter(Boolean);body.innerHTML=card('<h3>События на этой странице</h3>'+(o.length?'<ul>'+o.map(x=>`<li>${esc(x)}</li>`).join('')+'</ul>':'<p class="ifn">Событий нет.</p>'))},
 doc(){body.innerHTML=card('<h3>Текстовый файл</h3><input type="file" accept=".txt,.md,.csv,.json"><div class="out"><p class="ifn">Файл читается только в браузере. PDF и разбор смысла требуют сервера.</p></div>');
   body.querySelector('input').onchange=async e=>{const f=e.target.files[0];if(!f)return;const t=await f.text(),w=(t.match(/\S+/g)||[]);const c={};w.forEach(x=>{const k=x.toLowerCase().replace(/[^a-zа-яё0-9-]/g,'');if(k.length>4)c[k]=(c[k]||0)+1});
   body.querySelector('.out').innerHTML=`<dl><dt>Слов</dt><dd>${w.length}</dd><dt>Строк</dt><dd>${t.split('\n').length}</dd><dt>Знаков</dt><dd>${t.length}</dd></dl><p class="ifn">Частые слова: ${esc(Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,12).map(x=>x[0]).join(', ')||'нет')}</p>`}},
 lang(){const n=new Intl.DisplayNames(['ru'],{type:'region'}),l=new Intl.DisplayNames(['ru'],{type:'language'});const C=[['RU','ru'],['BY','be'],['KZ','kk'],['ES','es'],['US','en'],['CN','zh'],['DE','de'],['FR','fr'],['TR','tr'],['AE','ar'],['IN','hi'],['JP','ja'],['BR','pt'],['IT','it']];body.innerHTML=card('<dl>'+C.map(([c,x])=>`<dt>${n.of(c)}</dt><dd>${l.of(x)}</dd>`).join('')+'</dl>')},
 fx(){body.innerHTML=card('<h3>Движение на странице</h3><button class="pg-btn" data-x="p">Пауза или пуск</button>');body.querySelector('[data-x]').onclick=()=>document.body.classList.toggle('paused')},
 set(){if(window.NOXx?.settings){window.NOXx.settings.render(body);return}body.innerHTML=card('<h3>Тема</h3><div class="pg-row">'+[['helion','HELION'],['chronos','CHRONOS'],['somnium','SOMNIUM'],['forge','FORGE'],['synapse','SYNAPSE'],['light','Свет']].map(([k,n])=>`<button class="pg-btn" data-k="${k}">${n}</button>`).join('')+'</div>');body.querySelectorAll('[data-k]').forEach(b=>b.onclick=()=>Q(`[data-theme-b="${b.dataset.k}"]`)?.click())},
 me(){const m=navigator.deviceMemory;body.innerHTML=card(`<h3>Это устройство (по данным браузера)</h3><dl><dt>Экран</dt><dd>${screen.width}×${screen.height}</dd><dt>Ядер</dt><dd>${navigator.hardwareConcurrency||'Нет данных'}</dd><dt>Память, ГБ</dt><dd>${m?'≈'+m:'Нет данных'}</dd><dt>Язык</dt><dd>${esc(navigator.language)}</dd><dt>Сеть</dt><dd>${navigator.onLine?'есть':'нет'}</dd></dl>`)},
 about(){body.innerHTML=card('<h3>Что это за копия</h3><p>Черновик интерфейса. NOX не подключён. Цифры с пометкой «пример» не настоящие.</p>')}
};
function open(name,back){if(!back){if(pg.hidden)trail=[];else if(cur&&cur!==name)trail.push(cur)}const x=ALL.find(a=>a[0]===name);if(name==='Все разделы'){R.index();return}if(!x)return;const[n,pic,how]=x;
 if(!['История','Избранное','Поиск'].includes(n))save('hist',[n,...load('hist',[]).filter(v=>v!==n)].slice(0,12));
 if(how.startsWith('go:')){close();document.body.removeAttribute('data-view');window.go(how.slice(3));return}
 if(how==='open'||how.startsWith('open:')){const t=how.slice(5)||n;const tile=Q(`.tl[data-t="${t}"],.card[data-go="${t}"]`)||QA('#services .card,.tl').find(b=>(b.querySelector('strong')?.textContent||b.dataset.t)===t);close();if(tile)tile.click();else window.NOXrun('открой '+t);return}
 show(n,pic);
 if(how.startsWith('i:')){const id=how.slice(2),a=document.getElementById(id);if(a){moved=[a,a.parentElement];body.appendChild(a);window.NOXinfo?.one(id)}return}
 if(how.startsWith('core:')){window.NOXx?.cores?.render(body,how.slice(5));return}
 if(how.startsWith('srv:')){body.innerHTML=card(`<h3>Нет данных</h3><p>Раздел ждёт сервер: ${esc(how.slice(4))}.</p>`);return}
 R[how]?.()}
window.NOXpage=n=>open(n);
pg.addEventListener('click',e=>{const b=e.target.closest('[data-pg]');if(b){open(b.dataset.pg);return}if(e.target.closest('.pg-back')){const p=trail.pop();p?open(p,true):close()}
 const f=e.target.closest('.pg-fav');if(f&&cur){let v=load('fav',[]);v=v.includes(cur)?v.filter(z=>z!==cur):[cur,...v];save('fav',v);f.classList.toggle('on',v.includes(cur))}});
addEventListener('keydown',e=>{if(e.key==='Escape')close()});
document.addEventListener('click',e=>{if(!pg.hidden&&e.target.closest('#dock,#rail'))close()},true);
const g0=window.go;window.go=t=>{if(t==='info'){open('Все разделы');return}if(!pg.hidden)close();g0(t)};
/* телефон: «Сервисы» = отдельные плитки сводки и вход во все разделы */
const sv=Q('.vk-sv');if(sv){sv.querySelector('h2').textContent='Сервисы';const grid=sv.querySelector('div');grid.innerHTML='';
 ['Погода','Курсы','Новости','Карта осадков','Задачи','Студии','Дашборды','Календарь'].forEach(n=>{const x=ALL.find(a=>a[0]===n)||[n,'e_mind'];const b=document.createElement('button');b.innerHTML=`<i style="background-image:url(${x[1]}.jpg)"></i><span>${n}</span>`;b.onclick=e=>{e.stopPropagation();n==='Дашборды'?window.go('dash'):open(n)};grid.appendChild(b)});
 sv.querySelector('.all')?.remove();const all=document.createElement('button');all.className='all';all.textContent='Все разделы';all.onclick=e=>{e.stopPropagation();open('Все разделы')};sv.appendChild(all)}
Q('#rail [data-r="funcs"]')?.addEventListener('click',e=>{e.stopImmediatePropagation();open('Все разделы')},true);
})();
