/* H06 · эталонные студии: Писатель, Юридическая, Дизайнер, Фото.
   Тонкие адаптеры к vendor/: pdfmake, docx, mammoth, diff, fflate, typograf, cropperjs, exifr, qrcode-generator.
   Вызывается из rdy.js (docs и design). Данные не выдумываются: нет источника — «Нет данных» или HOLD с причиной. */
(()=>{
'use strict';
const q=(r,s)=>r.querySelector(s),qa=(r,s)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('nox.r.'+k))??d}catch(e){return d}};
const save=(k,v)=>{try{localStorage.setItem('nox.r.'+k,JSON.stringify(v));return true}catch(e){return false}};
const need=(...l)=>window.NOXneed(...l);
const dlBlob=(name,blob)=>{const u=URL.createObjectURL(blob);window.NOXdownload(name,u);setTimeout(()=>URL.revokeObjectURL(u),30000)};
const fileName=s=>String(s||'nox').replace(/[\\/:*?"<>|\u0000-\u001f]+/g,' ').trim().slice(0,60)||'nox';
const cap=c=>{const B=window.NOXbus;return B&&typeof B.can==='function'?B.can(c):{state:'hold',reason:'шина NOXbus не загружена'}};
const el=(tag,cls,html)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(html!=null)n.innerHTML=html;return n};
const words=t=>t.match(/[\p{L}\p{N}]+(?:[-’'][\p{L}\p{N}]+)*/gu)||[];
const plain=html=>{const d=new DOMParser().parseFromString(String(html||'').replace(/<\/(p|h\d|li|blockquote|pre)>|<br\s*\/?>/g,'$&\n'),'text/html');return d.body.textContent.replace(/\n{2,}/g,'\n').trim()};
const confirmDo=(what,where,risk,run)=>window.NOXconfirm({what,where,risk,undo:'отменить нельзя',run});

/* вкладки: первая показывает то, что уже нарисовано студией */
function tabs(root,list,onShow){
 const nav=el('div','et-tabs');nav.setAttribute('role','tablist');
 nav.innerHTML=list.map(([id,n],i)=>`<button type="button" role="tab" data-tab="${id}" aria-selected="${!i}">${n}</button>`).join('');
 const panes={};list.forEach(([id],i)=>{const p=el('section','et-pane');p.dataset.pane=id;p.setAttribute('role','tabpanel');p.hidden=!!i;panes[id]=p;root.appendChild(p)});
 const open=id=>{qa(nav,'[data-tab]').forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===id));Object.entries(panes).forEach(([k,p])=>p.hidden=k!==id);onShow&&onShow(id,panes[id])};
 nav.addEventListener('click',e=>{const b=e.target.closest('[data-tab]');if(!b)return;e.stopPropagation();open(b.dataset.tab)});
 return{nav,panes,open}}

/* ---------- разбор HTML редактора в блоки для DOCX и PDF ---------- */
function blocks(html){
 const out=[],body=new DOMParser().parseFromString(html||'','text/html').body;
 const runs=(node,st,acc)=>{node.childNodes.forEach(n=>{
   if(n.nodeType===3){if(n.textContent)acc.push({...st,t:n.textContent});return}
   if(n.nodeType!==1)return;const g=n.tagName;
   if(g==='BR'){acc.push({br:true});return}
   if(g==='UL'||g==='OL')return;
   runs(n,{...st,...(g==='STRONG'||g==='B'?{b:true}:{}),...(g==='EM'||g==='I'?{i:true}:{}),...(g==='U'?{u:true}:{}),...(g==='S'?{s:true}:{})},acc)});return acc};
 const walk=(node,ctx)=>{[...node.children].forEach(n=>{const g=n.tagName;
   if(/^H[1-6]$/.test(g))out.push({type:'h',level:+g[1],runs:runs(n,{},[])});
   else if(g==='P')out.push({...ctx,type:ctx.type||'p',runs:runs(n,{},[])});
   else if(g==='PRE')out.push({type:'pre',runs:[{t:n.textContent}]});
   else if(g==='HR')out.push({type:'hr',runs:[]});
   else if(g==='UL'||g==='OL')[...n.children].forEach(li=>{const base={type:'li',ordered:g==='OL',depth:(ctx.depth??-1)+1,list:n};
     if(li.querySelector(':scope>p'))walk(li,base);else{out.push({...base,runs:runs(li,{},[])});walk(li,base)}});
   else if(g==='BLOCKQUOTE')walk(n,{type:'quote'});
   else if(g==='TABLE')n.querySelectorAll('tr').forEach(tr=>out.push({type:'p',runs:[{t:[...tr.children].map(c=>c.textContent).join(' | ')}]}));
   else walk(n,ctx)})};
 walk(body,{});return out}

/* ---------- DOCX (пакет docx) ---------- */
async function makeDocx({title,author,chapters,note}){
 await need('docx/docx.umd.js');const D=window.docx;
 const tr=r=>r.br?new D.TextRun({break:1}):new D.TextRun({text:r.t,bold:r.b,italics:r.i,strike:r.s,underline:r.u?{}:undefined});
 const HL=[D.HeadingLevel.HEADING_1,D.HeadingLevel.HEADING_2,D.HeadingLevel.HEADING_3,D.HeadingLevel.HEADING_4,D.HeadingLevel.HEADING_5,D.HeadingLevel.HEADING_6];
 const kids=[],nums=[];let lastList=null,ref='';
 if(note)kids.push(new D.Paragraph({children:[new D.TextRun({text:note,italics:true,size:18})]}));
 chapters.forEach((c,ci)=>{
  kids.push(new D.Paragraph({heading:D.HeadingLevel.TITLE,pageBreakBefore:ci>0,children:[new D.TextRun(c[0])]}));
  blocks(c[1]).forEach(b=>{const o={children:b.runs.map(tr)};
   if(b.type==='h')o.heading=HL[Math.min(5,b.level-1)];
   if(b.type==='quote')o.indent={left:720};
   if(b.type==='hr')o.border={bottom:{style:D.BorderStyle.SINGLE,size:6,color:'888888'}};
   if(b.type==='li'){if(b.ordered){if(b.list!==lastList&&!b.depth){lastList=b.list;ref='n'+nums.length;nums.push({reference:ref,levels:[0,1,2].map(l=>({level:l,format:D.LevelFormat.DECIMAL,text:`%${l+1}.`,alignment:D.AlignmentType.START,style:{paragraph:{indent:{left:720*(l+1),hanging:360}}}}))})}o.numbering={reference:ref,level:Math.min(2,b.depth)}}else o.bullet={level:Math.min(2,b.depth)}}
   kids.push(new D.Paragraph(o))})});
 const doc=new D.Document({creator:author||'NOX',title,numbering:{config:nums},styles:{default:{document:{run:{font:'Times New Roman',size:24}}}},sections:[{children:kids}]});
 return D.Packer.toBlob(doc)}

/* ---------- PDF (pdfmake, шрифт Roboto с кириллицей) ---------- */
async function pdfLib(){await need('pdfmake/pdfmake.min.js');await need('pdfmake/vfs_fonts.js');return window.pdfMake}
async function pdfBlob(dd){const P=await pdfLib();const d=P.createPdf(dd);return await new Promise((ok,no)=>{try{const r=d.getBlob(ok);if(r&&r.then)r.then(ok,no)}catch(e){no(e)}})}
function pdfText({title,author,chapters,note}){
 const tx=rs=>rs.map(r=>r.br?{text:'\n'}:{text:r.t,bold:r.b,italics:r.i,decoration:r.u?'underline':r.s?'lineThrough':undefined});
 const content=[];
 chapters.forEach((c,ci)=>{content.push({text:c[0],style:'t',pageBreak:ci?'before':undefined});
  let list=null,prev=null;
  blocks(c[1]).forEach(b=>{
   if(b.type==='li'){if(!list||prev!==b.list){list={[b.ordered?'ol':'ul']:[],margin:[b.depth*14,0,0,6]};content.push(list);prev=b.list}(list.ul||list.ol).push({text:tx(b.runs)});return}
   list=null;
   if(b.type==='h')content.push({text:tx(b.runs),style:'h'+Math.min(3,b.level)});
   else if(b.type==='hr')content.push({canvas:[{type:'line',x1:0,y1:0,x2:480,y2:0,lineWidth:.5}],margin:[0,6,0,6]});
   else content.push({text:b.runs.length?tx(b.runs):' ',margin:[b.type==='quote'?24:0,0,0,6],italics:b.type==='quote'||undefined})})});
 return{info:{title,author:author||'NOX'},content,pageMargins:[62,56,56,56],defaultStyle:{fontSize:12,lineHeight:1.2},
  styles:{t:{fontSize:18,bold:true,margin:[0,0,0,12]},h1:{fontSize:16,bold:true,margin:[0,10,0,6]},h2:{fontSize:14,bold:true,margin:[0,8,0,4]},h3:{fontSize:12,bold:true,margin:[0,6,0,4]}},
  footer:(p,n)=>({columns:[{text:note||'',fontSize:8,color:'#555'},{text:p+' / '+n,alignment:'right',fontSize:9,width:60}],margin:[62,16,56,0]})}}

/* ---------- EPUB 3 (упаковка fflate) ---------- */
async function makeEpub({title,author,lang,chapters}){
 await need('fflate/fflate.js');const F=window.fflate,S=F.strToU8,X=new XMLSerializer();
 const xhtml=(t,inner)=>`<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="${lang}" lang="${lang}"><head><meta charset="utf-8"/><title>${esc(t)}</title></head><body>${inner}</body></html>`;
 const body=h=>[...new DOMParser().parseFromString(h||'','text/html').body.childNodes].map(n=>X.serializeToString(n).replace(/ xmlns="http:\/\/www\.w3\.org\/1999\/xhtml"/g,'')).join('')||'<p></p>';
 const id='urn:uuid:'+(crypto.randomUUID?crypto.randomUUID():'00000000-0000-4000-8000-'+Date.now().toString(16).padStart(12,'0').slice(-12));
 const files={mimetype:[S('application/epub+zip'),{level:0}],
  'META-INF/container.xml':S('<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')};
 chapters.forEach((c,i)=>files[`OEBPS/c${i+1}.xhtml`]=S(xhtml(c[0],`<h1>${esc(c[0])}</h1>${body(c[1])}`)));
 const li=chapters.map((c,i)=>`<li><a href="c${i+1}.xhtml">${esc(c[0])}</a></li>`).join('');
 files['OEBPS/nav.xhtml']=S(xhtml('Оглавление',`<nav epub:type="toc"><h1>Оглавление</h1><ol>${li}</ol></nav>`));
 files['OEBPS/content.opf']=S(`<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">${id}</dc:identifier><dc:title>${esc(title)}</dc:title><dc:language>${lang}</dc:language>${author?`<dc:creator>${esc(author)}</dc:creator>`:''}<meta property="dcterms:modified">${new Date().toISOString().replace(/\.\d+Z/,'Z')}</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>${chapters.map((c,i)=>`<item id="c${i+1}" href="c${i+1}.xhtml" media-type="application/xhtml+xml"/>`).join('')}</manifest><spine>${chapters.map((c,i)=>`<itemref idref="c${i+1}"/>`).join('')}</spine></package>`);
 return new Blob([F.zipSync(files)],{type:'application/epub+zip'})}

/* ---------- сравнение текстов (jsdiff) ---------- */
function diffHtml(a,b){const o={};if(window.Intl&&Intl.Segmenter)o.intlSegmenter=new Intl.Segmenter('ru',{granularity:'word'});
 return window.Diff.diffWords(a,b,o).map(p=>p.added?`<ins>${esc(p.value)}</ins>`:p.removed?`<del>${esc(p.value)}</del>`:esc(p.value)).join('')}

/* ---------- версии документа: снимки, сравнение, возврат ---------- */
function versions(pane,c){
 const key='ver.'+c.name,all=load(key,{});const id=()=>c.d.cur+':'+c.d.l[c.d.cur][0];
 pane.innerHTML='<div class="et-row"><button type="button" data-v="snap">Сохранить версию</button></div><p class="rd-why" role="status"></p><ol class="et-list"></ol><div class="et-diff" aria-label="Различия" hidden></div>';
 const why=q(pane,'.rd-why'),ol=q(pane,'ol'),df=q(pane,'.et-diff');
 const draw=()=>{const l=all[id()]||[];ol.innerHTML=l.length?l.map((v,i)=>`<li><span>${new Date(v.at).toLocaleString('ru-RU')} · ${words(plain(v.html)).length} слов</span><button type="button" data-v="diff" data-i="${i}">Сравнить</button><button type="button" data-v="back" data-i="${i}">Вернуть</button></li>`).join(''):'<li>Версий этого раздела пока нет</li>';
  const side=pane.closest('.box')?.querySelector('.rf-side');const sec=side&&qa(side,'section').find(s=>q(s,'h3')?.textContent==='Версии');if(sec&&q(sec,'p'))q(sec,'p').textContent=l.length?'Сохранено версий: '+l.length+' (вкладка «Версии»)':'Пока нет сохранённых версий'};
 pane.addEventListener('click',async e=>{const b=e.target.closest('[data-v]');if(!b)return;e.stopPropagation();const l=all[id()]||[],v=l[+b.dataset.i];
  if(b.dataset.v==='snap'){const html=c.ed.getHTML();if(!plain(html)){why.textContent='Раздел пуст — сохранять нечего';return}all[id()]=[{at:Date.now(),html},...l].slice(0,20);why.textContent=save(key,all)?'Версия сохранена в этом браузере (до 20 на раздел)':'В браузере не хватило места';draw()}
  if(b.dataset.v==='diff'&&v){try{await need('diff/diff.min.js')}catch(x){why.textContent='Нет данных: модуль сравнения не загрузился';return}df.hidden=false;const a=plain(v.html),n=plain(c.ed.getHTML());df.innerHTML=a===n?'Различий нет':diffHtml(a,n)}
  if(b.dataset.v==='back'&&v)confirmDo('Вернуть версию раздела «'+c.d.l[c.d.cur][0]+'»','этот браузер','текущий текст раздела заменится',()=>{c.ed.commands.setContent(v.html);c.d.l[c.d.cur][1]=c.ed.getHTML();c.persist();why.textContent='Версия возвращена'})});
 return draw}

/* ---------- общие кнопки: PDF, DOCX, импорт DOCX ---------- */
function exportBar(b,c,extra,pick=()=>c.d.l){
 const bar=q(b,'.m2-bar'),old=q(bar,'[data-a=doc]');old&&old.remove();
 const count=q(bar,'[data-n]');
 const add=(a,t)=>{const x=el('button',null,t);x.type='button';x.dataset.x=a;bar.insertBefore(x,count)};
 add('docx','Скачать DOCX');add('pdf','Скачать PDF');extra&&extra.forEach(([a,t])=>add(a,t));
 const imp=el('label','m2-file','Открыть DOCX<input type="file" data-imp accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document">');bar.insertBefore(imp,count);
 const why=el('p','rd-why et-why');why.setAttribute('role','status');q(b,'.m2-split').before(why);
 const say=t=>why.textContent=t;
 bar.addEventListener('click',async e=>{const x=e.target.closest('[data-x]');if(!x)return;const a=x.dataset.x,m=c.meta(),ch=pick(),data={title:m.title||ch[0][0],author:m.author,lang:m.lang||'ru',chapters:ch,note:c.note()};
  try{say('Собираю файл…');
   if(a==='docx')dlBlob(fileName(data.title)+'.docx',await makeDocx(data));
   else if(a==='pdf')dlBlob(fileName(data.title)+'.pdf',await pdfBlob(pdfText(data)));
   else if(a==='epub')dlBlob(fileName(data.title)+'.epub',await makeEpub(data));
   const left=c.left?c.left():0;say('Файл готов'+(left?'. Внимание: не заполнено полей — '+left:''))}
  catch(x2){say('Файл не собран: '+x2.message)}});
 bar.addEventListener('change',async e=>{if(!e.target.hasAttribute('data-imp'))return;const f=e.target.files[0];e.target.value='';if(!f)return;
  if(f.size>15e6){say('Файл больше 15 МБ — не открываю');return}
  try{say('Читаю файл…');await need('mammoth/mammoth.browser.min.js','dompurify/purify.min.js');
   const r=await window.mammoth.convertToHtml({arrayBuffer:await f.arrayBuffer()},{convertImage:window.mammoth.images.imgElement(()=>Promise.resolve({src:''}))});
   const html=window.DOMPurify.sanitize(r.value,{FORBID_TAGS:['img','style','script']});
   if(!plain(html)){say('В файле нет текста');return}
   c.d.l.push([f.name.replace(/\.docx$/i,'').slice(0,80),html]);c.d.cur=c.d.l.length-1;c.persist();c.draw();say('Открыт новым разделом. Картинки и колонтитулы не переносятся.')}
  catch(x2){say('Файл не прочитан: '+x2.message)}});
 return say}

/* ---------- ИИ: только через NOXbus, иначе HOLD ---------- */
function aiTurn(id,studio,prompt,out,why){
 const c=cap('chat.turn');
 if(c.state!=='ok'){why.textContent='HOLD: '+(c.reason||'сервер не подтвердил функцию');return}
 out.textContent='';why.textContent='Думаю…';
 const r=window.NOXbus.turn({conversationId:id,messages:[{role:'user',content:prompt}],context:{page:'studio',studio_id:studio}},f=>{if(f&&f.type==='text'&&typeof f.delta==='string')out.textContent+=f.delta});
 r.done.then(env=>why.textContent=env&&env.state==='ok'?'Готово':'HOLD/ошибка: '+((env&&env.reason)||'ответа нет'))}

/* список записей с полями; хранится в браузере */
function records(pane,{key,fields,add,empty,head,row,change}){
 const l=load(key,[]);
 pane.insertAdjacentHTML('beforeend',`<form class="et-form">${fields.map(f=>f.options?`<label>${f.label}<select name="${f.name}">${f.options.map(o=>`<option>${o}</option>`).join('')}</select></label>`:`<label>${f.label}<${f.area?'textarea rows="2"':'input type="'+(f.type||'text')+'"'} name="${f.name}">${f.area?'</textarea>':''}</label>`).join('')}<button>${add}</button></form>${head||''}<ol class="et-list et-rec"></ol>`);
 const form=q(pane,'form.et-form'),ol=q(pane,'ol.et-rec');
 const draw=()=>{ol.innerHTML=l.length?l.map((r,i)=>`<li data-i="${i}"><span>${row(r,i)}</span><button type="button" data-r="up" aria-label="Выше">↑</button><button type="button" data-r="down" aria-label="Ниже">↓</button><button type="button" data-r="rm" aria-label="Убрать">✕</button></li>`).join(''):`<li>${empty}</li>`};
 const keep=()=>{save(key,l);draw();change&&change(l)};
 form.addEventListener('submit',e=>{e.preventDefault();e.stopPropagation();const r=Object.fromEntries(new FormData(form));if(!String(r[fields.find(f=>!f.options).name]).trim()){q(form,'input,textarea').focus();return}l.push(r);form.reset();keep()});
 ol.addEventListener('click',e=>{const x=e.target.closest('[data-r]');if(!x)return;e.stopPropagation();const i=+x.closest('li').dataset.i,a=x.dataset.r;
  if(a==='rm')l.splice(i,1);else{const j=i+(a==='up'?-1:1);if(j<0||j>=l.length)return;[l[i],l[j]]=[l[j],l[i]]}keep()});
 need('sortable/Sortable.min.js').then(()=>{if(ol.isConnected)window.Sortable.create(ol,{delay:250,delayOnTouchOnly:true,filter:'button',preventOnFilter:false,onEnd:e=>{if(e.oldIndex===e.newIndex||!l.length)return;const[m]=l.splice(e.oldIndex,1);l.splice(e.newIndex,0,m);keep()}})}).catch(()=>{});
 draw();return{list:l,draw,keep}}

/* ===================== Писатель ===================== */
function writer(c){
 const b=c.b,key='et.'+c.name,meta=load(key,{title:'',author:'',lang:'ru'});
 const main=el('div','et-pane');main.dataset.pane='text';
 const first=q(b,'.m2-bar');while(first.nextSibling)main.appendChild(first.nextSibling);b.appendChild(main);
 const T=tabs(b,[['text','Книга'],['bible','Библия мира'],['edit','Редактура'],['board','Раскадровка'],['ver','Версии']],show);
 first.after(T.nav);T.panes.text.remove();T.panes.text=main;
 T.panes.ver.before(main);
 c.meta=()=>meta;c.note=()=>'';
 exportBar(b,c,[['epub','Скачать EPUB']]);
 /* паспорт книги и порядок глав */
 const pass=el('details','et-meta',`<summary>Паспорт книги, порядок глав, чтение вслух</summary><div class="et-form"><label>Название книги<input data-m="title"></label><label>Автор<input data-m="author"></label><label>Язык<select data-m="lang"><option value="ru">Русский</option><option value="en">English</option><option value="es">Español</option></select></label><button type="button" data-mv="-1">Главу выше</button><button type="button" data-mv="1">Главу ниже</button><button type="button" data-say>Читать вслух</button></div>`);
 q(main,'.m2-split').before(pass);
 qa(pass,'[data-m]').forEach(i=>{i.value=meta[i.dataset.m];i.addEventListener('input',()=>{meta[i.dataset.m]=i.value;save(key,meta)})});
 const why=q(main,'.et-why');
 const synth=window.speechSynthesis;c.clean(()=>synth&&synth.cancel());
 pass.addEventListener('click',e=>{const x=e.target.closest('button');if(!x)return;e.stopPropagation();
  if(x.dataset.mv){const i=c.d.cur,j=i+ +x.dataset.mv;if(j<0||j>=c.d.l.length)return;[c.d.l[i],c.d.l[j]]=[c.d.l[j],c.d.l[i]];c.d.cur=j;c.persist();c.draw()}
  if(x.hasAttribute('data-say')){if(!synth){why.textContent='Нет данных: в этом браузере нет синтеза речи';return}
   if(synth.speaking){synth.cancel();x.textContent='Читать вслух';return}
   const t=c.ed.getText().trim();if(!t){why.textContent='Глава пуста';return}
   const voice=synth.getVoices().find(v=>v.lang.startsWith(meta.lang));if(!voice){why.textContent='Нет данных: в браузере нет голоса для этого языка';return}
   t.match(/[^.!?…\n]+[.!?…]*/g).forEach(s=>{const u=new SpeechSynthesisUtterance(s);u.voice=voice;u.lang=voice.lang;synth.speak(u)});x.textContent='Стоп чтения';why.textContent='Читает голос браузера: '+voice.name}});
 /* библия мира */
 const P=T.panes.bible;
 P.innerHTML='<p class="m2-n">Персонажи сюжета, места, предметы и правила мира. Число упоминаний считается по тексту глав (начало слова, чтобы учитывать падежи).</p>';
 const mentions=n=>{const stem=String(n).trim().toLowerCase().replace(/ё/g,'е');const s=stem.length>4?stem.slice(0,-1):stem;if(!s)return[];const re=new RegExp('(?<![\\p{L}\\p{N}])'+s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'giu');return c.d.l.map((ch,i)=>[i+1,(plain(ch[1]).replace(/ё/g,'е').match(re)||[]).length]).filter(x=>x[1])};
 const bible=records(P,{key:'bible.'+c.name,add:'Добавить в библию',empty:'Записей пока нет',
  fields:[{name:'kind',label:'Вид',options:['Персонаж','Место','Предмет','Правило мира']},{name:'name',label:'Имя или название'},{name:'note',label:'Что важно помнить',area:true}],
  row:r=>{const m=mentions(r.name);return `<b>${esc(r.kind)}: ${esc(r.name)}</b><small>${esc(r.note)}</small><small>${m.length?'Упоминания: '+m.map(([i,n])=>'гл. '+i+' — '+n).join(', '):'В тексте не упоминается'}</small>`}});
 P.insertAdjacentHTML('beforeend','<div class="et-row"><button type="button" data-cont>Проверить непрерывность (NOX)</button></div><p class="rd-why" role="status"></p><p class="et-out"></p>');
 q(P,'[data-cont]').onclick=e=>{e.stopPropagation();const w=q(P,':scope>.rd-why'),o=q(P,'.et-out');const text=c.d.l.map(x=>x[0]+'\n'+plain(x[1])).join('\n\n');if(!words(text).length){w.textContent='Текста пока нет';return}
  aiTurn('writer-cont','Писатель','Найди противоречия между текстом и библией мира. Называй только то, что есть в тексте.\n\nБиблия:\n'+bible.list.map(r=>r.kind+': '+r.name+' — '+r.note).join('\n')+'\n\nТекст:\n'+text,o,w)};
 /* редактура */
 const E=T.panes.edit;
 E.innerHTML='<div class="et-stats"></div><div class="et-row"><button type="button" data-ed="typo">Типографика: показать правки</button><button type="button" data-ed="apply" disabled>Применить правки</button></div><div class="et-row"><input aria-label="Найти" placeholder="Найти в главе" data-find><input aria-label="Заменить на" placeholder="Заменить на" data-repl><button type="button" data-ed="repl">Заменить всё</button></div><p class="rd-why" role="status"></p><div class="et-diff" hidden></div><h4>Длинные предложения (больше 30 слов)</h4><ol class="et-list" data-long></ol><h4>Частые слова главы</h4><p data-freq></p>';
 let fixed=null,fixedFor='';
 const stats=()=>{const t=plain(c.ed.getHTML()),w=words(t),s=t.split(/(?<=[.!?…])\s+|\n+/).filter(x=>words(x).length);
  q(E,'.et-stats').innerHTML=[['Слов',w.length],['Знаков',t.replace(/\n/g,'').length],['Предложений',s.length],['Слов в предложении',s.length?(w.length/s.length).toFixed(1):'Нет данных'],['Чтение, мин (200 слов/мин)',w.length?Math.max(1,Math.round(w.length/200)):'Нет данных']].map(([n,v])=>`<div><small>${n}</small><b>${v}</b></div>`).join('');
  const long=s.filter(x=>words(x).length>30);q(E,'[data-long]').innerHTML=long.length?long.slice(0,20).map(x=>`<li>${esc(x)}</li>`).join(''):'<li>Таких нет</li>';
  const f={};w.map(x=>x.toLowerCase()).filter(x=>x.length>3).forEach(x=>f[x]=(f[x]||0)+1);const top=Object.entries(f).filter(x=>x[1]>2).sort((a,z)=>z[1]-a[1]).slice(0,12);
  q(E,'[data-freq]').textContent=top.length?top.map(([a,n])=>a+' ×'+n).join(', '):'Повторов от трёх раз нет'};
 E.addEventListener('click',async e=>{const x=e.target.closest('[data-ed]');if(!x)return;e.stopPropagation();const w=q(E,'.rd-why'),df=q(E,'.et-diff'),ap=q(E,'[data-ed=apply]');
  if(x.dataset.ed==='typo'){try{await need('typograf/typograf.min.js','diff/diff.min.js')}catch(z){w.textContent='Нет данных: модуль не загрузился';return}
   const html=c.ed.getHTML();fixed=new window.Typograf({locale:meta.lang==='en'?['en-US']:['ru','en-US'],htmlEntity:{type:'default'}}).execute(html);fixedFor=html;
   const a=plain(html),n=plain(fixed);if(a===n){w.textContent=a?'Правок нет':'Глава пуста';df.hidden=true;ap.disabled=true;return}
   df.hidden=false;df.innerHTML=diffHtml(a,n);ap.disabled=false;w.textContent='Проверьте правки и примените'}
  if(x.dataset.ed==='apply'&&fixed!==null){if(c.ed.getHTML()!==fixedFor){w.textContent='Текст изменился — покажите правки заново';ap.disabled=true;return}c.ed.chain().setContent(fixed,{emitUpdate:true}).run();c.d.l[c.d.cur][1]=c.ed.getHTML();c.persist();ap.disabled=true;df.hidden=true;w.textContent='Применено. Вернуть: кнопка ↶ во вкладке «Книга»';stats()}
  if(x.dataset.ed==='repl'){const f=q(E,'[data-find]').value,r=q(E,'[data-repl]').value;if(!f){w.textContent='Введите, что искать';return}
   const st=c.ed.state,hits=[];st.doc.descendants((n,p)=>{if(!n.isText)return;let i=0;while((i=n.text.indexOf(f,i))>=0){hits.push([p+i,p+i+f.length]);i+=f.length}});
   if(!hits.length){w.textContent='Не найдено';return}let tr=st.tr;hits.reverse().forEach(([a,z])=>tr=tr.insertText(r,a,z));c.ed.view.dispatch(tr);c.d.l[c.d.cur][1]=c.ed.getHTML();c.persist();w.textContent='Заменено: '+hits.length;stats()}});
 /* раскадровка */
 const S=T.panes.board;
 S.innerHTML='<div class="et-row"><button type="button" data-sb="from">Кадры из абзацев главы</button><button type="button" data-sb="pdf">Раскадровка в PDF</button><button type="button" data-sb="clr">Очистить</button></div><p class="rd-why" role="status"></p>';
 const board=records(S,{key:'board.'+c.name,add:'Добавить кадр',empty:'Кадров пока нет',
  fields:[{name:'shot',label:'Что в кадре',area:true},{name:'plan',label:'План',options:['Общий','Средний','Крупный','Деталь']},{name:'sound',label:'Реплика или звук'}],
  row:(r,i)=>`<b>Кадр ${i+1} · ${esc(r.plan)}</b><small>${esc(r.shot)}</small>${r.sound?`<small>Звук: ${esc(r.sound)}</small>`:''}`});
 q(S,':scope>.et-row').addEventListener('click',async e=>{const x=e.target.closest('[data-sb]');if(!x)return;e.stopPropagation();const w=q(S,':scope>.rd-why');
  if(x.dataset.sb==='from'){const p=plain(c.ed.getHTML()).split('\n').filter(t=>t.trim()).slice(0,40);if(!p.length){w.textContent='Глава пуста';return}p.forEach(t=>board.list.push({shot:t,plan:'Общий',sound:''}));board.keep();w.textContent='Добавлено кадров: '+p.length+' (текст взят из главы)'}
  if(x.dataset.sb==='pdf'){if(!board.list.length){w.textContent='Кадров нет';return}try{dlBlob('raskadrovka.pdf',await pdfBlob({content:[{text:'Раскадровка',fontSize:16,bold:true,margin:[0,0,0,10]},{table:{headerRows:1,widths:[30,60,'*',120],body:[['№','План','Что в кадре','Звук'],...board.list.map((r,i)=>[String(i+1),r.plan,r.shot,r.sound||''])]}}],defaultStyle:{fontSize:10}}));w.textContent='Файл готов'}catch(z){w.textContent='Файл не собран: '+z.message}}
  if(x.dataset.sb==='clr'&&board.list.length)confirmDo('Очистить раскадровку','этот браузер','кадры пропадут',()=>{board.list.length=0;board.keep()})});
 const drawVer=versions(T.panes.ver,c);
 function show(id){if(id==='bible')bible.draw();if(id==='edit'){fixed=null;q(E,'.et-diff').hidden=true;q(E,'[data-ed=apply]').disabled=true;stats()}if(id==='ver')drawVer()}
 drawVer()}

/* ===================== Юридическая ===================== */
function legal(c){
 const b=c.b;
 const norms=q(b,':scope>.rd-law');
 const main=el('div','et-pane');main.dataset.pane='text';
 const first=q(b,'.m2-bar');let n=first.nextSibling;while(n&&n!==norms){const nx=n.nextSibling;main.appendChild(n);n=nx}b.appendChild(main);
 const T=tabs(b,[['text','Документ'],['fields','Поля'],['facts','Факты и доказательства'],['ver','Версии'],['law','Нормы и проверка']],show);
 first.after(T.nav);T.panes.text.remove();T.panes.text=main;T.panes.fields.before(main);
 if(norms)T.panes.law.appendChild(norms);
 const FIELD=/\[([^\[\]\n]{1,60})\]/g,SERVICE=/^(проверить по источнику|verificar en la fuente)$/i;
 const names=()=>[...new Set([...c.ed.getText().matchAll(FIELD)].map(m=>m[1]).filter(x=>!SERVICE.test(x)))];
 c.meta=()=>({title:c.d.l[c.d.cur][0]});c.note=()=>'Не заменяет юриста. Нормы права не проверены.';
 c.left=()=>names().length;
 /* экспортируется только открытый документ */
 exportBar(b,c,null,()=>[c.d.l[c.d.cur]]);
 const F=T.panes.fields;
 F.innerHTML='<p class="m2-n">Поля — это квадратные скобки в тексте документа, например [Истец]. Впишите значения и подставьте. Пустые поля остаются как есть.</p><form class="et-form" data-fill></form><p class="rd-why" role="status"></p>';
 const vals=load('lawf.'+c.name,{});
 const fields=()=>{const l=names();q(F,'[data-fill]').innerHTML=l.length?l.map((x,i)=>`<label>${esc(x)}<input name="f${i}" data-k="${esc(x)}" value="${esc(vals[x]||'')}"></label>`).join('')+'<button>Подставить в документ</button>':'<p>Незаполненных полей нет</p>'};
 q(F,'[data-fill]').addEventListener('input',e=>{const k=e.target.dataset.k;if(k){vals[k]=e.target.value;save('lawf.'+c.name,vals)}});
 q(F,'[data-fill]').addEventListener('submit',e=>{e.preventDefault();e.stopPropagation();
  const map=new Map(qa(F,'[data-k]').filter(i=>i.value.trim()).map(i=>['['+i.dataset.k+']',i.value.trim()]));if(!map.size){q(F,'.rd-why').textContent='Значения не введены';return}
  const hits=[];c.ed.state.doc.descendants((nd,p)=>{if(!nd.isText)return;for(const m of nd.text.matchAll(FIELD))if(map.has(m[0]))hits.push([p+m.index,p+m.index+m[0].length,map.get(m[0])])});
  let tr=c.ed.state.tr;hits.reverse().forEach(([a,z,v])=>tr=tr.insertText(v,a,z));c.ed.view.dispatch(tr);c.d.l[c.d.cur][1]=c.ed.getHTML();c.persist();fields();q(F,'.rd-why').textContent='Подставлено: '+hits.length+'. Отменить: ↶ во вкладке «Документ»'});
 const A=T.panes.facts;
 A.innerHTML='<p class="m2-n">Хронология и доказательства по вашим словам. NOX ничего сюда не добавляет сам.</p>';
 const ru=d=>d?d.split('-').reverse().join('.'):'дата не указана';
 const facts=records(A,{key:'lawfacts.'+c.name,add:'Добавить факт',empty:'Фактов пока нет',
  fields:[{name:'what',label:'Что произошло',area:true},{name:'date',label:'Дата',type:'date'},{name:'proof',label:'Чем подтверждается'}],
  row:r=>`<b>${ru(r.date)}</b><small>${esc(r.what)}</small><small>${r.proof?'Доказательство: '+esc(r.proof):'Доказательство не указано'}</small>`});
 A.insertAdjacentHTML('beforeend','<div class="et-row"><button type="button" data-fx="sort">По датам</button><button type="button" data-fx="ins">Вставить хронологию в документ</button><button type="button" data-fx="att">Вставить список приложений</button></div><p class="rd-why" role="status"></p>');
 q(A,':scope>.et-row').addEventListener('click',e=>{const x=e.target.closest('[data-fx]');if(!x)return;e.stopPropagation();const w=q(A,':scope>.rd-why');if(!facts.list.length){w.textContent='Фактов пока нет';return}
  if(x.dataset.fx==='sort'){facts.list.sort((a,z)=>(a.date||'9999').localeCompare(z.date||'9999'));facts.keep();return}
  let html;
  if(x.dataset.fx==='ins')html='<h3>Хронология</h3><ol>'+facts.list.map(r=>`<li><p>${r.date?esc(ru(r.date))+' — ':''}${esc(r.what)}${r.proof?' (подтверждается: '+esc(r.proof)+')':''}</p></li>`).join('')+'</ol>';
  else{const p=[...new Set(facts.list.map(r=>r.proof.trim()).filter(Boolean))];if(!p.length){w.textContent='Доказательства не указаны';return}html='<h3>Приложения</h3><ol>'+p.map(s=>`<li><p>${esc(s)}</p></li>`).join('')+'</ol>'}
  c.ed.commands.insertContentAt(c.ed.state.doc.content.size,html);c.d.l[c.d.cur][1]=c.ed.getHTML();c.persist();w.textContent='Добавлено в конец документа'});
 const drawVer=versions(T.panes.ver,c);
 function show(id){if(id==='fields')fields();if(id==='ver')drawVer()}
 drawVer()}

window.NOXetalon={
 docs(c){if(c.name==='Писатель')writer(c);else if(c.name==='Юридическая')legal(c)},
 design(c){if(c.name==='Дизайнер')window.NOXetalonArt.designer(c);else if(c.name==='Фото')window.NOXetalonArt.photo(c)},
 lib:{q,qa,esc,el,load,save,need,dlBlob,cap,tabs,pdfBlob,confirmDo,fileName}};
})();
