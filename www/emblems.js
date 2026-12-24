/* Картинки плиток: у каждого раздела своя сюжетная сцена (рендеры dune_art/v4, без скачиваний). */
(()=>{
const M={'Резонанс':'chat','Голос':'e_voice','Перевод':'e_new','Консилиум':'e_council','Юридическая':'e_council','Роли':'e_roles','Задачи':'e_tasks2','Доска':'e_board','Холст':'e_board',
'Проекты':'e_projects','Диспетчер':'e_dispatch','Стратегия':'e_dispatch','Новое':'e_new','Генератор бизнес-идей':'e_new','Библиотека':'know','Исследования':'know','Самомодель':'e_mind','Инспектор ответа':'e_mind',
'Книги':'e_books','Обучение':'e_training','Конструктор вселенной':'e_universe','Диаграммы':'e_universe','Карта знаний':'synapse','Архитектор':'synapse','Память':'t_memory',
'Студии':'e_studios2','Фото':'studios','Ателье':'e_atelier','Бренд':'e_atelier','Музыка':'e_music','Кинотеатр':'e_cinema','Миры':'e_worlds','3D':'e_worlds',
'Мониторинг':'server','Пульт':'server','Нагрузка':'reactor','Рой':'tasks','Центр загрузок':'e_downloads','Вложения':'e_downloads','Экспорт диалога':'e_downloads','Установка':'e_install','Сервисы':'e_services',
'Писатель':'t_writer','Заметки':'t_writer','Дизайнер':'t_design','Код':'t_code','Видео':'t_video','Игры':'t_games','Данные':'t_data','Дашборды':'reactor',
'События':'t_events','Уведомления':'t_events','Новости':'t_news','Курсы':'t_rates','Отчёты':'t_reports','Функции':'t_func','Сайты':'t_sites','Мобильные приложения':'t_mobile',
'Карта осадков':'t_map','Погода':'t_weather','Карта':'t_map','Календарь':'t_calendar','Расписание':'t_calendar','Время в мире':'chronos','Воздух и солнце':'somnium',
'Настройки':'forge','Калькулятор':'e_universe','Поиск по всему':'helion','Мини-чат':'chat','Голосовой ввод':'e_voice','STOP':'e_install','Главная':'helion'};
window.NOXpic=M;
const set=(el,a)=>{const u=`url("${a}.jpg")`;if(el.style.backgroundImage!==u)el.style.backgroundImage=u};
function run(){
 document.querySelectorAll('.st-run button,.vk-sv button:not(.all),.st-t,.pg-grid button,#studios .tl,#funcs .tl,.tl[data-t]').forEach(t=>{
  const n=(t.dataset.t||(t.querySelector('span strong')||t.querySelector('span')||t).textContent).trim(),a=M[n];if(!a)return;
  if(t.classList.contains('tl')){t.querySelectorAll('.flow i').forEach(i=>set(i,a));const u=t.querySelector('.flow u');if(u&&u.style.display!=='none')u.style.display='none';return}
  const el=t.querySelector(':scope>i,:scope>b');if(el){el.classList.add('emb');set(el,a)}});
}
let timer=0;run();setTimeout(run,1200);new MutationObserver(()=>{if(!timer)timer=setTimeout(()=>{timer=0;run()},300)}).observe(document.body,{childList:true,subtree:true});
})();
/* 14:01: роли — у каждой своя сцена. Похожие пары (chronos/t_calendar и т. п.) взяты по одной, знамёна разнесены. */
(()=>{
const B='e_roles server t_data e_voice t_games chat e_board t_design know e_books t_events e_mind e_music t_map e_new somnium e_projects t_rates e_cinema tasks e_dispatch t_sites e_training chronos e_universe t_func e_worlds t_news studios e_atelier t_mobile e_council synapse t_reports e_install reactor e_downloads t_video helion e_services t_weather e_studios2 t_writer e_tasks2'.split(' ');
const A=['pics/cine_monolith_s','pics/cine_tower_grid_s','pics/cine_stairs_s','pics/cine_glass_s','pics/cine_concrete_prow_s','pics/cine_guard_s','pics/cine_bridge_s','pics/cine_dome_s'];
const P=[];let k=0;B.forEach((b,i)=>{P.push(b);if(i%5===4&&k<A.length)P.push(A[k++])});P.push(...A.slice(k));
function run(){const num=new Map();document.querySelectorAll('#rolesx .tl').forEach(t=>{const n=t.dataset.t;if(!num.has(n))num.set(n,num.size);const a=P[num.get(n)%P.length],u=`url("${a}.${a.includes('/')?'webp':'jpg'}")`;t.dataset.art=1;
 t.querySelectorAll('.flow i').forEach(i=>{if(i.style.backgroundImage!==u)i.style.backgroundImage=u});t.querySelector('.flow u')?.style.setProperty('display','none')})}
run();addEventListener('load',run);setTimeout(run,1600);
})();
