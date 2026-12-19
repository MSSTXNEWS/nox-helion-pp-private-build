import json,os,re,sys,subprocess,hashlib,time,urllib.request,shutil
D='/workspace/nox/models/_k1x_incoming'; S='/workspace/nox/state/k1x_dl'; os.makedirs(D,exist_ok=True)
def api(r): return json.load(urllib.request.urlopen(urllib.request.Request(f'https://huggingface.co/api/models/{r}?blobs=true',headers={'User-Agent':'k1x'}),timeout=30))
JOBS=[('unsloth/Qwen3.8-27B-GGUF',r'Qwen3\.8-27B-UD-Q4_K_M\.gguf$'),
('unsloth/gemma-3-27b-it-qat-GGUF',r'(?i)q4_0.*\.gguf$|qat.*Q4_0\.gguf$'),
('city96/FLUX.1-schnell-gguf',r'flux1-schnell-Q4_K_S\.gguf$'),
('silveroxides/Chroma1-HD-GGUF',r'(?i)Q4_K_S.*\.gguf$|Q4_0.*\.gguf$'),
('comfyanonymous/flux_text_encoders',r'(clip_l\.safetensors|t5xxl_fp8_e4m3fn\.safetensors)$'),
('black-forest-labs/FLUX.1-schnell',r'^ae\.safetensors$')]
def free(): return shutil.disk_usage('/workspace/nox').free/2**30
for repo,pat in JOBS:
    try: m=api(repo)
    except Exception as e:
        open(S+'/hf_receipts.tsv','a').write(f'{repo}\tAPI_FAIL\t{str(e)[:80]}\n'); continue
    lic=(m.get('cardData') or {}).get('license')
    fs=[s for s in m.get('siblings',[]) if re.search(pat,s['rfilename'])]
    if not fs: open(S+'/hf_receipts.tsv','a').write(f'{repo}\tNO_FILE\t{lic}\t{[s["rfilename"] for s in m.get("siblings",[])][:8]}\n'); continue
    fs.sort(key=lambda s:s.get('size') or 0)
    for s in fs[:1 if 'text_enc' not in repo else 2]:
        sz=(s.get('size') or 0)/2**30
        if free()-sz<30: open(S+'/hf_receipts.tsv','a').write(f'{repo}\t{s["rfilename"]}\tSKIP_DISK free={free():.1f} need={sz:.1f}\n'); continue
        out=os.path.join(D,repo.replace('/','__')+'__'+os.path.basename(s['rfilename']))
        url=f'https://huggingface.co/{repo}/resolve/main/{s["rfilename"]}'
        t=time.time(); rc=subprocess.call(['nice','-n','19','ionice','-c3','curl','-sL','--retry','5','-C','-','-o',out,url])
        want=(s.get('lfs') or {}).get('sha256'); h=hashlib.sha256()
        with open(out,'rb') as f:
            for b in iter(lambda:f.read(1<<24),b''): h.update(b)
        ok=(want is None) or h.hexdigest()==want
        open(S+'/hf_receipts.tsv','a').write(f'{repo}\t{s["rfilename"]}\t{lic}\t{sz:.2f}GiB\trc={rc}\tsha_ok={ok}\t{h.hexdigest()[:16]}\t{int(time.time()-t)}s\n')
open(S+'/hf_done','w').write('done')
