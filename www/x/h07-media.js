/* H07 · студии Видео, Музыка, Данные, 3D и Голос: рабочие редакторы без сервера.
   Владелец файла: H07. Загружается из x/h07-main.js (динамически, index.html не меняется).
   Всё, что требует сервера (рендер MP4, субтитры из речи, генерация музыки, подкаст, перевод, дубляж),
   показывает HOLD с причиной и ничего не выдумывает. Пользовательский текст — только через textContent.
   Чистые функции (CSV, субтитры, WAV, OBJ, EDL) доступны как window.NOXh7media для проверки. */
(()=>{
'use strict';

/* ---------- чистые функции: без DOM, проверяются в node ---------- */
const pad=(n,w=2)=>String(n).padStart(w,'0');

/* секунды → «ЧЧ:ММ:СС.мс» (sep '.') или «ЧЧ:ММ:СС,мс» (sep ',') */
function tcVtt(s,sep){
  const ms=Math.round(Math.max(0,s)*1000);
  return pad(Math.floor(ms/3600000))+':'+pad(Math.floor(ms/60000)%60)+':'+pad(Math.floor(ms/1000)%60)+sep+pad(ms%1000,3);
}
/* «ЧЧ:ММ:СС,мс», «ММ:СС.мс» → секунды; NaN, если не разобрано */
function parseTc(x){
  const m=/^(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})$/.exec(String(x).trim());
  if(!m)return NaN;
  return (+(m[1]||0))*3600+(+m[2])*60+(+m[3])+(+m[4].padEnd(3,'0'))/1000;
}
/* разбор SRT или VTT: блоки через пустую строку, строка с «-->» */
function parseSubs(text){
  const out=[];
  String(text).replace(/^\uFEFF/,'').replace(/\r/g,'').split(/\n\s*\n/).forEach(block=>{
    const lines=block.split('\n').filter(l=>l.length);
    const ti=lines.findIndex(l=>l.includes('-->'));
    if(ti<0)return;
    const parts=lines[ti].split('-->');
    const s=parseTc(parts[0]),e=parseTc(parts[1].trim().split(/\s+/)[0]);
    if(isNaN(s)||isNaN(e)||e<=s)return;
    out.push({s,e,t:lines.slice(ti+1).join('\n')});
  });
  return out.sort((a,b)=>a.s-b.s);
}
const toVTT=subs=>'WEBVTT\n\n'+subs.map((c,i)=>(i+1)+'\n'+tcVtt(c.s,'.')+' --> '+tcVtt(c.e,'.')+'\n'+c.t+'\n').join('\n');
const toSRT=subs=>subs.map((c,i)=>(i+1)+'\n'+tcVtt(c.s,',')+' --> '+tcVtt(c.e,',')+'\n'+c.t+'\n').join('\n');
/* субтитры кусками по 40 с (окна для сервера) */
function chunk40(subs,win=40){
  const m=new Map();
  subs.forEach(c=>{const k=Math.floor(c.s/win);if(!m.has(k))m.set(k,[]);m.get(k).push(c)});
  return [...m.entries()].sort((a,b)=>a[0]-b[0]).map(([k,items])=>({from:k*win,to:(k+1)*win,items}));
}
/* кадры → «ЧЧ:ММ:СС:КК» */
function tcFrames(sec,fps=25){
  const f=Math.round(Math.max(0,sec)*fps);
  return pad(Math.floor(f/(fps*3600))%100)+':'+pad(Math.floor(f/(fps*60))%60)+':'+pad(Math.floor(f/fps)%60)+':'+pad(f%fps);
}
/* список клипов {name,start,dur} → EDL CMX3600 (одна дорожка V) */
function toEDL(clips,fps=25,title='NOX'){
  let o='TITLE: '+title+'\nFCM: NON-DROP FRAME\n';
  clips.slice().sort((a,b)=>a.start-b.start).forEach((c,i)=>{
    o+=pad(i+1,3)+'  AX       V     C        '+tcFrames(0,fps)+' '+tcFrames(c.dur,fps)+' '+tcFrames(c.start,fps)+' '+tcFrames(c.start+c.dur,fps)+'\n';
    o+='* FROM CLIP NAME: '+c.name+'\n';
  });
  return o;
}
/* CSV по RFC 4180: кавычки, двойные кавычки внутри, переводы строк в полях */
function csvParse(text){
  const rows=[];let row=[],f='',q=false;const s=String(text).replace(/^\uFEFF/,'');
  for(let i=0;i<s.length;i++){
    const c=s[i];
    if(q){if(c==='"'){if(s[i+1]==='"'){f+='"';i++}else q=false}else f+=c}
    else if(c==='"')q=true;
    else if(c===','){row.push(f);f=''}
    else if(c==='\n'||c==='\r'){if(c==='\r'&&s[i+1]==='\n')i++;row.push(f);f='';rows.push(row);row=[]}
    else f+=c;
  }
  if(f.length||row.length){row.push(f);rows.push(row)}
  return rows.filter(r=>!(r.length===1&&r[0]===''));
}
function csvStr(rows){
  return rows.map(r=>r.map(v=>{const x=String(v);return /[",\n\r]/.test(x)?'"'+x.replace(/"/g,'""')+'"':x}).join(',')).join('\n')+'\n';
}
/* число из ячейки (запятая как десятичный разделитель допускается); NaN, если не число */
function toNum(x){
  const s=String(x).trim().replace(/\s/g,'').replace(',','.');
  return /^-?\d+(\.\d+)?$/.test(s)?+s:NaN;
}
/* каналы Float32Array[] → WAV PCM 16 бит (RIFF) */
function wavEncode(chs,sr){
  const nc=chs.length,n=chs[0].length,bps=2,dataLen=n*nc*bps;
  const buf=new ArrayBuffer(44+dataLen),v=new DataView(buf);
  const w=(o,s)=>{for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))};
  w(0,'RIFF');v.setUint32(4,36+dataLen,true);w(8,'WAVE');
  w(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,nc,true);
  v.setUint32(24,sr,true);v.setUint32(28,sr*nc*bps,true);v.setUint16(32,nc*bps,true);v.setUint16(34,16,true);
  w(36,'data');v.setUint32(40,dataLen,true);
  let o=44;
  for(let i=0;i<n;i++)for(let c=0;c<nc;c++){
    const x=Math.max(-1,Math.min(1,chs[c][i]||0));
    v.setInt16(o,x<0?x*0x8000:x*0x7fff,true);o+=2;
  }
  return buf;
}
/* меши [{name,v:[[x,y,z]],f:[[i,...]] с нуля]} → текст OBJ */
function objText(meshes){
  let o='# NOX 3D\n',off=0;
  meshes.forEach(m=>{
    o+='o '+m.name+'\n';
    m.v.forEach(p=>{o+='v '+p.map(x=>+x.toFixed(4)).join(' ')+'\n'});
    m.f.forEach(f=>{o+='f '+f.map(i=>i+1+off).join(' ')+'\n'});
    off+=m.v.length;
  });
  return o;
}
/* уникальные рёбра по граням */
function edgesOf(faces){
  const seen=new Set(),out=[];
  faces.forEach(face=>face.forEach((a,i)=>{
    const b=face[(i+1)%face.length],k=a<b?a+'-'+b:b+'-'+a;
    if(!seen.has(k)){seen.add(k);out.push([a,b])}
  }));
  return out;
}
const MESH={
  cube:{v:[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],
        f:[[0,1,2,3],[4,5,6,7],[0,1,5,4],[3,2,6,7],[1,2,6,5],[0,3,7,4]]},
  pyr:{v:[[-1,1,-1],[1,1,-1],[1,1,1],[-1,1,1],[0,-1,0]],
       f:[[0,1,2,3],[0,1,4],[1,2,4],[2,3,4],[3,0,4]]},
  prism:{v:[[-1,1,-1],[1,1,-1],[0,1,1],[-1,-1,-1],[1,-1,-1],[0,-1,1]],
         f:[[0,1,2],[3,5,4],[0,1,4,3],[1,2,5,4],[2,0,3,5]]}
};
const MESH_NAME={cube:'Куб',pyr:'Пирамида',prism:'Призма'};

const P={pad,tcVtt,parseTc,parseSubs,toVTT,toSRT,chunk40,tcFrames,toEDL,csvParse,csvStr,toNum,wavEncode,objText,edgesOf,MESH};
window.NOXh7media=P;

const S=window.NOXSTUDIO;
if(!S)return;

/* ---------- DOM-помощники (текст только через textContent) ---------- */
function mkE(tag,props,kids){
  const n=document.createElement(tag);
  for(const k in (props||{})){
    const v=props[k];
    if(v==null||v===false)continue;
    if(k==='text')n.textContent=v;
    else if(k==='class')n.className=v;
    else if(k==='on')for(const ev in v)n.addEventListener(ev,v[ev]);
    else if(k==='value')n.value=v;
    else if(k==='checked')n.checked=!!v;
    else n.setAttribute(k,v===true?'':v);
  }
  (kids||[]).forEach(c=>{if(c!==undefined&&c!==null&&c!=='')n.append(c)});
  return n;
}
const lh=(k,d)=>{try{const v=JSON.parse(localStorage.getItem('nox.h7m.'+k));return v==null?d:v}catch(e){return d}};
const sh=(k,v)=>{try{localStorage.setItem('nox.h7m.'+k,JSON.stringify(v))}catch(e){}};
const MAX_FILE=25*1024*1024;
const cssv=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const bar=kids=>mkE('div',{class:'m2-bar'},kids);
const btn=(text,fn,extra)=>mkE('button',Object.assign({type:'button',text,on:{click:fn}},extra||{}));
const holdNote=(what,why)=>mkE('p',{class:'m2-n h7m-hold',role:'status',text:'HOLD · '+what+': '+why+'. Без сервера это не выполняется, страница ничего не выдумывает.'});
const info=(text)=>mkE('p',{class:'m2-n',role:'status',text});
function studioBox(b,label){
  b.textContent='';
  const root=mkE('div',{class:'h7m',tabindex:'0','aria-label':label});
  b.append(root);
  return root;
}
function saveFile(name,text,type){
  const url=URL.createObjectURL(new Blob([text],{type}));
  if(window.NOXdownload)window.NOXdownload(name,url);
}
function aiFor(root,name){
  if(window.NOXh7&&window.NOXh7.aiBox)window.NOXh7.aiBox(root,name,null);
}
function readSubsFile(file,onSubs,onInfo){
  if(file.size>MAX_FILE){onInfo('Файл больше 25 МБ отклонён: '+file.name);return}
  file.text().then(tx=>{
    const subs=parseSubs(tx);
    if(!subs.length){onInfo('В файле нет реплик со временем начала и конца.');return}
    onSubs(subs);
    onInfo('Загружено реплик: '+subs.length+' из '+file.name);
  });
}

/* ========== Видео: дорожки V1/S1/A1, метки I/O, маркеры, субтитры, EDL, VTT/SRT ========== */
function videoStudio(b,name){
  const root=studioBox(b,'Студия видео');
  const st={
    clips:lh('vid.clips',[{name:'Вступление',start:0,dur:3},{name:'Основа',start:3,dur:4}]),
    subs:lh('vid.subs',[]),marks:lh('vid.marks',[]),inT:lh('vid.in',null),outT:lh('vid.out',null)
  };
  let t=0,file=null,url='',playing=false,last=0,heads=[];
  const save=()=>{sh('vid.clips',st.clips);sh('vid.subs',st.subs);sh('vid.marks',st.marks);sh('vid.in',st.inT);sh('vid.out',st.outT)};
  const total=()=>Math.max(30,...st.clips.map(c=>c.start+c.dur+5),...st.subs.map(c=>c.e+5));
  const media=mkE('video',{controls:'',preload:'metadata',class:'h7m-vid','aria-label':'Предпросмотр видео'});
  media.hidden=true; /* пустой серый плеер не показываем, пока файл не открыт */
  const tShow=mkE('span',{class:'h7m-tc',text:tcFrames(0)});
  const info1=info('Пробел — пуск, ←/→ — кадр (Shift — секунда), I и O — метки входа и выхода, M — маркер кадра.');
  const lanes={V1:mkE('div',{class:'h7m-lane'}),S1:mkE('div',{class:'h7m-lane'}),A1:mkE('div',{class:'h7m-lane'})};
  const row=(n,l)=>mkE('div',{class:'h7m-row'},[mkE('b',{text:n}),l]);
  const seekAt=(lane)=>lane.addEventListener('click',e=>{const r=lane.getBoundingClientRect();seek((e.clientX-r.left)/r.width*total())});
  Object.values(lanes).forEach(seekAt);
  /* волна звука выбранного файла — WaveSurfer из vendor */
  const waveBox=mkE('div',{class:'h7m-wave','aria-label':'Волна звука'});let ws=null;
  function wave(f){if(ws){ws.destroy();ws=null}waveBox.textContent='';
    if(window.NOXneed)window.NOXneed('wavesurfer/wavesurfer.min.js').then(()=>{if(!root.isConnected||file!==f)return;
      ws=window.WaveSurfer.create({container:waveBox,height:56,waveColor:'#8a5a34',progressColor:'#ff9d3d',media});
      ws.on('error',()=>{waveBox.textContent='Нет данных: звуковую дорожку файла прочитать не удалось.'})}).catch(()=>{waveBox.textContent='Нет данных: волна не построена.'})}
  if(window.NOXclean)window.NOXclean(()=>{ws&&ws.destroy()});
  const tl=mkE('div',{class:'h7m-tl'},[row('V1',lanes.V1),row('S1',lanes.S1),row('A1',lanes.A1),waveBox]);

  function drawTL(){
    const T=total();heads=[];
    lanes.V1.textContent='';lanes.S1.textContent='';lanes.A1.textContent='';
    st.clips.forEach(c=>lanes.V1.append(mkE('i',{class:'h7m-blk',text:c.name,style:'left:'+(c.start/T*100)+'%;width:'+(c.dur/T*100)+'%'})));
    st.subs.forEach(c=>lanes.S1.append(mkE('i',{class:'h7m-blk sub',text:c.t.slice(0,20),style:'left:'+(c.s/T*100)+'%;width:'+((c.e-c.s)/T*100)+'%'})));
    if(st.inT!=null&&st.outT!=null&&st.outT>st.inT)lanes.A1.append(mkE('i',{class:'h7m-blk range',text:'метки I–O',style:'left:'+(st.inT/T*100)+'%;width:'+((st.outT-st.inT)/T*100)+'%'}));
    Object.values(lanes).forEach(l=>{const h=mkE('div',{class:'h7m-ph'});l.append(h);heads.push(h)});
    showT();
  }
  function showT(){
    tShow.textContent=tcFrames(t);
    const T=total();heads.forEach(h=>{h.style.left=(t/T*100)+'%'});
  }
  const isPlaying=()=>file?!media.paused:playing;
  function seek(x){t=Math.max(0,Math.min(total(),x));if(file)media.currentTime=t;showT()}
  function toggle(){
    if(file){media.paused?media.play():media.pause()}
    else{playing=!playing;if(playing&&t>=total())t=0}
    last=0;playBtn.textContent=isPlaying()?'❚❚ Пауза':'▶ Играть';
  }
  const playBtn=btn('▶ Играть',toggle);
  const setIn=()=>{st.inT=+t.toFixed(2);if(st.outT!=null&&st.outT<=st.inT)st.outT=null;save();drawTL();info1.textContent='Метка входа: '+tcFrames(st.inT)};
  const setOut=()=>{if(st.inT==null){info1.textContent='Сначала поставьте метку входа (I).';return}if(t<=st.inT){info1.textContent='Выход должен быть позже входа.';return}st.outT=+t.toFixed(2);save();drawTL();info1.textContent='Диапазон: '+tcFrames(st.inT)+' – '+tcFrames(st.outT)};
  const addMarker=()=>{const v=Math.round(t*25)/25;if(!st.marks.includes(v))st.marks.push(v);st.marks.sort((a,b)=>a-b);save();drawMarks()};

  /* предпросмотр: локальный файл через object URL (никуда не отправляется) */
  const fin=mkE('input',{type:'file',accept:'video/*','aria-label':'Открыть видео с устройства'});
  fin.onchange=()=>{
    const f=fin.files[0];if(!f)return;
    if(url)URL.revokeObjectURL(url);
    url=URL.createObjectURL(f);media.src=url;media.hidden=false;file=f;wave(f);t=0;playing=false;
    info1.textContent='Видео с вашего устройства: '+f.name+'. Файл никуда не отправляется.';
    showT();
  };
  media.addEventListener('timeupdate',()=>{if(file)t=media.currentTime});
  media.addEventListener('play',()=>{playBtn.textContent='❚❚ Пауза'});
  media.addEventListener('pause',()=>{playBtn.textContent='▶ Играть'});

  /* клипы */
  const cN=mkE('input',{placeholder:'Название клипа','aria-label':'Название клипа'});
  const cS=mkE('input',{type:'number',min:'0',step:'0.5',value:'0','aria-label':'Начало, с'});
  const cD=mkE('input',{type:'number',min:'0.5',step:'0.5',value:'2','aria-label':'Длительность, с'});
  const clipList=mkE('div',{class:'m2-rows'});
  function drawClips(){
    clipList.textContent='';
    st.clips.forEach((c,i)=>clipList.append(mkE('div',{class:'h7m-item'},[
      mkE('span',{text:c.name+' · с '+c.start.toFixed(1)+' · '+c.dur.toFixed(1)+' с'}),
      btn('Удалить',()=>{st.clips.splice(i,1);save();drawClips();drawTL()})
    ])));
    if(!st.clips.length)clipList.append(info('Клипов нет.'));
  }
  const addClip=()=>{
    const s=parseFloat(cS.value),d=parseFloat(cD.value);
    if(isNaN(s)||isNaN(d)||s<0||d<=0){info1.textContent='Начало не меньше 0, длительность больше 0.';return}
    st.clips.push({name:cN.value.trim()||'Клип '+(st.clips.length+1),start:s,dur:d});
    st.clips.sort((a,b)=>a.start-b.start);save();cN.value='';drawClips();drawTL();
  };

  /* субтитры: вручную, из файла SRT/VTT (≤ 25 МБ), кусками по 40 с */
  const sS=mkE('input',{type:'number',min:'0',step:'0.5',value:'0','aria-label':'Начало реплики, с'});
  const sE=mkE('input',{type:'number',min:'0',step:'0.5',value:'2','aria-label':'Конец реплики, с'});
  const sT=mkE('input',{placeholder:'Текст реплики','aria-label':'Текст реплики'});
  const subList=mkE('div',{class:'m2-rows'});
  const chunkList=mkE('div',{class:'m2-rows'});
  function drawSubs(){
    subList.textContent='';
    st.subs.forEach((c,i)=>subList.append(mkE('div',{class:'h7m-item'},[
      mkE('span',{text:tcFrames(c.s)+' – '+tcFrames(c.e)+' · '+c.t}),
      btn('Удалить',()=>{st.subs.splice(i,1);save();drawSubs();drawTL();drawChunks()})
    ])));
    if(!st.subs.length)subList.append(info('Реплик нет.'));
    drawChunks();
  }
  function drawChunks(){
    chunkList.textContent='';
    chunk40(st.subs).forEach(c=>chunkList.append(info(c.from+'–'+c.to+' с: реплик '+c.items.length)));
  }
  const addSub=()=>{
    const s=parseFloat(sS.value),e=parseFloat(sE.value),tx=sT.value.trim();
    if(isNaN(s)||isNaN(e)||e<=s||!tx){info1.textContent='Нужны текст и конец позже начала.';return}
    st.subs.push({s,e,t:tx});st.subs.sort((a,b)=>a.s-b.s);save();sT.value='';drawSubs();drawTL();
  };
  const subFile=mkE('input',{type:'file',accept:'.srt,.vtt,text/vtt,application/x-subrip','aria-label':'Загрузить субтитры SRT или VTT'});
  subFile.onchange=()=>{const f=subFile.files[0];if(!f)return;readSubsFile(f,subs=>{st.subs=subs;save();drawSubs();drawTL()},m=>{info1.textContent=m})};

  /* маркеры кадров */
  const markList=mkE('div',{class:'m2-rows'});
  function drawMarks(){
    markList.textContent='';
    st.marks.forEach((m,i)=>markList.append(mkE('div',{class:'h7m-item'},[
      mkE('span',{text:'Маркер '+tcFrames(m)}),
      btn('Удалить',()=>{st.marks.splice(i,1);save();drawMarks()})
    ])));
  }

  /* выгрузка: VTT, SRT, EDL; рендер MP4 — на сервере (HOLD) */
  const exps=bar([
    btn('Скачать VTT',()=>saveFile('subs.vtt',toVTT(st.subs),'text/vtt')),
    btn('Скачать SRT',()=>saveFile('subs.srt',toSRT(st.subs),'application/x-subrip')),
    btn('Скачать EDL',()=>saveFile('timeline.edl',toEDL(st.clips),'text/plain')),
    btn('Субтитры из речи',()=>{info1.textContent='';root.append(holdNote('subtitles.make','распознавание речи идёт на сервере'))}),
    btn('Рендер MP4',()=>{root.append(holdNote('video.render','рендер идёт на сервере K1'))})
  ]);

  /* клавиатура студии */
  root.addEventListener('keydown',e=>{
    if(/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return;
    const k=e.key.toLowerCase();
    if(k===' '){e.preventDefault();toggle()}
    else if(k==='arrowleft'){e.preventDefault();seek(t-(e.shiftKey?1:0.04))}
    else if(k==='arrowright'){e.preventDefault();seek(t+(e.shiftKey?1:0.04))}
    else if(k==='i')setIn();
    else if(k==='o')setOut();
    else if(k==='m')addMarker();
  });

  /* цикл времени: с файлом — по видео, без файла — по таймеру; останавливается, когда студия закрыта */
  const tick=now=>{
    if(!root.isConnected)return;
    requestAnimationFrame(tick);
    const dt=last?Math.min(.1,(now-last)/1000):0;last=now;
    if(file)t=media.currentTime;
    else if(playing){t+=dt;if(t>=total()){t=total();playing=false;playBtn.textContent='▶ Играть'}}
    showT();
  };
  requestAnimationFrame(tick);

  root.append(
    bar([playBtn,btn('Метка I',setIn),btn('Метка O',setOut),btn('Маркер',addMarker),tShow,mkE('label',{class:'m2-file'},['Открыть видео',fin])]),
    media,info1,tl,
    mkE('div',{class:'m2-split half'},[
      mkE('div',{class:'m2-col'},[
        mkE('h3',{text:'Клипы'}),
        mkE('div',{class:'h7m-form'},[cN,mkE('label',{},['Начало, с ',cS]),mkE('label',{},['Длительность, с ',cD]),btn('Добавить клип',addClip)]),
        clipList,mkE('h3',{text:'Маркеры кадров'}),markList
      ]),
      mkE('div',{class:'m2-col'},[
        mkE('h3',{text:'Субтитры'}),
        mkE('div',{class:'h7m-form'},[mkE('label',{},['Начало, с ',sS]),mkE('label',{},['Конец, с ',sE]),sT,btn('Добавить реплику',addSub)]),
        mkE('label',{class:'m2-file'},['Загрузить SRT или VTT (до 25 МБ)',subFile]),
        subList,mkE('h3',{text:'Куски по 40 с для сервера'}),chunkList
      ])
    ]),
    exps
  );
  drawClips();drawSubs();drawMarks();drawTL();
  aiFor(root,name);
  /* проверка субтитров: длина строки, пересечения, скорость чтения; громкость и C2PA без инструментов не считаются */
  const qcOut=mkE('div',{class:'m2-rows',role:'status'});
  root.append(bar([btn('Проверить субтитры (QC)',()=>{const a=[...st.subs].sort((x,y)=>x.s-y.s),bad=[];
    a.forEach((c,i)=>{const n=i+1,len=Math.max(...c.t.split('\n').map(l=>l.length)),cps=c.t.replace(/\s+/g,' ').length/Math.max(.1,c.e-c.s);
      if(len>42)bad.push('реплика '+n+': строка '+len+' знаков (норма до 42)');if(cps>17)bad.push('реплика '+n+': '+cps.toFixed(0)+' зн/с (норма до 17)');if(a[i+1]&&a[i+1].s<c.e)bad.push('реплики '+n+' и '+(n+1)+' пересекаются')});
    qcOut.textContent=!a.length?'Реплик нет: проверять нечего.':bad.length?'Замечаний '+bad.length+': '+bad.slice(0,10).join('; '):'Замечаний нет, реплик проверено: '+a.length+'.';
  })]),qcOut,info('Громкость (LUFS) и C2PA: нет данных — нужен сервер.'));
  root.dataset.studio='video';
}

/* ========== Музыка: 8 дорожек, пан, M/S, WAV офлайн ========== */
const NOISE=new WeakMap();
function noiseBuf(ctx){
  if(!NOISE.has(ctx)){
    const n=Math.floor(ctx.sampleRate*0.5),buf=ctx.createBuffer(1,n,ctx.sampleRate),d=buf.getChannelData(0);
    for(let i=0;i<n;i++)d[i]=Math.random()*2-1;
    NOISE.set(ctx,buf);
  }
  return NOISE.get(ctx);
}
function voiceHit(ctx,dst,kind,t){
  const g=ctx.createGain();g.connect(dst);
  const tone=(type,f0,f1,dur,vol)=>{
    const o=ctx.createOscillator();o.type=type;o.frequency.setValueAtTime(f0,t);
    if(f1)o.frequency.exponentialRampToValueAtTime(f1,t+dur*0.5);
    g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(0.001,t+dur);
    o.connect(g);o.start(t);o.stop(t+dur+0.02);
  };
  const noise=(filt,f,dur,vol)=>{
    const s=ctx.createBufferSource(),fl=ctx.createBiquadFilter();
    s.buffer=noiseBuf(ctx);fl.type=filt;fl.frequency.value=f;
    g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(0.001,t+dur);
    s.connect(fl);fl.connect(g);s.start(t,0.1);s.stop(t+dur+0.02);
  };
  switch(kind){
    case 'kick':tone('sine',150,40,0.4,0.9);break;
    case 'snare':noise('highpass',1000,0.2,0.5);break;
    case 'clap':noise('bandpass',1500,0.12,0.35);break;
    case 'hat':noise('highpass',7000,0.05,0.18);break;
    case 'bass':tone('sawtooth',55,0,0.3,0.25);break;
    case 'lead':tone('square',440,0,0.2,0.08);break;
    case 'pad':tone('triangle',220,0,0.8,0.12);break;
    case 'bell':tone('sine',660,0,1.2,0.2);break;
  }
}
const TR_DEF=[['Бочка','kick',[0,4,8,12]],['Хлопок','clap',[4,12]],['Шляпа','hat',[0,2,4,6,8,10,12,14]],['Бас','bass',[0,3,6,10]],
  ['Лид','lead',[2,7,11]],['Пэд','pad',[0,8]],['Колокол','bell',[7,15]],['Снейр','snare',[4,12]]];
function defaultMusic(){
  return {bpm:110,tr:TR_DEF.map(([n,k,on])=>({n,k,pan:0,m:false,s:false,st:Array.from({length:16},(_,i)=>on.includes(i)?1:0)}))};
}
function schedStep(ctx,dst,tracks,step,t){
  const anySolo=tracks.some(x=>x.s);
  tracks.forEach(x=>{
    if(!x.st[step]||x.m||(anySolo&&!x.s))return;
    let out=dst;
    if(ctx.createStereoPanner){const p=ctx.createStereoPanner();p.pan.value=x.pan;p.connect(dst);out=p}
    voiceHit(ctx,out,x.k,t);
  });
}

function musicStudio(b,name){
  const root=studioBox(b,'Студия музыки');
  let st=lh('mus',null);
  if(!st||!Array.isArray(st.tr)||st.tr.length!==8)st=defaultMusic();
  const persist=()=>sh('mus',st);
  const stepDur=()=>60/st.bpm/4;
  let ctx=null,mast=null,timer=0,nxt=0,stp=0,on=false;
  const info1=info('Синтез в браузере: 8 дорожек, 16 шагов. M — выключить дорожку, S — solo.');
  const playBtn=btn('▶ Играть',()=>on?stopLive():startLive());
  const cells=[];
  const trackRows=st.tr.map((x,r)=>{
    const steps=[];
    for(let i=0;i<16;i++){
      const c=btn('',()=>{x.st[i]=x.st[i]?0:1;persist();paint()},{class:'h7m-step','aria-label':x.n+', шаг '+(i+1)});
      steps.push(c);cells.push([c,r,i]);
    }
    const mB=btn('M',()=>{x.m=!x.m;persist();paint()},{'aria-pressed':'false',class:'h7m-tg'});
    const sB=btn('S',()=>{x.s=!x.s;persist();paint()},{'aria-pressed':'false',class:'h7m-tg'});
    const pan=mkE('input',{type:'range',min:'-1',max:'1',step:'0.1',value:String(x.pan),'aria-label':'Панорама: '+x.n});
    pan.oninput=()=>{x.pan=+pan.value;persist()};
    return {x,mB,sB,el:mkE('div',{class:'h7m-trk'},[mkE('b',{text:x.n}),mB,sB,pan,mkE('div',{class:'h7m-steps'},steps)])};
  });
  function paint(){
    cells.forEach(([c,r,i])=>{c.classList.toggle('on',!!st.tr[r].st[i]);c.classList.toggle('now',on&&i===stp)});
    trackRows.forEach(({x,mB,sB})=>{
      mB.setAttribute('aria-pressed',String(!!x.m));mB.classList.toggle('on',!!x.m);
      sB.setAttribute('aria-pressed',String(!!x.s));sB.classList.toggle('on',!!x.s);
    });
  }
  function ensure(){
    if(!ctx){
      const AC=window.AudioContext||window.webkitAudioContext;
      if(!AC){info1.textContent='Звук недоступен: браузер не поддерживает Web Audio.';return false}
      ctx=new AC();
    }
    if(!mast){mast=ctx.createGain();mast.gain.value=0.8;mast.connect(ctx.destination)}
    ctx.resume();return true;
  }
  function startLive(){
    if(!ensure())return;
    on=true;stp=0;nxt=ctx.currentTime+0.05;
    playBtn.textContent='■ Стоп';
    timer=setInterval(()=>{
      if(!root.isConnected){stopLive();return}
      while(nxt<ctx.currentTime+0.12){
        schedStep(ctx,mast,st.tr,stp,nxt);
        const idx=stp;
        setTimeout(()=>{stp=idx;paint()},Math.max(0,(nxt-ctx.currentTime)*1000));
        stp=(stp+1)%16;nxt+=stepDur();
      }
    },25);
    paint();
  }
  function stopLive(){
    on=false;clearInterval(timer);timer=0;playBtn.textContent='▶ Играть';paint();
  }
  /* WAV: 4 такта (64 шага) офлайн, 44.1 кГц, стерео; длительность показывается */
  function renderWav(){
    const sr=44100,steps=64,dur=steps*stepDur(),len=Math.ceil((dur+1.5)*sr);
    const OAC=window.OfflineAudioContext||window.webkitOfflineAudioContext;
    if(!OAC){info1.textContent='Экспорт WAV недоступен: браузер не поддерживает офлайн-сведение.';return}
    const oc=new OAC(2,len,sr),m=oc.createGain();m.gain.value=0.8;m.connect(oc.destination);
    for(let i=0;i<steps;i++)schedStep(oc,m,st.tr,i%16,i*stepDur());
    oc.startRendering().then(buf=>{
      const ab=wavEncode([buf.getChannelData(0),buf.getChannelData(1)],sr);
      saveFile('nox-music.wav',ab,'audio/wav');
      info1.textContent='WAV готов: '+buf.duration.toFixed(2)+' с, '+sr+' Гц, стерео, 16 бит.';
    }).catch(()=>{info1.textContent='Сведение WAV не удалось.'});
  }
  const bpm=mkE('input',{type:'range',min:'60',max:'180',value:String(st.bpm),'aria-label':'Темп'});
  const bpmTxt=mkE('span',{text:st.bpm+' BPM'});
  bpm.oninput=()=>{st.bpm=+bpm.value;bpmTxt.textContent=st.bpm+' BPM';persist()};
  root.append(
    bar([playBtn,mkE('label',{},['Темп ',bpm]),bpmTxt,
      btn('Очистить',()=>window.NOXconfirmWipe&&window.NOXconfirmWipe('Музыка',()=>{st.tr.forEach(x=>x.st=x.st.map(()=>0));persist();paint()})),
      btn('Скачать WAV',renderWav)]),
    info1,
    mkE('div',{class:'h7m-mix'},trackRows.map(r=>r.el)),
    holdNote('music.generate','генерация музыки (ACE-Step) на сервере'),
    holdNote('music.podcast','подкаст из документа — нужен сервер и документ'),
    holdNote('стемы','разделение на стемы — нужен сервер')
  );
  root.addEventListener('keydown',e=>{if(e.key===' '&&!/INPUT|BUTTON/.test(e.target.tagName)){e.preventDefault();(on?stopLive():startLive())}});
  paint();
  aiFor(root,name);
  root.dataset.studio='music';
}

/* ========== Данные: CSV, таблица, сводка, проверка, диаграмма на canvas ========== */
const DEF_CSV='Название,Число\nЯнварь,12\nФевраль,19\nМарт,7\nАпрель,\nМай,"14,5"\n';
function dataStudio(b,name){
  const root=studioBox(b,'Студия данных');
  let txt=lh('data.csv',DEF_CSV),col=1,kind='bar';
  const ta=mkE('textarea',{class:'m2-code',spellcheck:'false','aria-label':'Данные CSV',rows:'6'});
  ta.value=txt;
  const sum=mkE('div',{class:'m2-rows'});
  const probs=mkE('div',{class:'m2-rows'});
  const table=mkE('table',{class:'h7m-tbl'});
  const cv=mkE('canvas',{class:'m2-cv',width:'600',height:'300','aria-label':'Диаграмма'});
  const colSel=mkE('select',{'aria-label':'Числовой столбец'});
  const kindSel=mkE('select',{'aria-label':'Тип диаграммы'},[mkE('option',{value:'bar',text:'Столбцы'}),mkE('option',{value:'line',text:'Линия'}),mkE('option',{value:'pie',text:'Круг'})]);
  const info1=info('Первая строка — заголовки. Запятая разделяет поля, кавычки — для полей с запятой.');
  const fileIn=mkE('input',{type:'file',accept:'.csv,text/csv','aria-label':'Открыть CSV'});
  fileIn.onchange=()=>{
    const f=fileIn.files[0];if(!f)return;
    if(f.size>MAX_FILE){info1.textContent='Файл больше 25 МБ отклонён: '+f.name;return}
    f.text().then(tx=>{ta.value=tx;recalc()});
  };
  const get=()=>csvParse(ta.value);
  function recalc(){
    txt=ta.value;sh('data.csv',txt);
    const rows=get();
    const head=rows[0]||[],body=rows.slice(1);
    /* столбец по умолчанию: первый, где больше всего чисел */
    if(col>=head.length||col<1){
      let best=1,bestN=-1;
      for(let j=1;j<head.length;j++){const n=body.filter(r=>!isNaN(toNum(r[j]))).length;if(n>bestN){bestN=n;best=j}}
      col=best;
    }
    colSel.textContent='';
    head.forEach((h,j)=>{if(j>0)colSel.append(mkE('option',{value:String(j),text:h||'столбец '+(j+1),selected:j===col?'selected':null}))});
    colSel.value=String(col);
    const vals=body.map(r=>toNum(r[col]));
    const ok=vals.filter(v=>!isNaN(v));
    const s=ok.reduce((a,v)=>a+v,0);
    sum.textContent='';
    [['Строк',body.length],['Столбцов',head.length],['Сумма',ok.length?s:'нет данных'],
     ['Среднее',ok.length?(s/ok.length).toFixed(2):'нет данных'],['Минимум',ok.length?Math.min(...ok):'нет данных'],['Максимум',ok.length?Math.max(...ok):'нет данных']]
      .forEach(([a,v])=>sum.append(mkE('article',{},[mkE('span',{text:a+': '+v})])));
    /* проверка: число полей, нечисла в выбранном столбце */
    probs.textContent='';
    const bad=[];
    body.forEach((r,i)=>{
      if(r.length!==head.length)bad.push('строка '+(i+2)+': полей '+r.length+', ожидалось '+head.length);
      else if(r[col]!==undefined&&r[col].trim()!==''&&isNaN(toNum(r[col])))bad.push('строка '+(i+2)+': «'+r[col]+'» не число');
      else if(r[col]===undefined||r[col].trim()==='')bad.push('строка '+(i+2)+': пустое значение');
    });
    probs.append(bad.length?info('Проблем: '+bad.length+'. '+bad.slice(0,8).join('; ')):info('Проблем не найдено.'));
    /* таблица: первые 50 строк */
    table.textContent='';
    const thead=mkE('tr',{},head.map(h=>mkE('th',{text:h})));
    table.append(mkE('thead',{},[thead]));
    table.append(mkE('tbody',{},body.slice(0,50).map(r=>mkE('tr',{},head.map((_,j)=>mkE('td',{text:r[j]!==undefined?r[j]:''}))))));
    if(chart)plot(body,vals);else draw(head,body,vals);
  }
  function draw(head,body,vals){
    const g=cv.getContext('2d'),W=cv.width,H=cv.height,pd=30;
    g.clearRect(0,0,W,H);
    const ok=vals.filter(v=>!isNaN(v));
    if(!ok.length){g.fillStyle=cssv('--ink')||'#888';g.fillText('Нет числовых значений',pd,pd);return}
    const mx=Math.max(0,...ok),mn=Math.min(0,...ok),span=(mx-mn)||1;
    const y=v=>H-pd-(v-mn)/span*(H-2*pd);
    const bw=(W-2*pd)/Math.max(1,vals.length),acc=cssv('--acc')||'#e8792b';
    g.strokeStyle=acc;g.fillStyle=acc;g.lineWidth=2;
    g.beginPath();g.moveTo(pd,y(0));g.lineTo(W-pd,y(0));g.stroke();
    if(kind==='bar'){
      vals.forEach((v,i)=>{if(isNaN(v))return;const x=pd+i*bw;g.fillRect(x+bw*0.15,Math.min(y(v),y(0)),bw*0.7,Math.abs(y(v)-y(0)))});
    }else{
      g.beginPath();let first=true;
      vals.forEach((v,i)=>{if(isNaN(v))return;const x=pd+i*bw+bw/2;if(first){g.moveTo(x,y(v));first=false}else g.lineTo(x,y(v))});
      g.stroke();
    }
    g.font='11px system-ui';g.fillStyle=cssv('--ink')||'#888';
    const step=Math.max(1,Math.ceil(60/bw));
    body.forEach((r,i)=>{if(i%step===0)g.fillText(String(r[0]||'').slice(0,8),pd+i*bw,H-8)});
  }
  let chart=null;
  function plot(body,vals){
    const pie=kind==='pie',names=body.map(r=>String(r[0]||''));
    chart.setOption({backgroundColor:'transparent',color:['#ff9d3d','#c2571c','#e9dccb','#8a5a34','#ffc46b'],tooltip:{},grid:{left:40,right:12,top:16,bottom:30},
      xAxis:pie?{show:false}:{type:'category',data:names},yAxis:pie?{show:false}:{type:'value'},
      series:[{type:kind,radius:'68%',data:vals.map((v,i)=>({name:names[i],value:isNaN(v)?null:v}))}]},true);
  }
  if(window.NOXneed)window.NOXneed('echarts/echarts.min.js').then(()=>{
    if(!root.isConnected||!window.echarts)return;
    const box=mkE('div',{class:'h7m-chart',role:'img','aria-label':'Диаграмма'});cv.replaceWith(box);
    chart=window.echarts.init(box,'dark');
    const ro=new ResizeObserver(()=>box.clientWidth&&chart.resize());ro.observe(box);
    if(window.NOXclean)window.NOXclean(()=>{ro.disconnect();chart.dispose()});
    recalc();
  }).catch(()=>{});
  colSel.onchange=()=>{col=+colSel.value;recalc()};
  kindSel.onchange=()=>{kind=kindSel.value;recalc()};
  ta.addEventListener('input',()=>{clearTimeout(ta._t);ta._t=setTimeout(recalc,200)});
  const sortBtn=btn('Сортировать по числу',()=>{
    const rows=get();const head=rows[0]||[],body=rows.slice(1);
    body.sort((a,b)=>{const x=toNum(a[col]),y=toNum(b[col]);return (isNaN(x)?-Infinity:x)-(isNaN(y)?-Infinity:y)});
    ta.value=csvStr([head,...body]);recalc();
  });
  root.append(
    bar([mkE('label',{class:'m2-file'},['Открыть CSV (до 25 МБ)',fileIn]),
      mkE('label',{},['Столбец ',colSel]),mkE('label',{},['Вид ',kindSel]),sortBtn,
      btn('Скачать CSV',()=>saveFile('data.csv',csvStr(get()),'text/csv'))]),
    info1,ta,sum,probs,
    mkE('div',{class:'m2-split half'},[mkE('div',{class:'m2-col'},[cv]),mkE('div',{class:'m2-col h7m-scroll'},[table])]),
    holdNote('диаграммы из сервера','расчёты на сервере NOX пока не подключены; здесь всё считается в браузере')
  );
  recalc();
  aiFor(root,name);
  root.dataset.studio='data';
}

/* ========== 3D: проволочная модель без библиотек, вращение, OBJ ========== */
const SCALE3=110,DIST=7;
function transform3(o){
  const m=MESH[o.t];
  return m.v.map(p=>[p[0]*o.s+o.x,p[1]*o.s+o.y,p[2]*o.s+o.z]);
}
function threeStudio(b,name){
  const root=studioBox(b,'Студия 3D');
  let objs=lh('3d.objs',[{t:'cube',x:0,y:0,z:0,s:1,c:'#e8792b'}]);
  let sel=0,rx=-0.4,ry=0.6,drag=null;
  const cv=mkE('canvas',{class:'m2-cv dark',width:'960',height:'460','aria-label':'Объёмная модель'});
  const list=mkE('select',{'aria-label':'Объект сцены'});
  const info1=info('Тяните по холсту — вращение.');
  let gl=null;
  const matSel=mkE('select',{'aria-label':'Материал объекта'},[['matte','Матовый'],['metal','Металл'],['glass','Стекло'],['wire','Каркас']].map(([v,t])=>mkE('option',{value:v,text:t})));
  matSel.onchange=()=>{if(objs[sel]){objs[sel].m=matSel.value;save();draw()}};
  const view3=(x,y,z)=>{if(gl)gl.view(x,y,z);else{rx=y>1?-1.55:-0.4;ry=0;draw()}};
  const snap=()=>{if(window.NOXdownload)window.NOXdownload('scene.png',gl?gl.png():cv.toDataURL('image/png'))};
  const sl=(label,min,max,step,key)=>{
    const r=mkE('input',{type:'range',min:String(min),max:String(max),step:String(step),'aria-label':label});
    r.oninput=()=>{if(objs[sel]){objs[sel][key]=+r.value;save();draw()}};
    return {r,el:mkE('label',{},[label+' ',r])};
  };
  const sX=sl('X',-3,3,0.1,'x'),sY=sl('Высота',-3,3,0.1,'y'),sS=sl('Размер',0.2,3,0.1,'s');
  const color=mkE('input',{type:'color',value:'#e8792b','aria-label':'Цвет объекта'});
  color.oninput=()=>{if(objs[sel]){objs[sel].c=color.value;save();draw()}};
  function save(){sh('3d.objs',objs)}
  function syncSel(){
    list.textContent='';
    objs.forEach((o,i)=>list.append(mkE('option',{value:String(i),text:(i+1)+'. '+MESH_NAME[o.t],selected:i===sel?'selected':null})));
    list.value=String(sel);
    const o=objs[sel];
    if(o){sX.r.value=o.x;sY.r.value=o.y;sS.r.value=o.s;color.value=o.c;matSel.value=o.m||'matte'}
  }
  list.onchange=()=>{sel=+list.value;syncSel();draw()};
  const add=t=>{objs.push({t,x:0,y:0,z:0,s:1,c:'#e8792b'});sel=objs.length-1;save();syncSel();draw()};
  const del=()=>{if(!objs.length)return;objs.splice(sel,1);sel=Math.max(0,sel-1);save();syncSel();draw()};
  const project=(p)=>{
    let [x,y,z]=p;
    let c=Math.cos(ry),s=Math.sin(ry);
    const x1=x*c+z*s,z1=-x*s+z*c;
    c=Math.cos(rx);s=Math.sin(rx);
    const y1=y*c-z1*s,z2=y*s+z1*c;
    const k=SCALE3*DIST/(z2+DIST);
    return [cv.width/2+x1*k,cv.height/2-y1*k];
  };
  function draw(){
    if(gl){gl.draw();return}
    const g=cv.getContext('2d');
    g.clearRect(0,0,cv.width,cv.height);
    g.lineJoin='round';
    objs.forEach((o,i)=>{
      const w=transform3(o),m=MESH[o.t];
      const pts=w.map(project);
      g.strokeStyle=o.c;g.lineWidth=i===sel?3:1.5;
      edgesOf(m.f).forEach(([a,b])=>{g.beginPath();g.moveTo(pts[a][0],pts[a][1]);g.lineTo(pts[b][0],pts[b][1]);g.stroke()});
    });
  }
  cv.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY};cv.setPointerCapture&&cv.setPointerCapture(e.pointerId)});
  cv.addEventListener('pointermove',e=>{
    if(!drag)return;
    ry+=(e.clientX-drag.x)*0.01;rx+=(e.clientY-drag.y)*0.01;
    drag={x:e.clientX,y:e.clientY};draw();
  });
  const end=()=>{drag=null};
  cv.addEventListener('pointerup',end);cv.addEventListener('pointerleave',end);
  root.append(
    bar([btn('+ Куб',()=>add('cube')),btn('+ Пирамида',()=>add('pyr')),btn('+ Призма',()=>add('prism')),
      btn('Удалить объект',del),color,
      btn('Скачать OBJ',()=>{
        if(!objs.length){info1.textContent='Сцена пуста: добавьте объект.';return}
        const meshes=objs.map((o,i)=>({name:o.t+'_'+(i+1),v:transform3(o),f:MESH[o.t].f}));
        saveFile('scene.obj',objText(meshes),'model/obj');
        info1.textContent='OBJ сохранён: объектов '+objs.length+'.';
      })]),
    info1,list,
    bar([sX.el,sY.el,sS.el]),
    mkE('div',{class:'h7m-3d'},[cv]),
    bar([mkE('label',{},['Материал ',matSel]),btn('Вид спереди',()=>view3(0,0.6,7)),btn('Вид сверху',()=>view3(0,8,0.01)),btn('Снимок PNG',snap)])
  );
  /* полная сцена на three.js (vendor/three): свет, тени, материалы, вращение и щипок (OrbitControls). Без WebGL остаётся проволочный вид */
  Promise.all([import('three'),import('three/addons/controls/OrbitControls.js')]).then(([T,C])=>{
    if(!root.isConnected)return;
    const rn=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
    rn.setPixelRatio(Math.min(2,(window.OPT&&window.OPT.dpr)||devicePixelRatio||1));rn.shadowMap.enabled=true;rn.toneMapping=T.ACESFilmicToneMapping;
    const scene=new T.Scene();scene.background=new T.Color('#14110f');
    const cam=new T.PerspectiveCamera(42,2,.1,100);cam.position.set(3.5,2.8,5);
    scene.add(new T.HemisphereLight('#ffe6c4','#1a120c',1.3));
    const sun=new T.DirectionalLight('#ffcf94',2.6);sun.position.set(4,7,3);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);scene.add(sun);
    const floor=new T.Mesh(new T.PlaneGeometry(30,30),new T.MeshStandardMaterial({color:'#2a211a',roughness:.95}));floor.rotation.x=-Math.PI/2;floor.position.y=-1.6;floor.receiveShadow=true;scene.add(floor);
    const grid=new T.GridHelper(30,30,'#5a4636','#3a2e24');grid.position.y=-1.59;scene.add(grid);
    const group=new T.Group();scene.add(group);
    const el=rn.domElement;el.className='h7m-gl';el.setAttribute('aria-label','Объёмная модель');el.style.touchAction='none';
    cv.replaceWith(el);
    const ctl=new C.OrbitControls(cam,el);ctl.minDistance=2;ctl.maxDistance=20;
    const render=()=>rn.render(scene,cam);ctl.addEventListener('change',render);
    const size=()=>{const w=el.parentElement&&el.parentElement.clientWidth;if(!w)return;const h=Math.round(Math.max(260,Math.min(520,w*.75)));rn.setSize(w,h,false);el.style.width=w+'px';el.style.height=h+'px';cam.aspect=w/h;cam.updateProjectionMatrix();render()};
    const MAT={matte:{roughness:.85,metalness:0},metal:{roughness:.28,metalness:.9},glass:{roughness:.08,metalness:.1,transparent:true,opacity:.45},wire:{wireframe:true}};
    gl={render,view(x,y,z){cam.position.set(x,y,z);ctl.target.set(0,0,0);ctl.update();render()},
      png(){render();return el.toDataURL('image/png')},
      draw(){
        group.traverse(n=>{if(n.geometry)n.geometry.dispose();if(n.material)n.material.dispose()});group.clear();
        objs.forEach((o,i)=>{
          const m=MESH[o.t],w=transform3(o),pos=[];
          const ce=w.reduce((a,p)=>[a[0]+p[0]/w.length,a[1]+p[1]/w.length,a[2]+p[2]/w.length],[0,0,0]);
          m.f.forEach(f=>{for(let k=1;k<f.length-1;k++){
            const t=[w[f[0]],w[f[k]],w[f[k+1]]];
            const u=[0,1,2].map(j=>t[1][j]-t[0][j]),v=[0,1,2].map(j=>t[2][j]-t[0][j]);
            const nr=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
            if([0,1,2].reduce((a,j)=>a+nr[j]*(t[0][j]-ce[j]),0)<0)t.reverse();
            t.forEach(p=>pos.push(...p));
          }});
          const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.computeVertexNormals();
          const mesh=new T.Mesh(geo,new T.MeshStandardMaterial(Object.assign({color:o.c,flatShading:true,side:T.DoubleSide},MAT[o.m]||MAT.matte)));
          mesh.castShadow=true;mesh.receiveShadow=true;group.add(mesh);
          if(i===sel)group.add(new T.LineSegments(new T.EdgesGeometry(geo),new T.LineBasicMaterial({color:'#ffd9a0'})));
        });
        render();
      }};
    info1.textContent='Тяните — вращение, два пальца — масштаб и сдвиг. Сцена three.js считается в браузере.';
    const ro=new ResizeObserver(size);ro.observe(el.parentElement);size();gl.draw();
    if(window.NOXclean)window.NOXclean(()=>{ro.disconnect();ctl.dispose();rn.dispose();rn.forceContextLoss();gl=null});
  }).catch(e=>{console.warn('3D: нет WebGL',e);info1.textContent='WebGL недоступен: показан проволочный вид. Тяните по холсту — вращение.'});
  syncSel();draw();
  aiFor(root,name);
  root.dataset.studio='3d';
}

/* ========== Голос: редактор реплик поверх записи H09 (запись здесь не трогается) ========== */
function voiceEditor(b){
  const box=mkE('div',{class:'h7m'});
  let segs=lh('voi.seg',[{s:0,e:3,t:'Здравствуйте. Это пример речи.'}]);
  const save=()=>sh('voi.seg',segs);
  const info1=info('Реплики со временем. Читает браузер (речь без сервера). Запись микрофона — у студии H09.');
  const list=mkE('div',{class:'m2-rows'});
  const tg=(label,hold)=>{
    const x=btn(label,()=>{
      if(hold){box.append(holdNote(hold.what,hold.why));return}
      on.forEach(o=>o.setAttribute('aria-pressed','false'));x.setAttribute('aria-pressed','true');
    },{'aria-pressed':hold?'false':'true'});
    return x;
  };
  const on=[];
  const tOrig=tg('Субтитры: оригинал');on.push(tOrig);
  const tES=tg('Субтитры ES',{what:'субтитры ES',why:'перевод и распознавание на сервере'});on.push(tES);
  const tRU=tg('Перевод RU',{what:'перевод RU',why:'нужен сервер перевода'});on.push(tRU);
  const tDub=tg('Дубляж RU',{what:'дубляж RU',why:'дубляж на сервере; XTTS не подключается (некоммерческая лицензия)'});on.push(tDub);
  tOrig.setAttribute('aria-pressed','true');
  function draw(){
    list.textContent='';
    segs.forEach((c,i)=>{
      const s=mkE('input',{type:'number',min:'0',step:'0.5',value:String(c.s),'aria-label':'Начало, с'});
      const e=mkE('input',{type:'number',min:'0',step:'0.5',value:String(c.e),'aria-label':'Конец, с'});
      const t=mkE('input',{value:c.t,'aria-label':'Текст реплики'});
      const upd=()=>{c.s=+s.value;c.e=+e.value;c.t=t.value;save();bad.textContent=segs.some(x=>!(x.e>x.s))?'Есть реплики, где конец не позже начала.':''};
      s.oninput=upd;e.oninput=upd;t.oninput=upd;
      list.append(mkE('div',{class:'h7m-item'},[s,e,t,
        btn('Читать',()=>speak(c.t)),
        btn('Удалить',()=>{segs.splice(i,1);save();draw()})]));
    });
  }
  const bad=mkE('p',{class:'m2-n',role:'status'});
  const add=btn('Добавить реплику',()=>{const last=segs.length?segs[segs.length-1].e:0;segs.push({s:last,e:last+2,t:'Новая реплика'});save();draw()});
  function speak(text){
    if(!('speechSynthesis' in window)){info1.textContent='Чтение вслух недоступно в этом браузере.';return}
    const u=new SpeechSynthesisUtterance(text);u.lang='ru-RU';speechSynthesis.speak(u);
  }
  const readAll=btn('Читать все по порядку',()=>{if(!('speechSynthesis' in window)){info1.textContent='Чтение вслух недоступно в этом браузере.';return}speechSynthesis.cancel();segs.forEach(c=>speak(c.t))});
  const sub=mkE('input',{type:'file',accept:'.srt,.vtt,text/vtt','aria-label':'Загрузить VTT или SRT'});
  sub.onchange=()=>{const f=sub.files[0];if(!f)return;readSubsFile(f,subs=>{segs=subs.map(c=>({s:c.s,e:c.e,t:c.t}));save();draw()},m=>{info1.textContent=m})};
  box.append(
    bar([tOrig,tES,tRU,tDub]),
    info1,
    bar([add,readAll,btn('Скачать VTT',()=>saveFile('voice.vtt',toVTT(segs.slice().sort((a,b)=>a.s-b.s)),'text/vtt')),
      btn('Скачать SRT',()=>saveFile('voice.srt',toSRT(segs.slice().sort((a,b)=>a.s-b.s)),'application/x-subrip')),
      mkE('label',{class:'m2-file'},['Загрузить VTT или SRT (до 25 МБ)',sub])]),
    list,bad
  );
  draw();
  return box;
}

/* ---------- подключение: новые студии заменяют прежние; Голос дополняется редактором ---------- */
S['Видео']=videoStudio;
S['Музыка']=musicStudio;
S['Данные']=dataStudio;
S['3D']=threeStudio;
const oldVoice=S['Голос'];
S['Голос']=(b,n)=>{
  if(typeof oldVoice==='function')oldVoice(b,n);
  const ed=voiceEditor(b);
  b.append(ed);
  aiFor(ed,n);
};
})();
