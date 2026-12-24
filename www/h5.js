/* H5: живые карточки (движение только вперёд, у соседей разное, не больше 40 одновременно и только видимые) + шапки разделов + картинки ролей. */
(()=>{
const K=window.NOXK;
const tiles=K.qa('#start .st-t,#start .st-run button,#start .st-worlds button,#worlds .card,#services .card,#studios .tl,#rolesx .tl,#funcs .tl');
tiles.forEach((t,i)=>{if(!K.once(t,'h5'))return;const f=K.el('s','h5-fx k-live h5-v'+i%6);f.setAttribute('aria-hidden','true');f.style.setProperty('--d',(7+(i*2.7)%11).toFixed(1)+'s');f.style.setProperty('--w',(-(i*1.9)%13).toFixed(1)+'s');
 if(getComputedStyle(t).position==='static')t.style.position='relative';t.appendChild(f)});
K.watch(tiles);
/* Анимация только у видимых карточек, не больше 40 сразу (класс h5-go); прочие стоят на паузе. */
const MAXLIVE=40,seen=new Map();
const io=new IntersectionObserver(es=>{
 es.forEach(x=>seen.set(x.target,x.isIntersecting));
 let n=0;
 tiles.forEach(t=>{const on=!!seen.get(t)&&n<MAXLIVE;if(on)n++;t.classList.toggle('h5-go',on)});
});
tiles.forEach(t=>io.observe(t));
/* CONFIG: id раздела -> [картинка из pics/MANIFEST.md, подзаголовок] */
const SEC={funcs:['main_07.webp','Все функции разума'],widgets:['main_01.webp','Задачи и виджеты'],reports:['main_08.webp','Сборка отчётов'],events:['main_09.webp','События и пуши'],services:['main_00.webp','Сервисы'],worlds:['main_02.webp','Пять пространств']};
for(const[id,[p,sub]]of Object.entries(SEC)){const s=K.q('#'+id),h=s&&s.querySelector('h2');if(!h||!K.once(s,'h5b'))continue;
 const b=K.el('div','h5-ban k-live',`<i style="background-image:url(pics/${p})"></i><p><strong>${h.textContent}</strong><small>${sub}</small></p>`);s.prepend(b);s.classList.add('h5-sec');K.watch([b])}
/* Картинки ролей: по названию роли из pics/MANIFEST.md (порядок каталога не нужен). */
const ROLE={"Главный синтез":"role_00.webp","Цель задачи":"role_01.webp","Допущения":"role_02.webp","Ветки":"role_03.webp","Приёмка":"role_04.webp","Разведчик идей":"role_05.webp","Оценщик":"role_06.webp","Слияние":"role_07.webp","Независимая проверка":"role_08.webp","Дирижёр консилиума":"role_09.webp","Эксперт области":"role_10.webp","Нестандартные решения":"role_11.webp","Причины и следствия":"role_12.webp","Что если":"role_13.webp","Старший специалист":"role_14.webp","Критик":"role_15.webp","Числа":"role_16.webp","Соответствие источникам":"role_17.webp","Сравнение вариантов":"role_18.webp","Порядок документов":"role_19.webp","Сверка источников":"role_20.webp","Даты":"role_21.webp","Разбор сбоя":"role_22.webp","Метрики":"role_23.webp","Интернет-исследование":"role_24.webp","Поисковые службы":"role_25.webp","Чтение страниц":"role_26.webp","Приватность":"role_27.webp","Долгий контекст":"role_28.webp","Рабочий контекст":"role_29.webp","Контекст задачи":"role_30.webp","Векторы":"role_31.webp","Расширение запроса":"role_32.webp","Самосостояние":"role_33.webp","Ночная консолидация":"role_34.webp","Память диалога":"role_35.webp","Приоритеты":"role_36.webp","Статусы консилиума":"role_37.webp","Остановка":"role_38.webp","Очередь карты":"role_39.webp","Выбор модели":"role_40.webp","Откат":"role_41.webp","Аудит процессов":"role_42.webp","Архитектор кода":"role_43.webp","Разведка кода":"role_44.webp","Кузница":"role_45.webp","Судья кода":"role_46.webp","Авто-код":"role_47.webp","Авто-дизайн":"role_48.webp","Авто-интерфейс":"role_49.webp","Авто-веб":"role_50.webp","Хранитель ID":"role_51.webp","Приёмка решений":"role_52.webp","Потоковый чат":"role_53.webp","Голосовой адаптер":"role_54.webp","Зрение":"role_55.webp","Доменная студия":"role_56.webp","Полезные соседние идеи":"role_57.webp"};
const art=()=>K.qa('#rolesx .tl').forEach(t=>{const f=ROLE[(t.dataset.t||'').trim()];if(!f)return;
 t.querySelectorAll('.flow>i').forEach(i=>i.style.setProperty('background-image','url("pics/'+f+'")','important'));const u=t.querySelector('.flow>u');if(u)u.style.display='none'});
art();setTimeout(art,1500);setTimeout(art,5000);
})();
