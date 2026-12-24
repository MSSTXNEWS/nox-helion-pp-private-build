/* H02. Маршруты #/раздел/подраздел и 10 адаптеров (R2-NAV-06, R2-NAV-13). Таблица Route/Screen/Action/Handler/Permission строит меню, Ctrl+K и тесты. */
(()=>{
const W=window,X=W.NOXx;
/* 10 адаптеров из R2-NAV-13: у каждого экран с честным текстом. Полного списка 54 RouteID в ТЗ нет: остальное записано как неизвестное (см. отчёт). */
const ADAPTERS=[
 ['mail-hub','Почта','связь','Почтовый коннектор не подключён: нужен сервер и разрешение владельца'],
 ['messenger-hub','Мессенджеры','связь','Мессенджеры не подключены: нужен сервер и разрешение владельца'],
 ['connectors-hub','Подключения','связь','Подключения к внешним сервисам не настроены на этом сервере'],
 ['meetings-calendar','Встречи и календарь','связь','Встречи и календарь: данные календаря не получены с сервера'],
 ['calls-console','Звонки','связь','Звонки не подключены: нужен сервер и разрешение владельца'],
 ['movie-source-manager','Источники фильмов','связь','Источники фильмов не подключены: нет данных'],
 ['cinema-player','Плеер кино','связь','Плеер кино ожидает подключённый источник: нет данных'],
 ['voice-command-router','Голосовые команды','связь','Голосовой маршрутизатор ждёт сервер распознавания: см. раздел «Голос»'],
 ['global-notifications-inbox','Уведомления','связь','Уведомления ждут данных сервера: нет данных'],
 ['provider-status','Статус провайдеров','связь','Статус провайдеров: нет данных с сервера']
];
const rows=[];
const screenEl=()=>document.getElementById('h02-screen');
/* Показать экран маршрута: заголовок получает фокус (R2-NAV-05) */
function showScreen(title,text,back){
  let s=screenEl();
  if(!s){s=document.createElement('section');s.id='h02-screen';s.setAttribute('role','dialog');s.setAttribute('aria-modal','false');s.setAttribute('aria-labelledby','h02-st');
    s.innerHTML='<button type="button" class="h02-back">‹ Назад</button><h2 id="h02-st" tabindex="-1"></h2><p class="h02-txt"></p>';document.body.appendChild(s);
    s.querySelector('.h02-back').onclick=()=>{if(W.history.length>1)W.history.back();else s.remove()}}
  s.querySelector('h2').textContent=title;
  s.querySelector('.h02-txt').textContent=text;
  s.hidden=false;
  s.querySelector('h2').focus();
}
X.showScreen=showScreen;
/* Регистрация адаптеров в реестре и таблице маршрутов */
ADAPTERS.forEach(([id,title,group,reason])=>{
  const route='#/'+group+'/'+id;
  X.action({id:'адаптер:'+id,title,class:'мини-приложения',group,route,screen:id,permission:'владелец',release:'V3',
    holdReason:reason,
    run:()=>showScreen(title,reason+'. Экран открыт; действий через него пока нет.')});
  rows.push({route,screen:id,action:'адаптер:'+id,handler:'showScreen',permission:'владелец'});
});
/* Таблица маршрутов из реестра страниц */
X.routes=function(){
  return X.actions().filter(a=>a.route).map(a=>({route:a.route,screen:a.screen||a.class,action:a.id,handler:a.run?'run':'HOLD',permission:a.permission}))
    .concat(rows.filter(r=>!X.actions().some(a=>a.route===r.route)));
};
/* Переход по хэшу: #/… ищется в таблице; #разделы (старые якоря) не трогаются */
function go(){
  let raw='';try{raw=decodeURIComponent(location.hash||'')}catch(e){return}
  if(!raw.startsWith('#/'))return;
  const a=X.actions().find(x=>x.route===raw);
  if(!a){if(X.toast)X.toast('Нет такого маршрута: '+raw);return}
  if(a.run){a.run();return}
  if(X.toast)X.toast(a.holdReason||'Нет данных');
  showScreen(a.title,a.holdReason||'Нет данных');
}
W.addEventListener('hashchange',go);
/* Первая загрузка по прямой ссылке */
if(location.hash.startsWith('#/'))setTimeout(go,0);
})();
