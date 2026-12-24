/* H07 · студии «Игры», «Сайты», «Мобильные приложения»: шаблоны, галерея, кнопка ИИ.
   Владелец файла: H07. Подключается после more.js и rdy.js (rdy.js владеет Сайты и Мобильные: их функции здесь
   не меняются, а дополняются блоком ИИ). Текст пользователя вставляется только через textContent.
   Все данные — настоящие: уровни проверяются поиском пути в самой студии; ИИ без шины показывает причину. */
(()=>{
'use strict';
const S=window.NOXSTUDIO;
if(!S)return;

/* ---------- мелкие помощники DOM (без innerHTML) ---------- */
function mk(tag,props,kids){
  const n=document.createElement(tag);
  for(const k in (props||{})){
    const v=props[k];
    if(k==='text')n.textContent=v;
    else if(k==='class')n.className=v;
    else if(k==='on')for(const ev in v)n.addEventListener(ev,v[ev]);
    else if(k==='disabled'||k==='hidden'){n[k]=!!v}
    else n.setAttribute(k,v);
  }
  (kids||[]).forEach(c=>n.append(c));
  return n;
}
function loadH7(k,d){try{const v=JSON.parse(localStorage.getItem('nox.h7.'+k));return v==null?d:v}catch(e){return d}}
function saveH7(k,v){try{localStorage.setItem('nox.h7.'+k,JSON.stringify(v))}catch(e){}}

/* ---------- кнопка ИИ: только через шину NOXbus, без ключей и без обходов ---------- */
function aiBox(parent,studio,ctx){
  const ta=mk('textarea',{'aria-label':'Запрос к ИИ',placeholder:'Что сделать? Например: сделать уровень сложнее',rows:'2'});
  const go=mk('button',{type:'button',text:'Спросить ИИ'});
  const out=mk('pre',{class:'h7-out',role:'status','aria-live':'polite'});
  const box=mk('div',{class:'h7-ai'},[mk('p',{class:'m2-n',text:'ИИ отвечает через сервер NOX. Без подключения сервера кнопка сообщит причину.'}),ta,go,out]);
  parent.append(box);
  go.onclick=()=>{
    const text=ta.value.trim();
    if(!text){out.textContent='Напишите запрос.';return}
    const bus=window.NOXbus;
    if(!bus||typeof bus.turn!=='function'||typeof bus.can!=='function'){
      out.textContent='ИИ не подключён: шина NOX не загружена на этой странице.';return;
    }
    const c=bus.can('chat.turn');
    if(!c||c.state!=='ok'){
      out.textContent='ИИ недоступен: '+((c&&c.reason)||'сервер не подтвердил функцию')+'.';return;
    }
    const content=text+(ctx?'\n\n'+ctx():'');
    out.textContent='';go.disabled=true;
    let r;
    try{
      r=bus.turn({conversationId:'studio-'+studio,messages:[{role:'user',content}],context:{page:'studio',studio_id:studio}},f=>{
        if(f&&f.type==='text'&&typeof f.delta==='string')out.textContent+=f.delta;
      });
    }catch(e){go.disabled=false;out.textContent='Не удалось отправить запрос.';return}
    r.done.then(env=>{
      go.disabled=false;
      if(!env||env.state!=='ok')out.textContent=(out.textContent?out.textContent+'\n':'')+((env&&env.reason)||'Ответа нет.');
    });
  };
  return box;
}

/* ========== Игры: 6 уровней, галерея, проверка пути, ИИ ========== */
const W=12,H=7,N=W*H;
/* '#' стена, 'E' выход, '.' пусто; старт всегда в левом верхнем углу. Уровни сгенерированы детерминированно
   (поиск в глубину по решётке, фиксированные зерна) и проверены поиском пути: каждый имеет путь до выхода. */
const GAME_LEVELS=[
  {n:'Уровень 1',rows:['.#..........','.###.#####.#','.....#E#...#','#####..#.###','.......#...#','.#.#####.#.#','.#.........#']},
  {n:'Уровень 2',rows:['.#.......#.#','.#.#.#...#.#','.#.#...#...#','.#.##.####.#','.#.#.....#.#','.#.#...###.#','...#......E#']},
  {n:'Уровень 3',rows:['.#.........#','.###.#..##..','.#...#.....#','.#..######.#','...#.......#','####.#######','..........E#']},
  {n:'Уровень 4',rows:['.#.....#...#','.###.#.###..','.....#...#.#','########.#.#','..E#...#...#','.##....#....','.....#.....#']},
  {n:'Уровень 5',rows:['.#.#.......#','.#.#.#####.#','.#.#...#...#','.#...###.#.#','.#...#...#E#','.#.###.#.#.#','.......#...#']},
  {n:'Уровень 6',rows:['...#.......#','##.###.###.#','.#...#...#E#','.###.#.#.#.#','...#.....#.#','.#.#.#.#.#.#','.#.....#...#']}
];
const codesOf=rows=>rows.join('').split('').map(c=>c==='#'?1:c==='E'?2:0);
/* кратчайший путь от старта до выхода; -1, если выхода нет */
function pathSteps(g){
  const e=g.indexOf(2);if(e<0)return -2;
  const dist=new Array(N).fill(-1);dist[0]=0;const q=[0];
  for(let qi=0;qi<q.length;qi++){
    const i=q[qi],x=i%W,y=(i/W)|0;
    for(const[dx,dy] of[[1,0],[-1,0],[0,1],[0,-1]]){
      const nx=x+dx,ny=y+dy;if(nx<0||ny<0||nx>=W||ny>=H)continue;
      const j=ny*W+nx;if(dist[j]>=0||g[j]===1)continue;
      dist[j]=dist[i]+1;q.push(j);
    }
  }
  return dist[e];
}
function gameStudio(b,name){
  const st=loadH7('game',null);
  let t=st&&typeof st.t==='number'&&GAME_LEVELS[st.t]?st.t:0;
  let g=st&&Array.isArray(st.g)&&st.g.length===N?st.g.slice():codesOf(GAME_LEVELS[t].rows);
  let mode='edit',tool=1,pos=0,moves=0;
  const keep=()=>saveH7('game',{t,g});

  const gallery=mk('div',{class:'h7-strip',role:'group','aria-label':'Галерея уровней'});
  GAME_LEVELS.forEach((L,i)=>{
    const prev=mk('span',{class:'h7-mini','aria-hidden':'true'},L.rows.join('').split('').map(c=>mk('i',{class:c==='#'?'w':c==='E'?'x':''})));
    gallery.append(mk('button',{type:'button','data-tpl':i,class:i===t?'on':'','aria-label':L.n},[mk('b',{text:L.n}),prev]));
  });
  const tools=mk('div',{class:'h7-tools'},[
    mk('button',{type:'button','data-t':'1',class:'on',text:'Стена'}),
    mk('button',{type:'button','data-t':'2',text:'Выход'}),
    mk('button',{type:'button','data-t':'0',text:'Ластик'}),
    mk('button',{type:'button','data-a':'play',text:'▶ Играть'}),
    mk('button',{type:'button','data-a':'check',text:'Проверить путь'}),
    mk('button',{type:'button','data-a':'reset',text:'Сбросить уровень'})
  ]);
  const grid=mk('div',{class:'m2-grid',tabindex:'0','aria-label':'Уровень, 12 на 7 клеток',style:'--w:'+W});
  const status=mk('p',{class:'m2-n',role:'status','aria-live':'polite'});
  const hint=mk('p',{class:'m2-n',text:'Режим «Править»: нажмите клетку, чтобы поставить стену, выход или стереть. Старт — левый верхний угол. В игре стрелки или кнопки.'});
  const moveBar=mk('div',{class:'m2-bar'},[
    mk('button',{type:'button','data-mv':-1,text:'←'}),
    mk('button',{type:'button','data-mv':-W,text:'↑'}),
    mk('button',{type:'button','data-mv':W,text:'↓'}),
    mk('button',{type:'button','data-mv':1,text:'→'})
  ]);
  b.textContent='';
  b.append(gallery,tools,grid,moveBar,status,hint);

  const cellName=v=>v===1?'стена':v===2?'выход':'пусто';
  function draw(){
    grid.textContent='';
    for(let i=0;i<N;i++){
      const v=g[i];
      const label='клетка '+(i+1)+', '+cellName(v)+(mode==='play'&&i===pos?', вы здесь':'');
      grid.append(mk('button',{type:'button','data-i':i,class:'v'+v+(mode==='play'&&i===pos?' me':''),'aria-label':label}));
    }
    qa(gallery,'button').forEach((x,i)=>x.classList.toggle('on',i===t));
    qa(tools,'[data-t]').forEach(x=>x.classList.toggle('on',+x.dataset.t===tool));
    tools.querySelector('[data-a="play"]').textContent=mode==='play'?'■ Править':'▶ Играть';
  }
  function qa(root,sel){return[...root.querySelectorAll(sel)]}
  function check(){
    const s=pathSteps(g);
    if(s===-2)return{ok:false,text:'Выход не поставлен: отметьте клетку инструментом «Выход».'};
    if(s<0)return{ok:false,text:'Пути до выхода нет: уберите стену или поставьте выход в другом месте.'};
    return{ok:true,text:'Путь до выхода есть: '+s+' шагов по кратчайшей дороге.'};
  }
  function move(d){
    if(mode!=='play')return;
    const n=pos+d;
    if(n<0||n>=N)return;
    if(Math.abs(d)===1&&Math.floor(n/W)!==Math.floor(pos/W))return;
    if(g[n]===1)return;
    pos=n;moves++;
    if(g[n]===2){mode='edit';status.textContent='Выход найден за '+moves+' шагов.';pos=0;moves=0;}
    draw();
  }
  function setLevel(i){
    t=i;g=codesOf(GAME_LEVELS[i].rows);mode='edit';pos=0;moves=0;keep();
    status.textContent='Открыт '+GAME_LEVELS[i].n+'.';draw();
  }
  gallery.onclick=e=>{const x=e.target.closest('[data-tpl]');if(!x)return;setLevel(+x.dataset.tpl)};
  tools.onclick=e=>{
    const x=e.target.closest('button');if(!x)return;
    if(x.dataset.t){tool=+x.dataset.t;status.textContent='';draw();return}
    if(x.dataset.a==='play'){
      if(mode==='play'){mode='edit';pos=0;moves=0;status.textContent='';draw();return}
      const c=check();
      if(!c.ok){status.textContent=c.text;return}
      mode='play';pos=0;moves=0;status.textContent='Стрелки или кнопки. Путь: '+c.text;draw();grid.focus();return;
    }
    if(x.dataset.a==='check'){status.textContent=check().text;return}
    if(x.dataset.a==='reset'){
      if(!window.NOXconfirm){status.textContent='Сброс недоступен: нет окна подтверждения.';return}
      window.NOXconfirm({what:'Сбросить уровень «'+GAME_LEVELS[t].n+'» к исходному',where:'только этот браузер',risk:'ваши правки в этом уровне пропадут',undo:'отменить нельзя',
        run:()=>{g=codesOf(GAME_LEVELS[t].rows);mode='edit';pos=0;moves=0;keep();status.textContent='Уровень сброшен.';draw()},
        no:()=>{status.textContent='Сброс отменён.'}});
    }
  };
  grid.onclick=e=>{
    const x=e.target.closest('[data-i]');if(!x||mode!=='edit')return;
    const i=+x.dataset.i;if(i===0)return;
    if(tool===2)g=g.map(v=>v===2?0:v);
    g[i]=tool;keep();status.textContent='';draw();
  };
  grid.onkeydown=e=>{
    const d={ArrowLeft:-1,ArrowRight:1,ArrowUp:-W,ArrowDown:W}[e.key];
    if(d&&mode==='play'){e.preventDefault();move(d)}
  };
  moveBar.onclick=e=>{const x=e.target.closest('[data-mv]');if(x)move(+x.dataset.mv)};

  draw();
  aiBox(b,'Игры',()=>'Уровень '+(t+1)+' (# стена, E выход, старт в левом верхнем углу, строки по 12 клеток):\n'+rowsText());
  function rowsText(){const a=[];for(let y=0;y<H;y++){let s='';for(let x=0;x<W;x++){const v=g[y*W+x];s+=v===1?'#':v===2?'E':'.'}a.push(s)}return a.join('\n')}
}

/* ========== Мини-приложения: шахматы (правила chess.js из vendor) и крестики-нолики ========== */
function miniTabs(b,name){
  const lvl=mk('div',{}),other=mk('div',{style:'display:grid;gap:10px'});other.hidden=true;
  const T=[['lvl','Уровни'],['chess','Шахматы'],['xo','Крестики-нолики']];
  const tabs=mk('div',{class:'h7-tabs',role:'tablist','aria-label':'Мини-приложения'},T.map(([k,n],i)=>mk('button',{type:'button',role:'tab','data-g':k,'aria-selected':i?'false':'true',text:n})));
  b.textContent='';b.append(tabs,lvl,other);
  gameStudio(lvl,name);
  tabs.onclick=e=>{const x=e.target.closest('[data-g]');if(!x)return;e.stopPropagation();
    [...tabs.children].forEach(c=>c.setAttribute('aria-selected',String(c===x)));
    lvl.hidden=x.dataset.g!=='lvl';other.hidden=!lvl.hidden;other.textContent='';
    if(x.dataset.g==='chess')chessApp(other);if(x.dataset.g==='xo')xoApp(other)};
}
function chessApp(root){
  const note=mk('p',{class:'m2-n',role:'status',text:'Загрузка правил…'});root.append(note);
  import(new URL('vendor/chess/chess.js',document.baseURI).href).then(({Chess})=>{
    const game=new Chess();try{const p=localStorage.getItem('nox.h7.chess');if(p)game.loadPgn(p)}catch(e){}
    const G={k:'♚',q:'♛',r:'♜',b:'♝',n:'♞',p:'♟'};let from=null;
    const board=mk('div',{class:'h7-board chess',role:'grid','aria-label':'Шахматная доска'});
    const bar=mk('div',{class:'m2-bar'},[mk('button',{type:'button','data-c':'undo',text:'Отменить ход'}),mk('button',{type:'button','data-c':'new',text:'Новая партия'}),mk('button',{type:'button','data-c':'pgn',text:'Скачать PGN'})]);
    root.textContent='';root.append(note,board,bar);
    const keep=()=>{try{localStorage.setItem('nox.h7.chess',game.pgn())}catch(e){}};
    function draw(){
      board.textContent='';const to=from?game.moves({square:from,verbose:true}).map(m=>m.to):[];
      game.board().forEach((row,r)=>row.forEach((c,f)=>{const sq='abcdefgh'[f]+(8-r);
        const x=mk('button',{type:'button','data-sq':sq,class:((r+f)%2?'d':'')+(sq===from?' on':'')+(to.includes(sq)?' to':''),'aria-label':sq+(c?' '+(c.color==='w'?'белые ':'чёрные ')+c.type:''),text:c?G[c.type]+'\uFE0E':''});
        if(c)x.style.color=c.color==='w'?'#fff':'#14100d';if(c&&c.color==='w')x.style.textShadow='0 0 3px #000';board.append(x)}));
      const side=game.turn()==='w'?'белые':'чёрные';
      note.textContent=game.isCheckmate()?'Мат. Победили '+(game.turn()==='w'?'чёрные':'белые')+'.':game.isDraw()?'Ничья.':'Ход: '+side+(game.isCheck()?' · шах':'')+'. Два игрока на одном устройстве.';
    }
    board.onclick=e=>{e.stopPropagation();const x=e.target.closest('[data-sq]');if(!x)return;const sq=x.dataset.sq;
      if(from){try{game.move({from,to:sq,promotion:'q'});from=null;keep();draw();return}catch(err){}}
      const p=game.get(sq);from=p&&p.color===game.turn()?sq:null;draw()};
    bar.onclick=e=>{e.stopPropagation();const k=e.target.closest('button')?.dataset.c;if(!k)return;
      if(k==='undo')game.undo();if(k==='new'){game.reset()}from=null;
      if(k==='pgn'&&window.NOXdownload)window.NOXdownload('partiya.pgn','data:text/plain;charset=utf-8,'+encodeURIComponent(game.pgn()));keep();draw()};
    draw();
  }).catch(()=>{note.textContent='Нет данных: правила шахмат не загрузились.'});
}
function xoApp(root){
  const L=[[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];let a=Array(9).fill('');
  const win=s=>{for(const [x,y,z] of L)if(s[x]&&s[x]===s[y]&&s[x]===s[z])return s[x];return s.every(Boolean)?'=':''};
  const best=(s,me)=>{const w=win(s);if(w)return{v:w==='='?0:w==='O'?1:-1};let r=null;
    for(let i=0;i<9;i++)if(!s[i]){s[i]=me;const v=best(s,me==='O'?'X':'O').v;s[i]='';if(!r||(me==='O'?v>r.v:v<r.v))r={v,i}}return r};
  const note=mk('p',{class:'m2-n',role:'status'}),board=mk('div',{class:'h7-board xo'}),re=mk('button',{type:'button',text:'Новая игра'});
  root.append(note,board,mk('div',{class:'m2-bar'},[re]));
  const draw=()=>{board.textContent='';a.forEach((v,i)=>board.append(mk('button',{type:'button','data-i':i,'aria-label':'клетка '+(i+1)+' '+v,text:v})));const w=win(a);note.textContent=w?(w==='='?'Ничья.':w==='X'?'Вы победили.':'Победил браузер.'):'Ваш ход: крестики. Соперник — перебор вариантов в браузере.'};
  board.onclick=e=>{e.stopPropagation();const x=e.target.closest('[data-i]');if(!x)return;const i=+x.dataset.i;if(a[i]||win(a))return;a[i]='X';if(!win(a))a[best(a,'O').i]='O';draw()};
  re.onclick=e=>{e.stopPropagation();a=Array(9).fill('');draw()};draw();
}
S['Игры']=miniTabs;

/* ========== Сайты и Мобильные приложения: блок ИИ поверх функций rdy.js ========== */
function addAiOnce(b,name){
  const add=()=>{
    if(b.querySelector(':scope>.h7-ai'))return true;
    if(!b.querySelector(':scope>.m2-bar'))return false;
    aiBox(b,name,null);return true;
  };
  if(add())return;
  const mo=new MutationObserver(()=>{if(add())mo.disconnect()});
  mo.observe(b,{childList:true});
}
['Сайты','Мобильные приложения'].forEach(name=>{
  const old=S[name];
  if(typeof old!=='function')return;
  S[name]=(b,n)=>{old(b,n);addAiOnce(b,name)};
});

/* открытые студии Видео, Музыка, Данные, 3D, Голос: отдельный файл, подгружается сюда же */
window.NOXh7={aiBox};
if(!window.NOXh7media&&!document.querySelector('script[data-h7-media]')){
  const sc=document.createElement('script');
  sc.src='x/h07-media.js?v=1';sc.dataset.h7Media='1';
  document.head.append(sc);
}
})();
