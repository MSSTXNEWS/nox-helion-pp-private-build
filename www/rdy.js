/* Тонкие адаптеры к готовым движкам из vendor/ (лицензии лежат рядом). Грузятся по требованию, без CDN. */
(()=>{
'use strict';
const S=window.NOXSTUDIO;if(!S)return;
const q=(r,s)=>r.querySelector(s),qa=(r,s)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('nox.r.'+k))??d}catch(e){return d}},save=(k,v)=>{try{localStorage.setItem('nox.r.'+k,JSON.stringify(v))}catch(e){}};
const dl=(n,u)=>window.NOXdownload(n,u),clean=f=>window.NOXclean(f);
const textUrl=(t,m='text/plain')=>'data:'+m+';charset=utf-8,'+encodeURIComponent(t);
const cache={};
/* Monaco приносит AMD-загрузчик; UMD-движки при нём не создают глобальных имён, поэтому на время их загрузки define.amd прячем */
const BUNDLED=new Set(["vendor/cropperjs/cropper.min.css", "vendor/cropperjs/cropper.min.js", "vendor/diff/diff.min.js", "vendor/docx/docx.umd.js", "vendor/exifr/exifr.js", "vendor/fflate/fflate.js", "vendor/mammoth/mammoth.browser.min.js", "vendor/pdfmake/pdfmake.min.js", "vendor/pdfmake/vfs_fonts.js", "vendor/qrcode-generator/qrcode.js", "vendor/typograf/typograf.min.js", "vendor/../x/h06-etalon.js", "vendor/../x/h06-art.js", "vendor/../x/h06-etalon.css"]);
/* часть движков лежит одной сборкой (лимит числа файлов): берём оттуда */
function packed(src){return cache[src]||(cache[src]=asset('vendor/studio-bundle.js').then(()=>{const css=src.endsWith('.css'),n=document.createElement(css?'style':'script'),d=window.define,amd=d&&d.amd;if(amd)d.amd=undefined;try{n.textContent=window.NOXB[src];document.head.appendChild(n)}finally{if(amd)d.amd=amd}}))}
function asset(src){if(BUNDLED.has(src))return packed(src);return cache[src]||(cache[src]=new Promise((ok,no)=>{const d=window.define;if(d&&d.amd&&src.endsWith('.js')&&!src.includes('/monaco/')){const amd=d.amd,o=ok,x=no;d.amd=undefined;const back=()=>{d.amd=amd};ok=v=>{back();o(v)};no=e=>{back();x(e)}}const css=src.endsWith('.css'),n=document.createElement(css?'link':'script');if(css){n.rel='stylesheet';n.href=src}else n.src=src;n.onload=ok;n.onerror=()=>{delete cache[src];n.remove();no(Error(src))};document.head.appendChild(n)}))}
const need=async(...l)=>{for(const s of l)await asset('vendor/'+s)};
window.NOXneed=need;
/* общий каркас: пока грузится движок — подпись; не загрузился — честная ошибка */
const boot=(b,libs,fn)=>{b.innerHTML='<p class="m2-n">Загружаю редактор…</p>';let dead=false;clean(()=>dead=true);
 need(...libs).then(()=>{if(!dead&&b.isConnected)fn()}).catch(e=>{b.innerHTML=`<p class="m2-n">Нет данных: файл редактора не загрузился (${esc(e.message)}).</p>`})};
const bar=h=>`<div class="m2-bar">${h}</div>`;
const tpls=l=>`<div class="rd-tpl" role="group" aria-label="Шаблоны">${l.map(([n,a],i)=>`<button type="button" data-tpl="${i}" style="background-image:url(${a}.jpg)"><span>${esc(n)}</span></button>`).join('')}</div>`;

/* ===== Писатель, Заметки, Юридическая: TipTap ===== */
const DOCS={
'Писатель':{unit:'Глава',t:[['Роман','e_books','<h1>Название</h1><h2>Глава 1</h2><p>Место и время действия.</p><h2>Глава 2</h2><p></p>'],['Статья','know','<h1>Заголовок</h1><p><em>О чём и для кого.</em></p><h2>Главная мысль</h2><p></p><h2>Доказательства</h2><ul><li><p></p></li></ul><h2>Вывод</h2><p></p>'],['Сценарий','e_cinema','<h2>ИНТ. МЕСТО — ВРЕМЯ</h2><p>Действие.</p><p><strong>ГЕРОЙ</strong><br>Реплика.</p>'],['Письмо','e_new','<p>Здравствуйте, …</p><p>Суть письма.</p><p>С уважением, …</p>']]},
'Юридическая':{unit:'Документ',note:'Только структура документа. Нормы права: нет данных, источник не подключён. Не заменяет юриста.',t:[['Иск (РФ)','e_tasks2','<p>В [Суд]</p><p>Истец: [Истец]<br>Ответчик: [Ответчик]<br>Цена иска: [Цена иска]</p><h2>Исковое заявление</h2><h3>Обстоятельства</h3><p></p><h3>Доказательства</h3><ol><li><p></p></li></ol><h3>Правовые основания</h3><p>[проверить по источнику]</p><h3>Прошу</h3><ol><li><p></p></li></ol><h3>Приложения</h3><ol><li><p></p></li></ol><p>[Дата], подпись</p>'],['Возражения (РФ)','e_dispatch','<p>В [Суд], дело № [Номер дела]</p><p>От ответчика: [Ответчик]</p><h2>Возражения на исковое заявление</h2><h3>С чем не согласен и почему</h3><p></p><h3>Доказательства</h3><ol><li><p></p></li></ol><h3>Прошу</h3><p></p><p>[Дата], подпись</p>'],['Претензия (РФ)','e_new','<p>Кому: [Кому]<br>От кого: [От кого]</p><h2>Претензия</h2><h3>Что произошло</h3><p></p><h3>Требование и срок ответа</h3><p></p><p>[Дата], подпись</p>'],['Escrito (Испания)','e_projects','<p>AL JUZGADO DE [Juzgado]</p><p>Parte: [Parte]</p><h2>Escrito</h2><h3>HECHOS</h3><ol><li><p></p></li></ol><h3>FUNDAMENTOS DE DERECHO</h3><p>[verificar en la fuente]</p><h3>SUPLICO</h3><p></p><p>[Lugar], [Fecha] y firma</p>']]},
'Заметки':{unit:'Заметка',t:[['Список дел','e_tasks2','<h2>Дела</h2><ul><li><p></p></li></ul>'],['Встреча','e_council','<h2>Встреча</h2><p>Кто, когда:</p><h3>Решения</h3><ul><li><p></p></li></ul>']]}};
function docs(b,name){const cfg=DOCS[name];boot(b,['tiptap/tiptap.min.js','../x/h06-etalon.js','../x/h06-art.js','../x/h06-etalon.css'],()=>{
 const key='doc.'+name,d=load(key,{cur:0,l:[[cfg.unit+' 1','']]});
 const tools=[['bold','Ж','toggleBold'],['italic','К','toggleItalic'],['strike','З','toggleStrike'],['h1','H1',['toggleHeading',{level:1}]],['h2','H2',['toggleHeading',{level:2}]],['bulletList','• Список','toggleBulletList'],['orderedList','1. Список','toggleOrderedList'],['blockquote','Цитата','toggleBlockquote'],['undo','↶','undo'],['redo','↷','redo']];
 b.innerHTML=bar(`<button data-a="add">+ ${cfg.unit}</button><button data-a="del">Удалить</button><button data-a="txt">Скачать .txt</button><button data-a="html">.html</button><button data-a="doc">Word (.doc, HTML)</button><span data-n></span>`)+(cfg.note?`<p class="m2-n">${cfg.note}</p>`:'')+tpls(cfg.t)+`<div class="rd-tools">${tools.map((t,i)=>`<button type="button" data-t="${i}" aria-label="${t[0]}">${t[1]}</button>`).join('')}</div><div class="m2-split"><ul class="m2-list"></ul><div class="rd-doc"><input class="rd-title" aria-label="Название"><div class="rd-ed"></div></div></div>`;
 const ul=q(b,'ul.m2-list'),title=q(b,'.rd-title'),n=q(b,'[data-n]');let silent=false;
 const ed=new NoxTiptap.Editor({element:q(b,'.rd-ed'),extensions:[NoxTiptap.StarterKit],content:d.l[d.cur][1],editorProps:{attributes:{'aria-label':'Текст',role:'textbox'}},onUpdate:()=>{if(silent)return;d.l[d.cur][1]=ed.getHTML();save(key,d);count()}});
 clean(()=>ed.destroy());
 if(name==='Юридическая')legalPanel(b,name,ed);
 const count=()=>{const w=ed.getText().trim();n.textContent=(w?w.split(/\s+/).length:0)+' слов · сохраняется в браузере'};
 const draw=()=>{ul.innerHTML=d.l.map((c,i)=>`<li><button data-c="${i}" class="${i===d.cur?'on':''}">${esc(c[0])}</button></li>`).join('');title.value=d.l[d.cur][0];silent=true;ed.commands.setContent(d.l[d.cur][1]||'');silent=false;count()};
 title.oninput=()=>{d.l[d.cur][0]=title.value;q(ul,'.on').textContent=title.value;save(key,d)};
 const page=()=>'<!doctype html><meta charset="utf-8">'+(cfg.note?`<p><em>${esc(cfg.note)}</em></p>`:'')+d.l.map(c=>`<h1>${esc(c[0])}</h1>${c[1]}`).join('');
 b.onclick=e=>{const x=e.target.closest('button');if(!x)return;const s=x.dataset;
  if(s.c){d.cur=+s.c;draw()}
  if(s.t){const c=tools[+s.t][2],ch=ed.chain().focus();(Array.isArray(c)?ch[c[0]](c[1]):ch[c]()).run()}
  if(s.tpl){const t=cfg.t[+s.tpl];const empty=!ed.getText().trim();if(empty){d.l[d.cur]=[t[0],t[2]]}else{d.l.push([t[0],t[2]]);d.cur=d.l.length-1}save(key,d);draw()}
  if(s.a==='add'){d.l.push([cfg.unit+' '+(d.l.length+1),'']);d.cur=d.l.length-1;save(key,d);draw()}
  if(s.a==='del'&&d.l.length>1)window.NOXconfirm({what:'Удалить «'+d.l[d.cur][0]+'»',where:'окно «'+name+'», этот браузер',risk:'текст пропадёт',undo:'отменить нельзя',run:()=>{d.l.splice(d.cur,1);d.cur=0;save(key,d);draw()}});
  if(s.a==='txt'){const t=document.createElement('div');dl('nox.txt',textUrl((cfg.note?cfg.note+'\n\n':'')+d.l.map(c=>{t.innerHTML=c[1].replace(/<\/(p|h\d|li)>|<br>/g,'$&\n');return c[0]+'\n\n'+t.textContent}).join('\n\n')))}
  if(s.a==='html')dl('nox.html',textUrl(page(),'text/html'));
  if(s.a==='doc')dl('nox.doc',textUrl('\ufeff'+page(),'application/msword'))};
 draw();
 window.NOXetalon?.docs({b,name,ed,d,draw,clean,persist:()=>{save(key,d);count()}})})}
['Писатель','Юридическая','Заметки'].forEach(n=>S[n]=docs);

/* ===== Дизайнер, Фото, Ателье: Konva ===== */
const W=960,H=540;
const GR=['#14100d','#2a211b','#c2571c','#ff9d3d','#e9dccb'];
const rect=(x,y,w,h,fill,o={})=>({k:'Rect',a:{x,y,width:w,height:h,fill,...o}});
const text=(x,y,t,s,o={})=>({k:'Text',a:{x,y,text:t,fontSize:s,fill:GR[4],fontFamily:'system-ui',...o}});
const pic=(src,x=0,y=0,w=W,h=H)=>({k:'Image',src,a:{x,y,width:w,height:h}});
const ring=(x,y,r,o={})=>({k:'Ring',a:{x,y,innerRadius:r*.82,outerRadius:r,fill:GR[3],...o}});
const DES={
'Дизайнер':[['Афиша','e_cinema',[pic('e_cinema'),rect(0,330,W,210,'#0b0908d0'),text(48,352,'НАЗВАНИЕ',86,{fontStyle:'bold',letterSpacing:10}),text(52,460,'дата · место',30,{fill:GR[3]})]],['Визитка','e_atelier',[rect(0,0,W,H,GR[0]),ring(720,270,150),text(70,200,'Имя Фамилия',56),text(72,280,'должность',26,{fill:GR[3]}),text(72,420,'контакты',24)]],['Пост','e_voice',[pic('e_voice'),rect(40,40,W-80,H-80,'#00000055',{stroke:GR[3],strokeWidth:3}),text(80,220,'Мысль дня',72)]],['Обложка','e_books',[pic('e_books'),rect(0,0,380,H,'#14100de6'),text(40,90,'КНИГА',70,{letterSpacing:8}),text(42,190,'автор',28,{fill:GR[3]})]],['Пустой','e_install',[rect(0,0,W,H,GR[1])]]],
'Фото':[['Монолиты','helion',[pic('helion')]],['Свод','chronos',[pic('chronos')]],['Жемчуг','somnium',[pic('somnium')]],['Кузница','forge',[pic('forge')]],['Зал','e_worlds',[pic('e_worlds')]]],
'Ателье':[['Круг','e_atelier',[rect(0,0,W,H,GR[0]),ring(480,270,200),ring(480,270,120,{fill:GR[2]})]],['Башни','e_studios2',[rect(0,0,W,H,GR[0]),rect(220,140,110,400,GR[1]),rect(400,60,160,480,GR[2]),rect(630,200,100,340,GR[1]),ring(480,60,40)]],['Свет','e_universe',[pic('e_universe'),rect(470,0,20,H,GR[3],{opacity:.8})]],['Пустой','e_install',[rect(0,0,W,H,GR[0])]]]};
function design(b,name){boot(b,['konva/konva.min.js','../x/h06-etalon.js','../x/h06-art.js','../x/h06-etalon.css'],()=>{
 const key='kv.'+name,photo=name==='Фото',T=DES[name];
 let d=load(key,null)||{n:JSON.parse(JSON.stringify(T[0][2])),f:[0,0,0]},undo=[],redo=[],tool='move',sel=null,dead=false,zoom=1;d.w=d.w||W;d.h=d.h||H;
 b.innerHTML='<div class="sp-top" role="group" aria-label="Параметры объекта"><span class="sp-who">Объект не выбран</span><label>Непрозрачность<input type="range" data-p="opacity" min="10" max="100"></label><label>Поворот<input type="range" data-p="rotation" min="-180" max="180"></label><label>Кегль<input type="range" data-p="fontSize" min="14" max="140"></label><label>Мазок<input type="range" data-p="strokeWidth" min="1" max="60" value="8"></label></div>'+bar('<button data-a="move" class="on">Выбор</button><button data-a="brush">Кисть</button><button data-a="rect">Прямоугольник</button><button data-a="circle">Круг</button><button data-a="text">Текст</button><label class="m2-file">Фото<input type="file" accept="image/*"></label><label>Цвет<input type="color" data-c value="#ff9d3d"></label><button data-a="up">Выше</button><button data-a="down">Ниже</button><button data-a="del">Убрать слой</button><button data-a="undo">Отменить</button><button data-a="redo">Вернуть</button><button data-a="png">Скачать PNG</button><button data-a="keep">В галерею</button><button data-a="gal">Галерея</button>')+
  (photo?bar('<label>Яркость<input type="range" data-f="0" min="-60" max="60"></label><label>Контраст<input type="range" data-f="1" min="-60" max="60"></label><label>Размытие<input type="range" data-f="2" min="0" max="20"></label><button data-a="gray">Ч/Б</button>'):'')+tpls(T.map(t=>[t[0],t[1]]))+'<div class="rd-stage"></div><ol class="rd-layers" aria-label="Слои"></ol><p class="m2-n">Слои сохраняются в браузере. Перетаскивайте объекты, тяните за углы; двойное нажатие по тексту — изменить. Генерация картинок по описанию ждёт сервер.</p>';
 if(photo)genPanel(b);
 const host=q(b,'.rd-stage'),list=q(b,'.rd-layers');
 const stage=new Konva.Stage({container:host,width:W,height:H}),layer=new Konva.Layer(),tr=new Konva.Transformer({anchorSize:14,borderStroke:'#ff9d3d',anchorStroke:'#ff9d3d'}),top=new Konva.Layer();
 stage.add(layer,top);top.add(tr);
 const fit=()=>{const w=host.clientWidth||W,k=Math.min(w/d.w,Math.max(280,innerHeight*.66)/d.h)*zoom;stage.width(d.w*k);stage.height(d.h*k);stage.scale({x:k,y:k})};fit();
 const reformat=(nw,nh)=>{const k=Math.min(nw/d.w,nh/d.h),dx=(nw-d.w*k)/2,dy=(nh-d.h*k)/2;d.n.forEach(o=>{const a=o.a;a.x=(a.x||0)*k+dx;a.y=(a.y||0)*k+dy;a.scaleX=(a.scaleX??1)*k;a.scaleY=(a.scaleY??1)*k});d.w=nw;d.h=nh};
 const ro=new ResizeObserver(fit);ro.observe(host);clean(()=>{dead=true;ro.disconnect();stage.destroy()});
 const commit=()=>{try{localStorage.setItem('nox.r.'+key,JSON.stringify(d))}catch(e){b.querySelector('.m2-n').textContent='В браузере не хватило места: изменения не сохранятся, скачайте файл проекта.'}};
 const snap=()=>{redo=[];undo.push(JSON.stringify(d));if(undo.length>50)undo.shift()};
 const NAMES={Rect:'Прямоугольник',Circle:'Круг',Text:'Текст',Image:'Картинка',Ring:'Кольцо',Line:'Мазок'};
 const layers=()=>{list.innerHTML=d.n.map((o,i)=>`<li><button data-l="${i}" class="${sel===i?'on':''}">${NAMES[o.k]}${o.k==='Text'?': '+esc(o.a.text.slice(0,18)):''}</button></li>`).reverse().join('')};
 const params=()=>{const o=sel===null?null:d.n[sel];q(b,'.sp-who').textContent=o?NAMES[o.k]:'Объект не выбран';
  qa(b,'[data-p]').forEach(i=>{const p=i.dataset.p,brush=p==='strokeWidth';i.disabled=brush?!(tool==='brush'||o&&o.k==='Line'):!o||p==='fontSize'&&o.k!=='Text';if(!o||i.disabled)return;i.value=p==='opacity'?Math.round((o.a.opacity??1)*100):o.a[p]??(brush?8:0)})};
 const select=i=>{sel=i;const n=i===null?null:layer.children[i];tr.nodes(n?[n]:[]);layers();params();top.batchDraw()};
 const filters=()=>{if(!photo)return;layer.children.forEach(n=>{if(n.getClassName()!=='Image'||!n.image())return;n.cache();const x=d.fx||{},F=Konva.Filters;n.filters([F.Brighten,F.Contrast,F.Blur,F.HSL,...(x.warm?[F.RGBA]:[]),...(x.sharp?[F.Enhance]:[]),...(d.g?[F.Grayscale]:[]),...(x.sepia?[F.Sepia]:[]),...(x.invert?[F.Invert]:[])]);n.brightness(d.f[0]/100);n.contrast(d.f[1]);n.blurRadius(d.f[2]);n.saturation((x.sat||0)/50);n.hue(x.hue||0);if(x.warm){n.red(x.warm>0?255:0);n.green(x.warm>0?140:120);n.blue(x.warm>0?0:255);n.alpha(Math.abs(x.warm)/300)}n.enhance((x.sharp||0)/100)});layer.batchDraw()};
 const draw=()=>{layer.destroyChildren();d.n.forEach((o,i)=>{let n;
   if(o.k==='Image'){n=new Konva.Image({...o.a,image:undefined});const im=new Image();im.onload=()=>{if(dead)return;n.image(im);filters();layer.batchDraw()};im.src=o.src.startsWith('data:')?o.src:o.src+'.jpg'}
   else n=new Konva[o.k]({...o.a});
   n.draggable(tool==='move');
   n.on('pointerdown',()=>{if(tool==='move')select(i)});
   n.on('dragstart transformstart',snap);
   n.on('dragend transformend',()=>{Object.assign(o.a,{x:n.x(),y:n.y(),scaleX:n.scaleX(),scaleY:n.scaleY(),rotation:n.rotation()});commit()});
   if(o.k==='Text')n.on('dblclick dbltap',()=>{const v=prompt('Текст слоя',o.a.text);if(v!==null){snap();o.a.text=v;commit();draw()}});
   layer.add(n)});filters();select(sel!==null&&sel<d.n.length?sel:null)};
 const add=o=>{snap();d.n.push(o);sel=d.n.length-1;commit();draw()};
 let line=null;
 stage.on('pointerdown',e=>{if(tool!=='brush'){if(e.target===stage)select(null);return}const p=stage.getRelativePointerPosition();snap();line={k:'Line',a:{points:[p.x,p.y,p.x+.1,p.y],stroke:q(b,'[data-c]').value,strokeWidth:+q(b,'[data-p=strokeWidth]').value,lineCap:'round',lineJoin:'round',tension:.4}};d.n.push(line);layer.add(new Konva.Line({...line.a}))});
 stage.on('pointermove',()=>{if(!line)return;const p=stage.getRelativePointerPosition();line.a.points.push(p.x,p.y);layer.children[layer.children.length-1].points(line.a.points);layer.batchDraw()});
 stage.on('pointerup pointercancel',()=>{if(line){line=null;commit();draw()}});
 const png=(o={})=>{tr.nodes([]);const hid=stage.getLayers().filter(l=>l.visible()&&(l===top||l.name()==='et-mask'));hid.forEach(l=>l.hide());const k=d.w/stage.width()*(o.scale||1);const u=stage.toDataURL({pixelRatio:k,mimeType:o.type||'image/png',quality:o.quality});hid.forEach(l=>l.show());select(sel);return u};
 b.onclick=e=>{const x=e.target.closest('button');if(!x)return;const s=x.dataset,c=q(b,'[data-c]').value;const cx=d.w/2,cy=d.h/2;
  if(s.l){tool='move';select(+s.l)}
  if(s.tpl){snap();const w=d.w,h=d.h;d={n:JSON.parse(JSON.stringify(T[+s.tpl][2])),f:[0,0,0],w:W,h:H};if(!photo&&(w!==W||h!==H))reformat(w,h);sel=null;commit();fit();draw()}
  if(s.a==='move'||s.a==='brush'){tool=s.a;setTimeout(params);host.style.touchAction=tool==='brush'?'none':'pan-y';qa(b,'[data-a=move],[data-a=brush]').forEach(y=>y.classList.toggle('on',y===x));select(null);draw()}
  if(s.a==='rect')add(rect(cx-120,cy-90,240,180,c));
  if(s.a==='circle')add({k:'Circle',a:{x:cx,y:cy,radius:100,fill:c}});
  if(s.a==='text')add(text(cx-160,cy-30,'Текст',60,{fill:c}));
  if(s.a==='gray'){snap();d.g=!d.g;commit();draw()}
  if(s.a==='del'&&sel!==null){snap();d.n.splice(sel,1);sel=null;commit();draw()}
  if((s.a==='up'||s.a==='down')&&sel!==null){const j=sel+(s.a==='up'?1:-1);if(j>=0&&j<d.n.length){snap();[d.n[sel],d.n[j]]=[d.n[j],d.n[sel]];sel=j;commit();draw()}}
  if(s.a==='undo'&&undo.length){redo.push(JSON.stringify(d));d=JSON.parse(undo.pop());sel=null;commit();fit();draw()}
  if(s.a==='redo'&&redo.length){undo.push(JSON.stringify(d));d=JSON.parse(redo.pop());sel=null;commit();fit();draw()}
  if(s.a==='png')dl('nox.png',png());
  if(s.a==='keep'){const c2=document.createElement('canvas');c2.width=480;c2.height=Math.round(480*d.h/d.w);const im=new Image();im.onload=()=>{c2.getContext('2d').drawImage(im,0,0,c2.width,c2.height);save('gal',[c2.toDataURL('image/jpeg',.82),...load('gal',[])].slice(0,12));x.textContent='Сохранено'};im.src=png()}
  if(s.a==='gal')gallery(load('gal',[]).map(src=>({src})).concat(['helion','chronos','somnium','forge','synapse'].map(n=>({src:n+'.jpg'}))))};
 b.oninput=e=>{const p=e.target.dataset.p;if(p){if(sel===null)return;const o=d.n[sel],v=p==='opacity'?+e.target.value/100:+e.target.value;o.a[p]=v;commit();layer.children[sel][p](v);layer.batchDraw();tr.forceUpdate();return}if(e.target.dataset.f){d.f[+e.target.dataset.f]=+e.target.value;commit();filters()}else if(e.target.hasAttribute('data-c')&&sel!==null&&d.n[sel].k!=='Image'){const o=d.n[sel];o.a[o.k==='Line'?'stroke':'fill']=e.target.value;commit();draw()}};
 b.onchange=e=>{const f=e.target.type==='file'&&e.target.files[0];if(!f)return;const im=new Image();im.onload=()=>{const k=Math.min(1,1280/im.width),c=document.createElement('canvas');c.width=im.width*k;c.height=im.height*k;c.getContext('2d').drawImage(im,0,0,c.width,c.height);const f2=Math.min(d.w/c.width,d.h/c.height);add({k:'Image',src:c.toDataURL('image/jpeg',.85),a:{x:(d.w-c.width*f2)/2,y:(d.h-c.height*f2)/2,width:c.width*f2,height:c.height*f2}});URL.revokeObjectURL(im.src)};im.src=URL.createObjectURL(f)};
 qa(b,'[data-f]').forEach(i=>i.value=d.f[+i.dataset.f]);draw();
 window.NOXetalon?.design({b,name,stage,layer,tr,top,host,clean,gallery,get d(){return d},set d(v){d=v},get sel(){return sel},get tool(){return tool},select,snap,commit,draw,add,png,fit,filters,reformat,setZoom:z=>{zoom=z;fit()},syncF:()=>qa(b,'[data-f]').forEach(i=>i.value=d.f[+i.dataset.f])})})}
['Дизайнер','Фото','Ателье'].forEach(n=>S[n]=design);

/* ===== Юридическая: нормы с сервера, критик и защитник (R1-STU-07, R2-STD-05) ===== */
const LAW_NOTE='Не заменяет юриста. Норма вставляется только с цитатой, найденной сервером (legal.search).';
function legalPanel(b,name,ed){
 const key='law.'+name,st=load(key,{j:'RU',crit:'',def:''});
 const sec=document.createElement('section');sec.className='rd-law';sec.setAttribute('aria-label','Нормы и проверка');
 sec.innerHTML='<div class="rd-tools" role="group" aria-label="Юрисдикция">'+[['RU','Россия'],['ES','Испания']].map(([v,l])=>`<button type="button" data-lj="${v}" aria-pressed="false">${l}</button>`).join('')+'</div>'
  +'<div class="rd-norm-q"><input aria-label="Тема или статья" placeholder="Тема или статья"><button type="button" data-lg="find">Найти нормы</button></div>'
  +'<p class="rd-why" data-why="norm" role="status"></p><ul class="rd-norms" aria-label="Найденные нормы"></ul>'
  +'<div class="rd-cols"><label>Критик<textarea data-lk="crit" aria-label="Критик"></textarea></label><label>Защитник<textarea data-lk="def" aria-label="Защитник"></textarea></label></div>'
  +'<div class="rd-tools"><button type="button" data-lg="critic">Критик: слабые места</button><button type="button" data-lg="defend">Защитник: возражения</button></div>'
  +'<p class="rd-why" data-why="ai" role="status"></p><p class="m2-n">'+esc(LAW_NOTE)+'</p>';
 b.appendChild(sec);
 const $=x=>sec.querySelector(x),inp=$('input'),norms=$('.rd-norms'),wn=$('[data-why=norm]'),wa=$('[data-why=ai]');
 const crit=$('[data-lk=crit]'),def=$('[data-lk=def]');
 let found=[];
 crit.value=st.crit||'';def.value=st.def||'';
 const paint=()=>sec.querySelectorAll('[data-lj]').forEach(x=>{const on=x.dataset.lj===st.j;x.setAttribute('aria-pressed',on);x.classList.toggle('on',on)});paint();
 const render=()=>{norms.innerHTML='';found.forEach((n,i)=>{const li=document.createElement('li'),t=document.createElement('span'),bt=document.createElement('button');t.textContent=n.cite+': '+n.text;bt.type='button';bt.dataset.ins=i;bt.textContent='Вставить с цитатой';li.append(t,' ',bt);norms.append(li)})};
 const cap=c=>{const B=window.NOXbus;return B&&typeof B.can==='function'?B.can(c):{state:'hold',reason:'шина NOXbus не загружена'}};
 crit.addEventListener('input',()=>{st.crit=crit.value;save(key,st)});
 def.addEventListener('input',()=>{st.def=def.value;save(key,st)});
 sec.addEventListener('click',async e=>{
  const x=e.target.closest('button');if(!x)return;
  if(x.hasAttribute('data-lj')){st.j=x.dataset.lj;save(key,st);paint();found=[];render();wn.textContent='';return}
  if(x.hasAttribute('data-ins')){const n=found[+x.dataset.ins];if(n){ed.commands.insertContent('<p>'+esc(n.cite)+' — '+esc(n.text)+'</p>');wn.textContent='Вставлено с цитатой: '+n.cite}return}
  const act=x.dataset.lg;
  if(act==='find'){
   const qq=inp.value.trim();
   if(!qq){wn.textContent='Введите тему или статью';return}
   const c=cap('legal.search');
   if(c.state!=='ok'){found=[];render();wn.textContent='Нормы: нет данных — '+(c.reason||'функция не подключена');return}
   wn.textContent='Ищу нормы…';
   const env=await window.NOXbus.call('legal.search',{jurisdiction:st.j,q:qq});
   const list=env&&env.state==='ok'&&Array.isArray(env.data)?env.data:[];
   found=list.filter(n=>n&&typeof n.cite==='string'&&n.cite.trim()&&typeof n.text==='string');
   render();
   wn.textContent=found.length?'Найдено с цитатой: '+found.length:'Нормы: нет данных'+(env&&env.reason?' — '+env.reason:'');
   return;
  }
  if(act==='critic'||act==='defend'){
   const ta=act==='critic'?crit:def,doc=ed.getText().trim();
   if(!doc){wa.textContent='Сначала напишите текст документа';return}
   const c=cap('chat.turn');
   if(c.state!=='ok'){wa.textContent='HOLD: '+(c.reason||'сервер не подтвердил функцию');return}
   const head=act==='critic'?'Ты критик: назови слабые места документа и что в нём не доказано.':'Ты защитник: приведи возражения стороны и что из этого можно доказать.';
   ta.value='';wa.textContent='Думаю…';
   const r=window.NOXbus.turn({conversationId:'law-'+name+'-'+act,messages:[{role:'user',content:head+' Нормы называй только если они найдены поиском норм; иначе пиши «норма не найдена».\n\nДокумент:\n'+doc}],context:{page:'studio',studio_id:name,jurisdiction:st.j}},f=>{if(f&&f.type==='text'&&typeof f.delta==='string')ta.value+=f.delta});
   r.done.then(env=>{if(act==='critic')st.crit=ta.value;else st.def=ta.value;save(key,st);wa.textContent=env&&env.state==='ok'?'Готово':'HOLD/ошибка: '+((env&&env.reason)||'ответа нет')});
  }
 });
}

/* ===== Фото: генерация по описанию (R2-STD-01, R3-063). Без сервера — HOLD; история до 50 ===== */
const GEN_MAX=50,SAMPLERS=['Euler','DPM++ 2M','DDIM'];
function genPanel(b){
 const key='gen.hist',hist=load(key,[]);
 const sec=document.createElement('section');sec.className='rd-gen';sec.setAttribute('aria-label','Генерация');
 sec.innerHTML='<h3>Генерация по описанию</h3>'
  +'<label>Описание<textarea data-gf="prompt" rows="2"></textarea></label>'
  +'<label>Чего не должно быть<textarea data-gf="negative" rows="2"></textarea></label>'
  +'<div class="rd-gen-row">'+[['w','Ширина',1024,256,2048,64],['h','Высота',1024,256,2048,64],['steps','Шаги',28,1,100,1],['cfg','CFG',7,1,20,.5],['seed','Seed',0,0,2147483647,1]].map(([k,l,v,mn,mx,s])=>`<label>${l}<input type="number" data-gf="${k}" value="${v}" min="${mn}" max="${mx}" step="${s}"></label>`).join('')+'</div>'
  +'<div class="rd-tools" role="group" aria-label="Сэмплер">'+SAMPLERS.map((x,i)=>`<button type="button" data-gs="${i}" aria-pressed="${i===0}">${x}</button>`).join('')+'</div>'
  +'<div class="rd-gen-row"><button type="button" data-gb="go">Сгенерировать</button><button type="button" data-gb="clear">Очистить историю</button></div>'
  +'<p class="rd-why" role="status"></p><ol class="rd-gen-hist" aria-label="История генераций"></ol>';
 b.appendChild(sec);
 const $=x=>sec.querySelector(x),why=$('.rd-why'),ol=$('.rd-gen-hist');
 let samp=0;
 const field=k=>sec.querySelector(`[data-gf="${k}"]`);
 const num=k=>{const f=field(k),v=parseFloat(f.value),mn=parseFloat(f.min),mx=parseFloat(f.max);return isFinite(v)?Math.min(mx,Math.max(mn,v)):parseFloat(f.defaultValue)};
 const paintHist=()=>{ol.innerHTML='';if(!hist.length){ol.innerHTML='<li>История пуста</li>';return}hist.forEach(h=>{const li=document.createElement('li');li.textContent=h.prompt+' · '+h.sampler;ol.append(li)})};
 paintHist();
 sec.addEventListener('click',async e=>{
  const x=e.target.closest('button');if(!x)return;
  if(x.hasAttribute('data-gs')){samp=+x.dataset.gs;sec.querySelectorAll('[data-gs]').forEach(y=>y.setAttribute('aria-pressed',y===x));return}
  if(x.dataset.gb==='clear'){window.NOXconfirm({what:'Очистить историю генераций',where:'окно «Фото», этот браузер',risk:'список генераций пропадёт',undo:'отменить нельзя',run:()=>{hist.length=0;save(key,hist);paintHist()}});return}
  if(x.dataset.gb!=='go')return;
  const prompt=field('prompt').value.trim();
  if(!prompt){why.textContent='Введите описание';return}
  const B=window.NOXbus,c=B&&typeof B.can==='function'?B.can('graphics.generate'):{state:'hold',reason:'шина NOXbus не загружена'};
  if(c.state!=='ok'){why.textContent='HOLD: '+(c.reason||'генерация не подключена')+'. Картинка без сервера не создаётся.';return}
  const body={prompt,negative:field('negative').value.trim(),width:num('w'),height:num('h'),steps:num('steps'),cfg:num('cfg'),seed:num('seed'),sampler:SAMPLERS[samp]};
  why.textContent='Отправляю…';
  const env=await B.call('graphics.generate',body);
  if(env.state!=='ok'){why.textContent='HOLD/ошибка: '+(env.reason||env.state);return}
  hist.unshift({prompt,sampler:body.sampler,at:Date.now()});hist.length=Math.min(hist.length,GEN_MAX);save(key,hist);paintHist();
  why.textContent='Ответ получен; показ результата здесь пока не подключён';
 });
}

/* ===== галерея: PhotoSwipe ===== */
async function gallery(items,index=0){await need('photoswipe/photoswipe.css','photoswipe/photoswipe.umd.min.js');
 await Promise.all(items.map(it=>new Promise(ok=>{if(it.width)return ok();const im=new Image();im.onload=()=>{it.width=im.naturalWidth;it.height=im.naturalHeight;ok()};im.onerror=ok;im.src=it.src})));
 const p=new PhotoSwipe({dataSource:items,index});p.on('keydown',e=>{if(e.originalEvent.key==='Escape')e.originalEvent.stopPropagation()});p.init()}
window.NOXgallery=gallery;

/* ===== Сайты и Мобильные приложения: GrapesJS ===== */
const IMG=n=>new URL(n+'.jpg',location.href).href;
const CSS='body{margin:0;font-family:system-ui;background:#14110f;color:#eee3d4}h1,h2{margin:.3em 0}.h{padding:60px 24px;background-size:cover;background-position:center}.s{padding:24px}.g{display:flex;flex-wrap:wrap;gap:12px}.c{flex:1 1 160px;background:#221c17;border:1px solid #ff9d3d44;border-radius:14px;padding:16px}.btn{display:inline-block;background:#ff9d3d;color:#14100d;border-radius:10px;padding:12px 20px;text-decoration:none}.nav{display:flex;justify-content:space-around;padding:14px;background:#0d0b09;position:sticky;bottom:0}img{max-width:100%;border-radius:12px}input,textarea{display:block;width:100%;box-sizing:border-box;margin:6px 0;padding:10px;border-radius:8px;border:1px solid #ff9d3d44;background:#0d0b09;color:inherit}'+(document.body.classList.contains('light')?'body{background:#fff9ee;color:#1d1610}.c{background:#fff}.nav,input,textarea{background:#f4e8d0}.h{color:#1d1610}':'');
const hero=(t,a)=>`<header class="h" style="background-image:linear-gradient(#0008,#000b),url('${IMG(a)}')"><h1>${t}</h1><p>Короткое описание</p><a class="btn" href="#">Действие</a></header>`;
const cards=l=>`<section class="s g">${l.map(n=>`<div class="c"><h3>${n}</h3><p>Текст</p></div>`).join('')}</section>`;
const BLOCKS=()=>[['Шапка',hero('Заголовок','helion')],['Заголовок','<h2 class="s">Заголовок раздела</h2>'],['Текст','<p class="s">Текст абзаца.</p>'],['Три карточки',cards(['Первое','Второе','Третье'])],['Картинка',`<img src="${IMG('e_worlds')}" alt="">`],['Кнопка','<a class="btn" href="#">Кнопка</a>'],['Форма','<form class="s" onsubmit="return false"><input placeholder="Имя"><textarea placeholder="Сообщение"></textarea><button class="btn">Отправить</button></form>'],['Нижнее меню','<nav class="nav"><span>Главная</span><span>Поиск</span><span>Профиль</span></nav>']];
const SITE={'Сайты':[['Лендинг','helion',()=>hero('Название проекта','helion')+cards(['Что это','Кому','Как начать'])],['Портфолио','e_atelier',()=>hero('Имя Фамилия','e_atelier')+`<section class="s g">${['e_cinema','e_books','e_music','e_voice'].map(a=>`<div class="c"><img src="${IMG(a)}" alt=""><p>Работа</p></div>`).join('')}</section>`],['Статья','e_books',()=>`<article class="s"><h1>Заголовок статьи</h1><img src="${IMG('e_books')}" alt=""><p>Вступление.</p><h2>Раздел</h2><p>Текст.</p></article>`],['Контакты','e_council',()=>'<section class="s"><h1>Связаться</h1><form onsubmit="return false"><input placeholder="Имя"><input placeholder="Почта"><textarea placeholder="Сообщение"></textarea><button class="btn">Отправить</button></form></section>']],
'Мобильные приложения':[['Лента','e_new',()=>hero('Лента','e_new')+cards(['Запись'])+cards(['Запись'])+BLOCKS()[7][1]],['Профиль','e_mind',()=>`<section class="s"><img src="${IMG('e_mind')}" alt=""><h2>Имя</h2></section>`+cards(['Настройки','История'])+BLOCKS()[7][1]],['Чат','e_voice',()=>'<section class="s"><div class="c">Привет</div><br><div class="c">Ответ</div><input placeholder="Сообщение"></section>'+BLOCKS()[7][1]],['Вход','e_install',()=>'<section class="s" style="padding-top:80px"><h1>Вход</h1><input placeholder="Почта"><a class="btn" href="#">Дальше</a></section>']]};
function site(b,name){const mob=name==='Мобильные приложения';boot(b,['grapesjs/grapes.min.css','grapesjs/grapes.min.js'],()=>{
 const key='nox.r.gjs.'+name,T=SITE[name];let fresh=!localStorage.getItem(key);
 b.innerHTML=bar('<button data-a="save">Скачать .html</button><button data-a="see">Предпросмотр</button><button data-a="undo">Отменить</button><button data-a="redo">Вернуть</button><button data-a="del">Убрать блок</button>'+(mob?'':'<button data-d="Desktop">Компьютер</button><button data-d="Mobile portrait">Телефон</button>'))+tpls(T.map(t=>[t[0],t[1]]))+'<p class="m2-n">Блоки: перетащите из боковой панели (на телефоне — кнопка «Блоки и стиль»); нажмите на элемент в холсте, чтобы править. Публикация и сборка APK ждут сервер.</p><div class="rd-gjs"></div><iframe title="Предпросмотр" sandbox hidden></iframe>';
 const ed=grapesjs.init({i18n:{locale:'ru',detectLocale:false,messagesAdd:{ru:{deviceManager:{device:'Экран',devices:{desktop:'Компьютер',tablet:'Планшет',mobileLandscape:'Телефон боком',mobilePortrait:'Телефон'}},styleManager:{empty:'Выберите элемент, чтобы менять стиль'},traitManager:{empty:'Выберите элемент'},blockManager:{labels:{},categories:{}},selectorManager:{label:'Классы',selected:'Выбрано',emptyState:'— состояние —'}}}},container:q(b,'.rd-gjs'),height:'520px',width:'auto',telemetry:false,cssIcons:'',noticeOnUnload:false,storageManager:{type:'local',autosave:true,autoload:true,stepsBeforeSave:1,options:{local:{key}}},blockManager:{blocks:BLOCKS().map(([label,content],i)=>({id:'b'+i,label,content}))},...(mob?{deviceManager:{default:'phone',devices:[{id:'phone',name:'Телефон',width:'375px'}]}}:{})});
 /* быстрое закрытие: пока GrapesJS дорисовывается, destroy и отсоединённый iframe дают pageerror (lastComponent, body),
    поэтому молодой редактор не уничтожаем, а оставляем сборщику мусора */
 let ready=false,gone=false,born=Date.now();
 clean(()=>{gone=true;if(ready){try{ed.store()}catch(e){}}if(ready&&Date.now()-born>3000){try{ed.destroy()}catch(e){}}});
 /* сначала стили, потом блоки: setStyle после setComponents стирал фон шапки из inline-style */
 const use=i=>{ed.setStyle(CSS);ed.setComponents(T[i][2]())};
 /* телефон: боковая панель стилей и блоков открывается кнопкой, холст во всю ширину */
 const side=document.createElement('button');side.type='button';side.dataset.a='side';side.textContent='Блоки и стиль';side.setAttribute('aria-pressed','false');
 if(matchMedia('(max-width:700px)').matches){q(b,'.rd-gjs').classList.add('h6-narrow');q(b,'.m2-bar,.rf-rail')?.prepend(side)}
 ed.on('load',()=>{if(gone)return;ready=true;if(fresh)use(0)});
 const page=()=>`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>${ed.getCss()}</style>${ed.getHtml()}`;
 b.onclick=e=>{const x=e.target.closest('button');if(!x||x.closest('.rd-gjs'))return;const s=x.dataset,f=q(b,':scope>iframe');
  if(s.a==='side'){const on=q(b,'.rd-gjs').classList.toggle('h6-side');x.setAttribute('aria-pressed',String(on));if(on)ed.Panels.getButton('views','open-blocks')?.set('active',true);ed.refresh()}
  if(s.tpl)use(+s.tpl);if(s.d)ed.setDevice(s.d);
  if(s.a==='undo')ed.UndoManager.undo();if(s.a==='redo')ed.UndoManager.redo();if(s.a==='del')ed.getSelected()?.remove();
  if(s.a==='save')dl(mob?'ekran.html':'sait.html',textUrl(page(),'text/html'));
  if(s.a==='see'){f.hidden=!f.hidden;if(!f.hidden){f.srcdoc=page();f.style.cssText=`height:520px;width:${mob?'375px':'100%'};max-width:100%;margin:auto`}}}})}
['Сайты','Мобильные приложения'].forEach(n=>S[n]=site);

/* ===== Код: Monaco ===== */
const SAMPLES=[['Числа','server','<h2>Квадраты</h2>\n<p id="o"></p>\n<script>\n  o.textContent = [1,2,3].map(n => n*n).join(", ");\n<\/script>'],['Часы','e_tasks2','<h1 id="t"></h1>\n<script>\n  setInterval(() => t.textContent = new Date().toLocaleTimeString(), 500);\n<\/script>'],['Анимация','e_music','<canvas id="c" width="300" height="150"></canvas>\n<script>\n  const g = c.getContext("2d"); let x = 0;\n  (function f(){ g.clearRect(0,0,300,150); g.fillStyle="#ff9d3d"; g.fillRect(x=(x+2)%300,60,30,30); requestAnimationFrame(f) })();\n<\/script>'],['Форма','e_new','<input id="i" placeholder="Имя"> <button onclick="o.textContent=\'Привет, \'+i.value">Ок</button>\n<p id="o"></p>']];
function code(b){boot(b,['monaco/vs/loader.js'],()=>{
 b.innerHTML=bar('<button data-a="run">Запустить на сервере</button><button data-a="vim">Vim</button><button data-a="save">Скачать .html</button><button data-a="clr">Сбросить</button><button data-a="nf">+ Файл</button><button data-a="rmf">Удалить файл</button><button data-a="snap">Снимок версии</button><button data-a="diff">Сравнить со снимком</button><button data-a="tests">Тесты</button><span>В браузере код не исполняется</span>')+'<div class="rd-files" role="tablist" aria-label="Файлы" style="display:flex;gap:6px;overflow-x:auto;padding:4px 0"></div><div class="rd-diffbar" hidden style="display:flex;gap:8px;flex-wrap:wrap"><button data-a="acc">Принять текущее</button><button data-a="rej">Вернуть снимок</button></div><div class="rd-diff" hidden style="height:360px"></div>'+tpls(SAMPLES.map(t=>[t[0],t[1]]))+'<div class="m2-split half"><div class="rd-code" style="height:360px"></div><div class="rd-out" role="status" aria-label="Результат">Результата пока нет. Запуск идёт на сервере, после подтверждения.</div></div>';
 const out=q(b,'.rd-out'),host=q(b,'.rd-code');let ed=null,dead=false;clean(()=>{dead=true;ed&&ed.dispose()});
 const say=t=>{out.textContent=t};
 const run=()=>{const B=window.NOXbus,c=B&&typeof B.can==='function'?B.can('code.run'):{state:'hold',reason:'шина NOXbus не загружена'};
  if(c.state!=='ok'){say('HOLD: '+(c.reason||'запуск на сервере не подключён')+'. Код не исполнен.');return}
  window.NOXconfirm({what:'Запустить код на сервере',where:'K1, изолированная песочница; текст кода уйдёт на сервер',risk:'код выполнится на сервере',undo:'отменить нельзя после запуска',run:async()=>{say('Запускаю…');const env=await B.call('code.run',{language:'html',code:ed.getValue()});say(env.state==='ok'?(typeof env.data==='string'?env.data:JSON.stringify(env.data,null,2)):'HOLD/ошибка: '+(env.reason||env.state))}})};
 window.require.config({paths:{vs:new URL('vendor/monaco/vs',location.href).href}});
 window.require(['vs/editor/editor.main'],()=>{if(dead)return;ed=monaco.editor.create(host,{value:files.list[files.cur].t,language:lang(files.list[files.cur].n),theme:document.body.classList.contains('light')?'vs':'vs-dark',automaticLayout:true,minimap:{enabled:false},fontSize:13,ariaLabel:'Код'});ed.onDidChangeModelContent(()=>{files.list[files.cur].t=ed.getValue();keepF()});host.dataset.ready=1;tabs()});
 /* локальное дерево файлов (плоское) и сравнение со снимком на Monaco diff */
 const files=load('files',null)||{cur:0,list:[{n:'index.html',t:load('code',SAMPLES[0][2])}]};let diff=null;
 const keepF=()=>{save('files',files);save('code',files.list[0].t)};
 const lang=n=>({js:'javascript',css:'css',json:'json',md:'markdown',py:'python',ts:'typescript'})[n.split('.').pop()]||'html';
 const tabs=()=>{const h=q(b,'.rd-files');h.innerHTML=files.list.map((f,i)=>`<button type="button" role="tab" data-f="${i}" aria-selected="${i===files.cur}" style="flex:none;min-height:40px;padding:0 12px;border-radius:8px;border:1px solid ${i===files.cur?'#ff9d3d':'#ff9d3d33'}">${esc(f.n)}</button>`).join('')};
 const closeDiff=()=>{if(!diff)return;const m=diff.getModel();diff.dispose();m.original.dispose();m.modified.dispose();diff=null;q(b,'.rd-diff').hidden=true;q(b,'.rd-diffbar').hidden=true;q(b,'.m2-split').style.display=''};
 const open=i=>{closeDiff();files.cur=i;keepF();ed.setValue(files.list[i].t);monaco.editor.setModelLanguage(ed.getModel(),lang(files.list[i].n));tabs()};
 clean(()=>{try{closeDiff()}catch(e){}});
 b.onclick=e=>{const x=e.target.closest('button');if(!x||!ed||x.closest('.rd-code')||x.closest('.rd-diff'))return;const s=x.dataset,f=files.list[files.cur];
  if(s.f!==undefined)open(+s.f);
  if(s.a==='nf'){let n=1;while(files.list.some(z=>z.n==='file'+n+'.js'))n++;const nm=(prompt('Имя файла','file'+n+'.js')||'').trim().slice(0,60);if(nm){files.list.push({n:nm,t:''});open(files.list.length-1)}}
  if(s.a==='rmf'){if(files.list.length<2){say('Это единственный файл.');return}window.NOXconfirmWipe(f.n,()=>{files.list.splice(files.cur,1);open(0)})}
  if(s.a==='snap'){f.snap=ed.getValue();keepF();say('Снимок «'+f.n+'» сохранён в этом браузере.')}
  if(s.a==='diff'){if(diff){closeDiff();return}if(f.snap===undefined){say('Сначала нажмите «Снимок версии».');return}const h=q(b,'.rd-diff');h.hidden=false;q(b,'.rd-diffbar').hidden=false;q(b,'.m2-split').style.display='none';
   diff=monaco.editor.createDiffEditor(h,{readOnly:true,renderSideBySide:h.clientWidth>700,automaticLayout:true,minimap:{enabled:false},theme:document.body.classList.contains('light')?'vs':'vs-dark'});diff.setModel({original:monaco.editor.createModel(f.snap,lang(f.n)),modified:monaco.editor.createModel(f.t,lang(f.n))})}
  if(s.a==='acc'){f.snap=f.t;keepF();closeDiff();say('Изменения приняты: снимок обновлён.')}
  if(s.a==='rej'){const t=f.snap;closeDiff();ed.setValue(t);say('Файл возвращён к снимку.')}
  if(s.a==='tests')say('HOLD: тесты выполняются только на сервере, запуск тестов не подключён. Результатов нет.');
  if(s.tpl){ed.setValue(SAMPLES[+s.tpl][2]);say('Пример вставлен. Запуск — отдельной кнопкой')}
  if(s.a==='run')run();
  if(s.a==='vim')say('HOLD: режим Vim не подключён: пакета monaco-vim нет в vendor/ (лицензию проверяет H01).');
  if(s.a==='save')dl('nox.html',textUrl(ed.getValue(),'text/html'));
  if(s.a==='clr')window.NOXconfirmWipe('Код',()=>{ed.setValue(SAMPLES[0][2]);say('Результата пока нет. Запуск идёт на сервере, после подтверждения.')})}})}
S['Код']=code;S['Код-студия']=code;

/* ===== Перевод: ваша редакция, TMX, лист заверения, длина строк (R2-CHAT-20, R1-ST2-05) ===== */
const oldTr=S['Перевод'];
if(oldTr)S['Перевод']=(b,n)=>{oldTr(b,n);
 const LANG={'русский':'ru','испанский':'es','английский':'en'};
 const box=document.createElement('div');box.className='rd-tmx';box.style.cssText='display:grid;gap:8px;margin-top:10px';
 box.innerHTML='<label class="m2-f">Ваша редакция перевода (строка к строке)<textarea class="rd-tgt" rows="5"></textarea></label><div class="m2-bar"><button type="button" data-t="exp">Скачать TMX</button><label class="m2-file">Открыть TMX<input type="file" accept=".tmx,.xml" hidden></label><button type="button" data-t="cert">Лист заверения</button><button type="button" data-t="cols" aria-pressed="false">Три колонки</button><button type="button" data-t="docx">Скачать DOCX</button></div><div class="rd-cols3" hidden></div><p class="m2-n rd-len" role="status"></p>';
 b.append(box);const src=q(b,'[data-k=a]'),tgt=q(box,'.rd-tgt'),msg=q(box,'.rd-len'),sel=()=>qa(b,'select').map(x=>LANG[x.value]);
 tgt.value=load('tr.tgt','');
 const lines=()=>{const a=src.value.split('\n'),c=tgt.value.split('\n');return a.map((x,i)=>[x.trim(),(c[i]||'').trim()]).filter(p=>p[0])};
 const len=()=>{const p=lines().filter(x=>x[1]);msg.textContent=p.length?'Пар: '+p.length+'. Длиннее оригинала более чем на 30%: '+p.filter(x=>x[1].length>x[0].length*1.3).length+'.':'Переведённых пар пока нет.'};
 tgt.oninput=e=>{e.stopPropagation();save('tr.tgt',tgt.value);len()};len();
 q(box,'input[type=file]').onchange=async e=>{e.stopPropagation();const f=e.target.files[0];if(!f)return;if(f.size>5e6){msg.textContent='Файл больше 5 МБ отклонён.';return}
  const d=new DOMParser().parseFromString(await f.text(),'application/xml'),tu=[...d.getElementsByTagName('tu')].map(u=>[...u.getElementsByTagName('tuv')].map(v=>(v.getElementsByTagName('seg')[0]?.textContent||'').replace(/\s+/g,' ').trim())).filter(p=>p.length>1);
  if(d.getElementsByTagName('parsererror').length||!tu.length){msg.textContent='Это не TMX с парами сегментов.';return}
  src.value=tu.map(p=>p[0]).join('\n');tgt.value=tu.map(p=>p[1]).join('\n');src.dispatchEvent(new Event('input'));save('tr.tgt',tgt.value);len()};
 /* «Оригинал · Перевод · Пояснения»: строки сегмента имеют общую высоту */
 const cols=q(box,'.rd-cols3'),notes=load('tr.notes',[]);
 const table=()=>{const a=src.value.split('\n'),c=tgt.value.split('\n');cols.innerHTML=a.map((x,i)=>`<fieldset style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:6px;border:1px solid #ff9d3d33;border-radius:10px;padding:8px;margin:0 0 6px"><legend>${i+1}</legend><div aria-label="Оригинал" style="white-space:pre-wrap">${esc(x)}</div><textarea data-c="${i}" rows="2" aria-label="Перевод, строка ${i+1}">${esc(c[i]||'')}</textarea><textarea data-n="${i}" rows="2" aria-label="Пояснение, строка ${i+1}" placeholder="Пояснение">${esc(notes[i]||'')}</textarea></fieldset>`).join('')};
 cols.oninput=e=>{e.stopPropagation();const d=e.target.dataset;if(d.c!==undefined){const c=tgt.value.split('\n');while(c.length<=+d.c)c.push('');c[+d.c]=e.target.value.replace(/\n/g,' ');tgt.value=c.join('\n');save('tr.tgt',tgt.value);len()}else if(d.n!==undefined){notes[+d.n]=e.target.value;save('tr.notes',notes)}};
 box.onclick=e=>{const x=e.target.closest('button');if(!x)return;e.stopPropagation();const[from,to]=sel(),p=lines().filter(z=>z[1]);
  if(x.dataset.t==='cols'){cols.hidden=!cols.hidden;x.setAttribute('aria-pressed',String(!cols.hidden));if(!cols.hidden)table();return}
  if(x.dataset.t==='docx'){if(!p.length){msg.textContent='Сначала впишите исходный текст и свою редакцию перевода.';return}
   need('docx/docx.umd.js').then(async()=>{const D=window.docx,c=t=>new D.TableCell({children:[new D.Paragraph(t)],width:{size:33,type:D.WidthType.PERCENTAGE}}),a=src.value.split('\n'),t=tgt.value.split('\n');
    const doc=new D.Document({sections:[{children:[new D.Table({width:{size:100,type:D.WidthType.PERCENTAGE},rows:[['Оригинал','Перевод','Пояснения'],...a.map((z,i)=>[z,t[i]||'',notes[i]||''])].filter(r=>r[0].trim()).map(r=>new D.TableRow({children:r.map(c)}))})]}]});
    dl('perevod.docx',URL.createObjectURL(await D.Packer.toBlob(doc)))}).catch(()=>{msg.textContent='DOCX не собран: модуль не загрузился.'});return}
  if(!p.length){msg.textContent='Сначала впишите исходный текст и свою редакцию перевода.';return}
  if(x.dataset.t==='exp')dl('nox.tmx',textUrl('<?xml version="1.0" encoding="UTF-8"?>\n<tmx version="1.4"><header creationtool="NOX" creationtoolversion="1" datatype="plaintext" segtype="sentence" adminlang="ru" srclang="'+from+'" o-tmf="NOX"/><body>\n'+p.map(z=>'<tu><tuv xml:lang="'+from+'"><seg>'+esc(z[0])+'</seg></tuv><tuv xml:lang="'+to+'"><seg>'+esc(z[1])+'</seg></tuv></tu>').join('\n')+'\n</body></tmx>','application/xml'));
  if(x.dataset.t==='cert')dl('list-zavereniya.txt',textUrl('ЛИСТ ЗАВЕРЕНИЯ ПЕРЕВОДА\n\nЯзыки: '+from+' → '+to+'\nСегментов: '+p.length+'\nДата: '+new Date().toLocaleDateString('ru-RU')+'\n\nПереводчик (ФИО): ______________________\nДокумент, удостоверяющий квалификацию: ______________________\nПодпись: ______________________\n\nЛист не является нотариальным заверением.\n\n'+p.map((z,i)=>(i+1)+'. '+z[0]+'\n   '+z[1]).join('\n')))};
};

/* ===== Холст: Excalidraw ===== */
function canvas(b){window.EXCALIDRAW_ASSET_PATH=new URL('vendor/excalidraw/',location.href).href;boot(b,['excalidraw/excalidraw.min.css','excalidraw/excalidraw.min.js'],()=>{
 b.innerHTML=bar('<button data-a="png">Скачать PNG</button><button data-a="json">Скачать проект</button><span>Свободная доска, сохраняется в браузере</span>')+'<div class="rd-ex"></div>';
 const host=q(b,'.rd-ex');let last=load('ex',null);
 const x=NoxExcalidraw.mount(host,{theme:document.body.classList.contains('light')?'light':'dark',data:last?{elements:last,appState:{viewBackgroundColor:'#ffffff'}}:{appState:{viewBackgroundColor:'#ffffff'}},onChange:el=>{last=el.filter(e=>!e.isDeleted);save('ex',last);host.dispatchEvent(new CustomEvent('nox-ex',{bubbles:true}))}});
 host.noxApi=x;
 clean(()=>x.unmount());
 b.onclick=async e=>{const t=e.target.closest('.m2-bar button');if(!t||!x.api())return;const els=x.api().getSceneElements();
  if(t.dataset.a==='json')dl('holst.excalidraw',textUrl(JSON.stringify({type:'excalidraw',version:2,elements:els}),'application/json'));
  if(t.dataset.a==='png'){const blob=await NoxExcalidraw.exportToBlob({elements:els,files:x.api().getFiles(),mimeType:'image/png'});dl('holst.png',URL.createObjectURL(blob))}}})}
S['Холст']=canvas;

/* ===== Кинотеатр: Media Chrome ===== */
const oldCinema=S['Кинотеатр'];
S['Кинотеатр']=(b,n)=>{oldCinema(b,n);need('media-chrome/iife/all.js').then(()=>{const v=q(b,'video');if(!v||v.closest('media-controller'))return;const c=document.createElement('media-controller');c.style.cssText='width:100%;border-radius:12px;overflow:hidden';v.before(c);v.removeAttribute('controls');v.slot='media';c.appendChild(v);c.insertAdjacentHTML('beforeend','<media-control-bar><media-play-button></media-play-button><media-time-range></media-time-range><media-time-display showduration></media-time-display><media-mute-button></media-mute-button><media-volume-range></media-volume-range><media-pip-button></media-pip-button><media-fullscreen-button></media-fullscreen-button></media-control-bar>')}).catch(()=>{})};

/* ===== Голос: волна записи WaveSurfer ===== */
const oldVoice=S['Голос'];
S['Голос']=(b,n)=>{oldVoice(b,n);let dead=false;const waves=[];clean(()=>{dead=true;waves.forEach(w=>w.destroy())});
 const mo=new MutationObserver(()=>qa(b,'audio:not([data-w])').forEach(a=>{a.dataset.w=1;need('wavesurfer/wavesurfer.min.js').then(()=>{if(dead)return;const h=document.createElement('div');h.className='rd-wave';a.before(h);waves.push(WaveSurfer.create({container:h,media:a,height:56,waveColor:'#8a5a34',progressColor:'#ff9d3d'}))})}));mo.observe(b,{childList:true,subtree:true});clean(()=>mo.disconnect())};

/* ===== Данные: график ECharts по CSV ===== */
const oldData=S['Данные'];
S['Данные']=(b,n)=>{oldData(b,n);need('echarts/echarts.min.js').then(()=>{const cv=q(b,'canvas'),ta=q(b,'textarea');if(!cv||!ta)return;cv.hidden=true;const box=document.createElement('div');box.className='rd-chart';cv.before(box);
 const kind=document.createElement('div');kind.className='rd-tools';kind.innerHTML=['bar:Столбцы','line:Линия','pie:Круг'].map(x=>{const[k,l]=x.split(':');return`<button type="button" data-k="${k}">${l}</button>`}).join('');box.before(kind);
 const ch=echarts.init(box,'dark');let k='bar';const draw=()=>{const r=ta.value.split('\n').map(l=>l.split(/[,;\t]/)).filter(x=>x.length>1&&!isNaN(parseFloat(x[1])));
  ch.setOption({backgroundColor:'transparent',color:['#ff9d3d','#c2571c','#e9dccb','#8a5a34','#ffc46b'],tooltip:{},xAxis:k==='pie'?{show:false}:{type:'category',data:r.map(x=>x[0])},yAxis:k==='pie'?{show:false}:{},series:[{type:k,data:r.map(x=>({name:x[0],value:parseFloat(x[1])})),radius:'70%'}]},true)};
 kind.onclick=e=>{if(e.target.dataset.k){k=e.target.dataset.k;draw()}};ta.addEventListener('input',draw);const ro=new ResizeObserver(()=>box.clientWidth&&ch.resize());ro.observe(box);clean(()=>{ro.disconnect();ch.dispose()});draw()})};

/* ===== Узловые схемы (ref23, как n8n): Drawflow ===== */
const FLOW={'Архитектор':['Клиент','API','Очередь','Модель','Память'],'Конструктор вселенной':['Мир','Законы','Места','События'],'Стратегия':['Цель','Сценарий А','Сценарий Б','Первый шаг'],'Генератор бизнес-идей':['Проблема','Клиент','Решение','Деньги','Первый шаг'],'Диаграммы':['Начало','Проверка','Готово'],'Карта знаний':['NOX','Память','Роли','Студии','Задачи']};
const KINDS=['Триггер','Роль','Модель','Память','Инструмент','Условие','Узел'];
function flow(b,name){boot(b,['drawflow/drawflow.min.css','drawflow/drawflow.min.js'],()=>{
 const key='flow.'+name,idea=name==='Генератор бизнес-идей';
 b.innerHTML=bar(KINDS.map(k=>`<button type="button" data-add="${k}">+ ${k}</button>`).join('')+'<button data-a="del">Удалить узел</button><button data-a="zin">Ближе</button><button data-a="zout">Дальше</button><button data-a="json">Скачать .json</button><button data-a="clr">Сбросить</button>')+(idea?'<div class="rd-idea"><input class="m2-topic" placeholder="Тема идеи" aria-label="Тема идеи"><button data-a="idea">Черновик по теме</button></div>':'')+'<div class="rd-idea rd-text"><input class="m2-text" placeholder="Схема текстом" aria-label="Схема текстом"><button type="button" data-a="text">Построить из текста</button><p class="m2-n rd-txt-why" role="status"></p></div><p class="m2-n">Тяните узлы, соединяйте точки по краям, подписи правятся прямо в узле. Запуск схемы ждёт сервер.</p><div class="rd-flow"></div>';
 const host=q(b,'.rd-flow'),ed=new Drawflow(host);ed.reroute=true;ed.start();let sel=null,ready=false;
 const node=(t,k,x,y)=>ed.addNode('n',1,1,x,y,'n',{name:t},`<small>${esc(k)}</small><input df-name aria-label="Подпись узла">`);
 const narrow=()=>host.clientWidth<600;
 const init=()=>{const ids=FLOW[name].map((t,i)=>narrow()?node(t,i?'Узел':'Триггер',34+(i%2)*110,20+i*92):node(t,i?'Узел':'Триггер',30+(i%3)*230,50+Math.floor(i/3)*170+(i%3)*30));ids.slice(1).forEach((id,i)=>ed.addConnection(ids[i],id,'output_1','input_1'))};
 const old=load(key,null);if(old)ed.import(old);else init();
 const keep=()=>{if(ready)save(key,ed.export())};ready=true;keep();
 ['nodeCreated','nodeRemoved','nodeMoved','nodeDataChanged','connectionCreated','connectionRemoved'].forEach(e=>ed.on(e,keep));
 ed.on('nodeSelected',id=>sel=id);ed.on('nodeUnselected',()=>setTimeout(()=>sel=null,200));
 if(idea){const P=load('passport',{t:'',use:'',com:'',wow:'',ready:''}),d=document.createElement('details');d.className='rd-pass';d.innerHTML='<summary style="min-height:44px;line-height:44px">Паспорт идеи</summary>'+[['t','Идея в одной фразе'],['use','Личная польза'],['com','Коммерция (без цен)'],['wow','Что удивляет (WOW)'],['ready','Готовность: что уже есть']].map(([k,n])=>`<label class="m2-f">${n}<textarea data-p="${k}" rows="2">${esc(P[k])}</textarea></label>`).join('')+'<div class="m2-bar"><label>Куда <select class="rd-to"><option>Писатель</option><option>Дизайнер</option><option>Холст</option><option>Код</option><option>Видео</option><option>Сайты</option></select></label><button type="button" data-a="hand">Передать в студию</button><button type="button" data-a="pmd">Скачать паспорт</button></div><p class="m2-n rd-pw" role="status"></p>';
  q(b,'.rd-text').before(d);d.oninput=e=>{const k=e.target.dataset.p;if(k){P[k]=e.target.value;save('passport',P)}};
  const md=()=>'Паспорт идеи\nИдея: '+P.t+'\nЛичная польза: '+P.use+'\nКоммерция: '+P.com+'\nWOW: '+P.wow+'\nГотовность: '+P.ready;
  d.addEventListener('click',e=>{const a=e.target.closest('button')?.dataset.a;if(!a)return;e.stopPropagation();const w=q(d,'.rd-pw');if(!P.t.trim()){w.textContent='Сначала напишите идею в одной фразе.';return}
   if(a==='pmd')dl('pasport-idei.txt',textUrl(md()));
   if(a==='hand'){const to=q(d,'.rd-to').value;try{sessionStorage.setItem('nox.handoff',JSON.stringify({to,from:name,text:md()}))}catch(e){}const t=document.querySelector(`#studios .tl[data-t="${to}"]`);if(!t){w.textContent='Студия не найдена.';return}document.getElementById('sheet').hidden=true;setTimeout(()=>t.click(),50)}})}
 if(name==='Архитектор'){const a=document.createElement('button');a.type='button';a.textContent='Карта A01–A32';a.onclick=e=>{e.stopPropagation();window.NOXconfirmWipe(name,()=>{ed.clear();const col=narrow()?2:8;for(let i=0;i<32;i++){const c='A'+String(i+1).padStart(2,'0');node(c,'Узел '+c,30+(i%col)*(narrow()?130:170),20+Math.floor(i/col)*100)}keep();q(b,'.rd-txt-why').textContent='32 узла с кодами. Названий в источнике нет — впишите свои.'})};q(b,'.rd-text').append(a)}
 let mm=0;
 const drawText=(t,w)=>{w.textContent='Строю…';need('mermaid/mermaid.min.js').then(async()=>{
   mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'dark',flowchart:{htmlLabels:false}});
   /* «A -> B -> C», по связи в строке или через «;»; готовый текст mermaid берётся как есть */
   let src=t;if(!/^\s*(graph|flowchart|sequenceDiagram|classDiagram|stateDiagram|erDiagram|gantt|mindmap|journey|pie|timeline)\b/.test(t)){const ids=new Map(),id=v=>{if(!ids.has(v))ids.set(v,'n'+ids.size);return ids.get(v)+'["'+v.replace(/["<>]/g,' ')+'"]'};
    src='flowchart TD\n'+t.split(/[;\n]+/).map(l=>l.split(/-+>|→/).map(v=>v.trim()).filter(Boolean)).filter(a=>a.length).map(a=>a.map(id).join(' --> ')).join('\n')}
   const {svg}=await mermaid.render('rdmm'+Date.now()+(mm++),src);let o=q(b,'.rd-mm');if(!o){o=document.createElement('div');o.className='rd-mm';o.style.cssText='overflow:auto;background:#14110f;border-radius:12px;padding:8px';q(b,'.rd-text').after(o)}
   o.innerHTML=svg;const d=document.createElement('button');d.type='button';d.textContent='Скачать SVG';d.onclick=ev=>{ev.stopPropagation();dl('nox-shema.svg',textUrl(svg,'image/svg+xml'))};o.append(d);w.textContent='Построено из текста.'}).catch(()=>{w.textContent='Текст схемы не разобран. Пример: Заявка -> Проверка -> Готово'})};
 let n=0;b.onclick=e=>{const x=e.target.closest('button');if(!x||x.closest('.rd-flow'))return;const s=x.dataset;
  if(s.add){n++;node(s.add,s.add,(40+(n%4)*40-ed.canvas_x)/ed.zoom,(30+(n%5)*55-ed.canvas_y)/ed.zoom)}
  if(s.a==='del'){const id=sel||Object.keys(ed.export().drawflow.Home.data).pop();if(id){ed.removeNodeId('node-'+id);sel=null}}
  if(s.a==='zin')ed.zoom_in();if(s.a==='zout')ed.zoom_out();
  if(s.a==='json')dl('nox-shema.json',textUrl(JSON.stringify(ed.export()),'application/json'));
  if(s.a==='idea'){const t=q(b,'.m2-topic').value.trim();if(!t)return q(b,'.m2-topic').focus();ed.clear();[`Проблема: что мешает в «${t}»`,'Клиент: кто платит','Решение: что делаем','Деньги: откуда доход','Первый шаг: проверить спрос'].forEach((v,i)=>node(v,'Черновик',narrow()?36:30+(i%3)*230,narrow()?20+i*92:50+Math.floor(i/3)*170));keep()}
  if(s.a==='text'){const t=q(b,'.m2-text').value.trim(),w=q(b,'.rd-txt-why');if(!t){w.textContent='Опишите схему';return}drawText(t,w)}
  if(s.a==='clr')window.NOXconfirmWipe(name,()=>{ed.clear();init();keep()})}})}
Object.keys(FLOW).forEach(n=>S[n]=flow);
})();
