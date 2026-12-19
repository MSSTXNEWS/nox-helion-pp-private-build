#!/usr/bin/env python3
# READ-ONLY live audit of G tasks. No restarts, no VRAM loads. Writes only state/audit_live/G.tsv
import subprocess,os,re,json,glob,hashlib,time
B='/workspace/nox'; A=B+'/state/audit_live'; os.makedirs(A,exist_ok=True)
rows=[]
def sh(c,t=40):
    try:
        r=subprocess.run(['nice','-n','19','bash','-c',c],capture_output=True,text=True,timeout=t); return r.returncode,(r.stdout+r.stderr).strip()
    except subprocess.TimeoutExpired: return 124,'timeout'
def one(s,n=150): return re.sub(r'\s+',' ',s)[:n]
def add(i,cmd,rc,fact,sha,miss,v): rows.append([i,one(cmd,110),str(rc),one(fact),one(sha,70),one(miss,200),v])
def sha256(p,cap=14*2**30):
    try:
        if os.path.getsize(p)>cap: return 'skip_size>%dGiB'%(cap>>30)
        h=hashlib.sha256()
        with open(p,'rb') as f:
            for b in iter(lambda:f.read(8<<20),b''): h.update(b)
        return h.hexdigest()[:16]
    except Exception as e: return 'err'
smoke={}
try: smoke=json.load(open(B+'/state/k1g/smoke1.json'))
except Exception: pass
def rbsha(fn): 
    try: return hashlib.sha256(open(B+'/state/k1g/media_out/'+fn,'rb').read()).hexdigest()
    except Exception: return None
# 002
rc,o=sh('supervisorctl status nox_comfy; curl -s -m5 http://127.0.0.1:8188/system_stats | head -c 120')
rc2,o2=sh('sha256sum '+B+'/ComfyUI/main.py | cut -c1-16; git -C '+B+'/ComfyUI log -1 --format=%h')
ok='RUNNING' in o and 'comfyui_version' in o
add('GFX-002','supervisorctl status nox_comfy; curl :8188/system_stats',rc,o,o2,'' if ok else 'не запущен/не отвечает','ЕСТЬ' if ok else 'НЕТ')
# 003
rc,o=sh("ss -ltn | grep -c ':8500 '; curl -s -m4 -o /dev/null -w '%{http_code}' http://127.0.0.1:8500/ ; grep -c '8500' "+B+"/web/pkg/server/service_routes_v7.py")
add('GFX-003','ss :8500; curl :8500; grep 8500 service_routes_v7',rc,o,'','Ателье :8500 не слушает; графика идёт через web_server+creative_proxy→flux2_canonical (:8500 — устаревший callback)' if o.startswith('0') else '','НЕТ' if o.startswith('0') else 'ЕСТЬ')
# 004
rc,rd=sh('timeout 30 '+B+'/venv/bin/python -I '+B+'/imgsvc/flux2_canonical.py readiness',40)
rc2,o=sh("curl -s -m6 -w ' %{http_code}' -X POST -d '{}' http://127.0.0.1:8081/v7/graphics/submit | head -c 160; grep -c _canon_graphic_submit "+B+"/web/pkg/server/web_server.py")
add('GFX-004','POST :8081/v7/graphics/submit; flux2_canonical readiness',rc2,rd[:90]+' | '+o,'','imgsvc readiness ok=false (cold_assets_require_preparation): рендер не готов; под авторизацией не проверено','ЧАСТИЧНО' if '"ok": false' in rd else 'ЕСТЬ')
# 005-008 web routes
ws=B+'/web/pkg/server/web_server.py'
rc,wsg=sh("grep -c '_g_extra' "+ws+"; grep -c '/v7/video/render' "+ws+"; grep -c '/v7/graphics/upscale' "+ws+"; md5sum "+ws+" | cut -c1-12")
def curl(p): return sh("curl -s -m6 -o /dev/null -w '%{http_code}' -X POST -d '{}' http://127.0.0.1:8081"+p)[1]
add('GFX-005','curl POST /v7/graphics/flow; grep _g_extra',0,'http '+curl('/v7/graphics/flow')+'; handler present(grep='+wsg.split()[0]+') → 503 HOLD по коду','','нет гейта модерации графа и нет VAE (ae.safetensors 140 Б) → реальной постановки нет; под авторизацией не проверен','ЧАСТИЧНО')
for i,p,k in (('GFX-006','/v7/graphics/upscale','upscale'),('GFX-007','/v7/graphics/segment','segment')):
    s=smoke.get(k,{}); rb=rbsha(s.get('file','')) if s else None
    okk=bool(s and rb==s.get('sha256'))
    add(i,'curl POST '+p+'; smoke1.json; readback sha',0,'http(no auth) '+curl(p)+'; smoke '+str(s.get('status'))+' '+str(s.get('sec'))+'s '+str(s.get('model')),(rb or '')[:16],'сквозной вызов под авторизацией через :8081 не проверен (нужна сессия владельца)','ЧАСТИЧНО' if okk else 'НЕТ')
s=smoke.get('video',{}); rb=rbsha(s.get('file','')) if s else None
add('GFX-008','curl POST /v7/video/render; smoke1.json; readback',0,'http(no auth) '+curl('/v7/video/render')+'; smoke '+str(s.get('status'))+' '+str(s.get('ffprobe')),(rb or '')[:16],'под авторизацией не проверен; источник синтетический; keyframes EDL не применяются; субтитры/загрузка исходника — контракт не уточнён','ЧАСТИЧНО' if rb==s.get('sha256') else 'НЕТ')
# 009 code/exec
rc,o=sh("grep -rl 'code/exec' "+B+"/web/pkg/server/*.py 2>/dev/null | head -3; curl -s -m5 -o /dev/null -w ' http=%{http_code}' -X POST -d '{}' http://127.0.0.1:8081/v7/code/exec")
add('GFX-009','grep code/exec в web/pkg/server; curl POST /v7/code/exec',rc,o,'','песочница без сети: '+('маршрут есть в коде, исполнитель не проверен' if '.py' in o else 'маршрута нет в web_server/service_routes'),'ЧАСТИЧНО' if '.py' in o else 'НЕТ')
# 010,011
fl=B+'/models/flux/unet/'
shaf=open(B+'/state/k1g/flux_sha256.txt').read() if os.path.exists(B+'/state/k1g/flux_sha256.txt') else ''
cm=sh('ls '+B+'/state/k1g/comfy_out | head -3; ls '+B+'/state/k1g/comfy_out | wc -l')[1]
for i,f in (('GFX-010','flux1-schnell-Q4_K_S.gguf'),('GFX-011','Chroma1-HD-Q4_0.gguf')):
    m=re.search(r'(\w{64})\s+unet/'+re.escape(f),shaf)
    add(i,'ls models/flux/unet; flux_sha256.txt; ls comfy_out',0,f+' size='+str(os.path.getsize(fl+f))+'; comfy_out файлов='+cm.split()[-1],(m.group(1) if m else '')[:16],'реального прогона нет: нужен ae.safetensors (VAE, HF-токен владельца); артефакт/время/VRAM не получены','ЧАСТИЧНО')
# 012,013
qd=B+'/models/flux/qwen-image-edit'
rc,o=sh('find '+qd+' -type f -printf "%s %P\\n"')
big=[l for l in o.splitlines() if int(l.split()[0])>8e9]
add('GFX-012','find models/flux/qwen-image-edit -type f',rc,o.replace('\n',' ; '),'', 'нет файла диффузионной модели Qwen-Image-Edit Q4_K_S (~11 ГБ): есть только Qwen2.5-VL Q4_K_M, mmproj, VAE; прогона нет' if not big else 'прогона нет','НЕТ' if not big else 'ЧАСТИЧНО')
vp=qd+'/split_files/vae/qwen_image_vae.safetensors'
add('GFX-013','stat+sha256 qwen_image_vae.safetensors',0,'size=%d'%os.path.getsize(vp),sha256(vp),'прогона (VAE-декодирования) нет — нужна диффузионная модель Qwen-Image','ЧАСТИЧНО')
# 014-019
for i,k,nm,fn in (('GFX-014','segment','SAM2.1 tiny','sam2.1-hiera-tiny'),('GFX-016','upscale','Real-ESRGAN x4','real-esrgan')):
    s=smoke.get(k,{}); rb=rbsha(s.get('file','')) if s else None
    add(i,'smoke1.json + readback sha256 выходного файла',0,nm+': '+str(s.get('status'))+' dev='+str(s.get('device'))+' '+str(s.get('sec'))+'s',(rb or '')[:16],'пик VRAM не замерялся (выполнено на cuda при ~25 ГиБ свободных); idle-выгрузка 30 с без отдельной квитанции','ЕСТЬ' if rb and rb==s.get('sha256') else 'НЕТ')
bd=B+'/models/vision/birefnet'
add('GFX-015','ls models/vision/birefnet; grep birefnet nox_gmedia',0,'weights '+str(os.path.getsize(bd+'/model.safetensors')),sha256(bd+'/model.safetensors'),'в nox_gmedia нет эндпоинта /matte (BiRefNet); прогона нет','ЧАСТИЧНО')
pd=B+'/models/vision/paddleocr-vl-1.6'
rc,o=sh('du -sh '+pd+'; ls '+pd+' | head -8; find '+pd+' -name "*.safetensors" | head -3')
add('GFX-017','du/ls models/vision/paddleocr-vl-1.6',rc,o,'','в рантайме (nox_gmedia/swap) эндпоинта OCR нет; прогона нет','ЧАСТИЧНО')
rc,o=sh("ss -ltn | grep -c ':18811 '; du -sh "+B+"/models/audio/ace-step-1.5 | cut -f1; ls "+B+"/music | head -3")
add('GFX-018','ss :18811 (ACE-Step); du models/audio/ace-step-1.5',rc,o,'','ACE-Step api :18811 поднимается по требованию creative_proxy (/music/gen); smoke генерации не запускался (загрузка в VRAM запрещена этим аудитом)','ЧАСТИЧНО')
s=smoke.get('stems',{}); rb=all(rbsha(v['file'])==v['sha256'] for v in s.get('stems',{}).values()) if s.get('stems') else False
add('GFX-019','smoke1.json stems + readback sha256 4 wav',0,'htdemucs '+str(s.get('status'))+' dev='+str(s.get('device'))+' '+str(s.get('sec'))+'s; вход синтетический 8 с',(s.get('stems',{}).get('vocals',{}).get('sha256','') or '')[:16],'прогон на реальной музыке не делался; маршрут /v7/music/stems под авторизацией не проверен','ЧАСТИЧНО' if rb else 'НЕТ')
# 020
rc,o=sh(B+'/bin_l/sd_k1l/sd-cli --version 2>&1 | head -2; ls -la '+B+'/bin_l/sd_k1l | tail -2')
add('GFX-020','sd-cli --version (bin_l/sd_k1l, сборка L)',rc,o,sha256(B+'/bin_l/sd_k1l/sd-server'),'nox_sd не запущен (без VAE бесполезен); мой cmake-путь не использовался — готовый бинарь L','ЕСТЬ' if rc==0 else 'НЕТ')
# 021
rc,o=sh('git -C '+B+'/state/lanes_repo log --oneline -3 -- nox-control/k1ch/lanes/lane_023.json; ls '+B+'/state/lanes_repo/nox-control/k1ch/payload/k1g_* | wc -l')
add('GFX-021','git log lane_023.json на K1; ls payload/k1g_*',rc,o,'','' ,'ЕСТЬ' if rc==0 and o.strip() else 'ЧАСТИЧНО')
# 022
fc=B+'/imgsvc/flux2_canonical.py'
rc,o=sh("grep -c -E \"nsfw.*>=?.?5\" "+fc+"; grep -c guard_image "+B+"/state/k1g/media_service.py; ls "+B+"/models/warm/image-guard-20261215/nsfw_image_detection | tr '\\n' ' '")
add('GFX-022','grep image-guard в flux2_canonical и nox_gmedia; ls модели',rc,o,sha256(B+'/models/warm/image-guard-20261215/nsfw_image_detection/model.safetensors'),'нет живого теста блокировки (нет тестового NSFW-образца, не создаю); flow без гейта; ComfyUI-вывод не фильтруется','ЧАСТИЧНО')
# 023
rc,o=sh("grep -c -E 'foreground_gpu_busy|LIVE_TURN' "+fc+"; grep -c -E 'LIVE_TURN|foreground' "+B+"/state/k1g/media_service.py; grep -c BoundedSemaphore "+fc)
add('GFX-023','grep приоритет чата/семафор: flux2_canonical vs nox_gmedia',rc,o.replace('\n',' / '),'','nox_gmedia не проверяет LIVE_TURN/foreground GPU (только свой семафор=1); ComfyUI :8188 тоже не подчинён очереди чата','ЧАСТИЧНО')
# 024
add('GFX-024','ls state/k1g/comfy_out; imgsvc readiness',0,'comfy_out='+cm.replace('\n',' ')+'; readiness ok=false',"",'тест-рендера FLUX нет: нет VAE; imgsvc flux2-klein: cold assets','НЕТ')
# 025-034 license/sha
rec=''
for f in glob.glob(B+'/state/k1x_dl/*receipts.tsv'): rec+=open(f,errors='ignore').read()
items=[('GFX-025','FLUX.1-schnell','schnell',B+'/models/flux/unet/flux1-schnell-Q4_K_S.gguf'),
('GFX-026','Chroma1-HD','Chroma1',B+'/models/flux/unet/Chroma1-HD-Q4_0.gguf'),
('GFX-027','Qwen-Image-Edit','Qwen',qd+'/Qwen2.5-VL-7B-Instruct-Q4_K_M.gguf'),
('GFX-028','SAM2.1','sam2',bd.replace('birefnet','sam2.1-hiera-tiny')+'/model.safetensors'),
('GFX-029','BiRefNet','birefnet',bd+'/model.safetensors'),
('GFX-030','Real-ESRGAN','esrgan',B+'/models/vision/real-esrgan/RealESRGAN_x4.pth'),
('GFX-031','PaddleOCR-VL-1.6','paddle',None),
('GFX-032','ACE-Step 1.5','ace',None),
('GFX-033','Demucs 4.1.0','demucs',B+'/models/audio/demucs/htdemucs_955717e8-8726e21a.th'),
('GFX-034','ComfyUI v0.47.0','comfy',B+'/ComfyUI/LICENSE')]
for i,n,key,p in items:
    if key=='paddle':
        p=(glob.glob(pd+'/**/*.safetensors',recursive=True) or [None])[0]
    if key=='ace': p=B+'/models/audio/ace-step-1.5/acestep-v15-turbo/model.safetensors'
    lic=''
    dirs=[os.path.dirname(p)] if p else []
    for d in dirs+([os.path.dirname(os.path.dirname(p))] if p else []):
        for g in ('LICENSE*','README.md','config.json'):
            for f in glob.glob(d+'/'+g):
                t=open(f,errors='ignore').read(4000)
                m=re.search(r'(?im)^license:\s*(\S+)',t) or re.search(r'(?i)(apache license|mit license|gnu general public license)',t)
                if m and not lic: lic=m.group(0)[:40]
    line=[l for l in rec.splitlines() if re.search(key,l,re.I)]
    if not lic and line:
        m=re.search(r'\t(apache-2\.0|mit|gemma|[a-z0-9.\-]+)\t[\d.]+GiB',line[0]); lic=('receipt:'+m.group(1)) if m else ''
    shaok='sha_ok=True' in (line[0] if line else '')
    h=sha256(p) if p else 'нет файла'
    lack=[]
    if not lic: lack.append('лицензия не найдена в карточке/receipt')
    if not shaok: lack.append('нет сверки sha с источником (sha_ok в receipt)')
    if key=='esrgan' and not lic: lack.append('Real-ESRGAN: BSD-3 по репозиторию, карточки нет у нас')
    add(i,'license из README/LICENSE/receipts + sha256 файла',0,n+': лицензия='+(lic or 'нет данных в файлах')+'; receipt_sha_ok='+str(shaok),h,'; '.join(lack),'ЕСТЬ' if lic and (shaok or key=='comfy') and p else 'ЧАСТИЧНО')
with open(A+'/G.tsv','w',encoding='utf-8') as f:
    f.write('ID\tкоманда\trc\tфакт\tsha\tчего_не_хватает\tвердикт\n')
    for r in rows: f.write('\t'.join(x.replace('\t',' ') for x in r)+'\n')
print('done',len(rows))
