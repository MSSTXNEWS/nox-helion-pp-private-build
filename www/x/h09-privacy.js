/* H09 · Приватность: согласия mic/camera/push, индикатор записи (LED), локальные данные nox.*, «забыть всё» с отсчётом 30 с.
   Ничего не пишется и не читается вне ключей nox.* . Сервер здесь не вызывается. LOCAL_ONLY — HOLD (ждёт определения владельца). */
(()=>{
'use strict';
const PFX='nox.';
const KINDS={
 mic:{title:'Микрофон',text:'Микрофон записывает только пока вы держите кнопку «Говорить» или включили «Слушать». Звук отправляется на сервер NOX для распознавания. Отозвать согласие можно в любой момент в «Настройках → Приватность».'},
 camera:{title:'Камера',text:'Камера включается только по вашему нажатию и только на время показа. Кадры не сохраняются без отдельного действия.'},
 push:{title:'Уведомления',text:'Уведомления приходят только по событиям, которые вы выбрали. В уведомлении нет текста диалогов. Тихие часы 02:00–06:00 МСК включены.'}};
const LABEL={mic:'микрофон',camera:'камера',voice:'голос ИИ',screen:'экран'};
const ckey=k=>'nox.consent.'+k;
const getConsent=k=>{try{return !!JSON.parse(localStorage.getItem(ckey(k)))?.on}catch(e){return false}};
const setConsent=(k,on)=>{try{localStorage.setItem(ckey(k),JSON.stringify({on:!!on,at:Date.now()}))}catch(e){}};

/* модальное окно согласия; по умолчанию фокус на «Отказаться» */
function askDialog(kind){return new Promise(res=>{
 const d=KINDS[kind];if(!d){res(false);return}
 const wrap=document.createElement('div');wrap.className='h9-modal';wrap.setAttribute('role','dialog');wrap.setAttribute('aria-modal','true');wrap.setAttribute('aria-label','Согласие: '+d.title);
 const box=document.createElement('div');box.className='h9-modal-box';
 const h=document.createElement('h3');h.textContent='Согласие: '+d.title;
 const p=document.createElement('p');p.textContent=d.text;
 const no=document.createElement('button');no.type='button';no.textContent='Отказаться';
 const yes=document.createElement('button');yes.type='button';yes.textContent='Разрешить';
 const done=v=>{wrap.remove();document.removeEventListener('keydown',onKey,true);res(v)};
 const onKey=e=>{if(e.key==='Escape'){e.preventDefault();done(false)}};
 no.onclick=()=>done(false);yes.onclick=()=>{setConsent(kind,true);done(true)};
 box.append(h,p,no,yes);wrap.append(box);document.body.append(wrap);
 document.addEventListener('keydown',onKey,true);no.focus()})}

/* consent(kind): уже есть согласие → true; иначе окно. Без согласия записи и камеры нет. */
async function consent(kind){if(!KINDS[kind])return false;if(getConsent(kind))return true;return askDialog(kind)}
consent.get=getConsent;
consent.revoke=k=>{setConsent(k,false);led.off(k);return true};

/* индикатор записи: красная точка в шапке и подпись «идёт запись»; видна только пока что-то пишет */
const active=new Set();
const led={
 on(k){active.add(k);paint()},
 off(k){active.delete(k);paint()},
 active:()=>[...active]};
function paint(){let n=document.getElementById('nox-led');
 if(!active.size){n&&n.remove();return}
 if(!n){n=document.createElement('div');n.id='nox-led';n.setAttribute('role','status');n.className='h9-led';
  const dot=document.createElement('i');dot.setAttribute('aria-hidden','true');const t=document.createElement('span');n.append(dot,t);document.body.append(n)}
 n.querySelector('span').textContent='Идёт запись: '+[...active].map(k=>LABEL[k]||k).join(', ');}

/* локальные данные: только ключи nox.* */
function localKeys(){const out=[];for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.startsWith(PFX)){const v=localStorage.getItem(k)||'';out.push({key:k,bytes:new Blob([v]).size})}}return out.sort((a,b)=>a.key.localeCompare(b.key))}
function exportLocal(){const o={};localKeys().forEach(({key})=>{o[key]=localStorage.getItem(key)});
 const blob=new Blob([JSON.stringify({exported_at:new Date().toISOString(),keys:o},null,2)],{type:'application/json'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='nox-local-data.json';document.body.append(a);a.click();
 setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000)}
function clearLocal(){localKeys().forEach(({key})=>localStorage.removeItem(key));paint()}

/* «забыть всё»: отсчёт 30 с, отмена в любой момент; удаляет только nox.* */
let timer=null;
function forgetAll(onTick){return new Promise((res)=>{
 let left=30;
 const tick=()=>{
  if(left<=0){clearInterval(timer);timer=null;clearLocal();if(onTick)onTick(0);res('done');return}
  if(onTick)onTick(left);left--};
 timer=setInterval(tick,1000);tick();
 forgetAll.cancel=()=>{clearInterval(timer);timer=null;if(onTick)onTick(-1);res('cancelled')}})}
forgetAll.cancel=()=>{};

/* раздел «Приватность» внутри настроек: строит DOM без innerHTML */
function render(host){
 host.replaceChildren();
 const h=document.createElement('h3');h.textContent='Приватность';host.append(h);
 const note=document.createElement('p');note.className='ifn';note.textContent='Согласия хранятся в этом браузере. Текст, голос и камера без согласия не используются.';host.append(note);
 Object.keys(KINDS).forEach(k=>{
  const row=document.createElement('div');row.className='h9-row';
  const lab=document.createElement('span');lab.textContent=KINDS[k].title+': '+(getConsent(k)?'разрешено':'не разрешено');
  const b=document.createElement('button');b.type='button';
  b.textContent=getConsent(k)?'Отозвать':'Разрешить…';
  b.onclick=async()=>{if(getConsent(k)){consent.revoke(k);render(host);return}await consent(k);render(host)};
  row.append(lab,b);host.append(row)});
 const list=document.createElement('div');list.className='h9-local';
 const keys=localKeys();
 const total=keys.reduce((s,x)=>s+x.bytes,0);
 const sum=document.createElement('p');sum.className='ifn';sum.textContent='Локальные данные NOX: '+keys.length+' ключей, '+total+' байт. Другие ключи браузера не трогаются.';
 const ul=document.createElement('ul');keys.forEach(x=>{const li=document.createElement('li');li.textContent=x.key+' — '+x.bytes+' байт';ul.append(li)});
 list.append(sum,ul);host.append(list);
 const ex=document.createElement('button');ex.type='button';ex.textContent='Экспортировать JSON';ex.onclick=exportLocal;host.append(ex);
 const cl=document.createElement('div');cl.className='h9-clear';
 const lbl=document.createElement('label');lbl.textContent='Для очистки введите УДАЛИТЬ';
 const inp=document.createElement('input');inp.type='text';inp.autocomplete='off';inp.id='h9-del-word';lbl.htmlFor='h9-del-word';
 const go=document.createElement('button');go.type='button';go.textContent='Очистить nox.*';go.disabled=true;
 inp.oninput=()=>{go.disabled=inp.value!=='УДАЛИТЬ'};
 go.onclick=()=>{if(inp.value!=='УДАЛИТЬ')return;clearLocal();render(host)};
 cl.append(lbl,inp,go);host.append(cl);
 const fg=document.createElement('div');fg.className='h9-forget';
 const fb=document.createElement('button');fb.type='button';fb.textContent='Забыть всё (30 с, с отменой)';
 const cancel=document.createElement('button');cancel.type='button';cancel.textContent='Отменить';cancel.hidden=true;
 const status=document.createElement('p');status.className='ifn';status.setAttribute('role','status');
 fb.onclick=()=>{fb.disabled=true;cancel.hidden=false;forgetAll(left=>{if(left<0){status.textContent='Отменено.';fb.disabled=false;cancel.hidden=true;return}
   if(left<=0){status.textContent='Локальные данные nox.* удалены.';fb.disabled=false;cancel.hidden=true;render(host);return}
   status.textContent='Удаление через '+left+' с. Нажмите «Отменить», чтобы остановить.'})};
 cancel.onclick=()=>forgetAll.cancel();
 fg.append(fb,cancel,status);host.append(fg);
}

window.NOXx=window.NOXx||{};
window.NOXx.consent=consent;
window.NOXx.led=led;
window.NOXx.privacy={render,exportLocal,clearLocal,localKeys,forgetAll,kinds:Object.keys(KINDS)};
})();
