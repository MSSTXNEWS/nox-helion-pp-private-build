/* H02. W-07: выезжающие меню сверху (20 значков инструментов) и снизу (основные кнопки и Резонанс).
   Левое меню (#ml) задаёт menus.js. Верхнее и нижнее открываются по наведению мыши и по клику на край; слой в стеке pwa.js — класс body.h2m. */
(()=>{
const W=window,D=document,X=W.NOXx=W.NOXx||{};
const PH={"Браузер":"globe","Поиск по всему":"magnifying-glass","Файлы":"folder","Голос":"microphone","Камера":"camera","Календарь":"calendar-blank","Карты":"map-trifold","Коннекторы":"plugs-connected","Уведомления":"bell","NOW":"clock","Timeline":"chart-bar","Права":"lock","STOP":"stop-circle","Undo":"arrow-u-up-left","Назад":"arrow-left","Домой":"house","Меню":"list","Категории":"squares-four","Заметки":"note","Настройки":"gear"};
const svg=(p,n)=>`<svg data-r3-icon="${n}" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
/* 20 значков: 17 глобальных инструментов (R2-NAV-12) и три служебных: Категории, Заметки, Настройки */
const TOOLS=[
 ['Браузер','<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>'],
 ['Поиск по всему','<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>'],
 ['Файлы','<path d="M3 6h7l2 2h9v11H3z"/>'],
 ['Голос','<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>'],
 ['Камера','<rect x="3" y="7" width="18" height="13" rx="2"/><circle cx="12" cy="13" r="3.5"/><path d="M8 7l1.5-3h5L16 7"/>'],
 ['Календарь','<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'],
 ['Карты','<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14"/>'],
 ['Коннекторы','<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/><path d="M8 7l8 10"/>'],
 ['Уведомления','<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>'],
 ['NOW','<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'],
 ['Timeline','<path d="M4 12h16M7 8v8M12 6v12M17 9v6"/>'],
 ['Права','<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>'],
 ['STOP','<rect x="6" y="6" width="12" height="12" rx="1.5"/>'],
 ['Undo','<path d="M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3"/>'],
 ['Назад','<path d="M15 6l-6 6 6 6"/>'],
 ['Домой','<path d="M3 11 12 4l9 7v9h-6v-6H9v6H3z"/>'],
 ['Меню','<path d="M4 7h16M4 12h16M4 17h16"/>'],
 ['Категории','<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'],
 ['Заметки','<path d="M5 3h10l4 4v14H5z"/><path d="M9 12h6M9 16h6"/>'],
 ['Настройки','<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>']
];
/* Переходы по разделам через ссылки меню; остальное — по названию из реестра */
const go=id=>{const a=D.querySelector(`a[href="#${id}"]`);if(a)a.click()};
const toast=t=>X.toast&&X.toast(t);
const LOCAL={
 'Назад':()=>W.history.back(),
 'Домой':()=>go('home'),
 'Меню':()=>D.getElementById('menu')?.click(),
 'Категории':()=>X.catMenu?X.catMenu.open():toast('Категории: меню не подключено'),
 'Заметки':()=>W.NOXpage?W.NOXpage('Заметки'):toast('Заметки: нет данных'),
 'Настройки':()=>W.NOXpage?W.NOXpage('Настройки'):toast('Настройки: нет данных')
};
function act(t){
 if(LOCAL[t])return LOCAL[t]();
 const a=X.actions?X.actions().find(x=>x.title===t):null;
 if(a&&a.run)return a.run();
 if(a)return toast('HOLD: '+(a.holdReason||'нет обработчика'));
 toast(t+': нет данных, сервер не подключён');
}
/* Нижние основные кнопки; Резонанс — крупная */
const zen=v=>D.body.classList.toggle('chat',!!v);const rl=r=>()=>{zen(0);D.querySelector(`#rail [data-r="${r}"]`)?.click()};
zen(matchMedia('(min-width:701px)').matches&&(!location.hash||location.hash==='#reso'));
/* низ: один ряд — по 10 разделов с боков, в центре круг «Резонанс»; верх: значки и кружки цвета */
const page=n=>()=>{zen(0);const t=D.querySelector(`.tl[data-t="${n}"]`);if(t){t.scrollIntoView({block:'center'});t.click()}else W.NOXpage?W.NOXpage(n):toast(n+': нет данных')};
const L=[['Писатель','pics/func_00.webp'],['Креатив','pics/func_02.webp','Генератор бизнес-идей'],['Видео','pics/func_03.webp','Кинотеатр'],['Переводчик','pics/func_05.webp','Перевод'],['Ателье','pics/func_06.webp'],['Музыка','pics/func_07.webp'],['Код','pics/func_08.webp'],['Игры','pics/func_10.webp'],['Сайты','pics/func_11.webp'],['Приложения','pics/func_12.webp','Мобильные приложения']];
const Rr=[['Юрист','pics/func_13.webp','Юридическая'],['Консилиум','pics/func_14.webp'],['Роли','pics/cine_monolith_s.webp'],['Задачи','e_tasks2.jpg'],['Диспетчер','pics/cine_stairs_s.webp'],['Доска','pics/main_07.webp'],['Проекты','pics/cine_bridge_s.webp'],['Библиотека','know.jpg'],['Память','server.jpg'],['Разделы','e_new.jpg']];
/* мозаика разделов: плитки разного размера с живыми фото */
const MZ=[['Резонанс','cine_dome_s',4,3],['Писатель','cine_bayon_s',3,2],['Видео','fon_arena',2,3,'Кинотеатр'],['Музыка','cine_pillars_s',3,2],
['Дизайн','cine_ellora_hall_s',2,2,'Дизайнер'],['Код','cine_angkor_terraces_s',2,2],['Перевод','cine_petra_street_s',2,1],['Фото','cine_stairs_s',2,1],
['Сайты','cine_gate_s',3,2],['Игры','cine_taprohm_s',2,2],['Приложения','cine_porto_cloister_s',2,2,'Мобильные приложения'],['Юридическая','cine_tower_grid_s',3,1],['Бизнес-идеи','cine_bridge_s',2,2,'Генератор бизнес-идей'],
['Исследования','fon_korabli',3,1],['Стратегия','cine_hero_fx_s',2,1],['Данные','cine_chester_s',2,2],['Диаграммы','cine_glass_s',2,1],['Карта знаний','main_00',3,2],['Обучение','fon_bastion',2,1],
['Голос','cine_monolith_s',1,2],['3D','cine_zeus_s',2,2],['Консилиум','cine_gate_fx_s',2,2],['Роли','fon_kanyon',2,3],['Задачи','cine_constantine_s',3,2],['Диспетчер','cine_concrete_prow_s',2,1],['Доска','cine_petra_tomb_s',2,1],
['Проекты','cine_ellora_rock_s',2,2],['Библиотека','cine_metapontum_s',3,1],['Память','cine_bixby_s',2,1],['Ателье','cine_aigosthena_s',2,2],['Миры','cine_guard_s',3,2],['Мониторинг','cine_hero_s',2,1],
['Дашборды','cine_dome_s',2,1],['Отчёты','cine_bayon_s',2,1],['Новости','fon_arena',3,1],['Погода','cine_pillars_s',2,1],['Календарь','cine_ellora_hall_s',2,1],['Бренд','cine_angkor_terraces_s',2,1]];
const mz=D.createElement('div');mz.id='mz';mz.hidden=true;
mz.innerHTML='<div class="mzh"><b>Разделы</b><span id="mzq"></span><button type="button" aria-label="Закрыть">✕</button></div><div class="mzg">'+MZ.map(([t,p,w,h],i)=>`<button type="button" data-z="${i}" style="grid-column:span ${w};grid-row:span ${h};--d:${14+(i*7)%13}s;--w:-${(i*3)%11}s"><i style="background-image:url(pics/${p}.webp)"></i><span>${t}</span></button>`).join('')+'</div>';
D.body.appendChild(mz);
const mzo=()=>{zen(0);mz.hidden=false;fetch('swarm.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).then(j=>{D.getElementById('mzq').textContent=j?`Рой на ${j.at}: задач ${j.tasks}, взято в очередь ${j.queued}, с готовым результатом ${j.done}`:'Рой: нет данных'}).catch(()=>{D.getElementById('mzq').textContent='Рой: нет данных'})};
mz.addEventListener('click',e=>{if(e.target.closest('.mzh button')){mz.hidden=true;return}const b=e.target.closest('[data-z]');if(!b)return;const [t,,,,n]=MZ[+b.dataset.z];mz.hidden=true;if(t==='Резонанс'){go('reso');zen(1)}else if(t==='Дашборды'){go('dash')}else page(n||t)()});
D.addEventListener('keydown',e=>{if(e.key==='Escape')mz.hidden=true});
const BOT=[...L,...Rr].map(([t,img,n])=>[t,page(n||t),'',img]);
const zi=BOT.findIndex(x=>x[0]==='Разделы');BOT[zi][1]=mzo;
BOT.push(['Резонанс',()=>{go('reso');zen(1)},'big','']);
const btn=i=>{const [t,,c,img]=BOT[i];return `<button type="button" class="h2m-main ${c}" data-b="${i}" title="${t}">${c?'<b></b><b></b><b></b>':`<i style="background-image:url(${img})"></i>`}<span>${t}</span></button>`};
const ten=a=>Array.from({length:10},(_,i)=>btn(a+i)).join('');
const extra=[['Разделы',mzo],['Главная',rl('home')],['Дашборды',()=>{zen(0);go('dash')}],['Отчёт',()=>W.NOXrun&&W.NOXrun('Отчёт')],['Задача',()=>W.NOXrun&&W.NOXrun('Новая задача')]];
const dot=(a,v,c,n)=>`<button type="button" class="h2m-dot" ${a}="${v}" style="--c:${c}" title="${n}" aria-label="${n}"></button>`;
const dots=[['nox','#d9a45a','Чёрная лава'],['ruby','#ff4d63','Рубин'],['emerald','#2fd08a','Изумруд'],['sapphire','#5b8cff','Сапфир'],['amethyst','#b77cff','Аметист'],['light','#f2e8d5','Свет']].map(([k,c,n])=>dot('data-theme-b',k,c,n)).join('')+'<em></em>'+[['Янтарь','#ff9d3d'],['Кровь','#ff5b4d'],['Медь','#e1ad56'],['Олива','#b6c45a'],['Сталь','#5fc3d6']].map(([n,c])=>dot('data-color-b',n,c,n)).join('');
const mk=(id,cls,label,html)=>{const n=D.createElement('aside');n.id=id;n.className='h2m-p '+cls;n.setAttribute('aria-label',label);n.innerHTML=html;D.body.appendChild(n);return n};
mk('mt','h2m-t','Значки инструментов',`<div class="h2m-row">${extra.map(([t],i)=>`<button type="button" class="h2m-i h2m-x" data-x="${i}">${t}</button>`).join('')}${TOOLS.map(([t,p])=>`<button type="button" class="h2m-i" data-tool="${t}" aria-label="${t}" title="${t}">${svg(p,PH[t])}<span>${t}</span></button>`).join('')}</div><div class="h2m-dots">${dots}</div>`);
mk('mb','h2m-b','Разделы',`<div class="h2m-row">${ten(0)}${btn(20)}${ten(10)}</div>`);
const edge=(cls,label)=>{const e=D.createElement('div');e.className='h2e '+cls;e.setAttribute('aria-hidden','true');e.title=label;D.body.appendChild(e);return e};
const et=edge('h2e-t','Значки инструментов'),eb=edge('h2e-b','Основные кнопки');
const top=D.getElementById('mt'),bot=D.getElementById('mb');
let tm=0;
const show=w=>{clearTimeout(tm);if(X.r2)return X.r2.set('m'+w,true);D.body.classList.add('h2m');D.body.classList.toggle('h2m-t',w==='t');D.body.classList.toggle('h2m-b',w==='b')};
const hide=()=>{clearTimeout(tm);if(X.r2){X.r2.set('mt',false);X.r2.set('mb',false);return}D.body.classList.remove('h2m','h2m-t','h2m-b')};
const later=()=>{clearTimeout(tm);tm=setTimeout(hide,350)};
[[et,'t'],[eb,'b']].forEach(([e,w])=>{
 e.addEventListener('pointerenter',ev=>{if(ev.pointerType==='mouse')show(w)});
 e.addEventListener('pointerleave',ev=>{if(ev.pointerType==='mouse')later()});
 e.addEventListener('click',()=>{const open=D.body.classList.contains('h2m')&&D.body.classList.contains(w==='t'?'h2m-t':'h2m-b');open?hide():show(w)});
});
[top,bot].forEach(p=>{p.addEventListener('pointerenter',ev=>{if(ev.pointerType==='mouse')clearTimeout(tm)});p.addEventListener('pointerleave',ev=>{if(ev.pointerType==='mouse')later()})});
top.addEventListener('click',e=>{const x=e.target.closest('[data-x]');if(x){hide();setTimeout(extra[+x.dataset.x][1],0);return}const b=e.target.closest('[data-tool]');if(!b)return;const t=b.dataset.tool;hide();setTimeout(()=>act(t),0)});
bot.addEventListener('click',e=>{const b=e.target.closest('[data-b]');if(!b)return;const f=BOT[+b.dataset.b][1];mz.hidden=true;hide();setTimeout(f,0)});
/* Касание или клик мимо меню закрывает его */
D.addEventListener('pointerdown',e=>{if(X.r2||!D.body.classList.contains('h2m'))return;/* с zag клик мимо закрывает он */if(e.target.closest('#mt,#mb,.h2e'))return;hide()},true);
X.edgeMenus={show,hide,act};
})();
