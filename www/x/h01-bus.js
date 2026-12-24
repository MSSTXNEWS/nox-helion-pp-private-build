/* x/h01-bus.js — расширение window.NOXbus (владелец H01, лист 5.2а части A).
   НЕ присваивает window.NOXbus заново: base сохраняется, объект дополняется через Object.assign.
   Расширение части A: turn(), call(), can(), route(), upload(), enqueue/queue/flush, on(), link(). */
(()=>{
'use strict';
if(!window.NOXbus)return;
const base={chat:NOXbus.chat,stop:NOXbus.stop};
const ev=new EventTarget();
const emit=(t,d)=>ev.dispatchEvent(new CustomEvent(t,{detail:d}));
const HOLD_DEFAULT='Сервер ещё не подтвердил эту функцию';
const READ_MS=6000,WRITE_MS=30000;
const ENV=(state,data,reason,source)=>({state,data:data??null,reason:reason??null,source:source??null,ts:Date.now()});
const rid=()=>'r-'+[...crypto.getRandomValues(new Uint8Array(8))].map(b=>b.toString(16).padStart(2,'0')).join('');
const BASE_TOPICS=new Set(['status','stage','token','done','stop','frame']);
const routes=new Map(),forbidden=new Set(),healthRoutes={};
let lastStatus=null,wasLive=false,busyNow=false;

/* ---- таблица маршрутов (раздел 5.3). «Есть» — без hold. «ТЗ» — с hold до подтверждения частью B. ---- */
const DEF=[
 ['chat.snapshot','GET','/api/chat/snapshot','json',null],
 ['chat.history','GET','/api/nox/history','json',null],
 ['reminders.list','GET','/api/nox/reminders','json',null],
 ['reminders.done','POST','/api/nox/reminders/done','json',null],
 ['changes.get','GET','/api/nox/changes','json',null],
 ['memory.facts','GET','/api/nox/memory/facts','json',null],
 ['activity.get','GET','/api/nox/activity','json',null],
 ['system.processes','GET','/api/nox/system/processes','json',null],
 ['training.status','GET','/api/nox/training/status','json',null],
 ['health.routes','GET','/v7/health/routes','json'],
 ['system.status','GET','/api/system/status'],['system.mode','POST','/api/system/mode'],['menu.state','GET','/api/menu/state'],
 ['chat.branch','POST','/api/chat/branch'],['chat.compare','POST','/api/chat/compare'],['chat.retry','POST','/api/chat/retry'],
 ['chat.upload','POST','/v7/chat/upload','upload'],['chat.search',null],
 ['memory.forget',null],['memory.edit',null],['memory.export',null],
 ['notes.list','GET','/api/notes'],['notes.save','POST','/v7/notes'],['presets.list','GET','/v7/presets'],['search.web','GET','/v7/search'],
 ['voice.status','GET','/v7/voice/status'],['voice.tts','POST','/v7/tts'],['voice.normalize','POST','/v7/voice/normalize'],['voice.stt',null],
 ['subtitles.make','POST','/v7/subtitles'],['video.upload','POST','/v7/video/upload','upload'],['video.render','POST','/v7/video/render'],
 ['music.generate',null],['music.stems','POST','/v7/music/stems'],['music.podcast','POST','/v7/music/podcast'],
 ['graphics.generate',null],['graphics.flow','POST','/v7/graphics/flow'],['graphics.upscale','POST','/v7/graphics/upscale'],
 ['graphics.segment','POST','/v7/graphics/segment'],['graphics.layers','POST','/v7/graphics/layers/submit'],
 ['code.run','POST','/v7/code/exec'],['legal.search',null],
 ['media.catalog','GET','/v7/media/catalog'],['media.file',null],['feed.news','GET','/v7/feed'],
 ['board.move','POST','/v7/act/move'],
 ['advisors.status','GET','/v7/advisors/status'],['council.run',null],['role.task',null],
 ['pc.metrics','GET','/api/pc-metrics'],['pc.action',null],
 ['push.subscribe','POST','/v7/push/subscribe'],['offline.sync','POST','/v7/offline/sync'],
 ['approval.list',null],['approval.decide',null],['journal.list',null],['action.undo',null],
 ['projects.list',null],['downloads.list',null],['install.status',null],['self.get',null],
 ['notify.list','GET','/v7/state/notify'],
 ['events.list',null],['moderation.status',null],['mini.bridge',null]
];
for(const[cap,method,url,kind,hold]of DEF){
  const h=hold===null?null:(url?HOLD_DEFAULT:'адрес не задан: ждёт подтверждения сервера');
  routes.set(cap,{method:method||null,url:url||null,kind:kind||'json',hold:h,map:null});
}
routes.get('health.routes').map=j=>{const out={};for(const[k,v]of Object.entries(j?.routes||{}))out[k]={state:v?.state==='works'?'ok':(v?.state||'no-data'),reason:v?.reason||null,ts:v?.ts||null};return out};

/* ---- связь ---- */
NOXbus.events.addEventListener('status',e=>{lastStatus=e.detail;if(e.detail?.state==='live')wasLive=true;emit('link',{link:link()})});
function link(){
  if(!lastStatus)return'offline';
  if(lastStatus.server===null&&lastStatus.reason==='HTTP 404')return'mock';
  if(lastStatus.state==='live')return'live';
  if(lastStatus.state==='auth')return'auth';
  if(lastStatus.state==='hold'&&lastStatus.server)return'hold';
  if(lastStatus.state==='offline')return wasLive?'lost':'offline';
  return'bad';
}

/* ---- ответы HTTP -> конверт ---- */
function fromHttp(code,j,cap,url){
  if(code===401)return ENV('auth',null,'нужен вход',url);
  if(code===403){forbidden.add(cap);emit('forbidden',{cap});return ENV('hold',null,'закрыто для этой учётной записи',url)}
  if(code===404)return ENV('no-data',null,'адрес не найден на сервере',url);
  if(code>=200&&code<300){
    if(j&&(j.status==='HOLD'||j.hold===true))return ENV('hold',null,j.hold_reason||j.reason||j.error||'сервер ответил HOLD',url);
    if(j==null||(typeof j==='object'&&!Array.isArray(j)&&Object.keys(j).length===0))return ENV('no-data',null,'пустой ответ',url);
    return ENV('ok',j,null,url);
  }
  return ENV('error',null,'HTTP '+code,url);
}

/* ---- возможности ---- */
function can(cap){
  if(cap==='status.get')return{state:link()==='live'?'ok':'no-data',reason:null};
  /* чат и STOP доступны, как только сервер опознан: HOLD ядра не должен отключать STOP */
  if(cap==='chat.turn'||cap==='chat.stop'){const up=link()==='live'||link()==='hold';return{state:up?'ok':'no-data',reason:up?null:'сервер NOX не подключён'}}
  const rt=routes.get(cap);
  if(!rt)return{state:'hold',reason:'функция не объявлена'};
  if(forbidden.has(cap))return{state:'hold',reason:'закрыто для этой учётной записи'};
  if(rt.hold)return{state:'hold',reason:rt.hold};
  const h=healthRoutes[cap];if(h)return{state:h.state,reason:h.reason};
  return{state:'ok',reason:null};
}

/* ---- вызов возможности ---- */
async function call(cap,data,opts={}){
  if(cap==='status.get'){const s=await NOXbus.status();const st=s.state==='live'?'ok':s.state==='hold'?'hold':s.state==='auth'?'auth':'offline';return ENV(st,s,s.reason)}
  if(cap==='chat.stop')return stopEnv();
  if(cap==='chat.turn'){return turn(data||{}).done}
  const rt=routes.get(cap);
  if(!rt)return ENV('hold',null,'функция не объявлена');
  if(forbidden.has(cap))return ENV('hold',null,'закрыто для этой учётной записи');
  if(rt.hold)return ENV('hold',null,rt.hold,rt.url);
  if(!rt.url)return ENV('hold',null,'адрес не задан',null);
  if(rt.kind==='upload')return ENV('hold',null,'для файлов используйте NOXbus.upload',rt.url);
  const write=rt.method!=='GET';
  let url=rt.url;
  if(lastStatus?.server==='k1'){
    if(cap==='training.status')url='/api/training/status'; /* вход владельца отдаёт этот адрес из nox_api_bridge */
    if(cap==='system.processes')return ENV('hold',null,'списка процессов у этого сервера нет; службы — в «Статус служб»',url);
  }
  if(!write&&data&&typeof data==='object'){const p=new URLSearchParams();for(const[k,v]of Object.entries(data))if(v!=null)p.set(k,String(v));const s=p.toString();if(s)url+='?'+s}
  const ctl=new AbortController();const timer=setTimeout(()=>ctl.abort(),opts.timeout||(write?WRITE_MS:READ_MS));
  if(opts.signal)opts.signal.addEventListener('abort',()=>ctl.abort());
  const o={method:rt.method||'GET',credentials:'same-origin',cache:'no-store',signal:ctl.signal,headers:{}};
  if(write&&data!=null){o.headers['Content-Type']='application/json';o.body=JSON.stringify(data)}
  if(data&&data.idempotency_key)o.headers['Idempotency-Key']=String(data.idempotency_key);
  let env;
  try{const r=await fetch(url,o);let j=null;try{j=await r.json()}catch(e){}env=fromHttp(r.status,j,cap,url)}
  catch(e){env=ENV('offline',null,'нет связи или таймаут',url)}
  finally{clearTimeout(timer)}
  if(env.state==='ok'&&rt.map){const m=rt.map(env.data);env.data=m;if(m==null)env.state='no-data'}
  return env;
}

/* ---- ход чата ---- */
function setBusy(v){busyNow=v;window.NOXx=window.NOXx||{};window.NOXx.chatBusy=v;window.dispatchEvent(new CustomEvent('nox:chat-busy',{detail:{busy:v}}))}
const chatWrapped=(messages,onToken,opts)=>{setBusy(true);return base.chat(messages,onToken,opts).finally(()=>setBusy(false))};
function turn(p={},onFrame){
  const requestId=rid();
  const frame=f=>{try{onFrame&&onFrame(f)}catch(e){}};
  if(p.incognito){
    const env=ENV('hold',null,'Инкогнито ещё не подтверждено сервером');
    frame({type:'done',reason:'hold',receipt:null});
    return{requestId,done:Promise.resolve(env),stop:stopEnv};
  }
  if(Array.isArray(p.attachments)&&p.attachments.length){
    const env=ENV('hold',null,'вложения в чат ещё не подключены (ждут подтверждения сервера)');
    frame({type:'done',reason:'hold',receipt:null});
    return{requestId,done:Promise.resolve(env),stop:stopEnv};
  }
  const onStage=e=>frame({type:'status',text:e.detail.text});
  /* кадры части A (phase, tool, reasoning, card_*, refine) приходят из noxbus.js событием 'frame' */
  const onPartA=e=>frame(e.detail);
  const done=(async()=>{
    setBusy(true);NOXbus.events.addEventListener('stage',onStage);NOXbus.events.addEventListener('frame',onPartA);
    let r;
    try{r=await base.chat(p.messages||[],(t)=>frame({type:'text',delta:t}),{mode:p.mode,depth:p.depth,context:p.context})}
    finally{NOXbus.events.removeEventListener('stage',onStage);NOXbus.events.removeEventListener('frame',onPartA);setBusy(false)}
    let env;
    if(r.status==='done')env=ENV('ok',{text:r.text,receipt:r.receipt||null});
    else if(r.status==='stopped')env=ENV('error',{text:r.text},'остановлено');
    else if(r.status==='offline')env=ENV('offline',null,r.reason||'нет связи');
    else env=ENV(r.text?'error':'no-data',r.text?{text:r.text}:null,r.reason||'ответ не завершён');
    frame({type:'done',reason:r.status,receipt:r.receipt||null});
    emit('turn',{requestId,state:env.state});
    return env;
  })();
  return{requestId,done,stop:stopEnv};
}

/* ---- STOP: конверт, с полями части B accepted, confirmed, text ---- */
async function stopEnv(id,scope){
  const r=await base.stop(id,scope);
  const env=ENV(r.accepted?'ok':'error',{accepted:r.accepted,confirmed:r.confirmed,text:r.text},r.accepted?null:r.text);
  return Object.assign(env,{accepted:r.accepted,confirmed:r.confirmed,text:r.text});
}

/* ---- загрузка: фото до 2 МБ, EXIF снимается перерисовкой на canvas ---- */
async function shrink(file){
  if(!/^image\//.test(file.type)||file.size<=2*1024*1024)return file;
  const bmp=await createImageBitmap(file);let w=bmp.width,h=bmp.height;
  for(let i=0;i<8;i++){
    const c=document.createElement('canvas');c.width=w;c.height=h;c.getContext('2d').drawImage(bmp,0,0,w,h);
    const b=await new Promise(res=>c.toBlob(res,'image/jpeg',0.85));
    if(b&&b.size<=2*1024*1024){bmp.close?.();return b}
    w=Math.round(w*0.75);h=Math.round(h*0.75);
  }
  bmp.close?.();return null;
}
function upload(cap,file,meta={},onProgress){
  const rt=routes.get(cap);
  if(!rt)return Promise.resolve(ENV('hold',null,'функция не объявлена'));
  if(rt.hold)return Promise.resolve(ENV('hold',null,rt.hold,rt.url));
  if(!rt.url)return Promise.resolve(ENV('hold',null,'адрес не задан'));
  return(async()=>{
    const blob=await shrink(file);
    if(!blob)return ENV('error',null,'фото не удалось уменьшить до 2 МБ');
    return new Promise(res=>{
      const x=new XMLHttpRequest();x.open(rt.method||'POST',rt.url);x.timeout=WRITE_MS;x.withCredentials=true;
      x.upload.onprogress=e=>{if(e.lengthComputable&&onProgress)onProgress(e.loaded/e.total)};
      const fd=new FormData();fd.append('file',blob,file.name||'file');for(const[k,v]of Object.entries(meta))fd.append(k,String(v));
      x.onload=()=>{let j=null;try{j=JSON.parse(x.responseText)}catch(e){}res(fromHttp(x.status,j,cap,rt.url))};
      x.onerror=x.ontimeout=()=>res(ENV('offline',null,'нет связи или таймаут',rt.url));
      x.send(fd);
    });
  })();
}

/* ---- офлайн-очередь (IndexedDB через idb-keyval, владелец vendor/idb-keyval) ---- */
const KEY='nox-queue-v1';let kvp=null,flushing=false;
const NO_QUEUE=/send|delete|remove|forget|decide|undo|stop|mode|pc\.action|install|done/i;
function kv(){
  if(window.idbKeyval)return Promise.resolve(window.idbKeyval);
  if(!kvp)kvp=new Promise((res,rej)=>{const s=document.createElement('script');s.src='vendor/idb-keyval/idb-keyval.js';
    s.onload=()=>window.idbKeyval?res(window.idbKeyval):rej(new Error('idb-keyval не найден'));s.onerror=()=>rej(new Error('idb-keyval не загрузился'));document.head.append(s)});
  return kvp;
}
async function queue(){try{return(await(await kv()).get(KEY))||[]}catch(e){return[]}}
async function enqueue(cap,data={}){
  if(NO_QUEUE.test(cap)&&data.confirmed!==true)return{id:null,state:'hold',reason:'действие требует подтверждения и в очередь не ставится'};
  const id=rid();const item={id,cap,data:{...data,idempotency_key:id},ts:Date.now()};
  const list=await queue();list.push(item);await(await kv()).set(KEY,list);
  emit('queue',{count:list.length});return{id};
}
async function flush(){
  if(flushing)return{sent:0,left:(await queue()).length,busy:true};
  flushing=true;let sent=0;
  try{
    const store=await kv();
    for(const item of await queue()){
      const env=await call(item.cap,item.data);
      if(env.state==='offline')break;
      if(env.state==='ok'){const left=(await queue()).filter(x=>x.id!==item.id);await store.set(KEY,left);sent++}
    }
  }finally{flushing=false}
  const left=(await queue()).length;emit('queue',{count:left});return{sent,left};
}
window.addEventListener('online',()=>{flush()});

/* ---- подписки ---- */
function on(topic,fn){
  const target=BASE_TOPICS.has(topic)?NOXbus.events:ev;
  const h=e=>fn(e.detail);target.addEventListener(topic,h);
  return()=>target.removeEventListener(topic,h);
}

/* ---- маршруты, которые объявляет часть B ---- */
function route(cap,o={}){
  routes.set(cap,{method:(o.method||'GET').toUpperCase(),url:o.url||null,kind:o.kind||'json',hold:o.hold||null,map:o.map||null});
  return true;
}

/* ---- опрос здоровья маршрутов: раз в 30 с при видимой вкладке, только когда маршрут не на hold ---- */
async function pollHealth(){
  const rt=routes.get('health.routes');
  if(!rt||rt.hold||document.hidden)return;
  const env=await call('health.routes',null,{timeout:READ_MS});
  if(env.state==='ok'&&env.data){for(const k of Object.keys(healthRoutes))delete healthRoutes[k];Object.assign(healthRoutes,env.data)}
}
setInterval(pollHealth,30000);

/* ---- сборка window.NOXbus (дополнение через Object.assign) ---- */
Object.assign(NOXbus,{
  chat:chatWrapped,
  stop:stopEnv,
  link,on,can,call,turn,upload,enqueue,queue,flush,route
});
})();
