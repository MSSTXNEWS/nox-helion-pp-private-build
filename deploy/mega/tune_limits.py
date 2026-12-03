# -*- coding: utf-8 -*-
import glob,re,os,time,shutil,subprocess,urllib.request,json
R="/workspace/nox"; ts=time.strftime("%Y%m%d_%H%M%S")
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout
files=[f for f in glob.glob(R+"/serve/llama-swap.yaml")+glob.glob(R+"/ops/advisor_serve.sh") if os.path.exists(f)]
print("== ТЕКУЩИЕ лимиты ==")
for f in files:
    print("--",os.path.basename(f),"--")
    print(sh("grep -niE 'reasoning-budget|-c [0-9]+|n-predict|max_tokens|ctx' '%s' | head -20"%f) or "(ключей нет)")
def swap_ok():
    try:
        r=urllib.request.urlopen("http://127.0.0.1:8200/v1/models",timeout=8).read().decode()
        return '"data"' in r or '"id"' in r
    except: return False
before=swap_ok()
patched=[]
for f in files:
    src=open(f).read(); orig=src
    src=re.sub(r'--reasoning-budget\s+\d+','--reasoning-budget 8192',src)
    src=re.sub(r'(-c)\s+(\d+)', lambda m: m.group(1)+' 16384' if int(m.group(2))<16384 else m.group(0), src)
    if src!=orig:
        shutil.copy2(f,f+".bak_limits_"+ts); open(f,"w").write(src); patched.append(os.path.basename(f))
print("\nправлено (бэкап .bak_limits_%s):"%ts, ", ".join(patched) or "нечего")
if patched:
    print("рестарт свопа...")
    sh("pkill -f llama-swap 2>/dev/null; pkill -f 'llama_swap' 2>/dev/null; sleep 3")
    sh("cd %s && nohup bash ops/advisor_serve.sh >agent/out/swap_restart.log 2>&1 & "%R) if os.path.exists(R+"/ops/advisor_serve.sh") else None
    # своп сам поднимается супервайзером; ждём
    ok=False
    for _ in range(12):
        time.sleep(5)
        if swap_ok(): ok=True; break
    if ok:
        print(">> своп поднялся с новыми лимитами (reasoning-budget 8192, ctx 16384)")
    elif before:
        print(">> своп НЕ поднялся — откатываю бэкапы")
        for f in files:
            b=f+".bak_limits_"+ts
            if os.path.exists(b): shutil.copy2(b,f)
        print("откат сделан; своп держат надзиратели")
    else:
        print(">> своп и до правки не отвечал (нестабилен) — лимиты применятся, когда надзиратели его поднимут")
print("\n== что осталось для тела/чата (поправлю точечно) ==")
for f in glob.glob(R+"/web_server.py")+glob.glob(R+"/**/chat_core.py",recursive=True)[:2]:
    print("--",f.replace(R+"/",""),"--"); print(sh("grep -niE 'max_tokens|n_predict|max_new|num_predict' '%s'|head -6"%f) or "(нет)")
