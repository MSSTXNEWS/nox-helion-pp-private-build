'use strict';
const $=s=>document.querySelector(s), esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const mem={}; const store={get(k,d){try{const v=localStorage.getItem('br.'+k);return v?JSON.parse(v):(mem[k]??d)}catch{return mem[k]??d}},set(k,v){mem[k]=v;try{localStorage.setItem('br.'+k,JSON.stringify(v))}catch{}}};
let ctl=new AbortController(), calm=false;
const toast=t=>{const e=$('#toast');e.textContent=t;e.classList.add('on');clearTimeout(e._h);e._h=setTimeout(()=>e.classList.remove('on'),3200)};
const get=async u=>{const r=await fetch(u,{signal:ctl.signal});if(!r.ok)throw Error('HTTP '+r.status);return r.json()};
const nd=e=>`<span class="mu">Нет данных${e?' · '+esc(e.message||e):''}</span>`;
/* виджеты: id,название,x,y,w,h, уникальная форма/движение, html */
const W=[
['core','Ядро',0,0,3,5,{r:'50% 50% 16px 16px / 34% 34% 16px 16px',d:'11s',sp:'8s',fx:'orbit'},'<div id="core"><canvas></canvas></div>'],
['casc','Каскад по паспорту 17.12',3,0,6,5,{clip:'polygon(18px 0,calc(100% - 18px) 0,100% 18px,100% calc(100% - 18px),calc(100% - 18px) 100%,18px 100%,0 calc(100% - 18px),0 18px)',r:'0',d:'13s',rot:'.08deg',sp:'18s',fx:'flow'},'<div id="casc"></div><div class="row"><button class="go" id="run">Показать порядок хода</button><input id="srv" placeholder="адрес сервера NOX, https://…"><button id="ping">Проверить</button></div><div id="cst" class="mu">Демонстрация порядка, не живой ход. Статус сервера: нет данных.</div>'],
['adv','Советник ADVISOR-5',9,0,3,5,{r:'6px 40px 6px 40px',d:'8s',x:'-2px',fx:'rise'},'<div class="row"><input id="tn" placeholder="задача"><button id="tadd">+</button></div><div class="mu">Оценка: цель 30 · польза 25 · срочность 20 · реализуемость 15 · экономия 10</div><ul id="top5"></ul>'],
['wx','Погода',0,5,3,3,{r:'40px 6px 40px 6px',d:'10s',g:'200deg',fx:'rain'},'<div class="row"><input id="city" value="Севастополь"><button id="wgo">↻</button></div><div id="wout">…</div>'],
['fx','Курсы',3,5,2,3,{clip:'polygon(0 0,100% 0,100% 82%,88% 100%,0 100%)',r:'4px',d:'7s',rot:'-.2deg',fx:'bars'},'<div id="rates">…</div>'],
['cmds','Скрипты и макросы',5,5,4,4,{r:'2px 2px 28px 28px',d:'14s',sp:'22s',fx:'matrix'},'<div class="row"><select id="mac"></select><button class="go" id="mrun">Запустить</button><button id="msave">Сохранить</button></div><textarea id="mtext" rows="3"></textarea><div class="mu">Одна команда на строке. Макрос выполняется по порядку, STOP прерывает.</div><ul id="log"></ul>'],
['js','Песочница JS',9,5,3,4,{clip:'polygon(14px 0,100% 0,100% calc(100% - 14px),calc(100% - 14px) 100%,0 100%,0 14px)',r:'0',d:'12s',fx:'grid'},'<textarea id="code" rows="5">let s=0;\nfor(let i=1;i<=100;i++) s+=i;\nconsole.log("сумма", s)</textarea><button class="go" id="exec">Выполнить</button><textarea id="out" rows="3" readonly></textarea>'],
['find','Поиск знаний',0,8,5,4,{r:'30px',d:'9s',x:'2px',fx:'radar'},'<div class="row"><input id="q" placeholder="что найти"><select id="src" style="flex:0 0 130px"><option value="wiki">Википедия</option><option value="hf">Модели HF</option><option value="gh">Репозитории</option></select><button class="go" id="fgo">Найти</button></div><ul id="res"></ul>'],
['notes','Блокнот',9,9,3,3,{r:'4px 34px 4px 4px',d:'15s',rot:'.3deg',g:'120deg',fx:'embers'},'<textarea id="note" style="flex:1" placeholder="пишите — сохраняется само"></textarea><button id="nx">Скопировать NOX-SYNC</button>'],
['timer','Таймер и калькулятор',5,9,2,3,{r:'50% / 14%',d:'6s',fx:'ring'},'<div class="big" id="tm">00:00</div><div class="row"><button data-t="5">5</button><button data-t="25">25</button><button data-t="0">сброс</button></div><input id="calc" placeholder="(120+35)*4"><div id="cres" class="mu"></div>'],
['music','Музыка',7,9,2,3,{clip:'ellipse(72% 100% at 50% 50%)',r:'26px',d:'8.5s',fx:'none'},'<input type="file" id="af" accept="audio/*"><audio id="au" controls style="width:100%;height:30px"></audio><canvas id="spec" height="60" style="width:100%"></canvas>'],
['sys','Датчики этого устройства',0,12,4,3,{r:'8px',d:'16s',sp:'6s',fx:'wave'},'<div class="row"><div><div class="big" id="fps">–</div><span class="mu">кадров/с</span></div><div><div class="big" id="mem">–</div><span class="mu">МБ памяти</span></div><div><div class="big" id="net">–</div><span class="mu">сеть</span></div></div><div class="mu" id="dev"></div>'],
['git','Изменения в репозитории',4,12,4,3,{clip:'polygon(0 12px,12px 0,45% 0,calc(45% + 12px) 12px,100% 12px,100% 100%,0 100%)',r:'0',d:'10.5s',x:'-1px',fx:'graph'},'<ul id="commits" style="margin-top:10px">…</ul>'],
['free','Внешние советники',8,12,4,3,{r:'22px 22px 4px 4px',d:'9.5s',fx:'stars'},'<ul id="free"></ul>']];
const PHONE=innerWidth<800, grid=PHONE?{makeWidget(){},on(){},getGridItems:()=>[]}:GridStack.init({column:12,cellHeight:72,margin:0,handle:'h3'},'#g');
if(PHONE)$('#g').className='phone';
const saved=store.get('layout',{}), fxs=[];
W.forEach(([id,title,x,y,w,h,s,html],i)=>{
 const el=document.createElement('div');el.className='grid-stack-item';el.setAttribute('gs-id',id);
 const p=saved[id]||{x,y,w,h};for(const k of ['x','y','w','h'])el.setAttribute('gs-'+k,p[k]);
 const v=[['d',s.d],['dl',-i*1.3+'s'],['sp',s.sp||(11+i)+'s'],['clip',s.clip],['r',s.r],['x',s.x],['rot',s.rot],['g',s.g||(140+i*17)+'deg']].filter(a=>a[1]).map(a=>'--'+a[0]+':'+a[1]).join(';');
 el.innerHTML=`<div class="grid-stack-item-content"><section class="card" id="w-${id}" style="${v}"><div class="bg"></div><canvas class="fx"></canvas><h3><span>${title}</span><span>⠿</span></h3><div class="b">${html}</div></section></div>`;
 $('#g').appendChild(el);grid.makeWidget(el);fxs.push({c:el.querySelector('canvas.fx'),k:s.fx,p:null});});
grid.on('change',()=>{const o={};grid.getGridItems().forEach(e=>{const n=e.gridstackNode;o[n.id]={x:n.x,y:n.y,w:n.w,h:n.h}});if(grid.getColumn()===12)store.set('layout',o)});
$('#reset').onclick=()=>{store.set('layout',{});location.reload()};
/* собственная анимация каждой карточки */
const R=Math.random, TAU=Math.PI*2;
function drawFx(f,t){const c=f.c,w=c.clientWidth,h=c.clientHeight;if(!w)return;if(c.width!==w||c.height!==h){c.width=w;c.height=h;f.p=null}const g=c.getContext('2d');g.clearRect(0,0,w,h);const P=f.p||(f.p=Array.from({length:44},()=>({x:R(),y:R(),s:R(),v:.3+R()})));g.fillStyle=g.strokeStyle='#e8a254';g.lineWidth=1;const k=f.k;
 if(k==='rain')for(const p of P){const y=(p.y+t*p.v*.25)%1*h;g.globalAlpha=.25+p.s*.4;g.fillRect(p.x*w,y,1,9)}
 else if(k==='embers'||k==='rise')for(const p of P){const y=h-((p.y+t*p.v*.06)%1)*h;g.globalAlpha=(y/h)*.8;g.beginPath();g.arc(p.x*w+Math.sin(t*p.v+p.s*9)*12,y,k==='rise'?p.s*3:p.s*1.8,0,TAU);g.fill()}
 else if(k==='stars')for(const p of P){g.globalAlpha=.2+.8*Math.abs(Math.sin(t*p.v+p.s*9));g.fillRect(p.x*w,p.y*h,2,2)}
 else if(k==='bars')for(let i=0;i<22;i++){const v=(.5+.5*Math.sin(t*1.3+i*.7))*h*.32;g.globalAlpha=.28;g.fillRect(i*w/22+2,h-v,w/22-4,v)}
 else if(k==='wave')for(let j=0;j<3;j++){g.globalAlpha=.5-j*.13;g.beginPath();for(let x=0;x<=w;x+=6)g.lineTo(x,h*.82+Math.sin(x*.02+t*(1+j*.6)+j)*12+Math.sin(x*.051-t*2)*5);g.stroke()}
 else if(k==='radar'){const cx=w*.86,cy=h*.3;for(let i=1;i<5;i++){g.globalAlpha=.2;g.beginPath();g.arc(cx,cy,i*26,0,TAU);g.stroke()}g.globalAlpha=.5;g.beginPath();g.moveTo(cx,cy);g.arc(cx,cy,104,t,t+.5);g.fill()}
 else if(k==='matrix')for(let i=0;i<20;i++){const p=P[i],y=(p.y+t*p.v*.12)%1*h;for(let j=0;j<8;j++){g.globalAlpha=.35-j*.04;g.fillText(((i*7+j+(t*6|0))%16).toString(16),i*w/20,y-j*11)}}
 else if(k==='grid'){g.globalAlpha=.22;const o=(t*14)%28;for(let y=h*.55;y<h;y+=10){g.beginPath();g.moveTo(0,y+o/3);g.lineTo(w,y+o/3);g.stroke()}for(let i=-8;i<=8;i++){g.beginPath();g.moveTo(w/2+i*14,h*.55);g.lineTo(w/2+i*70,h);g.stroke()}}
 else if(k==='ring'){for(let i=0;i<3;i++){g.globalAlpha=.4-i*.1;g.beginPath();g.arc(w/2,h*.24,40+i*9,t*(i+1)*.6,t*(i+1)*.6+4);g.stroke()}}
 else if(k==='graph'){g.globalAlpha=.3;let px,py;P.slice(0,18).forEach((p,i)=>{const x=(p.x+Math.sin(t*.2+i)*.03)*w,y=(p.y+Math.cos(t*.3+i)*.05)*h;if(px!=null){g.beginPath();g.moveTo(px,py);g.lineTo(x,y);g.stroke()}g.fillRect(x-2,y-2,4,4);px=x;py=y})}
 else if(k==='flow')for(const p of P){const x=((p.x+t*p.v*.08)%1)*w;g.globalAlpha=.5*p.s;g.fillRect(x,p.y*h,18*p.v,1)}
 else if(k==='orbit')for(let i=0;i<16;i++){const p=P[i],a=t*p.v*.5+i,rr=w*.25+p.s*w*.25;g.globalAlpha=.6;g.fillRect(w/2+Math.cos(a)*rr,h*.45+Math.sin(a)*rr*.35,2,2)}
 g.globalAlpha=1}
function coreDraw(t){const c=$('#core canvas'),w=c.clientWidth,h=c.clientHeight;if(c.width!==w){c.width=w;c.height=h}c.height!==h&&(c.height=h);const g=c.getContext('2d'),x=w/2,y=h/2,r=Math.min(w,h)*.3;g.clearRect(0,0,w,h);
 const gr=g.createRadialGradient(x,y,r*.9,x,y,r*1.7);gr.addColorStop(0,'#ffb45ccc');gr.addColorStop(.25,'#b3451f66');gr.addColorStop(1,'#0000');g.fillStyle=gr;g.fillRect(0,0,w,h);
 g.fillStyle='#030202';g.beginPath();for(let a=0;a<=TAU+.01;a+=.05){const k=r*(1+.02*Math.sin(a*7+t*1.6)+.015*Math.sin(a*13-t*2.3));g.lineTo(x+Math.cos(a)*k,y+Math.sin(a)*k)}g.fill();
 for(let i=0;i<3;i++){g.strokeStyle=['#ffd49a','#e8a254','#b35d1f'][i];g.lineWidth=2-i*.4;g.beginPath();g.ellipse(x,y,r*(1.25+i*.16),r*(.34+i*.1),t*(.12+i*.07)*(i%2?-1:1),t*(1+i*.3),t*(1+i*.3)+4.6);g.stroke()}
 const d=new Date();g.strokeStyle='#ffd2a0';for(let i=0;i<60;i++){const a=i/60*TAU-TAU/4,on=i<=d.getSeconds();g.globalAlpha=on?.9:.2;g.beginPath();g.moveTo(x+Math.cos(a)*r*1.6,y+Math.sin(a)*r*1.6);g.lineTo(x+Math.cos(a)*r*1.68,y+Math.sin(a)*r*1.68);g.stroke()}g.globalAlpha=1;
 g.textAlign='center';g.fillStyle='#fff6ea';g.font='200 '+r*.45+'px Segoe UI,system-ui';g.fillText(d.toLocaleTimeString('ru',{hour:'2-digit',minute:'2-digit'}),x,y+r*.08);g.font='11px system-ui';g.fillStyle='#c9b39a';g.fillStyle="#fff6ea";g.fillText(d.toLocaleDateString('ru',{weekday:'long',day:'numeric',month:'long'}),x,y+r*.36)}
/* живая киносцена: чёрное солнце, бастион, луч, рельсы (ref01, ref28) */
const sky=$('#sky'),gl=sky.getContext('webgl',{antialias:false});let U;
if(gl){const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o};const pr=gl.createProgram();gl.attachShader(pr,sh(35633,'attribute vec2 p;void main(){gl_Position=vec4(p,0,1);}'));gl.attachShader(pr,sh(35632,`precision highp float;uniform vec2 R;uniform float T;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+7.1;a*=.5;}return s;}
void main(){vec2 u=(gl_FragCoord.xy-.5*R)/R.y;float hz=-.12;
vec3 c=mix(vec3(.20,.085,.035),vec3(.012,.008,.018),smoothstep(hz,.55,u.y));
c+=vec3(.30,.13,.05)*fbm(u*vec2(2.2,5.)+vec2(T*.025,0.))*smoothstep(.45,hz,u.y);
vec2 s=u-vec2(0.,.24);float r=length(s),a=atan(s.y,s.x);
float fl=fbm(vec2(cos(a),sin(a))*3.+vec2(T*.07,r*9.-T*.35))+fbm(vec2(cos(a),sin(a))*7.+vec2(r*14.-T*.5,-T*.11))*.5;
c+=vec3(1.,.55,.2)*exp(-abs(r-.17)*24.)*(.35+fl*.75);c+=vec3(.55,.2,.07)*exp(-max(r-.17,0.)*5.)*fl*.45;
c=mix(c,vec3(.004,.003,.004)+vec3(.10,.045,.02)*pow(fbm(s*9.+vec2(T*.09,-T*.05)),3.)*2.,smoothstep(.172,.166,r));
for(int i=0;i<3;i++){float f=float(i);float w=.02+.01*f;float ridge=hz+.015*f+fbm(vec2(u.x*(3.+f*2.)+f*9.+T*.003*(f+1.),f))*(.11-f*.025)-.05-f*.03;
float m=.0;if(i==0){ridge+=.19*exp(-u.x*u.x*9.);}
if(u.y<ridge){c=mix(vec3(.09,.04,.022),vec3(.008,.005,.006),f/2.);if(i==0){vec2 g=floor(u*vec2(220.,260.));c+=vec3(1.,.6,.25)*step(.986,h(g))*(.5+.5*sin(T*2.+h(g.yx)*30.))*smoothstep(hz-.02,hz+.05,u.y)*.8;}}}
float beam=exp(-abs(u.x)*(70.-20.*sin(T*.7)))*smoothstep(hz+.1,hz+.16,u.y)*smoothstep(.07,-.06,u.y);c+=vec3(1.,.72,.42)*beam*.8;
if(u.y<hz-.07){float z=.12/(hz-.07-u.y);float x=u.x*z;c=vec3(.012,.008,.007)+vec3(.05,.022,.01)*fbm(vec2(x*3.,z*3.+T*.4));
for(int i=-2;i<=2;i++){float d=abs(x-float(i)*.22);c+=vec3(.9,.5,.2)*smoothstep(.012,0.,d)*exp(-z*.35)*.55;c+=vec3(1.,.75,.4)*smoothstep(.02,0.,d)*step(.93,fract(z*.7-T*.6+float(i)*.37))*exp(-z*.2);}
c+=vec3(.12,.055,.02)*step(.8,fract(z*3.+T*1.2))*step(abs(x),.5)*exp(-z*.5);}
c+=vec3(.14,.07,.035)*fbm(u*vec2(1.6,6.)-vec2(T*.04,0.))*exp(-abs(u.y-hz+.02)*9.);
for(int i=0;i<3;i++){float f=float(i);vec2 q=u*(14.+f*9.)+vec2(T*(.12+f*.05),-T*(.35+f*.1));vec2 g=floor(q);vec2 o=fract(q)-vec2(h(g),h(g+3.1));c+=vec3(1.,.55,.2)*smoothstep(.05,0.,length(o))*step(.82,h(g+9.))*(.7-f*.18);}
c*=1.-.35*dot(u*.75,u*.75);c+=(h(gl_FragCoord.xy+fract(T))-.5)*.025;gl_FragColor=vec4(c,1.);}`));gl.linkProgram(pr);gl.useProgram(pr);const b=gl.createBuffer();gl.bindBuffer(34962,b);gl.bufferData(34962,new Float32Array([-1,-1,3,-1,-1,3]),35044);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,5126,false,0,0);U={R:gl.getUniformLocation(pr,'R'),T:gl.getUniformLocation(pr,'T')}}
else sky.style.background='radial-gradient(circle at 50% 30%,#000 0 12%,#b35d1f 14%,#06040a 45%)';
let frames=0,last=performance.now(),ana,freq,T=0,prev=last;
function loop(now){requestAnimationFrame(loop);const dt=Math.min(.05,(now-prev)/1000);prev=now;frames++;
 if(now-last>1000){$('#fps').textContent=frames;frames=0;last=now;$('#mem').textContent=performance.memory?Math.round(performance.memory.usedJSHeapSize/1048576):'–';$('#net').textContent=navigator.onLine?'есть':'нет'}
 if(calm)return;T+=dt;
 if(gl){const k=Math.min(devicePixelRatio,2),w=innerWidth*k|0,h=innerHeight*k|0;if(sky.width!==w||sky.height!==h){sky.width=w;sky.height=h;gl.viewport(0,0,w,h)}gl.uniform2f(U.R,w,h);gl.uniform1f(U.T,T);gl.drawArrays(4,0,3)}
 fxs.forEach(f=>drawFx(f,T));coreDraw(T);
 if(ana){ana.getByteFrequencyData(freq);const c=$('#spec'),g=c.getContext('2d');c.width=c.clientWidth;g.fillStyle='#e8a254';for(let i=0;i<48;i++){const v=freq[i*2]/255*60;g.fillRect(i*c.width/48,60-v,c.width/48-1,v)}}}
/* каскад */
const ST=[['MEMORY ‖ S0','память и план','T-pro :8110'],['R0','разведка','T-Search :8290'],['A1','советник: глубина','Nemotron-30B :8111'],['S1','улучшение','T-pro :8110'],['A2','советник: факты','Bolt-E4B :8112'],['R1','проверка','T-Search'],['S2','рефлексия','T-pro'],['Fusion','сведение улик','координатор CPU'],['BODY','личность и синтез','Inkling-2-Mini :8104'],['Review','критик и гвард','A1 + Qwen3Guard'],['Commit','запись в память','nox_mem :18220']];
$('#casc').innerHTML=ST.map(s=>`<div class="n"><b>${s[0]}</b>${s[1]}<small>${s[2]}</small></div>`).join('');
let runT;$('#run').onclick=()=>{clearInterval(runT);let i=0;const n=[...document.querySelectorAll('.n')];const step=()=>{n.forEach((e,j)=>e.classList.toggle('on',j===i));if(i++>=n.length)clearInterval(runT)};step();runT=setInterval(step,620)};
$('#srv').value=store.get('srv','');
$('#ping').onclick=async()=>{const b=$('#srv').value.trim().replace(/\/$/,'');store.set('srv',b);if(!/^https?:\/\//.test(b)){$('#cst').textContent='Введите адрес, начиная с https://';return}$('#cst').textContent='проверяю…';try{const j=await get(b+'/v7/health');$('#cst').textContent='Сервер ответил: '+JSON.stringify(j).slice(0,220)}catch(e){$('#cst').innerHTML=nd(e)+' <span class="mu">(нет связи или сервер не разрешает запросы с этой страницы)</span>'}};
/* советник ADVISOR-5 */
let tasks=store.get('tasks',[]);
const score=t=>Math.round((t.v[0]*30+t.v[1]*25+t.v[2]*20+t.v[3]*15+t.v[4]*10)/10);
function top5(){const L=$('#top5');L.innerHTML=tasks.slice().sort((a,b)=>score(b)-score(a)).slice(0,5).map(t=>`<li data-i="${tasks.indexOf(t)}"><div class="row"><span><b>${score(t)}</b> ${esc(t.n)}</span><button data-e>оценить</button><button data-x>✓</button></div></li>`).join('')||'<li class="mu">Добавьте задачу — советник расставит порядок.</li>'}
function addTask(n){if(!n)return;tasks.push({n,v:[5,5,5,5,5]});store.set('tasks',tasks);top5()}
$('#tadd').onclick=()=>{addTask($('#tn').value.trim());$('#tn').value=''};$('#tn').onkeydown=e=>e.key==='Enter'&&$('#tadd').click();
$('#top5').onclick=e=>{const li=e.target.closest('li[data-i]');if(!li)return;const i=+li.dataset.i;if(e.target.hasAttribute('data-x')){tasks.splice(i,1);store.set('tasks',tasks);top5()}else if(e.target.hasAttribute('data-e')){li.innerHTML=['цель','польза','срочность','реализ.','экономия'].map((n,j)=>`<div class="row mu"><span>${n}</span><input type="range" min="0" max="10" value="${tasks[i].v[j]}" data-j="${j}"></div>`).join('')+'<button data-ok>готово</button>';li.oninput=ev=>{tasks[i].v[+ev.target.dataset.j]=+ev.target.value;store.set('tasks',tasks)}}else if(e.target.hasAttribute('data-ok'))top5()};
/* погода, курсы, поиск, репозиторий */
async function weather(city){$('#city').value=city;const o=$('#wout');o.textContent='…';try{const g=await get('https://geocoding-api.open-meteo.com/v1/search?count=1&language=ru&name='+encodeURIComponent(city));if(!g.results)throw Error('город не найден');const p=g.results[0];const j=await get(`https://api.open-meteo.com/v1/forecast?latitude=${p.latitude}&longitude=${p.longitude}&current=temperature_2m,wind_speed_10m,relative_humidity_2m&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=5`);o.innerHTML=`<div class="big">${Math.round(j.current.temperature_2m)}°</div><div>${esc(p.name)} · ветер ${j.current.wind_speed_10m} км/ч · влажность ${j.current.relative_humidity_2m}%</div><div class="row mu">${j.daily.time.map((d,i)=>`<span>${new Date(d).toLocaleDateString('ru',{weekday:'short'})}<br>${Math.round(j.daily.temperature_2m_max[i])}°/${Math.round(j.daily.temperature_2m_min[i])}°</span>`).join('')}</div><div class="mu">open-meteo.com</div>`}catch(e){o.innerHTML=nd(e)}}
async function rates(){const o=$('#rates');let h='';try{const j=await get('https://www.cbr-xml-daily.ru/daily_json.js');for(const k of ['USD','EUR','CNY'])h+=`<li class="row"><b>${k}</b><span>${j.Valute[k].Value.toFixed(2)} ₽</span></li>`;h+='<li class="mu">ЦБ РФ</li>'}catch(e){h+='<li>'+nd(e)+'</li>'}try{const j=await get('https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana&vs_currencies=usd');for(const [k,n] of [['bitcoin','BTC'],['ethereum','ETH'],['solana','SOL']])h+=`<li class="row"><b>${n}</b><span>$${j[k].usd.toLocaleString('ru')}</span></li>`;h+='<li class="mu">CoinGecko</li>'}catch(e){h+='<li>'+nd(e)+'</li>'}o.innerHTML='<ul>'+h+'<li class="mu">Urals, Brent: нет данных (нужен сервер)</li></ul>'}
async function find(q,src){src=src||$('#src').value;$('#q').value=q;$('#src').value=src;const o=$('#res');o.innerHTML='<li>…</li>';const e_=encodeURIComponent(q);try{let L;if(src==='wiki'){const j=await get('https://ru.wikipedia.org/w/api.php?origin=*&format=json&action=query&list=search&srlimit=6&srsearch='+e_);L=j.query.search.map(r=>['https://ru.wikipedia.org/?curid='+r.pageid,r.title,r.snippet.replace(/<[^>]+>/g,'').replace(/&\w+;/g,' ')])}else if(src==='hf'){const j=await get('https://huggingface.co/api/models?limit=6&sort=downloads&search='+e_);L=j.map(m=>['https://huggingface.co/'+m.id,m.id,'скачиваний '+(m.downloads||0).toLocaleString('ru')])}else{const j=await get('https://api.github.com/search/repositories?per_page=6&sort=stars&q='+e_);L=j.items.map(r=>[r.html_url,r.full_name,'★ '+r.stargazers_count+' · '+(r.description||'')])}o.innerHTML=L.map(r=>`<li><a href="${esc(r[0])}" target="_blank" rel="noopener">${esc(r[1])}</a><div class="mu">${esc(r[2])}</div></li>`).join('')||'<li class="mu">Ничего не найдено</li>'}catch(e){o.innerHTML='<li>'+nd(e)+'</li>'}}
async function commits(){try{const j=await get('https://api.github.com/repos/MSSTXNEWS/nox-helion-pp-private-build/commits?per_page=5');$('#commits').innerHTML=j.map(c=>`<li><a href="${esc(c.html_url)}" target="_blank" rel="noopener">${c.sha.slice(0,7)}</a> ${esc(c.commit.message.split('\n')[0].slice(0,70))}<div class="mu">${new Date(c.commit.author.date).toLocaleString('ru')}</div></li>`).join('')}catch(e){$('#commits').innerHTML='<li>'+nd(e)+'</li>'}}
$('#wgo').onclick=()=>weather($('#city').value);$('#city').onkeydown=e=>e.key==='Enter'&&$('#wgo').click();
$('#fgo').onclick=()=>$('#q').value.trim()&&find($('#q').value.trim());$('#q').onkeydown=e=>e.key==='Enter'&&$('#fgo').click();
$('#free').innerHTML=(ADV.providers||[]).map(p=>`<li class="row"><b>${esc(p.name)}</b><span class="mu">${esc(p.model||'модель по списку')} · ${p.trains_on_data?'только публичное':'не учится на данных'}</span></li>`).join('')+'<li class="mu">Подключаются на сервере, ключи в страницу не кладутся. Статус: нет данных.</li>';
/* блокнот, конверт, таймер, калькулятор, музыка */
$('#note').value=store.get('note','');$('#note').oninput=e=>store.set('note',e.target.value);
const copy=async(t)=>{try{await navigator.clipboard.writeText(t);toast('Скопировано')}catch{$('#out').value=t;toast('Текст в окне песочницы')}};
$('#nx').onclick=()=>copy(['NOX-SYNC-v3',new Date().toISOString().slice(0,16),'задачи: '+(tasks.slice().sort((a,b)=>score(b)-score(a)).slice(0,5).map(t=>t.n).join('; ')||'—'),'заметка: '+($('#note').value.slice(0,200)||'—')].join('\n'));
let tmEnd=0,tmH;const fmt=s=>String(s/60|0).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
function timer(m){clearInterval(tmH);if(!m){$('#tm').textContent='00:00';return}tmEnd=Date.now()+m*60000;const f=()=>{const s=Math.max(0,Math.round((tmEnd-Date.now())/1000));$('#tm').textContent=fmt(s);if(!s){clearInterval(tmH);toast('Таймер вышел')}};f();tmH=setInterval(f,500)}
document.querySelectorAll('[data-t]').forEach(b=>b.onclick=()=>timer(+b.dataset.t));
function calc(s){const t=s.replace(/,/g,'.').match(/\d+\.?\d*|[-+*/()%]/g)||[];let i=0;const fac=()=>{const x=t[i++];if(x==='-')return -fac();if(x==='+')return fac();if(x==='('){const v=sum();i++;return v}const n=parseFloat(x);if(isNaN(n))throw Error();return n},mul=()=>{let v=fac();while('*/%'.includes(t[i]||' ')){const o=t[i++],b=fac();v=o==='*'?v*b:o==='/'?v/b:v%b}return v},sum=()=>{let v=mul();while(t[i]==='+'||t[i]==='-'){const o=t[i++],b=mul();v=o==='+'?v+b:v-b}return v};const r=sum();if(i<t.length||s.replace(/[\d\s.,+\-*/()%]/g,''))throw Error();return r}
$('#calc').oninput=e=>{try{$('#cres').textContent=e.target.value?'= '+calc(e.target.value).toLocaleString('ru'):''}catch{$('#cres').textContent='…'}};
$('#af').onchange=e=>{const f=e.target.files[0];if(!f)return;const a=$('#au');a.src=URL.createObjectURL(f);if(!ana){const c=new AudioContext(),s=c.createMediaElementSource(a);ana=c.createAnalyser();ana.fftSize=256;freq=new Uint8Array(ana.frequencyBinCount);s.connect(ana);ana.connect(c.destination);a.onplay=()=>c.resume()}a.play().catch(()=>{})};
$('#dev').textContent=`ядер ${navigator.hardwareConcurrency||'?'} · экран ${screen.width}×${screen.height} @${devicePixelRatio} · язык ${navigator.language}`;
/* песочница: код живёт в изолированном iframe без доступа к странице */
let box;function runJs(code){box?.remove();box=document.createElement('iframe');box.sandbox='allow-scripts';box.style.display='none';$('#out').value='';box.srcdoc=`<script>const o=[],s=v=>typeof v==='object'?JSON.stringify(v):String(v);console.log=(...a)=>parent.postMessage({br:a.map(s).join(' ')},'*');try{new Function(${JSON.stringify(code).replace(/</g,'\\u003c')})()}catch(e){console.log('Ошибка: '+e.message)}<\/script>`;document.body.appendChild(box)}
addEventListener('message',e=>{if(box&&e.source===box.contentWindow&&e.data&&typeof e.data.br==='string')$('#out').value=($('#out').value+e.data.br+'\n').slice(-4000)});
$('#exec').onclick=()=>runJs($('#code').value);
/* команды и макросы */
const HELP='погода <город> · найти <запрос> · модели <запрос> · репо <запрос> · таймер <мин> · заметка <текст> · задача <текст> · считай <пример> · каскад · открыть <адрес> · тишина · пауза <сек> · макрос <имя>';
const log=t=>{const L=$('#log');L.insertAdjacentHTML('afterbegin',`<li class="mu">${esc(t)}</li>`);while(L.children.length>6)L.lastChild.remove()};
let macros=store.get('macros',{'утро':'погода Севастополь\nкаскад\nтаймер 25','разведка':'найти Дюна\nпауза 3\nмодели qwen'}),stopN=0;
const macList=()=>{$('#mac').innerHTML=Object.keys(macros).map(k=>`<option>${esc(k)}</option>`).join('');$('#mtext').value=macros[$('#mac').value]||''};
const flash=id=>{const e=$('#w-'+id);e.scrollIntoView({block:'center',behavior:'smooth'});e.animate([{filter:'brightness(2.2)'},{filter:'brightness(1)'}],900)};
async function cmd(line,depth=0){const [c,...r]=line.trim().split(/\s+/),a=r.join(' ');if(!c)return;log('› '+line);
 switch(c.toLowerCase()){case'погода':flash('wx');await weather(a||'Севастополь');break;case'найти':flash('find');await find(a,'wiki');break;case'модели':flash('find');await find(a,'hf');break;case'репо':flash('find');await find(a,'gh');break;case'таймер':flash('timer');timer(+a||5);break;
 case'заметка':flash('notes');$('#note').value+=($('#note').value?'\n':'')+a;store.set('note',$('#note').value);break;case'задача':flash('adv');addTask(a);break;case'считай':try{toast(a+' = '+calc(a))}catch{toast('Не понял пример')}break;case'каскад':flash('casc');$('#run').click();break;
 case'открыть':if(/^https?:\/\//.test(a))window.open(a,'_blank','noopener');else toast('Нужен адрес с https://');break;case'тишина':calm=!calm;document.body.classList.toggle('calm',calm);break;case'пауза':await new Promise(z=>setTimeout(z,Math.min(60,+a||1)*1000));break;
 case'макрос':if(!macros[a]){toast('Нет такого макроса');break}if(depth>2){toast('Макрос вызывает сам себя');break}{const n=stopN;for(const l of macros[a].split('\n')){if(n!==stopN)break;await cmd(l,depth+1)}}break;
 case'стоп':$('#stop').click();break;case'помощь':toast(HELP);break;default:toast('Ищу: '+line);flash('find');await find(line,'wiki')}}
$('#cmd').onkeydown=e=>{if(e.key==='Enter'){cmd(e.target.value);e.target.value=''}};
$('#mac').onchange=()=>$('#mtext').value=macros[$('#mac').value]||'';
$('#msave').onclick=()=>{const n=prompt('Имя макроса',$('#mac').value);if(!n)return;macros[n]=$('#mtext').value;store.set('macros',macros);macList();$('#mac').value=n;$('#mtext').value=macros[n]};
$('#mrun').onclick=async()=>{const n=stopN;for(const l of $('#mtext').value.split('\n')){if(n!==stopN)break;await cmd(l,1)}};
$('#stop').onclick=()=>{stopN++;ctl.abort();ctl=new AbortController();clearInterval(runT);clearInterval(tmH);box?.remove();box=null;$('#au').pause();recog?.abort();toast('STOP: всё остановлено')};
let recog;const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
$('#mic').onclick=()=>{if(!SR){toast('Этот браузер не умеет распознавать речь');return}recog=new SR();recog.lang='ru-RU';recog.onresult=e=>cmd(e.results[0][0].transcript.replace(/[.!?]$/,''));recog.onerror=e=>toast('Микрофон: '+e.error);recog.start();toast('Говорите команду')};
addEventListener('keydown',e=>{if(e.ctrlKey&&e.key==='k'){e.preventDefault();$('#cmd').focus()}if(e.ctrlKey&&e.key==='.'){e.preventDefault();$('#stop').click()}});
document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>flash(b.dataset.go));
macList();top5();weather('Севастополь');rates();commits();requestAnimationFrame(loop);
