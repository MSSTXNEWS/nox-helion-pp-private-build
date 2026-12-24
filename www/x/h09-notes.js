/* H09 · Заметки (R3-133, R1-INFO-02). Список, поиск, редактор, удаление с отменой 10 с.
   Хранение: только в этом браузере, ключ nox.notes.v1. Сервер: NOXbus notes.list / notes.save — пока маршрут на HOLD,
   поэтому страница честно пишет «Нет данных сервера» и не отправляет ничего. Текст пишется только через textContent. */
(()=>{
'use strict';
window.NOXx=window.NOXx||{};
const KEY='nox.notes.v1';
const load=()=>{try{const v=JSON.parse(localStorage.getItem(KEY));return Array.isArray(v)?v:[]}catch(e){return[]}};
const store=v=>{try{localStorage.setItem(KEY,JSON.stringify(v));return true}catch(e){return false}};
const uid=()=>'n-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,7);
const hm=t=>new Date(t).toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
const el=(t,a={},...kids)=>{const n=document.createElement(t);for(const[k,v]of Object.entries(a)){if(k==='text')n.textContent=v;else if(k==='class')n.className=v;else n.setAttribute(k,v)}for(const k of kids)if(k!=null)n.append(k);return n};

function render(host){
 if(!host)return;
 host.replaceChildren();
 let notes=load(),cur=null,undo=null,undoTimer=null;
 const sec=el('section',{class:'h9-sec h9-notes'});
 const status=el('p',{class:'ifn',text:'Загружаю…'});
 const search=el('input',{type:'search',placeholder:'Поиск по заметкам','aria-label':'Поиск по заметкам'});
 const list=el('ul',{class:'h9-note-list','aria-label':'Список заметок'});
 const title=el('input',{type:'text',placeholder:'Заголовок','aria-label':'Заголовок заметки'});
 const text=el('textarea',{placeholder:'Текст заметки','aria-label':'Текст заметки',rows:'8'});
 const meta=el('p',{class:'ifn'});
 const bNew=el('button',{type:'button',text:'Новая'});
 const bSave=el('button',{type:'button',text:'Сохранить'});
 const bDel=el('button',{type:'button',text:'Удалить'});
 const bUndo=el('button',{type:'button',text:'Отменить удаление',hidden:''});
 const editor=el('div',{class:'h9-note-edit'},title,text,meta,el('div',{class:'h9-row'},bNew,bSave,bDel,bUndo));

 const persist=()=>{const ok=store(notes);status.textContent=ok?'Хранится в этом браузере. Сервер NOX пока не подключён — заметки на сервер не отправляются.':'Не удалось записать в хранилище браузера: Нет данных';return ok};
 const paint=()=>{const q=search.value.trim().toLowerCase();list.replaceChildren();
  const shown=notes.filter(n=>!q||(n.title+' '+n.text).toLowerCase().includes(q));
  if(!shown.length){list.append(el('li',{class:'ifn',text:notes.length?'Ничего не найдено':'Заметок пока нет'}))}
  shown.forEach(n=>{const b=el('button',{type:'button','aria-pressed':String(cur===n.id)});
   b.append(el('strong',{text:n.title||'Без заголовка'}),el('small',{text:' · '+hm(n.at)}));
   b.onclick=()=>open(n.id);list.append(el('li',{},b))})};
 const open=id=>{cur=id;const n=notes.find(x=>x.id===id);if(!n){title.value='';text.value='';meta.textContent='';paint();return}
  title.value=n.title;text.value=n.text;meta.textContent='Изменено: '+hm(n.at);paint()};
 const fresh=()=>{const n={id:uid(),title:'',text:'',at:Date.now()};notes.unshift(n);persist();cur=n.id;open(n.id);title.focus()};
 bNew.onclick=fresh;
 bSave.onclick=()=>{let n=notes.find(x=>x.id===cur);if(!n){n={id:uid(),title:'',text:'',at:0};notes.unshift(n);cur=n.id}
  n.title=title.value.trim().slice(0,200);n.text=text.value.slice(0,20000);n.at=Date.now();persist();open(n.id)};
 bDel.onclick=()=>{const i=notes.findIndex(x=>x.id===cur);if(i<0)return;undo={n:notes[i],i};notes.splice(i,1);persist();cur=null;open(null);
  bUndo.hidden=false;clearTimeout(undoTimer);undoTimer=setTimeout(()=>{undo=null;bUndo.hidden=true},10000);status.textContent='Заметка удалена. Отмена — 10 секунд.'};
 bUndo.onclick=()=>{if(!undo)return;notes.splice(Math.min(undo.i,notes.length),0,undo.n);undo=null;clearTimeout(undoTimer);bUndo.hidden=true;persist();open(notes[0]?.id||null);paint()};
 search.oninput=paint;

 /* сервер: один запрос при открытии; HOLD или ошибка — только строка с причиной */
 sec.append(el('h3',{text:'Заметки'}),status,el('div',{class:'h9-row'},search),el('div',{class:'h9-notes-grid'},list,editor));
 host.append(sec);
 paint();persist();
 if(window.NOXbus){NOXbus.call('notes.list').then(r=>{if(r.state!=='ok'||!Array.isArray(r.data?.notes))status.textContent+=' Сервер: Нет данных ('+(r.reason||r.state)+').'})}
 else status.textContent+=' Шина не подключена.';
}

window.NOXx.notes={render};
})();
