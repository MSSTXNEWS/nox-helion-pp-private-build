/* H08 · дашборд «Мостик»: плотная сетка модулей, пресеты, раскладка в localStorage, данные только из NOXbus.
   Цифр-примеров нет: без данных модуль показывает «Нет данных» с «Повторить». Владелец: H08. */
(()=>{
'use strict';
const KEY='nox.dash.layout';
const PRESETS={
  'Командир':['status','changes','ring','kill','trust','memory'],
  'Дозор':['status','routes','events','processes','trust'],
  'Обучение':['training','memory','self','changes']
};
const MODULES={
  status:{t:'Статус служб',c:'status.get'},
  changes:{t:'Что изменилось',c:'changes.get'},
  activity:{t:'Последний запуск',c:'activity.get'},
  routes:{t:'Маршруты',c:'health.routes'},
  processes:{t:'Процессы',c:'system.processes'},
  training:{t:'Обучение',c:'training.status'},
  memory:{t:'Что я о тебе знаю',c:'memory.facts'},
  self:{t:'Самомодель: что я не вижу',c:'self.get'},
  ring:{t:'Центральный прибор',c:'status.get'},
  events:{t:'События',c:'activity.get'},
  kill:{t:'Kill-switch',c:null},
  trust:{t:'Подтверждения и журнал',c:null}
};
const H=window.NOXh8;
if(!H){console.warn('H08: x/h08-trust.js не загружен');return;}
const el=H.el;

function loadLayout(){try{const v=JSON.parse(localStorage.getItem(KEY)||'null');if(v&&Array.isArray(v.order))return v}catch(e){}return{order:PRESETS['Командир'],preset:'Командир'}}
function saveLayout(v){try{localStorage.setItem(KEY,JSON.stringify(v))}catch(e){}}

function renderRows(node,rows){
  node.textContent='';const ul=el('ul',{class:'h8-rows'});
  rows.forEach(r=>ul.append(el('li',{},el('span',{},String(r[0])),el('b',{},String(r[1])))));node.append(ul);
}
/* Рендер конкретного модуля по данным. Нет поля — не придумываем, пишем «Нет данных». */
const RENDER={
  status:(d,n)=>{const items=d.services||d.items||[];renderRows(n,Array.isArray(items)?items.map(x=>[x.name||'служба',x.state||x.status||'Нет данных']):Object.entries(d).slice(0,12).map(([k,v])=>[k,typeof v==='object'?'Нет данных':String(v)]))},
  changes:(d,n)=>{const arr=Array.isArray(d)?d:(d.items||[]);const cards=arr.slice(0,4);n.textContent='';
    if(!cards.length){n.append(el('p',{role:'status'},'Нет данных'));return}
    cards.forEach(c=>n.append(el('div',{class:'h8-kpi'},el('small',{},String(c.label||'')),el('b',{},String(c.value??'Нет данных')),el('small',{},String(c.when||'')))))},
  activity:(d,n)=>{const arr=Array.isArray(d)?d:(d.items||[]);renderRows(n,arr.slice(0,8).map(x=>[x.time||'',x.text||x.title||'Нет данных']))},
  routes:(d,n)=>{const arr=Array.isArray(d)?d:(d.routes||d.items||[]);renderRows(n,arr.map(x=>[x.route||x.name||'маршрут',x.state||x.status||'Нет данных']))},
  processes:(d,n)=>{const arr=Array.isArray(d)?d:(d.items||[]);renderRows(n,arr.slice(0,10).map(x=>[x.name||'процесс',x.cpu!=null?x.cpu+'%':'Нет данных']))},
  training:(d,n)=>renderRows(n,Object.entries(d||{}).slice(0,10).map(([k,v])=>[k,typeof v==='object'?'Нет данных':String(v)])),
  memory:(d,n)=>{const arr=Array.isArray(d)?d:(d.facts||d.items||[]);n.textContent='';
    if(!arr.length){n.append(el('p',{role:'status'},'Нет данных'));return}
    const t=el('table',{},el('thead',{},el('tr',{},el('th',{},'Факт'),el('th',{},'Источник'))),el('tbody'));
    arr.slice(0,50).forEach(f=>t.querySelector('tbody').append(el('tr',{},el('td',{},String(f.text||f.fact||'')),el('td',{},String(f.source||'Нет данных')))));n.append(t)},
  self:(d,n)=>{const miss=d.not_visible||d.unavailable||[];renderRows(n,[['Состояние',d.state||'Нет данных'],['Чего не вижу',miss.length?miss.join(', '):'Нет данных']])},
  ring:(d,n)=>{const v=Number(d.load);n.textContent='';if(!Number.isFinite(v)){n.append(el('p',{role:'status'},'Нет данных'));return}
    n.append(el('div',{class:'h8-ring',style:'--p:'+Math.max(0,Math.min(100,v))},el('b',{},v.toFixed(0)+'%')))},
  events:(d,n)=>RENDER.activity(d,n)
};

const cards=new Map();
function card(key){
  const m=MODULES[key];const c=el('section',{class:'h8-mod h8-s-'+key,'data-k':key,'data-ok':'0','aria-label':m.t});
  const head=el('div',{class:'h8-hd'},el('h3',{},m.t));const body=el('div',{class:'h8-body'});
  c.append(head,body);
  if(key==='kill'){
    const b=el('button',{type:'button',class:'h8-kill tap'},'STOP всего (удержать 1 с)');
    const bar=el('i',{class:'h8-holdbar'});b.append(bar);
    let t=null,st=0,raf=0;
    const tick=()=>{bar.style.width=Math.min(100,(Date.now()-st)/10).toFixed(0)+'%';if(Date.now()-st<1000)raf=requestAnimationFrame(tick)};
    const down=()=>{st=Date.now();tick();t=setTimeout(()=>{cancelAnimationFrame(raf);bar.style.width='0%';H.call&&window.NOXbus&&NOXbus.stop('*','all').then(e=>body.textContent=e.state==='ok'?'Остановлено':'STOP: '+(e.reason||e.state))},1000)};
    const up=()=>{clearTimeout(t);cancelAnimationFrame(raf);bar.style.width='0%'};
    b.addEventListener('pointerdown',down);['pointerup','pointerleave','pointercancel'].forEach(x=>b.addEventListener(x,up));
    if(!window.NOXbus)body.append(el('p',{role:'status'},'HOLD: шина не подключена'));
    body.append(b);
    return c;
  }
  if(key==='trust'){const h=el('p',{},'Очередь и журнал — ниже на странице.');body.append(h);return c}
  if(!m.c){body.append(el('p',{role:'status'},'HOLD: функция не описана'));return c}
  const load=()=>{
    c.dataset.ok='0';
    body.textContent='';body.append(el('p',{role:'status'},'Загрузка…'));
    H.call(m.c).then(env=>{
      body.textContent='';
      if(env.state!=='ok'||env.data==null){
        const txt={hold:'HOLD: '+(env.reason||'функция не подключена'),offline:'Нет связи с сервером',auth:'Нужен вход',error:'Ошибка: '+(env.reason||''),'no-data':'Нет данных'}[env.state]||'Нет данных';
        body.append(el('p',{role:'status'},txt));
        if(env.state!=='hold'){const r=el('button',{type:'button',class:'tap'},'Повторить');r.onclick=load;body.append(r)}
        return;
      }
      try{RENDER[key](env.data,body);c.dataset.ok='1'}catch(e){body.textContent='';body.append(el('p',{role:'status'},'Нет данных (неожиданная форма ответа)'))}
    });
  };
  c._load=load;
  return c;
}

function build(){
  if(document.getElementById('h8-dash'))return;
  const host=document.getElementById('dash')||document.querySelector('#main .wrap')||document.body;
  const sec=el('section',{id:'h8-dash',class:'h8-dash','aria-label':'Мостик'});
  const lay=loadLayout();
  const bar=el('div',{class:'h8-bar'});
  Object.keys(PRESETS).forEach(p=>{const b=el('button',{type:'button',class:'tap','data-preset':p,'aria-pressed':String(lay.preset===p)},p);
    b.onclick=()=>{saveLayout({order:PRESETS[p],preset:p});location.reload()};bar.append(b)});
  const reset=el('button',{type:'button',class:'tap'},'Сбросить раскладку');reset.onclick=()=>{try{localStorage.removeItem(KEY)}catch(e){}location.reload()};
  const kiosk=el('button',{type:'button',class:'tap','aria-pressed':'false'},'Киоск');kiosk.onclick=()=>{const on=sec.classList.toggle('h8-kiosk');kiosk.setAttribute('aria-pressed',String(on))};
  bar.append(reset,kiosk);
  const grid=el('div',{class:'h8-grid',role:'list'});
  const keys=lay.order.filter(k=>MODULES[k]);
  const all=keys.map(k=>{const c=card(k);c.setAttribute('role','listitem');grid.append(c);return c});
  /* Перестановка кнопками «выше/ниже» (доступна с клавиатуры). Порядок сохраняется в nox.dash.layout и переживает перезагрузку. */
  let gs=null;
  const swap=(c,dir)=>{if(gs){const its=gs.engine.nodes.slice().sort((a,b)=>a.y-b.y||a.x-b.x).map(n=>n.el);const me=c.closest('.grid-stack-item'),i=its.indexOf(me),o=its[i+dir];if(!o)return;const a={x:me.gridstackNode.x,y:me.gridstackNode.y},b={x:o.gridstackNode.x,y:o.gridstackNode.y};gs.update(me,b);gs.update(o,a);return}
    const nodes=[...grid.children];const i=nodes.indexOf(c);const j=i+dir;if(i<0||j<0||j>=nodes.length)return;
    if(dir<0)grid.insertBefore(c,nodes[j]);else grid.insertBefore(nodes[j],c);
    saveLayout({order:[...grid.children].map(n=>n.dataset.k),preset:'Своя'});
    const btn=c.querySelector('.h8-mv[data-dir="'+dir+'"]');if(btn)btn.focus();};
  all.forEach(c=>{const hd=c.querySelector('.h8-hd');const t=MODULES[c.dataset.k].t;
    const up=el('button',{type:'button',class:'h8-mv','data-dir':'-1','aria-label':'Выше: '+t},'↑');
    const dn=el('button',{type:'button',class:'h8-mv','data-dir':'1','aria-label':'Ниже: '+t},'↓');
    up.onclick=()=>swap(c,-1);dn.onclick=()=>swap(c,1);
    hd.append(el('span',{class:'h8-mvs'},up,dn));});
  sec.append(bar,grid);host.append(sec);
  /* компьютер: перетаскивание за заголовок и изменение размера — GridStack из vendor; на телефоне остаются кнопки ↑↓, чтобы не мешать прокрутке */
  if(matchMedia('(min-width:701px)').matches&&window.NOXneed)NOXneed('gridstack/gridstack.min.css','gridstack/gridstack-all.js').then(()=>{
    if(!window.GridStack)return;const pos=loadLayout().pos||{};
    grid.className='grid-stack';
    [...grid.children].forEach((c,i)=>{const k=c.dataset.k,p=pos[k]||{x:(i%3)*4,y:Math.floor(i/3)*3,w:4,h:3};
      const it=el('div',{class:'grid-stack-item','gs-x':String(p.x),'gs-y':String(p.y),'gs-w':String(p.w),'gs-h':String(p.h),'gs-id':k}),box=el('div',{class:'grid-stack-item-content'});
      box.append(c);it.append(box);grid.append(it)});
    gs=GridStack.init({cellHeight:80,margin:4,handle:'.h8-hd h3',float:false},grid);
    gs.on('change',()=>{const v=loadLayout();v.pos={};gs.engine.nodes.forEach(n=>v.pos[n.el.getAttribute('gs-id')]={x:n.x,y:n.y,w:n.w,h:n.h});saveLayout(v)});
  }).catch(e=>console.warn('H08: gridstack не загрузился',e));
  /* Раскладка переживает перезагрузку: порядок сохраняется при каждой смене пресета. Перетаскивание и размер через GridStack — когда H01 положит vendor/gridstack. */
  saveLayout({order:keys,preset:lay.preset||'Командир',pos:lay.pos});
  /* Опрос не более трёх запросов одновременно: модули стартуют через очередь H.call. */
  all.forEach(c=>c._load&&c._load());
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',build);else build();
})();
