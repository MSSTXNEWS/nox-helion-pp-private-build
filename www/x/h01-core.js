/* h01-core.js — основа интерфейса (владелец H01). Только textContent, без innerHTML. */
(()=>{
'use strict';
const NOXx=window.NOXx=window.NOXx||{};
const TEXT={empty:'Пока пусто',loading:'Загрузка…',error:'Ошибка',offline:'Нет связи с сервером',hold:'Функция не подключена',success:'Готово',['no-data']:'Нет данных',permission:'Нужен вход: откройте страницу с ?token=, как обычный веб'};
const RETRY=new Set(['error','offline','no-data']);

/* Семь состояний (+permission). Текст всегда через textContent, роль status. */
NOXx.state=(el,kind,opts={})=>{
  if(!el)return;
  clearTimeout(el._noxT);
  el.replaceChildren();
  el.setAttribute('role','status');
  el.dataset.noxState=kind;
  const p=document.createElement('p');p.className='nox-state';
  p.textContent=TEXT[kind]||TEXT.error;
  el.append(p);
  if(opts.text){const s=document.createElement('small');s.textContent=opts.text;el.append(s)}
  if(RETRY.has(kind)&&opts.retry){
    const b=document.createElement('button');b.type='button';b.className='nox-retry';b.textContent='Повторить';
    b.onclick=()=>opts.retry();el.append(b);
  }
  if(kind==='loading'){
    /* «loading» дольше 6 секунд переходит в «Нет данных» с кнопкой «Повторить» */
    el._noxT=setTimeout(()=>NOXx.state(el,'no-data',{text:'Сервер не ответил за 6 секунд',retry:opts.retry}),6000);
  }
};

/* Конверт NOXbus.call/turn -> разметка или данные. render(data) вызывается только при ok. */
NOXx.fromEnvelope=(el,env,render)=>{
  if(!env){NOXx.state(el,'error',{text:'пустой ответ'});return}
  if(env.state==='ok'&&env.data!=null){NOXx.state(el,'success');el.replaceChildren();render(env.data);return}
  const map={hold:'hold',auth:'permission',offline:'offline',error:'error','no-data':'no-data'};
  NOXx.state(el,map[env.state]||'no-data',{text:env.reason||''});
};

/* Нижний лист. H04 заменяет реализацию в x/h04-mobile.js; здесь — окно с текстом. */
NOXx.sheet=({title='',content='',snap='half'}={})=>{
  const wrap=document.createElement('div');wrap.className='nox-sheet-stub';wrap.dataset.snap=snap;wrap.setAttribute('role','dialog');
  const h=document.createElement('h3');h.textContent=title;
  const c=document.createElement('div');if(typeof content==='string')c.textContent=content;else if(content instanceof Node)c.append(content);
  const x=document.createElement('button');x.type='button';x.textContent='Закрыть';x.onclick=()=>wrap.remove();
  wrap.append(h,c,x);document.body.append(wrap);return wrap;
};

/* Общий реестр действий (Ctrl+K читает его; H02 реализует поиск). */
NOXx.actions=NOXx.actions||new Map();
NOXx.action=(def)=>{
  if(!def||!def.id||!def.title)return null;
  NOXx.actions.set(def.id,def);
  window.dispatchEvent(new CustomEvent('nox:actions-changed',{detail:{id:def.id}}));
  return def;
};

/* Один слой сообщений на всё приложение. */
NOXx.toast=(text)=>{
  let box=document.getElementById('nox-toasts');
  if(!box){box=document.createElement('div');box.id='nox-toasts';box.setAttribute('role','status');document.body.append(box)}
  box.replaceChildren();
  const t=document.createElement('button');t.type='button';t.className='nox-toast';t.textContent=String(text);
  t.onclick=()=>t.remove();box.append(t);
  clearTimeout(box._t);box._t=setTimeout(()=>box.replaceChildren(),6000);
};

/* Заглушка: движение (H10) подключит реальную реализацию в x/h10-main.js. Пока элемент не анимируется. */
NOXx.live=(el)=>el;
NOXx.chatBusy=false;
})();
