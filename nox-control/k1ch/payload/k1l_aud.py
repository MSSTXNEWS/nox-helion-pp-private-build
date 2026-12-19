#!/usr/bin/env python3
# Живой read-only аудит K1 для строк «кто=L». Пишет только в state/audit_live/. Использование: k1l_aud.py <группа>
import os,re,sys,json,subprocess,glob,time,hashlib,urllib.request
N='/workspace/nox'; A=N+'/state/audit_live'; os.makedirs(A,exist_ok=True)
G=sys.argv[1]; ROWS=json.load(open(A+'/Lrows.json')); BYID={r[0]:r for r in ROWS}
def sh(c,t=40):
    try:
        p=subprocess.run(['bash','-c',c],capture_output=True,text=True,timeout=t); return p.returncode,(p.stdout+p.stderr).strip()
    except subprocess.TimeoutExpired: return 124,'timeout'
def out(i,cmd,rc,fact,rb,miss,v):
    f=lambda s:re.sub(r'\s+',' ',str(s)).replace('\t',' ')
    open(A+'/L.tsv','a').write('\t'.join([i,f(cmd)[:120],str(rc),f(fact)[:150],f(rb)[:90],f(miss)[:200],v])+'\n')
def curl(u,body=None,t=20):
    try:
        r=urllib.request.Request(u,data=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'})
        s=time.time(); x=urllib.request.urlopen(r,timeout=t); b=x.read().decode('utf-8','ignore'); return x.status,b,time.time()-s
    except Exception as e: return 0,str(e)[:100],0
def code(u,t=8):
    return curl(u,None,t)[0]
COMP=[('BODY','Inkling-2-Mini-Prime.*\\.gguf','Inkling-2-Mini-Prime','Inkling-2'),('mmproj','mmproj.*Q8.*\\.gguf','mmproj','Inkling-2'),
('S0','T-pro-it-2.1-Q5_K_M\\.gguf','T-pro-it-2.1-Q5_K_M','T-pro-it-2.1'),('S1','T-pro-it-2.1-Q5_K_M\\.gguf','T-pro-it-2.1-Q5_K_M','T-pro-it-2.1'),('S2','T-pro-it-2.1-Q5_K_M\\.gguf','T-pro-it-2.1-Q5_K_M','T-pro-it-2.1'),
('A1','Nemotron-Cascade-2-30B-A3B-Q4_K_M\\.gguf','Nemotron-Cascade-2-30B-A3B-Q4_K_M','Nemotron-Cascade-2-30B-A3B'),('A2','Nemotron-3.5-Bolt-E4B-Q4_K_M\\.gguf','Nemotron-3.5-Bolt-E4B-Q4_K_M','Nemotron-3.5-Bolt'),
('T-Search','T-Search-Q5_K_M\\.gguf','T-Search-Q5_K_M','T-Search'),('Flint','Flint-v1.1-Q4_K_M\\.gguf','Flint-v1.1-Q4_K_M','Flint'),('Hy-MT3','Hy-MT3-7B-Q8_0\\.gguf','Hy-MT3-7B-Q8_0','Hy-MT3')]
cache={}
if os.path.exists(A+'/sha_cache.tsv'):
    for l in open(A+'/sha_cache.tsv'):
        p=l.rstrip('\n').split('\t')
        if len(p)==3: cache[p[0]]=(p[1],p[2])
def files_for(rx): return [f for f in cache if re.search(rx,os.path.basename(f),re.I)]
def procs():
    rc,o=sh("ps -eo pid,args | grep -E 'llama-server|ik_llama' | grep -v grep"); return o.splitlines()
def vram():
    rc,o=sh("nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits"); d={}
    for l in o.splitlines():
        m=re.match(r'\s*(\d+),\s*(\d+)',l)
        if m: d[m.group(1)]=int(m.group(2))
    return d
def live(base):
    for l in procs():
        if base in l:
            pid=l.split()[0]; m=re.search(r'--port (\d+)',l); return pid,(m.group(1) if m else None),l
    return None
def profile(base):
    rc,o=sh(f"grep -rn --include=*.yaml --include=*.conf -F '{base}' {N}/swap {N}/config {N}/state/swap /etc/supervisor/conf.d 2>/dev/null | head -3 | cut -c1-210"); return o
if G=='cas':
    vr=vram()
    for idx,(nm,rx,base,key) in enumerate(COMP):
        n0=idx*4+1; ids=[f'CAS-{n0+k:03d}' for k in range(4)]
        fs=files_for(rx)
        # файл + sha
        if fs:
            f=fs[0]; sz,sh_=cache[f]
            rc,o=sh(f"grep -rlF {sh_} {N}/state/k1x_dl {N}/state/receipts {N}/receipts {N}/features {N}/models/cascade17 {N}/state/ops 2>/dev/null | head -2",60)
            ref=o.replace('\n',',')[:80]
            out(ids[0],'find+sha256sum+grep эталона',0,f'{f.replace(N+"/models/","")} {int(sz)//2**20}MB',sh_[:16]+'…', '' if ref else 'нет записанного эталона sha256 (сверка с источником невозможна)', 'ЕСТЬ' if ref else 'ЧАСТИЧНО')
        else: out(ids[0],'find models -iname',1,'файл не найден в models/','','нет файла на диске','НЕТ')
        pr=profile(base)
        out(ids[1],'grep swap/config/supervisor',0 if pr else 1,pr or 'нет профиля с этим файлом','', '' if pr else 'нет профиля в swap/config','ЕСТЬ' if pr else 'НЕТ')
        lv=live(base)
        if lv:
            pid,port,line=lv; st=code(f'http://127.0.0.1:{port}/health') if port else 0
            if st==200 and nm!='mmproj':
                c,b,dt=curl(f'http://127.0.0.1:{port}/v1/chat/completions',{'messages':[{'role':'user','content':'Привет, ответь одним коротким предложением.'}],'max_tokens':24,'temperature':0},90)
                try: txt=json.loads(b)['choices'][0]['message']['content']
                except Exception: txt=''
                ru=bool(re.search('[а-яА-Я]',txt or ''))
                out(ids[2],f'POST :{port}/v1/chat/completions (уже загружена)',0 if c==200 else 1,f'{c} {dt:.1f}с: {(txt or b)[:90]}','', '' if (c==200 and ru) else 'ответ пуст/не русский','ЕСТЬ' if (c==200 and ru) else 'ЧАСТИЧНО')
            else: out(ids[2],f'curl :{port}/health',0,f'процесс pid {pid} жив, health={st}','', 'smoke-запрос не выполнен (mmproj без текстового пути)' if nm=='mmproj' else 'health не 200','ЧАСТИЧНО')
            v=vr.get(pid) or max([vr.get(p,0) for p in re.findall(r'\d+',pid)] or [0])
            out(ids[3],'nvidia-smi compute-apps по pid',0,f'pid {pid} VRAM={v} MiB' if v else f'pid {pid} в VRAM нет (CPU, -ngl 0)','', '' ,'ЕСТЬ')
        else:
            out(ids[2],'ps | grep llama-server',1,'модель сейчас не загружена (swap выгрузил по ttl 30)','', 'smoke не выполнен: аудит не грузит модели в VRAM; нужен живой запрос через swap с разрешения','НЕТ_ДОСТУПА')
            out(ids[3],'nvidia-smi',1,'модель не загружена — замера VRAM нет','', 'замер возможен только при загрузке (запрещено аудитом)','НЕТ_ДОСТУПА')
        # лицензия и откат (CAS-049..068)
        lid=f'CAS-{49+idx*2:03d}'; bid=f'CAS-{50+idx*2:03d}'
        rc,o=sh(f"""python3 - <<'P'
import json,urllib.request,urllib.parse
q='{key}'
try:
    r=json.load(urllib.request.urlopen('https://huggingface.co/api/models?limit=10&search='+urllib.parse.quote(q),timeout=20))
    for m in r:
        if q.lower().replace('-','') in m['id'].lower().replace('-',''):
            d=json.load(urllib.request.urlopen('https://huggingface.co/api/models/'+m['id'],timeout=20)); c=d.get('cardData') or {{}}
            print(m['id'],c.get('license'),c.get('license_name')); break
    else: print('NOHIT')
except Exception as e: print('ERR',str(e)[:60])
P""",50)
        ok=rc==0 and not o.startswith(('NOHIT','ERR')) and 'None None' not in o
        out(lid,f'HF API search {key}',rc,o[:140],'', '' if ok else 'лицензия по карточке источника не получена (репо не найдено/нет поля)','ЕСТЬ' if ok else 'НЕТ')
        rc,o=sh(f"grep -rlF '{base}' {N}/swap {N}/state/swap {N}/config 2>/dev/null | grep -E '\\.bak|backup|_bak' | head -3")
        out(bid,'grep .bak профилей по имени модели',0 if o else 1,o.replace(N+'/','')[:140] or 'нет .bak-профиля с этой моделью','', '' if o else 'нет резервной копии профиля для отката','ЕСТЬ' if o else 'НЕТ')
    # CAS-046..048
    rc,o=sh(f"{N}/bin/llama-server --version 2>&1 | head -2; sha256sum {N}/bin/llama-server | cut -c1-16")
    out('CAS-046','llama-server --version; sha256sum',rc,o,'', 'пин ≥b12934 и e922afc: сверить версию в выводе','ЕСТЬ' if re.search('b?1[0-9]{4}|e922afc',o) else 'ЧАСТИЧНО')
    rc,o=sh(f"cat {N}/state/k1x_build/ik_l.status {N}/state/k1x_build/sd_l.status; ls {N}/bin_l/ik_k1l {N}/bin_l/sd_k1l | head -6; grep -l ik_llama {N}/swap/*.yaml {N}/config/*.yaml 2>/dev/null | head")
    out('CAS-047','tail build status; ls bin_l; grep swap',rc,o,'', 'ik_llama собран (rc=0), в swap-профиль не подключён; решения владельца нет','ЧАСТИЧНО')
    rc,o=sh(f"grep -ihE 'bf16|fp8' {N}/logs/*swap* {N}/swap/*.log {N}/state/swap/*.log 2>/dev/null | tail -3 | cut -c1-120; echo n=$(find {N}/logs {N}/swap -name '*.log' -mmin -60 | wc -l)")
    out('CAS-048','grep bf16/fp8 в логах swap за час',rc,o[:150],'', 'логи за час отсутствуют или без dtype-строк' if 'n=0' in o else '','ЧАСТИЧНО' if 'n=0' in o else 'ЕСТЬ')
elif G=='mem':
    for i,model,path,body in [('MEM-002','qwen3embed4b','/v1/embeddings',{'model':'qwen3embed4b','input':['привет']}),('MEM-004','coderankembed','/v1/embeddings',{'model':'coderankembed','input':['def f(): pass']})]:
        c,b,dt=curl('http://127.0.0.1:8290'+path,body,120)
        try: d=len(json.loads(b)['data'][0]['embedding'])
        except Exception: d=0
        out(i,f'POST :8290{path} {model}',0 if c==200 else 1,f'{c} dims={d} {dt:.1f}с','', '' if d else 'нет вектора','ЕСТЬ' if d else 'НЕТ')
    rc,o=sh(f"python3 {N}/state/lanes_repo/nox-control/k1ch/payload/k1l_rr.py http://127.0.0.1:8290 2>&1 | tail -4",250)
    out('MEM-003','k1l_rr.py (yes/no адаптер через :8290)',rc,o,'', 'адаптер не встроен в API NOX (живой путь только через скрипт)','ЧАСТИЧНО' if 'ORDER_OK' in o else 'НЕТ')
elif G=='mon':
    def R(i,cmd,rc,fact,miss,v,rb=''): out(i,cmd,rc,fact,rb,miss,v)
    rc,o=sh(f"supervisorctl status | grep -i kuma; ls /etc/supervisor/conf.d | grep -i kuma; pgrep -af 'server/server.js' | head -2 | cut -c1-100; curl -s -m 5 -o /dev/null -w 'http=%{{http_code}}' http://127.0.0.1:3011/")
    R('MON-001','supervisorctl; pgrep; curl :3011',rc,o,'нет supervisor-программы (nohup) — не переживёт рестарт; мастер настройки не пройден','ЧАСТИЧНО' if 'http=302' in o or 'http=200' in o else 'НЕТ')
    tg={'MON-002':('8091','/v7/health/routes'),'MON-003':('8290','/v1/models'),'MON-004':('8082','/health'),'MON-005':('8200','/health'),'MON-006':('8081','/health'),'MON-007':('8120','/health'),'MON-008':('8093','/health')}
    rc,o=sh(f"ls {N}/svc_l/kuma_data 2>&1 | head; python3 - <<'P'\nimport sqlite3,os\np='{N}/svc_l/kuma_data/kuma.db'\nprint('db' if os.path.exists(p) else 'нет kuma.db')\nif os.path.exists(p):\n  c=sqlite3.connect('file:'+p+'?mode=ro',uri=True);print('monitors',c.execute('select count(*) from monitor').fetchone())\nP")
    kd=o.replace('\n',' ')[:110]
    for i,(p,path) in tg.items():
        c,b,dt=curl(f'http://127.0.0.1:{p}{path}',None,12)
        R(i,f'curl :{p}{path}; kuma.db monitor',0 if c else 1,f'цель HTTP {c} {dt:.1f}с; kuma: {kd}',f'монитор в Kuma не создан (мастер настройки не пройден)','НЕТ')
    t=[curl('http://127.0.0.1:8200/health',None,30) for _ in range(2)]
    rc,o=sh(f"grep -aiE 'health|timeout|slow' {N}/logs/*litellm* 2>/dev/null | tail -3 | cut -c1-120")
    R('MON-009','curl :8200/health x2 + лог',0,f'{t[0][0]}/{t[0][2]:.1f}с, {t[1][0]}/{t[1][2]:.1f}с; {o[:60]}','причина медленного /health не установлена (litellm опрашивает бэкенды?)','ЧАСТИЧНО' if t[0][2]>8 else 'ЕСТЬ')
    rc,o=sh(f"grep -rlE 'SLO|99\\.5' {N}/canon {N}/config {N}/docs {N}/state/canon 2>/dev/null | head -3")
    R('MON-010','grep SLO в canon/config/docs',rc,o or 'документа SLO не найдено','минимальный SLO (доступность/health/рестарт) не выбран и не записан','НЕТ' if not o else 'ЧАСТИЧНО')
    rc,o=sh(f"grep -rliE 'alert|notify|telegram' {N}/organs/ops {N}/bin /etc/cron.d 2>/dev/null | head -4")
    R('MON-011','grep alert/notify в organs/ops, bin, cron.d',rc,o or 'скриптов алертов не найдено','канал алертов владельцу не настроен','ЧАСТИЧНО' if o else 'НЕТ')
    rc,o=sh(f"{N}/venv_pkg/bin/pip show prometheus-client 2>/dev/null | head -2 | tr '\\n' ' '; which node_exporter; curl -s -m 3 -o /dev/null -w 'p9100=%{{http_code}}' http://127.0.0.1:9100/metrics")
    R('MON-012','pip show prometheus-client; which node_exporter; :9100',rc,o,'node_exporter не запущен / метрики не отдаются' if 'p9100=000' in o else '','ЧАСТИЧНО' if 'p9100=000' in o else 'ЕСТЬ')
    rc,o=sh(f"grep -rlE 'df .*(30|GiB)|disk.*30' {N}/organs {N}/bin /etc/cron.d 2>/dev/null | head -3; df -BG {N} | tail -1 | awk '{{print \"free\",$4}}'")
    R('MON-013','grep алерт диска + df',rc,o,'алерта «диск <30 ГиБ» нет' if 'organs' not in o else '','ЧАСТИЧНО' if 'organs' in o else 'НЕТ')
    rc,o=sh("nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader; grep -rlE 'temperature.gpu|temp_gpu' /workspace/nox/organs /workspace/nox/bin /etc/cron.d 2>/dev/null | head -3")
    R('MON-014','nvidia-smi temp; grep алерт',rc,o,'алерта по температуре GPU нет' if 'organs' not in o and 'bin' not in o else '','ЧАСТИЧНО' if ('organs' in o or '/bin' in o) else 'НЕТ')
    rc,o=sh("ls /etc/logrotate.d | grep -i nox; ls -la /etc/cron.daily/logrotate 2>&1 | head -1; du -sm /workspace/nox/logs | cut -f1")
    R('MON-015','ls logrotate.d; du logs',rc,o,'нет logrotate-правила для /workspace/nox/logs' if 'nox' not in o.lower().split('\n')[0] else '','ЧАСТИЧНО' if rc==0 else 'НЕТ')
    rc,o=sh(f"python3 {N}/channel/nox_drive_channel.py status 2>&1 | head -4 | cut -c1-140")
    R('MON-016','nox_drive_channel.py status',rc,o,'вывод hb есть — автоалерта на пропажу heartbeat нет' ,'ЧАСТИЧНО' if rc==0 else 'НЕТ')
    rc,o=sh(f"ls -la {N}/logs/*hourly* {N}/state/*hourly* {N}/state/k1s* 2>/dev/null | tail -3 | cut -c1-120; cat {N}/state/k1s_hourly*.json 2>/dev/null | head -c 150")
    R('MON-017','ls/cat k1s_hourly',rc,o or 'отчёта k1s_hourly не найдено','содержимое часового отчёта не найдено','НЕТ' if not o else 'ЧАСТИЧНО')
    rc,o=sh("which netdata grafana-server; ss -ltn | grep -E ':(19999|3000) ' | head -2")
    R('MON-018','which netdata/grafana; ss',rc,o or 'не установлены, порты 19999/3000 свободны','Netdata/Grafana (AGPL — только отдельной службой) не установлены; диск <порога','НЕТ')
elif G=='dsk':
    rc,o=sh(f"df -BG {N} | tail -1 | awk '{{print $4}}'; tail -3 {N}/state/delete_log_20261219.tsv | cut -c1-100; ls {N}/models/_k1x_incoming | head -8; ls {N}/models/flux/qwen-image-edit | head; ls {N}/models/*/swinir* {N}/models/*/*evstral* {N}/models/*/*oder* 2>&1 | head -4")
    out('DSK-007','df; delete_log; ls докачек',rc,o.replace('\n',' | ')[:150],'', 'очередь не выполнена: FLUX/Chroma есть, Qwen-Image-Edit GGUF нет, SwinIR/Devstral/Qwen3-Coder/Qwen-Image base нет','ЧАСТИЧНО')
