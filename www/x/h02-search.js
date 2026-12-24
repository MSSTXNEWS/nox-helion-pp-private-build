/* H02. Поиск Ctrl+K по реестру (R1-NAV-02, R2-NAV-04, R3-022). MiniSearch из vendor/minisearch (поставит H01); без него — запасной поиск по подстроке. */
(()=>{
const W=window,X=W.NOXx;
const low=s=>String(s||'').toLowerCase().replace(/ё/g,'е');
const EN="qwertyuiop[]asdfghjkl;'zxcvbnm,.",RU="йцукенгшщзхъфывапролджэячсмитьбю";
/* неверная раскладка: ghbdtn ↔ привет */
const swap=t=>[...t].map(c=>{let i=EN.indexOf(c);if(i>=0)return RU[i];i=RU.indexOf(c);return i>=0?EN[i]:c}).join('');
/* транслит латиницей: pogoda → погода */
const DIG=[['shch','щ'],['sch','щ'],['sh','ш'],['ch','ч'],['zh','ж'],['ya','я'],['yu','ю'],['yo','ё'],['ts','ц'],['kh','х']];
const ONE={a:'а',b:'б',v:'в',g:'г',d:'д',e:'е',z:'з',i:'и',j:'й',k:'к',l:'л',m:'м',n:'н',o:'о',p:'п',r:'р',s:'с',t:'т',u:'у',f:'ф',h:'х',c:'ц',y:'ы',w:'в',q:'к',x:'кс'};
function translit(t){let o='',i=0;outer:while(i<t.length){for(const[l,r]of DIG){if(t.startsWith(l,i)){o+=r;i+=l.length;continue outer}}const c=t[i];o+=ONE[c]??c;i++}return o}
/* синонимы: короткий словарь, только русские и английские названия функций */
const SYN={'погода':['weather','прогноз'],'курсы':['курс','валюта','fx','rates'],'новости':['news'],'настройки':['settings','параметры','профиль'],'студии':['studio','studios'],'роли':['role','roles'],'голос':['voice','речь'],'музыка':['music','звук','аудио'],'поиск':['search','найти'],'календарь':['calendar','расписание'],'стоп':['stop','остановить'],'заметки':['notes','заметка'],'память':['memory'],'задачи':['tasks','todo'],'миры':['worlds']};
const synFor=q=>{const out=[];Object.entries(SYN).forEach(([k,v])=>{if(k===q||v.includes(q))out.push(k,...v)});return out};
/* Опасные слова: из поиска не запускаются (CAN-STD-102) */
const DANGER=/удал|очист|стер|сброс|wipe|reset|delete|format|форматир|уничтож|всё\s*сразу|все\s*сразу/i;
let ms=null,built=false,docs=[];

function entries(){return X.searchable().map(a=>({id:a.id,title:a.title,class:a.class,aliases:a.aliases.join(' '),route:a.route,run:a.run,holdReason:a.holdReason,state:a.state}))}
/* Построить индекс (вызывается при открытии поиска, сбрасывается после смены разметки) */
function build(){
  docs=entries();built=true;ms=null;
  if(W.MiniSearch){
    try{
      ms=new W.MiniSearch({fields:['title','aliases','class'],storeFields:['id'],
        searchOptions:{fuzzy:0.2,prefix:true,boost:{title:2}},
        processTerm:t=>low(t)});
      ms.addAll(docs.map(d=>({id:d.id,title:low(d.title),aliases:low(d.aliases),class:low(d.class)})));
    }catch(e){ms=null}
  }
}
function reset(){built=false;ms=null}
/* Один запрос: варианты — как введено, по раскладке, транслит, синонимы */
function variants(raw){
  const q=low(raw.trim());if(!q)return[];
  const set=new Set([q,low(swap(q)),translit(q)]);
  set.forEach(v=>synFor(v).forEach(s=>set.add(s)));
  return[...set].filter(Boolean);
}
function query(raw,kind){
  if(!built)build();
  let q=String(raw||'').trim();
  let k='';
  if(q[0]==='@'){k='роли';q=q.slice(1)}else if(q[0]==='/'){k='команды';q=q.slice(1)}
  if(kind)k=kind;
  if(!q.trim())return docs.filter(d=>!k||d.class===k).slice(0,14);
  const found=new Map();
  for(const v of variants(q)){
    if(ms){ms.search(v,{}).forEach(r=>{const d=docs.find(x=>x.id===r.id);if(d)found.set(d.id,d)})}
    else docs.forEach(d=>{if(low(d.title).includes(v)||low(d.aliases).includes(v)||low(d.class).includes(v))found.set(d.id,d)});
  }
  let out=[...found.values()].filter(d=>!k||d.class===k);
  const ql=low(q);
  out.sort((a,b)=>(low(b.title).startsWith(ql)-low(a.title).startsWith(ql)));
  return out.slice(0,k?40:14);
}
/* Запасной вариант «передать как команду» разрешён, только если текст не опасный */
const fallbackAllowed=raw=>!DANGER.test(String(raw||''));
X.search={query,reset,build,fallbackAllowed,isDanger:raw=>DANGER.test(String(raw||'')),translit,swap,variants};
})();
