import json,hashlib,time,os,wave,traceback
N='/workspace/nox'; OUT=N+'/state/voice_smoke'
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
R={'ts':int(time.time())}
try:
    import numpy as np,onnxruntime as ort
    from scipy.io import wavfile
    import espeakng_loader
    from phonemizer.backend.espeak.wrapper import EspeakWrapper
    EspeakWrapper.set_library(espeakng_loader.get_library_path())
    try: EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
    except Exception: pass
    from phonemizer.backend import EspeakBackend
    base=N+'/models/voice/kokoro-tts'
    vocab=json.load(open(base+'/tokenizer.json'))['model']['vocab']
    ph=EspeakBackend('en-us',preserve_punctuation=True,with_stress=True).phonemize(['Hello, this is a voice test.'])[0].strip()
    ids=[0]+[vocab[c] for c in ph if c in vocab]+[0]
    v=np.fromfile(base+'/voices/af_heart.bin',dtype=np.float32).reshape(-1,1,256)
    s=ort.InferenceSession(base+'/onnx/model_quantized.onnx',providers=['CPUExecutionProvider'])
    a=s.run(None,{'input_ids':np.array([ids],dtype=np.int64),'style':v[len(ids)-2],'speed':np.array([1.0],dtype=np.float32)})[0].flatten()
    p=OUT+'/kokoro_en.wav'; wavfile.write(p,24000,(np.clip(a,-1,1)*32767).astype(np.int16))
    w=wave.open(p)
    R.update(status='PASS',phonemes=ph,wav=p,sha256=sha(p),dur=round(w.getnframes()/24000,2),peak=float(abs(a).max()))
    # readback ASR
    from faster_whisper import WhisperModel
    m=WhisperModel(N+'/models/mx/faster-whisper-large-v3-turbo',device='cpu',compute_type='int8')
    seg,_=m.transcribe(p,language='en'); R['readback_asr']=' '.join(x.text for x in seg)
except Exception as e:
    R.update(status='FAIL',err=repr(e)[:300],tb=traceback.format_exc()[-500:])
json.dump(R,open(OUT+'/tts_smoke.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False)[:3000])
