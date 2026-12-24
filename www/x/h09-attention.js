/* H09 · Внимание: приоритеты P0/P1/P2, тихие часы, дедупликация, лимиты вопросов и идей.
   Часовой пояс — Москва, фиксированный UTC+3 (без перехода на летнее время). Настройки — в браузере (nox.attn.*). */
(()=>{
'use strict';
const KEY='nox.attn.';
const get=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(KEY+k));return v??d}catch(e){return d}};
const put=(k,v)=>{try{localStorage.setItem(KEY+k,JSON.stringify(v))}catch(e){}};
const MSK_OFFSET_H=3;
/* час по Москве для момента now (мс) */
const mskHour=(now=Date.now())=>{const d=new Date(now+MSK_OFFSET_H*36e5);return d.getUTCHours()+d.getUTCMinutes()/60};
const mskDay=(now=Date.now())=>new Date(now+MSK_OFFSET_H*36e5).toISOString().slice(0,10);
/* тихие часы 23:00–07:00 МСК: в это время показываются только P0 (срочный вред) */
const inQuiet=(now)=>{const h=mskHour(now);return h>=23||h<7};
/* «Сон дня» для пушей 02:00–06:00 МСК (R2-MOB-06, R3-095) */
const inPushSleep=(now)=>{const h=mskHour(now);return h>=2&&h<6};
const LIMITS={question:3,idea:1};
const counterKey=kind=>'count.'+kind+'.'+mskDay();
const countOf=kind=>get(counterKey(kind),0);
const bump=kind=>put(counterKey(kind),countOf(kind)+1);
const seenKey=id=>'seen.'+id;
/* дедупликация: один и тот же id не повторяется 12 часов */
const DEDUP_MS=12*36e5;
const isDup=(id,now)=>{if(!id)return false;const t=get(seenKey(id),0);return t&&now-t<DEDUP_MS};
const markSeen=(id,now)=>{if(id)put(seenKey(id),now)};
/* «не сейчас» на 4 часа (R2-DSH-10) */
const snoozeUntil=()=>get('snooze',0);
const snooze=(hours=4)=>put('snooze',Date.now()+hours*36e5);
/* «не напоминать» по конкретному id */
const mute=id=>{const m=get('mute',[]);if(!m.includes(id)){m.push(id);put('mute',m)}};
const isMuted=id=>get('mute',[]).includes(id);

/*
 decide(item, now?) → {action, reason}
 item: {id, priority:'P0'|'P1'|'P2', kind:'question'|'idea'|'notice'|'push', text, harm?:boolean}
 action:
   'now'      — показать сейчас (P0)
   'digest'   — копить в дайджест (P1), отдельная страница «Брифинг»
   'silent'   — молча в журнал (P2), без всплывающего окна
   'drop'     — не показывать (дубль, отключено, лимит, тишина)
*/
function decide(item,now=Date.now()){
 const p=item.priority||'P2';
 if(isMuted(item.id))return{action:'drop',reason:'отключено «не напоминать»'};
 if(isDup(item.id,now))return{action:'drop',reason:'дубликат за 12 ч'};
 const kind=item.kind||'notice';
 if(kind==='question'&&countOf('question')>=LIMITS.question&&p!=='P0')return{action:'drop',reason:'лимит вопросов на сегодня (3)'};
 if(kind==='idea'&&countOf('idea')>=LIMITS.idea&&p!=='P0')return{action:'drop',reason:'лимит идей на сегодня (1)'};
 if(snoozeUntil()>now&&p!=='P0')return{action:'digest',reason:'«не сейчас» до '+new Date(snoozeUntil()).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})};
 const quiet=get('quiet',true)&&inQuiet(now);
 if(p==='P0'){
  if(item.harm)return{action:'now',reason:'срочный вред: пробивает тихие часы'};
  if(quiet)return{action:'digest',reason:'тихие часы 23:00–07:00 МСК'};
  return{action:'now',reason:'P0'};
 }
 if(p==='P1')return{action:'digest',reason:'P1 дайджестом'};
 return{action:'silent',reason:'P2 молча'};
}

/* фиксация показа: увеличивает счётчики и помечает id */
function record(item,now=Date.now()){
 markSeen(item.id,now);
 if(item.kind==='question')bump('question');
 if(item.kind==='idea')bump('idea');
}

/* показ через общий слой уведомлений шины (toast), только если решение now */
function deliver(item){
 const d=decide(item);
 if(d.action==='now'){record(item);window.NOXx?.toast?.(item.text)}
 else if(d.action==='digest'||d.action==='silent'){record(item);digestAdd(item,d.action)}
 return d}

/* дайджест хранится локально, до 50 записей */
function digestAdd(item,mode){const q=get('digest',[]);q.unshift({id:item.id,text:item.text,priority:item.priority,mode,ts:Date.now()});put('digest',q.slice(0,50))}
const digest=()=>get('digest',[]);
const clearDigest=()=>put('digest',[]);

window.NOXx=window.NOXx||{};

/* страница «Брифинг»: не более 5 реальных событий из changes.get и дайджеста; «Не сейчас» на 4 часа */
async function briefing(host){
 const el=(t,a={},...k)=>{const n=document.createElement(t);for(const[x,v]of Object.entries(a)){if(x==='text')n.textContent=v;else n.setAttribute(x,v)}k.forEach(c=>n.append(c));return n};
 const head=el('h3',{text:'Брифинг'});
 const snz=el('button',{type:'button',text:'Не сейчас на 4 часа'});
 snz.onclick=()=>{snooze(4);snz.textContent='Не сейчас до '+new Date(snoozeUntil()).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})};
 const list=el('ul',{});
 host.replaceChildren(head,snz,list,el('p',{class:'ifn',text:'Загружаю события…'}));
 const r=window.NOXbus?await NOXbus.call('changes.get',{limit:5}):{state:'hold',reason:'Шина не подключена'};
 const items=r.state==='ok'&&Array.isArray(r.data?.items)?r.data.items:(r.state==='ok'&&Array.isArray(r.data)?r.data:[]);
 const real=items.slice(0,5);
 const dg=digest().slice(0,5);
 list.replaceChildren(...real.map(x=>el('li',{text:String(x.text||x.title||JSON.stringify(x))})));
 const st=host.querySelector('.ifn');
 if(st)st.textContent=real.length?'Из сервера: '+real.length+' событий.':(r.state!=='ok'?'Нет данных: '+(r.reason||'сервер не ответил'):'Новых событий нет.');
 if(dg.length){host.append(el('h4',{text:'Дайджест на этом устройстве'}),el('ul',{},...dg.map(x=>el('li',{text:String(x.text)}))))}
 host.append(el('p',{class:'ifn',text:'Тихие часы 23:00–07:00 МСК. Не больше 3 вопросов и 1 идеи в день.'}))}

window.NOXx.attention={briefing,decide,record,deliver,snooze,snoozeUntil,mute,isMuted,inQuiet,inPushSleep,mskHour,
 countOf,limits:LIMITS,digest,clearDigest,
 setQuiet(on){put('quiet',!!on)},quietOn:()=>get('quiet',true)};
})();
