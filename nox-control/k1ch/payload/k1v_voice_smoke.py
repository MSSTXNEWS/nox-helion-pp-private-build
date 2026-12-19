import json,hashlib,time,os,sys,wave,traceback
N='/workspace/nox'; OUT=N+'/state/voice_smoke'; os.makedirs(OUT,exist_ok=True)
R={'ts':int(time.time()),'tests':{}}
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def dur(p):
    w=wave.open(p); return round(w.getnframes()/w.getframerate(),2),w.getframerate()
wavs=[N+'/state/ops/nox-v12-voice-smoke.UiD3AOLR/ru.wav',N+'/state/ops/nox-wave-media6.88oncVqe/ru-input.wav']
def t(name,f):
    s=time.time()
    try: R['tests'][name]={'status':'PASS','res':f(),'sec':round(time.time()-s,1)}
    except Exception as e: R['tests'][name]={'status':'FAIL','err':repr(e)[:300],'tb':traceback.format_exc()[-500:]}
    json.dump(R,open(OUT+'/smoke.json','w'),ensure_ascii=False,indent=1)
def gigaam():
    import onnx_asr
    m=onnx_asr.load_model('gigaam-v3-e2e-rnnt',N+'/models/voice/gigaam-v3',providers=['CPUExecutionProvider'])
    r={}
    for w in wavs:
        if os.path.exists(w): r[os.path.basename(os.path.dirname(w))]={'sha256':sha(w),'dur_sr':dur(w),'text':m.recognize(w)}
    return r
def fw():
    from faster_whisper import WhisperModel
    m=WhisperModel(N+'/models/mx/faster-whisper-large-v3-turbo',device='cpu',compute_type='int8')
    r={}
    for w in wavs:
        if os.path.exists(w):
            seg,info=m.transcribe(w,language='ru'); r[os.path.basename(os.path.dirname(w))]={'text':' '.join(s.text for s in seg),'lang_p':round(info.language_probability,2)}
    return r
def kokoro():
    import numpy as np,onnxruntime as ort,soundfile as sf
    base=N+'/models/voice/kokoro-tts'
    import json as J
    tok=J.load(open(base+'/tokenizer.json'))['model']['vocab']
    # phonemize needs espeak; try misaki/phonemizer
    try:
        from phonemizer.backend import EspeakBackend
        ph=EspeakBackend('en-us').phonemize(['Hello, this is a voice test.'])[0]
    except Exception as e:
        raise RuntimeError('NO_PHONEMIZER(espeak): '+repr(e)[:150])
    ids=[0]+[tok[c] for c in ph if c in tok]+[0]
    v=np.fromfile(base+'/voices/af_heart.bin',dtype=np.float32).reshape(-1,1,256)
    s=ort.InferenceSession(base+'/onnx/model_quantized.onnx',providers=['CPUExecutionProvider'])
    a=s.run(None,{'input_ids':np.array([ids],dtype=np.int64),'style':v[len(ids)-2],'speed':np.array([1.0],dtype=np.float32)})[0].flatten()
    p=OUT+'/kokoro_en.wav'; sf.write(p,a,24000)
    return {'wav':p,'sha256':sha(p),'dur_sr':dur(p)}
t('asr_gigaam_v3',gigaam); t('asr_fw_turbo',fw); t('tts_kokoro',kokoro)
print(json.dumps(R,ensure_ascii=False)[:5000])
