/* H05 · действия над репликами, ветки, варианты и сравнение, теги и {{шаблоны}}, выделение, поиск по всем чатам,
   блокнот/виджеты/события, мини-чат, фазы и карточки по кадрам сервера, телефонная компоновка. Данные не выдумываются. */
(()=>{
'use strict';
const H=window.NOXh05=window.NOXh05||{};
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const btn=(x,fn,c)=>{const b=el('button',c||'',x);b.type='button';b.addEventListener('click',fn);return b};
const log=$('#log');if(!log)return;
const col=log.closest('.col'),reso=$('#reso'),form=$('form.ask',col),input=$('input',form);
const say=t=>H.note&&H.note(t,'h05-hold');
const raw=m=>m.dataset.raw!=null?m.dataset.raw:($('.h05-txt',m)||m).textContent||'';
const need=p=>window.NOXneed?window.NOXneed(p):Promise.reject(new Error('нет загрузчика'));
const sheet=(title,node,snap)=>{
 if(window.NOXx&&NOXx.sheet){NOXx.sheet({title,content:node,snap:snap||'full'});return}
 say(title+': лист недоступен.');
};
/* макетная плашка «NOX не подключён» в новом диалоге мешает истории */
const clean=()=>$$(':scope>.msg',log).forEach(m=>{if(/^(Новый диалог\. NOX не подключён|Это макет)/.test(m.textContent))m.remove()});
new MutationObserver(clean).observe(log,{childList:true});clean();

/* ---------- ветки: новый диалог с копией переписки до выбранной реплики, исходный не меняется ---------- */
function branch(upto,inclusive){
 const nd=$('#nd');if(!nd){say('Список диалогов ещё не готов.');return false}
 if(H.busyTurn&&H.busyTurn()){say('Дождитесь конца ответа или нажмите STOP.');return false}
 const kids=[...log.children],i=kids.indexOf(upto);if(i<0)return false;
 const copy=kids.slice(0,inclusive?i+1:i).map(n=>n.cloneNode(true));
 copy.forEach(n=>{if(n.dataset.conv)n.dataset.conv='b-'+Date.now().toString(36)});
 nd.click();log.replaceChildren(...copy);
 say('Новая ветка. Исходный диалог сохранён в колонке «Диалоги».');
 return true;
}
const lastUser=m=>{let p=m.previousElementSibling;while(p&&!p.classList.contains('h05-me'))p=p.previousElementSibling;return p};
function again(ai){
 if(H.busyTurn()){say('Ответ ещё идёт.');return}
 const u=lastUser(ai);if(!u){say('Нет вопроса для повтора.');return}
 const vars=JSON.parse(ai.dataset.vars||'[]');if(raw(ai))vars.push(raw(ai));
 /* не последняя пара: повтор идёт в отдельной ветке, чтобы не стереть продолжение */
 const later=$$(':scope>.h05-me',log).pop()!==u;
 const q=raw(u),idx=[...log.children].indexOf(u);
 if(later){if(!branch(u,true))return}else{let n=u.nextElementSibling;while(n){const x=n.nextElementSibling;n.remove();n=x}}
 H.send(q,{again:true,vars,idx});
}
function variant(ai,b){
 const v=JSON.parse(ai.dataset.vars||'[]');if(!v.length)return;
 const all=v.concat(ai.dataset.raw||''),i=((ai.dataset.vi!=null?+ai.dataset.vi:all.length-1)+1)%all.length;
 ai.dataset.vi=i;H.md($('.h05-txt',ai),all[i]);b.textContent='‹ Вариант '+(i+1)+'/'+all.length;
}
function compare(ai){
 const v=JSON.parse(ai.dataset.vars||'[]');if(!v.length)return;
 need('diff/diff.min.js').then(()=>{
  const d=el('div','h05-diff');
  d.append(el('p','','Зелёное добавлено в новом варианте, зачёркнутое убрано.'));
  const body=el('div','h05-difft');
  window.Diff.diffWords(v[v.length-1],ai.dataset.raw||'').forEach(p=>body.append(el(p.added?'ins':p.removed?'del':'span','',p.value)));
  d.append(body);sheet('Сравнение ответов',d);
 }).catch(()=>say('Сравнение: библиотека не загрузилась.'));
}
function note(text){
 const n=$('#note');if(!n)return;
 n.value=(n.value?n.value+'\n':'')+text;n.dispatchEvent(new Event('input',{bubbles:true}));
 const d=H.note&&H.note('Добавлено в блокнот.','h05-hold');
 window.NOXbus&&NOXbus.call&&NOXbus.call('notes.save',{text}).catch(()=>{});
 const u=btn('Отменить',()=>{n.value=n.value.replace(new RegExp('\\n?'+text.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'$'),'');n.dispatchEvent(new Event('input',{bubbles:true}));u.remove()},'h05-undo');
 log.append(u);setTimeout(()=>u.remove(),10000);
}
function speak(text){
 const S=window.speechSynthesis;
 if(!S){say('Этот браузер не умеет читать вслух.');return}
 if(S.speaking){S.cancel();return}
 const u=new SpeechSynthesisUtterance(text.replace(/[*_`#>|]/g,''));u.lang='ru-RU';S.speak(u);
}
log.addEventListener('click',e=>{
 const b=e.target.closest('button[data-h5]');if(!b){if(e.target.closest('.h05-retry')){const u=$$(':scope>.h05-me',log).pop();if(u&&!H.busyTurn()){const a=$$(':scope>.h05-ai',log).pop();if(a)again(a)}}return}
 const m=b.closest('.h05-msg'),t=raw(m),k=b.dataset.h5;
 if(k==='copy')H.copy(t);
 else if(k==='quote')H.put(t.split('\n').map(l=>'> '+l).join('\n')+'\n\n');
 else if(k==='edit'){if(branch(m,false))H.put(t)}
 else if(k==='branch')branch(m,true);
 else if(k==='again')again(m);
 else if(k==='var')variant(m,b);
 else if(k==='diff')compare(m);
 else if(k==='note')note(t);
 else if(k==='speak')speak(t);
 else if(k==='cont'){const u=lastUser(m);H.send('Продолжи прерванный ответ с места остановки.',{continueOf:u&&u.dataset.conv})}
},true);
/* старые кнопки «Повторить» после перезагрузки обслуживает делегирование выше */
input.addEventListener('keydown',e=>{ /* ↑ в пустом поле — правка последнего сообщения */
 if(e.key==='ArrowUp'&&!input.value){const u=$$(':scope>.h05-me',log).pop();if(u){e.preventDefault();H.put(raw(u))}}
});

/* ---------- теги, {{переменные}}, оценка токенов ---------- */
const TAGS=['Кратко','Подробно','Проще','Пример','Таблица','План','Проверь','Источники','Перевод','Продолжи'];
const tags=el('div','h05-tags');
TAGS.forEach(t=>tags.append(btn(t,()=>{input.value=(input.value?input.value.replace(/\s+$/,'')+' ':'')+t+': ';input.dispatchEvent(new Event('input',{bubbles:true}));input.focus()})));
const meter=el('div','h05-meter');
input.addEventListener('input',()=>{meter.textContent=input.value?'≈'+Math.ceil(input.value.length/4)+' токенов (оценка)':''});
form.before(tags,meter);
addEventListener('submit',e=>{
 if(e.target!==form)return;
 const names=[...new Set([...input.value.matchAll(/\{\{\s*([^{}]{1,40}?)\s*\}\}/g)].map(m=>m[1]))];
 if(!names.length)return;
 e.preventDefault();e.stopImmediatePropagation();
 $('.h05-vars',col)?.remove();
 const f=el('form','h05-vars');
 names.forEach(n=>{const l=el('label','',n),i=el('input');i.name=n;i.required=true;l.append(i);f.append(l)});
 const go=el('button','','Подставить');go.type='submit';f.append(go);
 f.addEventListener('submit',ev=>{ev.preventDefault();ev.stopPropagation();
  input.value=input.value.replace(/\{\{\s*([^{}]{1,40}?)\s*\}\}/g,(m,n)=>f.elements[n]?f.elements[n].value:m);f.remove();input.focus()});
 form.before(f);f.querySelector('input').focus();
},true);
addEventListener('submit',e=>{if(e.target===form)setTimeout(()=>{if(!input.value)meter.textContent=''},0)},true);

/* ---------- выделение в ответе → Спросить / Проверить / Цитата / В заметку ---------- */
const pop=el('div','h05-sel');pop.hidden=true;document.body.append(pop);
let picked='';
[['Спросить',t=>H.put('Что значит «'+t+'»?')],['Проверить',t=>H.put('Проверь и укажи источники: «'+t+'»')],['Цитата',t=>H.put('> '+t+'\n\n')],['В заметку',note]].forEach(([n,fn])=>{
 const b=btn(n,()=>{fn(picked);pop.hidden=true;getSelection().removeAllRanges()});b.addEventListener('pointerdown',e=>e.preventDefault());pop.append(b)});
document.addEventListener('selectionchange',()=>{
 const s=getSelection(),t=s&&s.rangeCount?String(s).trim():'';
 const inside=t&&log.contains(s.anchorNode)&&s.anchorNode.parentElement?.closest('.h05-msg');
 pop.hidden=!inside;if(inside)picked=t.slice(0,500);
});

/* ---------- поиск по всем чатам (инкогнито не сохраняется сервером и не индексируется) ---------- */
const ds=$('#ds');
if(ds){
 const out=el('div','h05-found');$('#dl')?.after(out);
 const tmp=()=>document.createElement('template');
 ds.addEventListener('input',()=>{
  out.replaceChildren();const q=ds.value.trim().toLowerCase();if(q.length<2)return;
  let dg;try{dg=JSON.parse(localStorage.getItem('nox.m.dlg'))}catch(e){}
  let n=0;(dg&&dg.l||[]).forEach((d,i)=>{
   if(n>=30)return;const t=tmp();t.innerHTML=d.h; /* template не выполняет код и не грузит ресурсы */
   $$('.h05-me,.h05-ai,.msg',t.content).forEach(m=>{
    const x=raw(m),p=x.toLowerCase().indexOf(q);if(p<0||n>=30)return;n++;
    out.append(btn(d.n+': …'+x.slice(Math.max(0,p-30),p+60)+'…',()=>{
     $('#dl [data-d="'+i+'"]')?.click();
     setTimeout(()=>{const h=$$(':scope>*',log).find(z=>raw(z).toLowerCase().includes(q));if(h){h.classList.add('h05-hit');h.scrollIntoView({block:'center'});tab(2)}},50);
    },'row tap'));
   });
  });
  if(!n)out.append(el('p','mu','В текстах диалогов не найдено'));
 });
}
const tab=i=>$$('#reso .rtabs button')[i]?.click();
H.context=H.context||{};
window.NOXx=window.NOXx||{};
NOXx.chat=Object.assign(NOXx.chat||{},{
 open:n=>{const b=$$('#dl [data-d]')[n-1];if(b){window.go&&go('reso');b.click()}},
 next:()=>{const l=$$('#dl [data-d]'),i=l.findIndex(b=>b.classList.contains('on'));if(l.length)l[(i+1)%l.length].click()}
});

/* ---------- 5-я колонка: блокнот, виджеты, события ---------- */
const fifth=$$('#reso .reso>.col')[4];
if(fifth&&!$('.h05-t5',fifth)){
 const bar=el('div','h05-t5'),ev=el('div','h05-events');
 const nt=$('#note',fifth),h3=$('h3',fifth);
 const kids=[...fifth.children].filter(c=>c!==h3&&c!==nt);
 const pages=[[nt],kids,[ev]];
 const show=i=>{pages.forEach((p,k)=>p.forEach(x=>x&&x.classList.toggle('h05-off',k!==i)));$$('button',bar).forEach((b,k)=>b.setAttribute('aria-selected',k===i))};
 ['Блокнот','Виджеты','События'].forEach((n,i)=>bar.append(btn(n,()=>show(i))));
 h3?h3.after(bar):fifth.prepend(bar);fifth.append(ev);
 ev.append(el('p','mu','Нет данных: сервер событий не присылал.'));
 window.NOXbus&&NOXbus.on&&NOXbus.on('events',d=>{const l=Array.isArray(d)?d:d&&d.events;if(!Array.isArray(l)||!l.length)return;ev.replaceChildren(...l.slice(-30).reverse().map(x=>el('p','',String(x.title||x.text||x.type||x))))});
 show(0);
}

/* ---------- кадры сервера: фазы, уточнение, карточки ---------- */
const PH=['Анализ','Критика','Проверка','Ответ'],KEY={analysis:0,critique:1,check:2,verify:2,answer:3};
const CARD={answer:'Ответ с источниками',council:'След консилиума',vibe_diff:'Изменения',action_gate:'Подтверждение действия',artifact:'Артефакт',table:'Таблица',chart:'Диаграмма',file:'Файл'};
H.phaseEnd=ai=>$('.h05-phases',ai)?.classList.add('end');
H.frame=(ai,f,buf)=>{
 if(f.type==='phase'){
  let p=$('.h05-phases',ai);if(!p){p=el('div','h05-phases');PH.forEach(n=>p.append(el('span','',n)));ai.prepend(p)}
  const i=typeof f.index==='number'?f.index:KEY[f.name||f.phase];if(i!=null&&p.children[i])p.children[i].classList.add('on');
 }else if(f.type==='refine'){
  if(typeof f.text==='string'){buf.set(f.text);ai.classList.add('h05-refined');setTimeout(()=>ai.classList.remove('h05-refined'),3000)}
 }else{
  const id=String(f.id||f.card_id||'0');
  let c=$$('.h05-card',ai).find(x=>x.dataset.id===id);
  if(!c){c=el('details','h05-card');c.open=true;c.dataset.id=id;c.append(el('summary','',CARD[f.kind||f.card]||String(f.title||f.kind||'Карточка')),el('pre','h05-pre'));ai.append(c)}
  const d=f.delta??f.data??f.text;
  if(d!=null)$('pre',c).textContent+=typeof d==='string'?d:JSON.stringify(d,null,1);
  const k=f.kind||f.card;
  if(f.badge&&['ФАКТ','ПРОВЕРЕНО КОДОМ','ГИПОТЕЗА','НЕ ЗНАЮ'].includes(f.badge))c.append(el('b','h05-badge',f.badge));
  if(k==='artifact'&&typeof f.html==='string'){let fr=$('iframe',c);if(!fr){fr=el('iframe','h05-art');fr.setAttribute('sandbox','allow-scripts');fr.title='Артефакт (песочница)';c.append(fr)}fr.srcdoc='<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\';script-src \'unsafe-inline\';img-src data:">'+f.html}
  if(k==='vibe_diff'&&/^done|_done$/.test(f.type)){const pre=$('pre',c);pre.replaceChildren(...pre.textContent.split('\n').map(l=>el('span',l[0]==='+'?'h05-add':l[0]==='-'?'h05-rem':'',l+'\n')))}
  if((k==='action_gate'||k==='vibe_diff')&&!$('.h05-gate',c)){const g=el('div','h05-gate');(k==='vibe_diff'?['Применить','Откатить']:['Подтвердить']).forEach(n=>{const b=el('button','',n+' — HOLD');b.type='button';b.disabled=true;g.append(b)});g.append(el('p','mu','Действие выполняет сервер: маршрут подтверждения не подключён.'));c.append(g)}
 }
};

/* ---------- мини-чат на любой странице: тот же диалог, с контекстом открытого окна ---------- */
const mini=btn('Спросить',()=>{
 const box=el('div','h05-mini'),view=el('div','h05-miniv'),f=el('form'),i=el('input');
 const win=$('#sheet');const where=win&&!win.hidden?($('h2,h3,b',win)?.textContent||'окно').trim().slice(0,60):($('#page:not([hidden]) h2')?.textContent||location.hash.slice(1)||'главная');
 i.placeholder='Вопрос о: '+where;i.setAttribute('aria-label','Сообщение мини-чата');
 const s=el('button','','→');s.type='submit';f.append(i,s);
 const draw=()=>{view.replaceChildren(...$$(':scope>.h05-msg',log).slice(-4).map(m=>el('p',m.classList.contains('h05-me')?'h05-u':'',($('.h05-txt',m)||m).textContent||'…')));view.scrollTop=1e9};
 const mo=new MutationObserver(()=>view.isConnected?draw():mo.disconnect());
 f.addEventListener('submit',e=>{e.preventDefault();e.stopPropagation();const v=i.value.trim();if(!v)return;H.context={studio_id:where};if(H.send(v))i.value='';H.context={};draw()});
 box.append(view,f,btn('Открыть весь диалог',()=>{box.closest('dialog')?.close();window.go&&go('reso');tab(2)}));
 sheet('Мини-чат',box,'half');draw();mo.observe(log,{childList:true,subtree:true,characterData:true});
},'h05-minib');
document.body.append(mini);
const near=()=>{const r=reso.getBoundingClientRect();mini.hidden=r.top<innerHeight*.6&&r.bottom>innerHeight*.4};
addEventListener('scroll',near,{capture:true,passive:true});setTimeout(near,500);

/* ---------- телефон: поле ввода всегда видно, инструменты свёрнуты ---------- */
const head=$('.h05-head',col);
if(head){const m=btn('Ещё ▾',()=>{const on=col.classList.toggle('h05-open');m.textContent=on?'Свернуть ▴':'Ещё ▾';m.setAttribute('aria-expanded',on)},'h05-moreb');head.append(m)}

/* ---------- меню «+», режимы, команды со слэшем ---------- */
const busCall=(cap,data,title)=>{
 const B=window.NOXbus;if(!B||!B.call){say(title+': HOLD — адаптер не подключён.');return}
 B.call(cap,data).then(env=>{
  if(!env||env.state!=='ok'){say(title+': '+(env&&env.state==='hold'?'HOLD — ':'нет данных — ')+((env&&env.reason)||'сервер не ответил'));return}
  const d=env.data,l=Array.isArray(d)?d:d&&(d.items||d.results||d.facts)||[];
  if(cap==='memory.facts'){const box=el('div','h05-list');l.forEach(x=>{const row=el('p','',String(x.text||x.value||x.title||x));row.append(btn('Забыть',()=>window.NOXbus.call('memory.forget',{id:x.id}).then(r=>{if(r&&r.state==='ok'){row.textContent='Удалено (подтверждено сервером).'}else say('Забыть: HOLD — '+((r&&r.reason)||'нет подтверждения сервера'))})));box.append(row)});if(!l.length)box.append(el('p','','Фактов нет.'));sheet(title,box,'full');return}
  const box=el('div');l.length?l.slice(0,30).forEach(x=>box.append(el('p','',typeof x==='string'?x:String(x.title||x.text||x.value||JSON.stringify(x))))):box.append(el('p','',d&&!Array.isArray(d)?JSON.stringify(d):'Пусто'));
  sheet(title,box,'half');
 }).catch(()=>say(title+': сервер не ответил.'));
};
function template(){
 const l=['Разбери {{что}} и выдели риски','Составь план на {{срок}} по теме {{тема}}','Объясни {{понятие}} простыми словами','Сравни {{первое}} и {{второе}} таблицей'];
 const box=el('div','h05-list');l.forEach(t=>box.append(btn(t,()=>{box.closest('dialog')?.close();H.put(t)})));sheet('Шаблоны',box,'half');
}
function roles(){
 const l=$$('#rolesx .tl:not([aria-hidden])').map(t=>t.dataset.t).filter(Boolean),box=el('div','h05-list');
 [...new Set(l)].forEach(n=>box.append(btn(n,()=>{box.closest('dialog')?.close();H.put(input.value,'@'+n+' ')})));
 if(!l.length)box.append(el('p','','Нет данных'));sheet('Роли',box,'full');
}
function plus(){
 const box=el('div','h05-list'),close=()=>box.closest('dialog')?.close();
 const item=(n,fn,off)=>{const b=btn(n,()=>{close();fn()});if(off)b.disabled=true;box.append(b);return b};
 item('Файл',()=>$('.h05-tools input[type=file]:not([capture])',col)?.click());
 item('Камера',()=>$('.h05-tools input[capture]',col)?.click());
 item('Шаблон',template);
 item('Заметка из поля',()=>{if(input.value.trim())note(input.value.trim());else say('Поле пустое.')});
 item('Роль',roles);
 item('Искать в вебе',()=>{const q=input.value.trim();q?busCall('search.web',{q},'Поиск в вебе'):say('Напишите запрос в поле, затем «Искать в вебе».')});
 item('Что NOX помнит обо мне',()=>busCall('memory.facts',{},'Память'));
 item(H.incognito?'Инкогнито: включено — выключить':'Инкогнито: выключено — включить',()=>{H.incognito=!H.incognito;col.classList.toggle('h05-inc',H.incognito);say(H.incognito?'Инкогнито включено. Пока сервер не подтвердил режим без памяти, отправка остановлена (HOLD).':'Инкогнито выключено.')});
 item('Внешние советники — HOLD: нужен согласованный фильтр личных данных на сервере',()=>{},true);
 item('Присяжный перевод — в студию «Перевод»',()=>{window.NOXpage&&NOXpage('Перевод')});
 (H.extra||[]).forEach(([n,fn])=>item(n,fn||(()=>{}),!fn));
 sheet('Добавить',box,'full');
}
const plusb=btn('+',plus,'h05-plus');plusb.setAttribute('aria-label','Добавить: файл, камера, шаблон, заметка, роль');form.prepend(plusb);
const CMD={
 '/note':a=>a?note(a):say('Напишите: /note текст'),
 '/search':a=>a?busCall('search.web',{q:a},'Поиск'):say('Напишите: /search запрос'),
 '/model':()=>busCall('system.status',{},'Модели'),
 '/summarize':a=>H.send('Сделай краткое резюме: '+(a||'всего этого диалога')),
 '/table':a=>H.send('Оформи таблицей: '+(a||'последний ответ')),
 '/sub':a=>{const n=(H.subs=(H.subs||0));if(n>=10){say('Не больше 10 подзадач одновременно.');return}if(!a){say('Напишите: /sub поручение');return}H.subs=n+1;busCall('role.task',{task:a},'Подзадача '+H.subs)}
};
addEventListener('submit',e=>{
 if(e.target!==form)return;const m=/^(\/[a-z]+)\s*([\s\S]*)$/.exec(input.value.trim());if(!m||!CMD[m[1]])return;
 e.preventDefault();e.stopImmediatePropagation();input.value='';meter.textContent='';CMD[m[1]](m[2]);
},true);

/* ---------- кнопки переделки, графики из блока ```chart, жесты ---------- */
const after0=H.afterAnswer;
H.afterAnswer=(ai,buf,state)=>{
 after0&&after0(ai,buf,state);
 const bar=$('.h05-acts',ai);
 if(bar&&buf&&state==='IDLE'){['Короче','Длиннее','Проще'].forEach(n=>{const b=el('button','',n);b.type='button';b.addEventListener('click',()=>H.send(n+': перепиши последний ответ'));bar.append(b)});bar.dataset.more='1'}
 charts(ai);
};
function charts(ai){
 $$('pre>code.language-chart',ai).forEach(code=>{
  let o;try{o=JSON.parse(code.textContent)}catch(e){return}
  const box=el('div','h05-chart');code.parentElement.replaceWith(box);
  need('echarts/echarts.min.js').then(()=>{const c=window.echarts.init(box,'dark');c.setOption(Object.assign({backgroundColor:'transparent'},o))}).catch(()=>{box.textContent='Диаграмма не построена.'});
 });
}
let sx=0,sy=0,st=0,target=null,hold=0;
reso.addEventListener('pointerdown',e=>{
 if(e.pointerType!=='touch')return;sx=e.clientX;sy=e.clientY;st=Date.now();target=e.target.closest('.h05-msg');
 clearTimeout(hold);if(target&&!e.target.closest('button,a'))hold=setTimeout(()=>{
  const m=target,box=el('div','h05-list'),t=raw(m),close=()=>box.closest('dialog')?.close();
  [['Копировать',()=>H.copy(t)],['Цитата',()=>H.put('> '+t+'\n\n')],['Ветка отсюда',()=>branch(m,true)],['В заметку',()=>note(t)],['Прочитать вслух',()=>speak(t)]].forEach(([n,fn])=>box.append(btn(n,()=>{close();fn()})));
  sheet('Сообщение',box,'half');
 },450);
},{passive:true});
['pointermove','pointerup','pointercancel','scroll'].forEach(n=>reso.addEventListener(n,e=>{
 if(n!=='pointermove'||Math.hypot(e.clientX-sx,e.clientY-sy)>10)clearTimeout(hold);
},{passive:true,capture:true}));
reso.addEventListener('pointerup',e=>{
 if(e.pointerType!=='touch'||Date.now()-st>600)return;const dx=e.clientX-sx,dy=e.clientY-sy;if(Math.abs(dy)>40)return;
 if(target&&log.contains(target)&&dx>64&&sx>40){H.put('> '+raw(target)+'\n\n');return}
 if(sx<28&&dx>64)tab(0);else if(sx>innerWidth-28&&dx<-64)tab(4);
},{passive:true});

/* ---------- орб состояния у заголовка чата ---------- */
const h3=$('h3',col),orb=btn('',()=>input.focus(),'h05-orb');orb.setAttribute('aria-label','Состояние NOX. Перейти к полю ввода');h3&&h3.prepend(orb);
const orbState=()=>{const v=H.st?H.st.v:'HOLD';orb.dataset.s=['WAITING','TOOL_RUNNING','STALE'].includes(v)?'think':v==='STREAMING'?'speak':v==='ERROR'?'err':v==='IDLE'?'idle':'off'};
new MutationObserver(orbState).observe($('.h05-state',col)||col,{childList:true,subtree:true,characterData:true});orbState();

/* ---------- ожидание ответа, «почему так», без источника, закрепление, оглавление и мульти-выбор ---------- */
let t0=0,tick=0;
document.addEventListener('nox:chat-busy',e=>{
 clearInterval(tick);let w=$('.h05-wait',col);
 if(!e.detail.busy){w&&w.remove();return}
 t0=Date.now();if(!w){w=el('div','h05-wait');log.after(w)}
 const paint=()=>{const s=Math.round((Date.now()-t0)/1000);w.textContent='Прошло '+s+' с'+(s>8?' · дольше обычного, не обрываю':'')};paint();tick=setInterval(paint,1000);
});
const after1=H.afterAnswer;
H.afterAnswer=(ai,buf,state)=>{
 after1&&after1(ai,buf,state);
 const bar=$('.h05-acts',ai);if(!bar)return;
 if(state==='IDLE'&&buf&&!/https?:\/\/|\[\d+\]/.test(buf)&&!$('.h05-nosrc',ai))bar.before(el('div','h05-meta h05-nosrc','без источника'));
 ai.dataset.at=ai.dataset.at||new Date().toLocaleString('ru-RU');ai.dataset.sec=ai.dataset.sec||Math.round((Date.now()-t0)/1000);
 [['why','Почему так'],['fix','Закрепить'],['png','PNG']].forEach(([k,n])=>{const b=el('button','',n);b.type='button';b.dataset.h5=k;bar.append(b)});
};
const pins=el('div','h05-pins');log.before(pins);
const drawPins=()=>pins.replaceChildren(...$$(':scope>.h05-fixed',log).map(m=>btn('📌 '+raw(m).replace(/\s+/g,' ').slice(0,60),()=>m.scrollIntoView({block:'center'}),'h05-pin')));
new MutationObserver(drawPins).observe(log,{childList:true});drawPins();
log.addEventListener('click',e=>{
 const b=e.target.closest('button[data-h5=why],button[data-h5=fix],button[data-h5=png]');if(!b)return;const m=b.closest('.h05-msg');
 if(b.dataset.h5==='png'){const t=$('.h05-txt',m);need('html-to-image/html-to-image.js').then(()=>window.htmlToImage.toPng(t,{backgroundColor:'#171513',pixelRatio:2,skipFonts:true,style:{color:'#ece8e2',padding:'12px',margin:'0'}})).then(u=>{const a=el('a');a.href=u;a.download='nox-answer.png';a.click()}).catch(()=>say('Карточка PNG не получилась.'));return}
 if(b.dataset.h5==='fix'){m.classList.toggle('h05-fixed');drawPins();return}
 const box=el('div','h05-list'),meta=$$('.h05-meta',m).map(x=>x.textContent);
 [['Когда',m.dataset.at||'нет данных'],['Время ответа',m.dataset.sec?m.dataset.sec+' с':'нет данных'],['Сведения сервера',meta.join(' · ')||'нет данных'],['Инструменты',$('.h05-tools .h05-pre,.h05-block.h05-tools pre',m)?.textContent||'сервер не присылал'],['Не проверено',m.dataset.unverified||'сервер не присылал'],['Источники',$$('a[href^="http"]',m).map(a=>a.href).join(', ')||'без источника']].forEach(([k,v])=>box.append(el('p','',k+': '+v)));
 sheet('Почему так',box,'half');
});
function toc(){
 const box=el('div','h05-list'),l=$$(':scope>.h05-me',log);
 l.forEach((m,i)=>box.append(btn((i+1)+'. '+raw(m).slice(0,80),()=>{box.closest('dialog')?.close();m.scrollIntoView({block:'center'});m.classList.add('h05-hit')})));
 if(!l.length)box.append(el('p','','Вопросов пока нет.'));sheet('Оглавление',box,'full');
}
function select(){
 const box=el('div','h05-list'),l=$$(':scope>.h05-me,:scope>.h05-ai',log),ck=[];
 l.forEach(m=>{const lab=el('label','h05-ck'),c=el('input');c.type='checkbox';lab.append(c,document.createTextNode((m.classList.contains('h05-me')?'Вы: ':'NOX: ')+raw(m).slice(0,90)));box.append(lab);ck.push([c,m])});
 const text=()=>ck.filter(x=>x[0].checked).map(([,m])=>(m.classList.contains('h05-me')?'**Вы:** ':'**NOX:** ')+raw(m)).join('\n\n');
 box.append(btn('Копировать выбранное',()=>{const t=text();t&&H.copy(t)}),btn('Скачать выбранное (.md)',()=>{const t=text();if(!t)return;const a=el('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/markdown'}));a.download='nox-vybor.md';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}));
 sheet('Выбор сообщений',box,'full');
}
H.extra=[['Оглавление',toc],['Выбрать сообщения',select],['Режим агента — HOLD: сервер не отдаёт план и разрешения',null]];

/* ---------- «брось что угодно» на всей странице; ответ → Писатель; свёртывание крайних колонок ---------- */
let depth=0;const zone=el('div','h05-drop','Отпустите файлы — они встанут в список вложений чата');zone.hidden=true;document.body.append(zone);
const isFiles=e=>e.dataTransfer&&[...e.dataTransfer.types].includes('Files'),busy=()=>!!document.querySelector('#sheet:not([hidden]),#page:not([hidden])');
addEventListener('dragenter',e=>{if(!isFiles(e)||busy())return;depth++;zone.hidden=false});
addEventListener('dragleave',e=>{if(!isFiles(e))return;if(--depth<=0){depth=0;zone.hidden=true}});
addEventListener('dragover',e=>{if(isFiles(e)&&!busy())e.preventDefault()});
addEventListener('drop',e=>{depth=0;zone.hidden=true;if(!isFiles(e)||busy()||col.contains(e.target))return;e.preventDefault();
 const f=[...e.dataTransfer.files];if(!f.length||!H.tools){say('Файлы: ошибка — прочитать не удалось.');return}
 H.tools.addFiles(f);window.go&&go('reso');say('Выбрано: '+f.length+'. Индексация и отправка — HOLD: сервер загрузки не подключён.')});
function toWriter(text){
 const tile=$('#studios .tl[data-t="Писатель"]');if(!tile){H.copy(text);say('Студия не найдена: текст скопирован.');return}
 window.go&&go('studios');tile.click();let n=0;
 const put=()=>{const t=$('#sheet:not([hidden]) textarea, #sheet:not([hidden]) [contenteditable=true], #page:not([hidden]) textarea, #page:not([hidden]) [contenteditable=true]');
  if(!t){if(++n<20)setTimeout(put,300);else{H.copy(text);say('Писатель открыт, поле не найдено: текст скопирован.')}return}
  if('value' in t)t.value+=(t.value?'\n\n':'')+text;else t.append(document.createTextNode((t.textContent?'\n\n':'')+text));
  t.dispatchEvent(new Event('input',{bubbles:true}))};
 setTimeout(put,400);
}
const after2=H.afterAnswer;
H.afterAnswer=(ai,buf,state)=>{after2&&after2(ai,buf,state);const bar=$('.h05-acts',ai);if(bar&&buf){const b=el('button','','В Писатель');b.type='button';b.dataset.h5='writer';bar.append(b)}};
log.addEventListener('click',e=>{const b=e.target.closest('button[data-h5=writer]');if(b)toWriter(raw(b.closest('.h05-msg')))});
/* R2-CHAT-01: крайние колонки сворачиваются, выбор запоминается */
const cols=$$('#reso .reso>.col');
if(cols.length===5)[0,4].forEach(i=>{const c=cols[i],k='nox.h05.col'+i;
 const b=btn('',()=>{const on=!c.classList.contains('h05-folded');set(on);localStorage.setItem(k,on?'1':'')},'h05-fold');
 const set=on=>{c.classList.toggle('h05-folded',on);$('.reso',reso).classList.toggle('h05-f'+i,on);b.textContent=on?(i?'‹':'›'):(i?'›':'‹');b.setAttribute('aria-label',on?'Развернуть колонку':'Свернуть колонку');b.setAttribute('aria-expanded',!on)};
 c.prepend(b);set(!!localStorage.getItem(k))});
})();
