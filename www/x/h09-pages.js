/* H09 · разделы R1-ST2-04: радио, письма в будущее, архив снов, музей ошибок, библиотека невозможного.
   Всё хранится только в этом браузере (ключи nox.p.*). Адреса станций добавляет пользователь, ничего не выдумывается. */
(()=>{
'use strict';
const KEY='nox.p.';
const load=k=>{try{const v=JSON.parse(localStorage.getItem(KEY+k));return Array.isArray(v)?v:[]}catch(e){return[]}};
const store=(k,v)=>{try{localStorage.setItem(KEY+k,JSON.stringify(v));return true}catch(e){return false}};
const el=(t,a={},...kids)=>{const n=document.createElement(t);for(const[k,v]of Object.entries(a)){if(k==='text')n.textContent=v;else if(k==='class')n.className=v;else n.setAttribute(k,v)}n.append(...kids.filter(x=>x!=null));return n};
const btn=(text,fn)=>{const b=el('button',{type:'button',text});b.onclick=fn;return b};
const note=t=>el('p',{class:'ifn',role:'status',text:t});
const day=()=>{const d=new Date();return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)};
function journal(host,key,o){
  const list=el('ul',{class:'h9p-list'}),msg=note('Хранится только в этом браузере.');
  const title=el('input',{type:'text',placeholder:o.title,'aria-label':o.title,maxlength:'120'}),text=el('textarea',{placeholder:o.text,'aria-label':o.text,rows:'4'});
  const date=o.sealed?el('input',{type:'date',min:day(),'aria-label':'Дата, когда письмо откроется'}):null;
  const draw=()=>{const a=load(key);list.replaceChildren(...a.map((x,i)=>{const closed=x.open&&x.open>day();
    return el('li',{},el('b',{text:x.t}),el('small',{text:closed?'Запечатано до '+x.open.split('-').reverse().join('.'):new Date(x.at).toLocaleDateString('ru-RU')}),closed?null:el('p',{text:x.x}),
      btn('Удалить',()=>window.NOXconfirm?NOXconfirm({what:'Удалить «'+x.t+'»',where:'только этот браузер',risk:'запись пропадёт',undo:'отменить нельзя',run:()=>{const b=load(key);b.splice(i,1);store(key,b);draw()}}):null))}));
    if(!a.length)list.append(el('li',{},note('Записей пока нет.')))};
  const add=btn(o.add,()=>{const t=title.value.trim(),x=text.value.trim();if(!t&&!x){msg.textContent='Введите название или текст.';return}
    if(date&&!(date.value>day())){msg.textContent='Выберите дату открытия позже сегодняшней.';return}
    const a=load(key);a.unshift({t:t||'Без названия',x,at:Date.now(),open:date?date.value:''});
    if(!store(key,a)){msg.textContent='Не сохранено: хранилище браузера заполнено.';return}
    title.value=text.value='';msg.textContent='Сохранено в этом браузере.';draw()});
  host.append(el('article',{class:'if h9p'},msg,title,text,date,add,list));draw();
}
function radio(host){
  const list=el('ul',{class:'h9p-list'}),msg=note('Станции добавляете вы: вставьте прямой адрес потока (https). До 10 станций.');
  const name=el('input',{type:'text',placeholder:'Название станции','aria-label':'Название станции'}),url=el('input',{type:'url',placeholder:'https://… адрес потока','aria-label':'Адрес потока'});
  const au=el('audio',{controls:'',preload:'none'});au.hidden=true;au.onerror=()=>{msg.textContent='Поток не открылся: проверьте адрес.'};
  const draw=()=>{const a=load('radio');list.replaceChildren(...a.map((s,i)=>el('li',{},el('b',{text:s.n}),el('small',{text:s.u}),
    btn('Слушать',()=>{au.hidden=false;au.src=s.u;au.play().catch(()=>{msg.textContent='Поток не открылся: проверьте адрес.'})}),
    btn('Удалить',()=>{const b=load('radio');b.splice(i,1);store('radio',b);draw()}))));
    if(!a.length)list.append(el('li',{},note('Станций пока нет.')))};
  const add=btn('Добавить станцию',()=>{const u=url.value.trim(),a=load('radio');if(!/^https:\/\//i.test(u)){msg.textContent='Нужен адрес, начинающийся с https://';return}
    if(a.length>=10){msg.textContent='Уже 10 станций: удалите лишнюю.';return}a.push({n:name.value.trim()||'Станция '+(a.length+1),u});store('radio',a);name.value=url.value='';draw()});
  host.append(el('article',{class:'if h9p'},msg,au,list,name,url,add));draw();
  window.NOXclean?.(()=>au.pause());
  new MutationObserver((_,o)=>{const pg=document.getElementById('page');if(!au.isConnected||pg.hidden){au.pause();o.disconnect()}}).observe(document.getElementById('page'),{subtree:true,childList:true,attributes:true,attributeFilter:['hidden']});
}
/* R2-STD-07: роли-студии с мастер-промптом и памятью; запрос уходит только через NOXbus */
function roles(host){
  const NAMES=['Писатель','Аналитик','Редактор','Исследователь','Переводчик','Стратег'];
  const get=()=>{try{return JSON.parse(localStorage.getItem(KEY+'roles'))||{}}catch(e){return{}}};
  let cur=NAMES[0];
  const tabs=el('div',{class:'h9p-tabs',role:'tablist','aria-label':'Роль'}),mp=el('textarea',{rows:'4',placeholder:'Мастер-промпт роли','aria-label':'Мастер-промпт'}),mem=el('textarea',{rows:'4',placeholder:'Память роли: что помнить','aria-label':'Память роли'}),q=el('textarea',{rows:'3',placeholder:'Задание','aria-label':'Задание'}),out=el('p',{role:'status'}),msg=note('Хранится в этом браузере.');
  const show=()=>{const r=get()[cur]||{};mp.value=r.p||'';mem.value=r.m||'';out.textContent='';tabs.replaceChildren(...NAMES.map(n=>{const b=btn(n,()=>{cur=n;show()});b.setAttribute('role','tab');b.setAttribute('aria-selected',String(n===cur));return b}))};
  const keep=()=>{const a=get();a[cur]={p:mp.value,m:mem.value};try{localStorage.setItem(KEY+'roles',JSON.stringify(a))}catch(e){msg.textContent='Не сохранено: хранилище заполнено.'}};
  mp.oninput=mem.oninput=keep;
  const ask=btn('Спросить',()=>{const B=window.NOXbus,c=B?.can?B.can('chat.turn'):{state:'hold',reason:'шина не загружена'};
    if(!q.value.trim()){out.textContent='Напишите задание.';return}
    if(c.state!=='ok'||!B.turn){out.textContent='HOLD: '+(c.reason||'сервер NOX не подключён');return}
    out.textContent='';const h=B.turn({conversationId:'role-'+cur,messages:[{role:'user',content:[mp.value,mem.value&&'Память роли: '+mem.value,q.value].filter(Boolean).join('\n\n')}],context:{page:'Роли-студии'}},f=>{if(f.type==='text')out.textContent+=f.delta});
    h.done.then(e=>{if(e.state!=='ok')out.textContent='HOLD: '+(e.reason||e.state)})});
  const man=btn('Скачать манифест',()=>{const r=get()[cur]||{};window.NOXdownload?.('role.json','data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify({id:'role-'+cur,title:cur,masterPrompt:r.p||'',memoryKey:KEY+'roles.'+cur,perms:['chat.turn']},null,2)))});
  host.append(el('article',{class:'if h9p'},msg,tabs,mp,mem,q,ask,man,out));show();
}
/* R2-SEC-02 «Эффекты»: уровни качества и спокойный режим — кнопки обслуживает x/h10-quality.js */
function effects(host){
  const q=[['auto','Авто'],['max','Максимум'],['bal','Баланс'],['eco','ECO'],['reduced','Без движения']];
  const row=el('div',{class:'h9p-tabs'},...q.map(([k,n])=>el('button',{type:'button','data-quality-b':k,'aria-pressed':String((document.body.dataset.qualityChoice||'auto')===k),text:n})));
  host.append(el('article',{class:'if h9p'},note('Движение и качество этой страницы. Выбор хранится в браузере.'),row,
    el('button',{type:'button','data-calm-b':'','aria-pressed':String(document.body.classList.contains('calm')),text:'Спокойный режим'}),
    btn('Пауза или пуск движения',()=>document.body.classList.toggle('paused'))));
}
const PAGES={
  'Эффекты':['synapse',effects],
  'Роли-студии':['e_roles',roles],
  'Радио':['e_music',radio],
  'Письма в будущее':['e_books',h=>journal(h,'letters',{title:'Кому или о чём',text:'Текст письма',add:'Запечатать письмо',sealed:1})],
  'Архив снов':['somnium',h=>journal(h,'dreams',{title:'Название сна',text:'Что снилось',add:'Записать сон'})],
  'Музей ошибок':['forge',h=>journal(h,'mistakes',{title:'Ошибка',text:'Что пошло не так и чему научила',add:'Добавить в музей'})],
  'Библиотека невозможного':['e_universe',h=>journal(h,'impossible',{title:'Идея',text:'Почему пока невозможно',add:'Поставить на полку'})]
};
const base=window.NOXpage;
function openPage(n){
  base?.('Избранное'); /* готовое окно раздела из pages.js, дальше меняется только содержимое */
  const pg=document.getElementById('page');if(!pg)return;
  pg.querySelector('h2').textContent=n;pg.querySelector('.pg-hero i').style.backgroundImage=`url(${PAGES[n][0]}.jpg)`;
  pg.querySelector('.pg-fav').style.display='none';
  const body=pg.querySelector('.pg-body');body.replaceChildren();PAGES[n][1](body);
}
window.NOXpage=n=>{const pg=document.getElementById('page');if(pg)pg.querySelector('.pg-fav').style.display='';PAGES[n]?openPage(n):base?.(n)};
/* карточки новых разделов в общем списке «Все разделы» */
const pg=document.getElementById('page');
if(pg)new MutationObserver(()=>{const q=pg.querySelector('.pg-body>.pg-q');if(!q||pg.querySelector('.h9p-g'))return;
  pg.querySelector('.pg-fav').style.display='';
  const sec=el('section',{class:'pg-g h9p-g'},el('h3',{text:'Личное'}),el('div',{class:'pg-grid'},...Object.entries(PAGES).filter(([n])=>n!=='Эффекты').map(([n,[pic]])=>{const b=el('button',{type:'button','data-h9p':n},el('i',{style:`background-image:url(${pic}.jpg)`}),el('span',{text:n}));b.onclick=e=>{e.stopPropagation();openPage(n)};return b})));
  q.after(sec);
}).observe(pg,{subtree:true,childList:true});
const css=document.createElement('style');
css.textContent='.h9p{display:grid;gap:10px}.h9p input,.h9p textarea{box-sizing:border-box;width:100%;min-height:44px;padding:8px 10px;border-radius:10px;border:1px solid #ff9d3d55;background:transparent;color:inherit;font:inherit}.h9p button{min-height:44px;padding:0 14px;border-radius:10px;border:1px solid #ff9d3d55}.h9p audio{width:100%}.h9p audio[hidden]{display:none}.h9p-tabs{display:flex;flex-wrap:wrap;gap:6px}.h9p-tabs [aria-selected=true]{background:#e8792b;color:#14100d}.h9p-list{list-style:none;margin:0;padding:0;display:grid;gap:8px}.h9p-list li{display:grid;gap:4px;border-bottom:1px solid #ff9d3d33;padding-bottom:8px}.h9p-list p{margin:0;white-space:pre-wrap}.h9p-list small{opacity:.7;word-break:break-all}.h9p-list button{justify-self:start}';
document.head.appendChild(css);
})();
