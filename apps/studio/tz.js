/* Композиции по ТЗ (data/refmap.json) поверх движков: боковые панели, свои раскладки STD-40/41/42/47/99/ATL-19.
   Только данные этого браузера; пусто = «Нет данных». Движки берутся из vendor/. */
const V='../../vendor/';
const get=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch{return d}},set=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{alert('Не хватает места в браузере: не сохранено')}dispatchEvent(new CustomEvent('nx:state',{detail:k}))};
const h=(t,a={},...c)=>{const e=document.createElement(t);for(const k in a||{})k.startsWith('on')?e[k]=a[k]:e.setAttribute(k,a[k]);e.append(...c.filter(x=>x!=null&&x!==false));return e};
const btn=(t,fn,a={})=>h('button',{type:'button',onclick:fn,...a},t);
const inp=(ph,a={})=>h('input',{placeholder:ph,'aria-label':ph,...a});
const area=(ph,a={})=>h('textarea',{placeholder:ph,'aria-label':ph,...a});
const empty=t=>h('p',{class:'muted'},t||'Нет данных');
const pick=(label,accept,fn)=>h('label',{class:'nx-file'},label,h('input',{type:'file',accept,onchange:e=>{const f=e.target.files[0];e.target.value='';f&&fn(f)}}));
const save=(name,blob)=>{const a=h('a',{download:name,href:URL.createObjectURL(blob)});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),6e4)};
const xml=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);
const loaded={},js=u=>loaded[u]||=new Promise((ok,no)=>{const s=h('script',{src:u});s.onload=ok;s.onerror=()=>no(new Error(u));document.head.append(s)});
const ring=(p,label,size=92)=>{const L=2*Math.PI*34,f=h('figure',{class:'tz-ring'});f.innerHTML=`<svg viewBox="0 0 80 80" width="${size}" height="${size}" role="img" aria-label="${xml(label)}: ${p==null?'нет данных':Math.round(p*100)+'%'}"><circle cx="40" cy="40" r="34" fill="none" stroke="#3a281c" stroke-width="7"/><circle cx="40" cy="40" r="34" fill="none" stroke="#e8a254" stroke-width="7" stroke-dasharray="${((p||0)*L).toFixed(1)} ${L.toFixed(1)}" transform="rotate(-90 40 40)"/><text x="40" y="45" text-anchor="middle" fill="#f3e9dc" font-size="15">${p==null?'—':Math.round(p*100)+'%'}</text></svg>`;f.append(h('figcaption',{},label));return f};
/* перерисовка по событию сохранения, пока узел на странице */
const watch=(box,fn)=>{let t;const on=()=>{if(!box.isConnected)return removeEventListener('nx:state',on);clearTimeout(t);t=setTimeout(fn,200)};addEventListener('nx:state',on);fn()};
const every=(box,ms,fn)=>{const id=setInterval(()=>{if(!box.isConnected)return clearInterval(id);fn()},ms)};
const side=(box,where,title,...c)=>{box.classList.add('tz','tz-has-'+where);const a=h('aside',{class:'tz-side tz-'+where,'aria-label':title},h('h3',{},title),...c);box.append(a);return a};
/* список записей в localStorage с удалением */
function list(key,draw){const ul=h('div',{class:'tz-list'});const paint=()=>{const d=get(key,[]);ul.replaceChildren(...(d.length?d.map((x,i)=>h('div',{class:'tz-item'},draw(x,i,d,paint),btn('×',()=>{d.splice(i,1);set(key,d);paint()},{'aria-label':'Удалить',class:'tz-x'}))):[empty()]))};paint();return{ul,add:x=>{set(key,[...get(key,[]),x]);paint()},paint}}
const adder=(fields,label,on)=>{const f=h('form',{class:'tz-add'},...fields,h('button',{},label));f.onsubmit=e=>{e.preventDefault();if(on(fields.map(x=>x.value.trim()))!==false)fields.forEach(x=>x.tagName!=='SELECT'&&(x.value=''))};return f};
const docParts=ed=>{const out=[];ed.state.doc.forEach(n=>{if(n.type.name==='heading')out.push({t:n.textContent,text:''});else if(out.length)out[out.length-1].text+=n.textBetween(0,n.content.size,' ')+' '});return out};
const onDoc=(box,fn)=>{box.ed.on('update',fn);fn()};
const printDoc=(title,html)=>{const f=h('iframe',{hidden:''});document.body.append(f);f.contentDocument.write('<meta charset="utf-8"><title>'+xml(title)+'</title><body style="font:16px/1.6 Georgia,serif;max-width:720px;margin:24px auto">'+html);f.contentDocument.close();f.contentWindow.focus();f.contentWindow.print();setTimeout(()=>f.remove(),6e4)};

/* ---------- STD-39: выпуск рукописи в PDF / EPUB ---------- */
export async function epub(title,html){await js(V+'jszip/jszip.min.js');const body=new DOMParser().parseFromString(html,'text/html').body,ser=new XMLSerializer();
 const ch=[];for(const n of body.childNodes){if(/^H[12]$/.test(n.nodeName)||!ch.length)ch.push({t:/^H[12]$/.test(n.nodeName)?n.textContent:title,x:''});ch[ch.length-1].x+=ser.serializeToString(n).replace(/ xmlns="http:\/\/www\.w3\.org\/1999\/xhtml"/g,'')}
 if(!ch.length)throw new Error('пустая рукопись');
 const z=new JSZip(),page=(t,b)=>`<?xml version="1.0" encoding="utf-8"?><!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ru"><head><title>${xml(t)}</title></head><body>${b}</body></html>`;
 z.file('mimetype','application/epub+zip',{compression:'STORE'});z.file('META-INF/container.xml','<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>');
 ch.forEach((c,i)=>z.file(`OEBPS/c${i}.xhtml`,page(c.t,c.x)));z.file('OEBPS/nav.xhtml',page(title,`<nav epub:type="toc"><ol>${ch.map((c,i)=>`<li><a href="c${i}.xhtml">${xml(c.t||'Глава '+(i+1))}</a></li>`).join('')}</ol></nav>`));
 z.file('OEBPS/content.opf',`<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">urn:nox:${uid()}</dc:identifier><dc:title>${xml(title)}</dc:title><dc:language>ru</dc:language><meta property="dcterms:modified">${new Date().toISOString().slice(0,19)}Z</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>${ch.map((c,i)=>`<item id="c${i}" href="c${i}.xhtml" media-type="application/xhtml+xml"/>`).join('')}</manifest><spine>${ch.map((c,i)=>`<itemref idref="c${i}"/>`).join('')}</spine></package>`);
 return z.generateAsync({type:'blob',mimeType:'application/epub+zip'})}
const plain=t=>t.split(/\n{2,}/).map(p=>'<p>'+xml(p)+'</p>').join('');
function publishing(box,s,k){const src=h('select',{'aria-label':'Рукопись'}),title=inp('Название книги'),msg=h('p',{class:'muted',role:'status'}),stat=h('div');let opened=null;
 const docs=()=>Object.keys(localStorage).filter(x=>/^nx\.std\.(STD|ATL)-\d+$/.test(x)&&typeof get(x)==='string'&&get(x).replace(/<[^>]+>/g,'').trim().length>0);
 const fill=()=>src.replaceChildren(...(opened?[h('option',{value:'file'},'Файл: '+opened.name)]:[]),...docs().map(x=>h('option',{value:x},'Документ студии '+x.slice(7))),...(!opened&&!docs().length?[h('option',{value:''},'Нет данных')]:[]));fill();
 const text=()=>src.value==='file'?opened.html:src.value?get(src.value):'';
 const run=fn=>async()=>{const x=text();if(!x){msg.textContent='Нет рукописи: напишите её в литературной студии или откройте файл';return}const t=title.value.trim()||'Рукопись';try{await fn(t,x);msg.textContent='Готово'}catch(e){msg.textContent='Не получилось: '+e.message}};
 side(box,'right','Выпуск',stat,src,pick('Открыть рукопись','.txt,.md,.html',async f=>{const t=await f.text();opened={name:f.name,html:/\.html?$/i.test(f.name)?new DOMParser().parseFromString(t,'text/html').body.innerHTML.replace(/<script[\s\S]*?<\/script>/gi,''):plain(t)};fill()}),title,btn('Скачать EPUB',run(async(t,x)=>save(t+'.epub',await epub(t,x)))),btn('PDF (печать)',run(async(t,x)=>printDoc(t,x))),msg);
 const cols=s.p.split(',');watch(box,()=>{const d=get(k,[]);stat.replaceChildren(...cols.map((c,i)=>h('div',{class:'tz-stat'},h('span',{},c),h('b',{},String(d[i]?.length||0)))))})}

/* ---------- STD-66: шаблоны слева, статус подписи справа ---------- */
const TPL={'Договор услуг':'Стороны;Предмет;Обязанности;Сроки;Порядок споров;Подписи','Аренда':'Стороны;Помещение;Срок аренды;Платежи;Возврат;Подписи','Неразглашение':'Стороны;Что считается тайной;Обязанности;Срок;Ответственность;Подписи','Заявление':'Кому;От кого;Обстоятельства;Прошу;Приложения;Подпись'};
const sha=async t=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(t)))].map(b=>b.toString(16).padStart(2,'0')).join('');
function legal(box,s,k){const ed=()=>box.ed;
 side(box,'left','Шаблоны',...Object.entries(TPL).map(([n,p])=>btn(n,()=>{if(ed().getText().replace(new RegExp(p.replace(/;/g,'|'),'g'),'').trim()&&!confirm('Заменить текст шаблоном «'+n+'»?'))return;ed().commands.setContent(p.split(';').map(t=>`<h2>${t}</h2><p></p>`).join(''),true)})),h('p',{class:'muted'},'Только структура разделов: формулировки пишете вы.'));
 const key=k+'.sign',status=h('p',{class:'tz-badge',role:'status'}),fillBox=h('div'),who=inp('Кто подписывает');
 const L=list(key,(x)=>h('div',{},h('b',{},x.name),x.img?h('img',{src:x.img,alt:'Подпись: '+x.name}):'',h('small',{},new Date(x.ts).toLocaleString('ru'))));
 const pad=h('canvas',{width:'260',height:'90',class:'tz-pad','aria-label':'Поле подписи'}),g=pad.getContext('2d');let drawn=false,down=false;g.strokeStyle='#f3e9dc';g.lineWidth=2;
 const at=e=>{const r=pad.getBoundingClientRect();return[(e.clientX-r.left)*pad.width/r.width,(e.clientY-r.top)*pad.height/r.height]};
 pad.onpointerdown=e=>{down=true;pad.setPointerCapture(e.pointerId);g.beginPath();g.moveTo(...at(e))};pad.onpointermove=e=>{if(down){g.lineTo(...at(e));g.stroke();drawn=true}};pad.onpointerup=()=>down=false;
 const sign=async()=>{if(!who.value.trim()||!drawn){status.textContent='Впишите имя и распишитесь в поле';return}L.add({name:who.value.trim(),ts:Date.now(),img:pad.toDataURL(),sha:await sha(ed().getText())});who.value='';g.clearRect(0,0,260,90);drawn=false;check()};
 const check=async()=>{const d=get(key,[]),now=await sha(ed().getText()),stale=d.filter(x=>x.sha!==now).length;status.textContent=!d.length?'Не подписан':stale?'Текст изменён после подписи ('+stale+')':'Подписан: '+d.length+', текст не менялся';status.dataset.s=!d.length?'no':stale?'bad':'ok'};
 const a=side(box,'right','Статус подписи',status,fillBox,L.ul,who,pad,h('div',{class:'tz-row'},btn('Подписать',sign),btn('Стереть',()=>{g.clearRect(0,0,260,90);drawn=false})),h('p',{class:'muted'},'Рисованная подпись в этом браузере. Юридически значимая электронная подпись (OpenSign) — нужен сервер.'));
 a.addEventListener('click',()=>setTimeout(check,300));onDoc(box,()=>{const p=docParts(ed()),n=p.filter(x=>x.text.trim()).length;fillBox.replaceChildren(ring(p.length?n/p.length:null,'разделов заполнено'));check()})}

/* ---------- правые панели литературных студий ---------- */
function comedy(box,s,k){const L=list(k+'.cast',(x)=>h('div',{},btn(x.n,()=>box.ed.chain().focus().insertContent({type:'paragraph',content:[{type:'text',text:x.n+': '}]}).run(),{title:'Вставить реплику'}),h('small',{'data-c':x.n})));
 side(box,'right','Персонажи и реплики',L.ul,adder([inp('Имя персонажа')],'Добавить',([n])=>{if(!n)return false;L.add({n});count()}));
 const count=()=>{const ps=[];box.ed.state.doc.descendants(n=>{if(n.type.name==='paragraph')ps.push(n.textContent)});box.querySelectorAll('[data-c]').forEach(e=>e.textContent=ps.filter(p=>p.startsWith(e.dataset.c+':')).length+' репл.')};onDoc(box,count)}
function variants(box,s,k){const L=list(k+'.var',(x)=>btn(x.t,()=>box.ed.chain().focus().insertContent({type:'text',text:x.t}).run(),{title:'Вставить в текст',class:'tz-wrap'}));
 side(box,'right','Варианты фраз',btn('Режим сцены',e=>e.target.setAttribute('aria-pressed',box.classList.toggle('tz-scene')),{'aria-pressed':'false'}),L.ul,adder([area('Новый вариант фразы')],'Добавить',([t])=>{if(!t)return false;L.add({t})}),btn('Из выделенного',()=>{const{from,to}=box.ed.state.selection,t=box.ed.state.doc.textBetween(from,to,' ').trim();if(t)L.add({t})}))}
const sources=(box,key,title,check,after)=>{const L=list(key,(x,i,d)=>h('div',{},h('b',{},x.t),/^https?:\/\//.test(x.u)?h('a',{href:x.u,target:'_blank',rel:'noopener noreferrer'},x.u):h('small',{},x.u||''),check?h('label',{},h('input',{type:'checkbox',...(x.ok?{checked:''}:{}),onchange:e=>{d[i].ok=e.target.checked;set(key,d);after&&after()}}),' проверен'):''));
 return{L,nodes:[L.ul,adder([inp('Название источника'),inp('Ссылка или где найти')],'Добавить',([t,u])=>{if(!t)return false;L.add({t,u});after&&after()})]}};
function parody(box,s,k){const o=area('Оригинал: вставьте текст, который пародируете');o.value=get(k+'.orig','');o.oninput=()=>set(k+'.orig',o.value);side(box,'left','Оригинал',o);side(box,'right','Источники',...sources(box,k+'.src').nodes)}
function grant(box){const pv=h('div',{class:'tz-preview'});side(box,'right','Предпросмотр результата',pv,btn('PDF (печать)',()=>printDoc('Заявка',box.ed.getHTML())));onDoc(box,()=>pv.innerHTML=box.ed.getHTML())}
function purchase(box,s,k){const key=k+'.pos',L=list(key,(x)=>h('div',{},h('b',{},x.n),h('small',{},x.q+' '+x.u)));
 const table=()=>{const d=get(key,[]);return d.length?'<h2>Позиции</h2><table border="1" cellpadding="6" style="border-collapse:collapse"><tr><th>Наименование</th><th>Кол-во</th><th>Ед.</th></tr>'+d.map(x=>`<tr><td>${xml(x.n)}</td><td>${xml(x.q)}</td><td>${xml(x.u)}</td></tr>`).join('')+'</table>':''};
 side(box,'right','Позиции',L.ul,adder([inp('Наименование'),inp('Количество',{inputmode:'decimal'}),inp('Единица')],'Добавить',([n,q,u])=>{if(!n)return false;L.add({n,q,u})}),btn('Предпросмотр и PDF',()=>printDoc('Закупочная заявка',box.ed.getHTML()+table())))}
function insights(box,s,k){const L=list(k+'.ins',(x)=>h('div',{class:'tz-card'},h('small',{},x.w||'общее'),h('p',{},x.t)));side(box,'right','Инсайты',L.ul,adder([inp('Этап пути'),area('Что заметили')],'Добавить',([w,t])=>{if(!t)return false;L.add({w,t})}))}
function literature(box,s,k){const key=k+'.src',txt=area('Текст источника: вставьте и выделите нужное'),sel=h('select',{'aria-label':'Источник'});let cur=0;
 const all=()=>get(key,[]),fill=()=>{const d=all();sel.replaceChildren(...(d.length?d.map((x,i)=>h('option',{value:i},x.t)):[h('option',{},'Нет данных')]));sel.value=cur;txt.value=d[cur]?.x||'';txt.disabled=!d.length};
 sel.onchange=()=>{cur=+sel.value;fill()};txt.oninput=()=>{const d=all();if(d[cur]){d[cur].x=txt.value;set(key,d)}};
 const Q=list(k+'.quotes',(x)=>h('div',{},btn('«'+x.q+'»',()=>box.ed.chain().focus().insertContent({type:'blockquote',content:[{type:'paragraph',content:[{type:'text',text:x.q+' — '+x.s}]}]}).run(),{class:'tz-wrap',title:'Вставить в заметки'}),h('small',{},x.s)));
 side(box,'left','Тексты-источники',sel,adder([inp('Название источника')],'Новый',([t])=>{if(!t)return false;set(key,[...all(),{t,x:''}]);cur=all().length-1;fill()}),txt,btn('Выделенное в цитаты',()=>{const q=txt.value.slice(txt.selectionStart,txt.selectionEnd).trim();if(q)Q.add({q,s:all()[cur].t})}));
 side(box,'right','Цитаты',Q.ul);fill()}
function summary(box,s,k){const r=h('div'),key=k+'.src',S=sources(box,key,'',true,()=>draw());const draw=()=>{const d=get(key,[]);r.replaceChildren(ring(d.length?d.filter(x=>x.ok).length/d.length:null,'источников проверено'))};side(box,'right','Достоверность и статьи',r,...S.nodes);S.L.ul.addEventListener('click',()=>setTimeout(draw));draw()}
/* колонка-документ / слайды: нижняя навигация по блокам с кольцом и тиками */
function course(box,s,k){const nav=h('nav',{class:'tz-bottom','aria-label':'Блоки'});box.classList.add('tz','tz-has-bottom');box.append(nav);
 const draw=p=>{const n=p.filter(x=>x.ok).length;nav.replaceChildren(ring(p.length?n/p.length:null,n+' из '+p.length,64),...p.map((x,i)=>btn((x.ok?'✓ ':'')+(x.t||i+1),x.go)))};
 if(box.ed)onDoc(box,()=>{const pos=[];box.ed.state.doc.forEach((n,at)=>n.type.name==='heading'&&pos.push(at));draw(docParts(box.ed).map((x,i)=>({t:x.t,ok:!!x.text.trim(),go:()=>box.ed.view.nodeDOM(pos[i])?.scrollIntoView({block:'start',behavior:'smooth'})})))});
 else watch(box,()=>draw(get(k,s.p.split(';').map(t=>({t,b:''}))).map((x,i)=>({t:x.t,ok:!!x.b.trim(),go:()=>box.querySelectorAll('.nx-chips button')[i]?.click()}))))}

/* ---------- графы ---------- */
const edges=G=>{const name=id=>G.getNodeById(id);return Object.values(G.links||{}).filter(Boolean).map(l=>({a:l.origin_id,b:l.target_id,t:name(l.target_id)?.inputs?.[l.target_slot]?.name||'связь'}))};
const sig=G=>JSON.stringify([G._nodes.map(n=>[n.id,n.title]),edges(G)]);
const onGraph=(box,fn)=>{let last='';const run=()=>{if(!box.graph)return;const x=sig(box.graph);if(x!==last){last=x;fn(box.graph)}};run();every(box,800,run)};
export function shortest(es,from,to){const prev=new Map([[from,null]]),q=[from];while(q.length){const v=q.shift();if(v===to)break;for(const e of es)if(e.a===v&&!prev.has(e.b)){prev.set(e.b,v);q.push(e.b)}}if(!prev.has(to))return null;const p=[];for(let v=to;v!=null;v=prev.get(v))p.unshift(v);return p}
export function pagerank(ids,es){let r=new Map(ids.map(i=>[i,1/ids.length]));for(let it=0;it<40;it++){const nx=new Map(ids.map(i=>[i,.15/ids.length]));let lost=0;for(const i of ids){const out=es.filter(e=>e.a===i);if(!out.length)lost+=r.get(i);else out.forEach(e=>nx.set(e.b,nx.get(e.b)+.85*r.get(i)/out.length))}ids.forEach(i=>nx.set(i,nx.get(i)+.85*lost/ids.length));r=nx}return r}
const table=(head,rows)=>rows.length?h('table',{class:'tz-table'},h('tr',{},...head.map(x=>h('th',{},x))),...rows.map(r=>h('tr',{},...r.map(x=>h('td',{},String(x)))))):empty();
function lab(box){const A=h('select',{'aria-label':'Откуда'}),B=h('select',{'aria-label':'Куда'}),out=h('p',{role:'status'}),met=h('div'),sum=h('p',{class:'muted'});let G;
 const mark=ids=>{G._nodes.forEach(n=>{if(ids.includes(n.id)){n.color='#8a4f22';n.bgcolor='#5a3517'}else{delete n.color;delete n.bgcolor}});G.setDirtyCanvas(true,true)};
 const find=()=>{if(!G)return;const p=shortest(edges(G),+A.value,+B.value);if(!p){out.textContent='Пути по стрелкам нет';mark([]);return}out.textContent=p.map(i=>G.getNodeById(i).title).join(' → ')+' (шагов: '+(p.length-1)+')';mark(p)};
 side(box,'left','Алгоритм и метрики',h('label',{},'Откуда ',A),h('label',{},'Куда ',B),h('div',{class:'tz-row'},btn('Кратчайший путь',find),btn('Сбросить',()=>{out.textContent='';mark([])})),out,sum,met);
 onGraph(box,g=>{G=g;const ids=g._nodes.map(n=>n.id),es=edges(g),pr=pagerank(ids,es);for(const S of[A,B]){const was=S.value;S.replaceChildren(...g._nodes.map(n=>h('option',{value:n.id},n.title)));if(ids.includes(+was))S.value=was}if(ids.length>1&&A.value===B.value)B.selectedIndex=(A.selectedIndex+1)%ids.length;
  const seen=new Set();let parts=0;for(const i of ids){if(seen.has(i))continue;parts++;const q=[i];seen.add(i);while(q.length){const v=q.pop();for(const e of es){const w=e.a===v?e.b:e.b===v?e.a:null;if(w!=null&&!seen.has(w)){seen.add(w);q.push(w)}}}}
  sum.textContent='Узлов: '+ids.length+' · связей: '+es.length+' · отдельных частей: '+parts;met.replaceChildren(table(['Узел','вх.','исх.','PageRank'],g._nodes.map(n=>[n.title,es.filter(e=>e.b===n.id).length,es.filter(e=>e.a===n.id).length,pr.get(n.id).toFixed(3)]).sort((x,y)=>y[3]-x[3])))})}
async function system(box,s){await js(V+'echarts/echarts.min.js');const c=h('div',{class:'tz-radar'}),tb=h('div'),kinds=s.p.split(',');side(box,'left','Радар состояний',c);side(box,'right','Компоненты',tb);const ch=echarts.init(c);new ResizeObserver(()=>ch.resize()).observe(c);
 onGraph(box,g=>{const es=edges(g),vals=kinds.map(t=>es.filter(e=>e.t===t).length),free=g._nodes.filter(n=>!es.some(e=>e.a===n.id||e.b===n.id)).length,all=[...kinds,'без связей'],v=[...vals,free],max=Math.max(1,...v);
  ch.setOption({radar:{radius:'62%',indicator:all.map(n=>({name:n,max})),axisName:{color:'#c9b098'},splitArea:{show:false},splitLine:{lineStyle:{color:'#3a281c'}},axisLine:{lineStyle:{color:'#3a281c'}}},series:[{type:'radar',data:[{value:v}],lineStyle:{color:'#e8a254'},itemStyle:{color:'#e8a254'},areaStyle:{color:'rgba(232,162,84,.25)'}}]},true);
  tb.replaceChildren(table(['Узел','связи','виды'],g._nodes.map(n=>{const m=es.filter(e=>e.a===n.id||e.b===n.id);return[n.title,m.length,[...new Set(m.map(e=>e.t))].join(', ')||'—']})))})}
function results(box){const out=h('div');side(box,'right','Результат',out,h('p',{class:'muted'},'Значения узлов «Результат» по текущим связям.'));let last='';const run=()=>{const g=box.graph;if(!g)return;g.runStep();const v=g._nodes.filter(n=>n.type==='nox/watch').map((n,i)=>[n.title+' '+(i+1),n.widgets[0].value]);const x=JSON.stringify(v);if(x!==last){last=x;out.replaceChildren(table(['Узел','Значение'],v));g.setDirtyCanvas(true,true)}};run();every(box,700,run)}

/* ---------- таблицы: ряды плиток с фильтром и сортировкой ---------- */
const rowsOf=(k,n)=>get(k,[]).map(r=>Array.from({length:n},(_,i)=>String(r['f'+i]??''))).filter(r=>r.some(v=>v.trim()));
const num=v=>+String(v).replace(/\s/g,'').replace(',','.');
function tiles(box,s,k){const names=s.p.split(','),title=names.map(n=>n.replace('#','')),wrap=h('div',{class:'tz-tiles'}),q=inp('Фильтр плиток'),by=h('select',{'aria-label':'Сортировать по'},...title.map((n,i)=>h('option',{value:i},'по: '+n))),grid=h('div',{class:'tz-grid'}),sum=h('div',{class:'tz-sum'});wrap.hidden=true;wrap.append(h('div',{class:'tz-row'},q,by),sum,grid);
 const stage=box.querySelector('.nx-stage'),bar=box.querySelector('.nx-bar');box.insertBefore(wrap,stage.nextSibling);
 const draw=()=>{const all=rowsOf(k,names.length),i=+by.value,t=q.value.trim().toLowerCase();let r=all.filter(x=>!t||x.join(' ').toLowerCase().includes(t));r.sort((a,b)=>names[i].endsWith('#')?num(b[i])-num(a[i]):a[i].localeCompare(b[i],'ru'));
  const max=names.map((n,j)=>n.endsWith('#')?Math.max(0,...all.map(x=>num(x[j])||0)):0),cells=all.length*names.length;
  sum.replaceChildren(ring(cells?all.flat().filter(v=>v.trim()).length/cells:null,'заполнено',72),h('span',{},'Строк: '+all.length+(t?' · показано: '+r.length:'')));
  grid.replaceChildren(...(r.length?r.map(x=>h('article',{class:'tz-card'},h('h4',{},x[0]||'—'),...title.slice(1).map((n,j)=>{const v=x[j+1],m=max[j+1];return h('div',{class:'tz-kv'},h('span',{},n),h('b',{},v||'—'),m&&num(v)>0?h('progress',{max:m,value:num(v),'aria-label':n}):'')}))):[empty('Нет данных — заполните таблицу')]))};
 q.oninput=by.onchange=draw;const t=btn('Плитки',()=>{const on=wrap.hidden;wrap.hidden=!on;stage.hidden=on;t.setAttribute('aria-pressed',on);if(on)draw()},{'aria-pressed':'false'});bar.prepend(t);watch(box,()=>!wrap.hidden&&draw())}
/* ATL-20: изометрический блок идей в центре, кольца статусов по краям */
function innovation(box,s,k){const iso=h('div',{class:'tz-iso'}),rings=h('div'),stages=h('div');box.querySelector('.nx-stage').prepend(iso);side(box,'left','Этапы',stages);side(box,'right','Оценки',rings);
 watch(box,()=>{const d=rowsOf(k,5),st=[...new Set(d.map(r=>r[1]||'без этапа'))],col=['#e8a254','#b9622a','#8e3d1c','#c9b06a','#7a4a36'];
  stages.replaceChildren(...(st.length?st.map(x=>ring(d.filter(r=>(r[1]||'без этапа')===x).length/d.length,x,72)):[empty()]));
  const avg=j=>{const v=d.map(r=>num(r[j])).filter((x,i)=>d[i][j]&&isFinite(x));return v.length?(v.reduce((a,b)=>a+b,0)/v.length).toFixed(1):null};
  rings.replaceChildren(h('div',{class:'tz-stat'},h('span',{},'Идей'),h('b',{},String(d.length))),h('div',{class:'tz-stat'},h('span',{},'Средний эффект'),h('b',{},avg(2)??'Нет данных')),h('div',{class:'tz-stat'},h('span',{},'Средний риск'),h('b',{},avg(3)??'Нет данных')),ring(d.length?d.filter(r=>r[4].trim()).length/d.length:null,'есть следующий шаг',72));
  const max=Math.max(1,...d.map(r=>num(r[2])||0)),cols=Math.max(1,Math.ceil(Math.sqrt(d.length))),W=cols*70+80;let out='';
  d.slice(0,25).forEach((r,i)=>{const x=i%cols,y=Math.floor(i/cols),X=W/2+(x-y)*36,Y=110+(x+y)*20,H=12+(num(r[2])||0)/max*70,c=col[st.indexOf(r[1]||'без этапа')%col.length];out+=`<g><title>${xml(r[0]+' · эффект '+(r[2]||'нет'))}</title><path d="M${X} ${Y-H}l32 17-32 17-32-17z" fill="${c}"/><path d="M${X-32} ${Y-H+17}l32 17v${H}l-32-17z" fill="${c}" opacity=".65"/><path d="M${X+32} ${Y-H+17}l-32 17v${H}l32-17z" fill="${c}" opacity=".42"/><text x="${X}" y="${Y-H+21}" text-anchor="middle" font-size="9" fill="#160c06">${xml(r[0].slice(0,9))}</text></g>`});
  iso.innerHTML=d.length?`<svg viewBox="0 0 ${W} ${170+cols*40}" role="img" aria-label="Блок идей">${out}</svg>`:'<p class="muted">Нет данных — добавьте идею в таблицу ниже</p>'})}

/* ---------- свои раскладки ---------- */
/* STD-99: карточки публикаций, кольцо совпадения с запросом, поиск по DOI */
function papers(box,s,k){const q=inp('Поиск: слова или DOI',{type:'search'}),msg=h('p',{class:'muted',role:'status'}),grid=h('div',{class:'tz-grid'}),key=k;
 const all=()=>get(key,[]).filter(r=>Object.values(r).some(v=>String(v).trim()));
 const doiOf=t=>(t.match(/10\.\d{4,9}\/\S+/)||[])[0];
 const draw=()=>{const words=q.value.toLowerCase().split(/\s+/).filter(Boolean),d=all().map((r,i)=>{const t=[r.f0,r.f1,r.f2,r.f3,r.f4].join(' ').toLowerCase();return{r,i,m:words.length?words.filter(w=>t.includes(w)).length/words.length:null}}).filter(x=>x.m!==0).sort((a,b)=>(b.m||0)-(a.m||0));
  grid.replaceChildren(...(d.length?d.map(({r,i,m})=>h('article',{class:'tz-card tz-paper'},ring(m,'совпадение',64),h('h4',{},r.f0||'Без названия'),h('small',{},[r.f1,r.f2].filter(Boolean).join(' · ')),r.f3?h('a',{href:'https://doi.org/'+encodeURI(r.f3),target:'_blank',rel:'noopener noreferrer'},r.f3):'',r.f4?h('blockquote',{},r.f4):'',h('div',{class:'tz-row'},btn('Цитата',()=>{const c=prompt('Цитата из публикации',r.f4||'');if(c!=null){const a=all();a[i].f4=c;set(key,a);draw()}}),btn('Удалить',()=>{const a=all();a.splice(i,1);set(key,a);draw()})))):[empty('Нет данных — добавьте публикацию или найдите по DOI')]))};
 const byDoi=async()=>{const doi=doiOf(q.value);if(!doi){msg.textContent='Впишите DOI вида 10.1234/abc';return}if(all().some(r=>r.f3===doi)){msg.textContent='Уже в списке';return}msg.textContent='Запрос в Crossref…';
  try{const r=await fetch('https://api.crossref.org/works/'+encodeURIComponent(doi));if(!r.ok)throw new Error(r.status===404?'DOI не найден':'ответ '+r.status);const m=(await r.json()).message;set(key,[...all(),{f0:m.title?.[0]||'',f1:(m.author||[]).map(a=>[a.given,a.family].filter(Boolean).join(' ')).join(', '),f2:String(m.issued?.['date-parts']?.[0]?.[0]||''),f3:doi,f4:''}]);msg.textContent='Добавлено из Crossref';q.value='';draw()}catch(e){msg.textContent='Не получилось: '+e.message}};
 q.oninput=draw;const f=adder([inp('Название'),inp('Авторы'),inp('Год'),inp('DOI'),inp('Цитата')],'Добавить',([a,b,c,d,e])=>{if(!a)return false;set(key,[...all(),{f0:a,f1:b,f2:c,f3:d,f4:e}]);draw()});
 box.append(h('div',{class:'tz-page'},h('div',{class:'tz-row'},q,btn('Найти по DOI (Crossref)',byDoi)),msg,f,grid));draw()}
/* STD-47: записи по датам слева, редактор по центру, кольцо дней справа */
async function diary(box,s,k){const{Editor,StarterKit,Placeholder}=await import(V+'tiptap/tiptap.js');const key=k+'.days',today=new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,10),tpl=s.p.split(';').map(t=>`<h2>${t}</h2><p></p>`).join('');
 const days=get(key,{});const old=get(k,null);if(old&&!Object.keys(days).length){days[today]=old;set(key,days)}
 let cur=today,ed;const date=h('input',{type:'date','aria-label':'Дата записи',value:today,max:today}),ul=h('div',{class:'tz-list'}),r=h('div'),cal=h('div',{class:'tz-cal'}),host=h('div',{class:'nx-doc'});
 const filled=v=>v&&v!==tpl&&v.replace(/<h2>.*?<\/h2>|<[^>]+>/g,'').trim();
 const paint=()=>{const d=get(key,{}),ks=Object.keys(d).filter(x=>filled(d[x])).sort().reverse();ul.replaceChildren(...(ks.length?ks.map(x=>btn(x.split('-').reverse().join('.')+' · '+filled(d[x]).slice(0,28),()=>open(x),{'aria-pressed':x===cur,class:'tz-wrap'})):[empty()]));
  const [y,m]=cur.split('-').map(Number),n=new Date(y,m,0).getDate(),has=i=>!!filled(d[cur.slice(0,8)+String(i).padStart(2,'0')]),c=[...Array(n)].filter((_,i)=>has(i+1)).length;
  r.replaceChildren(ring(c/n,'дней с записью: '+c+' из '+n,140));cal.replaceChildren(...[...Array(n)].map((_,i)=>{const x=cur.slice(0,8)+String(i+1).padStart(2,'0');return btn(String(i+1),()=>open(x),{class:has(i+1)?'on':'','aria-pressed':x===cur,...(x>today?{disabled:''}:{})})}))};
 const open=x=>{cur=x;date.value=x;ed.commands.setContent(get(key,{})[x]||tpl,false);paint()};
 date.onchange=()=>date.value&&open(date.value);
 box.append(h('div',{class:'nx-bar gl'},date,btn('Сегодня',()=>open(today)),btn('Жирный',()=>ed.chain().focus().toggleBold().run()),btn('Курсив',()=>ed.chain().focus().toggleItalic().run()),btn('Скачать всё',()=>save(s.id+'.html',new Blob(['<meta charset="utf-8">'+Object.entries(get(key,{})).filter(([,v])=>filled(v)).sort().map(([d,v])=>'<h1>'+d+'</h1>'+v).join('')],{type:'text/html'})))),h('div',{class:'nx-stage gl'},host));
 ed=new Editor({element:host,extensions:[StarterKit,Placeholder.configure({placeholder:'Пишите здесь…'})],content:get(key,{})[today]||tpl,editorProps:{attributes:{'aria-label':s.n}},onUpdate:()=>{const d=get(key,{});d[cur]=ed.getHTML();set(key,d);paint()}});box.ed=ed;
 side(box,'left','Записи по датам',ul);side(box,'right','Кольцо дней',r,cal);paint()}
/* STD-40: текст главы слева, волна снизу, таймлайн по абзацам */
async function audiobook(box,s,k){const{WaveSurfer}=await import(V+'wavesurfer/wavesurfer.bundle.js');const key=k+'.book',d=get(key,{text:'',marks:{}});
 const text=area('Текст главы: абзацы разделяйте пустой строкой');text.value=d.text;const paras=()=>d.text.split(/\n\s*\n/).map(x=>x.trim()).filter(Boolean);
 const ps=h('div',{class:'tz-list'}),wave=h('div',{class:'tz-wave'}),tl=h('div',{class:'tz-timeline','aria-label':'Таймлайн абзацев'}),msg=h('p',{class:'muted',role:'status'},'Нет данных — откройте записанную дорожку'),time=h('span',{});let ws,dur=0,url;
 const fmt=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
 const draw=()=>{const p=paras(),m=d.marks;ps.replaceChildren(...(p.length?p.map((x,i)=>h('div',{class:'tz-item'},h('p',{},(i+1)+'. '+x),h('div',{class:'tz-row'},btn(m[i]!=null?'▶ '+fmt(m[i]):'—',()=>{if(ws&&m[i]!=null){ws.setTime(m[i]);ws.play()}},{'aria-label':'Играть абзац '+(i+1)}),btn('Отметить начало',()=>{if(!ws){msg.textContent='Сначала откройте дорожку';return}m[i]=+ws.getCurrentTime().toFixed(2);set(key,d);draw()})))):[empty('Нет текста главы')]));
  const marks=Object.entries(m).filter(([i])=>+i<p.length).map(([i,t])=>[+i,t]).sort((a,b)=>a[1]-b[1]);tl.replaceChildren(...(dur?marks.map(([i,t],j)=>btn(String(i+1),()=>{ws.setTime(t);ws.play()},{style:`left:${t/dur*100}%;width:${((marks[j+1]?.[1]??dur)-t)/dur*100}%`,title:'Абзац '+(i+1)+' · '+fmt(t)})):[]))};
 text.oninput=()=>{d.text=text.value;set(key,d);draw()};
 const load=f=>{if(url)URL.revokeObjectURL(url);url=URL.createObjectURL(f);ws?.destroy();ws=WaveSurfer.create({container:wave,url,height:110,waveColor:'#8a5a34',progressColor:'#e8a254',cursorColor:'#f3e9dc'});ws.on('ready',x=>{dur=x;msg.textContent=f.name+' · '+fmt(x);draw()});ws.on('timeupdate',t=>time.textContent=fmt(t));ws.on('error',e=>msg.textContent='Не открылось: '+e.message)};
 const studio=h('iframe',{title:'AudioMass',class:'tz-am',allow:'microphone'});studio.hidden=true;
 box.append(h('div',{class:'nx-bar gl'},pick('Открыть дорожку','audio/*',load),btn('▶ / ❚❚',()=>ws?.playPause()),time,btn('Запись и монтаж (AudioMass)',()=>{studio.hidden=!studio.hidden;if(!studio.src)studio.src='../voice/index.html'})),h('div',{class:'nx-stage gl'},msg,wave,tl,studio));
 side(box,'left','Текст главы',text,ps);box.addEventListener('DOMNodeRemovedFromDocument',()=>ws?.destroy());draw()}
/* STD-41 манга 2×2 с листанием; STD-42 вебтун: лента по ширине и превью слева. Свои картинки лежат в IndexedDB. */
async function comic(box,s,k){const{default:Dexie}=await import(V+'dexie/dexie.mjs');const db=new Dexie('nox-comic');db.version(1).stores({pics:'id'});
 const strip=s.id==='STD-42',key=k+'.pages';let d=get(key,[[]]),page=0,urls=[];
 const main=h('div',{class:strip?'tz-strip':'tz-manga'}),thumbs=h('div',{class:'tz-thumbs'}),nav=h('span',{});
 const frames=()=>strip?(d[0].length?d[0]:[{}]):Array.from({length:4},(_,i)=>d[page]?.[i]||{});
 const put=(i,v)=>{const p=strip?0:page;d[p]=d[p]||[];d[p][i]={...d[p][i],...v};set(key,d)};
 const draw=async()=>{urls.forEach(URL.revokeObjectURL);urls=[];const fr=frames(),pics=await Promise.all(fr.map(f=>f.pic?db.pics.get(f.pic):null));
  const src=pics.map(p=>{if(!p)return null;const u=URL.createObjectURL(p.blob);urls.push(u);return u});
  main.replaceChildren(...fr.map((f,i)=>{const cap=inp('Подпись кадра '+(i+1),{value:f.text||''});cap.oninput=()=>put(i,{text:cap.value});
   return h('figure',{class:'tz-frame gl',id:'fr'+i},src[i]?h('img',{src:src[i],alt:f.text||'Кадр '+(i+1)}):empty('Кадр '+(i+1)+': нет картинки'),cap,h('div',{class:'tz-row'},pick('Картинка','image/*',async b=>{const id=uid();await db.pics.put({id,blob:b});put(i,{pic:id});draw()}),strip?btn('↑',()=>{if(i){[d[0][i-1],d[0][i]]=[d[0][i],d[0][i-1]];set(key,d);draw()}},{'aria-label':'Выше'}):'',strip?btn('Убрать',()=>{d[0].splice(i,1);set(key,d);draw()}):btn('Очистить',()=>{if(d[page])d[page][i]={};set(key,d);draw()})))}));
  thumbs.replaceChildren(...(strip?fr.map((f,i)=>btn(src[i]?h('img',{src:src[i],alt:''}):String(i+1),()=>main.children[i].scrollIntoView({behavior:'smooth',block:'start'}),{'aria-label':'К кадру '+(i+1)})):[]));nav.textContent=strip?'Кадров: '+d[0].length:'Страница '+(page+1)+' из '+d.length};
 const go=n=>{page=Math.max(0,Math.min(d.length-1,page+n));draw()};
 const paint=h('iframe',{title:'Рисование',class:'tz-am'});paint.hidden=true;
 box.append(h('div',{class:'nx-bar gl'},...(strip?[btn('+ Кадр',()=>{d[0].push({});set(key,d);draw()})]:[btn('‹',()=>go(-1),{'aria-label':'Предыдущая страница'}),nav,btn('›',()=>go(1),{'aria-label':'Следующая страница'}),btn('+ Страница',()=>{d.push([]);set(key,d);page=d.length-1;draw()})]),strip?nav:'',btn('Рисовать (miniPaint)',()=>{paint.hidden=!paint.hidden;main.hidden=!paint.hidden;if(!paint.src)paint.src=`../photo/index.html?lang=ru&std=${s.id}&t=${s.p}`})),h('div',{class:'nx-stage gl'},main,paint));
 if(strip)side(box,'left','Кадры',thumbs);draw()}
/* ATL-19: расчётные ячейки слева, график по центру, переменные справа */
async function cells(box,s,k){const[{create,all},]=[await import(V+'mathjs/mathjs.bundle.js')];const math=create(all);await js(V+'echarts/echarts.min.js');const key=k+'.cells';let d=get(key,[get(k,s.p)]),cur=0;
 const ul=h('div',{class:'tz-list'}),vars=h('div'),c=h('div',{class:'tz-chart'}),msg=h('p',{class:'muted'});
 box.append(h('div',{class:'nx-stage gl'},msg,c));const ch=echarts.init(c);new ResizeObserver(()=>ch.resize()).observe(c);
 const calc=()=>{const scope=new Map(),out=d.map((e,i)=>{if(!e.trim())return'';try{if(/\bx\b/.test(e)&&!/^\s*\w+\s*=/.test(e)){math.parse(e).compile();return'функция от x'}const v=math.evaluate(e,scope);return math.format(v,{precision:10})}catch(x){return'ошибка: '+x.message}});
  ul.querySelectorAll('output').forEach((o,i)=>o.textContent=out[i]);
  vars.replaceChildren(table(['Имя','Значение'],[...scope].map(([n,v])=>[n,math.format(v,{precision:8})])));
  let pts=[];try{const f=math.parse(d[cur]||'').compile();for(let x=-10;x<=10.001;x+=.2){const sc=new Map(scope);sc.set('x',x);const y=f.evaluate(sc);pts.push([+x.toFixed(1),typeof y==='number'&&isFinite(y)?y:null])}}catch{pts=[]}
  msg.textContent=pts.length?'График ячейки '+(cur+1)+' по x от −10 до 10':'Нет данных: выбранная ячейка не строится';
  ch.setOption({grid:{left:45,right:12,top:15,bottom:25},tooltip:{trigger:'axis'},xAxis:{type:'value',axisLabel:{color:'#a8927c'},splitLine:{show:false}},yAxis:{type:'value',axisLabel:{color:'#a8927c'},splitLine:{lineStyle:{color:'#3a281c'}}},series:[{type:'line',data:pts,showSymbol:false,lineStyle:{color:'#e8a254'}}]},true)};
 const paint=()=>{ul.replaceChildren(...d.map((e,i)=>{const f=inp('Ячейка '+(i+1),{value:e});f.oninput=()=>{d[i]=f.value;set(key,d);calc()};f.onfocus=()=>{cur=i;calc()};return h('div',{class:'tz-item'},f,h('output',{}),btn('×',()=>{d.splice(i,1);if(!d.length)d=[''];cur=0;set(key,d);paint()},{'aria-label':'Удалить ячейку',class:'tz-x'}))}));calc()};
 side(box,'left','Ячейки',ul,btn('+ Ячейка',()=>{d.push('');set(key,d);paint()}),h('p',{class:'muted'},'Пример: a = 3, затем a*x^2'));side(box,'right','Переменные',vars);paint()}

export const OWN={'STD-40':audiobook,'STD-41':comic,'STD-42':comic,'STD-47':diary,'STD-99':papers,'ATL-19':cells};
const EXTRA={'STD-39':publishing,'STD-66':legal,'STD-67':grant,'STD-68':purchase,'STD-43':comedy,'STD-44':variants,'STD-45':parody,'STD-70':insights,'ATL-15':literature,'ATL-17':summary,'STD-69':course,'STD-73':course,'STD-74':course,'ATL-16':course,'STD-85':lab,'STD-91':lab,'STD-86':system,'STD-83':results,'ATL-20':innovation};
export async function extra(box,s,k){if(EXTRA[s.id])await EXTRA[s.id](box,s,k);if(s.e==='table'&&box.querySelector('.nx-stage'))tiles(box,s,k)}
