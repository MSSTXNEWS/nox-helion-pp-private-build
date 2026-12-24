/* Парные монолитные меню: левое и правое открываются вместе, рисованные прямоугольные кнопки, без прокрутки */
(()=>{
const B=(t,n,a)=>`<a href="#${t}" class="mb" style="--i:var(--n)"><b style="background-image:url(${a}.jpg)"></b><u style="-webkit-mask-image:url(${a}.png);mask-image:url(${a}.png)"></u><span>${n}</span></a>`;
const L=[['home','Главная','helion'],['reso','Резонанс','chat'],['dash','Дашборды','server'],['studios','Студии','e_studios2'],['rolesx','Роли','e_roles'],['widgets','Задачи','e_tasks2'],['c-board','Доска','e_board'],['c-projects','Проекты','e_projects'],['c-council','Консилиум','e_council'],['c-voice','Голос','e_voice'],['c-dispatch','Диспетчер','e_dispatch'],['events','События','e_new'],['reports','Отчёты','e_downloads'],['funcs','Функции','e_services'],['mainx','Разделы','e_worlds']];
const R=[['c-library','Библиотека','know'],['c-memory','Память','synapse'],['c-books','Книги','e_books'],['c-mind','Самомодель','e_mind'],['c-training','Обучение','e_training'],['c-universe','Вселенная','e_universe'],['c-atelier','Ателье','e_atelier'],['c-music','Музыка','e_music'],['c-cinema','Кинотеатр','e_cinema'],['worlds','Миры','e_worlds'],['c-monitor','Мониторинг','server'],['c-swarm','Рой','tasks'],['c-downloads','Загрузки','e_downloads'],['c-install','Установка','e_install'],['services','Сервисы','e_services']];
const mk=(id,label,head,list,foot)=>{const n=document.createElement('aside');n.id=id;n.className='mm';n.setAttribute('aria-label',label);n.innerHTML=`<div class="mh">${head}</div><div class="mg">${list.map((x,i)=>B(...x).replace('var(--n)',i)).join('')}</div><div class="mf">${foot}</div>`;document.body.appendChild(n);const e=document.createElement('div');e.className='me '+id;document.body.appendChild(e);return[n,e]};
const rings=['Карта','VRAM','RAM','Диск'].map(n=>`<span class="rg" style="--v:0"><i>?</i>${n}</span>`).join('');
const [l,le]=mk('ml','Разделы',rings+'<small>нет данных</small>',L,'<button class="tap" data-run="STOP">STOP</button><button class="tap" data-run="Отчёт">Отчёт</button><button class="tap" data-run="Новая задача">+ Задача</button>');
const [r,re]=mk('mr','Разделы, продолжение','<span class="sw">'+[['helion','HELION'],['chronos','CHRONOS'],['somnium','SOMNIUM'],['forge','FORGE'],['synapse','SYNAPSE']].map(([k,n])=>`<button data-w="${k}">${n}</button>`).join('')+'</span><button class="mx" aria-label="Закрыть"><span data-r3-icon="x">✕</span></button>',R,'<span class="sw">'+[['world','Мир'],['day','День'],['kino','Кино'],['oled','OLED']].map(([k,n])=>`<button data-s="${k}">${n}</button>`).join('')+'</span>');
/* состояние панели ведёт x/r2-menus.js (zag dialog); без него — класс напрямую */
const set=v=>{const r=window.NOXx&&NOXx.r2;r?r.set('ml',v):document.body.classList.toggle('menus',v)};
let tm;const open=()=>{clearTimeout(tm);set(true)},close=()=>{clearTimeout(tm);set(false)};
[le,re].forEach(e=>{e.addEventListener('pointerenter',v=>v.pointerType==='mouse'&&(v.clientX||v.clientY)&&open());e.addEventListener('click',open)});
addEventListener('pointermove',e=>{if(e.pointerType!=='mouse'||!document.body.classList.contains('menus'))return;const w=l.offsetWidth+24;clearTimeout(tm);if(e.clientX>w&&e.clientX<innerWidth-w)tm=setTimeout(close,350)});
r.querySelector('.mx').onclick=close;$('#main').addEventListener('pointerdown',close);
$('#menu').addEventListener('click',()=>set(!document.body.classList.contains('menus')));
/* Esc и Ctrl+Shift+. — в pwa.js и x/h02-keys.js */
document.addEventListener('click',e=>{const q=e.target.closest('.mm a,.mm [data-run]');if(!q)return;if(q.dataset.run)NOXrun(q.dataset.run);setTimeout(close,0)});
const d=$('#dp'),M=['Мгновенно','Обдуманно','Глубоко','Совет'];d.oninput=()=>$('#dpn').textContent=M[d.value];
})();
