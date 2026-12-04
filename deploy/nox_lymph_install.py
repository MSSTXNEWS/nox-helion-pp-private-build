# nox_lymph_install.py — разворачивание NOX «ЛИМФА» (авто-очистка диска 24/7). Идемпотентно. Запуск: python3 -I nox_lymph_install.py [--from-slot]
# Делает: копирует демон в ops/; пишет дефолтный state/lymph.json (ТОЛЬКО если файла нет; enabled=false => DRY-RUN); пишет supervisor-программу
# nox_lymph (autostart/autorestart); обновляет и перезапускает nox_channels (11-й канал «ЛИМФА»); ждёт первый DRY-RUN отчёт control_reports/lymph.txt.
# НЕ включает живое удаление, ничего не удаляет, ключи/обучение не трогает. Откат: supervisorctl stop nox_lymph; rm <conf.d>/nox_lymph.conf; supervisorctl update.
import os, re, sys, glob, json, shutil, subprocess, time
R = os.environ.get("NOX_ROOT", "/workspace/nox"); D = R + "/control_repo/deploy"; OPS = R + "/ops"; ST = R + "/state"; CR = R + "/control_reports"
HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(D + "/nox_lymph_daemon.py") and os.path.exists(HERE + "/nox_lymph_daemon.py"): D = HERE      # запуск из чужого клона
def sh(c, t=90):
    try:
        p = subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=t, stdin=subprocess.DEVNULL); return (p.stdout + p.stderr).strip()
    except Exception as e: return "ERR %s" % e
for d in (OPS, CR, ST, R + "/logs", R + "/agent/out", ST + "/lymph_manifest"): os.makedirs(d, exist_ok=True)
# 1) компиляция до копирования: битый файл в ops/ не ставим
for f in ("nox_lymph_daemon.py", "nox_channels_daemon.py"):
    r = sh("python3 -I -m py_compile %s/%s && echo OK" % (D, f), 60)
    if not r.endswith("OK"): print("HOLD: py_compile %s не прошёл: %s" % (f, r[-300:])); sys.exit(0)
for f in ("nox_lymph_daemon.py", "nox_channels_daemon.py"):
    if os.path.exists(D + "/" + f): shutil.copy(D + "/" + f, OPS + "/" + f)
print("скрипты скопированы в", OPS)
# 2) дефолтный конфиг: существующий НЕ трогаем (владелец мог включить enabled:true)
CFG = ST + "/lymph.json"
DEF = {"enabled": False, "period_s": 180, "start_clean_pct": 85, "target_pct": 75, "hard_warn_pct": 95, "shm_start_pct": 85, "max_pass_s": 900, "min_age_s": 900, "big_mb": 500,
       "tmp_age_h": 24, "rotated_log_days": 7, "log_max_mb": 100, "log_keep_tail_mb": 5, "keep_reports": 100, "report_min_age_h": 24, "keep_backups": 3, "backup_min_age_h": 24,
       "backup_dirs": [], "tier1": True, "tier2": True, "tier3": True, "tier2_min_age_h": 6, "broken_min_age_h": 2, "partial_mapped_min_age_h": 2, "shm_orphan_min_age_h": 1,
       "sha_budget_gb": 4, "dup_min_mb": 100, "extra_protect": [], "extra_protect_files": [], "dryrun_rescan_s": 1800, "require_full_proc_view": True, "report_top": 15,
       "walk_limit_files": 400000,
       "_README": "enabled=false => DRY-RUN (только план в control_reports/lymph.txt). enabled=true => живое удаление Уровней 1-2 при диске >= start_clean_pct до target_pct. Уровень 3 — только предложения (state/lymph_proposals.json)."}
if not os.path.exists(CFG): open(CFG, "w").write(json.dumps(DEF, ensure_ascii=False, indent=1)); print("создан", CFG, "(enabled=false, DRY-RUN)")
else:
    try: print("конфиг уже есть, не трогаю: enabled=%s" % json.load(open(CFG)).get("enabled"))
    except Exception: print("конфиг уже есть (нечитаем — демон возьмёт дефолты и покажет предупреждение)")
# 3) supervisor
hit = sh("grep -rl 'program:' /etc/supervisor /etc/supervisord.d 2>/dev/null | grep -E '\\.conf$' | head -1")
CONF = os.path.dirname(hit) if hit else "/etc/supervisor/conf.d"
if not os.path.isdir(CONF): CONF = "/etc/supervisor/conf.d"
CONF = os.environ.get("NOX_SUPERVISOR_CONF", CONF)      # (для теста на фейковой ФС)
os.makedirs(CONF, exist_ok=True); print("supervisor conf.d:", CONF)
body = ("[program:nox_lymph]\ncommand=/bin/bash -lc 'cd %s && exec nice -n 10 python3 -I ops/nox_lymph_daemon.py'\nautostart=true\nautorestart=true\nstartretries=999\nstartsecs=5\n"
        "stopwaitsecs=30\nstopasgroup=false\ndirectory=%s\nstdout_logfile=%s/agent/out/nox_lymph.log\nstdout_logfile_maxbytes=5MB\nstdout_logfile_backups=2\nredirect_stderr=true\n") % (R, R, R)
cp = CONF + "/nox_lymph.conf"; old = open(cp).read() if os.path.exists(cp) else None
if old != body: open(cp, "w").write(body); print("записан", cp)
else: print("без изменений", cp)
print(sh("timeout 60 supervisorctl reread | tail -3")); print(sh("timeout 120 supervisorctl update | tail -5", 130))
print(sh("timeout 40 supervisorctl start nox_lymph 2>&1 | tail -1"))
# 4) канал №11 в nox_channels: свежий демон каналов -> перезапуск (он подхватит проверку nox_lymph)
chs = sh("timeout 20 supervisorctl status nox_channels 2>&1")
if "nox_channels" in chs and "no such" not in chs.lower():
    print(sh("timeout 60 supervisorctl restart nox_channels 2>&1 | tail -2", 70))
else: print("nox_channels в supervisor нет: канал Лимфы появится после bash deploy/nox_channels_bootstrap.sh")
# 5) первый отчёт (DRY-RUN): демон делает его сам первым проходом; если демона нет — разовый прогон в фоне
t0 = time.time(); alive = "RUNNING" in sh("timeout 20 supervisorctl status nox_lymph 2>&1")
if not alive:
    subprocess.Popen(["bash", "-c", "nohup setsid python3 -I %s/nox_lymph_daemon.py --once --dry-run >> %s/agent/out/nox_lymph_once.log 2>&1 &" % (OPS, R)], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("supervisor не RUNNING: разовый --once --dry-run в фоне")
while time.time() - t0 < (80 if "--from-slot" in sys.argv else 120):
    try:
        if os.path.getmtime(CR + "/lymph.txt") > t0 - 2:
            tx = open(CR + "/lymph.txt", encoding="utf-8", errors="replace").read()
            if "конец прохода" in tx or "ниже порога" in tx: break
    except Exception: pass
    time.sleep(3)
print(sh("timeout 30 supervisorctl status | grep -E 'nox_lymph|nox_channels'"))
print(sh("grep -iE 'ЛИМФА|lymph' %s/channels.txt | head -3" % CR))
print("режим по умолчанию: DRY-RUN (enabled=false). Живое удаление: state/lymph.json -> \"enabled\": true. Отчёт: control_reports/lymph.txt")
