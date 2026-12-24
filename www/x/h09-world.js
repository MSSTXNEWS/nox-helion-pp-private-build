/* H09 · Доска мира (R1-INFO-02, R3-133): узлы и связи на Drawflow (vendor/drawflow, локально, без новых адресов).
   Каждый узел получает постоянный id (sid) в данных; позиция и связи сохраняются по sid в nox.world.v1,
   поэтому переживают перезагрузку. Внутренние числовые id Drawflow не сохраняются. Текст пишется через textContent/escape. */
(()=>{
'use strict';
window.NOXx=window.NOXx||{};
const KEY='nox.world.v1';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const el=(t,a={},...kids)=>{const n=document.createElement(t);for(const[k,v]of Object.entries(a)){if(k==='text')n.textContent=v;else if(k==='class')n.className=v;else n.setAttribute(k,v)}for(const k of kids)if(k!=null)n.append(k);return n};
const sid=()=>'w-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,6);
const load=()=>{try{const v=JSON.parse(localStorage.getItem(KEY));return v&&Array.isArray(v.nodes)?{nodes:v.nodes,links:Array.isArray(v.links)?v.links:[]}:{nodes:[],links:[]}}catch(e){return{nodes:[],links:[]}}};
const store=m=>{try{localStorage.setItem(KEY,JSON.stringify(m));return true}catch(e){return false}};
const html=title=>`<input df-title aria-label="Название узла" value="${esc(title)}">`;

async function render(host){
 if(!host)return;
 host.replaceChildren();
 const sec=el('section',{class:'h9-sec h9-world'});
 const status=el('p',{class:'ifn',text:'Загружаю доску…'});
 const name=el('input',{type:'text',placeholder:'Название узла','aria-label':'Название нового узла'});
 const bAdd=el('button',{type:'button',text:'Добавить узел'});
 const bDel=el('button',{type:'button',text:'Удалить выбранный'});
 const bClr=el('button',{type:'button',text:'Очистить доску'});
 const canvas=el('div',{class:'h9-board','aria-label':'Доска мира: перетаскивайте узлы, соединяйте точки по краям'});
 const hint=el('p',{class:'ifn',text:'Перетаскивайте узлы; связь — тяните от точки справа к точке слева. Связь удаляется кликом по ней.'});
 sec.append(el('h3',{text:'Доска мира'}),status,el('div',{class:'h9-row'},name,bAdd,bDel,bClr),canvas,hint);
 host.append(sec);

 try{await window.NOXneed('drawflow/drawflow.min.css','drawflow/drawflow.min.js')}catch(e){status.textContent='Нет данных: модуль доски не загрузился.';return}
 if(typeof window.Drawflow!=='function'){status.textContent='Нет данных: модуль доски не найден.';return}

 const ed=new Drawflow(canvas);ed.reroute=false;ed.start();
 let model=load(),sel=null,loading=false;
 const dfId=new Map();/* sid -> числовой id Drawflow на текущем холсте */

 /* читаем текущее состояние холста обратно в модель (по sid) */
 const snapshot=()=>{const H=ed.export().drawflow.Home.data;const nodes=[],idToSid=new Map();
  Object.values(H).forEach(n=>{const s=n.data?.sid;if(!s)return;idToSid.set(String(n.id),s);nodes.push({sid:s,title:String(n.data.title||''),x:Math.round(n.pos_x),y:Math.round(n.pos_y)})});
  const links=[];Object.values(H).forEach(n=>{const from=idToSid.get(String(n.id));(n.outputs?.output_1?.connections||[]).forEach(c=>{const to=idToSid.get(String(c.node));if(from&&to)links.push({a:from,b:to})})});
  return{nodes,links}};
 const persist=()=>{if(loading)return;model=snapshot();const ok=store(model);status.textContent=ok?'Хранится в этом браузере: '+model.nodes.length+' узл., '+model.links.length+' связ.':'Не удалось записать в хранилище браузера: Нет данных'};

 /* строим холст из модели; числовые id сопоставляем по sid */
 const build=()=>{loading=true;try{ed.clear();dfId.clear();
  model.nodes.forEach(n=>ed.addNode('board',1,1,n.x||40,n.y||40,'board',{sid:n.sid,title:n.title},html(n.title)));
  const H=ed.export().drawflow.Home.data;Object.values(H).forEach(n=>{if(n.data?.sid)dfId.set(n.data.sid,String(n.id))});
  model.links.forEach(l=>{const a=dfId.get(l.a),b=dfId.get(l.b);if(a&&b)ed.addConnection(a,b,'output_1','input_1')});
 }finally{loading=false}persist()};

 ed.on('nodeCreated',persist);ed.on('nodeRemoved',persist);ed.on('nodeMoved',persist);
 ed.on('connectionCreated',persist);ed.on('connectionRemoved',persist);
 ed.on('nodeDataChanged',persist);
 ed.on('nodeSelected',id=>sel=id);ed.on('nodeUnselected',()=>setTimeout(()=>{sel=null},200));

 const addNode=t=>{const title=String(t||'').trim().slice(0,80)||'Узел';const n={sid:sid(),title,x:40+(model.nodes.length%4)*200,y:40+Math.floor(model.nodes.length/4)*120};
  model.nodes.push(n);build();return n};
 bAdd.onclick=()=>{addNode(name.value);name.value='';name.focus()};
 name.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();bAdd.click()}};
 bDel.onclick=()=>{if(!sel){status.textContent='Сначала выберите узел кликом.';return}ed.removeNodeId('node-'+sel);sel=null};
 bClr.onclick=()=>{if(!model.nodes.length)return;if(!window.NOXconfirmWipe){status.textContent='Очистка недоступна: нет окна подтверждения';return}
  window.NOXconfirmWipe('Доска мира',()=>{model={nodes:[],links:[]};build()})};

 build();
}

window.NOXx.world={render};
})();
