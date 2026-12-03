# -*- coding: utf-8 -*-
import os,glob,json,time,subprocess
W="/workspace"; R=W+"/nox"
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout
PY=R+"/venv/bin/python"
if not os.path.exists(PY): PY="python3"
START=("supervis","watchdog","krov","blood","serdce","serdtse","heart","puls","pulse","limfa","lymf","immun","keeper","nanny","angel","guard","orchestr","boot","init_","body","nox_body","advisor","gateway","svod","council","consilium","sovet","public","swap","llama","judge","reward","skywork","flux","comfy","photostudio","risov","draw","serve","runner","metabrain","metamozg","dyhan","breath","mozg","brain","rte","meta_","self_","soznan","lichnost","persona","dusha","soul","sensor","sens_","emotion","chuvstv","initiativ","sleep","letta","context","kontekst","holder","memory","pamyat")
SKIP=("test","setup","build","patch","integ","dl_","oneshot","bak","clean_once","_build","example","demo")
cands=sh("ls %s/ops/*.py %s/services/*.py %s/runners/*.py %s/*.py 2>/dev/null"%(R,R,R,R)).split()
started=[]; alive=[]; found_only=[]
for s in cands:
    b=os.path.basename(s).lower()
    if any(k in b for k in SKIP): continue
    is_runner = "/runners/" in s
    if not (is_runner or any(k in b for k in START)):
        found_only.append(os.path.basename(s)); continue
    run=sh("pgrep -fc '%s' 2>/dev/null"%s).strip()
    if run and run not in ("0",""):
        alive.append(os.path.basename(s))
    else:
        sh("cd %s && nohup %s '%s' >agent/out/$(basename '%s' .py).log 2>&1 & "%(R,PY,s,s))
        started.append(os.path.basename(s))
time.sleep(4)
print("== NOX САМО-ПРОВЕРКА ==")
print("ЗАПУЩЕНО сейчас :", ", ".join(started) or "(всё уже жило)")
print("УЖЕ ЖИЛО       :", ", ".join(alive) or "-")
if found_only:
    print("НАЙДЕНО, не трогал (одноразовые/утилиты):", ", ".join(found_only[:20]))
ports=sh("ss -ltn 2>/dev/null | grep -oE ':[0-9]+ ' | tr -d ' ' | sort -u | tr '\\n' ' '").strip()
print("== ПОРТЫ слушают ==", ports or "(ss недоступен)")
print("== ПРОЦЕССЫ NOX ==")
print(sh("pgrep -af 'nox|advisor|svod|gateway|llama|limfa|krov|serdce|heart|watchdog|judge|reward|skywork|flux|comfy|runner' 2>/dev/null | sed 's#/workspace/nox/##g' | awk '{print $1,$3,$4}' | head -40") or "(нет)")
print("== ДИСК ==", sh("df -h /workspace|tail -1").strip())
print("== GPU  ==", sh("nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null").strip() or "(nvidia-smi недоступен)")
try:
    st={"t":int(time.time()),"started":started,"alive":alive,"found_only":found_only,"ports":ports}
    os.makedirs(R+"/state",exist_ok=True)
    open(R+"/state/self_status.json","w").write(json.dumps(st,ensure_ascii=False))
    print("== state/self_status.json записан — NOX видит своё состояние ==")
except Exception as e:
    print("self_status err:",e)
print("ИТОГ: весь служебный код NOX поднят; надзиратели держат его сами. Утром: cat /workspace/nox/state/self_status.json")
