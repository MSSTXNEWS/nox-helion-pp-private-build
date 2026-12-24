/* H06 · единый каркас студий (ref21–ref24). Владелец: H06.
   Что делает: помечает окно студии классом h06-frame, добавляет блок «Спросить» в правую панель
   и отправляет его через window.NOXbus., ...). Если возможности нет — показывает HOLD с причиной.
   Тексты пользователя вставляются только через textContent. */
(()=>{
const sh=document.getElementById('sheet');
if(!sh)return;

const reasonOf=r=>r&&r.reason?String(r.reason):'функция не подключена';

function ask(box,side,name){
  if(side.querySelector(':scope>.h06-ask')||box.querySelector('.h7-ai')||['Игры','Сайты','Мобильные приложения'].includes(name))return;
  const wrap=document.createElement('section');
  wrap.className='h06-ask';
  const lab=document.createElement('label');
  lab.textContent='Спросить';
  const ta=document.createElement('textarea');
  ta.setAttribute('aria-label','Вопрос для ИИ');
  lab.appendChild(ta);
  const btn=document.createElement('button');
  btn.type='button';
  btn.textContent='Спросить';
  const why=document.createElement('p');
  why.className='h06-why';
  why.setAttribute('role','status');
  const out=document.createElement('p');
  out.style.whiteSpace='pre-wrap';
  wrap.append(lab,btn,why,out);
  side.append(wrap);
  btn.addEventListener('click',e=>{
    e.stopPropagation();
    const text=ta.value.trim();
    if(!text){why.textContent='Введите вопрос';return;}
    const bus=window.NOXbus;
    if(!bus||typeof bus.turn!=='function'||typeof bus.can!=='function'){
      why.textContent='HOLD: шина NOXbus не загружена';return;
    }
    const cap=bus.can('chat.turn');
    if(!cap||cap.state!=='ok'){
      why.textContent='HOLD: '+((cap&&cap.reason)||'сервер не подтвердил функцию');return;
    }
    why.textContent='';out.textContent='';btn.disabled=true;
    const r=bus.turn({conversationId:'studio-'+name,messages:[{role:'user',content:text}],context:{page:'studio',studio_id:name}},f=>{
      if(f&&f.type==='text'&&typeof f.delta==='string')out.textContent+=f.delta;
    });
    r.done.then(env=>{btn.disabled=false;if(!env||env.state!=='ok')why.textContent=(env&&env.reason)||'Ответа нет';});
  });
}

function run(){
  if(sh.hidden)return;
  const box=sh.querySelector('.box');
  if(!box)return;
  const h=box.querySelector('header2 h2'),body=box.querySelector(':scope>.m2-st');
  if(!h||!body||!body.children.length)return;
  const name=h.textContent.trim();
  if(![...document.querySelectorAll('#studios .tl[data-t]')].some(t=>t.dataset.t===name))return;
  if(box.querySelector('.h06-ask'))return;
  /* правая панель появляется чуть позже: ждём её, иначе кладём блок в тело окна */
  const side=box.querySelector(':scope>.rf-side');
  if(side)ask(box,side,name);
  else if(!sh.classList.contains('rf-studio')||body.dataset.h6w)ask(box,body,name);
  else{body.dataset.h6w='1';setTimeout(run,700)}
}

let tm=0;
new MutationObserver(()=>{if(!tm)tm=setTimeout(()=>{tm=0;run()},250)})
  .observe(sh,{attributes:true,childList:true,subtree:true});
})();
