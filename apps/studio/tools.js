/* Тонкие адаптеры к готовым движкам (vendor/, apps/): у каждой студии своё хранение. Своих рисовалок, таблиц, 3D и графов здесь нет. */
const V='../../vendor/',loaded={};
const js=u=>loaded[u]||=new Promise((ok,no)=>{const s=document.createElement('script');s.src=u;s.onload=ok;s.onerror=()=>no(new Error(u));document.head.append(s)});
const css=u=>{if(!document.querySelector(`link[href="${u}"]`)){const l=document.createElement('link');l.rel='stylesheet';l.href=u;document.head.prepend(l)}};
const get=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}},set=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}dispatchEvent(new CustomEvent('nx:state',{detail:k}))};
const h=(t,a={},...c)=>{const e=document.createElement(t);for(const k in a)k.startsWith('on')?e[k]=a[k]:e.setAttribute(k,a[k]);e.append(...c);return e};
const btn=(t,fn,a={})=>h('button',{type:'button',onclick:fn,...a},t);
const opts=(label,list)=>h('select',{'aria-label':label},...list.map(x=>h('option',{},x)));
const field=(ph,a={})=>h('input',{placeholder:ph,'aria-label':ph,...a});
const save=(name,data,type='text/plain')=>{h('a',{download:name,href:typeof data==='string'&&data.startsWith('data:')?data:URL.createObjectURL(new Blob([data],{type}))}).click()};
const file=(label,accept,fn)=>h('label',{class:'nx-file'},label,h('input',{type:'file',accept,onchange:e=>{e.target.files[0]&&fn(e.target.files[0]);e.target.value=''}}));
const tool=(icon,label,fn,cls='')=>btn(h('i',{style:`--i:url(icons/${icon}.svg)`,'aria-hidden':'true'}),fn,{class:'nx-ic '+cls,'aria-label':label,title:label});
const GL={'data-augmented-ui':'tl-clip br-clip border'};
function frame(el){const bar=h('div',{class:'nx-bar gl',...GL}),stage=h('div',{class:'nx-stage gl',...GL});el.append(bar,stage);return{bar,stage}}
const AMBER='#e8a254',INK='#f3e9dc',AXIS={color:'#a8927c'},SPLIT={lineStyle:{color:'#3a281c'}};
const chartIn=async el=>{await js(V+'echarts/echarts.min.js');const c=echarts.init(el);new ResizeObserver(()=>c.resize()).observe(el);return c};

/* litegraph.core не содержит готовых узлов — регистрируем минимальные поверх него; формулы считает mathjs */
let lgReady=false;
function lgTypes(math){if(lgReady)return;lgReady=true;
 const reg=(type,title,init,run)=>{function N(){init.call(this)}N.title=title;if(run)N.prototype.onExecute=run;LiteGraph.registerNodeType(type,N)};
 reg('nox/const','Число',function(){this.addOutput('n','number');this.properties={v:1};this.addWidget('number','значение',1,v=>this.properties.v=v,{property:'v',step:10})},function(){this.setOutputData(0,+this.properties.v)});
 reg('nox/op','Операция',function(){this.addInput('a','number');this.addInput('b','number');this.addOutput('=','number');this.properties={op:'+'};this.addWidget('combo','знак','+',v=>this.properties.op=v,{property:'op',values:['+','−','×','÷']})},function(){const a=this.getInputData(0)??0,b=this.getInputData(1)??0;this.setOutputData(0,{'+':a+b,'−':a-b,'×':a*b,'÷':b?a/b:undefined}[this.properties.op])});
 reg('nox/formula','Формула',function(){this.addInput('x','number');this.addOutput('y','number');this.properties={f:'x^2'};this.addWidget('text','f(x)','x^2',v=>this.properties.f=v,{property:'f'})},function(){try{this.setOutputData(0,+math.evaluate(this.properties.f,{x:this.getInputData(0)??0}))}catch{this.setOutputData(0,undefined)}});
 reg('nox/watch','Результат',function(){this.addInput('n',0);this.addWidget('text','=','Нет данных',()=>{},{})},function(){const v=this.getInputData(0);this.widgets[0].value=v==null?'Нет данных':String(typeof v==='number'?+v.toFixed(4):v)});
 reg('nox/step','Шаг процесса',function(){this.addInput('вход',0);this.addOutput('выход',0);this.addWidget('text','что','',()=>{},{});this.serialize_widgets=true});
}
/* общий узловой лист: LiteGraph + узел с названием и входом на каждый вид связи */
async function nodeBoard(el,s,k,kinds,seed,overview,overName){css(V+'litegraph/litegraph.css');await js(V+'litegraph/litegraph.core.min.js');itemType();const{bar,stage}=frame(el);const box=h('div',{class:'nx-lg'}),cv=h('canvas');box.append(cv);stage.append(box);
 const graph=new LGraph(),gc=lgCanvas(cv,graph,box);el.graph=graph;
 const free=n=>{for(const t of kinds)if(!(n.inputs||[]).some(i=>i.name===t&&i.link==null))n.addInput(t,'связь');n.size=[Math.max(200,n.size[0]),n.computeSize()[1]]};
 const api={item(title,x,y){const n=LiteGraph.createNode('nox/item');n.title=title;n.properties.kinds=kinds;n.pos=[x,y];graph.add(n);free(n);return n},link(a,b,kind){free(b);const i=b.inputs.findIndex(p=>p.name===kind&&p.link==null);a.connect(0,b,i<0?0:i);free(b)}};
 const key=k+'.lg',saved=get(key,null);if(saved)graph.configure(saved);else{seed(api,get(k,null));if(!graph._nodes.length)api.item('Первый узел',80,80)}
 let last='',tm;const store=()=>{const d=graph.serialize(),sig=JSON.stringify(d);if(sig!==last){last=sig;set(key,d)}};
 cv.addEventListener('pointerup',()=>setTimeout(store,60));cv.addEventListener('keyup',()=>setTimeout(store,60));document.addEventListener('pointerup',()=>setTimeout(store,200),{signal:AbortSignal.timeout(36e5)});
 const fit=()=>{const ns=graph._nodes;if(!ns.length||!box.clientWidth)return;const x0=Math.min(...ns.map(n=>n.pos[0])),x1=Math.max(...ns.map(n=>n.pos[0]+n.size[0])),y0=Math.min(...ns.map(n=>n.pos[1]-30)),y1=Math.max(...ns.map(n=>n.pos[1]+n.size[1])),z=Math.min(1.2,(box.clientWidth-80)/(x1-x0||1),(box.clientHeight-80)/(y1-y0||1));gc.ds.scale=z;gc.ds.offset=[(box.clientWidth/z-(x1-x0))/2-x0,(box.clientHeight/z-(y1-y0))/2-y0];gc.setDirty(true,true)};setTimeout(fit,120);
 const zoom=m=>{gc.ds.changeScale(gc.ds.scale*m,[box.clientWidth/2,box.clientHeight/2]);gc.setDirty(true,true)};
 const inp=field('Название нового узла');const add=()=>{const i=graph._nodes.length;api.item(inp.value.trim()||'Узел '+(i+1),(80-gc.ds.offset[0])+(i%3)*30,(80-gc.ds.offset[1])+(i%5)*30);inp.value='';store()};inp.onkeydown=e=>e.key==='Enter'&&add();
 box.append(tool('plus','Добавить узел',add,'nx-add'),h('div',{class:'nx-zoom'},tool('scan','Показать всё',fit),tool('plus','Крупнее',()=>zoom(1.2)),tool('minus','Мельче',()=>zoom(1/1.2))));
 bar.append(inp,btn('+ Узел',add),btn('Убрать выбранное',()=>{Object.values(gc.selected_nodes||{}).forEach(n=>graph.remove(n));store()}),btn('Показать всё',fit),btn('PNG',()=>save(s.id+'.png',cv.toDataURL('image/png'))),btn('Скачать JSON',()=>save(s.id+'.json',JSON.stringify(graph.serialize()),'application/json')));
 if(overview){const ov=h('div',{class:'nx-graph'});ov.hidden=true;stage.append(ov);let off;bar.append(btn(overName,async()=>{ov.hidden=!ov.hidden;box.hidden=!ov.hidden;off&&off();off=null;ov.replaceChildren();if(!ov.hidden)try{off=await overview(ov,graph)}catch(e){console.error(e);ov.textContent='WebGL недоступен'}}))}
}
function itemType(){if(window.LiteGraph.registered_node_types['nox/item'])return;
 function N(){this.addOutput('дальше','связь');this.properties={kinds:['вход']};this.size=[200,50]}N.title='Узел';
 N.prototype.onConnectionsChange=function(type){if(type!==LiteGraph.INPUT||!this.graph)return;setTimeout(()=>{const ks=this.properties.kinds||['вход'];for(const t of ks)if(!(this.inputs||[]).some(i=>i.name===t&&i.link==null))this.addInput(t,'связь')})};
 N.prototype.onDblClick=function(){const v=prompt('Название узла',this.title);if(v){this.title=v;this.setDirtyCanvas(true,true)}};
 LiteGraph.registerNodeType('nox/item',N)}
function lgCanvas(cv,g,box){
 LiteGraph.NODE_DEFAULT_BGCOLOR='#2a1a10';LiteGraph.NODE_DEFAULT_COLOR='#4a2c14';LiteGraph.NODE_DEFAULT_BOXCOLOR=AMBER;LiteGraph.LINK_COLOR=AMBER;
 const gc=new LGraphCanvas(cv,g,{autoresize:false});gc.clear_background_color='rgba(14,11,9,.34)';gc.background_image=null;gc.render_canvas_border=false;gc.show_info=false;gc.default_connection_color_byType={number:AMBER,'связь':AMBER,string:'#d9c07a'};gc.default_link_color=AMBER;
 /* без мыла: буфер в пикселях экрана, ds.scale и мышь остаются в CSS-пикселях */
 gc.ds.toCanvasContext=function(c){const q=this.scale*(devicePixelRatio||1);c.scale(q,q);c.translate(this.offset[0],this.offset[1])};
 new ResizeObserver(()=>{const w=box.clientWidth,hh=box.clientHeight,q=devicePixelRatio||1;if(!w||!hh)return;cv.style.width=w+'px';cv.style.height=hh+'px';gc.resize(Math.round(w*q),Math.round(hh*q));gc.draw(true,true)}).observe(box);g.start(200);return gc}

const sheetLib=async()=>{for(const c of['jsuites.css','jspreadsheet.css'])css(V+'jspreadsheet/'+c);for(const f of['formula.js','jsuites.js','index.js'])await js(V+'jspreadsheet/'+f)};

const E={
async app(el,s){el.append(h('iframe',{title:s.n,src:`../${s.p}/index.html${s.p==='photo'?'?lang=ru':''}`}))},

async table(el,s,k){await sheetLib();
 const{stage}=frame(el);const tb=h('div',{class:'nx-sheet'}),chart=h('div',{class:'nx-chart'});stage.append(tb,chart);
 const names=s.p.split(','),num=names.map(c=>c.endsWith('#')),old=get(k,[]),data=old.map(r=>names.map((_,i)=>r['f'+i]??''));
 const ni=num.indexOf(true),di=names.findIndex(c=>/Дата|Заезд|Начало/.test(c)),ei=names.findIndex(c=>/Выезд|Срок/.test(c));let ch,tl,ds,ws,t;
 const rows=()=>ws.getData().filter(r=>r.some(v=>v!==''&&v!=null));
 const day=v=>{const x=String(v||'').trim(),m=x.match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})$/),r=new Date(m?`${m[3]}-${m[2].padStart(2,'0')}-${m[1].padStart(2,'0')}`:/^\d{4}-\d\d-\d\d$/.test(x)?x:NaN);return isNaN(r)?null:r};
 const view=()=>{const d=rows();
  if(ch){const p=d.filter(r=>r[ni]!=='');chart.hidden=!p.length;if(p.length){ch.resize();ch.setOption({grid:{left:48,right:12,top:30,bottom:24},title:{text:names[ni].replace('#',''),textStyle:{color:'#c9b098',fontSize:13}},xAxis:{type:'category',data:p.map(r=>r[0]||'—'),axisLabel:AXIS},yAxis:{type:'value',axisLabel:AXIS,splitLine:SPLIT},series:[{type:'bar',data:p.map(r=>+String(r[ni]).replace(',','.')||0),itemStyle:{color:AMBER}}]},true)}}
  if(tl){ds.clear();d.forEach((r,i)=>{const a=day(r[di]),b=ei>=0?day(r[ei]):null;if(a)ds.add({id:i,content:h('span',{},String(r[0]||i+1)),start:a,...(b&&b>a?{end:b}:{})})});const bx=tl.dom.root.parentNode;bx.hidden=!ds.length;if(ds.length){tl.redraw();tl.fit()}}};
 let tm;const store=()=>{clearTimeout(tm);tm=setTimeout(()=>{set(k,rows().map(r=>Object.fromEntries(r.map((v,i)=>['f'+i,v]))));view()},200)};
 /* значки панели движка — свои (буквы и знаки вместо чужого шрифта значков) */
 const SIGN={undo:'↶',redo:'↷',save:'CSV',format_align_left:'⇤',format_align_center:'↔',format_align_right:'⇥',format_bold:'Ж',format_color_text:'А',format_color_fill:'▣',vertical_align_top:'⤒',vertical_align_middle:'↕',vertical_align_bottom:'⤓',web:'⊞',border_all:'▦',fullscreen:'⛶',search:'⌕'};
 window.jSuites?.setDictionary?.({Search:"Поиск"});
 t=jspreadsheet(tb,{toolbar:true,onafterchanges:store,ondeleterow:store,oninsertrow:store,onsort:store,onundo:store,onredo:store,
  worksheets:[{data:data.length?data:undefined,minDimensions:[names.length,Math.max(24,data.length+8)],search:true,tableOverflow:true,tableWidth:'100%',tableHeight:'52vh',
   columns:names.map((c,i)=>({title:c.replace('#',''),type:num[i]?'numeric':'text',width:Math.max(130,Math.round(860/names.length))}))}]});
 ws=Array.isArray(t)?t[0]:t;
 const sign=()=>tb.querySelectorAll('.jtoolbar *').forEach(i=>{if(i.childElementCount)return;const w=i.textContent.trim();if(!/^[a-z]+(_[a-z]+)*$/.test(w))return;i.textContent=SIGN[w]||'';if(SIGN[w])i.classList.add('nx-sign')});sign();setTimeout(sign,300);new MutationObserver(sign).observe(tb,{childList:true,subtree:true});
 if(ni>=0)ch=await chartIn(chart);else chart.remove();
 if(di>=0){css(V+'vis-timeline/vis-timeline-graph2d.min.css');await js(V+'vis-timeline/vis-timeline-graph2d.min.js');const box=h('div',{class:'nx-tl'});stage.append(box);ds=new vis.DataSet();tl=new vis.Timeline(box,ds,{height:200,locale:'ru'})}
 view()},

async doc(el,s,k){const{Editor,StarterKit,Placeholder}=await import(V+'tiptap/tiptap.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-doc'}),count=h('p',{class:'muted','aria-live':'polite'});
 /* оглавление по заголовкам, заметки и цель по словам — по ТЗ «главы слева, текст по центру, заметки и счётчик» */
 const toc=h('ol',{class:'nx-toc'}),notes=h('textarea',{'aria-label':'Заметки к тексту',placeholder:'Заметки, герои, источники…'}),goal=h('input',{type:'number',min:'0',step:'100','aria-label':'Цель, слов',placeholder:'цель'}),meter=h('progress',{max:'1',value:'0','aria-label':'Выполнение цели'});
 notes.value=get(k+'.notes','');notes.oninput=()=>set(k+'.notes',notes.value);goal.value=get(k+'.goal','');
 const side=h('aside',{class:'nx-docside'},h('h3',{},'Оглавление'),toc,h('h3',{},'Заметки'),notes),foot=h('div',{class:'nx-docfoot'},count,h('label',{},'Цель ',goal),meter);
 stage.append(h('div',{class:'nx-docg'},side,h('div',{class:'nx-docmain'},box,foot)));
 const ed=new Editor({element:box,extensions:[StarterKit,Placeholder.configure({placeholder:'Пишите здесь…'})],content:get(k,s.p.split(';').map(t=>`<h2>${t}</h2><p></p>`).join('')),editorProps:{attributes:{'aria-label':s.n}},onUpdate:()=>{set(k,ed.getHTML());words()}});el.ed=ed;
 function words(){const parts=[];let total=0;ed.state.doc.forEach((node,pos)=>{const n=(node.textContent.match(/\S+/g)||[]).length;if(node.type.name==='heading'){parts.push({t:node.textContent||'Без названия',pos,n:0})}else{const m=(node.textBetween(0,node.content.size,' ').match(/\S+/g)||[]).length;total+=m;if(parts.length)parts[parts.length-1].n+=m}});
  toc.replaceChildren(...parts.map(p=>h('li',{},btn(p.t,()=>{ed.chain().focus().setTextSelection(p.pos+1).run();ed.view.nodeDOM(p.pos)?.scrollIntoView({block:'start',behavior:'smooth'})}),h('small',{},p.n+' сл.'))));
  const g=+goal.value||0;meter.hidden=!g;meter.value=g?Math.min(1,total/g):0;count.textContent='Слов: '+total+(g?' из '+g+' ('+Math.round(total/g*100)+'%)':'')}
 goal.oninput=()=>{set(k+'.goal',goal.value);words()};words();
 const c=()=>ed.chain().focus();
 bar.append(btn('Жирный',()=>c().toggleBold().run()),btn('Курсив',()=>c().toggleItalic().run()),btn('Заголовок',()=>c().toggleHeading({level:2}).run()),btn('+ Глава',()=>{ed.chain().focus('end').insertContent('<h2>Новая глава</h2><p></p>').run()}),btn('Список',()=>c().toggleBulletList().run()),btn('Отменить',()=>c().undo().run()),btn('Скачать',()=>save(s.id+'.html','<meta charset="utf-8">'+ed.getHTML(),'text/html')),btn('Печать / PDF',()=>{const f=h('iframe',{hidden:''});document.body.append(f);f.contentDocument.write('<meta charset="utf-8"><title>'+s.id+'</title><body style="font:16px/1.6 Georgia,serif;max-width:720px;margin:24px auto">'+ed.getHTML());f.contentDocument.close();f.contentWindow.focus();f.contentWindow.print();setTimeout(()=>f.remove(),60000)}))},

async slides(el,s,k){const{bar,stage}=frame(el);let d=get(k,s.p.split(';').map(t=>({t,b:''}))),i=0;
 const list=h('div',{class:'nx-chips'}),t=h('input',{'aria-label':'Заголовок слайда'}),b=h('textarea',{'aria-label':'Текст слайда',placeholder:'Тезисы, по одному в строке'});stage.append(list,h('div',{class:'nx-slide'},t,b));
 const draw=()=>{list.replaceChildren(...d.map((x,j)=>btn(j+1+'. '+x.t,()=>{i=j;draw()},{'aria-pressed':j===i})));t.value=d[i].t;b.value=d[i].b};
 t.oninput=b.oninput=()=>{d[i]={t:t.value,b:b.value};set(k,d)};t.onchange=draw;
 bar.append(btn('+ Слайд',()=>{d.push({t:'Новый слайд',b:''});i=d.length-1;set(k,d);draw()}),btn('Убрать слайд',()=>{if(d.length>1){d.splice(i,1);i=0;set(k,d);draw()}}),btn('Скачать PPTX',async()=>{await js(V+'pptxgenjs/pptxgen.bundle.js');const p=new PptxGenJS();d.forEach(x=>{const sl=p.addSlide();sl.background={color:'170F0A'};sl.addText(x.t,{x:.5,y:.3,w:9,h:1,fontSize:32,color:'E8A254'});if(x.b)sl.addText(x.b,{x:.5,y:1.5,w:9,h:3.5,fontSize:18,color:'F3E9DC',valign:'top'})});p.writeFile({fileName:s.id+'.pptx'})}));draw()},

/* схемы, графы и карты мыслей — на редакторе узлов LiteGraph: его меню, поиск по двойному щелчку, связи и клавиши */
async flow(el,s,k){const m=s.p.match(/^(\w+):(.*)$/),body=m?m[2]:s.p;
 return nodeBoard(el,s,k,['вход'],g=>{const made=new Map();let row=0;for(const chain of body.split(';')){let prev;const parts=chain.split('>');parts.forEach((t,i)=>{let n=made.get(t);if(!n){n=g.item(t,30+i*250,60+row*130+(i%2)*40);made.set(t,n)}if(prev)g.link(prev,n,'вход');prev=n});row++}})},

async graph(el,s,k){const kinds=s.p.split(',');
 return nodeBoard(el,s,k,kinds,(g,old)=>{if(!Array.isArray(old))return;const by={};old.filter(e=>e.group==='nodes').forEach(e=>{by[e.data.id]=g.item(e.data.label,e.position.x*1.6,e.position.y*1.3)});old.filter(e=>e.group==='edges').forEach(e=>by[e.data.source]&&by[e.data.target]&&g.link(by[e.data.source],by[e.data.target],e.data.label||kinds[0]))},
  s.id==='STD-91'?async(box,graph)=>{const{Sigma,Graph}=await import(V+'sigma/sigma.bundle.js'),G=new Graph({multi:true});graph._nodes.forEach(n=>G.addNode(String(n.id),{x:n.pos[0],y:-n.pos[1],size:6+((n.inputs||[]).filter(i=>i.link!=null).length)*2,label:n.title,color:AMBER}));Object.values(graph.links).forEach(l=>l&&G.addEdge(String(l.origin_id),String(l.target_id),{color:'#8a5a34',size:2}));const sg=new Sigma(G,box,{allowInvalidContainer:true});return()=>sg.kill()}:null,'Обзор связей')},

async forge(el,s,k){const kinds=s.p.split(',');
 return nodeBoard(el,s,k,kinds,(g,old)=>{if(!Array.isArray(old))return;const made=old.map((t,i)=>g.item(t.v,40+i*240,80+(i%3)*90));old.forEach((t,i)=>t.p!=null&&made[t.p]&&g.link(made[t.p],made[i],t.t))},
  async(box,graph)=>{const{ForceGraph3D}=await import(V+'forcegraph3d/forcegraph3d.bundle.js');const f=ForceGraph3D({rendererConfig:{antialias:true,alpha:true}})(box).backgroundColor('#140d09').nodeColor(()=>AMBER).linkColor(()=>'#c78a4a').nodeLabel(n=>n.kind).showNavInfo(false).width(box.clientWidth).height(box.clientHeight).graphData({nodes:graph._nodes.map(n=>({id:n.id,kind:n.title})),links:Object.values(graph.links).filter(Boolean).map(l=>({source:l.origin_id,target:l.target_id}))});return()=>f._destructor?.()},'3D-обзор')},

async kanban(el,s,k){css('../kanban/jkanban.min.css');await js('../kanban/jkanban.min.js');const{bar,stage}=frame(el);const box=h('div',{id:'kb',class:'nx-kb'});stage.append(box);
 const cols=s.p.split(','),d=get(k,cols.map(()=>[])),esc=t=>t.replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
 const store=()=>set(k,cols.map((c,i)=>[...box.querySelectorAll(`[data-id="b${i}"] .kanban-item`)].map(e=>e.textContent)));
 const kb=new jKanban({element:'#kb',gutter:'6px',widthBoard:'180px',dragBoards:false,boards:cols.map((c,i)=>({id:'b'+i,title:c,item:d[i].map(x=>({title:esc(x)}))})),dropEl:()=>setTimeout(store),click:e=>{if(confirm('Убрать карточку «'+e.textContent+'»?')){e.remove();store()}}});
 const inp=field('Новая карточка');const add=()=>{const v=inp.value.trim();if(!v)return;kb.addElement('b0',{title:esc(v)});inp.value='';store()};inp.onkeydown=e=>e.key==='Enter'&&add();
 bar.append(inp,btn('+ Добавить',add))},

async nodes(el,s,k){const math=(await import(V+'mathjs/mathjs.bundle.js')),M=math.create(math.all);css(V+'litegraph/litegraph.css');await js(V+'litegraph/litegraph.core.min.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-lg'}),cv=h('canvas');box.append(cv);stage.append(box);
 lgTypes(M);const g=new LGraph();el.graph=g;const gc=lgCanvas(cv,g,box);if(innerWidth<600)gc.ds.scale=.75;
 const saved=get(k,null);if(saved)g.configure(saved);else{const[t1,t2]=s.p.split(','),a=LiteGraph.createNode(t1),b=LiteGraph.createNode(t2);a.pos=[20,60];b.pos=[220,160];g.add(a);g.add(b);a.connect(0,b,0)}
 const store=()=>set(k,g.serialize());cv.addEventListener('pointerup',()=>setTimeout(store));
 const names={'nox/const':'Число','nox/op':'Операция','nox/formula':'Формула','nox/watch':'Результат','nox/step':'Шаг'};
 bar.append(...[...new Set(s.p.split(','))].map(t=>btn('+ '+names[t],()=>{const n=LiteGraph.createNode(t);const i=g._nodes.length;n.pos=[30+(i%3)*190,50+Math.floor(i/3)*110];g.add(n);store()})),btn('Убрать выбранное',()=>{Object.values(gc.selected_nodes||{}).forEach(n=>g.remove(n));store()}),btn('Скачать JSON',()=>save(s.id+'.json',JSON.stringify(g.serialize()),'application/json')))},

async dash(el,s,k){css(V+'gridstack/gridstack.min.css');await js(V+'gridstack/gridstack-all.js');await js(V+'echarts/echarts.min.js');await sheetLib();const{bar,stage}=frame(el);const grid=h('div',{class:'grid-stack'}),tb=h('div',{class:'nx-sheet nx-meas'});stage.append(grid,tb);
 const names=s.p.split(','),d=get(k,{}),charts=[];
 const gs=GridStack.init({cellHeight:200,margin:6,column:12,columnOpts:{breakpoints:[{w:700,c:1}]},handle:'.nx-h'},grid);
 names.forEach((n,i)=>{const c=h('div',{class:'nx-chart'}),w=gs.addWidget({w:4,h:1,x:i*4,y:0});w.querySelector('.grid-stack-item-content').append(h('b',{class:'nx-h'},n),c);charts.push(c)});
 const inst=[];for(const c of charts)inst.push(await chartIn(c));
 const draw=()=>inst.forEach((ch,i)=>{const a=d[names[i]]||[];ch.setOption(a.length?{title:{show:false},grid:{left:32,right:8,top:12,bottom:20},xAxis:{type:'category',data:a.map((_,j)=>j+1),axisLabel:AXIS},yAxis:{type:'value',axisLabel:AXIS,splitLine:SPLIT},series:[{type:'line',smooth:true,areaStyle:{color:'rgba(232,162,84,.22)'},lineStyle:{color:AMBER},itemStyle:{color:AMBER},data:a}]}:{title:{text:'Нет данных',left:'center',top:'middle',textStyle:{color:'#c9b098',fontSize:13,fontWeight:400}},xAxis:{show:false},yAxis:{show:false},series:[]},true)});
 const len=Math.max(0,...names.map(n=>(d[n]||[]).length));let ws,tm;
 const read=()=>{clearTimeout(tm);tm=setTimeout(()=>{const rows=ws.getData();names.forEach((n,i)=>d[n]=rows.map(r=>String(r[i]??'').trim().replace(',','.')).filter(v=>v!==''&&isFinite(v)).map(Number));set(k,d);draw()},150)};
 const t=jspreadsheet(tb,{onafterchanges:read,ondeleterow:read,oninsertrow:read,onundo:read,onredo:read,worksheets:[{data:Array.from({length:Math.max(8,len+3)},(_,r)=>names.map(n=>d[n]?.[r]??'')),columns:names.map(n=>({title:n,type:'numeric',width:Math.max(130,Math.round(720/names.length))})),tableOverflow:true,tableWidth:'100%',tableHeight:'34vh'}]});ws=Array.isArray(t)?t[0]:t;
 bar.append(h('span',{},'Замеры вводятся в таблицу под графиками'),btn('+ Строка',()=>ws.insertRow()));draw()},

/* растр — miniPaint (свой лист на каждую студию); доски и макеты — Excalidraw; 3D — редактор three.js; звук — AudioMass */
async draw(el,s){const paint=['thirds','persp','onion','manga','croquis','poster','blank'].includes(s.p);
 el.append(h('iframe',{title:s.n,src:paint?`../photo/index.html?lang=ru&std=${s.id}&t=${s.p}`:`board.html?k=${s.id}&t=${s.p}`}))},

async scene3d(el,s){el.append(h('iframe',{title:s.n,src:`../../vendor/three-editor/editor/index.html?k=${s.id}`,allow:'fullscreen'}))},

async wave(el,s){el.append(h('iframe',{title:s.n,src:'../voice/index.html',allow:'microphone'}))},

async code(el,s,k){const[C,{default:P}]=await Promise.all([import(V+'codemirror/codemirror.js'),import('./code.js')]);const{bar,stage}=frame(el);
 const host=h('div',{class:'nx-cm'}),out=h('iframe',{title:'Результат',sandbox:'allow-scripts',class:'nx-run'});stage.append(host,out);const t=C.tags;
 const hl=C.HighlightStyle.define([{tag:[t.keyword,t.tagName],color:AMBER},{tag:[t.string,t.attributeValue],color:'#d9c07a'},{tag:[t.number,t.bool],color:'#e07a4a'},{tag:t.comment,color:'#8d7866'},{tag:[t.variableName,t.propertyName,t.attributeName],color:INK}]);
 const v=new C.EditorView({parent:host,doc:get(k,P[s.p]),extensions:[C.lineNumbers(),C.history(),C.html(),C.syntaxHighlighting(hl),C.keymap.of([...C.defaultKeymap,...C.historyKeymap]),C.EditorView.lineWrapping,C.EditorView.theme({'.cm-gutters':{background:'#1d1411',color:'#8d7866',border:0},'.cm-content':{caretColor:INK}},{dark:true}),C.EditorView.updateListener.of(u=>u.docChanged&&set(k,u.state.doc.toString()))]});
 const run=()=>out.srcdoc=v.state.doc.toString();
 bar.append(btn('▶ Запустить',run,{class:'nx-main'}),btn('Вернуть заготовку',()=>v.dispatch({changes:{from:0,to:v.state.doc.length,insert:P[s.p]}})),btn('Скачать',()=>save(s.id+'.html',v.state.doc.toString(),'text/html')));run()},

async calc(el,s,k){css(V+'katex/katex.min.css');await js(V+'katex/katex.min.js');const M=await import(V+'mathjs/mathjs.bundle.js'),math=M.create(M.all);const{bar,stage}=frame(el);
 const inp=h('input',{'aria-label':'Выражение от x'}),tex=h('div',{class:'nx-tex'}),chart=h('div',{class:'nx-chart tall'});inp.value=get(k,s.p);bar.append(h('span',{},'f(x) ='),inp);stage.append(tex,chart);const ch=await chartIn(chart);
 const draw=()=>{try{const n=math.parse(inp.value),f=n.compile(),d=[];for(let x=-10;x<=10.001;x+=.1){const y=f.evaluate({x});d.push([+x.toFixed(2),typeof y==='number'&&isFinite(y)?y:null])}katex.render('f(x)='+n.toTex(),tex,{throwOnError:false});ch.setOption({grid:{left:45,right:12,top:15,bottom:25},tooltip:{trigger:'axis'},xAxis:{type:'value',axisLabel:AXIS,splitLine:{show:false}},yAxis:{type:'value',axisLabel:AXIS,splitLine:SPLIT},series:[{type:'line',data:d,showSymbol:false,lineStyle:{color:AMBER},itemStyle:{color:AMBER}}]})}catch{tex.textContent='Выражение не разобрано'}};
 inp.oninput=()=>{set(k,inp.value);draw()};draw();
 await js(V+'nerdamer/nerdamer.js');const out=h('div',{class:'nx-tex'});stage.append(out);
 const sym=fn=>()=>{try{const r=fn(inp.value);katex.render(r,out,{throwOnError:false})}catch{out.textContent='Не удалось вычислить'}};
 const tx=e=>window.nerdamer(e).toTeX();
 bar.append(btn('Производная',sym(e=>"f'(x)="+tx(`diff(${e},x)`))),btn('Упростить',sym(e=>'f(x)='+tx(`simplify(${e})`))),btn('Корни f(x)=0',sym(e=>'x\\in '+tx(`solve(${e},x)`))),btn('Интеграл',sym(e=>'\\int f\\,dx='+tx(`integrate(${e},x)`)+'+C')))},

async crop(el,s){await js(V+'cropperjs/cropper.min.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-crop'},h('p',{class:'muted'},'Нет данных — откройте изображение')),info=h('span',{class:'muted'});stage.append(box);
 let cr,sel,url,ratio=0;
 const pic=()=>box.querySelector('cropper-image');
 /* прямоугольник изображения в координатах холста кадрирования */
 const area=()=>{const a=pic().getBoundingClientRect(),c=cr.getCropperCanvas().getBoundingClientRect();return{x:a.left-c.left,y:a.top-c.top,w:a.width,h:a.height,k:pic().$image.naturalWidth/a.width}};
 /* рамка в пикселях оригинала; погрешность экранного округления у краёв прилипает к краю */
 const region=()=>{const a=area(),n=pic().$image,snap=(v,max)=>Math.abs(v)<2*a.k?0:Math.abs(v-max)<2*a.k?max:Math.round(v),x=snap((sel.x-a.x)*a.k,n.naturalWidth),y=snap((sel.y-a.y)*a.k,n.naturalHeight);return{x,y,w:snap((sel.x-a.x+sel.width)*a.k,n.naturalWidth)-x,h:snap((sel.y-a.y+sel.height)*a.k,n.naturalHeight)-y}};
 const size=()=>{if(!sel||!pic()?.$image.naturalWidth)return;const g=region();info.textContent='Выгрузка: '+g.w+' × '+g.h+' px'};
 /* наибольшая рамка нужной пропорции внутри кадра; без пропорции — весь кадр */
 const fit=r=>{ratio=r;if(!sel){cr?.setAspectRatio?.(r||NaN);return}const a=area();let w=a.w,hh=r?w/r:a.h;if(hh>a.h){hh=a.h;w=hh*r}sel.aspectRatio=NaN;sel.$change(a.x+(a.w-w)/2,a.y+(a.h-hh)/2,w,hh);size()};
 bar.append(file('Открыть изображение','image/*',f=>{if(url)URL.revokeObjectURL(url);url=URL.createObjectURL(f);const img=h('img',{alt:'',src:url});box.replaceChildren(img);
   const K=Cropper.default||Cropper;if(K.prototype.getCropperCanvas){cr=new K(img);sel=cr.getCropperSelection();sel.initialCoverage=1;sel.addEventListener('change',()=>requestAnimationFrame(size));cr.getCropperImage().$ready(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>fit(ratio))))}else{cr?.destroy?.();cr=new K(img,{viewMode:1,autoCropArea:1})}}),
  btn('Весь кадр',()=>cr&&fit(0)),
  ...s.p.split(',').map(r=>btn({'2.39':'2,39:1','1.85':'1,85:1','1.7778':'16:9','0.5625':'9:16','1':'1:1','1.3333':'4:3','0.8':'4:5','0.7071':'A4'}[r]||r,()=>cr&&fit(+r))),
  btn('Скачать PNG',()=>{if(!cr)return;let c;if(sel){const g=region();if(g.w<1||g.h<1)return;c=h('canvas');c.width=g.w;c.height=g.h;c.getContext('2d').drawImage(pic().$image,-g.x,-g.y)}else c=cr.getCroppedCanvas();c.toBlob(b=>b&&save(s.id+'.png',b,'image/png'))}),info)},

async gantt(el,s,k){css(V+'gantt/frappe-gantt.css');await js(V+'gantt/frappe-gantt.umd.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-gantt'}),list=h('ul',{class:'nx-list'});stage.append(box,list);
 const d=get(k+'.g',[]),iso=x=>x.toISOString().slice(0,10),kind=opts('Этап',s.p.split(',')),name=field('Что делаем'),a=h('input',{type:'date','aria-label':'Начало'}),b=h('input',{type:'date','aria-label':'Конец'});a.value=b.value=iso(new Date());
 const draw=()=>{box.replaceChildren();list.replaceChildren(...(d.length?d.map((t,i)=>h('li',{},h('span',{},t.name+' · '+t.start+' — '+t.end),btn('×',()=>{d.splice(i,1);set(k+'.g',d);draw()},{'aria-label':'Удалить этап'}))):[h('li',{class:'muted'},'Нет данных — добавьте этап с датами')]));
  if(d.length)new Gantt(box,d.map((t,i)=>({...t,id:'t'+i,progress:0})),{view_mode:'Day',language:'ru',popup_on:'click',popup:({task,set_title})=>{set_title(h('span',{},task.name).innerHTML)},on_date_change:(t,st,en)=>{const r=d[+t.id.slice(1)],f=x=>new Date(x-x.getTimezoneOffset()*6e4).toISOString().slice(0,10);r.start=f(st);r.end=f(en);set(k+'.g',d)}})};
 bar.append(kind,name,a,b,btn('+ Этап',()=>{if(!a.value||!b.value||b.value<a.value)return;d.push({name:kind.value+(name.value.trim()?': '+name.value.trim():''),start:a.value,end:b.value});name.value='';set(k+'.g',d);draw()}));draw()},

async cal(el,s,k){await js(V+'fullcalendar/index.global.min.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-cal'});stage.append(box);
 const cat=opts('Вид записи',s.p.split(',')),txt=field('Что запланировать'),day=h('input',{type:'date','aria-label':'Дата'});day.valueAsDate=new Date();
 const c=new FullCalendar.Calendar(box,{initialView:innerWidth<600?'listMonth':'dayGridMonth',height:'auto',firstDay:1,headerToolbar:{left:'prev,next',center:'title',right:''},noEventsContent:'Нет данных',events:get(k,[]),eventColor:'#8a4f22',eventClick:e=>{if(confirm('Убрать «'+e.event.title+'»?')){e.event.remove();store()}}});
 c.setOption('locale',{code:'ru',week:{dow:1}});c.render();const store=()=>set(k,c.getEvents().map(e=>({title:e.title,start:e.startStr,allDay:true})));
 bar.append(cat,txt,day,btn('+ Запись',()=>{if(!day.value)return;c.addEvent({title:cat.value+(txt.value.trim()?': '+txt.value.trim():''),start:day.value,allDay:true});c.gotoDate(day.value);txt.value='';store()}))},

async map(el,s,k){css(V+'leaflet/leaflet.css');css(V+'geoman/leaflet-geoman.css');await js(V+'leaflet/leaflet.js');await js(V+'geoman/leaflet-geoman.min.js');const[{feature},w]=await Promise.all([import(V+'world/topojson.bundle.js'),fetch(V+'world/countries-110m.json').then(r=>r.json())]);const{bar,stage}=frame(el);
 const box=h('div',{class:'nx-map'});stage.append(box);const m=L.map(box,{attributionControl:false,minZoom:0,zoomSnap:0,worldCopyJump:true}).setView([25,10],1);
 let touched=false;box.addEventListener('pointerdown',()=>touched=true);box.addEventListener('wheel',()=>touched=true,{passive:true});
 new ResizeObserver(()=>{if(!box.clientWidth)return;m.invalidateSize({animate:false});if(!touched)m.setView([25,10],Math.log2(Math.max(box.clientWidth,box.clientHeight*1.4)/256),{animate:false})}).observe(box);
 const world=feature(w,w.objects.countries);world.features=world.features.filter(f=>f.properties?.name!=='Antarctica');
 const unwrap=r=>{for(let i=1;i<r.length;i++){while(r[i][0]-r[i-1][0]>180)r[i][0]-=360;while(r[i][0]-r[i-1][0]<-180)r[i][0]+=360}};
 const flat=structuredClone(world);flat.features.forEach(f=>(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates).forEach(p=>p.forEach(unwrap)));
 L.geoJSON(flat,{style:{color:'#c78a4a',weight:1,fillColor:'#3a2416',fillOpacity:.88},pmIgnore:true,interactive:false}).addTo(m);
 /* точки, линии, области, правка и удаление — инструменты Leaflet-Geoman */
 const g=L.featureGroup().addTo(m),style={color:AMBER,fillColor:AMBER,fillOpacity:.35};
 m.pm.setLang('ru');m.pm.setGlobalOptions({layerGroup:g,pathOptions:style,templineStyle:style,hintlineStyle:style,markerStyle:{icon:L.divIcon({className:'nx-pin',iconSize:[14,14]})}});
 m.pm.addControls({position:'topleft',drawCircleMarker:false,drawText:false,cutPolygon:false});
 const add=f=>L.geoJSON(f,{style,pointToLayer:(x,ll)=>L.marker(ll,{icon:L.divIcon({className:'nx-pin',iconSize:[14,14]})})}).eachLayer(l=>{g.addLayer(l);watch(l,f.properties?.name)});
 const store=()=>set(k+'.geo',{type:'FeatureCollection',features:g.getLayers().map(l=>{const f=l.toGeoJSON();if(l.getTooltip())f.properties={name:l.getTooltip().getContent().textContent};return f})});
 const watch=(l,name)=>{if(name)l.bindTooltip(h('span',{},name));l.on('pm:edit pm:dragend pm:update',store)};
 const saved=get(k+'.geo',null);if(saved)saved.features.forEach(add);else get(k,[]).forEach(p=>add({type:'Feature',properties:{name:p.n},geometry:{type:'Point',coordinates:[p.o,p.a]}}));
 const cat=opts('Вид точки',s.p.split(',')),txt=field('Название для следующей отметки');
 m.on('pm:create',e=>{watch(e.layer,cat.value+(txt.value.trim()?': '+txt.value.trim():''));txt.value='';store()});m.on('pm:remove',e=>{g.removeLayer(e.layer);store()});
 bar.append(cat,txt,btn('Скачать GeoJSON',()=>save(s.id+'.geojson',JSON.stringify(get(k+'.geo',{type:'FeatureCollection',features:[]})),'application/geo+json')));
 if(s.id==='STD-88'){const gl=h('div',{class:'nx-globe'});gl.hidden=true;stage.append(gl);let G;
  bar.append(btn('Глобус',async()=>{gl.hidden=!gl.hidden;box.hidden=!gl.hidden;if(gl.hidden){m.invalidateSize();return}
   if(!G){await js(V+'globe/globe.gl.min.js');try{G=Globe()(gl).backgroundColor('#140d09').showAtmosphere(true).atmosphereColor('#e8a254').polygonsData(feature(w,w.objects.countries).features).polygonCapColor(()=>'#3a2416').polygonSideColor(()=>'#241509').polygonStrokeColor(()=>'#a86d3c').pointColor(()=>AMBER).pointLat('a').pointLng('o').pointAltitude(.04).pointRadius(.6)}catch{gl.textContent='3D недоступно в этом браузере';return}}
   G.width(gl.clientWidth).height(gl.clientHeight||480).pointsData(g.getLayers().filter(l=>l.getLatLng).map(l=>({a:l.getLatLng().lat,o:l.getLatLng().lng})))}))}},

async gallery(el){css(V+'viewerjs/viewer.min.css');await js(V+'viewerjs/viewer.min.js');const{default:Dexie}=await import(V+'dexie/dexie.mjs');
 const db=new Dexie('nox-gallery');db.version(1).stores({pics:'++id'});const{bar,stage}=frame(el);const grid=h('div',{class:'nx-gal'}),msg=h('p',{class:'muted'});stage.append(msg,grid);
 let viewer,urls=[];const draw=async()=>{const list=await db.pics.toArray();viewer?.destroy();urls.forEach(URL.revokeObjectURL);urls=[];grid.replaceChildren(...list.map(p=>{const u=URL.createObjectURL(p.blob);urls.push(u);return h('img',{src:u,alt:p.name,'data-id':p.id,tabindex:'0',onkeydown:e=>e.key==='Enter'&&e.target.click()})}));
  msg.textContent=list.length?'':'Нет данных — добавьте свои изображения (хранятся только в этом браузере)';
  if(list.length)viewer=new Viewer(grid,{title:[1,img=>img.alt],toolbar:{zoomIn:1,zoomOut:1,oneToOne:1,reset:1,prev:1,play:1,next:1,rotateLeft:1,rotateRight:1,flipHorizontal:1,flipVertical:1,remove:{show:1,click:async()=>{const img=grid.querySelectorAll('img')[viewer.index];if(!confirm('Убрать «'+img.alt+'» из галереи?'))return;viewer.hide(true);await db.pics.delete(+img.dataset.id);draw()}}}})};
 bar.append(h('label',{class:'nx-file'},'Добавить изображения',h('input',{type:'file',accept:'image/*',multiple:'',onchange:async e=>{const f=[...e.target.files];e.target.value='';try{await db.pics.bulkAdd(f.map(x=>({name:x.name,blob:x})));await draw()}catch(x){console.error(x);msg.textContent='Не удалось сохранить: в браузере нет места'}}})));await draw()},

async player(el,s){await js(V+'media-chrome/media-chrome.iife.js');const{bar,stage}=frame(el);const msg=h('p',{class:'muted'},'Нет данных — откройте свой видеофайл'),v=h('video',{slot:'media',playsinline:''});
 const mc=h('media-controller',{},v,h('media-control-bar',{},h('media-play-button'),h('media-time-range'),h('media-time-display',{showduration:''}),h('media-mute-button'),h('media-fullscreen-button')));stage.append(msg,mc);
 bar.append(file('Открыть видео','video/*,audio/*',f=>{v.src=URL.createObjectURL(f);msg.textContent=f.name}),btn('Кадр в PNG',()=>{if(!v.videoWidth)return;const c=h('canvas',{width:v.videoWidth,height:v.videoHeight});c.getContext('2d').drawImage(v,0,0);save(s.id+'.png',c.toDataURL())}))}
};
export async function mount(el,s){const box=h('div',{class:'nx-tool','data-engine':s.e});el.replaceChildren(box);
 try{const T=await import('./tz.js'),k='nx.std.'+s.id;if(T.OWN[s.id])await T.OWN[s.id](box,s,k);else{await E[s.e](box,s,k);await T.extra(box,s,k)}}catch(e){console.error(e);box.append(h('p',{class:'muted'},'Инструмент не загрузился. Обновите страницу.'))}}

