/* H02. Реестр действий NOX «Цитадель». Один источник для поиска Ctrl+K, меню, «?», маршрутов и манифеста кнопок.
   Порядок подключения: после h01-core.js, до h02-routes.js. Поля записи: id,title,class,aliases,route,screen,run,permission,hotkey,danger,confirm,undo,state,release,group,family,evidence. */
(()=>{
const W=window;
W.NOXx=W.NOXx||{};
const X=W.NOXx;
/* 11 классов поиска (R2-NAV-04) */
const CLASSES=['сервисы','функции','команды','роли','советники','органы','модели','миры','настройки','страницы','мини-приложения'];
X.CLASSES=CLASSES;
const reg=new Map();        /* статические записи: id -> запись */
const denied=new Set();     /* закрытые зоны (ответ 403), R1-API-04 */
const NO_DATA='Нет данных: источник не подключён';
const low=s=>String(s||'').toLowerCase().replace(/ё/g,'е');

/* Нормализация записи */
function norm(d){
  const run=typeof d.run==='function'?d.run:null;
  return {
    id:String(d.id),
    title:String(d.title||''),
    class:d.class||'страницы',
    aliases:Array.isArray(d.aliases)?d.aliases.slice():(d.aliases?[String(d.aliases)]:[]),
    route:d.route||'',
    screen:d.screen||d.route||'',
    run,
    permission:d.permission||'нет',
    hotkey:d.hotkey||'',
    danger:!!d.danger,
    confirm:d.confirm||'',
    undo:d.undo||'нет',
    state:run?'ok':'hold',
    holdReason:run?'':(d.holdReason||NO_DATA),
    release:d.release||'V3',
    group:d.group||'',
    family:d.family||'',
    evidence:d.evidence||''
  };
}
/* Регистрация действия (R2-NAV-08). Название, содержащее AEGIS, не регистрируется (R3-022). */
X.action=function(def){
  if(!def||!def.id)throw new Error('NOXx.action: нет id');
  if(/aegis/i.test(String(def.title||'')+' '+(def.aliases||[]).join(' ')))return null;
  const r=norm(def);reg.set(r.id,r);return r;
};
/* 403: зона закрыта, запись убирается из реестра и меню (R1-API-04). Вызывает H01 при ответе 403. */
X.deny=function(id){denied.add(String(id))};
X.allow=function(id){denied.delete(String(id))};

/* Записи, которые зависят от текущей разметки страницы (роли, функции, сервисы, студии) */
const openByName=n=>{const t=document.querySelector(`.tl[data-t="${CSS.escape(n)}"],.card[data-go="${CSS.escape(n)}"]`);if(t){t.click();return}if(W.NOXrun)W.NOXrun('открой '+n)};
X.openByName=openByName;
function dynamic(){
  const out=[];
  const pushTiles=(sel,cls,route)=>document.querySelectorAll(sel).forEach(t=>{const n=(t.dataset.t||'').trim();if(!n)return;
    out.push(norm({id:cls+':'+n,title:n,class:cls,route:route+'/'+n,run:()=>openByName(n),release:cls==='роли'?'V1':'V3',group:cls}))});
  document.querySelectorAll('.card[data-go] strong').forEach(s=>{const n=s.textContent.trim();if(!n)return;
    out.push(norm({id:'сервисы:'+n,title:n,class:'сервисы',route:'#/сервисы/'+n,run:()=>s.closest('.card').click(),release:'V3',group:'Сервисы'}))});
  pushTiles('#rolesx .tl[data-t]','роли','#/роли');
  pushTiles('#funcs .tl[data-t]','функции','#/функции');
  return out;
}

/* Статические записи: страницы из pages.js (разделы, 6 групп), студии, команды, настройки, миры, пустые классы */
const GROUPS={'Сводка':'сводка','Разговор':'разговор','Работа':'работа','Знания':'знания','Творчество':'творчество','Система':'система'};
const PAGES=[
 ['Сводка',['Погода','Карта осадков','Воздух и солнце','Курсы','Новости','Время в мире','Календарь','Калькулятор']],
 ['Разговор',['Резонанс','Консилиум','Голос','Заметки','История','Избранное','Поиск','Советники:srv:нужен статус советников с сервера']],
 ['Работа',['Задачи','Доска','Доска мира','Проекты','Диспетчер','Расписание','События','Журнал событий','Отчёты','Виджеты']],
 ['Знания',['Память','Библиотека','Книги','Анализ документа','Граф доказательств:srv:нужен серверный граф доказательств','Страны и языки','Обучение','Самомодель']],
 ['Творчество',['Студии','Конструктор','Ателье','Кинотеатр','Музыка','Холст','Редактор','Бренд','Код-студия','Инструменты','Эффекты']],
 ['Система',['Статус NOX:srv:нужен ответ /api/nox/status','CPU · GPU · VRAM:srv:нужны показания сервера','Система:srv:нужны данные системы с сервера','Панели мозга:srv:нужны данные сервера','Мониторинг','Центр загрузок','Установка','Безопасность:srv:нужна очередь подтверждений с сервера','PC Control:srv:нужен NOX Companion на компьютере','Я и устройство','Настройки','Правда о сборке','Роли','Функции']]
];
const RELEASE_V1=new Set(['Резонанс','Консилиум','Голос','Заметки','История','Избранное','Поиск','Память','Библиотека','Настройки','Советники']);
PAGES.forEach(([g,list])=>list.forEach(item=>{
  const[name,...rest]=item.split(':');
  const hold=rest[0]==='srv'?rest.slice(1).join(':'):'';
  const id='страницы:'+name;
  X.action({id,title:name,class:'страницы',group:g,
    route:'#/'+GROUPS[g]+'/'+name,
    run:hold?null:()=>W.NOXpage(name),
    holdReason:hold?'Нет данных: раздел ждёт сервер ('+hold+')':'',
    release:RELEASE_V1.has(name)?'V1':'V3',
    evidence:'pages.js'});
}));
/* Студии (24, список из ТЗ раздела 7.5) */
['Писатель','Дизайнер','Фото','Видео','Бренд','Холст','Код','Архитектор','Игры','Мобильные приложения','Сайты','Юридическая','Исследования','Стратегия','Генератор бизнес-идей','Данные','Диаграммы','Карта знаний','Обучение','Перевод','Голос','Музыка','3D','Пульт']
 .forEach(n=>X.action({id:'сервисы:студия:'+n,title:n,class:'сервисы',group:'Студии',route:'#/студии/'+n,
   run:()=>openByName(n),release:'V2',evidence:'список студий из ТЗ 7.5'}));
/* Команды NOXrun (как в wow.js) и слэш-команды (R1-NAV-04) */
['крупнее','мельче','пауза','пуск','отчёт'].forEach(c=>X.action({id:'команды:'+c,title:c,class:'команды',group:'Команды',route:'#/команды/'+c,run:()=>W.NOXrun(c),release:'V1'}));
X.action({id:'команды:/model',title:'/model',class:'команды',aliases:['модель','model'],route:'#/команды/model',
  holdReason:'Нет данных: список моделей берётся из system.status сервера',release:'V1'});
X.action({id:'команды:/summarize',title:'/summarize',class:'команды',aliases:['краткое содержание'],route:'#/команды/summarize',release:'V1',
  run:()=>{W.go&&W.go('reso');const i=document.querySelector('#reso form.ask input,#reso .ask input');if(i){i.value='/summarize ';i.focus()}}});
X.action({id:'команды:/table',title:'/table',class:'команды',aliases:['таблица'],route:'#/команды/table',release:'V1',
  run:()=>{W.go&&W.go('reso');const i=document.querySelector('#reso form.ask input,#reso .ask input');if(i){i.value='/table ';i.focus()}}});
X.action({id:'команды:/clear',title:'/clear',class:'команды',aliases:['очистить чат'],route:'#/команды/clear',release:'V1',
  run:()=>{W.go&&W.go('reso');document.getElementById('nd')?.click()},danger:false,confirm:'',undo:'нет'});
X.action({id:'команды:/note',title:'/note',class:'команды',aliases:['заметка'],route:'#/команды/note',release:'V1',run:()=>W.NOXpage('Заметки')});
X.action({id:'команды:/search',title:'/search',class:'команды',aliases:['поиск'],route:'#/команды/search',release:'V1',run:()=>W.NOXpage('Поиск')});
/* Настройки: 6 тем и 5 цветов (themes.js), профиль (R3-020) */
[['helion','HELION'],['chronos','CHRONOS'],['somnium','SOMNIUM'],['forge','FORGE'],['synapse','SYNAPSE'],['light','Свет']].forEach(([k,n])=>X.action({id:'настройки:тема:'+k,title:'Тема '+n,class:'настройки',group:'Тема',route:'#/настройки/тема-'+k,release:'V1',
  run:()=>{const b=document.querySelector(`[data-theme-b="${k}"]`);if(b){b.click();return}W.NOXx.toast&&W.NOXx.toast('Тема не применена: кнопка темы не найдена')}}));
['Янтарь','Кровь','Медь','Олива','Сталь'].forEach(n=>X.action({id:'настройки:цвет:'+n,title:'Цвет '+n,class:'настройки',group:'Цвет',route:'#/настройки/цвет-'+n,release:'V1',
  run:()=>{const b=document.querySelector(`[data-color-b="${n}"]`);if(b){b.click();return}W.NOXx.toast&&W.NOXx.toast('Цвет не применён: кнопка цвета не найдена')}}));
X.action({id:'настройки:профиль',title:'Профиль',class:'настройки',aliases:['аккаунт','настройки'],route:'#/настройки/профиль',release:'V1',run:()=>W.NOXpage('Настройки')});
/* Миры */
X.action({id:'миры:все',title:'Миры',class:'миры',route:'#/миры/все',release:'V3',run:()=>W.go&&W.go('worlds')});
X.action({id:'миры:chronos',title:'Мир CHRONOS',class:'миры',route:'#/миры/chronos',release:'V3',run:()=>W.NOXrun('мир chronos')});
/* Классы, для которых список источника не получен: честная строка «Нет данных» */
[['советники','Советники: список ролей-советников из разметки не получен'],['органы','Органы: список только из ответа NOXbus'],['модели','Модели: список только из ответа NOXbus'],['мини-приложения','Мини-приложения: список не получен из разметки']]
 .forEach(([c,why])=>X.action({id:'пусто:'+c,title:'Нет данных',class:c,aliases:[c],route:'#/'+c+'/нет-данных',holdReason:why,release:'V3'}));

/* Список действий: статические, динамические, без закрытых зон (403) */
X.actions=function(){
  const dyn=dynamic();const map=new Map(reg);dyn.forEach(d=>map.set(d.id,d));
  return [...map.values()].filter(a=>!denied.has(a.id)&&!denied.has(a.route));
};
/* Ищется: без опасных действий (R3-022, CAN-STD-102) */
X.searchable=function(){return X.actions().filter(a=>!a.danger)};
X.byRoute=function(route){return X.actions().find(a=>a.route===route)||null};

/* Манифест кнопок (R2-QA-05, R3-143): 15 полей на каждую запись; запись без обработчика — только с причиной HOLD */
X.manifest=function(){
  return X.actions().map(a=>({
    screenId:a.screen||a.class,
    routeId:a.route,
    actionId:a.id,
    label:a.title,
    icon:'',
    scope:a.group||a.class,
    hotkey:a.hotkey||'',
    permission:a.permission,
    confirm:a.confirm||(a.danger?'да':'нет'),
    undo:a.undo,
    states:'idle,hover,focus,pressed,disabled,loading,success,error',
    handler:a.run?'run':'HOLD: '+a.holdReason,
    error:a.run?'показывается тост':'HOLD',
    accessibleName:a.title,
    evidence:a.evidence||(a.run?'код x/h02-registry.js':'HOLD')
  }));
};
/* Несохранённое: Сохранить / Не сохранять / Отмена (R3-025). Промис возвращает 'save' | 'discard' | 'cancel'. */
X.dirty=function(key,save,reset){
  return new Promise(res=>{
    const d=document.createElement('div');d.className='h02-dirty';d.setAttribute('role','alertdialog');d.setAttribute('aria-label','Несохранённые изменения: '+key);
    const box=document.createElement('div');const p=document.createElement('p');p.textContent='Есть несохранённые изменения. Что сделать?';box.appendChild(p);
    const mk=(t,v,cls)=>{const b=document.createElement('button');b.type='button';b.textContent=t;if(cls)b.className=cls;b.onclick=async()=>{d.remove();if(v==='save'&&save)await save();if(v==='discard'&&reset)await reset();res(v)};return b};
    box.append(mk('Сохранить','save','act-send'),mk('Не сохранять','discard','act-delete'),mk('Отмена','cancel','act-cancel'));
    d.appendChild(box);document.body.appendChild(d);box.querySelector('button').focus();
  });
};
/* Общий слой сообщений: если H01 не подключил NOXx.toast, здесь минимальный запасной вариант */
if(typeof X.toast!=='function'){X.toast=function(text){const host=document.getElementById('toasts')||document.body;const t=document.createElement('div');t.className='toast';t.setAttribute('role','status');t.textContent=String(text);host.appendChild(t);setTimeout(()=>t.remove(),4000)}}
})();
