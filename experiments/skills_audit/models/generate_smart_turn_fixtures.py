import ctypes as c
from pathlib import Path
import json
import numpy as np
from scipy.signal import resample_poly
import espeakng_loader as loader

import argparse
parser = argparse.ArgumentParser(description="Create the recorded synthetic RU/ES Smart Turn fixtures.")
parser.add_argument("--output", type=Path, required=True)
out = parser.parse_args().output
out.mkdir(parents=True, exist_ok=True)
lib=c.CDLL(loader.get_library_path())
lib.espeak_Initialize.argtypes=[c.c_int,c.c_int,c.c_char_p,c.c_int]
sr=lib.espeak_Initialize(2,0,loader.get_data_path().encode(),0)
assert sr>0, sr
samples=[]
@c.CFUNCTYPE(c.c_int,c.POINTER(c.c_short),c.c_int,c.c_void_p)
def callback(ptr,n,events):
 if ptr and n:samples.append(c.string_at(ptr,2*n))
 return 0
lib.espeak_SetSynthCallback(callback)
lib.espeak_Synth.argtypes=[c.c_void_p,c.c_size_t,c.c_uint,c.c_int,c.c_uint,c.c_uint,c.POINTER(c.c_uint),c.c_void_p]
tests={
 'ru':[('Я хотел узнать','во сколько отправляется поезд?'),('Мне удобно во вторник','если встреча начнётся после обеда.'),('Сначала открой папку','а потом покажи список.')],
 'es':[('Quería preguntarte','a qué hora sale el tren.'),('El martes me viene bien','si empezamos después de comer.'),('Primero abre la carpeta','y después muéstrame la lista.')]}
corpus=[]
for lang, rows in tests.items():
 assert lib.espeak_SetVoiceByName(lang.encode())==0,lang
 for i,(prefix,suffix) in enumerate(rows):
  samples.clear()
  text=f'<speak>{prefix} <break time="750ms"/> {suffix}</speak>'.encode()
  cc=c.create_string_buffer(text)
  assert lib.espeak_Synth(cc,len(text)+1,0,1,0,17,None,None)==0
  a=np.frombuffer(b''.join(samples),np.int16).astype(np.float32)/32768
  a=resample_poly(a,16000,sr).astype(np.float32)
  frames=a[:len(a)//160*160].reshape(-1,160)
  active=np.sqrt(np.mean(frames**2,axis=1))>0.006
  hi=np.flatnonzero(active)
  gaps=np.diff(hi); at=int(np.argmax(gaps))
  gap_ms=int((gaps[at]-1)*10)
  assert gap_ms>=300,(lang,i,gap_ms)
  for part,end,lab in [('mid',(hi[at]+1)*160,0),('end',(hi[-1]+1)*160,1)]:
   # Identical trailing pause of 200 ms prevents trivial trimming-driven classification.
   probed=np.pad(a[:end],(0,3200)).astype(np.float32)
   key=f'{lang}{i}_{part}';np.save(out/(key+'.npy'),probed)
   corpus.append({'key':key,'lang':lang,'part':part,'expected':lab,'s':round(len(probed)/16000,3),'gap_ms':gap_ms})
(out/'corpus.json').write_text(json.dumps(corpus))
print('voice sample rate',sr,'cases',len(corpus),'durations',[r['s'] for r in corpus])
