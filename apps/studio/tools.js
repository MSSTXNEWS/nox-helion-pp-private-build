/* Тонкие адаптеры к готовым компонентам (vendor/, apps/). mount(el, spec) — своё хранение на каждую страницу. */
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
function frame(el){const bar=h('div',{class:'nx-bar'}),stage=h('div',{class:'nx-stage'});el.append(bar,stage);return{bar,stage}}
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
const E={
async app(el,s){el.append(h('iframe',{title:s.n,src:`../${s.p}/index.html${s.p==='photo'?'?lang=ru':''}`}))},

async table(el,s,k){css(V+'tabulator/tabulator_midnight.min.css');const{TabulatorFull:T}=await import(V+'tabulator/tabulator_esm.min.js');const{bar,stage}=frame(el);
 const cols=s.p.split(',').map((c,i)=>({title:c.replace('#',''),field:'f'+i,num:c.endsWith('#'),editor:c.endsWith('#')?'number':'input',headerFilter:'input',headerFilterPlaceholder:'фильтр',minWidth:120}));
 const tb=h('div'),chart=h('div',{class:'nx-chart'});stage.append(tb,chart);
 const t=new T(tb,{data:get(k,[]),layout:'fitColumns',placeholder:'Нет данных',columns:[...cols.map(({num,...c})=>c),{title:'',width:44,headerSort:false,formatter:()=>'×',cellClick:(e,c)=>{c.getRow().delete()}}]});
 const num=cols.find(c=>c.num);let ch;if(num)ch=await chartIn(chart);else chart.remove();
 const draw=()=>{if(!ch)return;const d=t.getData().filter(r=>r[num.field]!==''&&r[num.field]!=null);chart.hidden=!d.length;if(!d.length)return;ch.resize();ch.setOption({grid:{left:40,right:10,top:30,bottom:24},title:{text:num.title,textStyle:{color:'#c9b098',fontSize:13}},xAxis:{type:'category',data:d.map(r=>r.f0||'—'),axisLabel:AXIS},yAxis:{type:'value',axisLabel:AXIS,splitLine:SPLIT},series:[{type:'bar',data:d.map(r=>+r[num.field]),itemStyle:{color:AMBER}}]},true)};
 const di=cols.findIndex(c=>/Дата|Заезд/.test(c.title)),ei=cols.findIndex(c=>/Выезд/.test(c.title));let tl,ds;
 if(di>=0){css(V+'vis-timeline/vis-timeline-graph2d.min.css');await js(V+'vis-timeline/vis-timeline-graph2d.min.js');const box=h('div',{class:'nx-tl'});stage.append(h('p',{class:'muted'},'Лента по датам (ГГГГ-ММ-ДД или ДД.ММ.ГГГГ)'),box);ds=new vis.DataSet();tl=new vis.Timeline(box,ds,{height:220,locale:'ru'})}
 const day=v=>{const x=String(v||'').trim(),m=x.match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})$/),r=new Date(m?`${m[3]}-${m[2].padStart(2,'0')}-${m[1].padStart(2,'0')}`:/^\d{4}-\d\d-\d\d$/.test(x)?x:NaN);return isNaN(r)?null:r};
 const line=()=>{if(!tl)return;ds.clear();t.getData().forEach((r,i)=>{const a=day(r['f'+di]),b=ei>=0?day(r['f'+ei]):null;if(a)ds.add({id:i,content:h('span',{},String(r.f0||i+1)),start:a,...(b&&b>a?{end:b}:{})})});const bx=tl.dom.root.parentNode;bx.hidden=!ds.length;if(ds.length){tl.redraw();tl.fit()}};
 const store=()=>{set(k,t.getData());draw();line()};t.on('tableBuilt',()=>{draw();line()});setTimeout(()=>{draw();line()},600);for(const ev of['dataChanged','rowDeleted','cellEdited','rowAdded'])t.on(ev,store);t.on('tableBuilt',draw);
 bar.append(btn('+ Строка',()=>t.addRow({})),btn('Скачать CSV',()=>t.download('csv',s.id+'.csv')))},

async doc(el,s,k){const{Editor,StarterKit,Placeholder}=await import(V+'tiptap/tiptap.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-doc'}),count=h('p',{class:'muted'});stage.append(box,count);
 const ed=new Editor({element:box,extensions:[StarterKit,Placeholder.configure({placeholder:'Пишите здесь…'})],content:get(k,s.p.split(';').map(t=>`<h2>${t}</h2><p></p>`).join('')),editorProps:{attributes:{'aria-label':s.n}},onUpdate:()=>{set(k,ed.getHTML());words()}});
 const words=()=>count.textContent='Слов: '+(ed.getText().match(/\S+/g)||[]).length;words();
 const c=()=>ed.chain().focus();
 bar.append(btn('Жирный',()=>c().toggleBold().run()),btn('Курсив',()=>c().toggleItalic().run()),btn('Заголовок',()=>c().toggleHeading({level:2}).run()),btn('Список',()=>c().toggleBulletList().run()),btn('Отменить',()=>c().undo().run()),btn('Скачать',()=>save(s.id+'.html','<meta charset="utf-8">'+ed.getHTML(),'text/html')))},

async slides(el,s,k){const{bar,stage}=frame(el);let d=get(k,s.p.split(';').map(t=>({t,b:''}))),i=0;
 const list=h('div',{class:'nx-chips'}),t=h('input',{'aria-label':'Заголовок слайда'}),b=h('textarea',{'aria-label':'Текст слайда',placeholder:'Тезисы, по одному в строке'});stage.append(list,h('div',{class:'nx-slide'},t,b));
 const draw=()=>{list.replaceChildren(...d.map((x,j)=>btn(j+1+'. '+x.t,()=>{i=j;draw()},{'aria-pressed':j===i})));t.value=d[i].t;b.value=d[i].b};
 t.oninput=b.oninput=()=>{d[i]={t:t.value,b:b.value};set(k,d)};t.onchange=draw;
 bar.append(btn('+ Слайд',()=>{d.push({t:'Новый слайд',b:''});i=d.length-1;set(k,d);draw()}),btn('Убрать слайд',()=>{if(d.length>1){d.splice(i,1);i=0;set(k,d);draw()}}),btn('Скачать PPTX',async()=>{await js(V+'pptxgenjs/pptxgen.bundle.js');const p=new PptxGenJS();d.forEach(x=>{const sl=p.addSlide();sl.background={color:'170F0A'};sl.addText(x.t,{x:.5,y:.3,w:9,h:1,fontSize:32,color:'E8A254'});if(x.b)sl.addText(x.b,{x:.5,y:1.5,w:9,h:3.5,fontSize:18,color:'F3E9DC',valign:'top'})});p.writeFile({fileName:s.id+'.pptx'})}));draw()},

async flow(el,s,k){await js(V+'mermaid/mermaid.min.js');const{bar,stage}=frame(el);
 const m=s.p.match(/^(\w+):(.*)$/),type=m?.[1],body=m?m[2]:s.p,parts=body.split('>');let src;
 if(type==='state')src='stateDiagram-v2\n  [*] --> '+parts[0]+'\n'+parts.slice(1).map((x,i)=>`  ${parts[i]} --> ${x}`).join('\n');
 else if(type==='journey')src='flowchart TD\n  '+parts.map((x,i)=>`n${i}(["${x}"])`).join(' ==> ');
 else if(type==='timeline')src='timeline\n'+parts.map((x,i)=>`  ${x} : событие ${i+1}`).join('\n');
 else{const ids=new Map(),n=t=>{if(!ids.has(t))ids.set(t,'n'+ids.size);return`${ids.get(t)}["${t}"]`};src='flowchart TD\n'+body.split(';').map(c=>'  '+c.split('>').map(n).join(' --> ')).join('\n')}
 mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'base',themeVariables:{darkMode:true,background:'#140d09',primaryColor:'#3a2416',primaryTextColor:INK,primaryBorderColor:AMBER,lineColor:'#c78a4a',secondaryColor:'#2a1a10',tertiaryColor:'#1d1411',textColor:INK,fontFamily:'system-ui',cScale0:'#3a2416',cScale1:'#4a2c14',cScale2:'#54331a',cScale3:'#2e1d13',cScaleLabel0:INK,cScaleLabel1:INK,cScaleLabel2:INK,cScaleLabel3:INK}});
 const ta=h('textarea',{class:'nx-src','aria-label':'Код диаграммы',spellcheck:'false'}),out=h('div',{class:'nx-svg'}),err=h('p',{class:'muted'});ta.value=get(k,src);stage.append(out,err,ta);
 let n=0,tm;const draw=async()=>{const id=++n;try{const{svg}=await mermaid.render('m'+id,ta.value);if(id===n){out.innerHTML=svg;err.textContent=''}}catch{err.textContent='Ошибка в коде диаграммы'}};
 ta.oninput=()=>{set(k,ta.value);clearTimeout(tm);tm=setTimeout(draw,300)};
 bar.append(btn('Вернуть заготовку',()=>{ta.value=src;ta.oninput()}),btn('Скачать SVG',()=>save(s.id+'.svg',out.innerHTML,'image/svg+xml')));await draw()},

async kanban(el,s,k){css('../kanban/jkanban.min.css');await js('../kanban/jkanban.min.js');const{bar,stage}=frame(el);const box=h('div',{id:'kb',class:'nx-kb'});stage.append(box);
 const cols=s.p.split(','),d=get(k,cols.map(()=>[])),esc=t=>t.replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
 const store=()=>set(k,cols.map((c,i)=>[...box.querySelectorAll(`[data-id="b${i}"] .kanban-item`)].map(e=>e.textContent)));
 const kb=new jKanban({element:'#kb',gutter:'6px',widthBoard:'180px',dragBoards:false,boards:cols.map((c,i)=>({id:'b'+i,title:c,item:d[i].map(x=>({title:esc(x)}))})),dropEl:()=>setTimeout(store),click:e=>{if(confirm('Убрать карточку «'+e.textContent+'»?')){e.remove();store()}}});
 const inp=field('Новая карточка');const add=()=>{const v=inp.value.trim();if(!v)return;kb.addElement('b0',{title:esc(v)});inp.value='';store()};inp.onkeydown=e=>e.key==='Enter'&&add();
 bar.append(inp,btn('+ Добавить',add))},

async graph(el,s,k){await js(V+'cytoscape/cytoscape.min.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-graph'}),note=h('p',{class:'muted'});stage.append(note,box);
 const cy=cytoscape({container:box,elements:get(k,[]),layout:{name:'preset'},selectionType:'additive',style:[{selector:'node',style:{'background-color':AMBER,label:'data(label)',color:INK,'font-size':13,'text-valign':'bottom','text-margin-y':4}},{selector:'edge',style:{width:2,'line-color':'#8a5a34','target-arrow-color':'#8a5a34','target-arrow-shape':'triangle','curve-style':'bezier',label:'data(label)',color:'#c9b098','font-size':11}},{selector:':selected',style:{'background-color':'#fff1dc','line-color':'#fff1dc'}}]});
 const store=()=>{set(k,cy.elements().jsons().map(({data,position,group})=>({data,position,group})));note.textContent=cy.nodes().length?'Узлов: '+cy.nodes().length+' · связей: '+cy.edges().length:'Нет данных — добавьте первый узел'};
 const inp=field('Название узла'),sel=opts('Тип связи',s.p.split(','));
 const add=()=>{const v=inp.value.trim();if(!v)return;const n=cy.nodes().length;cy.add({data:{id:'n'+Date.now(),label:v},position:{x:60+(n%3)*120,y:50+Math.floor(n/3)*100}});inp.value='';cy.fit(undefined,30);if(cy.zoom()>1.2){cy.zoom(1.2);cy.center()}store()};inp.onkeydown=e=>e.key==='Enter'&&add();
 bar.append(inp,btn('+ Узел',add),sel,btn('Связать выбранные',()=>{const n=cy.nodes(':selected');for(let i=1;i<n.length;i++)cy.add({data:{source:n[i-1].id(),target:n[i].id(),label:sel.value}});cy.elements().unselect();store()}),btn('Удалить выбранное',()=>{cy.$(':selected').remove();store()}),btn('PNG',()=>save(s.id+'.png',cy.png({bg:'#140d09',full:true}))));
 if(s.id==='STD-91'){const ov=h('div',{class:'nx-graph'});ov.hidden=true;stage.append(ov);let sg;
  bar.append(btn('Обзор (sigma)',async()=>{ov.hidden=!ov.hidden;box.hidden=!ov.hidden;sg&&sg.kill();sg=null;if(ov.hidden){cy.resize();return}
   const{Sigma,Graph}=await import(V+'sigma/sigma.bundle.js'),G=new Graph({multi:true});cy.nodes().forEach(n=>{G.addNode(n.id(),{x:n.position('x'),y:-n.position('y'),size:6+n.degree()*2,label:n.data('label'),color:AMBER})});cy.edges().forEach(e=>{G.addEdge(e.data('source'),e.data('target'),{color:'#8a5a34',size:2})});
   try{sg=new Sigma(G,ov,{allowInvalidContainer:true})}catch(e){console.error(e);ov.textContent='WebGL недоступен'}}))}
 cy.on('dragfree',store);store();if(cy.nodes().length)cy.fit(undefined,30)},

async forge(el,s,k){const{ForceGraph3D}=await import(V+'forcegraph3d/forcegraph3d.bundle.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-graph'}),note=h('p',{class:'muted'});stage.append(note,box);
 const d=get(k,[]);let g;try{g=ForceGraph3D({rendererConfig:{antialias:true,alpha:true}})(box).backgroundColor('rgba(20,13,9,0.45)').nodeColor(()=>AMBER).linkColor(()=>'#c78a4a').nodeLabel(n=>n.kind).showNavInfo(false)}catch{note.textContent='3D недоступно в этом браузере';return}
 const draw=()=>{g.graphData({nodes:d.map((n,i)=>({id:i,kind:n.t+': '+n.v})),links:d.map((n,i)=>({source:n.p,target:i})).filter(l=>l.source!=null)});note.textContent=d.length?d.map(n=>n.v).join(' · '):'Нет данных — добавьте первую мысль'};
 new ResizeObserver(()=>g.width(box.clientWidth).height(box.clientHeight)).observe(box);
 const inp=field('Мысль'),sel=opts('Вид',s.p.split(','));const add=()=>{const v=inp.value.trim();if(!v)return;d.push({v,t:sel.value,p:d.length?d.length-1:null});inp.value='';set(k,d);draw()};inp.onkeydown=e=>e.key==='Enter'&&add();
 bar.append(inp,sel,btn('+ Мысль',add),btn('Убрать последнюю',()=>{d.pop();set(k,d);draw()}));draw()},

async nodes(el,s,k){const math=(await import(V+'mathjs/mathjs.bundle.js')),M=math.create(math.all);css(V+'litegraph/litegraph.css');await js(V+'litegraph/litegraph.core.min.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-lg'}),cv=h('canvas');box.append(cv);stage.append(box);
 LiteGraph.NODE_DEFAULT_BGCOLOR='#2a1a10';LiteGraph.NODE_DEFAULT_COLOR='#4a2c14';LiteGraph.NODE_DEFAULT_BOXCOLOR=AMBER;LiteGraph.LINK_COLOR=AMBER;
 lgTypes(M);const g=new LGraph(),gc=new LGraphCanvas(cv,g,{autoresize:false});gc.clear_background_color='rgba(20,13,9,.55)';gc.background_image=null;gc.render_canvas_border=false;gc.show_info=false;if(innerWidth<600)gc.ds.scale=.75;gc.default_connection_color_byType={number:AMBER,string:'#d9c07a'};gc.default_link_color=AMBER;
 const saved=get(k,null);if(saved)g.configure(saved);else{const[t1,t2]=s.p.split(','),a=LiteGraph.createNode(t1),b=LiteGraph.createNode(t2);a.pos=[20,60];b.pos=[220,160];g.add(a);g.add(b);a.connect(0,b,0)}
 /* без мыла: буфер в пикселях экрана, ds.scale и мышь остаются в CSS-пикселях */
 gc.ds.toCanvasContext=function(c){const q=this.scale*(devicePixelRatio||1);c.scale(q,q);c.translate(this.offset[0],this.offset[1])};
 new ResizeObserver(()=>{const w=box.clientWidth,hh=box.clientHeight,q=devicePixelRatio||1;if(!w||!hh)return;cv.style.width=w+'px';cv.style.height=hh+'px';gc.resize(Math.round(w*q),Math.round(hh*q));gc.draw(true,true)}).observe(box);g.start(200);
 const store=()=>set(k,g.serialize());cv.addEventListener('pointerup',()=>setTimeout(store));
 const names={'nox/const':'Число','nox/op':'Операция','nox/formula':'Формула','nox/watch':'Результат','nox/step':'Шаг'};
 bar.append(...s.p.split(',').map(t=>btn('+ '+names[t],()=>{const n=LiteGraph.createNode(t);const i=g._nodes.length;n.pos=[30+(i%3)*190,50+Math.floor(i/3)*110];g.add(n);store()})),btn('Убрать выбранное',()=>{Object.values(gc.selected_nodes||{}).forEach(n=>g.remove(n));store()}),btn('Скачать JSON',()=>save(s.id+'.json',JSON.stringify(g.serialize()),'application/json')))},

async dash(el,s,k){css(V+'gridstack/gridstack.min.css');await js(V+'gridstack/gridstack-all.js');await js(V+'echarts/echarts.min.js');const{bar,stage}=frame(el);const grid=h('div',{class:'grid-stack'});stage.append(grid);
 const names=s.p.split(','),d=get(k,{}),charts=[];
 const gs=GridStack.init({cellHeight:200,margin:6,column:12,columnOpts:{breakpoints:[{w:700,c:1}]},handle:'.nx-h'},grid);
 names.forEach((n,i)=>{const c=h('div',{class:'nx-chart'}),w=gs.addWidget({w:4,h:1,x:i*4,y:0});w.querySelector('.grid-stack-item-content').append(h('b',{class:'nx-h'},n),c);charts.push(c)});
 const inst=[];for(const c of charts)inst.push(await chartIn(c));
 const draw=()=>inst.forEach((ch,i)=>{const a=d[names[i]]||[];ch.setOption(a.length?{title:{show:false},grid:{left:32,right:8,top:12,bottom:20},xAxis:{type:'category',data:a.map((_,j)=>j+1),axisLabel:AXIS},yAxis:{type:'value',axisLabel:AXIS,splitLine:SPLIT},series:[{type:'line',smooth:true,areaStyle:{color:'rgba(232,162,84,.22)'},lineStyle:{color:AMBER},itemStyle:{color:AMBER},data:a}]}:{title:{text:'Нет данных',left:'center',top:'middle',textStyle:{color:'#c9b098',fontSize:13,fontWeight:400}},xAxis:{show:false},yAxis:{show:false},series:[]},true)});
 const sel=opts('Показатель',names),val=field('Значение',{type:'number'});
 bar.append(sel,val,btn('+ Замер',()=>{if(val.value==='')return;(d[sel.value]||=[]).push(+val.value);val.value='';set(k,d);draw()}),btn('Убрать последний',()=>{d[sel.value]?.pop();set(k,d);draw()}));draw()},

async draw(el,s,k){await js(V+'konva/konva.min.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-draw'});stage.append(box);
 const tall=['strip','croquis','poster','manga'].includes(s.p),W=tall?600:900,H=s.p==='strip'?1600:tall?900:600;
 const st=new Konva.Stage({container:box,width:10,height:10}),bg=new Konva.Layer({listening:false}),ly=new Konva.Layer();st.add(bg,ly);
 const L=(p,o={})=>bg.add(new Konva.Line({points:p,stroke:'#8a5a34',strokeWidth:2,...o})),R=(x,y,w,hh,o={})=>bg.add(new Konva.Rect({x,y,width:w,height:hh,stroke:'#8a5a34',strokeWidth:2,...o}));
 const cells=(a,b,pad=14)=>{for(let i=0;i<a;i++)for(let j=0;j<b;j++)R(pad+i*(W-pad)/a,pad+j*(H-pad)/b,(W-pad)/a-pad,(H-pad)/b-pad)};
 const paper=new Konva.Rect({width:W,height:H,fill:'rgba(24,15,10,.62)'});bg.add(paper);
 ({storyboard:()=>cells(3,2),panels:()=>{R(20,20,560,560);R(600,20,280,270);R(600,310,280,270)},manga:()=>cells(2,2,20),strip:()=>cells(1,4,24),
  thirds:()=>{for(const i of[1,2]){L([W*i/3,0,W*i/3,H]);L([0,H*i/3,W,H*i/3])}},persp:()=>{L([0,H/2,W,H/2],{stroke:AMBER});for(let a=0;a<=W;a+=90){L([80,H/2,a,H],{strokeWidth:1});L([W-80,H/2,a,0],{strokeWidth:1})}},
  grid:()=>{for(let x=0;x<=W;x+=30)L([x,0,x,H],{strokeWidth:.6});for(let y=0;y<=H;y+=30)L([0,y,W,y],{strokeWidth:.6})},blueprint:()=>{for(let x=0;x<=W;x+=45)L([x,0,x,H],{strokeWidth:.5,dash:[4,6]});for(let y=0;y<=H;y+=45)L([0,y,W,y],{strokeWidth:.5,dash:[4,6]});R(W-260,H-90,245,75)},
  onion:()=>{for(let i=0;i<5;i++){R(10+i*178,180,168,240);bg.add(new Konva.Text({x:16+i*178,y:188,text:'кадр '+(i+1),fill:'#c9b098'}))}},
  board:()=>{for(let i=0;i<8;i++)for(let j=0;j<8;j++)R(170+i*70,20+j*70,70,70,{fill:(i+j)%2?'#2e1d13':'#3d2718',strokeWidth:1})},
  hex:()=>{for(let i=0;i<11;i++)for(let j=0;j<7;j++)bg.add(new Konva.RegularPolygon({x:70+i*68,y:70+j*78+(i%2)*39,sides:6,radius:45,rotation:30,stroke:'#8a5a34'}))},
  phone:()=>{for(const x of[20,310,600]){R(x,20,270,560,{cornerRadius:30});R(x+100,32,70,8,{cornerRadius:4})}},poster:()=>{R(30,30,540,840);R(60,60,480,120,{dash:[8,6]});R(60,210,480,480,{dash:[8,6]});R(60,720,480,120,{dash:[8,6]})},
  croquis:()=>{bg.add(new Konva.Circle({x:300,y:100,radius:42,stroke:'#8a5a34',strokeWidth:2}));L([300,142,300,180]);L([230,200,370,200,335,400,360,480,240,480,265,400,230,200]);L([270,480,265,840]);L([330,480,335,840]);L([230,200,180,450]);L([370,200,420,450])},
  mood:()=>{R(20,20,360,340,{dash:[8,6]});R(400,20,230,160,{dash:[8,6]});R(650,20,230,340,{dash:[8,6]});R(400,200,230,380,{dash:[8,6]});R(20,380,360,200,{dash:[8,6]});R(650,380,230,200,{dash:[8,6]})}}[s.p]||(()=>{}))();
 const host=el.parentNode;const fit=()=>{let z=(box.clientWidth||300)/W;if(!tall&&innerWidth>900&&host.clientHeight>240)z=Math.min(z,(host.clientHeight-24)/H);box.style.maxWidth=(tall?600:Math.round(W*Math.min(z,1.6)))+'px';st.size({width:W*z,height:H*z});st.scale({x:z,y:z})};new ResizeObserver(fit).observe(host);fit();
 for(const j of get(k,[]))ly.add(Konva.Node.create(j));
 const store=()=>set(k,ly.getChildren().map(n=>n.toObject()));
 const tool=h('select',{'aria-label':'Инструмент'},...[['pen','Кисть'],['erase','Ластик'],['rect','Прямоугольник'],['text','Текст']].map(([v,t])=>h('option',{value:v},t))),color=h('input',{type:'color',value:AMBER,'aria-label':'Цвет'}),size=h('input',{type:'range',min:1,max:40,value:4,'aria-label':'Толщина'});
 let cur=null,p0;st.on('pointerdown',()=>{const p=ly.getRelativePointerPosition(),t=tool.value;p0=p;if(t==='text'){const v=prompt('Текст на листе');if(v){ly.add(new Konva.Text({x:p.x,y:p.y,text:v,fill:color.value,fontSize:14+ +size.value}));store()}return}
  cur=t==='rect'?new Konva.Rect({x:p.x,y:p.y,stroke:color.value,strokeWidth:+size.value}):new Konva.Line({points:[p.x,p.y,p.x,p.y],stroke:color.value,strokeWidth:t==='erase'?size.value*4:+size.value,lineCap:'round',lineJoin:'round',globalCompositeOperation:t==='erase'?'destination-out':'source-over'});ly.add(cur)});
 st.on('pointermove',()=>{if(!cur)return;const p=ly.getRelativePointerPosition();cur.className==='Rect'?cur.setAttrs({width:p.x-p0.x,height:p.y-p0.y}):cur.points(cur.points().concat(p.x,p.y))});
 st.on('pointerup pointercancel',()=>{if(cur){cur=null;store()}});
 const px=h('span',{class:'muted'},size.value+' px');size.addEventListener('input',()=>px.textContent=size.value+' px');
 bar.append(tool,h('span',{class:'muted'},'Цвет'),color,h('span',{class:'muted'},'Толщина'),size,px,h('span',{class:'muted'},'Лист '+W+' × '+H),btn('Отменить',()=>{ly.getChildren().at(-1)?.destroy();store()}),btn('Очистить',()=>{if(confirm('Стереть рисунок?')){ly.destroyChildren();store()}}),btn('Сохранить PNG',()=>{paper.fill('#1c120c');bg.draw();save(s.id+'.png',st.toDataURL({pixelRatio:4*W/st.width()}));paper.fill('rgba(24,15,10,.62)')}));
 const NAMES={Line:'Штрих',Rect:'Прямоугольник',Text:'Текст'};
 el.nxLayers=()=>ly.getChildren().map((n,i)=>({name:(n.getAttr('globalCompositeOperation')==='destination-out'?'Ластик':NAMES[n.className]||n.className)+' '+(i+1),color:n.stroke&&n.stroke()||n.fill&&n.fill(),visible:n.visible(),toggle:()=>{n.visible(!n.visible());store()},remove:()=>{n.destroy();store()}})).reverse()},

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

async wave(el,s,k){const[{default:W},{default:Rec}]=await Promise.all([import(V+'wavesurfer/wavesurfer.esm.js'),import(V+'wavesurfer/record.esm.js')]);const{bar,stage}=frame(el);
 const wv=h('div',{class:'nx-wave'}),msg=h('p',{class:'muted'},'Нет данных — запишите или откройте аудиофайл'),list=h('ul',{class:'nx-list'});stage.append(wv,msg,list);
 const ws=W.create({container:wv,height:110,waveColor:'#c78a4a',progressColor:'#ffd9a6',cursorColor:INK,barWidth:2}),r=ws.registerPlugin(Rec.create({scrollingWaveform:true}));
 let marks=get(k,[]),has=false,on=false;const draw=()=>list.replaceChildren(...(marks.length?marks.map((m,i)=>h('li',{},btn(`${Math.floor(m.t/60)}:${String(Math.floor(m.t%60)).padStart(2,'0')}`,()=>has&&ws.setTime(m.t)),h('span',{},m.c+(m.n?' — '+m.n:'')),btn('×',()=>{marks.splice(i,1);set(k,marks);draw()},{'aria-label':'Убрать метку'}))):[h('li',{class:'muted'},'Меток пока нет')]));
 ws.on('ready',()=>{has=true;msg.textContent=''});r.on('record-end',b=>ws.loadBlob(b));
 const rec=btn('● Запись',async()=>{if(on){r.stopRecording();on=false;rec.textContent='● Запись';return}try{await r.startRecording();on=true;rec.textContent='■ Стоп';msg.textContent=''}catch{msg.textContent='Микрофон недоступен'}});
 const cat=opts('Вид метки',s.p.split(',')),note=field('Заметка');
 bar.append(rec,file('Открыть файл','audio/*',f=>ws.loadBlob(f)),btn('▶ / ❚❚',()=>has&&ws.playPause()),cat,note,btn('+ Метка',()=>{marks.push({t:has?ws.getCurrentTime():0,c:cat.value,n:note.value.trim()});note.value='';set(k,marks);draw()}));draw()},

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

async scene3d(el,s,k){const T=await import(V+'three/three.module.js');const{bar,stage}=frame(el);const box=h('div',{class:'nx-3d'}),note=h('p',{class:'muted'});stage.append(box,note);
 let r;try{r=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})}catch{note.textContent='3D недоступно в этом браузере';return}
 const sc=new T.Scene(),cam=new T.PerspectiveCamera(45,1,.1,100);sc.add(new T.GridHelper(12,12,'#8a5a34','#3a281c'),new T.HemisphereLight('#fff1dc','#2a1a10',2.2));const g=new T.Group();sc.add(g);box.append(r.domElement);
 const G={box:['Куб',()=>new T.BoxGeometry(1,1,1)],sphere:['Шар',()=>new T.SphereGeometry(.6,32,16)],cylinder:['Цилиндр',()=>new T.CylinderGeometry(.5,.5,1.2,32)],cone:['Конус',()=>new T.ConeGeometry(.6,1.3,32)],torus:['Тор',()=>new T.TorusGeometry(.5,.2,16,48)]};
 let d=get(k,[]),az=.7,ht=5;const col=h('input',{type:'color',value:AMBER,'aria-label':'Цвет'});
 const draw=()=>{cam.position.set(Math.sin(az)*9,ht,Math.cos(az)*9);cam.lookAt(0,0,0);r.render(sc,cam)};
 const build=()=>{g.clear();for(const o of d){const m=new T.Mesh(G[o.t][1](),new T.MeshStandardMaterial({color:o.c}));m.position.set(o.x,.65*(o.scale||1),o.z);m.scale.setScalar(o.scale||1);m.rotation.y=o.turn||0;g.add(m)}note.textContent=d.length?'Фигур: '+d.length+' · тяните, чтобы повернуть':'Нет данных — добавьте фигуру';draw()};
 r.setPixelRatio(Math.min(3,Math.max(2,devicePixelRatio||1)));new ResizeObserver(()=>{const w=box.clientWidth||300,hh=box.clientHeight||300;r.setSize(w,hh);cam.aspect=w/hh;cam.updateProjectionMatrix();draw()}).observe(box);
 let p;box.onpointerdown=e=>{p=[e.clientX,e.clientY];box.setPointerCapture(e.pointerId)};box.onpointermove=e=>{if(!p)return;az-=(e.clientX-p[0])/150;ht=Math.max(1,Math.min(12,ht+(e.clientY-p[1])/30));p=[e.clientX,e.clientY];draw()};box.onpointerup=()=>p=null;
 bar.append(...s.p.split(',').map(t=>btn('+ '+G[t][0],()=>{const n=d.length;d.push({t,c:col.value,x:(n%5-2)*1.5,z:(Math.floor(n/5)%5-2)*1.5});set(k,d);build()})),col,btn('Отменить',()=>{d.pop();set(k,d);build()}),btn('Сохранить PNG',()=>{sc.background=new T.Color('#140d09');draw();save(s.id+'.png',r.domElement.toDataURL());sc.background=null;draw()}));build();
 const{Pane}=await import(V+'tweakpane/tweakpane.js'),host=h('div',{class:'nx-pane'});stage.append(host);const pane=new Pane({container:host,title:'Последняя фигура и камера'}),P={x:0,z:0,scale:1,turn:0,height:ht};
 const last=()=>d[d.length-1];for(const[key,min,max,label]of[['x',-5,5,'сдвиг X'],['z',-5,5,'сдвиг Z'],['scale',.3,3,'размер'],['turn',0,6.28,'поворот']])pane.addBinding(P,key,{min,max,label}).on('change',e=>{const o=last();if(!o)return;o[key]=e.value;set(k,d);build()});
 pane.addBinding(P,'height',{min:1,max:12,label:'камера'}).on('change',e=>{ht=e.value;draw()})},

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

async map(el,s,k){css(V+'leaflet/leaflet.css');await js(V+'leaflet/leaflet.js');const[{feature},w]=await Promise.all([import(V+'world/topojson.bundle.js'),fetch(V+'world/countries-110m.json').then(r=>r.json())]);const{bar,stage}=frame(el);
 const box=h('div',{class:'nx-map'}),list=h('ul',{class:'nx-list'});stage.append(box,list);const m=L.map(box,{attributionControl:false,minZoom:0,zoomSnap:0,worldCopyJump:true}).setView([25,10],1);
 /* размер контейнера известен только после раскладки: пересчитываем и растягиваем мир на всю ширину */
 let touched=false;box.addEventListener('pointerdown',()=>touched=true);box.addEventListener('wheel',()=>touched=true,{passive:true});
 new ResizeObserver(()=>{if(!box.clientWidth)return;m.invalidateSize({animate:false});if(!touched)m.setView([25,10],Math.log2(Math.max(box.clientWidth,box.clientHeight*1.4)/256),{animate:false})}).observe(box);
 const world=feature(w,w.objects.countries);
 /* контуры через 180° разворачиваем, иначе по карте идут горизонтальные линии; Антарктиду не рисуем */
 world.features=world.features.filter(f=>f.properties?.name!=='Antarctica');
 const unwrap=r=>{for(let i=1;i<r.length;i++){while(r[i][0]-r[i-1][0]>180)r[i][0]-=360;while(r[i][0]-r[i-1][0]<-180)r[i][0]+=360}};
 const flat=structuredClone(world);flat.features.forEach(f=>(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates).forEach(p=>p.forEach(unwrap)));
 L.geoJSON(flat,{style:{color:'#c78a4a',weight:1,fillColor:'#3a2416',fillOpacity:.88}}).addTo(m);
 const d=get(k,[]),g=L.layerGroup().addTo(m),cat=opts('Вид точки',s.p.split(',')),txt=field('Название точки');
 const draw=()=>{g.clearLayers();d.forEach(p=>L.circleMarker([p.a,p.o],{radius:7,color:INK,fillColor:AMBER,fillOpacity:1}).bindTooltip(h('span',{},p.n)).addTo(g));if(d.length>1)L.polyline(d.map(p=>[p.a,p.o]),{color:AMBER,dashArray:'5 6'}).addTo(g);
  list.replaceChildren(...(d.length?d.map((p,i)=>h('li',{},h('span',{},p.n),btn('×',()=>{d.splice(i,1);set(k,d);draw()},{'aria-label':'Убрать точку'}))):[h('li',{class:'muted'},'Нет данных — нажмите на карту, чтобы поставить точку')]))};
 if(s.id==='STD-88'){const gl=h('div',{class:'nx-globe'});gl.hidden=true;stage.insertBefore(gl,list);let G;
  bar.append(btn('Глобус',async()=>{gl.hidden=!gl.hidden;box.hidden=!gl.hidden;if(gl.hidden){m.invalidateSize();return}
   if(!G){await js(V+'globe/globe.gl.min.js');try{G=Globe()(gl).backgroundColor('#140d09').showAtmosphere(true).atmosphereColor('#e8a254').polygonsData(feature(w,w.objects.countries).features).polygonCapColor(()=>'#3a2416').polygonSideColor(()=>'#241509').polygonStrokeColor(()=>'#a86d3c').pointColor(()=>AMBER).pointLat('a').pointLng('o').pointAltitude(.04).pointRadius(.6).pointLabel(p=>h('span',{},p.n).outerHTML)}catch{gl.textContent='3D недоступно в этом браузере';return}}
   G.width(gl.clientWidth).height(420).pointsData([...d])}))}
 m.on('click',e=>{d.push({a:e.latlng.lat,o:e.latlng.lng,n:cat.value+': '+(txt.value.trim()||d.length+1)});txt.value='';set(k,d);draw()});bar.append(cat,txt);draw()},

async gallery(el){const{bar,stage}=frame(el);const grid=h('div',{class:'nx-gal'}),msg=h('p',{class:'muted'},'Нет данных — добавьте свои изображения (остаются только в этой вкладке)');stage.append(msg,grid);
 bar.append(h('label',{class:'nx-file'},'Добавить изображения',h('input',{type:'file',accept:'image/*',multiple:'',onchange:e=>{for(const f of e.target.files){const u=URL.createObjectURL(f);grid.append(h('a',{href:u,download:f.name},h('img',{src:u,alt:f.name})));msg.textContent=''}}})))},

async player(el,s){await js(V+'media-chrome/media-chrome.iife.js');const{bar,stage}=frame(el);const msg=h('p',{class:'muted'},'Нет данных — откройте свой видеофайл'),v=h('video',{slot:'media',playsinline:''});
 const mc=h('media-controller',{},v,h('media-control-bar',{},h('media-play-button'),h('media-time-range'),h('media-time-display',{showduration:''}),h('media-mute-button'),h('media-fullscreen-button')));stage.append(msg,mc);
 bar.append(file('Открыть видео','video/*,audio/*',f=>{v.src=URL.createObjectURL(f);msg.textContent=f.name}),btn('Кадр в PNG',()=>{if(!v.videoWidth)return;const c=h('canvas',{width:v.videoWidth,height:v.videoHeight});c.getContext('2d').drawImage(v,0,0);save(s.id+'.png',c.toDataURL())}))}
};
export async function mount(el,s){const box=h('div',{class:'nx-tool','data-engine':s.e});el.replaceChildren(box);
 try{await E[s.e](box,s,'nx.std.'+s.id)}catch(e){console.error(e);box.append(h('p',{class:'muted'},'Инструмент не загрузился. Обновите страницу.'))}}

/* Оболочка студии: рейка инструментов, параметры, слои, история, свойства, хроника. Только настоящее состояние страницы. */
const I={pen:'M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3',erase:'M4 16l9-10 7 6-7 8H9zM9 11l7 6M13 20h7',rect:'M4 6h16v12H4z',text:'M5 6h14M12 6v13M9 19h6',plus:'M12 5v14M5 12h14',minus:'M5 12h14',
 save:'M12 4v11M7 11l5 5 5-5M5 20h14',open:'M12 16V5M7 9l5-5 5 5M5 20h14',undo:'M9 7L4 12l5 5M4 12h10a6 6 0 016 6',trash:'M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13',play:'M8 5l11 7-11 7z',rec:'M12 7a5 5 0 100 10 5 5 0 000-10z',
 full:'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5',back:'M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15 9h.01',grid:'M4 4h16v16H4zM9.3 4v16M14.7 4v16M4 9.3h16M4 14.7h16',panel:'M4 5h16v14H4zM15 5v14',dot:'M12 8a4 4 0 100 8 4 4 0 000-8zM12 3v3M12 18v3M3 12h3M18 12h3',out:'M14 4h6v6M20 4l-9 9M18 14v6H4V6h6',bold:'M7 5h6a3.5 3.5 0 010 7H7zM7 12h7a3.5 3.5 0 010 7H7z',ital:'M10 5h8M6 19h8M14 5l-4 14',head:'M6 5v14M18 5v14M6 12h12',list:'M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01',redo:'M20 12a8 8 0 11-3-6.2M20 4v5h-5'};
const icon=n=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),p=document.createElementNS(s.namespaceURI,'path');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');p.setAttribute('d',I[n]||I.dot);s.append(p);return s};
const guess=t=>t==='Жирный'?'bold':t==='Курсив'?'ital':t==='Заголовок'?'head':t==='Список'?'list':/Скачать|Сохранить|PNG|CSV/i.test(t)?'save':/Открыть|Добавить изобр/i.test(t)?'open':/Отмен|Вернуть/i.test(t)?'undo':/Убрать|Удалить|Очистить/i.test(t)?'trash':/Запись$|●/.test(t)&&/●/.test(t)?'rec':/▶|Запустить/.test(t)?'play':/^\+/.test(t)?'plus':'dot';
const KIND={app:'Встроенный инструмент',table:'Таблица',doc:'Документ',slides:'Слайды',flow:'Схема',kanban:'Доска',graph:'Граф',forge:'3D-граф',nodes:'Узлы',dash:'Показатели',draw:'Холст',code:'Код',calc:'Расчёты',wave:'Звук',crop:'Кадрирование',scene3d:'3D-сцена',gantt:'График',cal:'Календарь',map:'Карта',gallery:'Галерея',player:'Плеер'};
const el=(t,p={},...c)=>{const e=Object.assign(document.createElement(t),p);e.append(...c);return e};
const raw=k=>{try{return localStorage.getItem(k)}catch{return null}};
const parse=v=>{try{return JSON.parse(v)}catch{return null}};
const hm=t=>new Date(t).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit',second:'2-digit'});

/* элементы состояния как «слои» */
function items(s,state,work){
 const q=sel=>[...work.querySelectorAll(sel)].map(e=>({name:e.textContent.trim()})).filter(x=>x.name);
 if(s.e==='doc')return q('.tiptap > *');
 if(s.e==='code')return q('.cm-line').map((x,i)=>({name:(i+1)+'  '+x.name}));
 if(s.e==='slides')return q('.nx-chips button');
 if(s.e==='flow')return (work.querySelector('.nx-src')?.value||'').split('\n').filter(x=>x.trim()).map(name=>({name:name.trim()}));
 if(s.e==='calc')return [{name:'f(x) = '+(work.querySelector('.nx-bar input, .nx-stage input')?.value||document.querySelector('#param input')?.value||'')}];
 if(s.e==='gallery')return [...work.querySelectorAll('.nx-gal img')].map(i=>({name:i.alt}));
 if(!state)return [];
 if(s.e==='kanban')return s.p.split(',').map((c,i)=>({name:c+' · '+(state[i]?.length||0),n:state[i]?.length||0})).filter(x=>x.n);
 if(s.e==='dash')return Object.entries(state).filter(([,a])=>a.length).map(([n,a])=>({name:n+' · замеров: '+a.length}));
 if(s.e==='nodes')return (state.nodes||[]).map(n=>({name:(n.title||n.type.replace('nox/',''))+' #'+n.id}));
 if(!Array.isArray(state))return [];
 return state.map((x,i)=>({name:String(x.data?(x.data.label||(x.data.source?'связь':x.data.id)):x.n||x.name||x.title||x.c||x.v||x.f0||x.t||(s.e==='table'?'Строка ':'Элемент ')+(i+1))}));
}

export function shell(s,work){
 const $=i=>document.getElementById(i),root=$('shell'),rail=$('rail'),param=$('param');
 const key='nx.std.'+s.id+(s.e==='gantt'?'.g':''),hkey='nx.hist.'+s.id;
 let hist=(parse(raw(hkey))||[]),timer;
 const now=raw(key);
 if(!hist.length||hist.at(-1).v!==now)hist.push({t:Date.now(),v:now,l:'Открыто'});
 let cur=hist.length-1;
 const keep=()=>{hist=hist.slice(-20);cur=Math.min(cur,hist.length-1);try{localStorage.setItem(hkey,JSON.stringify(hist))}catch{}};
 const size=v=>{const x=parse(v);return Array.isArray(x)?(s.e==='kanban'?x.flat().length:x.length):x&&typeof x==='object'?Object.values(x).flat().length:null};
 const blank=v=>v==null||v==='[]'||v==='{}'||(s.e==='kanban'&&size(v)===0);
 const restore=i=>{const e=hist[i];if(!e||e.v===raw(key))return;try{e.v==null?localStorage.removeItem(key):localStorage.setItem(key,e.v);sessionStorage.setItem(hkey,i)}catch{}location.reload()};
 const back=+(sessionStorage.getItem(hkey)??-1);sessionStorage.removeItem(hkey);
 if(back>=0&&hist[back]){if(hist.at(-1).l==='Открыто'&&hist.length>1&&hist.at(-1).v===hist[back].v)hist.pop();cur=back}

 function panels(){
  if(!work.isConnected)return;
  const state=parse(raw(key)),layers=work.firstChild?.nxLayers?.()||items(s,state,work);
  $('layers').replaceChildren(...(layers.length?layers.slice(0,200).map(x=>{const li=el('li',{},el('i'),el('span',{textContent:x.name,title:x.name}));if(x.color)li.firstChild.style.background=x.color;
    if(x.toggle)li.append(el('button',{type:'button',textContent:x.visible?'Скрыть':'Показать',onclick:x.toggle}),el('button',{type:'button',textContent:'×',ariaLabel:'Удалить слой',onclick:x.remove}));return li}):[el('li',{className:'muted',textContent:'Нет данных'})]));
  const entry=(e,i)=>el('button',{type:'button',ariaCurrent:String(i===cur),title:'Вернуться к этому состоянию',onclick:()=>restore(i)},el('span',{textContent:e.l}),el('span',{className:'muted',textContent:hm(e.t)}));
  const list=hist.map(entry);
  $('hist').replaceChildren(...(s.e==='app'?[el('li',{className:'muted',textContent:'Нет данных — инструмент ведёт историю внутри себя'})]:list.slice().reverse().map(b=>el('li',{},b))));
  $('tl').replaceChildren(...(s.e==='app'?[el('p',{className:'muted',textContent:'Нет данных — хроника ведётся внутри инструмента'})]:hist.map(entry)));
  $('tl').scrollLeft=1e6;
  const saved=raw(key),changed=[...hist].reverse().find(e=>e.l!=='Открыто');
  const rows=[['Тип',KIND[s.e]||s.e],['Элементов',layers.length||'Нет данных'],['Сохранено',saved==null?'Нет данных':(new Blob([saved]).size/1024).toFixed(1)+' КБ'],['Изменено',changed?hm(changed.t):'Нет данных'],['Холст',work.clientWidth+' × '+work.clientHeight]];
  $('props').replaceChildren(...rows.flatMap(([a,b])=>[el('dt',{textContent:a}),el('dd',{textContent:b})]));
 }
 const later=()=>{clearTimeout(timer);timer=setTimeout(panels,150)};
 const onState=e=>{if(!work.isConnected){removeEventListener('nx:state',onState);return}if(e.detail!==key&&e.detail!=='nx.std.'+s.id)return;
  const v=raw(key),prev=hist[cur]?.v;
  if(v!==prev&&!(blank(v)&&blank(prev))&&(v?.length||0)<400000){const a=size(prev)??0,b=size(v);const l=b==null||b===a?'Правка':b>a?'Добавлено: '+(b-a):'Убрано: '+(a-b);
   /* непрерывный набор текста — одна запись */
   if(l==='Правка'&&hist[cur].l==='Правка'&&cur===hist.length-1&&Date.now()-hist[cur].t<4000)hist[cur]={t:Date.now(),v,l};else{hist=hist.slice(0,cur+1);hist.push({t:Date.now(),v,l});cur=hist.length-1}
   keep()}
  later()};
 addEventListener('nx:state',onState);keep();panels();

 /* рейка */
 const tool=(name,label,fn,extra={})=>{const b=el('button',{type:'button',title:label,onclick:fn,...extra},icon(name),el('span',{textContent:label.replace(/^[+●▶]\s*(\/ ❚❚)?\s*/,'')||label}));rail.append(b);return b};
 function ready(){
  if(!work.isConnected)return;
  const box=work.firstChild,bar=box?.querySelector(':scope > .nx-bar');
  if(bar){param.replaceChildren(bar);
   const sel=bar.querySelector('select[aria-label="Инструмент"]');
   if(sel){sel.classList.add('s-hide');const bs=[...sel.options].map(o=>tool(o.value,o.text.replace('Прямоугольник','Прямоуг.'),()=>{sel.value=o.value;bs.forEach((b,i)=>b.ariaPressed=String(sel.options[i].value===o.value))},{ariaPressed:String(o.value===sel.value)}));rail.append(el('hr'))}
   for(const src of bar.querySelectorAll(':scope > button, :scope > .nx-file')){const label=src.textContent.trim();if(!label||/^[\d,:.]+$|^A4$/.test(label))continue;
    const b=tool(guess(label),label,()=>(src.querySelector('input')||src).click());src.classList.add('s-hide');
    new MutationObserver(()=>{const t=src.textContent.trim();b.title=t;b.lastChild.textContent=t.replace(/^[+●■▶]\s*/,'')}).observe(src,{childList:true,characterData:true,subtree:true})}
   if(rail.lastChild&&rail.lastChild.tagName!=='HR')rail.append(el('hr'));
   if(!bar.querySelector(':scope > :not(.s-hide)'))bar.append(el('span',{className:'muted',textContent:KIND[s.e]+' · инструменты — на рейке'}))}
  else param.replaceChildren(el('span',{className:'muted',textContent:KIND[s.e]+' · параметры внутри инструмента'}));
  const frame=box?.querySelector(':scope > iframe');
  if(frame){tool('redo','Заново',()=>{frame.src=frame.src});tool('out','Отдельно',()=>open(frame.src,'_blank','noopener'))}
  else{
   tool('undo','Шаг назад',()=>restore(cur-1));tool('redo','Шаг вперёд',()=>restore(cur+1));
   tool('save','Экспорт JSON',()=>{const v=raw(key);if(v==null){alert('Нет данных для экспорта');return}const u=URL.createObjectURL(new Blob([v],{type:'application/json'}));el('a',{href:u,download:s.id+'.json'}).click()});
   const inp=el('input',{type:'file',accept:'.json,application/json',hidden:true,onchange:async()=>{const f=inp.files[0];if(!f)return;const v=await f.text(),x=parse(v),old=parse(raw(key));
     if(x==null||(old!=null&&(typeof x!==typeof old||Array.isArray(x)!==Array.isArray(old)))){alert('Файл не подходит для этой студии');return}
     try{localStorage.setItem(key,v)}catch{}location.reload()}});
   tool('open','Импорт JSON',()=>inp.click());rail.append(inp)}
  rail.append(el('hr'));
  tool('full','Во весь экран',()=>document.fullscreenElement?document.exitFullscreen():$('stu').requestFullscreen?.());
  let dim=0;tool('back','Подложка',()=>{root.classList.remove('dim'+dim);dim=(dim+1)%3;root.classList.add('dim'+dim)});
  tool('grid','Направля\u00ADющие',e=>{const b=e.currentTarget;b.ariaPressed=String(root.classList.toggle('guides'))},{ariaPressed:'false'});
  tool('panel','Панели',()=>root.classList.toggle('nodock'),{className:'s-dockbtn'});
  work.addEventListener('input',later);work.addEventListener('change',later);
  new MutationObserver(later).observe(work,{childList:true,subtree:true,characterData:true});
  new ResizeObserver(later).observe(work);
  panels();
 }
 return{ready};
}
