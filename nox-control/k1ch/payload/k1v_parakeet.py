import json,time,os,traceback
N='/workspace/nox'; OUT=N+'/state/voice_smoke'; R={'ts':int(time.time())}
W={'ru_in':N+'/state/ops/nox-wave-media6.88oncVqe/ru-input.wav','ru_vs':N+'/state/ops/nox-v12-voice-smoke.UiD3AOLR/ru.wav','en_kokoro':OUT+'/kokoro_en.wav'}
P=N+'/models/_k1x_incoming2/nvidia__parakeet-tdt-0.6b-v3'
try:
    import torch,transformers; R['tf']=transformers.__version__; r={}
    from transformers import AutoProcessor,AutoModelForTDT
    pr=AutoProcessor.from_pretrained(P); m=AutoModelForTDT.from_pretrained(P,torch_dtype=torch.float32).to('cuda')
    import soundfile as sf
    for k,f in W.items():
        a,sr=sf.read(f,dtype='float32')
        if a.ndim>1: a=a.mean(1)
        import torchaudio; a=torchaudio.functional.resample(torch.from_numpy(a),sr,16000).numpy()
        x=pr(a,sampling_rate=16000,return_tensors='pt').to('cuda'); o=m.generate(**x); r[k]=pr.batch_decode(o,skip_special_tokens=True)[0]
    R['res']=r; R['status']='PASS'
except Exception as e: R.update(status='FAIL',err=repr(e)[:300],tb=traceback.format_exc()[-500:])
json.dump(R,open(OUT+'/parakeet_smoke.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False)[:2000])
