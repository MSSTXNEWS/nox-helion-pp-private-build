import json,os,time,hashlib,wave,traceback
N='/workspace/nox'; OUT=N+'/state/voice_smoke'; R={'ts':int(time.time())}
try:
    from piper import PiperVoice
    v=PiperVoice.load(N+'/models/tts/ru_RU-dmitri-medium.onnx'); p=OUT+'/piper_ru.wav'
    txt='Привет. Это проверка русского голоса.'
    w=wave.open(p,'wb')
    try: v.synthesize_wav(txt,w)
    except AttributeError: v.synthesize(txt,w)
    w.close(); w=wave.open(p); R['dur']=round(w.getnframes()/w.getframerate(),2); R['sr']=w.getframerate(); w.close()
    R['sha256']=hashlib.sha256(open(p,'rb').read()).hexdigest(); R['wav']=p
    import onnx_asr
    m=onnx_asr.load_model('gigaam-v3-e2e-rnnt',N+'/models/voice/gigaam-v3',providers=['CPUExecutionProvider']); R['readback_asr']=m.recognize(p); R['status']='PASS' if R['dur']>1 else 'FAIL'
except Exception as e: R.update(status='FAIL',err=repr(e)[:300],tb=traceback.format_exc()[-400:])
json.dump(R,open(OUT+'/piper_ru.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False)[:2000])
