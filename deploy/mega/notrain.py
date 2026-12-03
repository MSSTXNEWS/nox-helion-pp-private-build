# -*- coding: utf-8 -*-
import os,glob,time,json,subprocess
ROOT="/workspace/nox"; ST=ROOT+"/state"
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout
ts=time.strftime("%Y%m%d_%H%M%S"); os.makedirs(ST,exist_ok=True)
# 1 глушим тренеры (self_build = ночной оркестратор обучения)
killed=[]
for p in ("autotrain","accelerate launch","torchrun","peft","trl","SFTTrainer","train_lora","self_build","dpo5_daily","training_intervals"):
    if sh("pkill -f '%s' 2>/dev/null && echo 1"%p).strip(): killed.append(p)
# 2 чистим очередь обучения (бэкап)
qf=ST+"/train_queue.jsonl"
if os.path.exists(qf):
    sh("cp '%s' '%s.bak_notrain_%s' 2>/dev/null"%(qf,qf,ts)); open(qf,"w").write("")
# 3 флаги стоп
open(ST+"/phase.txt","w").write("serve")
open(ST+"/NO_TRAIN","w").write(u"обучение ПОЛНОСТЬЮ остановлено до запуска NOX (приказ владельца 03.12). Снять: rm этот файл.\n")
open(ST+"/train_paused.json","w").write(json.dumps({"paused":True,"reason":"полный стоп до запуска NOX","ts":int(time.time())},ensure_ascii=False))
# 4 guard на тренер-скрипты (бэкап + ранний выход при NO_TRAIN)
targets=[]
for pat in ("agent/autotrain/*.sh","agent/autotrain/*.py","ops/nano_lora/self_build.py","ops/dpo/dpo5_daily.py","ops/training_intervals.py","ops/cleanup_training_checkpoints.py","ops/cleanup_training_snapshots.py"):
    targets+=glob.glob(ROOT+"/"+pat)
guard_sh='[ -f /workspace/nox/state/NO_TRAIN ] && { echo "NOX: обучение на паузе до запуска"; exit 0; }'
guard_py='import os as _o,sys as _s\nif _o.path.exists("/workspace/nox/state/NO_TRAIN"):\n    print("NOX: обучение на паузе до запуска"); _s.exit(0)'
done=[]
for f in sorted(set(targets)):
    try:
        src=open(f).read()
        if "state/NO_TRAIN" in src: done.append(os.path.basename(f)+"(уже)"); continue
        sh("cp '%s' '%s.bak_notrain_%s' 2>/dev/null"%(f,f,ts))
        lines=src.split("\n")
        g=guard_sh if f.endswith(".sh") else guard_py
        if lines and (lines[0].startswith("#!") or "coding" in lines[0] or lines[0].startswith("# -*-")):
            new="\n".join([lines[0],g]+lines[1:])
        else:
            new=g+"\n"+src
        open(f,"w").write(new); done.append(os.path.basename(f))
    except Exception as e:
        done.append(os.path.basename(f)+"!err")
print("убиты тренеры:", ", ".join(killed) or "-")
print("очередь обучения очищена (бэкап .bak_notrain)")
print("флаги: phase=serve, NO_TRAIN, train_paused.json")
print("guard поставлен (бэкап .bak_notrain):", ", ".join(done) or "скриптов не найдено")
print("GPU:", sh("nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null").strip())
print("ИТОГ: обучение ПОЛНОСТЬЮ остановлено до запуска NOX. Включить обратно: rm /workspace/nox/state/NO_TRAIN")
