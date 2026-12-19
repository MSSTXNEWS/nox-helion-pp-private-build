import json,sys,os,io,urllib.request,time
import numpy as np
S='/workspace/nox/state/k1x_dl'; R={'ts':int(time.time()),'model':'pipecat-ai/smart-turn-v3 smart-turn-v3.2-cpu.onnx','license':'bsd-2-clause'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'k1x'}),timeout=60).read()
try:
    onnx=get('https://huggingface.co/pipecat-ai/smart-turn-v3/resolve/main/smart-turn-v3.2-cpu.onnx')
    import hashlib; R['onnx_sha256']=hashlib.sha256(onnx).hexdigest(); R['onnx_bytes']=len(onnx)
    open('/workspace/nox/models/_k1x_incoming/smart-turn-v3.2-cpu.onnx','wb').write(onnx)
    import onnxruntime as ort, soundfile as sf
    from transformers import WhisperFeatureExtractor
    so=ort.SessionOptions(); so.intra_op_num_threads=2
    sess=ort.InferenceSession('/workspace/nox/models/_k1x_incoming/smart-turn-v3.2-cpu.onnx',so,providers=['CPUExecutionProvider'])
    fe=WhisperFeatureExtractor(chunk_length=8); inp=sess.get_inputs()[0].name
    def prob(a):
        a=a[-8*16000:]
        x=fe(a,sampling_rate=16000,return_tensors='np',padding='max_length',max_length=8*16000,truncation=True,do_normalize=True)['input_features'].astype(np.float32)
        return float(sess.run(None,{inp:x})[0].flatten()[0])
    # русское аудио: FLEURS ru_ru через datasets-server
    rows=json.loads(get('https://datasets-server.huggingface.co/rows?dataset=google%2Ffleurs&config=ru_ru&split=validation&offset=0&length=12'))['rows']
    res=[]
    for r in rows:
        try:
            src=r['row']['audio'][0]['src']; a,sr=sf.read(io.BytesIO(get(src)),dtype='float32')
            if a.ndim>1: a=a.mean(1)
            if sr!=16000:
                import numpy as _n; a=_n.interp(_n.linspace(0,len(a)-1,int(len(a)*16000/sr)),_n.arange(len(a)),a).astype('float32')
            full=prob(a); cut=prob(a[:int(len(a)*0.6)])
            res.append({'sec':round(len(a)/16000,1),'p_complete':round(full,3),'p_cut60':round(cut,3)})
        except Exception as e: res.append({'err':str(e)[:80]})
    R['ru_samples']=res
    ok=[x for x in res if 'p_complete' in x]
    if ok:
        R['mean_p_complete']=round(sum(x['p_complete'] for x in ok)/len(ok),3); R['mean_p_cut60']=round(sum(x['p_cut60'] for x in ok)/len(ok),3)
        R['verdict']='PASS' if R['mean_p_complete']>0.6 and R['mean_p_cut60']<0.4 else 'FAIL_or_weak'
except Exception as e: R['error']=repr(e)[:300]
json.dump(R,open(S+'/smartturn_ru.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False)[:1500])
