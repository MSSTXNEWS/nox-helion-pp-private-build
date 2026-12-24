/* H05 · инструменты чата: поиск по этому чату (MiniSearch), черновик в поле, экспорт MD/JSON, действия над репликой, вложения (HOLD без сервера).
   Файл: citadel/x/h05-tools.js. Загружается из h05-main.js. Текст выводится только через textContent; innerHTML не используется.
   Не сделано здесь: поиск по всем чатам, экспорт PDF, вложения с отправкой (NOXbus.upload не вызывается), голос, ветки и сравнение. */
(()=>{
'use strict';
const H=window.NOXh05=window.NOXh05||{};
const VENDOR=H.vendorBase||'vendor/';
const DRAFT_KEY='h05.draft.reso';
const MAX_FILE=25*1024*1024;
const MAX_FILES=10;
const ATT=[];
let hits=[],pos=-1;

function el(tag,cls,text){
 const e=document.createElement(tag);
 if(cls)e.className=cls;
 if(text!=null)e.textContent=text;
 return e;
}
function loadScript(src){
 if(document.querySelector('script[data-h05-src="'+src+'"]'))return;
 const s=document.createElement('script');
 s.src=src;s.async=true;s.dataset.h05Src=src;
 document.head.appendChild(s);
}
loadScript(VENDOR+'minisearch/minisearch.js');

function logEl(){return document.getElementById('log')}
function inputEl(){return document.querySelector('#reso form.ask input')}
function say(text){if(H.note)H.note(text,'h05-hold')}

/* ---------- черновик: хранится локально в этом браузере, не отправляется ---------- */
function loadDraft(){
 const i=inputEl();
 if(!i||i.value)return;
 try{const v=localStorage.getItem(DRAFT_KEY);if(v)i.value=v}catch(e){}
}
function saveDraft(){
 const i=inputEl();
 if(!i)return;
 try{
  if(i.value.trim())localStorage.setItem(DRAFT_KEY,i.value);
  else localStorage.removeItem(DRAFT_KEY);
 }catch(e){}
}
function clearDraft(){
 try{localStorage.removeItem(DRAFT_KEY)}catch(e){}
}
document.addEventListener('input',e=>{
 if(e.target&&e.target.matches&&e.target.matches('#reso form.ask input'))saveDraft();
});

/* ---------- поиск по этому чату ---------- */
function clearHits(){
 document.querySelectorAll('#log .h05-hit').forEach(n=>n.classList.remove('h05-hit'));
 hits=[];pos=-1;
}
function focusHit(i){
 if(!hits.length)return;
 pos=(i+hits.length)%hits.length;
 hits.forEach(n=>n.classList.remove('h05-hit'));
 const n=hits[pos];
 n.classList.add('h05-hit');
 n.scrollIntoView({block:'center',behavior:'smooth'});
 const c=document.querySelector('#reso .h05-count');
 if(c)c.textContent=(pos+1)+' из '+hits.length;
}
function runSearch(q){
 clearHits();
 const c=document.querySelector('#reso .h05-count');
 const v=String(q||'').trim();
 if(!v){if(c)c.textContent='';return}
 const turns=H.getTurns?H.getTurns():[];
 let ids=[];
 const MS=window.MiniSearch;
 if(MS){
  const ix=new MS({fields:['text'],storeFields:['id'],searchOptions:{prefix:true,fuzzy:0.15}});
  ix.addAll(turns.map((t,i)=>({id:i,text:t.content})));
  ids=ix.search(v).map(r=>r.id).sort((a,b)=>a-b);
 }else{
  const low=v.toLowerCase();
  turns.forEach((t,i)=>{if(t.content.toLowerCase().includes(low))ids.push(i)});
 }
 hits=ids.map(i=>turns[i].el);
 if(!hits.length){if(c)c.textContent='нет совпадений';return}
 focusHit(0);
}

/* ---------- экспорт MD / JSON (PDF пока не подключён) ---------- */
function exportPdf(turns,stamp){
 const need=window.NOXneed;
 if(!need){say('PDF: загрузчик библиотек недоступен.');return}
 need('pdfmake/pdfmake.min.js').then(()=>need('pdfmake/vfs_fonts.js')).then(()=>{
  window.pdfMake.createPdf({content:[{text:'Чат NOX · '+stamp,style:'h'},...turns.flatMap(t=>[{text:t.role==='user'?'Вы':'NOX',bold:true,margin:[0,10,0,2]},{text:t.content}])],styles:{h:{fontSize:15,bold:true}}}).download('nox-chat-'+stamp+'.pdf');
  say('Экспорт PDF: реплик '+turns.length+'.');
 }).catch(()=>say('PDF: библиотека не загрузилась.'));
}
function exportChat(kind){
 const turns=H.getTurns?H.getTurns():[];
 if(!turns.length){say('В этом чате пока нет реплик для экспорта.');return}
 const stamp=new Date().toISOString().slice(0,16).replace(/[:T]/g,'-');
 if(kind==='pdf')return exportPdf(turns,stamp);
 let body,type,ext;
 if(kind==='md'){
  body='# Чат NOX · '+stamp+'\n\n'+turns.map(t=>(t.role==='user'?'**Вы:**':'**NOX:**')+'\n\n'+t.content).join('\n\n---\n\n')+'\n';
  type='text/markdown;charset=utf-8';ext='md';
 }else{
  body=JSON.stringify({
   exported_at:new Date().toISOString(),
   conversation_id:(H.getConv&&H.getConv())||null,
   messages:turns.map(t=>({role:t.role,content:t.content}))
  },null,2);
  type='application/json;charset=utf-8';ext='json';
 }
 const url=URL.createObjectURL(new Blob([body],{type}));
 const a=document.createElement('a');
 a.href=url;a.download='nox-chat-'+stamp+'.'+ext;
 document.body.appendChild(a);
 a.click();
 a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),1000);
 say('Экспорт '+ext.toUpperCase()+': реплик '+turns.length+'.');
}

/* ---------- действия над репликой ---------- */
function copyText(text){
 const t=String(text||'');
 if(!navigator.clipboard||!navigator.clipboard.writeText){say('Буфер обмена недоступен в этом браузере.');return}
 navigator.clipboard.writeText(t).then(()=>say('Скопировано.'),()=>say('Не удалось скопировать: нет доступа к буферу.'));
}
function putInInput(text,prefix){
 const i=inputEl();
 if(!i)return;
 i.value=(prefix||'')+String(text||'');
 i.focus();
 saveDraft();
}
function actBar(msg,items){
 if(msg.querySelector('.h05-acts'))return;
 const bar=el('div','h05-acts');
 items.forEach(([label,fn,aria])=>{
  const b=el('button','',label);
  b.type='button';
  if(aria)b.setAttribute('aria-label',aria);
  b.dataset.h5=fn;
  bar.appendChild(b);
 });
 msg.appendChild(bar);
}
/* кнопки без собственных обработчиков: работают и после смены диалога или перезагрузки (делегирование в h05-more.js) */
H.afterAnswer=(ai,buf,state)=>{
 const raw=ai.dataset.raw!=null?ai.dataset.raw:String(buf||'');
 const items=[['↻ Ещё раз','again','Повторить ответ']];
 if(raw){
  items.unshift(['Копировать','copy','Копировать ответ'],['Цитата','quote','Вставить ответ в поле как цитату']);
  items.push(['Ветка','branch','Новая ветка от этого ответа'],['Слух','speak','Прочитать вслух'],['В заметку','note','Добавить в блокнот']);
  if(state==='STOPPED')items.push(['Продолжить','cont','Продолжить прерванный ответ']);
  const v=JSON.parse(ai.dataset.vars||'[]');
  if(v.length)items.push(['‹ Вариант '+(v.length+1)+'/'+(v.length+1),'var','Показать другой вариант'],['Сравнить','diff','Сравнить варианты']);
 }
 actBar(ai,items);
};
H.afterUser=me=>{
 actBar(me,[
  ['Копировать','copy','Копировать сообщение'],
  ['Правка','edit','Изменить и отправить веткой'],
  ['Ветка','branch','Новая ветка от этого сообщения']
 ]);
};
H.put=putInInput;
H.copy=copyText;

/* ---------- вложения: только интерфейс, отправка заблокирована (HOLD) ---------- */
let chipsEl=null;
function renderChips(){
 if(!chipsEl)return;
 chipsEl.textContent='';
 ATT.forEach((f,idx)=>{
  const c=el('span','h05-chip',f.name+' · '+Math.round(f.size/1024)+' КБ');
  if(f.thumb){const im=el('img','h05-thumb');im.src=f.thumb;im.alt='';c.prepend(im)}
  const x=el('button','',String.fromCharCode(0x00d7));
  x.type='button';
  x.setAttribute('aria-label','Убрать файл '+f.name);
  x.addEventListener('click',()=>{ATT.splice(idx,1);renderChips()});
  c.appendChild(x);
  chipsEl.appendChild(c);
 });
 chipsEl.hidden=!ATT.length;
}
function addFiles(list){
 for(const f of list){
  if(ATT.length>=MAX_FILES){say('Не больше '+MAX_FILES+' файлов в одном сообщении.');break}
  if(f.size>MAX_FILE){say('Файл «'+f.name+'» больше 25 МБ и не добавлен.');continue}
  const rec={name:f.name||'вставка.png',size:f.size,type:f.type||'',file:f};
  ATT.push(rec);
  if(/^image\//.test(rec.type))shrink(rec);
 }
 renderChips();
}
/* фото до 2 МБ, длинная сторона 2048; перерисовка убирает EXIF. Ничего не отправляется. */
async function shrink(rec){
 try{
  const bm=await createImageBitmap(rec.file,{imageOrientation:'from-image'});
  const k=Math.min(1,2048/Math.max(bm.width,bm.height));
  const c=document.createElement('canvas');c.width=Math.round(bm.width*k);c.height=Math.round(bm.height*k);
  c.getContext('2d').drawImage(bm,0,0,c.width,c.height);bm.close();
  let q=.9,b;do{b=await new Promise(r=>c.toBlob(r,'image/jpeg',q));q-=.15}while(b&&b.size>2*1024*1024&&q>.3);
  if(!b)return;
  rec.file=b;rec.size=b.size;rec.type='image/jpeg';rec.thumb=URL.createObjectURL(b);
  if(ATT.includes(rec))renderChips();
 }catch(e){}
}

/* ---------- монтирование панели ---------- */
function mount(){
 const log=logEl();
 const col=log&&log.closest('.col');
 if(!log||!col||col.querySelector('.h05-tools'))return !!(col&&col.querySelector('.h05-tools'));
 if(!col.querySelector('.h05-head'))return false;
 const bar=el('div','h05-tools');
 const search=el('input','');
 search.type='search';
 search.placeholder='Поиск по этому чату';
 search.setAttribute('aria-label','Поиск по этому чату');
 const count=el('span','h05-count','');
 const prev=el('button','','↑');
 prev.type='button';prev.setAttribute('aria-label','Предыдущее совпадение');
 const next=el('button','','↓');
 next.type='button';next.setAttribute('aria-label','Следующее совпадение');
 const mdBtn=el('button','','Экспорт MD');
 mdBtn.type='button';
 const jsBtn=el('button','','Экспорт JSON');
 jsBtn.type='button';
 const attBtn=el('button','','+ Файл');
 attBtn.type='button';attBtn.setAttribute('aria-label','Прикрепить файл');
 const file=el('input','');
 file.type='file';file.multiple=true;file.hidden=true;
 file.setAttribute('aria-hidden','true');
 const pdfBtn=el('button','','Экспорт PDF');
 pdfBtn.type='button';pdfBtn.addEventListener('click',()=>exportChat('pdf'));
 const camBtn=el('button','','Камера');
 camBtn.type='button';
 const cam=el('input','');
 cam.type='file';cam.accept='image/*';cam.setAttribute('capture','environment');cam.hidden=true;
 camBtn.addEventListener('click',()=>cam.click());
 cam.addEventListener('change',()=>{addFiles(cam.files||[]);cam.value=''});
 bar.append(search,count,prev,next,mdBtn,jsBtn,pdfBtn,attBtn,camBtn,file,cam);
 /* вставка из буфера и перетаскивание в колонку чата */
 col.addEventListener('paste',e=>{const f=[...(e.clipboardData?.files||[])];if(f.length){e.preventDefault();addFiles(f)}});
 col.addEventListener('dragover',e=>{if(e.dataTransfer?.types.includes('Files'))e.preventDefault()});
 col.addEventListener('drop',e=>{const f=[...(e.dataTransfer?.files||[])];if(f.length){e.preventDefault();addFiles(f)}});
 chipsEl=el('div','h05-chips');
 chipsEl.hidden=true;
 log.before(bar);
 log.before(chipsEl);

 let qt=0;
 search.addEventListener('input',()=>{clearTimeout(qt);qt=setTimeout(()=>runSearch(search.value),120)});
 search.addEventListener('keydown',e=>{
  if(e.key==='Enter'){e.preventDefault();focusHit(pos+(e.shiftKey?-1:1))}
  if(e.key==='Escape'){search.value='';runSearch('')}
 });
 prev.addEventListener('click',()=>focusHit(pos-1));
 next.addEventListener('click',()=>focusHit(pos+1));
 mdBtn.addEventListener('click',()=>exportChat('md'));
 jsBtn.addEventListener('click',()=>exportChat('json'));
 attBtn.addEventListener('click',()=>file.click());
 file.addEventListener('change',()=>{addFiles(file.files||[]);file.value=''});

 /* отправка с вложениями блокируется: сервер загрузки не подключён, текст не уходит, файлы остаются в списке */
 if(H.send&&!H.send._h05tools){
  const orig=H.send;
  const wrapped=function(text,opt){
   if(ATT.length){
    say('Вложения не отправлены: загрузка файлов на сервер не подключена (HOLD). Уберите файлы или дождитесь связи.');
    return false;
   }
   const ok=orig.call(this,text,opt);
   if(ok)clearDraft();
   return ok;
  };
  wrapped._h05tools=true;
  H.send=wrapped;
 }
 loadDraft();
 return true;
}
let tries=0;
function start(){
 if(mount())return;
 if(++tries<60)setTimeout(start,100);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>setTimeout(start,0));
else setTimeout(start,0);
H.tools={runSearch,exportChat,addFiles,attachments:()=>ATT.slice()};
})();
