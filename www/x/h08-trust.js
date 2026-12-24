/* H08 · доверие: STOP, очередь подтверждений, журнал, отмена. Владелец: H08.
   Все данные только из NOXbus (конверт, раздел 5.1 листа). Без NOXbus — HOLD, без выдуманных значений. */
(()=>{
'use strict';
const $=(s,r=document)=>r.querySelector(s);
const el=(t,a={},...k)=>{const n=document.createElement(t);for(const x in a){if(x==='class')n.className=a[x];else n.setAttribute(x,a[x]);}for(const c of k){n.append(c instanceof Node?c:document.createTextNode(String(c)));}return n;};
/* UUID для operation_id. crypto.randomUUID есть только в безопасном контексте (https/localhost), поэтому есть запасной путь. */
const uid=()=>{try{if(crypto.randomUUID)return crypto.randomUUID()}catch(e){}const b=crypto.getRandomValues(new Uint8Array(16));b[6]=(b[6]&15)|64;b[8]=(b[8]&63)|128;return[...b].map((x,i)=>([4,6,8,10].includes(i)?'-':'')+x.toString(16).padStart(2,'0')).join('')};
const hasBus=()=>typeof window.NOXbus==='object'&&window.NOXbus!==null;
const can=c=>{if(!hasBus()||typeof NOXbus.can!=='function')return{state:'hold',reason:'Шина не подключена'};try{return NOXbus.can(c)}catch(e){return{state:'hold',reason:'Шина не подключена'}}};
const call=(c,d,o)=>{if(!hasBus()||typeof NOXbus.call!=='function')return Promise.resolve({state:'hold',data:null,reason:'Шина не подключена',source:null,ts:Date.now()});return NOXbus.call(c,d,o)};
/* Общий вывод состояния: текстом, role=status. Использует NOXx.state, если он есть. */
function paint(node,env,render,retry){
  if(window.NOXx&&typeof NOXx.state==='function'&&env.state!=='ok'&&env.state!=='loading'){NOXx.state(node,env.state==='auth'?'permission':env.state,{text:env.reason||'Нет данных',retry});return;}
  node.textContent='';
  if(env.state==='loading'){node.append(el('p',{role:'status',class:'h8-state'},'Загрузка…'));return;}
  if(env.state==='ok'&&env.data){render(env.data);return;}
  const map={hold:'HOLD',offline:'Нет связи',auth:'Нужен вход',error:'Ошибка',"no-data":'Нет данных'};
  const txt=(map[env.state]||'Нет данных')+(env.reason?': '+env.reason:'');
  const p=el('p',{role:'status',class:'h8-state'},txt);node.append(p);
  if(retry&&env.state!=='hold'){node.append(el('button',{type:'button',class:'tap h8-retry'},'Повторить'));node.querySelector('.h8-retry').onclick=retry;}
}
/* Не более трёх запросов одновременно (R2-DSH-08). */
const q=[];let inflight=0;
function limited(c,d,o){return new Promise(res=>{const run=()=>{inflight++;call(c,d,o).then(v=>{inflight--;res(v);next()})};q.push(run);next();});}
function next(){while(inflight<3&&q.length)q.shift()();}
window.NOXh8={call:limited,paint,can,hasBus,el};

/* --- STOP: в шапке, всегда доступен, срабатывает сразу (R1-TR2-01: ≤300 мс) --- */
function stopAll(){
  const r=document.getElementById('h8-stop-status');
  if(!hasBus()||typeof NOXbus.stop!=='function'){if(r)r.textContent='HOLD: шина не подключена, STOP не отправлен';return;}
  if(r)r.textContent='Отправляю STOP…';
  let p;try{p=NOXbus.stop('*','all')}catch(e){p=Promise.reject(e)}
  Promise.resolve(p).then(env=>{if(r)r.textContent=env&&env.state==='ok'?'Остановлено, квитанция получена':'STOP не подтверждён: '+((env&&env.reason)||(env&&env.state)||'нет ответа')}).catch(()=>{if(r)r.textContent='STOP не подтверждён: ошибка связи'});
}
/* Кнопка «Стоп» плавающая, создаётся один раз. Жёсткий kill-switch — удержание 1 с (R2-DSH-01). */
function mountStop(){
  if(document.getElementById('h8-stop'))return;
  const box=el('div',{id:'h8-stop-box',class:'h8-stop-box'});
  const b=el('button',{type:'button',id:'h8-stop',class:'h8-stop',title:'STOP: остановить всё'},'STOP');
  b.addEventListener('click',stopAll);
  box.append(b,el('span',{id:'h8-stop-status',role:'status',class:'h8-small'}));
  document.body.append(box);
}

/* Удержание 1 с: общий помощник для «Разрешить», kill-switch (R2-DSH-02). */
function holdButton(btn,ms,onDone){
  let t=null,start=0,raf=0;const bar=el('i',{class:'h8-holdbar'});btn.append(bar);
  const tick=()=>{const p=Math.min(1,(Date.now()-start)/ms);bar.style.width=(p*100).toFixed(0)+'%';if(p<1)raf=requestAnimationFrame(tick)};
  const down=e=>{if(btn.disabled)return;start=Date.now();tick();t=setTimeout(()=>{cancelAnimationFrame(raf);bar.style.width='0%';onDone()},ms)};
  const up=()=>{clearTimeout(t);cancelAnimationFrame(raf);bar.style.width='0%'};
  btn.addEventListener('pointerdown',down);['pointerup','pointerleave','pointercancel'].forEach(ev=>btn.addEventListener(ev,up));
  btn.addEventListener('keydown',e=>{if((e.key==='Enter'||e.key===' ')&&!e.repeat){e.preventDefault();down()}});
  btn.addEventListener('keyup',e=>{if(e.key==='Enter'||e.key===' ')up()});
}

/* --- Очередь подтверждений (approval.list / approval.decide) --- */
const pending=new Set(); /* operation_id в полёте: двойной клик = один запрос (R2-DSH-14) */
/* Состояния действия по цепочке R2-DSH-14. Текущее — из ответа сервера, браузер ничего не вычисляет. */
const STATES=['DRAFT','PREVIEW','APPROVED','EXECUTED','VERIFIED','FAILED','UNDONE'];
function stateRibbon(s){
  const cur=String(s).toUpperCase();const ol=el('ol',{class:'h8-steps','aria-label':'Состояние действия'});
  STATES.forEach(x=>{const li=el('li',{},x);if(x===cur)li.setAttribute('aria-current','step');ol.append(li)});
  if(!STATES.includes(cur))ol.append(el('li',{'aria-current':'step'},'С сервера: '+String(s)));
  return ol;
}
/* Предпросмотр изменений (dry-run diff) — только то, что сервер передал в поле diff. */
function diffBlock(d){
  if(d==null)return el('p',{class:'h8-small',role:'status'},'Предпросмотр изменений сервер не передал');
  const txt=Array.isArray(d)?d.map(x=>typeof x==='string'?x:JSON.stringify(x)).join('\n'):(typeof d==='string'?d:JSON.stringify(d,null,2));
  return el('details',{},el('summary',{},'Предпросмотр изменений (от сервера)'),el('pre',{class:'h8-diff'},txt));
}
/* Отсчёт до истечения: только по полю expires_in_s от сервера. Без поля отсчёта нет. */
function ttlLine(it,onEnd){
  const n=Number(it.expires_in_s);if(!Number.isFinite(n)||n<=0)return null;
  const p=el('p',{class:'h8-small'});const end=Date.now()+n*1000;
  const tick=()=>{const left=Math.max(0,Math.ceil((end-Date.now())/1000));p.textContent='Истекает через '+left+' с';if(left>0)setTimeout(tick,1000);else if(onEnd)onEnd()};
  tick();return p;
}
function approvalBox(){
  const s=el('section',{id:'h8-approval',class:'h8-card','aria-label':'Очередь подтверждений'});
  s.append(el('h3',{},'Очередь подтверждений'));
  const note=el('p',{role:'status',class:'h8-state'});s.append(note);
  const body=el('div',{class:'h8-body'});s.append(body);
  const load=()=>{paint(body,{state:'loading'},()=>{},null);
    limited('approval.list').then(env=>paint(body,env,data=>{
      const items=Array.isArray(data)?data:(data.items||[]);
      if(!items.length){body.append(el('p',{role:'status'},'Нет действий, ждущих решения'));return}
      const ul=el('ul',{class:'h8-list'});
      items.forEach(it=>{
        const li=el('li',{class:'h8-item'});
        li.append(el('b',{},String(it.title||it.action||'Действие')),el('p',{},String(it.summary||'')));
        if(it.level)li.append(el('p',{class:'h8-small'},'Уровень: '+String(it.level)));
        if(it.state)li.append(stateRibbon(it.state));
        li.append(diffBlock(it.diff));
        const ttl=ttlLine(it,load);if(ttl)li.append(ttl);
        const irrev=!!it.irreversible;
        const allow=el('button',{type:'button',class:'tap h8-allow'},'Разрешить (удержать 1 с)');
        const deny=el('button',{type:'button',class:'tap h8-deny'},'Отклонить');
        if(irrev){allow.disabled=true;allow.textContent='Необратимое: нужен passkey (HOLD)';}
        const decide=(v)=>{if(pending.has(it.id))return;const opId=uid();pending.add(it.id);allow.disabled=deny.disabled=true;
          limited('approval.decide',{id:it.id,decision:v,operation_id:opId}).then(env=>{pending.delete(it.id);
            if(env.state==='ok'){const rc=env.data&&env.data.receipt;note.textContent=(v==='allow'?'Разрешено':'Отклонено')+(rc!=null?'. Квитанция: '+(typeof rc==='string'?rc:JSON.stringify(rc)):'');load()}
            else{allow.disabled=deny.disabled=false;li.append(el('p',{role:'status'},'Не принято: '+(env.reason||env.state)))}})};
        if(!irrev)holdButton(allow,1000,()=>decide('allow'));
        deny.addEventListener('click',()=>decide('deny'));
        li.append(allow,deny);ul.append(li);
      });
      body.append(ul);
    },load))}
  load();return s;
}

/* --- Журнал (journal.list), без подсчёта хэшей в браузере: показывается то, что отдал сервер --- */
function journalBox(){
  const s=el('section',{id:'h8-journal',class:'h8-card','aria-label':'Журнал действий'});
  s.append(el('h3',{},'Журнал'));
  const body=el('div',{class:'h8-body'});s.append(body);
  const load=()=>{paint(body,{state:'loading'},()=>{},null);limited('journal.list').then(env=>paint(body,env,data=>{
    const rows=Array.isArray(data)?data:(data.items||[]);
    if(!rows.length){body.append(el('p',{role:'status'},'Журнал пуст'));return}
    const ul=el('ul',{class:'h8-list'});
    rows.forEach(r=>{const li=el('li',{},el('b',{},String(r.time||r.ts||'')),' ',String(r.text||r.action||''));
      if(r.hash)li.append(el('small',{class:'h8-hash'},'хэш: '+String(r.hash)));
      const u=el('button',{type:'button',class:'tap h8-undo'},'Отменить');
      if(r.undoable===false||can('action.undo').state!=='ok'){u.disabled=true;u.title='Сервер не разрешает отмену';}
      u.addEventListener('click',()=>{if(u.disabled)return;u.disabled=true;limited('action.undo',{id:r.id,operation_id:uid()}).then(env=>{li.append(el('p',{role:'status'},env.state==='ok'?'Отменено':'Отмена не выполнена: '+(env.reason||env.state)));});});
      li.append(u);ul.append(li)});
    body.append(ul);
    /* Выгрузка ровно того, что отдал сервер: без пересчёта хэшей в браузере. */
    const ex=el('button',{type:'button',class:'tap h8-export'},'Экспорт JSON (как отдал сервер)');
    ex.addEventListener('click',()=>{const blob=new Blob([JSON.stringify(rows,null,2)],{type:'application/json'});const a=el('a',{href:URL.createObjectURL(blob),download:'nox-journal.json'});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000)});
    body.append(ex);
  },load))};
  load();return s;
}

/* --- Монтаж в раздел «Мостик»/доверие, если такой контейнер есть; иначе в #dash.wrap --- */
function mount(){
  mountStop();
  const host=document.getElementById('h8-trust')||(document.querySelector('#dash .wrap')||document.getElementById('dash')||document.querySelector('#main .wrap')||document.body);
  if(document.getElementById('h8-approval'))return;
  const wrap=el('div',{class:'h8-trust'});wrap.append(approvalBox(),journalBox());host.append(wrap);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
})();
