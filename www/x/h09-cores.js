/* H09 · Ядра: центр HELION и семь страниц ядер по одному шаблону (R2-DS-13, R3-141, R3-146).
   Ядро на паузе (8-е в списке) страницы не имеет и в меню не показывается.
   Одно крупное ядро, 4 боковых пункта, настройки и история, прямой чат внизу.
   Чат — только через NOXbus.turn. Пункты без подтверждённого источника — «Нет данных», не выдуманные значения.
   Названия ядер английские. Текст пишется через textContent. */
(()=>{
'use strict';
const CORES=[
 {id:'CONSCIOUSNESS',pic:'helion',ru:'Ядро сознания — состояние и границы; сознание не заявляется'},
 {id:'ATLAS',pic:'e_worlds',ru:'Карта знаний'},
 {id:'VOICE',pic:'e_voice',ru:'Голос'},
 {id:'REFLECTION',pic:'e_mind',ru:'Рефлексия'},
 {id:'CORE',pic:'chronos',ru:'Основное ядро'},
 {id:'NEXUS',pic:'synapse',ru:'Связи между ядрами'},
 {id:'FORGE',pic:'forge',ru:'Создание'}];
const SIDE=[['overview','Обзор'],['history','История'],['memory','Память'],['settings','Настройки']];
const HOLD_CARDS=['Карточка 1','Карточка 2','Карточка 3','Карточка 4'];
const el=(t,a={},...kids)=>{const n=document.createElement(t);for(const[k,v]of Object.entries(a)){if(k==='text')n.textContent=v;else if(k==='class')n.className=v;else if(typeof v==='function')n[k]=v;else n.setAttribute(k,v)}for(const k of kids)if(k!=null)n.append(k);return n};
const hold=(reason)=>({state:'hold',data:null,reason,source:null,ts:Date.now()});

/* общий шаблон страницы ядра, рисуется в переданный контейнер */
function render(host,id){
 const c=CORES.find(x=>x.id===id);
 if(!c){host.replaceChildren(el('p',{class:'ifn',text:'Нет данных: такого ядра нет'}));return}
 const row=el('div',{class:'h9-core-top'},
  el('button',{type:'button',text:'‹ Назад',onclick:()=>window.NOXpage?.('Все разделы')}),
  el('button',{type:'button',text:'Все ядра',onclick:()=>renderHub(host)}),
  el('button',{type:'button',text:'STOP',class:'h9-stop',onclick:()=>{window.NOXx?.voice?.stop?.();stopTurn()}}));
 const big=el('section',{class:'h9-core-big',id:'core-'+id},el('h2',{text:c.id}),el('p',{class:'ifn',text:c.ru}),el('p',{class:'ifn',text:'Состояние ядра: Нет данных (сервер не подтвердил статус ядра).'}));
 const side=el('nav',{class:'h9-core-side','aria-label':'Разделы ядра'},...SIDE.map(([k,t])=>el('button',{type:'button','data-s':k,text:t})));
 const body=el('div',{class:'h9-core-body'});
 const cards=el('div',{class:'h9-core-cards'},...HOLD_CARDS.map(t=>el('article',{class:'h9-card'},el('h4',{text:t}),el('p',{class:'ifn',text:'HOLD: действие не подключено, арт не утверждён.'}))));
 const chatLog=el('div',{class:'h9-core-log','aria-live':'polite'});
 const input=el('textarea',{rows:'2','aria-label':'Сообщение ядру '+c.id,placeholder:'Напишите ядру '+c.id});
 const send=el('button',{type:'button',text:'Отправить'});
 const stopB=el('button',{type:'button',text:'STOP',class:'h9-stop'});
 const chat=el('form',{class:'h9-core-chat'},chatLog,input,el('div',{class:'h9-row'},send,stopB));
 host.replaceChildren(row,big,side,body,cards,chat);
 const show=async key=>{
  body.replaceChildren(el('p',{class:'ifn',text:'Загружаю…'}));
  if(key==='overview')return body.replaceChildren(el('p',{class:'ifn',text:'Обзор ядра: данные статуса с сервера не получены — Нет данных.'}));
  if(key==='history'){
   if(!window.NOXbus)return body.replaceChildren(el('p',{class:'ifn',text:'Шина не подключена: история недоступна.'}));
   const r=await NOXbus.call('chat.history',{conversation_id:'core-'+id});
   if(r.state!=='ok'||!Array.isArray(r.data?.items||r.data)){return body.replaceChildren(el('p',{class:'ifn',text:'Нет данных: '+(r.reason||'история пуста')}))}
   const items=r.data.items||r.data;
   return body.replaceChildren(...items.slice(0,50).map(x=>el('p',{text:String(x.text||x.content||'')})))}
  if(key==='memory'){
   if(!window.NOXbus)return body.replaceChildren(el('p',{class:'ifn',text:'Шина не подключена: память недоступна.'}));
   const r=await NOXbus.call('memory.facts',{});
   if(r.state!=='ok')return body.replaceChildren(el('p',{class:'ifn',text:'Нет данных: '+(r.reason||'память не ответила')}));
   const f=Array.isArray(r.data?.facts)?r.data.facts:Array.isArray(r.data)?r.data:[];
   return body.replaceChildren(...(f.length?f.slice(0,30).map(x=>el('p',{text:String(x.text||x.fact||JSON.stringify(x))})):[el('p',{class:'ifn',text:'Фактов пока нет.'})]))}
  if(key==='settings'){
   const b=el('button',{type:'button',text:'Открыть настройки'});b.onclick=()=>window.NOXpage?.('Настройки');
   return body.replaceChildren(el('p',{class:'ifn',text:'Настройки ядра общие — в разделе «Настройки».'}),b)}
 };
 side.onclick=e=>{const b=e.target.closest('[data-s]');if(!b)return;side.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));show(b.dataset.s)};
 show('overview');

 /* прямой чат: один NOXbus.turn на сообщение */
 let handle=null;
 const stopTurn=()=>{if(handle){try{handle.stop()}catch(e){}handle=null}};
 stopB.onclick=()=>{window.NOXbus?.stop?.('*','core:'+id);stopTurn()};
 chat.onsubmit=async e=>{e.preventDefault();const text=input.value.trim();if(!text)return;
  if(!window.NOXbus){chatLog.append(el('p',{class:'ifn',text:'HOLD: шина не подключена, отправка недоступна.'}));return}
  const probe=NOXbus.can?NOXbus.can('chat.turn'):{state:'ok'};
  if(probe.state&&probe.state!=='ok'){chatLog.append(el('p',{class:'ifn',text:'HOLD: '+(probe.reason||'чат ядра недоступен')}));return}
  input.value='';
  chatLog.append(el('p',{class:'h9-you',text:'Вы: '+text}));
  const out=el('p',{class:'h9-ai',text:c.id+': '});chatLog.append(out);
  send.disabled=true;
  handle=NOXbus.turn({conversationId:'core-'+id,messages:[{role:'user',content:text}],mode:'chat',depth:1,context:{page:'core:'+id}},f=>{
   if(f.type==='text'&&f.delta)out.append(document.createTextNode(String(f.delta)));
   if(f.type==='status'&&f.text)out.dataset.status=String(f.text)});
  const env=await handle.done;send.disabled=false;handle=null;
  if(env.state!=='ok'&&env.state!=='hold'){out.append(document.createTextNode(' [Нет ответа: '+(env.reason||env.state)+']'))}
  if(env.state==='hold')out.append(document.createTextNode(' [HOLD: '+(env.reason||'')+']'));
  chatLog.scrollTop=chatLog.scrollHeight};
}

/* центр HELION: обзор со ссылками на семь ядер; на главную ядра не навязываются */
function renderHub(host){
 host.replaceChildren(
  el('h2',{text:'Центр HELION'}),
  el('p',{class:'ifn',text:'Семь ядер. Ядро на паузе не показывается.'}),
  el('div',{class:'h9-core-grid'},...CORES.map(c=>el('button',{type:'button',text:c.id,onclick:()=>render(host,c.id)}))));
}

window.NOXx=window.NOXx||{};
window.NOXx.cores={list:CORES.map(c=>c.id),render,renderHub,stopAll:()=>{window.NOXx?.voice?.stop?.()}};
})();
