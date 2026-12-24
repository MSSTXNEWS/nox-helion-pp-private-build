/* H05 · ход чата через NOXbus.turn (R1-CHAT-02, R2-CHAT-02, R2-API-06, R2-QA-02, R1-UX2-05). Файл: citadel/x/h05-stream.js.
   Текст пользователя выводится через textContent. Ответ сервера: marked → DOMPurify → innerHTML (без DOMPurify — plain textContent).
   Ответ без сервера не выдумывается. */
(()=>{
'use strict';
const H=window.NOXh05=window.NOXh05||{};
let cur=null;
let lastText='';
H.lats=[];
const logEl=()=>document.getElementById('log');
const bus=()=>window.NOXbus;

/* markdown (R2-CHAT-05, R1-CHAT-02): marked + DOMPurify из vendor/. Библиотеки грузятся сами; пока их нет, текст выводится plain.
   Сырой вывод marked проходит DOMPurify и только потом попадает в innerHTML. */
const VENDOR=H.vendorBase||'vendor/';
function loadVendor(src){
 if(document.querySelector('script[data-h05-src="'+src+'"]'))return;
 const s=document.createElement('script');
 s.src=src;
 s.async=true;
 s.dataset.h05Src=src;
 document.head.appendChild(s);
}
loadVendor(VENDOR+'marked/marked.umd.js');
loadVendor(VENDOR+'dompurify/purify.min.js');
function mdReady(){
 const M=window.marked,P=window.DOMPurify;
 return !!(M&&typeof M.parse==='function'&&P&&typeof P.sanitize==='function');
}
/* ссылки открываются в новой вкладке без передачи referrer; правка только в нашем блоке */
function fixLinks(root){
 root.querySelectorAll('a[href]').forEach(a=>{a.setAttribute('target','_blank');a.setAttribute('rel','noopener noreferrer')});
}
function showText(txt,text){
 if(!txt)return;
 const s=String(text==null?'':text);
 if(!mdReady()){
  txt.classList.remove('h05-md');
  txt.textContent=s;
  return;
 }
 const raw=window.marked.parse(s,{gfm:true,breaks:true,async:false});
 const clean=window.DOMPurify.sanitize(String(raw),{
  FORBID_TAGS:['style','script','iframe','frame','form','input','button','img','object','embed','svg','math','link','meta'],
  FORBID_ATTR:['style','srcdoc']
 });
 txt.classList.add('h05-md');
 txt.innerHTML=clean;
 fixLinks(txt);
}
function newId(){
 try{if(window.crypto&&crypto.randomUUID)return crypto.randomUUID()}catch(e){}
 return 'c'+Date.now().toString(36)+Math.random().toString(36).slice(2,8);
}
function convId(){
 const L=logEl(),m=L&&L.querySelector('[data-conv]');
 return m?m.dataset.conv:newId();
}
function history(){
 return H.getTurns().filter(t=>t.content&&!t.el.dataset.live).map(t=>({role:t.role,content:t.content}));
}
function scrollEnd(){
 const L=logEl();
 if(L&&H.follow!==false)L.scrollTop=L.scrollHeight;
}
function bubble(cls,text){
 const L=logEl();
 if(!L)return null;
 const d=document.createElement('div');
 d.className='h05-msg '+cls;
 const t=document.createElement('div');
 t.className='h05-txt';
 t.textContent=text||'';
 d.appendChild(t);
 L.appendChild(d);
 scrollEnd();
 return d;
}
function note(text,cls){return bubble('h05-note '+(cls||''),text)}
function retryBtn(){
 const b=document.createElement('button');
 b.type='button';
 b.className='h05-retry tap';
 b.textContent='Повторить';
 return b;
}
function breakNote(reason){
 const L=logEl();
 if(!L)return;
 const d=document.createElement('div');
 d.className='h05-msg h05-note h05-break';
 const t=document.createElement('div');
 t.className='h05-txt';
 t.textContent='Ответ прерван'+(reason?' — '+reason:'');
 d.append(t,retryBtn());
 L.appendChild(d);
 scrollEnd();
}
function holdNote(reason){
 note('Нет ответа: '+reason,'h05-hold');
}
function pct(a,p){
 if(!a.length)return null;
 const s=a.slice().sort((x,y)=>x-y);
 return s[Math.min(s.length-1,Math.ceil(p*s.length)-1)];
}
function showLat(){
 const el=document.querySelector('#reso .h05-lat');
 if(!el)return;
 const f=H.lats.filter(x=>x.kind==='first').map(x=>x.ms);
 if(!f.length){el.textContent='Первое слово: нет данных';return}
 el.textContent='Первое слово: последнее '+(f[f.length-1]/1000).toFixed(1)+' с · p50 '+(pct(f,0.5)/1000).toFixed(1)+' с · p95 '+(pct(f,0.95)/1000).toFixed(1)+' с · замеров '+f.length;
}
H.lat=(kind,ms)=>{
 H.lats.push({kind,ms:Math.round(ms),t:Date.now()});
 if(H.lats.length>500)H.lats.shift();
 showLat();
};
H.showLat=showLat;
H.note=note;
/* новый диалог: история хода этой страницы сбрасывается */
H.reset=()=>{lastText=''};
/* реплики этой страницы без служебных плашек: для поиска, экспорта и копирования */
H.getTurns=()=>[...document.querySelectorAll('#log .h05-msg.h05-me, #log .h05-msg.h05-ai')].map(d=>({
 role:d.classList.contains('h05-me')?'user':'assistant',
 content:d.dataset.raw!=null?d.dataset.raw:(d.querySelector('.h05-txt')||{}).textContent||'',
 el:d
}));
H.getConv=()=>convId();
H.busyTurn=()=>!!cur;
H.md=showText;

/* отправка хода. Возвращает true, если ввод принят (поле можно очистить) */
H.send=function(text,opt){
 opt=opt||{};
 const B=bus();
 const v=String(text==null?'':text).trim();
 if(!v)return false;
 if(cur){note('Ответ ещё идёт. Дождитесь конца или нажмите STOP.');return false}
 lastText=v;
 const conv=convId();
 if(!opt.again){
  const me=bubble('h05-me',v);
  if(me){me.dataset.raw=v;me.dataset.conv=conv;if(H.afterUser)H.afterUser(me,v)}
 }
 if(!B||typeof B.turn!=='function'){
  H.set('HOLD','NOXbus','адаптер связи не подключён');
  holdNote('адаптер связи NOXbus не подключён к этой странице, NOX не вызывался.');
  return true;
 }
 const past=history();
 if(past.length&&past[past.length-1].role==='user'&&past[past.length-1].content===v)past.pop();
 const src='NOXbus.turn';
 const t0=performance.now();
 const ai=bubble('h05-ai','');
 if(ai){ai.dataset.live='1';if(opt.vars)ai.dataset.vars=JSON.stringify(opt.vars)}
 const txt=ai?ai.querySelector('.h05-txt'):null;
 let buf='',first=0,timer=0,done=false,stopped=false,blocks={};
 const T={};
 const flush=()=>{
  timer=0;
  if(stopped||!txt)return;
  showText(txt,buf);
  scrollEnd();
 };
 /* не чаще 10 раз в секунду */
 const sched=()=>{if(!timer)timer=setTimeout(flush,100)};
 const block=kind=>{
  if(!ai)return null;
  if(!blocks[kind]){
   const dt=document.createElement('details');
   dt.className='h05-block h05-'+kind;
   const sm=document.createElement('summary');
   sm.textContent=kind==='reasoning'?'Ход мысли':'Инструменты';
   const pre=document.createElement('pre');
   pre.className='h05-pre';
   dt.append(sm,pre);
   ai.insertBefore(dt,txt);
   blocks[kind]=pre;
  }
  return blocks[kind];
 };
 const statusLine=s=>{
  if(!ai)return;
  let el=ai.querySelector('.h05-status');
  if(!el){el=document.createElement('div');el.className='h05-status';ai.appendChild(el)}
  el.textContent=s;
 };
 const settle=(state,reason)=>{
  done=true;
  clearTimeout(timer);timer=0;
  showText(txt,buf);
  if(ai){ai.dataset.raw=buf;delete ai.dataset.live;ai.querySelector('.h05-status')?.remove()}
  if(cur===T)cur=null;
  H.lat('total',performance.now()-t0);
  H.set(state,src,reason||'');
  if(ai&&H.afterAnswer)H.afterAnswer(ai,buf,state);
 };
 const finish=f=>{
  if(stopped||done)return;
  const reason=String(f.reason||'');
  /* offline, error, hold, stopped разбирает h.done: там есть настоящая причина */
  if(reason&&reason!=='done')return;
  clearTimeout(timer);timer=0;
  showText(txt,buf);
  if(ai&&f.unverified)ai.dataset.unverified=[].concat(f.unverified).join('; ');
  const r=f.receipt||null;
  if(r&&ai){
   const eng=r.engine?String(r.engine):'';
   const ok=r.core&&typeof r.core.ok==='boolean'?r.core.ok:null;
   if(eng||ok!==null){
    const m=document.createElement('div');
    m.className='h05-meta';
    m.textContent=(eng?'Движок: '+eng:'')+(ok!==null?(eng?' · ':'')+'core.ok: '+(ok?'да':'нет'):'');
    ai.appendChild(m);
   }
  }
  if(ai){
   const mem=document.createElement('div');
   mem.className='h05-meta';
   mem.textContent=location.pathname.includes('citadel-test')?'тестовая копия':r&&r.status==='WRITE_RETURNED_UNVERIFIED'?'память: записано, чтением не подтверждено':'ответ получен; запись в память не подтверждена';
   ai.appendChild(mem);
  }
  ai?.querySelector('.h05-status')?.remove();
  settle('IDLE','');
 };
 const onFrame=f=>{
  if(stopped||!f||typeof f!=='object')return;
  H.touch&&H.touch();
  if(f.type==='text'){
   if(!first){first=performance.now()-t0;H.lat('first',first)}
   buf+=String(f.delta==null?'':f.delta);
   H.set('STREAMING',src);
   sched();
  }else if(f.type==='reasoning'){
   const pre=block('reasoning');
   if(pre)pre.textContent+=String(f.delta==null?'':f.delta);
  }else if(f.type==='tool'){
   H.set('TOOL_RUNNING',src);
   const pre=block('tools');
   if(pre)pre.textContent+=String(f.name||'инструмент')+(f.status?' · '+String(f.status):'')+'\n';
  }else if(f.type==='phase'||f.type==='refine'||/^card_/.test(f.type||'')){
   if(ai&&H.frame)H.frame(ai,f,{get:()=>buf,set:t=>{buf=t;sched()}});
  }else if(f.type==='status'){
   statusLine(String(f.text||''));
  }else if(f.type==='done'){
   finish(f);
  }
 };
 /* визуальная остановка: дорисовка прекращается сразу, запрос уходит через NOXbus.stop */
 T.halt=all=>{
  if(done||stopped)return false;
  stopped=true;
  clearTimeout(timer);timer=0;
  showText(txt,buf);
  if(ai){
   ai.dataset.raw=buf;delete ai.dataset.live;
   ai.querySelector('.h05-status')?.remove();
   if(H.phaseEnd)H.phaseEnd(ai);
   if(!buf&&txt)txt.textContent='Остановлено до первого слова.';
  }
  H.set('STOPPED',src,'Ответ прерван');
  breakNote('остановлено');
  if(ai&&H.afterAnswer)H.afterAnswer(ai,buf,'STOPPED');
  try{
   if(B&&typeof B.stop==='function'&&T.requestId)B.stop(T.requestId,all?'all':'*');
   else if(typeof T.stopFn==='function')T.stopFn();
  }catch(e){}
  return true;
 };
 cur=T;
 let h=null;
 try{
  h=B.turn({
   conversationId:convId(),
   messages:past.concat({role:'user',content:v}).slice(-40),
   incognito:!!H.incognito,
   mode:['fast','auto','thoughtful','thoughtful'][+(document.querySelector('#dp')?.value??1)]||'auto',
   context:Object.assign({page:(location.hash.slice(1)||'reso')},H.context||{}),
   continue_of:opt.continueOf
  },onFrame);
 }catch(e){
  cur=null;done=true;
  H.set('ERROR',src,'не удалось отправить запрос');
  breakNote('не удалось отправить запрос');
  return true;
 }
 T.requestId=h&&h.requestId;
 T.stopFn=h&&h.stop;
 H.set('WAITING',src,'');
 Promise.resolve(h&&h.done).then(env=>{
  if(!env||done||stopped)return;
  const s=env.state;
  if(s==='ok'){
   settle('IDLE','');
  }else if(s==='hold'){
   settle('HOLD',env.reason||'сервер ещё не подтвердил эту функцию');
   holdNote(env.reason||'сервер ещё не подтвердил эту функцию');
  }else if(s==='auth'){
   settle('AUTH_REQUIRED',env.reason||'устройство не доверено');
   holdNote(env.reason||'устройство не доверено');
  }else if(env.reason==='остановлено'){
   settle('STOPPED','остановлено');
   breakNote('остановлено');
  }else if(s==='offline'){
   settle('OFFLINE',env.reason||'нет связи');
   breakNote(env.reason||'нет связи');
  }else{
   settle('ERROR',env.reason||'ошибка');
   breakNote(env.reason||'ошибка');
  }
 }).catch(()=>{
  if(!done&&!stopped){settle('ERROR','ошибка');breakNote('ошибка')}
 });
 return true;
};

/* STOP: останавливает текущий ход; без хода — отправляет NOXbus.stop('*') или сообщает, что нечего останавливать */
H.stop=function(all){ /* all: кнопка STOP в шапке останавливает всё */
 if(cur&&typeof cur.halt==='function'){
  const r=cur.halt(all);
  cur=null;
  return r;
 }
 const B=bus();
 if(B&&typeof B.stop==='function'){
  try{B.stop('*',all?'all':'*')}catch(e){}
  return false;
 }
 note('Нечего останавливать: сервер NOX не подключён.','h05-hold');
 return false;
};
})();
