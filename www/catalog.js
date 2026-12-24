/* Каталог-лендинг под главными разделами: плитки, полки, виджеты, отчёты, события, команды везде.
   Роли: каталог процессов v12.3 (ROL). Студии: собранные ранее страницы studios2 + CAN-STD. Персоны и закрытые зоны не показываются. */
(()=>{
const E=(h)=>{const t=document.createElement('template');t.innerHTML=h.trim();return t.content.firstChild};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('nox.'+k))??d}catch(e){return d}},save=(k,v)=>{try{localStorage.setItem('nox.'+k,JSON.stringify(v))}catch(e){}};
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
const wrap=$('#main .wrap');
/* endless one-way dive: two layers of one picture follow each other forward */
const flow=a=>`<span class="flow"><i style="background-image:url(${a}.jpg)"></i><i style="background-image:url(${a}.jpg)"></i><u style="-webkit-mask-image:url(${a}.png);mask-image:url(${a}.png)"></u></span>`;
/* tile with faces that keep scrolling upward */
const tile=(x,cls='')=>`<button class="tl tap ${cls}" data-t="${esc(x.n)}" style="--d:${-(Math.random()*9).toFixed(1)}s">${flow(x.a)}<span class="faces"><span><span><strong>${esc(x.n)}</strong><small>${esc(x.d)}</small></span><span><strong>${esc(x.n)}</strong><small>${esc(x.f||'Нажмите: окно и команды')}</small></span><span><strong>${esc(x.n)}</strong><small>Нет данных · сервер не подключён</small></span><span><strong>${esc(x.n)}</strong><small>${esc(x.d)}</small></span></span></span></button>`;
const S=(n,d,a,kind,f)=>({n,d,a,kind,f,type:'Студия'});
const studios=[S('Писатель','Книги, статьи, сценарии','e_books','doc'),S('Дизайнер','Макеты и слои','e_atelier','editor'),S('Фото','Ретушь, слои','studios','editor'),S('Видео','Монтаж по дорожкам','e_cinema','timeline'),S('Бренд','Знак, цвета, шрифты','e_atelier','editor'),S('Холст','Свободная доска','e_board','nodes'),S('Код','Редактор и проверка','chat','doc'),S('Архитектор','Схема системы A01–A32','e_universe','nodes'),S('Игры','Уровни и логика, Roblox','e_worlds','editor'),S('Мобильные приложения','Экраны и сборка','e_install','editor'),S('Сайты','Страницы и публикация','e_projects','editor'),S('Юридическая','РФ и Испания','e_council','doc'),S('Исследования','Источники и выводы','know','doc'),S('Стратегия','Цели и сценарии','e_dispatch','nodes'),S('Генератор бизнес-идей','Идея, рынок, первый шаг','e_new','nodes','Напишите тему: получите черновик идеи'),S('Данные','Таблицы и графики','e_training','doc'),S('Диаграммы','Блоки и связи','e_universe','nodes'),S('Карта знаний','Узлы и переходы','synapse','nodes'),S('Обучение','Курсы и проверка','e_training','doc'),S('Перевод','Документы и речь','e_voice','doc'),S('Голос','Живая речь','e_voice','timeline'),S('Музыка','Стемы и волна','e_music','timeline'),S('3D','Объёмные модели','helion','editor'),S('Пульт','Управление системой','server','doc')];
const R=[['Ядро ответа','e_mind',[['Главный синтез','цельный ответ'],['Цель задачи','объём и результат'],['Допущения','неясности и пробелы'],['Ветки','зависимости и варианты'],['Приёмка','критерии и откат'],['Разведчик идей','новые направления'],['Оценщик','ценность найденного'],['Слияние','варианты в один'],['Независимая проверка','финальный контроль'],['Дирижёр консилиума','волны советников']]],
['Советники','e_council',[['Эксперт области','первый советник'],['Нестандартные решения','второй советник'],['Причины и следствия','третий советник'],['Что если','четвёртый советник'],['Старший специалист','арбитраж']]],
['Проверка и факты','e_tasks2',[['Критик','слабые места'],['Числа','расчёты'],['Соответствие источникам','утверждения и факты'],['Сравнение вариантов','попарный выбор'],['Порядок документов','самые нужные выше'],['Сверка источников','первоисточники'],['Даты','свежесть фактов'],['Разбор сбоя','причина инцидента'],['Метрики','качество и задержки']]],
['Поиск','know',[['Интернет-исследование','ссылки и даты'],['Поисковые службы','подключение'],['Чтение страниц','безопасная загрузка'],['Приватность','границы поиска']]],
['Память и контекст','synapse',[['Долгий контекст','вся история'],['Рабочий контекст','сессия'],['Контекст задачи','только нужное'],['Векторы','поиск по смыслу'],['Расширение запроса','синонимы'],['Самосостояние','что с системой'],['Ночная консолидация','знания за день'],['Память диалога','о чём говорили']]],
['Ресурсы и маршрут','server',[['Приоритеты','кому ресурсы'],['Статусы консилиума','потоком'],['Остановка','по вашей команде'],['Очередь карты','справедливо'],['Выбор модели','и запуск'],['Откат','версии'],['Аудит процессов','автономные']]],
['Код и автономия','server',[['Архитектор кода','решения'],['Разведка кода','обзор базы'],['Кузница','пишет код'],['Судья кода','проверка'],['Авто-код','слоты 01–04'],['Авто-дизайн','слоты 05–07'],['Авто-интерфейс','слоты 08–11'],['Авто-веб','слоты 12–15']]],
['Канон, чат и студии','e_roles',[['Хранитель ID','номера канона'],['Приёмка решений','комбанк'],['Потоковый чат','ответ по мере готовности'],['Голосовой адаптер','речь и озвучка'],['Зрение','разбор картинок'],['Доменная студия','по области'],['Полезные соседние идеи','улучшения вам']]]];
const roles=R.flatMap(([c,a,l])=>l.map(([n,d])=>({n,d,a,cat:c,type:'Роль'})));
const F=[['Поиск по всему','разделы, роли, команды','know'],['Мини-чат','на любой странице','chat'],['Инспектор ответа','почему так','e_mind'],['STOP','два уровня','e_dispatch'],['Доска','три колонки','e_board'],['Заметки','блокнот','e_books'],['Расписание','дела по дням','e_tasks2'],['Уведомления','события от NOX','e_voice'],['Новости','сводка','e_council'],['Погода','по городу','helion'],['Курсы','валюты и крипта','e_training'],['Голосовой ввод','диктовка','e_voice'],['Вложения','файл в чат','e_downloads'],['Экспорт диалога','в файл','e_downloads'],['Отчёты','комбайн','e_projects'],['Центр загрузок','модели и файлы','e_downloads']].map(([n,d,a])=>({n,d,a,type:'Функция'}));
const main=[S('Резонанс','Разговор с NOX: пять колонок','chat'),S('Дашборды','Приборы и управление','server'),S('Студии',studios.length+' мастерских','studios'),S('Роли',roles.length+' исполнителей','e_roles'),S('Библиотека','Архив и поиск','know'),S('Задачи','Что в работе','tasks'),S('Память','Факт и гипотеза','synapse'),S('Функции',F.length+' инструментов','e_services'),S('Отчёты','Комбайн из всего','e_projects'),S('События','Что прислал NOX','e_voice')];
const ALLX=[...studios,...roles,...F,...main];
const shelf=(t,l,dir=1,cls='')=>`<div class="shelf"><h3>${t}<button class="all" data-all="${esc(t)}">все</button></h3><div class="run ${cls}" data-dir="${dir}">${l.map(x=>tile(x)).join('')}</div></div>`;
const cmdline=ph=>`<form class="cl"><span>›</span><input placeholder="${ph}" aria-label="Команда"><button class="tap">Применить</button></form>`;
const sec=(id,t,ph,body)=>E(`<section id="${id}"><div class="sh"><h2>${t}</h2>${cmdline(ph)}</div>${body}</section>`);
/* order: home, main mosaic, resonance, catalog */
$('#reso').before(sec('mainx','Главные разделы','например: дашборды наверх · крупнее · скрой миры',`<div class="mosaic">${main.map((x,i)=>tile(x,'m'+i)).join('')}</div>`));
const cat=[sec('studios','Студии','например: скрой Музыка · открой Писатель',shelf('Творчество',studios.slice(0,8))+shelf('Работа и знания',studios.slice(8,16),-1)+shelf('Медиа и система',studios.slice(16))),
sec('rolesx','Роли','например: найди критик',R.map(([c],i)=>shelf(c,roles.filter(r=>r.cat===c),i%2?-1:1,'low')).join('')),
sec('funcs','Функции','например: добавь виджет таймер',shelf('Всё под рукой',F)),
sec('widgets','Виджеты','добавь виджет часы · убери виджет погода',`<div class="wg" id="wg"></div><div class="adds" id="adds"></div>`),
sec('reports','Отчёты · комбайн','отчёт · добавь задачу позвонить юристу',`<div class="rep"><div class="pick">${['Задачи','Заметки','События','Виджеты','Команды за сеанс'].map((n,i)=>`<label><input type="checkbox" value="${n}" ${i<3?'checked':''}>${n}</label>`).join('')}<button class="go tap" id="mk">Собрать отчёт</button><button class="row tap" id="cp">Копировать</button></div><pre id="out">Отметьте, что включить, и соберите.</pre></div>`),
sec('events','События и пуши','напомни в 10:00 проверить сервер',`<ul class="feed" id="feed"></ul>`)];
$('#services').before(...cat);
/* ---------- Resonance exactly as on the owner's screen: five columns ---------- */
const cols=$$('#reso .col');
cols[0].innerHTML='<h3>Диалоги и проекты</h3><input class="in" placeholder="Поиск по диалогам" id="ds"><div id="dl"><button class="row tap">Привет</button></div><button class="row tap" id="nd">+ Новый диалог</button>';
cols[1].innerHTML='<h3>Быстрые команды</h3>'+['Статус тела','Новый диалог','Очистить ввод','Следующий мир','STOP','Экспорт диалога','К памяти'].map(n=>`<button class="row tap" data-run="${n}">${n}</button>`).join('')+'<p class="mu">Результат команды — здесь, в чат не попадает.</p><p id="cmdout" class="mu"></p>';
cols[2].querySelector('h3').innerHTML='Чат <small class="mu">ответчик OFFLINE</small>';
cols[2].appendChild(E('<label class="depth"><input type="range" min="0" max="3" value="1" id="dp"><span id="dpn">Обдуманно</span></label>'));
$('#dp').oninput=e=>$('#dpn').textContent=['Быстро','Обдуманно','Глубоко','Максимум'][e.target.value];
const preps=load('preps',['Разбери документ и выдели риски','Составь план на неделю','Проверь код и предложи правки']);
const drawP=()=>{cols[3].innerHTML='<h3>Заготовки</h3><form class="cl" id="np"><input placeholder="Новая заготовка" aria-label="Новая заготовка"><button class="tap">+</button></form>'+preps.map(p=>`<button class="row tap pr">${esc(p)}</button>`).join('');
  $('#np').onsubmit=e=>{e.preventDefault();const v=e.target[0].value.trim();if(v){preps.push(v);save('preps',preps);drawP()}};
  cols[3].querySelectorAll('.pr').forEach(b=>b.onclick=()=>{const i=cols[2].querySelector('form.ask input');i.value=b.textContent;i.focus()})};drawP();
const wc=cols[4];[...wc.children].slice(1).forEach(n=>n.id==='note'||n.remove());
wc.insertBefore(E('<div><div class="wb"><b>Советники <i>HOLD</i></b>Подсказка: н/д</div><div class="wb"><b>Тело NOX <i>OFFLINE</i></b>Нет данных</div><div class="wb"><b>Настроение <i>OFFLINE</i></b>н/д</div><div class="wb"><b>Диалог</b><span id="dn">сообщений: 1</span></div></div>'),$('#note'));
new MutationObserver(()=>$('#dn').textContent='сообщений: '+$('#log').children.length).observe($('#log'),{childList:true});
$('#nd').onclick=()=>{$('#log').innerHTML='';say('Новый диалог. NOX не подключён.')};
/* ---------- widgets with settings ---------- */
const WT={clock:'Часы',notes:'Заметки',tasks:'Задачи',timer:'Таймер',cal:'Календарь',weather:'Погода',rates:'Курсы',news:'Новости',load:'Нагрузка'};
let wg=load('wg',[['clock','m'],['tasks','m'],['timer','s'],['weather','s'],['rates','s'],['notes','m']]),tasks=load('tasks',[]),notes=load('notes',''),T=0,run=false;
function body(k){if(k==='clock')return'<div class="big" data-clock></div>';if(k==='notes')return`<textarea data-notes aria-label="Заметки" placeholder="Пишите здесь">${esc(notes)}</textarea>`;
 if(k==='tasks')return`<ul class="tk">${tasks.map((t,i)=>`<li><label><input type="checkbox" data-task="${i}" ${t[1]?'checked':''}>${esc(t[0])}</label></li>`).join('')||'<li class="mu">Пусто. Напишите: добавь задачу …</li>'}</ul>`;
 if(k==='timer')return'<div class="big" data-timer>00:00</div><button class="row tap" data-tm>Пуск / стоп</button>';
 if(k==='cal'){const n=new Date;return`<div class="big">${n.getDate()}</div><p class="mu">${n.toLocaleDateString('ru-RU',{weekday:'long',month:'long'})}</p>`}
 if(k==='load')return'<div class="eq">'+'<i></i>'.repeat(14)+'</div><p class="mu">Нет данных</p>';return'<div class="big mu">—</div><p class="mu">Нет данных: источник не подключён</p>'}
function drawW(){$('#wg').innerHTML=wg.map(([k,s],i)=>`<div class="w ${s}" data-w-i="${i}"><h3>${WT[k]}<span><button data-wa="l" title="Левее">‹</button><button data-wa="r" title="Правее">›</button><button data-wa="s" title="Размер">⤢</button><button data-wa="x" title="Убрать">✕</button></span></h3>${body(k)}</div>`).join('');
 $('#adds').innerHTML=Object.entries(WT).filter(([k])=>!wg.some(w=>w[0]===k)).map(([k,n])=>`<button class="row tap" data-add="${k}">+ ${n}</button>`).join('');save('wg',wg);save('tasks',tasks)}
drawW();
$('#widgets').addEventListener('click',e=>{const a=e.target.dataset.wa,w=e.target.closest('[data-w-i]');if(a&&w){const i=+w.dataset.wI;if(a==='x')wg.splice(i,1);if(a==='s')wg[i][1]={s:'m',m:'l',l:'s'}[wg[i][1]];const j=a==='l'?i-1:a==='r'?i+1:-1;if(j>=0&&j<wg.length)[wg[i],wg[j]]=[wg[j],wg[i]];drawW()}
 if(e.target.dataset.add){wg.push([e.target.dataset.add,'s']);drawW()}if('tm'in e.target.dataset)run=!run});
$('#widgets').addEventListener('input',e=>{if('notes'in e.target.dataset){notes=e.target.value;save('notes',notes)}if(e.target.dataset.task){tasks[e.target.dataset.task][1]=e.target.checked;save('tasks',tasks)}});
setInterval(()=>{if(run)T++;$$('[data-clock]').forEach(n=>n.textContent=new Date().toLocaleTimeString('ru-RU'));$$('[data-timer]').forEach(n=>n.textContent=String(T/60|0).padStart(2,'0')+':'+String(T%60).padStart(2,'0'))},1000);
/* ---------- events and pushes ---------- */
const evs=[['Пример','Свод за сутки готов'],['Пример','Задача ждёт вашего решения'],['Пример','Диск: проверьте свободное место'],['Сейчас','NOX не подключён: настоящих событий нет']];
const drawE=()=>$('#feed').innerHTML=evs.slice().reverse().map(([k,t])=>`<li><b>${k}</b><span>${esc(t)}</span><button class="row tap" data-dis>принято</button></li>`).join('');drawE();
$('#feed').addEventListener('click',e=>{if('dis'in e.target.dataset)e.target.closest('li').remove()});
const toasts=E('<div id="toasts" aria-live="polite"></div>');document.body.appendChild(toasts);
function push(k,t,feed=true){if(feed){evs.push([k,t]);drawE()}const n=E(`<button class="toast"><b>NOX · ${esc(k)}</b>${esc(t)}</button>`);toasts.appendChild(n);n.onclick=()=>{n.remove();go('events')};setTimeout(()=>n.remove(),2600)}
/* ---------- reports ---------- */
const hist=[];
function report(){const on=[...$$('.pick input:checked')].map(i=>i.value),p={'Задачи':tasks.map(t=>(t[1]?'[x] ':'[ ] ')+t[0]),'Заметки':notes?[notes]:[],'События':evs.map(e=>e[0]+': '+e[1]),'Виджеты':wg.map(w=>WT[w[0]]),'Команды за сеанс':hist};
 $('#out').textContent='Отчёт '+new Date().toLocaleString('ru-RU')+'\nДанные только из этой страницы, сервер не подключён.\n\n'+on.map(n=>n.toUpperCase()+'\n'+(p[n].join('\n')||'Нет данных')).join('\n\n')}
$('#mk').onclick=report;$('#cp').onclick=()=>navigator.clipboard?.writeText($('#out').textContent).then(()=>toast('Скопировано')).catch(()=>toast('Выделите текст и скопируйте вручную'));
const toast=t=>push('страница',t,false);
/* ---------- tile window: studio layouts (Photoshop / n8n / player / document) ---------- */
const sheet=E('<div id="sheet" role="dialog" aria-modal="true" hidden><div class="box"></div></div>');document.body.appendChild(sheet);
const LAY={editor:'<div class="ed"><nav>✥<br>▭<br>✎<br>◐<br>T<br>⌕</nav><div class="cnv">холст</div><aside><h4>Слои</h4><p>Фон</p><p>Объект</p><p>Свет</p><h4>Кисть</h4><input type="range" aria-label="Размер"></aside></div>',
 nodes:'<div class="nd"><svg viewBox="0 0 600 220"><path d="M110 110C160 110 160 50 220 50M110 110C160 110 160 170 220 170M330 50C390 50 380 110 440 110M330 170C390 170 380 110 440 110"/></svg><span style="left:2%;top:40%">Вход</span><span style="left:37%;top:13%">Разбор</span><span style="left:37%;top:68%">Поиск</span><span style="left:74%;top:40%">Итог</span></div>',
 timeline:'<div class="ed tlx"><div class="cnv">просмотр</div></div><div class="tracks"><p><i style="left:4%;width:30%"></i><i style="left:40%;width:22%"></i></p><p><i style="left:18%;width:50%"></i></p><p><i style="left:8%;width:14%"></i><i style="left:66%;width:26%"></i></p><u></u></div>',
 doc:'<div class="ed"><div class="cnv page" contenteditable="true" aria-label="Текст">Начните писать…</div><aside><h4>Действия</h4><p>Структура</p><p>Проверить</p><p>Сократить</p></aside></div>'};
function open(name){if(['Погода','Курсы','Новости','Карта осадков'].includes(name)&&window.NOXpage){sheet.hidden=true;window.NOXpage(name);return true}const x=ALLX.find(a=>a.n===name);if(!x)return false;const jump={'Резонанс':'reso','Дашборды':'dash','Студии':'studios','Роли':'rolesx','Функции':'funcs','Отчёты':'reports','События':'events','Задачи':'widgets','Библиотека':'c-library','Память':'c-memory'}[name];if(jump){go(jump);return true}
 sheet.firstChild.innerHTML=`<header2><div>${flow(x.a)}</div><h2>${esc(x.n)}</h2><p>${esc(x.d)} · ${x.type||''} · Нет данных</p><button class="x" aria-label="Закрыть">✕</button></header2>${LAY[x.kind]||'<p class="mu" style="padding:14px">Окно функции. Данные появятся после подключения NOX.</p>'}${cmdline('Напишите задание для «'+esc(x.n)+'»')}`;sheet.hidden=false;sheet.querySelector('input').focus();return true}
sheet.onclick=e=>{if(e.target===sheet||e.target.classList.contains('x'))sheet.hidden=true};
/* Esc внутри редактора принадлежит редактору, а не окну */
addEventListener('keydown',e=>{if(e.key==='Escape'&&!e.composedPath().some(n=>n.matches?.('.rd-ex,.rd-code,.rd-ed,.rd-gjs'))&&!document.querySelector('.pswp'))sheet.hidden=true});
document.addEventListener('click',e=>{const t=e.target.closest('.tl'),c=e.target.closest('.card[data-go]'),al=e.target.closest('[data-all]');if(t)open(t.dataset.t);else if(c&&c.dataset.go!=='reso')open(c.querySelector('strong').textContent);
 if(al){const s=al.closest('.shelf');s.classList.toggle('grid');al.textContent=s.classList.contains('grid')?'свернуть':'все'}});
/* ---------- one command language, usable everywhere ---------- */
const SEC={главная:'home','главные разделы':'mainx',резонанс:'reso',студии:'studios',роли:'rolesx',функции:'funcs',виджеты:'widgets',отчеты:'reports',события:'events',сервисы:'services',миры:'worlds',дашборды:'dash'};
const norm=s=>s.toLowerCase().replace(/ё/g,'е').replace(/[«».!?]/g,'').trim();
const findT=q=>[...$$('.tl')].filter(t=>norm(t.dataset.t).includes(q));
let tileH=170;
function command(raw){const q=norm(raw),m=r=>q.match(r);let r;hist.push(raw);
 const ok=t=>{toast(t);return t};
 if(r=m(/^(?:добавь|новая) задач[уа] (.+)/)){tasks.push([raw.replace(/^\s*\S+\s+\S+\s+/,''),false]);if(!wg.some(w=>w[0]==='tasks'))wg.push(['tasks','m']);drawW();return ok('Задача добавлена')}
 if(r=m(/^заметк[ауи]:? (.+)/)){notes+=(notes?'\n':'')+raw.replace(/^\s*\S+\s+/,'');save('notes',notes);drawW();return ok('Записал в заметки')}
 if(r=m(/^напомни (.+)/)){push('напоминание',raw.replace(/^\s*\S+\s+/,''));return ok('Добавил в события. Настоящий пуш будет после подключения сервера')}
 if(r=m(/^(добавь|убери) виджет (.+)/)){const k=Object.keys(WT).find(k=>norm(WT[k]).startsWith(r[2].slice(0,4)));if(!k)return ok('Нет такого виджета');wg=wg.filter(w=>w[0]!==k);if(r[1]==='добавь')wg.push([k,'m']);drawW();go('widgets');return ok((r[1]==='добавь'?'Добавил: ':'Убрал: ')+WT[k])}
 if(m(/^отчет/)){report();go('reports');return ok('Отчёт собран')}
 if(m(/крупнее|мельче/)){tileH=Math.max(110,Math.min(280,tileH+(q.includes('крупнее')?35:-35)));document.documentElement.style.setProperty('--tile',tileH+'px');return ok('Плитки: '+tileH+' px')}
 if(r=m(/^(скрой|убери|покажи|верни) (.+)/)){const hide=r[1]==='скрой'||r[1]==='убери';if(r[2]==='все'){$$('.gone').forEach(n=>n.classList.remove('gone'));return ok('Всё на месте')}const s=SEC[r[2]];if(s){$('#'+s).classList.toggle('gone',hide);return ok((hide?'Скрыл: ':'Показал: ')+r[2])}const f=findT(r[2]);if(f.length){f.forEach(t=>t.classList.toggle('gone',hide));return ok((hide?'Скрыл: ':'Показал: ')+f[0].dataset.t)}return ok('Не нашёл: '+r[2])}
 if(r=m(/^(.+?) (?:наверх|выше)$/)){const s=SEC[r[1]];if(s&&s!=='dash'){$('#home').after($('#'+s));go(s);return ok('Поднял: '+r[1])}const f=findT(r[1]);if(f.length){f[0].parentNode.prepend(f[0]);return ok('Подвинул в начало: '+f[0].dataset.t)}return ok('Не нашёл: '+r[1])}
 if(r=m(/^(?:т[её]мная|светлая) тема/)){const k=/^светл/.test(r[0])?'light':'helion';document.querySelector(`[data-theme-b="${k}"]`)?.click();return ok('Тема: '+r[0])}
 if(r=m(/^мир (\S+)/)){r[1]={хронос:'chronos',сомниум:'somnium',гелион:'helion',хелион:'helion',форж:'forge',фордж:'forge',кузница:'forge',синапс:'synapse'}[r[1]]||r[1];const th=document.querySelector(`[data-theme-b="${r[1]}"]`);if(th){th.click();return ok('Мир: '+r[1].toUpperCase())}const b=document.querySelector(`[data-w="${r[1]}"]`);if(b){b.click();return ok('Мир: '+r[1])}return ok('Миры: helion, chronos, somnium, forge, synapse')}
 if(r=m(/^режим (\S+)/)){const k={мир:'world',день:'day',кино:'kino',oled:'oled'}[r[1]];if(k){scheme(k);return ok('Режим: '+r[1])}return ok('Режимы: мир, день, кино, oled')}
 if(r=m(/^цвет (\S+)/)){const h={золото:76,медь:42,аметист:303,платина:242,янтарь:65}[r[1]];if(h){document.documentElement.style.setProperty('--h',h);return ok('Цвет: '+r[1])}return ok('Цвета: янтарь, золото, медь, аметист, платина')}
 if(m(/пауза|останови анимац/)){document.body.classList.add('paused');window.NOXspeed=0;return ok('Анимация остановлена')}
 if(m(/^(пуск|запусти анимац|включи анимац)/)){document.body.classList.remove('paused');window.NOXspeed=1;return ok('Анимация идёт')}
 if(r=m(/^(?:открой|найди) (.+)/)){const s=SEC[r[1]];if(s){go(s);return ok('Открыл: '+r[1])}const q=r[1];if(/^(меню|темы|тема)$/.test(q)){document.body.classList.add('menus');return ok('Открыл: '+q)}const pn=['Погода','Курсы','Новости','Карта осадков','Воздух и солнце','Настройки','Калькулятор','Календарь','Время в мире'].find(n=>norm(n).startsWith(q));if(pn&&window.NOXpage){window.NOXpage(pn);return 'Открыл: '+pn}const x=ALLX.find(a=>norm(a.n).includes(q));if(x){open(x.n);return 'Открыл: '+x.n}return ok('Не нашёл: '+q)}
 if(SEC[q]){go(SEC[q]);return 'Открыл: '+q}
 return ok('Это задание для NOX, а он не подключён. Страницу меняют: скрой, покажи, наверх, крупнее, добавь виджет, добавь задачу, отчёт, мир, режим, цвет')}
window.NOXrun=n=>{const map={'Статус служб':'Статус: нет данных, сервер не подключён','Статус тела':'Тело NOX: OFFLINE','Свод за сутки':'Свод: нет данных','Очередь':'Очередь: нет данных','К памяти':0,'STOP':'STOP: останавливать нечего, сервер не подключён'};
 if(n==='Отчёт')return command('отчет');if(n==='К памяти')return go('c-memory');if(n==='Новая задача'){go('reports');$('#reports .cl input').value='добавь задачу ';return $('#reports .cl input').focus()}
 if(n==='Следующий мир'){const k=Object.keys(W);const i=(k.indexOf(cur)+1)%k.length;return command('мир '+k[i])}if(n==='Пауза анимации')return command(document.body.classList.contains('paused')?'пуск':'пауза');
 if(n==='Новый диалог')return $('#nd').click();if(n==='Очистить ввод')return $$('#reso form.ask input').forEach(i=>i.value='');
 if(n==='Экспорт диалога'){$('#out').textContent=[...$('#log').children].map(c=>c.textContent).join('\n');return go('reports')}
 const t=map[n]||n+': нет данных';$('#cmdout').textContent=t;toast(t)};
document.addEventListener('click',e=>{const b=e.target.closest('#reso [data-run]');if(b)NOXrun(b.dataset.run)});
document.addEventListener('submit',e=>{const f=e.target;if(!f.classList.contains('cl')||f.id==='np')return;e.preventDefault();const i=f.querySelector('input'),v=i.value.trim();if(!v)return;i.value='';command(v)});
/* floating command line, available on every screen: "/" */
const cmd=E(`<div id="cmd"><button class="tap" aria-label="Команда странице">›_</button>${cmdline('Команда странице: крупнее · дашборды · добавь задачу …')}</div>`);document.body.appendChild(cmd);
cmd.firstElementChild.onclick=()=>{cmd.classList.toggle('open');cmd.querySelector('input').focus()};
addEventListener('keydown',e=>{if(e.key==='/'&&!/INPUT|TEXTAREA/.test(document.activeElement.tagName)&&!document.activeElement.isContentEditable){e.preventDefault();cmd.classList.add('open');cmd.querySelector('input').focus()}});
/* ---------- views, menus ---------- */
const g0=go;go=function(t){document.body.dataset.view=t==='dash'?'dash':'';if(t==='dash'){$('#main').scrollTop=0;shut();return}if(t==='tasks')t='widgets';if(t==='library')t='c-library';if(t==='new'){cmd.classList.add('open');cmd.querySelector('input').focus();return}g0(t)};
$('#nav').insertBefore(E('<div><h4>КАТАЛОГ</h4>'+[['mainx','Главные разделы'],['dash','Дашборды'],['studios','Студии'],['rolesx','Роли'],['funcs','Функции'],['widgets','Виджеты'],['reports','Отчёты'],['events','События']].map(([i,n])=>`<a href="#${i}">${n}</a>`).join('')+'</div>'),$('#nav').firstChild);
const dbtn=E('<a href="#dash" class="f tap" title="Дашборды" aria-label="Дашборды"><i style="background-image:url(server.jpg)"></i>'+ic('srv')+'</a>');$('#foot').insertBefore(dbtn,$('#foot').children[2]);
$('header .find').after(E('<span class="ti">'+[['home','home','Главная'],['reso','reso','Резонанс'],['dash','srv','Дашборды'],['studios','pen','Студии'],['rolesx','swarm','Роли'],['funcs','world','Функции'],['widgets','task','Виджеты'],['reports','book','Отчёты'],['events','chat','События'],['c-memory','mem','Память'],['c-library','book','Библиотека'],['c-voice','reso','Голос'],['c-council','swarm','Консилиум'],['c-dispatch','task','Диспетчер'],['c-downloads','srv','Загрузки'],['c-install','world','Установка'],['c-training','mem','Обучение'],['c-mind','mem','Самомодель'],['c-board','task','Доска'],['c-projects','world','Проекты'],['c-cinema','world','Кинотеатр'],['c-music','reso','Музыка'],['worlds','world','Миры']].map(([t,i,n])=>`<a href="#${t}" title="${n}" aria-label="${n}">${ic(i)}</a>`).join('')+'</span>'));
/* ---------- endless shelves: always one direction, pause under pointer or finger ---------- */
$$('.run').forEach(r=>{const n=r.children.length;r.insertAdjacentHTML('beforeend',r.innerHTML);[...r.children].slice(n).forEach(c=>{c.tabIndex=-1;c.setAttribute('aria-hidden','true')});let hold=0,pos=0;
 r.onpointerenter=r.onpointerdown=()=>hold=1;r.onpointerleave=()=>hold=0;r.addEventListener('focusin',e=>{if(e.target.matches(':focus-visible'))hold=1});r.addEventListener('focusout',e=>{if(!r.contains(e.relatedTarget)&&!r.matches(':hover'))hold=0});r.addEventListener('touchend',()=>setTimeout(()=>hold=0,2500));
 const dir=+r.dataset.dir;(function step(){requestAnimationFrame(step);if(r.dataset.off||still||hold||document.body.classList.contains('paused')||r.parentNode.classList.contains('grid')){pos=r.scrollLeft;return}const half=r.scrollWidth/2;if(half<=r.clientWidth)return;pos+=.45*dir*(window.NOXspeed??1);if(pos>=half)pos-=half;if(pos<0)pos+=half;r.scrollLeft=pos})()});
})();
