import json,os,re,subprocess,hashlib,time,urllib.request,shutil
N='/workspace/nox'; D=N+'/models/_k1x_incoming2'; S=N+'/state/k1x_dl'; os.makedirs(D,exist_ok=True)
def api(r): return json.load(urllib.request.urlopen(urllib.request.Request('https://huggingface.co/api/models/%s?blobs=true'%r,headers={'User-Agent':'k1x'}),timeout=30))
def free(): return shutil.disk_usage(N).free/2**30
# (repo, regex допустимых файлов, макс ГБ)
JOBS=[('onnx-community/Kokoro-82M-ONNX',r'^(onnx/model_quantized\.onnx|onnx/model\.onnx|config\.json|tokenizer.*|voices/(af_|am_|bf_|bm_)[a-z]+\.bin|README\.md)$',2),
('ai-sage/GigaAM-v3',r'^(?!.*\.(png|jpg|mp4)$).*',4),
('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice',r'.*',9),
('nvidia/parakeet-tdt-0.6b-v3',r'^(?!.*\.(png|jpg)$).*',4),
('TEN-framework/ten-vad',r'.*',1),
('protectai/deberta-v3-base-prompt-injection-v2',r'^(config\.json|tokenizer.*|spm\.model|special_tokens_map\.json|model\.safetensors|added_tokens\.json|README\.md)$',2)]
for repo,pat,maxgb in JOBS:
    rec=lambda *a: open(S+'/hf2_receipts.tsv','a').write('\t'.join(map(str,a))+'\n')
    try: m=api(repo)
    except Exception as e: rec(repo,'API_FAIL',str(e)[:80]); continue
    lic=(m.get('cardData') or {}).get('license'); gated=m.get('gated')
    fs=[s for s in m.get('siblings',[]) if re.search(pat,s['rfilename'])]
    tot=sum((s.get('size') or 0) for s in fs)/2**30
    if gated: rec(repo,'GATED_HOLD',lic); continue
    if tot>maxgb or free()-tot<30: rec(repo,'SKIP size=%.1f free=%.1f'%(tot,free()),lic); continue
    ok=bad=0
    for s in fs:
        out=os.path.join(D,repo.replace('/','__'),s['rfilename']); os.makedirs(os.path.dirname(out),exist_ok=True)
        rc=subprocess.call(['nice','-n','19','ionice','-c3','curl','-sL','--retry','5','-C','-','-o',out,'https://huggingface.co/%s/resolve/main/%s'%(repo,s['rfilename'])])
        want=(s.get('lfs') or {}).get('sha256'); good=rc==0 and os.path.getsize(out)>0
        if want and good:
            h=hashlib.sha256()
            with open(out,'rb') as f:
                for b in iter(lambda:f.read(1<<24),b''): h.update(b)
            good=h.hexdigest()==want
        ok+=good; bad+=(not good)
    rec(repo,'DONE files=%d ok=%d bad=%d'%(len(fs),ok,bad),lic,'%.2fGiB'%tot)
open(S+'/hf2_done','w').write('done')
