# nox_channels_daemon.py — служба «каналы навсегда» (24/7, под supervisor: программа nox_channels, autostart/autorestart).
# Каждые 30-60с проверяет 11 каналов (11-й — ЛИМФА nox_lymph) управления/отчётов (процесс/порт/свежесть файла) и перезапускает упавшие.
# Каждый канал — в своём try/except с таймаутом и backoff: один канал не роняет демон. Идемпотентен (flock), запуск под `python3 -I`.
# Пишет control_reports/channels.txt, state/channels.json и channels.html (в served-папку веба). Ничего не удаляет, ключи не трогает,
# обучение не запускает (никаких train/distill/finetune/lora/sft/dpo). Drive без creds = HOLD (не рестартуем впустую).
import os, sys, re, json, time, glob, html, signal, subprocess, traceback, fcntl
R = os.environ.get("NOX_ROOT", "/workspace/nox")
CR = R + "/control_reports"; ST = R + "/state"; OPS = R + "/ops"; LG = R + "/logs"
REPO_D = R + "/control_repo/deploy"; REPO_C = R + "/control_repo/control"
T0 = time.time()
PERIOD = int(os.environ.get("NOX_CHANNELS_PERIOD", "45"))
for d in (CR, ST, OPS, LG): os.makedirs(d, exist_ok=True)
def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def log(m):
    s = "%s %s" % (now(), m)
    try:
        open(LG + "/nox_channels.log", "a").write(s + "\n")
        if os.path.getsize(LG + "/nox_channels.log") > 2_000_000: os.replace(LG + "/nox_channels.log", LG + "/nox_channels.log.1")
    except Exception: pass
def sh(cmd, t=15):
    try:
        p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=t, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired: return 124, "timeout"
    except Exception as e: return 1, str(e)
def spawn(cmd, tag):
    """фоновый запуск, отдельная process-group, вывод в лог; демон не ждёт"""
    try:
        subprocess.Popen(["bash", "-lc", cmd], stdout=open(LG + "/nox_channels_%s.log" % tag, "a"), stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True, cwd=R)
        return True
    except Exception as e: log("spawn %s fail: %s" % (tag, e)); return False
def pg(rx):
    rc, o = sh("pgrep -f '%s' | head -3" % rx, 8); return [x for x in o.split() if x.isdigit()]
def age(p):
    try: return time.time() - os.path.getmtime(p)
    except Exception: return 1e9
def atomic(p, s):
    try:
        t = p + ".tmp"; open(t, "w").write(s); os.replace(t, p)
    except Exception as e: log("write %s: %s" % (p, e))
def http(url, t=5):
    rc, o = sh("curl -s -o /dev/null -m %d -w '%%{http_code}' %s" % (t, url), t + 3); return o.strip()[-3:]
def listen(port):
    rc, o = sh("(ss -ltn 2>/dev/null || netstat -ltn 2>/dev/null) | grep -E '[:.]%s[[:space:]]'" % port, 8); return rc == 0 and bool(o.strip())
def sup(args, t=60): return sh("timeout %d supervisorctl %s" % (t, args), t + 5)
def sup_state(name):
    rc, o = sup("status " + name, 20)
    if name not in o or "no such" in o.lower(): return "ABSENT"
    return (o.split() + ["?", "?"])[1]
_WD = [None]
def webdir():
    if _WD[0] and os.path.isdir(_WD[0]): return _WD[0]
    wd = R + "/webserve"
    if not os.path.isdir(wd):
        rc, o = sh("find %s -maxdepth 3 -name index.html 2>/dev/null | grep -iE 'webserve|web-live|rezonans|serve' | head -1" % R, 20)
        wd = os.path.dirname(o.strip()) if o.strip() else R + "/pub"
    _WD[0] = wd; os.makedirs(wd, exist_ok=True); return wd
# --- каналы: каждый check() -> (state, detail), state in ALIVE|DEAD|HOLD ; revive() -> текст действия
def page_chan(procrx, fname, slot, script):
    def check():
        pr = pg(procrx); a = age(webdir() + "/" + fname); code = http("http://127.0.0.1:8080/" + fname)
        ok = bool(pr) and a < 180
        return ("ALIVE" if ok else "DEAD"), "proc=%s файл=%ds http8080=%s" % (",".join(pr) or "нет", min(a, 99999), code)
    def revive():
        if os.path.exists(OPS + "/" + script):
            spawn("cd %s && nohup setsid bash ops/%s >/dev/null 2>&1 &" % (R, script), "page"); return "старт ops/" + script
        spawn("cd %s && timeout 150 bash %s/slot%d.cmd" % (R, REPO_C, slot), "page"); return "повтор slot%d.cmd" % slot
    return check, revive
def c_poller():
    def check():
        s = sup_state("nox_control_poll"); a = age(ST + "/poller.hb")
        ok = s == "RUNNING" and a < 1300
        return ("ALIVE" if ok else "DEAD"), "supervisor=%s heartbeat=%ds" % (s, min(a, 99999))
    def revive():
        s = sup_state("nox_control_poll")
        if s == "ABSENT": return "программы нет — её ставит nox_channels_install.py"
        sup("restart nox_control_poll" if s == "RUNNING" else "start nox_control_poll", 40); return "supervisorctl (re)start nox_control_poll"
    return check, revive
def c_reports():
    def check():
        w = os.access(CR, os.W_OK); a = min([age(f) for f in glob.glob(CR + "/slot*.txt")] or [1e9])
        return ("ALIVE" if w else "DEAD"), "writable=%s свежий слот-отчёт %dмин назад (нужны новые слоты — это не отказ)" % (w, min(a, 9e6) // 60)
    def revive(): os.makedirs(CR, exist_ok=True); return "mkdir control_reports"
    return check, revive
def c_bridge():
    def check():
        a = age(CR + "/bridge_heartbeat.txt"); ssh = bool(pg("[s]shd")) or listen(22)
        return ("ALIVE" if (a < 180 and ssh) else "DEAD"), "heartbeat=%ds sshd=%s (ПК тянет scp control_reports/ и bridge_manifest.txt)" % (min(a, 99999), ssh)
    def revive():
        if not (pg("[s]shd") or listen(22)): sh("service ssh start 2>&1 || /usr/sbin/sshd 2>&1", 20); return "попытка запуска sshd"
        return "heartbeat пишет сам демон"
    return check, revive
def c_drive():
    def check():
        j = {}
        try: j = json.load(open(ST + "/drive_sync.json"))
        except Exception: pass
        if not os.path.exists(OPS + "/drive_sync.py") and not j: return "HOLD", "drive_sync ещё не ставился (slot33) — HOLD"
        if not j.get("method"): return "HOLD", "нет Drive-creds на сервере (rclone remote типа drive на личном аккаунте) — HOLD, нужен владелец"
        a = age(ST + "/drive_sync.json"); pr = pg("[d]rive_sync\\.sh")
        return ("ALIVE" if (pr and a < 240) else "DEAD"), "method=%s proc=%s state=%ds err=%s" % (j.get("method"), ",".join(pr) or "нет", min(a, 99999), str(j.get("upload_err", ""))[:80])
    def revive():
        if os.path.exists(OPS + "/drive_sync.sh"):
            spawn("cd %s && nohup setsid bash ops/drive_sync.sh >/dev/null 2>&1 &" % R, "drive"); return "старт ops/drive_sync.sh"
        spawn("cd %s && timeout 300 bash %s/slot33.cmd" % (R, REPO_C), "drive"); return "повтор slot33.cmd"
    return check, revive
def c_upcycle():
    def check():
        pr = pg("[n]ox_up_cycle\\.sh"); a = age(CR + "/all_up.txt")
        return ("ALIVE" if (pr and a < 2700) else "DEAD"), "proc=%s all_up=%dс up_status=%dс" % (",".join(pr) or "нет", min(a, 99999), min(age(CR + "/up_status.txt"), 99999))
    def revive():
        src = REPO_D + "/nox_up_cycle.sh"
        if os.path.exists(src): sh("cp -f %s %s/nox_up_cycle.sh; cp -f %s/nox_up_status.sh %s/nox_up_status.sh; cp -f %s/nox_all_up.sh %s/nox_all_up.sh" % (src, OPS, REPO_D, OPS, REPO_D, OPS), 10)
        spawn("cd %s && nohup setsid bash ops/nox_up_cycle.sh >/dev/null 2>&1 &" % R, "upcycle"); return "старт ops/nox_up_cycle.sh"
    return check, revive
def c_watch():
    def check():
        s = sup_state("nox_bringup_watch"); pr = pg("[n]ox_bringup_all\\.py --watch")
        return ("ALIVE" if (s == "RUNNING" or pr) else "DEAD"), "supervisor=%s proc=%s" % (s, ",".join(pr) or "нет")
    def revive():
        s = sup_state("nox_bringup_watch")
        if s != "ABSENT": sup("start nox_bringup_watch", 40); return "supervisorctl start nox_bringup_watch"
        sh("cp -f %s/nox_bringup_all.py %s/nox_bringup_all.py" % (REPO_D, OPS), 10)
        spawn("cd %s && NOX_DEPLOY_DIR=%s nohup setsid python3 -I ops/nox_bringup_all.py --watch >>control_reports/bringup_watch.txt 2>&1 &" % (R, REPO_D), "watch"); return "nohup nox_bringup_all.py --watch"
    return check, revive
def c_lymph():
    """канал 11: ЛИМФА (авто-очистка диска). Жива = supervisor RUNNING и heartbeat state/lymph.hb свежий (демон бьёт ~каждые 30с)."""
    def check():
        s = sup_state("nox_lymph"); a = age(ST + "/lymph.hb")
        if s == "ABSENT" and not os.path.exists(OPS + "/nox_lymph_daemon.py"): return "HOLD", "Лимфа ещё не ставилась (slot175 / nox_lymph_install.py) — HOLD"
        mode = "?"
        try: mode = json.load(open(ST + "/lymph.json")).get("enabled") is True and "LIVE" or "DRY-RUN"
        except Exception: pass
        return ("ALIVE" if (s == "RUNNING" and a < 240) else "DEAD"), "supervisor=%s heartbeat=%ds режим=%s отчёт=lymph.txt %dмин" % (s, min(a, 99999), mode, min(age(CR + "/lymph.txt"), 9e6) // 60)
    def revive():
        s = sup_state("nox_lymph")
        if s == "ABSENT":
            spawn("cd %s && timeout 170 bash %s/slot175.cmd" % (R, REPO_C), "lymph"); return "повтор slot175.cmd (установка Лимфы)"
        sup("restart nox_lymph" if s == "RUNNING" else "start nox_lymph", 40); return "supervisorctl (re)start nox_lymph"
    return check, revive
def c_self():
    def check():
        a = age(CR + "/channels.txt")
        return ("ALIVE" if (a < 240 or time.time() - T0 < 120) else "DEAD"), "channels.txt=%ds; демон pid=%d (supervisor nox_channels: %s)" % (min(a, 99999), os.getpid(), sup_state("nox_channels"))
    def revive(): return "пишется каждым циклом демона; демон поднимает supervisor"
    return check, revive
CH = [("poller", "Поллер nox_control_poll (приём команд)") + c_poller(),
      ("reports", "control_reports/* (вывод)") + c_reports(),
      ("status", "/status.html (slot21)") + page_chan("[s]tatus_page\\.sh", "status.html", 21, "status_page.sh"),
      ("tasks", "/tasks.html (slot22)") + page_chan("[t]asks_page\\.sh", "tasks.html", 22, "tasks_page.sh"),
      ("reportspage", "/reports.html (slot32)") + page_chan("[r]eports_page\\.sh", "reports.html", 32, "reports_page.sh"),
      ("bridge", "PC-мост (control_reports свежие, ПК тянет scp)") + c_bridge(),
      ("drive", "Google Drive sync (NOX_SERVER_REPORT.*)") + c_drive(),
      ("upcycle", "up_status.txt / all_up.txt (цикл сводки)") + c_upcycle(),
      ("watch", "nox_bringup_watch (сторож подъёма)") + c_watch(),
      ("channels", "channels.html + channels.txt (сводка каналов)") + c_self(),
      ("lymph", "ЛИМФА nox_lymph (авто-очистка диска, lymph.txt)") + c_lymph()]
FAILS = {}; LASTREV = {}
def bridge_beat():
    try:
        fs = sorted([f for f in glob.glob(CR + "/*.txt") if not f.endswith("bridge_heartbeat.txt")], key=os.path.getmtime, reverse=True)[:60]
        atomic(CR + "/bridge_manifest.txt", "# manifest %s\n" % now() + "\n".join("%d\t%d\t%s" % (os.path.getmtime(f), os.path.getsize(f), os.path.basename(f)) for f in fs) + "\n")
        atomic(CR + "/bridge_heartbeat.txt", "alive %s pid=%d\n" % (now(), os.getpid()))
    except Exception as e: log("bridge_beat: %s" % e)
def cycle():
    bridge_beat(); rows = []
    for key, title, check, revive in CH:
        try:
            st, det = check(); act = ""
            if st == "DEAD":
                n = FAILS.get(key, 0) + 1; FAILS[key] = n
                wait = 60 if n <= 5 else 300                    # backoff: после 5 неудач — раз в 5 минут
                if time.time() - LASTREV.get(key, 0) >= wait:
                    LASTREV[key] = time.time()
                    try: act = revive(); log("REVIVE %s (#%d): %s | %s" % (key, n, act, det))
                    except Exception: act = "revive err"; log("revive %s: %s" % (key, traceback.format_exc()[-300:]))
            else: FAILS[key] = 0
        except Exception:
            st, det, act = "DEAD", "check err: " + traceback.format_exc()[-160:].replace("\n", " "), ""
            log("check %s: %s" % (key, det))
        rows.append({"key": key, "title": title, "state": st, "detail": det, "action": act, "fails": FAILS.get(key, 0)})
    return rows
def write_out(rows):
    al = sum(r["state"] == "ALIVE" for r in rows); ho = sum(r["state"] == "HOLD" for r in rows); de = sum(r["state"] == "DEAD" for r in rows)
    head = "ЖИВО %d/%d, HOLD %d, МЁРТВО %d" % (al, len(rows), ho, de)
    t = "=== NOX CHANNELS %s ===\n%s  (обновление каждые ~%dс)\n" % (now(), head, PERIOD)
    for i, r in enumerate(rows, 1):
        t += "%02d %-6s %-52s %s%s\n" % (i, r["state"], r["title"], r["detail"][:160], ("  -> " + r["action"]) if r["action"] else "")
    atomic(CR + "/channels.txt", t); atomic(ST + "/channels.json", json.dumps({"time": now(), "summary": head, "channels": rows}, ensure_ascii=False))
    col = {"ALIVE": "#3ddc84", "HOLD": "#ffc247", "DEAD": "#ff5d5d"}
    h = ['<!doctype html><html><head><meta charset=utf-8><meta http-equiv=refresh content=30><title>NOX CHANNELS</title></head><body style="background:#0b0b10;color:#cfd3dc;font:13px/1.55 ui-monospace,monospace;padding:16px">',
         "<h2>NOX CHANNELS  %s</h2><p>%s</p><table cellpadding=6 style='border-collapse:collapse'>" % (now(), html.escape(head))]
    for i, r in enumerate(rows, 1):
        h.append("<tr style='border-bottom:1px solid #222'><td>%02d</td><td style='color:%s;font-weight:bold'>%s</td><td>%s</td><td>%s%s</td></tr>" % (
            i, col[r["state"]], r["state"], html.escape(r["title"]), html.escape(r["detail"]), (" &rarr; " + html.escape(r["action"])) if r["action"] else ""))
    h.append("</table></body></html>")
    try: atomic(webdir() + "/channels.html", "".join(h))
    except Exception as e: log("channels.html: %s" % e)
def main():
    lf = open(ST + "/channels.lock", "w")
    try: fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception: print("nox_channels уже запущен — выхожу"); return
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(0))
    log("nox_channels старт pid=%d" % os.getpid()); once = "--once" in sys.argv
    while True:
        try: write_out(cycle())
        except Exception: log("cycle: " + traceback.format_exc()[-400:])
        if once: return
        time.sleep(PERIOD)
if __name__ == "__main__": main()
