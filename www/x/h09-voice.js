/* H09 · Голос: NOXx.voice = {listen, dictate, speak, stop, bindPTT, setLang, lang, voices}.
   Правила:
   - микрофон только после согласия NOXx.consent('mic') и только пока идёт запись; индикатор — NOXx.led;
   - STOP останавливает запись, отпускает треки (track.stop) и перестаёт воспроизводить речь;
   - при уходе во вкладку, блокировке или смене аудиоустройства всё останавливается;
   - распознавание и синтез — только через NOXbus (voice.stt, voice.normalize, voice.tts, voice.status);
   - голос браузера (speechSynthesis / webkitSpeechRecognition) НЕ подменяет сервер; если сервер не ответил — HOLD с причиной;
   - Smart Turn выключен; конец фразы определяет VAD (порог в настройках).
   Библиотеки: vendor/ort (onnxruntime-web), vendor/vad (@ricky0123/vad-web). Пути задаёт H01 в vendor/VERSIONS.md. */
(()=>{
'use strict';
const VENDOR={ort:'onnx/ort.wasm.min.js',vad:'vad/bundle.min.js'};   /* пути относительно vendor/ — проверить после распаковки H01 */
const LANG_KEY='nox.voice.lang',THR_KEY='nox.voice.vadThreshold';
let lang=(()=>{try{return localStorage.getItem(LANG_KEY)||'ru'}catch(e){return'ru'}})();
const threshold=()=>{try{const v=+localStorage.getItem(THR_KEY);return v>0&&v<1?v:0.5}catch(e){return 0.5}};
const setThreshold=v=>{try{localStorage.setItem(THR_KEY,String(v))}catch(e){}};

let rec=null,chunks=[],recStream=null,cancelFlag=false,vadObj=null,audio=null,activeKinds=new Set();
const busy=()=>!!(rec||vadObj||audio);
const hold=reason=>({state:'hold',data:null,reason,source:null,ts:Date.now()});

const consentOK=async()=>{const c=window.NOXx?.consent;return c?await c('mic'):false};
const led=(k,on)=>{const l=window.NOXx?.led;if(!l)return;on?l.on(k):l.off(k)};

/* WAV 16 бит моно из Float32 (для VAD-фразы) */
function wav(f32,sr){const b=new DataView(new ArrayBuffer(44+f32.length*2));const w=(o,s)=>{for(let i=0;i<s.length;i++)b.setUint8(o+i,s.charCodeAt(i))};
 w(0,'RIFF');b.setUint32(4,36+f32.length*2,true);w(8,'WAVE');w(12,'fmt ');b.setUint32(16,16,true);b.setUint16(20,1,true);b.setUint16(22,1,true);
 b.setUint32(24,sr,true);b.setUint32(28,sr*2,true);b.setUint16(32,2,true);b.setUint16(34,16,true);w(36,'data');b.setUint32(40,f32.length*2,true);
 for(let i=0;i<f32.length;i++){const s=Math.max(-1,Math.min(1,f32[i]));b.setInt16(44+i*2,s<0?s*0x8000:s*0x7fff,true)}
 return new Blob([b],{type:'audio/wav'})}

/* загрузка фрагмента на распознавание через шину */
async function stt(blob,name){if(!window.NOXbus)return hold('Шина не подключена: распознавание недоступно');
 const file=new File([blob],name,{type:blob.type});
 return NOXbus.upload('voice.stt',file,{lang},()=>{})}

/* PTT: зажать — писать, отпустить — отправить, свайп влево больше 80 px — отмена без отправки */
function bindPTT(btn,{onResult,onState}={}){
 let x0=0,hint=null;
 const set=s=>{onState&&onState(s);btn.dataset.voice=s};
 btn.addEventListener('pointerdown',async e=>{
  if(rec)return;e.preventDefault();
  if(!(await consentOK())){set('no-consent');return}
  try{recStream=await navigator.mediaDevices.getUserMedia({audio:true})}catch(err){set('error');return}
  chunks=[];cancelFlag=false;x0=e.clientX;
  rec=new MediaRecorder(recStream);rec.ondataavailable=ev=>{if(ev.data&&ev.data.size)chunks.push(ev.data)};
  rec.start();led('mic',true);set('recording');
  hint=document.createElement('span');hint.className='h9-hint';hint.textContent='← влево — отмена';btn.after(hint);
  btn.setPointerCapture?.(e.pointerId);
 });
 btn.addEventListener('pointermove',e=>{if(!rec)return;const dx=e.clientX-x0;cancelFlag=dx<-80;if(hint)hint.textContent=cancelFlag?'Отпустите — отмена':'← влево — отмена';btn.dataset.cancel=cancelFlag?'1':''});
 const end=async()=>{if(!rec)return;const r=rec;rec=null;await new Promise(res=>{r.onstop=res;try{r.stop()}catch(e){res()}});
  releaseStream();led('mic',false);hint&&hint.remove();hint=null;
  if(cancelFlag){set('cancelled');chunks=[];btn.dataset.cancel='';return}
  const blob=new Blob(chunks,{type:r.mimeType||'audio/webm'});chunks=[];set('sending');
  const res=await stt(blob,'ptt.webm');set('idle');
  if(res.state==='ok'&&res.data?.text)onResult&&onResult(res.data.text,res);else onResult&&onResult(null,res)};
 btn.addEventListener('pointerup',end);btn.addEventListener('pointercancel',()=>{cancelFlag=true;end()});
 return()=>{btn.replaceWith(btn.cloneNode(true))};
}
function releaseStream(){if(recStream){recStream.getTracks().forEach(t=>t.stop());recStream=null}}

/* Слушать (hands-free): VAD ловит конец фразы, каждая фраза уходит на распознавание */
async function listen({onText}={}){
 if(!(await consentOK()))return{state:'no-data',data:null,reason:'Нет согласия на микрофон',source:null,ts:Date.now()};
 if(vadObj)return{state:'ok',data:{already:true},reason:null,source:null,ts:Date.now()};
 try{await window.NOXneed(VENDOR.ort,VENDOR.vad)}catch(e){return{state:'error',data:null,reason:'Файлы распознавания речи не загрузились',source:null,ts:Date.now()}}
 if(!window.vad?.MicVAD)return{state:'error',data:null,reason:'vad-web не найден после загрузки',source:null,ts:Date.now()};
 vadObj=await window.vad.MicVAD.new({
  positiveSpeechThreshold:threshold(),negativeSpeechThreshold:Math.max(0.1,threshold()-0.15),
  baseAssetPath:new URL('vendor/vad/',location.href).href,onnxWASMBasePath:new URL('vendor/onnx/',location.href).href,
  onSpeechStart:()=>{stopSpeaking()},                   /* барж-ин: речь пользователя останавливает ответ */
  onSpeechEnd:async f32=>{const blob=wav(f32,16000);const r=await stt(blob,'phrase.wav');onText&&onText(r.state==='ok'&&r.data?.text?r.data.text:null,r)}});
 vadObj.start();led('mic',true);return{state:'ok',data:{listening:true},reason:null,source:'vad-web',ts:Date.now()}}
function stopListening(){if(vadObj){try{vadObj.destroy()}catch(e){}vadObj=null}led('mic',false)}

/* dictateButton: кнопка «Говорить» — одна фраза по удержанию, распознанный текст дописывается в поле */
function dictateButton(fieldEl){const b=document.createElement('button');b.type='button';b.textContent='Говорить';
 bindPTT(b,{onResult:t=>{if(t&&fieldEl)fieldEl.value=(fieldEl.value?fieldEl.value+' ':'')+t}});return b}

/* speak: нормализация чисел и ударений на сервере, затем синтез на сервере; без речи браузера */
async function speak(text){
 if(!window.NOXbus)return hold('Шина не подключена: синтез речи недоступен');
 const n=await NOXbus.call('voice.normalize',{text,lang},{timeout:6000});
 const payload=n.state==='ok'&&n.data?.text?n.data.text:text;
 const t=await NOXbus.call('voice.tts',{text:payload,lang,voice:voiceChoice()},{timeout:15000});
 if(t.state!=='ok'||!(t.data?.url||t.data?.audio_url))return t.state==='ok'?{...t,state:'no-data',reason:'Сервер не вернул аудио'}:t;
 stopSpeaking();audio=new Audio(t.data.url||t.data.audio_url);audio.onended=()=>{audio=null;led('voice',false)};
 led('voice',true);
 try{await audio.play()}catch(e){audio=null;led('voice',false);return{...t,state:'error',reason:'Браузер не разрешил воспроизведение'}}
 return t}
function stopSpeaking(){if(audio){try{audio.pause()}catch(e){}audio=null;led('voice',false)}}

/* список голосов с сервера (voice.status) — чипы в настройках */
const voiceChoice=()=>{try{return localStorage.getItem('nox.voice.choice')||'ru_RU-dmitri-medium'}catch(e){return'ru_RU-dmitri-medium'}};
const setVoice=v=>{try{localStorage.setItem('nox.voice.choice',v)}catch(e){}};
const voices=()=>window.NOXbus?NOXbus.call('voice.status',{}):Promise.resolve(hold('Шина не подключена'));

/* STOP: всё, что пишет или говорит; до 100 мс */
function stop(){
 cancelFlag=true;
 if(rec){try{rec.stop()}catch(e){}rec=null}
 releaseStream();stopListening();stopSpeaking();chunks=[];
 ['mic','voice'].forEach(k=>led(k,false));
 document.querySelectorAll('[data-voice="recording"]').forEach(b=>{b.dataset.voice='idle'});
 return{state:'ok',data:{stopped:true},reason:null,source:null,ts:Date.now()}}

/* уход из вкладки, блокировка, смена аудиоустройства — немедленно освободить микрофон (R3-116, R2-VOI-01) */
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
if(navigator.mediaDevices&&navigator.mediaDevices.addEventListener)navigator.mediaDevices.addEventListener('devicechange',()=>stop());
addEventListener('keydown',e=>{if(e.key==='Escape'&&busy())stop();if(e.code==='Period'&&e.shiftKey&&(e.ctrlKey||e.metaKey)){e.preventDefault();stop()}});

function setLang(v){if(v!=='ru'&&v!=='es')return;lang=v;try{localStorage.setItem(LANG_KEY,v)}catch(e){}}
/* кнопки языка: «Говорю по-русски» / «Hablo español» (R1-VOICE-04) */
function langButtons(host){
 host.replaceChildren();
 [['ru','Говорю по-русски'],['es','Hablo español']].forEach(([v,t])=>{const b=document.createElement('button');b.type='button';b.textContent=t;b.setAttribute('aria-pressed',String(lang===v));
  b.onclick=()=>{setLang(v);langButtons(host)};host.append(b)});
}

/* клонирование голоса: заблокировано без согласия владельца голоса (R2-VOI-03) */
const CLONE_BLOCKED='Клонирование голоса заблокировано: нужно согласие владельца голоса.';
window.NOXx=window.NOXx||{};
window.NOXx.voice={cloneBlocked:CLONE_BLOCKED,listen,stopListening,dictateButton,speak,stop,bindPTT,setLang,lang:()=>lang,langButtons,voices,
 threshold,setThreshold,voiceChoice,setVoice,
 smartTurn:false};
})();
