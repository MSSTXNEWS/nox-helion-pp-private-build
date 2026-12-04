# nox_channels_install.py — «каналы навсегда»: ставит демон nox_channels + фикс-поллер в supervisor (autostart/autorestart, переживают ребут),
# копирует скрипты в ops/, запускает мегаподъём + Лист 2 в фоне. Идемпотентно. Запуск: python3 -I nox_channels_install.py [--from-slot]
# --from-slot: вызвано из слота поллера -> конфиг самого поллера НЕ трогаем (не убить исполняющийся слот). Обучение НЕ включается.
import os, re, sys, glob, shutil, subprocess, time
R = "/workspace/nox"; D = R + "/control_repo/deploy"; C = R + "/control_repo/control"; OPS = R + "/ops"
FS = "--from-slot" in sys.argv
def sh(c, t=90):
    try:
        p = subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=t, stdin=subprocess.DEVNULL); return (p.stdout + p.stderr).strip()
    except Exception as e: return "ERR %s" % e
for d in (OPS, OPS + "/nox_manager", R + "/control_reports", R + "/state", R + "/logs", R + "/agent/out"): os.makedirs(d, exist_ok=True)
for f in ("nox_channels_daemon.py", "nox_up_cycle.sh", "nox_up_status.sh", "nox_all_up.sh", "nox_bringup_all.py", "nox_control_poll.py", "ram_budget.py"):
    if os.path.exists(D + "/" + f):
        shutil.copy(D + "/" + f, OPS + "/" + f)
        if f.endswith(".sh"): os.chmod(OPS + "/" + f, 0o755)
shutil.copy(D + "/nox_control_poll.py", OPS + "/nox_manager/nox_control_poll.py")   # обе копии: ops/ и ops/nox_manager/
print("скрипты скопированы в", OPS)
# каталог конфигов supervisor (без грепа по /workspace — там сотни ГБ)
hit = sh("grep -rl 'program:' /etc/supervisor /etc/supervisord.d 2>/dev/null | grep -E '\\.conf$' | head -1")
CONF = os.path.dirname(hit) if hit else "/etc/supervisor/conf.d"
if not os.path.isdir(CONF): CONF = "/etc/supervisor/conf.d"
os.makedirs(CONF, exist_ok=True); print("supervisor conf.d:", CONF)
PYB = R + "/venv/bin/python" if os.path.exists(R + "/venv/bin/python") else "python3"
def put(path, body):
    old = open(path).read() if os.path.exists(path) else None
    if old != body: open(path, "w").write(body); print("записан", path); return True
    print("без изменений", path); return False
SECT = "\nautostart=true\nautorestart=true\nstartretries=999\nstartsecs=5\ndirectory=%s\n" % R
put(CONF + "/nox_channels.conf", "[program:nox_channels]\ncommand=/bin/bash -lc 'cd %s && exec python3 -I ops/nox_channels_daemon.py'" % R + SECT +
    "stopasgroup=false\nstdout_logfile=%s/agent/out/nox_channels.log\nredirect_stderr=true\n" % R)
POLLCMD = "command=/bin/bash -lc 'while true; do timeout -k 20 5400 %s -I %s/ops/nox_control_poll.py; sleep 30; done'" % (PYB, R)
if FS: print("poller conf: пропущен (--from-slot); его обновит бутстрап-команда владельца")
else:
    found = None
    for f in glob.glob(CONF + "/*.conf") + glob.glob("/etc/supervisor/*.conf"):
        try:
            if "[program:nox_control_poll]" in open(f).read(): found = f; break
        except Exception: pass
    new = "[program:nox_control_poll]\n" + POLLCMD + SECT + "stdout_logfile=%s/agent/out/nox_control_poll.log\nstderr_logfile=%s/agent/out/nox_control_poll.err\n" % (R, R)
    if found:
        t = open(found).read(); parts = re.split(r"(?m)^(?=\[)", t)
        parts = [new if p.startswith("[program:nox_control_poll]") else p for p in parts]
        put(found, "".join(parts))
    else: put(CONF + "/nox_control_poll.conf", new)
# ключевые программы: autostart/autorestart=true (кроме обучения)
KEY = re.compile(r"razum|brain|gateway|web8080|web_8080|body|llama|swap|nox_control_poll|selfwork|nox_bringup_watch|nox_channels"); SKIP = re.compile(r"train|distill|finetune|lora|sft|dpo")
for f in glob.glob(CONF + "/*.conf") + glob.glob("/etc/supervisor/*.conf"):
    try: t = open(f).read()
    except Exception: continue
    parts = re.split(r"(?m)^(?=\[program:)", t); ch = False
    for i, p in enumerate(parts):
        m = re.match(r"\[program:([^\]]+)\]", p)
        if not m or not KEY.search(m.group(1)) or SKIP.search(m.group(1)): continue
        for k in ("autostart", "autorestart"):
            if re.search(r"(?m)^%s\s*=\s*true" % k, p): continue
            p = re.sub(r"(?m)^%s\s*=.*$" % k, "%s=true" % k, p) if re.search(r"(?m)^%s\s*=" % k, p) else p.rstrip("\n") + "\n%s=true\n" % k
            ch = True
        parts[i] = p
    if ch: open(f, "w").write("".join(parts)); print("autostart/autorestart обновлены:", f)
print(sh("timeout 60 supervisorctl reread | tail -3"))
print(sh("timeout 120 supervisorctl update | tail -5", 130))
print(sh("timeout 40 supervisorctl start nox_channels | tail -1"))
# мегаподъём + Лист 2 + сводка — одной фоновой цепочкой (переживает слот/ssh). Обучение НЕ запускается.
chain = ("cd %s; timeout 600 bash %s/slot35.cmd; timeout 400 bash ops/nox_all_up.sh list2; timeout 100 bash ops/nox_all_up.sh report" % (R, C))
if not sh("pgrep -f '[n]ox_chain_up'"):
    subprocess.Popen(["bash", "-c", "exec -a nox_chain_up bash -c '%s' >> %s/control_reports/chain_up.txt 2>&1" % (chain, R)], start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("фон: slot35 (bringup+supervisor+up_status) -> Лист 2 -> all_up (лог control_reports/chain_up.txt)")
else: print("цепочка подъёма уже идёт")
time.sleep(8)
print(sh("timeout 30 supervisorctl status | grep -E 'nox_channels|nox_control_poll|nox_bringup_watch'"))
print(sh("python3 -I %s/nox_channels_daemon.py --once >/dev/null 2>&1; head -14 %s/control_reports/channels.txt" % (OPS, R), 90))
