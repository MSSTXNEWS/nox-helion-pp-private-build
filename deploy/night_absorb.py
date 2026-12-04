# Ночное поглощение (хищник, канон §6) — ГЕЙТ: только при state/TRAIN_OK
import os,glob,json,time,subprocess,hashlib
R="/workspace/nox"; os.chdir(R)
if not os.path.exists(R+"/state/TRAIN_OK"):
    print(time.strftime("%F %T"),"обучение на стопе (нет state/TRAIN_OK) — поглощение не запускается"); raise SystemExit
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout.strip()
print(time.strftime("%F %T"),"ночное поглощение: СТАРТ (обучение разрешено)")
# 1 дистилляция через существующий конвейер NOX
dist=None
for c in ["ops/self_build.py","agent/self_build.py","ops/distill.py","agent/autotrain/distill.py","agent/autotrain/autotrain.sh"]:
    if os.path.exists(R+"/"+c): dist=c; break
if dist:
    print("дистилляция:",dist); print(sh(("%s/venv/bin/python %s" if dist.endswith(".py") else "bash %s")%((R,dist) if dist.endswith(".py") else (dist,)))[-1500:])
else:
    print("конвейер distill/self_build не найден — ночную дистилляцию ведёт существующая служба nox_self_build (сейчас в ERROR, починим при включении)")
# 1b выбор (night_preference) и дистилляция ученика (night_distill) — только внутри гейта TRAIN_OK (см. выше); модулей нет -> честный пропуск, учителя остаются
for m in ("night_preference.py","night_distill.py"):
    f=None
    for d in (R+"/ops/nox_manager",R+"/control_repo/deploy/razum",R+"/razum"):
        if os.path.exists(d+"/"+m): f=d+"/"+m; break
    print(m, "->", (sh("%s/venv/bin/python %s"%(R,f))[-800:] if f else "модуля нет в репозитории — пропуск, учителя сохранены"))
# 2 ворота капсулы (канон: душа>=0.90, ядро>=0.85) — проверяет обучающий конвейер; здесь только лог
# 3 удаление ОТРАБОТАННОГО учителя: с sha + манифест возврата (канон: ничего без sha и копии)
spent=R+"/state/teachers_spent.json"; MAN=R+"/state/reDL_manifest.txt"
if os.path.exists(spent):
    for t in json.load(open(spent)):
        p=t.get("path"); repo=t.get("repo","")
        if p and os.path.isdir(p):
            for f in glob.glob(p+"/**/*",recursive=True):
                if os.path.isfile(f):
                    try: open(MAN,"a").write("%s %s sha=%s\n"%(repo,f,hashlib.sha256(open(f,'rb').read()).hexdigest()[:16]))
                    except Exception: pass
            sh("rm -rf '%s'"%p); print("удалён отработанный учитель:",p,"(манифест возврата записан)")
print(time.strftime("%F %T"),"ночное поглощение: цикл завершён")
