/* H06 · эталоны «Дизайнер» и «Фото» поверх редактора из rdy.js (Konva).
   Готовое: cropperjs (кадрирование), exifr (сведения о файле), qrcode-generator, pdfmake. Сервера нет — HOLD. */
(()=>{
'use strict';
const L=window.NOXetalon.lib,{q,qa,esc,need,dlBlob,cap,tabs,el}=L;
const FORMATS=[['Экран 960×540',960,540,150],['Full HD 1920×1080',1920,1080,150],['Квадрат 1080×1080',1080,1080,150],['История 1080×1920',1080,1920,150],['A4 книжный, 150 dpi',1240,1754,150],['A4 альбомный, 150 dpi',1754,1240,150],['Визитка 90×50 мм, 300 dpi',1063,591,300]];
const FONTS=[['system-ui','Системный'],['Georgia, serif','С засечками'],['Arial Black, Impact, sans-serif','Плакатный'],['ui-monospace, monospace','Моно']];
const KINDS=['Rect','Circle','Text','Image','Ring','Line'];
const dataBlob=u=>{const[h,d]=u.split(',');const bin=atob(d),a=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);return new Blob([a],{type:h.slice(5).split(';')[0]})};
const imgLoad=src=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>no(Error('картинка не читается'));i.src=src});
const srcUrl=s=>s.startsWith('data:')?s:s+'.jpg';
/* уменьшенная копия файла: по длинной стороне не больше max */
async function fileImage(f,max=2000){const u=URL.createObjectURL(f);try{const im=await imgLoad(u),k=Math.min(1,max/Math.max(im.width,im.height)),c=document.createElement('canvas');c.width=Math.round(im.width*k);c.height=Math.round(im.height*k);c.getContext('2d').drawImage(im,0,0,c.width,c.height);return{c,ow:im.width,oh:im.height}}finally{URL.revokeObjectURL(u)}}

/* общая часть: вкладки под холстом, масштаб, клавиатура, направляющие, повтор слоя */
function base(A,list,onShow){
 const b=A.b,after=q(b,'.rd-layers');
 const wrap=el('div','et-art');after.after(wrap);
 const T=tabs(wrap,list,onShow);wrap.prepend(T.nav);
 const zoom=el('div','et-row et-zoom','<label>Масштаб<input type="range" min="50" max="300" value="100" data-zoom></label><span data-size></span>');q(b,'.rd-stage').before(zoom);
 const size=()=>q(zoom,'[data-size]').textContent=A.d.w+' × '+A.d.h+' пикс.';size();
 q(zoom,'input').addEventListener('input',e=>{e.stopPropagation();A.setZoom(e.target.value/100)});
 const dup=()=>{if(A.sel===null)return false;const o=JSON.parse(JSON.stringify(A.d.n[A.sel]));o.a.x=(o.a.x||0)+24;o.a.y=(o.a.y||0)+24;A.add(o);return true};
 const move=(dx,dy)=>{const o=A.d.n[A.sel];if(!o)return;A.snap();o.a.x=(o.a.x||0)+dx;o.a.y=(o.a.y||0)+dy;A.commit();A.draw()};
 const host=A.host;host.tabIndex=0;host.setAttribute('aria-label','Холст. Стрелки двигают объект, Delete убирает, Ctrl+Z отменяет, Ctrl+D копирует');
 host.addEventListener('pointerdown',()=>host.focus({preventScroll:true}));
 const press=a=>q(b,`[data-a=${a}]`)?.click()||q(b.closest('.box')||b,`[data-a=${a}]`)?.click();
 host.addEventListener('keydown',e=>{const k=e.key,s=e.shiftKey?10:1,mod=e.ctrlKey||e.metaKey;
  const M={ArrowLeft:[-s,0],ArrowRight:[s,0],ArrowUp:[0,-s],ArrowDown:[0,s]}[k];
  if(M&&A.sel!==null)move(...M);else if((k==='Delete'||k==='Backspace')&&A.sel!==null)press('del');
  else if(mod&&k.toLowerCase()==='z')press(e.shiftKey?'redo':'undo');else if(mod&&k.toLowerCase()==='y')press('redo');else if(mod&&k.toLowerCase()==='d')dup();else return;
  e.preventDefault();e.stopPropagation()});
 /* прилипание к середине листа */
 const guides=[];const clearG=()=>{guides.splice(0).forEach(g=>g.destroy());A.top.batchDraw()};
 A.stage.on('dragmove.et',e=>{const n=e.target;if(!n.getLayer||n.getLayer()!==A.layer)return;clearG();
  const r=n.getClientRect({relativeTo:A.layer}),tol=10;
  [['x',A.d.w,r.x+r.width/2],['y',A.d.h,r.y+r.height/2]].forEach(([ax,len,mid])=>{const off=len/2-mid;if(Math.abs(off)>tol)return;n[ax](n[ax]()+off);
   const g=new Konva.Line({points:ax==='x'?[len/2,0,len/2,A.d.h]:[0,len/2,A.d.w,len/2],stroke:'#ff9d3d',strokeWidth:2,dash:[8,6],listening:false});A.top.add(g);guides.push(g)});A.top.batchDraw()});
 A.stage.on('dragend.et',clearG);
 return{T,size,dup}}

/* ===================== Дизайнер ===================== */
function designer(A){
 const b=A.b;
 const{T,size,dup}=base(A,[['obj','Объект'],['fmt','Формат'],['add','QR и заливка'],['file','Проект и экспорт']],id=>{if(id==='obj')obj()});
 /* свойства выбранного объекта */
 const O=T.panes.obj;
 O.innerHTML='<p class="m2-n" data-none>Выберите объект на холсте или в списке слоёв.</p><div class="et-form" data-props hidden><label data-only="Text">Текст<textarea rows="2" data-k="text"></textarea></label><label data-only="Text">Шрифт<select data-k="fontFamily">'+FONTS.map(f=>`<option value="${f[0]}">${f[1]}</option>`).join('')+'</select></label><label data-only="Text">Начертание<select data-k="fontStyle"><option value="normal">Обычное</option><option value="bold">Жирное</option><option value="italic">Курсив</option><option value="bold italic">Жирный курсив</option></select></label><label>Обводка<input type="color" data-k="stroke" value="#000000"></label><label>Толщина обводки<input type="range" data-k="strokeWidth" min="0" max="30" value="0"></label><label>Тень<input type="range" data-k="shadowBlur" min="0" max="60" value="0"></label><label data-only="Rect">Скругление<input type="range" data-k="cornerRadius" min="0" max="200" value="0"></label></div><div class="et-row"><button type="button" data-al="l">К левому краю</button><button type="button" data-al="cx">По центру</button><button type="button" data-al="r">К правому краю</button><button type="button" data-al="t">К верху</button><button type="button" data-al="cy">По середине</button><button type="button" data-al="b">К низу</button><button type="button" data-al="dup">Копия слоя</button></div>';
 let last=null;
 const obj=()=>{const o=A.sel===null?null:A.d.n[A.sel];q(O,'[data-none]').hidden=!!o;q(O,'[data-props]').hidden=!o;if(!o)return;
  qa(O,'[data-only]').forEach(x=>x.hidden=x.dataset.only!==o.k);
  qa(O,'[data-k]').forEach(i=>{if(i===document.activeElement)return;const v=o.a[i.dataset.k];i.value=v??(i.type==='color'?'#000000':i.tagName==='SELECT'?i.options[0].value:i.type==='range'?0:'')})};
 let editing=null;
 O.addEventListener('input',e=>{const k=e.target.dataset.k;if(!k)return;e.stopPropagation();const o=A.d.n[A.sel];if(!o)return;
  const stamp=A.sel+k;if(editing!==stamp){A.snap();editing=stamp}
  o.a[k]=e.target.type==='range'?+e.target.value:e.target.value;
  if(k==='strokeWidth'&&!o.a.stroke)o.a.stroke=q(O,'[data-k=stroke]').value;
  if(k==='shadowBlur'){o.a.shadowColor='#000';o.a.shadowOpacity=.7;o.a.shadowOffsetY=Math.round(o.a[k]/3)}
  A.commit();A.draw()});
 O.addEventListener('change',e=>{e.stopPropagation();editing=null});
 O.addEventListener('click',e=>{const x=e.target.closest('[data-al]');if(!x)return;e.stopPropagation();const a=x.dataset.al;if(a==='dup'){dup();return}
  const n=A.sel===null?null:A.layer.children[A.sel],o=n&&A.d.n[A.sel];if(!o)return;const r=n.getClientRect({relativeTo:A.layer});A.snap();
  const dx=a==='l'?-r.x:a==='r'?A.d.w-r.x-r.width:a==='cx'?(A.d.w-r.width)/2-r.x:0,dy=a==='t'?-r.y:a==='b'?A.d.h-r.y-r.height:a==='cy'?(A.d.h-r.height)/2-r.y:0;
  o.a.x=n.x()+dx;o.a.y=n.y()+dy;A.commit();A.draw()});
 A.stage.on('click.et tap.et dragend.et',()=>setTimeout(()=>{if(!O.hidden)obj()}));
 q(b,'.rd-layers').addEventListener('click',()=>setTimeout(obj));
 /* формат листа */
 const F=T.panes.fmt;
 F.innerHTML='<div class="et-row">'+FORMATS.map((f,i)=>`<button type="button" data-fm="${i}">${f[0]}</button>`).join('')+'</div><p class="m2-n">Объекты масштабируются и остаются по центру. Отмена — «Отменить».</p>';
 F.addEventListener('click',e=>{const x=e.target.closest('[data-fm]');if(!x)return;e.stopPropagation();const f=FORMATS[+x.dataset.fm];A.snap();A.reformat(f[1],f[2]);A.d.dpi=f[3];A.commit();A.fit();A.draw();size()});
 /* QR и градиент */
 const Q=T.panes.add;
 Q.innerHTML='<div class="et-form"><label>Текст или ссылка для QR<input data-qr></label><button type="button" data-g="qr">Добавить QR</button></div><div class="et-form"><label>Цвет 1<input type="color" data-g1 value="#2a211b"></label><label>Цвет 2<input type="color" data-g2 value="#c2571c"></label><button type="button" data-g="bg">Фон-градиент</button><button type="button" data-g="fill">Залить объект градиентом</button></div><p class="rd-why" role="status"></p>';
 Q.addEventListener('click',async e=>{const x=e.target.closest('[data-g]');if(!x)return;e.stopPropagation();const w=q(Q,'.rd-why'),c1=q(Q,'[data-g1]').value,c2=q(Q,'[data-g2]').value,{d}=A;
  if(x.dataset.g==='qr'){const t=q(Q,'[data-qr]').value.trim();if(!t){w.textContent='Введите текст для QR';return}
   try{await need('qrcode-generator/qrcode.js');const Z=window.qrcode;Z.stringToBytes=Z.stringToBytesFuncs['UTF-8'];const z=Z(0,'M');z.addData(t);z.make();const s=Math.round(Math.min(d.w,d.h)*.4);
    A.add({k:'Image',src:z.createDataURL(8,32),a:{x:(d.w-s)/2,y:(d.h-s)/2,width:s,height:s}});w.textContent='QR добавлен слоем'}catch(z){w.textContent='QR не создан: текст слишком длинный или модуль не загрузился'}return}
  const grad=(ww,hh,ox=0,oy=0)=>({fillPriority:'linear-gradient',fillLinearGradientStartPoint:{x:ox,y:oy},fillLinearGradientEndPoint:{x:ox+ww,y:oy+hh},fillLinearGradientColorStops:[0,c1,1,c2]});
  if(x.dataset.g==='bg'){A.snap();d.n.unshift({k:'Rect',a:{x:0,y:0,width:d.w,height:d.h,...grad(d.w,d.h)}});A.select(null);A.commit();A.draw();w.textContent='Фон добавлен нижним слоем'}
  if(x.dataset.g==='fill'){const o=A.sel===null?null:d.n[A.sel];if(!o||o.k==='Image'||o.k==='Line'){w.textContent='Выберите фигуру или текст';return}A.snap();const n=A.layer.children[A.sel],r=n.getClientRect({skipTransform:true});Object.assign(o.a,grad(r.width,r.height,r.x,r.y));A.commit();A.draw();w.textContent='Залито'}});
 /* проект и экспорт */
 const E=T.panes.file;
 E.innerHTML='<div class="et-row"><button type="button" data-ex="pdf">Скачать PDF</button><button type="button" data-ex="jpg">Скачать JPG</button><button type="button" data-ex="x2">PNG ×2</button><button type="button" data-ex="save">Сохранить проект (.json)</button><label class="m2-file">Открыть проект<input type="file" accept=".json,application/json" data-open></label></div><p class="rd-why" role="status"></p>';
 E.addEventListener('click',async e=>{const x=e.target.closest('[data-ex]');if(!x)return;e.stopPropagation();const w=q(E,'.rd-why'),a=x.dataset.ex,{d}=A;
  try{if(a==='pdf'){w.textContent='Собираю PDF…';const k=72/(d.dpi||150);dlBlob('maket.pdf',await L.pdfBlob({pageSize:{width:d.w*k,height:d.h*k},pageMargins:0,content:[{image:A.png(),width:d.w*k,height:d.h*k}]}))}
   if(a==='jpg')dlBlob('maket.jpg',dataBlob(A.png({type:'image/jpeg',quality:.92})));
   if(a==='x2')dlBlob('maket@2x.png',dataBlob(A.png({scale:2})));
   if(a==='save')dlBlob('maket.nox.json',new Blob([JSON.stringify({type:'nox-design',v:1,doc:d})],{type:'application/json'}));
   w.textContent='Файл готов'}catch(z){w.textContent='Файл не собран: '+z.message}});
 E.addEventListener('change',async e=>{if(!e.target.hasAttribute('data-open'))return;e.stopPropagation();const f=e.target.files[0];e.target.value='';const w=q(E,'.rd-why');if(!f)return;
  try{const j=JSON.parse(await f.text()),x=j.doc;
   if(j.type!=='nox-design'||!x||!Array.isArray(x.n)||!(x.w>0&&x.w<=8000&&x.h>0&&x.h<=8000)||!x.n.every(o=>KINDS.includes(o.k)&&o.a&&typeof o.a==='object'&&(o.k!=='Image'||/^(data:image\/|[\w/-]+$)/.test(o.src))&&(o.k!=='Text'||typeof o.a.text==='string')))throw Error();
   A.snap();A.d={n:x.n,f:Array.isArray(x.f)?x.f.map(Number):[0,0,0],w:+x.w,h:+x.h,dpi:+x.dpi||150};A.select(null);A.commit();A.fit();A.draw();size();w.textContent='Проект открыт'}
  catch(z){w.textContent='Это не файл проекта NOX'}});
}

/* ===================== Фото ===================== */
function photo(A){
 const b=A.b,gen=q(b,':scope>.rd-gen'),fbar=q(b,'[data-f="0"]')?.closest('.m2-bar');
 let crop=null;const endCrop=()=>{if(crop){crop.destroy();crop=null}const p=q(b,'[data-crop]');if(p)p.hidden=true};A.clean(endCrop);
 const{T,size}=base(A,[['color','Цвет'],['crop','Кадр'],['mask','Маска'],['info','Файл и экспорт'],['gen','Генерация']],id=>{if(id!=='crop')endCrop();if(id!=='mask')maskOn(false);if(id==='info')info()});
 /* открыть фото как новый лист */
 const open=el('label','m2-file et-open','Открыть фото<input type="file" accept="image/*" data-photo>');
 const bar=q(b,'.m2-bar');bar.prepend(open);const old=q(bar,'.m2-file:not(.et-open)');if(old)old.firstChild.textContent='Слой-картинка';
 const status=el('p','rd-why et-why');status.setAttribute('role','status');q(b,'.rd-stage').before(status);
 open.addEventListener('change',async e=>{e.stopPropagation();const f=e.target.files[0];e.target.value='';if(!f)return;
  if(f.size>40e6){status.textContent='Файл больше 40 МБ — не открываю';return}
  try{status.textContent='Открываю…';let exif=null;try{await need('exifr/exifr.js');exif=await window.exifr.parse(f,{gps:true})||null}catch(x){}
   const{c,ow,oh}=await fileImage(f);A.snap();
   const pick=exif&&{make:exif.Make,model:exif.Model,date:exif.DateTimeOriginal?new Date(exif.DateTimeOriginal).toLocaleString('ru-RU'):undefined,iso:exif.ISO,f:exif.FNumber,exp:exif.ExposureTime,focal:exif.FocalLength,gps:exif.latitude!=null?exif.latitude.toFixed(5)+', '+exif.longitude.toFixed(5):undefined};
   A.d={w:c.width,h:c.height,f:[0,0,0],n:[{k:'Image',src:c.toDataURL('image/jpeg',.9),a:{x:0,y:0,width:c.width,height:c.height}}],info:{name:f.name,bytes:f.size,type:f.type,ow,oh,exif:pick}};
   A.select(null);A.commit();A.syncF();A.fit();A.draw();size();status.textContent='Открыто: '+f.name+(Math.max(ow,oh)>2000?' (уменьшено до '+c.width+'×'+c.height+')':'');if(!T.panes.info.hidden)info()}
  catch(x){status.textContent='Фото не открылось: '+x.message}});
 /* цвет */
 const C=T.panes.color;if(fbar)C.appendChild(fbar);
 C.insertAdjacentHTML('beforeend','<div class="et-form"><label>Насыщенность<input type="range" data-x="sat" min="-100" max="100"></label><label>Оттенок<input type="range" data-x="hue" min="-180" max="180"></label><label>Теплота<input type="range" data-x="warm" min="-100" max="100"></label><label>Детализация<input type="range" data-x="sharp" min="0" max="60"></label></div><div class="et-row" role="group" aria-label="Пресеты"><button type="button" data-pr="none">Оригинал</button><button type="button" data-pr="cine">Кино</button><button type="button" data-pr="warm">Тёплый</button><button type="button" data-pr="bw">Чёрно-белый</button><button type="button" data-pr="sepia">Сепия</button><button type="button" data-pr="invert">Негатив</button><button type="button" data-pr="cmp" aria-pressed="false">Показать «до»</button></div>');
 const PR={none:[[0,0,0],{},false],cine:[[-6,18,0],{sat:-18,warm:28},false],warm:[[4,4,0],{sat:12,warm:45},false],bw:[[0,12,0],{},true],sepia:[[0,0,0],{sepia:1},false],invert:[[0,0,0],{invert:1},false]};
 const syncX=()=>qa(C,'[data-x]').forEach(i=>i.value=(A.d.fx||{})[i.dataset.x]||0);syncX();
 let drag=null;
 C.addEventListener('input',e=>{const k=e.target.dataset.x;if(!k)return;e.stopPropagation();if(drag!==k){A.snap();drag=k}A.d.fx={...A.d.fx,[k]:+e.target.value};A.commit();A.filters()});
 C.addEventListener('change',()=>drag=null);
 const raw=on=>{A.layer.children.forEach(n=>{if(n.getClassName()==='Image'&&n.isCached())n.filters(on?[]:n.filters())});if(on)A.layer.batchDraw();else A.filters()};
 C.addEventListener('click',e=>{const x=e.target.closest('[data-pr]');if(!x)return;e.stopPropagation();const p=x.dataset.pr;
  if(p==='cmp'){const on=x.getAttribute('aria-pressed')!=='true';x.setAttribute('aria-pressed',on);x.textContent=on?'Вернуть обработку':'Показать «до»';raw(on);return}
  const[f,fx,g]=PR[p];A.snap();A.d.f=[...f];A.d.fx={...fx};A.d.g=g;A.commit();A.syncF();syncX();A.draw()});
 /* кадрирование: cropperjs */
 const K=T.panes.crop;
 K.innerHTML='<div class="et-row"><button type="button" data-cr="start">Кадрировать картинку</button></div><div data-crop hidden><div class="et-crop"></div><div class="et-row"><button type="button" data-cr="rl">Повернуть ↶</button><button type="button" data-cr="rr">Повернуть ↷</button><button type="button" data-cr="fx">Отразить ↔</button><button type="button" data-cr="fy">Отразить ↕</button><button type="button" data-ar="0">Свободно</button><button type="button" data-ar="1">1:1</button><button type="button" data-ar="1.3333">4:3</button><button type="button" data-ar="1.7778">16:9</button><button type="button" data-cr="ok">Применить кадр</button><button type="button" data-cr="no">Отмена</button></div></div><p class="rd-why" role="status"></p>';
 let target=-1;
 const imageIndex=()=>A.sel!==null&&A.d.n[A.sel].k==='Image'?A.sel:A.d.n.findIndex(o=>o.k==='Image');
 K.addEventListener('click',async e=>{const x=e.target.closest('button');if(!x)return;e.stopPropagation();const w=q(K,'.rd-why'),a=x.dataset.cr;
  if(a==='start'){const i=imageIndex();if(i<0){w.textContent='На листе нет картинки';return}
   try{await need('cropperjs/cropper.min.css','cropperjs/cropper.min.js')}catch(z){w.textContent='Нет данных: модуль кадрирования не загрузился';return}
   endCrop();target=i;const box=q(K,'.et-crop');box.innerHTML='';const im=el('img');im.alt='Кадрируемая картинка';im.src=srcUrl(A.d.n[i].src);box.appendChild(im);q(K,'[data-crop]').hidden=false;
   crop=new window.Cropper(im,{viewMode:1,autoCropArea:1,background:false,checkOrientation:false});w.textContent='Выберите область';return}
  if(!crop)return;
  if(x.dataset.ar!==undefined)crop.setAspectRatio(+x.dataset.ar||NaN);
  if(a==='rl')crop.rotate(-90);if(a==='rr')crop.rotate(90);
  if(a==='fx')crop.scaleX(-(crop.getData().scaleX||1));if(a==='fy')crop.scaleY(-(crop.getData().scaleY||1));
  if(a==='no'){endCrop();w.textContent=''}
  if(a==='ok'){const c=crop.getCroppedCanvas({maxWidth:2000,maxHeight:2000});if(!c||!c.width){w.textContent='Область пуста';return}
   const src=c.toDataURL('image/jpeg',.9),o=A.d.n[target],base=target===0&&!o.a.rotation;A.snap();o.src=src;
   if(base){A.d.w=c.width;A.d.h=c.height;o.a={x:0,y:0,width:c.width,height:c.height};A.d.mask=[]}
   else{o.a.height=o.a.width*c.height/c.width}
   endCrop();A.select(null);A.commit();A.fit();A.draw();size();drawMask();w.textContent=base?'Кадр применён: '+c.width+'×'+c.height:'Картинка слоя заменена кадром'}});
 /* маска: отдельный слой поверх, в экспорт картинки не попадает */
 const mask=new Konva.Layer({name:'et-mask',opacity:.55});A.stage.add(mask);A.top.moveToTop();
 let on=false,line=null,mode='paint',bw=40;
 const drawMask=()=>{mask.destroyChildren();if(on)mask.add(new Konva.Rect({width:A.d.w,height:A.d.h,fill:'rgba(0,0,0,0.001)'}));(A.d.mask||[]).forEach(s=>mask.add(new Konva.Line({points:s.p,stroke:'#ff2a2a',strokeWidth:s.w,lineCap:'round',lineJoin:'round',globalCompositeOperation:s.erase?'destination-out':'source-over',listening:false})));mask.batchDraw()};
 const maskOn=v=>{if(v===on)return;on=v;if(v){q(b.closest('.box'),'[data-a=move]')?.click()}A.host.style.touchAction=v?'none':'pan-y';A.layer.listening(!v);const t=q(T.panes.mask,'[data-mk=on]');if(t){t.setAttribute('aria-pressed',v);t.textContent=v?'Закончить рисовать маску':'Рисовать маску'}drawMask()};
 A.stage.on('pointerdown.et',()=>{if(!on)return;const p=A.stage.getRelativePointerPosition();A.snap();line={p:[p.x,p.y,p.x+.1,p.y],w:bw,erase:mode==='erase'};(A.d.mask=A.d.mask||[]).push(line);drawMask()});
 A.stage.on('pointermove.et',()=>{if(!line)return;const p=A.stage.getRelativePointerPosition();line.p.push(p.x,p.y);mask.children[mask.children.length-1].points(line.p);mask.batchDraw()});
 A.stage.on('pointerup.et pointercancel.et',()=>{if(line){line=null;A.commit()}});
 /* кнопки других инструментов выключают маску; после отмены маска перерисовывается */
 (b.closest('.box')||b).addEventListener('click',e=>{const x=e.target.closest('[data-a]');if(!x||!b.isConnected)return;if(e.isTrusted&&on&&x.dataset.a!=='undo'&&x.dataset.a!=='redo')maskOn(false);if(['undo','redo'].includes(x.dataset.a))setTimeout(()=>{drawMask();syncX();size()})});
 q(b,'.rd-tpl')?.addEventListener('click',()=>setTimeout(()=>{drawMask();syncX();size()}));
 const M=T.panes.mask;
 M.innerHTML='<div class="et-row"><button type="button" data-mk="on" aria-pressed="false">Рисовать маску</button><button type="button" data-mk="erase" aria-pressed="false">Ластик</button><button type="button" data-mk="clear">Очистить маску</button><button type="button" data-mk="png">Скачать маску PNG</button><label>Кисть маски<input type="range" data-mw min="5" max="200" value="40"></label></div><div class="et-row"><button type="button" data-ai="graphics.inpaint">Дорисовать по маске</button><button type="button" data-ai="graphics.upscale">Увеличить</button><button type="button" data-ai="graphics.segment">Выделить объект</button></div><p class="rd-why" role="status"></p>';
 q(M,'[data-mw]').addEventListener('input',e=>{e.stopPropagation();bw=+e.target.value});
 M.addEventListener('click',async e=>{const x=e.target.closest('button');if(!x)return;e.stopPropagation();const w=q(M,'.rd-why'),a=x.dataset.mk;
  if(a==='on'){maskOn(!on);return}
  if(a==='erase'){mode=mode==='erase'?'paint':'erase';x.setAttribute('aria-pressed',mode==='erase');return}
  if(a==='clear'){A.snap();A.d.mask=[];A.commit();drawMask();return}
  const maskUrl=()=>{const c=document.createElement('canvas'),g=c.getContext('2d');c.width=A.d.w;c.height=A.d.h;g.lineCap=g.lineJoin='round';(A.d.mask||[]).forEach(s=>{g.globalCompositeOperation=s.erase?'destination-out':'source-over';g.strokeStyle='#fff';g.lineWidth=s.w;g.beginPath();g.moveTo(s.p[0],s.p[1]);for(let i=2;i<s.p.length;i+=2)g.lineTo(s.p[i],s.p[i+1]);g.stroke()});g.globalCompositeOperation='destination-over';g.fillStyle='#000';g.fillRect(0,0,c.width,c.height);return c.toDataURL('image/png')};
  if(a==='png'){if(!A.d.mask?.length){w.textContent='Маска пуста';return}dlBlob('mask.png',dataBlob(maskUrl()));w.textContent='Маска скачана: белое — выделено';return}
  if(x.dataset.ai){const id=x.dataset.ai,c=cap(id);if(c.state!=='ok'){w.textContent='HOLD: '+(c.reason||'сервер не подключён')+'. Картинка не меняется.';return}
   if(id==='graphics.inpaint'&&!A.d.mask?.length){w.textContent='Сначала нарисуйте маску';return}
   w.textContent='Отправляю…';const env=await window.NOXbus.call(id,{image:A.png(),mask:maskUrl()});w.textContent=env&&env.state==='ok'?'Ответ получен; показ результата здесь пока не подключён':'HOLD/ошибка: '+((env&&env.reason)||'ответа нет')}});
 drawMask();
 /* сведения и экспорт */
 const I=T.panes.info;
 I.innerHTML='<dl class="et-dl"></dl><div class="et-form"><label>Формат<select data-fmt><option value="image/jpeg">JPG</option><option value="image/png">PNG</option><option value="image/webp">WebP</option></select></label><label>Качество<input type="range" data-ql min="40" max="100" value="92"></label><label>Размер<select data-sc><option value="1">100%</option><option value="0.5">50%</option><option value="0.25">25%</option></select></label><button type="button" data-save>Скачать</button></div><p class="m2-n">Метаданные исходного файла (включая место съёмки) в скачанную копию не переносятся.</p><p class="rd-why" role="status"></p>';
 function info(){const i=A.d.info,x=i&&i.exif||{},v=s=>s===undefined||s===null||s===''?'Нет данных':String(s);
  const rows=[['Файл',i&&i.name],['Размер файла',i&&(i.bytes/1048576).toFixed(2)+' МБ'],['Исходные пиксели',i&&i.ow+' × '+i.oh],['Лист сейчас',A.d.w+' × '+A.d.h],['Камера',[x.make,x.model].filter(Boolean).join(' ')],['Снято',x.date],['ISO',x.iso],['Диафрагма',x.f&&'f/'+x.f],['Выдержка',x.exp&&(x.exp<1?'1/'+Math.round(1/x.exp):x.exp)+' с'],['Фокусное',x.focal&&x.focal+' мм'],['Координаты',x.gps]];
  q(I,'dl').innerHTML=rows.map(([k,s])=>`<dt>${k}</dt><dd>${esc(v(s))}</dd>`).join('')}
 q(I,'[data-save]').onclick=e=>{e.stopPropagation();const type=q(I,'[data-fmt]').value,u=A.png({type,quality:q(I,'[data-ql]').value/100,scale:+q(I,'[data-sc]').value});
  if(!u.startsWith('data:'+type)){q(I,'.rd-why').textContent='Этот браузер не умеет сохранять такой формат';return}
  dlBlob('foto.'+{'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}[type],dataBlob(u));q(I,'.rd-why').textContent='Файл готов'};
 /* генерация по описанию (блок из rdy.js) */
 if(gen)T.panes.gen.appendChild(gen);
}
window.NOXetalonArt={designer,photo};
})();
