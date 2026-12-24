/* noxbus.js: единственное место страницы, где есть сетевые вызовы к NOX. Только тот же адрес (same-origin).
   Ключей, токенов и паролей здесь нет и быть не должно: cookie и вход браузер подставляет сам. */
(()=>{
'use strict';
const events=new EventTarget();
const emit=(type,detail)=>events.dispatchEvent(new CustomEvent(type,{detail}));
const rnd=p=>p+[...crypto.getRandomValues(new Uint8Array(12))].map(b=>b.toString(16).padStart(2,'0')).join('');
const num=v=>typeof v==='number'&&isFinite(v)?v:null;
const test=location.pathname.includes('citadel-test'); /* тестовая копия не пишет в память владельца */
const newConv=()=>rnd(test?'qa-citadel-':'c-');
let server=null,conv=newConv(),sent=false,busy=null;
/* расширение части A (лист 5.2а, пункт 3): кадры, которых нет в части B; передаются событием 'frame' */
const PART_A_FRAMES=new Set(['phase','tool','reasoning','card_start','card_delta','card_done','refine']);

/* три вида сервера: k1 (/api/turn), bridge (nox_webapi.py, /api/chat), s1 (s1web/web_server.py: /api/chat, /api/health, /api/pc-metrics) */
async function api(path,body,ms){
  const o={credentials:'same-origin',cache:'no-store',signal:AbortSignal.timeout(ms||10000)};
  if(body){o.method='POST';o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(body)}
  try{const r=await fetch(path,o);let j=null;try{j=await r.json()}catch(e){}return{code:r.status,j}}
  catch(e){return{code:0,j:null}}
}

/* один запрос за раз; кратковременный сбой (тяжёлая страница, перезапуск веб-сервера) не переводит в OFFLINE:
   до 3 неудач подряд возвращается прошлый удачный ответ */
let inflight=null,lastOk=null,miss=0;
function status(){return inflight||(inflight=probe().finally(()=>{inflight=null}))}
async function probe(){
  const out={state:'offline',server:null,reason:'нет связи с сервером',raw:{},services:[],load:null,
    metrics:{gpu:null,cpu:null,ram:null,vramUsed:null,vramTotal:null}};
  let r=await api('/api/nox/status',null,20000),j=r.j,s1=false;
  if(r.code===503||r.code===404){ /* s1web/web_server.py не знает /api/nox/status: узнаём его по /api/health */
    const h=await api('/api/health');
    if(h.code===200&&h.j&&h.j.ok===true&&String(h.j.service||'').startsWith('nox-web')){s1=true;server='s1'}
  }
  const metrics=async()=>(await api('/api/pc-metrics')).j||{};
  let m=null;
  if(s1){out.state='hold';out.reason='веб-сервер отвечает; готовность модели этот сервер не сообщает';m=await metrics()}
  else if(r.code===401||r.code===403){out.state='auth';out.reason='нет входа'}
  else if(r.code===200&&j){
    if(j.backend==='NOX_BRIDGE'){server='bridge';out.state=j.status==='READY'?'live':'hold';out.reason=j.reason||null;m=j}
    else if(j.core||j.services){server='k1';const ok=j.core&&(j.core.ok===true||j.core.up===true);
      out.state=ok?'live':'hold';out.reason=ok?null:'ядро не подтвердило готовность';m=await metrics();
      if(j.services&&typeof j.services==='object')out.services=Object.entries(j.services).map(([name,v])=>{
        const up=v&&typeof v==='object'?v.up:v;return{name,state:up===true?'работает':up===false?'не отвечает':'Нет данных'}})}
    else{out.state='hold';out.reason='ответ сервера неизвестного вида'}
  }else if(r.code){out.reason=r.code===200?'ответ не прочитан':'HTTP '+r.code}
  if(!s1&&lastOk&&(r.code===0||r.code>=500)&&++miss<3)return lastOk;
  if(m){out.raw=m;out.metrics={gpu:num(m.gpu_percent),cpu:num(m.cpu_percent),ram:num(m.ram_percent),
    vramUsed:num(m.vram_used_gb),vramTotal:num(m.vram_total_gb)};out.load=out.metrics.gpu}
  out.server=server;
  if(out.state==='live'||out.state==='hold'){lastOk=out;miss=0}else lastOk=null;
  emit('status',out);return out;
}

async function lines(response,onFrame,alive,strict){
  const rd=response.body.getReader(),dec=new TextDecoder();let buf='';
  const one=raw=>{let s=raw.trim();if(!s||s[0]===':'||s.startsWith('event:'))return;
    if(s.startsWith('data:'))s=s.slice(5).trim();if(!s||s==='[DONE]')return;
    let f;try{f=JSON.parse(s)}catch(e){if(strict)throw Error('обрезанный поток');return}onFrame(f)};
  for(;;){const{value,done}=await rd.read();if(done)break;alive();
    buf+=dec.decode(value,{stream:true});let i;
    while((i=buf.indexOf('\n'))>=0){one(buf.slice(0,i));buf=buf.slice(i+1)}}
  one(buf+dec.decode());
}
/* блоки <think> в чат не выводятся (так же делает действующий адаптер nox-dc.js) */
const visible=s=>{let v=s.replace(/<think>[\s\S]*?(<\/think>\s*|$)/g,'');
  const i=v.lastIndexOf('<');if(i>=0&&'<think>'.startsWith(v.slice(i)))v=v.slice(0,i);return v};

async function chat(messages,onToken,opts={}){ /* opts.mode; depth и context на сервер не уходят: таких полей у него не найдено */
  const fail=(state,reason,text='')=>{const res={status:state,text,reason,receipt:null};emit('done',res);return res};
  if(busy&&busy.stopped){busy.ctrl.abort();busy=null} /* остановленный ход не мешает новому */
  if(busy)return fail('error','ещё идёт прошлый ответ');
  const last=messages[messages.length-1];
  if(!last||last.role!=='user'||!String(last.content).trim())return fail('error','нет вопроса');
  const me=busy={rid:rnd('r-'),turn:null,stopped:false,ctrl:new AbortController()};
  let raw='',text='',end=null,error='',idle=null,settle;
  const terminal=new Promise(r=>{settle=r});
  /* тишина дольше 100 с обрывает ход: первый текст у K1 по квитанции 8-13 с, предварительный каскад ждёт до 11,5 с */
  const alive=()=>{if(end)return;clearTimeout(idle);idle=setTimeout(()=>{error='сервер молчит 100 с';me.ctrl.abort()},100000)};
  const token=t=>{raw+=t;const v=visible(raw);if(v.length<=text.length)return;const d=v.slice(text.length);text=v;emit('token',{token:d,text});if(onToken)onToken(d,text)};
  try{
    if(!server)await status();
    if(!server)return fail('offline','Нет данных');
    const mode=opts.mode||'auto';
    let path,body;
    if(server==='k1'){
      path='/api/turn';
      body={conversation_id:conv,message:last.content,mode:mode==='thoughtful'?'deep':mode,length:'normal',source:'full'};
      if(!sent&&messages.length>1)body.seed=messages.slice(0,-1).slice(-20).map(m=>({role:m.role,content:m.content}));
    }else if(server==='s1'){
      path='/api/chat';
      body={messages:messages.slice(-41),request_id:me.rid,options:{},nox_mode:mode==='thoughtful'?'deep':mode};
    }else{
      path='/api/chat';
      body={messages:messages.slice(-41),request_id:me.rid,conversation_id:conv,exchange_id:rnd('x-'),
        options:{mode:mode==='deep'?'thoughtful':mode},ephemeral:test};
    }
    alive();
    const r=await fetch(path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(body),signal:me.ctrl.signal});
    if(!r.ok){let j={};try{j=await r.json()}catch(e){}return fail('error',j.reason||j.error||'HTTP '+r.status)}
    const pump=lines(r,f=>{
      if(end)return; /* после done сервер ещё может слать meta2/thought: в ответ они не входят */
      if(server==='k1'){
        if(f.t==='meta'&&f.turn_id)me.turn=f.turn_id;
        else if(f.t==='stage'&&f.text)emit('stage',{text:f.text});
        else if(f.t==='delta'&&f.text)token(f.text);
        else if(PART_A_FRAMES.has(f.t))emit('frame',Object.assign({},f,{type:f.t}));
        else if(f.t==='race')emit('stage',{text:'отвечает внешний советник'+(f.model?' '+f.model:'')});
        else if(f.t==='error'){error=f.error||'ошибка сервера';if(f.partial&&!raw)token(String(f.partial))}
        else if(f.t==='done')end=f;
      }else if(server==='s1'){ /* Ollama-NDJSON: номера запроса в кадрах нет */
        if(f.error){error=String(f.error);return}
        if(f.message&&f.message.content)token(f.message.content);
        if(f.nox_stage)emit('stage',{text:String(f.nox_stage)});
        if(f.done===true)end=f;
      }else{
        if(f.request_id!==me.rid)throw Error('чужой или лишний кадр');
        if(PART_A_FRAMES.has(f.type||f.t)){emit('frame',Object.assign({},f,{type:f.type||f.t}));return}
        if(f.message&&f.message.content)token(f.message.content);
        const s=f.nox_status||(f.nox_event&&f.nox_event.text);if(s)emit('stage',{text:s});
        if(f.status==='HOLD')error=f.error||f.reason||'HOLD';
        if(f.done===true)end=f;
      }
      if(end)settle();
    },alive,server==='bridge');
    await Promise.race([terminal,pump]);
    if(end){ /* ответ готов: хвост потока дочитывается в фоне, не дольше 30 с */
      const cut=setTimeout(()=>me.ctrl.abort(),30000);pump.catch(()=>{}).finally(()=>clearTimeout(cut))}
    sent=true;
  }catch(e){error=error||(me.stopped?'':e.message||'нет связи')}
  finally{clearTimeout(idle);if(busy===me)busy=null}
  if(me.stopped||(end&&(end.status==='stopped'||end.done_reason==='stopped')))return fail('stopped','остановлено',text);
  const ok=end&&!error&&text.trim()&&(server==='k1'?!end.status||end.status==='done':end.done_reason==='stop');
  if(!ok)return fail('error',error||'ответ не завершён',text);
  const res={status:'done',text,reason:null,receipt:end.memory_write_receipt||null};emit('done',res);return res;
}

async function stop(id,scope){
  const me=busy,all=scope==='all';
  if(!server)await status();
  if(!server){const res={accepted:false,confirmed:false,text:'STOP не отправлен: нет связи'};emit('stop',res);return res}
  if(me)me.stopped=true;
  const r=server==='k1'
    ?await api('/api/turn/stop',me&&!all?{conversation_id:conv,turn_id:me.turn||undefined}:{all:true},8000)
    :await api('/api/chat/stop',{request_id:server==='s1'?(me?me.rid:null):me&&!all?me.rid:'*',scope:'generation'});
  /* s1 отвечает stopped:false, если такого хода на сервере нет */
  const accepted=r.code===200&&(!r.j||r.j.ok!==false)&&!(server==='s1'&&r.j&&r.j.stopped===false);
  if(me){if(accepted)setTimeout(()=>me.ctrl.abort(),1200);else me.stopped=false}
  const res={accepted,confirmed:false,text:accepted?'STOP отправлен; остановка сервером не подтверждена':r.code===401||r.code===403?'STOP НЕ принят: сервер требует вход (HTTP '+r.code+')':r.code===200?'STOP: сервер не нашёл идущий ответ':'STOP НЕ принят: HTTP '+r.code};
  emit('stop',res);return res;
}

function reset(){if(busy)return false;conv=newConv();sent=false;return true}
window.NOXbus={status,chat,stop,events,reset,api};
})();
