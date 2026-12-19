import json,os,subprocess,time,traceback,numpy as np
N='/workspace/nox'; OUT=N+'/state/voice_smoke'; R={'ts':int(time.time())}
S={'ru_in':N+'/state/ops/nox-wave-media6.88oncVqe/ru-input.wav','ru_vs':N+'/state/ops/nox-v12-voice-smoke.UiD3AOLR/ru.wav','ru_res':N+'/state/ops/nox-wave-media6.88oncVqe/ru-result.wav'}
try:
    import onnxruntime as ort
    from transformers import WhisperFeatureExtractor
    fe=WhisperFeatureExtractor(chunk_length=8); s=ort.InferenceSession(N+'/models/_k1x_incoming/smart-turn-v3.2-cpu.onnx',providers=['CPUExecutionProvider'])
    iname=s.get_inputs()[0].name
    def prob(path,t=None):
        d='/tmp/k1v_st_%d.raw'%os.getpid(); c=['ffmpeg','-v','error','-y','-i',path]+(['-t',str(t)] if t else [])+['-ar','16000','-ac','1','-f','f32le',d]; subprocess.run(c,check=True)
        a=np.fromfile(d,dtype=np.float32); os.remove(d); a=a[-8*16000:]
        f=fe(a,sampling_rate=16000,max_length=8*16000,padding='max_length',return_tensors='np',truncation=True).input_features.astype(np.float32)
        return round(float(s.run(None,{iname:f})[0].flatten()[0]),3),round(len(a)/16000,2)
    r={}
    for k,p in S.items():
        if not os.path.exists(p): continue
        _,dur=prob(p); r[k]={'dur':dur,'full':prob(p)[0],'cut_40pct':prob(p,round(dur*0.4,2))[0],'cut_65pct':prob(p,round(dur*0.65,2))[0]}
    R['samples']=r; full=[v['full'] for v in r.values()]; cut=[v['cut_40pct'] for v in r.values()]+[v['cut_65pct'] for v in r.values()]
    R['mean_full']=round(float(np.mean(full)),3); R['mean_cut']=round(float(np.mean(cut)),3)
    R['verdict']='DISTINGUISHES' if R['mean_full']-R['mean_cut']>0.3 and R['mean_full']>0.6 else 'FAIL_OR_WEAK'; R['status']='PASS' if True else ''
except Exception as e: R.update(status='FAIL',err=repr(e)[:300],tb=traceback.format_exc()[-400:])
json.dump(R,open(OUT+'/smartturn_ru3.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False)[:2500])
