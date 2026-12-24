/* H02. Точка входа. */
/* Загрузчик модулей H02 (index.html подключает только этот файл). Порядок сохраняется (async=false). */
(()=>{
const css=document.createElement('link');css.rel='stylesheet';css.href='x/h02-buttons.css';document.head.appendChild(css);const css2=document.createElement('link');css2.rel='stylesheet';css2.href='x/h02-main.css?v=4';document.head.appendChild(css2);
const add=(src,done)=>{const s=document.createElement('script');s.src=src;s.async=false;if(done)s.onload=done;document.body.appendChild(s)};
add('vendor/minisearch/minisearch.js');
['registry','routes','search','keys','capsule','edges','catmenu','crumbs'].forEach(n=>add('x/h02-'+n+'.js?v=3'));
})();
/* S4b: пустая отправка не молчит. Слушатель на window (capture) срабатывает до обработчиков форм и ничего не отменяет. */
addEventListener('submit',e=>{
 const f=e.target;if(!(f instanceof HTMLFormElement)||!(f.matches('.ask,.cl')||f.closest('#sheet')))return;
 const i=f.querySelector('input:not([type]),input[type=text],input[type=search],textarea');
 if(!i||i.value.trim())return;
 i.focus();window.NOXx?.toast?.('Поле пустое: сначала введите текст');
},true);
/* R2-NAV-12: десять разделов с подразделами в левом меню; R1-NAV-04: слэш-команды в реестре */
(()=>{
const G=[['Работа',['Задачи','Проекты','Расписание','Диспетчер','Доска']],['Интеллект',['Роли','Консилиум','Инспектор ответа','Модели']],['Знания и память',['Библиотека','Память','Заметки','Книги','Карта знаний']],['Обучение и эволюция',['Обучение','Самомодель','Отчёты']],['Творчество',['Писатель','Дизайнер','Фото','Видео','Музыка','Ателье']],['Разработка',['Код','Сайты','Мобильные приложения','Игры','Данные']],['Развлечения',['Кино','Игры','Шахматы']],['Люди и общение',['Голосовой ввод','Перевод','Уведомления']],['Мир',['Погода','Курсы','Новости','Карта осадков','Календарь']],['Система',['Настройки','ПК','Центр загрузок','Установка','Копии']]];
let tries=0;
const build=()=>{
 const m=document.getElementById('ml');
 if(!m){if(++tries<30)setTimeout(build,500);return}
 if(m.querySelector('.h2-g'))return;
 const box=document.createElement('div');box.setAttribute('role','navigation');box.className='h2-g';box.setAttribute('aria-label','Десять разделов');
 const h=document.createElement('p');h.className='h2-grp';h.textContent='Разделы';box.append(h);
 G.forEach(([n,l])=>{const d=document.createElement('details'),s=document.createElement('summary');s.textContent=n;d.append(s);
  l.forEach(x=>{const b=document.createElement('button');b.type='button';b.textContent=x;b.onclick=()=>{window.NOXx&&NOXx.r2?NOXx.r2.set('ml',false):document.body.classList.remove('menus');
    if(x==='Роли')window.go&&go('rolesx');else if(x==='Задачи')window.go&&go('widgets');else window.NOXpage&&NOXpage(x)};d.append(b)});box.append(d)});
 m.append(box);
};
const cmds=()=>{const X=window.NOXx;if(!X||!X.action){if(++tries<60)setTimeout(cmds,500);return}
 ['/model','/summarize','/table','/clear','/note','/search','/sub'].forEach(c=>X.action({id:'chat:'+c,title:c,class:'команды',run:()=>{window.go&&go('reso');const i=document.querySelector('#reso form.ask input');if(i){i.value=c+' ';i.focus()}}}))};
setTimeout(build,1500);setTimeout(cmds,2000);
})();
