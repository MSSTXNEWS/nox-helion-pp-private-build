/* Тонкий адаптер «Цитадели» к веб-серверу NOX (nox-control/bridge/nox_webapi.py), только same-origin.
   Вход как у действующего веба: cookie nox_token ставит сам сервер по ?token=; здесь ключей нет.
   Нет сервера NOX - макет не трогается (цифры помечены «пример»). Есть, но отвечает не так - «Нет данных». */
(()=>{
'use strict';
if(!/^https?:$/.test(location.protocol))return;
/* тестовая копия не пишет ходы в настоящую память */
const eph=location.pathname.includes('citadel-test');
const q=(s,r=document)=>r.querySelector(s),qa=(s,r=document)=>[...r.querySelectorAll(s)];
const E=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n};
const id=p=>p+[...crypto.getRandomValues(new Uint8Array(12))].map(b=>b.toString(16).padStart(2,'0')).join('');
const num=v=>typeof v==='number'&&isFinite(v)?v:null;
const pct=(a,b)=>num(a)!==null&&num(b)>0?Math.round(100*a/b):null;

let state='mock',last=null,busy=null,taken=false,conv=id('c-'),hist=[],touched=false;
const trail={gpu:[],cpu:[],ram:[]};

/* сеть только через noxbus.js */
let srv=null;
async function api(path,body){const r=await window.NOXbus.api(path,body,body?30000:10000);return{code:r.code,ok:r.code>=200&&r.code<300&&r.j!==null,j:r.j}}
const get=async p=>{const r=await api(p);return r.ok?r.j:null};
const held=j=>!j||j.hold===true||j.status==='HOLD';

/* ---------- захват приборов (один раз, когда сервер NOX обнаружен) ---------- */
let loadBox,dialBox,ringBox,svcBox,evBox,feed;
function take(){
  if(taken)return;taken=true;
  const css=E('style');css.textContent=`body.nox #feed{display:none}
.nx-svg{width:100%;height:100%;max-height:200px;min-height:60px;display:block}.nx-svg text{fill:var(--fg);font:14px system-ui;text-anchor:middle}.nx-svg text.s{fill:var(--mu);font-size:11px}
.nx-svg circle,.nx-svg polyline{fill:none;stroke:var(--acc);stroke-width:6}.nx-svg circle.b{opacity:.15}.nx-svg circle+circle{transition:stroke-dasharray 1s}.nx-svg polyline{stroke-width:1.5;vector-effect:non-scaling-stroke}
.nx-list{list-style:none;font-size:12px;overflow:auto;max-height:100%}.nx-list li{display:flex;justify-content:space-between;gap:8px;padding:2px 0}
.nx-note{display:block;color:var(--mu);font-size:11px;margin-top:4px}`;
  document.head.appendChild(css);document.body.classList.add('nox');
  /* дашборды: свой элемент вместо демо-холста, пометка «пример» снимается только здесь */
  const panel=(cls,el,title)=>{const p=q('#dash .'+cls);if(!p)return null;const old=q('.ec,canvas,table,ul',p);if(!old)return null;old.replaceWith(el);
    const h=q('h3',p);if(h){q('i',h)?.remove();if(title)h.textContent=title}return el};
  dialBox=panel('p-dial',E('div'));ringBox=panel('p-rings',E('div'));loadBox=panel('p-land',E('div'),'Нагрузка: карта, CPU, RAM');
  svcBox=panel('p-tab',E('ul','nx-list'),'Службы NOX');evBox=panel('p-ev',E('ul','nx-list'));
  const f=q('#feed');if(f){f.innerHTML='';feed=E('ul','feed');feed.id='nx-feed';f.after(feed)}
  const nd=q('#nd');if(nd)nd.onclick=newDialog;
  const log=q('#log');if(log&&!touched)log.innerHTML='';
  const toasts=q('#toasts');if(toasts){qa('.toast',toasts).forEach(n=>n.remove());
    new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(n=>{if(/он не подключ|подключения сервера/.test(n.textContent))n.textContent='NOX: эта команда меняет только страницу. Задание для NOX напишите в чат.';
      else if(/Пример пуша/.test(n.textContent))n.remove()}))).observe(toasts,{childList:true})}
  q('#mk')?.addEventListener('click',()=>{const o=q('#out');o.textContent=o.textContent.replace('сервер не подключён','собрано из этой страницы, серверные данные не включены')});
}

/* ---------- отрисовка метрик ---------- */
const NS='http://www.w3.org/2000/svg';
function svg(box,view,parts){if(!box)return;const s=document.createElementNS(NS,'svg');s.setAttribute('class','nx-svg');s.setAttribute('viewBox',view);s.setAttribute('preserveAspectRatio','xMidYMid meet');
  for(const[t,a,x]of parts){const n=document.createElementNS(NS,t);for(const k in a)n.setAttribute(k,a[k]);if(x!=null)n.textContent=x;s.appendChild(n)}box.replaceChildren(s);return s}
const ring=(cx,cy,r,v)=>{const C=2*Math.PI*r;return[['circle',{class:'b',cx,cy,r}],['circle',{cx,cy,r,'stroke-dasharray':`${C*(v||0)/100} ${C}`,transform:`rotate(-90 ${cx} ${cy})`}]]};
const show=v=>v===null?'—':v+'%';

function gauges(s){
  const d=s||{};
  const v={'Карта':num(d.gpu_percent)===null?null:Math.round(d.gpu_percent),'VRAM':pct(d.vram_used_gb,d.vram_total_gb),
    'RAM':num(d.ram_percent)===null?null:Math.round(d.ram_percent),'Диск':num(d.disk_free_gib)===null?null:pct(d.disk_total_gib-d.disk_free_gib,d.disk_total_gib)};
  /* верхняя строка */
  qa('#met .m').forEach(m=>{const name=Object.keys(v).find(n=>m.textContent.trim().startsWith(n));if(!name)return;
    m.title=name+(v[name]===null?': нет данных':': данные NOX');const b=q('b',m);if(b)b.textContent=show(v[name]);
    const c=q('[data-v]',m);if(c){c.dataset.v=v[name]||0;c.style.strokeDasharray=(v[name]||0)*.628+' 63'}});
  const sp=q('#met .spark polyline');if(sp){sp.parentNode.parentNode.title='Загрузка карты, история';sp.setAttribute('points',points(trail.gpu,44,18))}
  /* боковое меню и колонка виджетов */
  qa('#ml .rg').forEach(g=>{const name=Object.keys(v).find(n=>g.textContent.endsWith(n));if(!name)return;g.style.setProperty('--v',v[name]||0);q('i',g).textContent=v[name]===null?'—':v[name]});
  const sm=q('#ml .mh small');if(sm)sm.textContent=s?'NOX':'нет данных';
  const wid=q('#wid');if(wid)wid.replaceChildren(...Object.entries(v).map(([n,x])=>{const r=E('div','m');r.style.cssText='justify-content:space-between;margin:6px 0';r.append(E('span',null,n),E('b',null,x===null?'Нет данных':x+'%'));return r}));
  /* дашборды */
  svg(ringBox,'0 0 300 110',['Карта','VRAM','Диск'].flatMap((n,i)=>{const x=50+i*100;return[...ring(x,48,34,v[n]),['text',{x,y:53},show(v[n])],['text',{x,y:102,class:'s'},n]]}));
  const t=num(d.gpu_temperature_c),w=num(d.gpu_power_w);
  svg(dialBox,'0 0 120 120',[...ring(60,60,50,v['Карта']),['text',{x:60,y:56},s?s.status:'OFFLINE'],['text',{x:60,y:72,class:'s'},t===null?'нет темп.':t+' °C'],['text',{x:60,y:86,class:'s'},w===null?'':w+' Вт']]);
  if(!s){qa('#met .m').slice(-1).forEach(m=>{const b=q('b',m);if(b)b.textContent='—'});[svcBox,evBox].forEach(x=>x?.replaceChildren(row('Нет данных','')));feed?.replaceChildren(E('li',null,'Нет данных'))}
  if(loadBox){loadBox.style.cssText='display:flex;flex-direction:column;height:100%;min-height:0';const g=E('div');g.style.cssText='flex:1;min-height:0';
    if(s){const c=svg(g,'0 0 300 90',['gpu','cpu','ram'].map((k,i)=>['polyline',{points:points(trail[k],300,86),opacity:[1,.6,.3][i]}]));c.setAttribute('preserveAspectRatio','none')}
    loadBox.replaceChildren(g,E('small','nx-note',s?`карта ${show(v['Карта'])} · CPU ${show(num(d.cpu_percent))} · RAM ${show(v.RAM)}`:'Нет данных'))}
}
function points(a,w,h){const x=a.length<2?[a[0],a[0]]:a;return x.map((v,i)=>v==null?'':`${(i*w/(x.length-1)).toFixed(1)},${(h-v*h/100).toFixed(1)}`).join(' ')}

function card(key,text){const c=q('#c-'+key+' .st');if(c)c.textContent=text}
function badges(s){
  const word=s?(s.status==='READY'?'ONLINE':'HOLD'):'OFFLINE';
  const why=s?(s.status==='READY'?'без пометки «пример» - данные NOX':(s.reason||'модель не отвечает')):state==='auth'?'нужен токен: откройте с ?token=, как обычный веб':state==='bad'?'ответ сервера неверный':'нет связи с сервером';
  const t=q('#trust .s');if(t)t.replaceChildren(E('b',null,word),document.createTextNode(why));
  const d=q('.demo');if(d)d.textContent=s?word+' · «пример» = не подключено':'OFFLINE · нет данных';
  const line=q('#reso .r22 > span:last-child');if(line)line.textContent='NOX: '+(s?word:'нет связи');
  const h=q('#reso .col h3 small');if(h)h.textContent='ответчик '+word;
  qa('#reso .wb').forEach(b=>{if(!/Тело NOX/.test(q('b',b)?.textContent||b.textContent))return;const i=E('i',null,word),head=E('b',null,'Тело NOX ');head.append(i);
    b.replaceChildren(head,document.createTextNode(s?(s.status==='READY'?'модель отвечает; веса не аттестованы':why):'Нет данных'))});
  card('reso',word);card('monitor',s?'Живые данные':'Нет данных');
  if(!s)['memory','training','tasks'].forEach(k=>card(k,'Нет данных'));
}

/* ---------- опрос ---------- */
async function poll(){
  const s=await window.NOXbus.status();srv=s;
  /* 404 на /api/nox/status = обычный статический просмотр без сервера NOX: остаётся макет */
  if(!s.server&&state==='mock'&&s.reason==='HTTP 404')return;
  if(s.state!=='live'&&s.state!=='hold'){state=s.state==='auth'?'auth':'lost';last=null;take();gauges(null);badges(null);return}
  const j={...s.raw,status:s.state==='live'?'READY':'HOLD',reason:s.reason};
  const first=!last;state='live';last=j;take();
  for(const[k,f]of[['gpu','gpu_percent'],['cpu','cpu_percent'],['ram','ram_percent']]){trail[k].push(num(j[f]));if(trail[k].length>40)trail[k].shift()}
  gauges(j);badges(j);if(first){slow();history()}
}
async function slow(){
  if(state!=='live')return;
  if(srv?.server==='k1')return slowK1();
  if(srv?.server!=='bridge'){svcBox?.replaceChildren(row('Нет данных',''));['memory','training','tasks'].forEach(k=>card(k,'Нет данных'));events(null,null,null);return}
  const[proc,train,rem,ch,facts,act]=await Promise.all(['/api/nox/system/processes','/api/nox/training/status','/api/nox/reminders','/api/nox/changes','/api/nox/memory/facts?limit=20','/api/nox/activity'].map(get));
  if(svcBox)svcBox.replaceChildren(...(proc?.processes?.length?proc.processes.slice(0,12).map(p=>row(p.name,p.state)):[row('Нет данных','')]));
  card('training',train?(train.status==='TRAINING_ACTIVE'?'Идёт обучение':'Обучение стоит'):'Нет данных');
  card('memory',facts?.facts?facts.facts.length+' записей зеркала':'Нет данных');
  const open=rem?.reminders?rem.reminders.filter(x=>!x.done):null;
  card('tasks',open?open.length+' напоминаний':'Нет данных');
  taskCount(open?open.length:null,'Открытые напоминания NOX');
  mood(act);
  events(rem,ch,open);
}
/* K1: службы из /api/nox/status, остальное из nox_api_bridge (c300/bundles/w_bridge/api_bridge.py) через вход владельца */
async function slowK1(){
  const[train,act,note]=await Promise.all(['/api/training/status','/api/nox/activity','/api/notifications'].map(get));
  if(svcBox)svcBox.replaceChildren(...(srv.services.length?srv.services.slice(0,12).map(p=>row(p.name,p.state)):[row('Нет данных','')]));
  card('training',held(train)?'Нет данных':[train.round!=null?'раунд '+train.round:'',train.verdict||''].filter(Boolean).join(' · ')||'Нет данных');
  card('memory','Нет данных');
  const n=num(act?.counts?.['В работе']);
  card('tasks',n===null?'Нет данных':n+' задач в работе');
  taskCount(n,'Задачи NOX в работе');
  mood(null);
  const list=held(note)||!Array.isArray(note.events)?null:note.events.map(e=>({k:'Выучено '+when(e.ts),t:e.message}));
  events(null,null,null,list);
}
function taskCount(n,title){const tc=qa('#met .m').pop();if(tc){tc.title=title;const b=q('b',tc);if(b)b.textContent=n===null?'—':n}}
function mood(act){
  const m=qa('#reso .wb').find(b=>/Настроение/.test(b.textContent));
  if(m){const e=act?.emotion;m.replaceChildren(E('b',null,'Настроение'),document.createTextNode(typeof e==='string'&&e?e:'Нет данных'))}
}
function row(a,b){const li=E('li');li.append(E('span',null,a),E('span',null,b));return li}
const when=t=>num(t)?new Date(t*1000).toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'}):'';
function events(rem,ch,open,ready){
  const list=ready?[...ready]:[];
  (open||[]).forEach(r=>list.push({k:'Напоминание '+when(r.due),t:r.text,done:r.id}));
  (ch?.new_unknown||[]).forEach(u=>u.question&&list.push({k:'Не знает',t:u.question}));
  (ch?.new_decisions||[]).forEach(d=>d.decision&&list.push({k:'Предложение',t:d.decision}));
  (ch?.new_facts||[]).forEach(f=>f.content&&list.push({k:'Факт',t:f.content}));
  const empty=rem||ch||ready?'Новых событий нет':'Нет данных';
  if(evBox)evBox.replaceChildren(...(list.length?list.slice(0,6).map(e=>row(e.k,String(e.t).slice(0,60))):[row(empty,'')]));
  if(!feed)return;
  feed.replaceChildren(...(list.length?list:[{k:'NOX',t:empty}]).map(e=>{const li=E('li');li.append(E('b',null,e.k),E('span',null,String(e.t)));
    if(e.done){const b=E('button','row tap','выполнено');b.onclick=async()=>{b.disabled=true;const r=await api('/api/nox/reminders/done',{id:e.done});if(r.ok&&r.j.status==='OK')slow();else{b.disabled=false;b.textContent='не принято'}};li.append(b)}return li}));
  const n=q('#trust .ev i');if(n){n.textContent=open?.length||'';n.hidden=!open?.length}
}

/* ---------- диалог ---------- */
function bubble(text,me){say(text,me);return q('#log').lastElementChild}
async function history(){
  const h=srv?.server==='bridge'?await get('/api/nox/history'):null,dl=q('#dl');
  if(!h?.messages){if(dl)dl.replaceChildren(E('p','mu','Нет данных'));return}
  const msgs=h.messages.filter(m=>(m.role==='user'||m.role==='assistant')&&typeof m.content==='string'&&m.content);
  if(dl){const u=msgs.filter(m=>m.role==='user').slice(-8).reverse();
    dl.replaceChildren(E('p','mu','Последние вопросы (локальное зеркало; списка диалогов в API нет)'),...u.map(m=>{const b=E('button','row tap',m.content.slice(0,40));b.onclick=()=>{const i=qa('#reso form.ask input')[0];if(i){i.value=m.content;i.focus()}};return b}))}
  if(!touched){hist=msgs.slice(-20);q('#log').innerHTML='';msgs.slice(-20).forEach(m=>bubble(m.content,m.role==='user'))}
}
function newDialog(){if(!window.NOXbus.reset()){note('Сначала дождитесь ответа или нажмите STOP');return}window.NOXh05?.reset?.();touched=true;hist=[];q('#log').innerHTML='';note('Новый диалог. Память NOX общая и сохраняется.')}

async function send(text){
  touched=true;go('reso');
  if(busy){bubble('Ещё идёт прошлый ответ. Нажмите STOP или дождитесь конца.');return false}
  busy={};bubble(text,true);
  const box=bubble(''),out=E('span'),st=E('small','nx-note','отправляю…');out.style.whiteSpace='pre-wrap';box.append(out,st);
  const mode=['fast','auto','thoughtful','thoughtful'][+(q('#dp')?.value??1)];
  const onStage=e=>{st.textContent=e.detail.text};window.NOXbus.events.addEventListener('stage',onStage);
  const r=await window.NOXbus.chat([...hist.slice(-40),{role:'user',content:text}],(t,full)=>{out.textContent=full;q('#log').scrollTop=1e9},{mode});
  window.NOXbus.events.removeEventListener('stage',onStage);busy=null;
  if(r.status==='stopped')st.textContent='остановлено, в историю страницы не добавлено';
  else if(r.status==='offline'){out.textContent='Нет данных';st.textContent=''}
  else if(r.status!=='done')st.textContent='ответ не завершён: '+r.reason;
  else{hist.push({role:'user',content:text},{role:'assistant',content:r.text});
    st.textContent=eph?'тестовая копия':r.receipt?.status==='WRITE_RETURNED_UNVERIFIED'?'память: записано, чтением не подтверждено':'ответ получен; запись в память не подтверждена'}
  return true;
}
async function stop(){if(window.NOXh05?.stop)return window.NOXh05.stop();const r=await window.NOXbus.stop();note(r.text)}
function note(t){const o=q('#cmdout');if(o)o.textContent=t;const h=q('#toasts');if(h){const n=E('button','toast');n.append(E('b',null,'NOX'),document.createTextNode(t));n.onclick=()=>n.remove();h.appendChild(n);setTimeout(()=>n.remove(),6000)}}

/* ---------- перехват макетных обработчиков, только когда сервер NOX обнаружен ---------- */
const orig=window.NOXrun;
window.NOXrun=async n=>{
  if(state==='mock')return orig&&orig(n);
  if(n==='STOP')return stop();
  if(n==='Новый диалог')return newDialog();
  if(state!=='live'){if(['Статус тела','Статус служб','Свод за сутки','Очередь','Очередь задач','Поиск по памяти','К памяти'].includes(n))return note(n+': нет данных');return orig&&orig(n)}
  if(n==='Статус тела'){const s=await window.NOXbus.status(),m=s.metrics;return note(s.server?`Тело NOX: ${s.state==='live'?'ONLINE':'HOLD'}${s.reason?', '+s.reason:''}; карта ${show(m.gpu)}, VRAM ${show(pct(m.vramUsed,m.vramTotal))}, RAM ${show(m.ram)}`:'Тело NOX: нет данных')}
  if(n==='Статус служб'&&srv?.server==='k1'){const s=await window.NOXbus.status(),bad=s.services.filter(x=>x.state!=='работает');return note(s.services.length?`Службы: отвечают ${s.services.length-bad.length} из ${s.services.length}${bad.length?'; нет ответа: '+bad.map(x=>x.name).join(', '):''}`:'Службы: нет данных')}
  if(srv?.server!=='bridge'&&['Статус служб','Свод за сутки','Очередь','Очередь задач','Поиск по памяти','К памяти'].includes(n))return note(n+': нет данных, у этого сервера нет такого адреса в странице');
  if(n==='Статус служб'){const p=await get('/api/nox/system/processes');return note(p?.status==='OK'?`Службы: работают ${p.running} из ${p.processes.length}${p.failed.length?'; сбой: '+p.failed.join(', '):''}`:'Службы: нет данных')}
  if(n==='Свод за сутки'){const c=await get('/api/nox/changes');return note(c?.status==='OK'&&c.since?`С ${when(c.since)}: ходов ${c.new_turns}, фактов ${c.new_facts.length}, вопросов ${c.new_unknown.length}, предложений ${c.new_decisions.length}`:'Свод: нет данных')}
  if(n==='Очередь'||n==='Очередь задач')return note('Очереди задач в API нет; напоминания - в «Событиях»');
  if(n==='К памяти'||n==='Поиск по памяти'){orig&&orig('К памяти');const f=await get('/api/nox/memory/facts?limit=5');return note(f?.facts?.length?f.facts.map(x=>String(x.content).slice(0,80)).join(' | '):f?'Память: записей нет':'Память: нет данных')}
  return orig&&orig(n);
};
document.addEventListener('submit',e=>{const f=e.target;if(window.NOXh05?.send||state==='mock'||!f.classList.contains('ask'))return;  /* ввод чата ведёт x/h05-* */
  e.preventDefault();e.stopImmediatePropagation();const i=q('input',f),t=i.value.trim();if(!t)return;
  if(state!=='live'){note('NOX недоступен, сообщение не отправлено');return}
  if(!busy)i.value='';send(t)},true);
window.addEventListener('click',e=>{if(state==='mock')return;
  if(e.target.closest('#stop')&&!window.NOXh05?.stop){e.stopImmediatePropagation();go('reso');stop()}
  else if(e.target.closest('.cmd')){e.stopImmediatePropagation();window.NOXrun(e.target.closest('.cmd').textContent.trim())}},true);

poll();
/* следующий опрос через 20 с после конца прошлого (без наложения); во время ответа чата опрос стоит (H01) */
const tick=()=>setTimeout(async()=>{try{if(!document.hidden&&!window.NOXx?.chatBusy)await poll()}finally{tick()}},20000);
tick();
setInterval(()=>{if(!document.hidden&&!window.NOXx?.chatBusy)slow()},90000);
})();
