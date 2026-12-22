#!/usr/bin/env python3
"""NOX resource governor v2 (патч v9.1) — держит GPU в коридоре 90–95% ТОЛЬКО свободным ресурсом.
Приоритеты (канон): чат Slot 0 > STOP-3 > рой/мышление/осознанность NOX > фоновое заполнение (этот процесс).
FAIR-YIELD: свежий сигнал чата (state/orch/chat_hold, контракт K1 arbiter) -> все фоновые вызовы обрываются за <=2 с.
CHAT60: рост пула 0->1->3->6->10->15 только после >=60 с простоя чата. Резервы: VRAM>=3 GiB, RAM>=10 GiB, SSD>=22 GiB.
Нагрузка CPU/ОЗУ/диск: nice 19 + ionice idle; PSI-давление -> откат. Только staging/proposals, живое не трогает.
Пишет state/body_state.json (nox.body.v1: интероцепция, UNKNOWN != 0) для осознанного 24/7 демона."""
import fcntl, json, os, re, shutil, signal, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfloop as S

LADDER = [0, 1, 3, 6, 10, 15]
LO, HI = float(os.environ.get("GF_LO", 90)), float(os.environ.get("GF_HI", 95))
RUNG_MAX = int(os.environ.get("GF_RUNG_MAX", 3))          # по умолчанию до 6 воркеров; потолок канона 15
IDLE_S, CHAT_FRESH_S = float(os.environ.get("GF_IDLE_S", 60)), float(os.environ.get("GF_CHAT_FRESH_S", 4))
VRAM_RES, RAM_RES, SSD_RES = 3.0, 10.0, 22.0
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
CHAT_HOLD = os.environ.get("GF_CHAT_HOLD", ROOT + "/state/orch/chat_hold")

def num(path, key="avg10"):
    try:
        for ln in open(path).read().splitlines():
            f = ln.split()
            if f and f[0] == "some":
                return float(dict(x.split("=", 1) for x in f[1:])[key])
    except Exception:  # noqa
        pass
    return None

def signals():
    sg = {"gpu_util": None, "vram_used": None, "vram_total": None}
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=8).stdout.strip().splitlines()
        rows = [[float(x) for x in l.split(",")] for l in o if l.strip()]
        if rows:
            sg["gpu_util"] = sum(r[0] for r in rows) / len(rows)
            sg["vram_used"], sg["vram_total"] = sum(r[1] for r in rows) / 1024, sum(r[2] for r in rows) / 1024
    except Exception:  # noqa
        pass
    try:
        sg["ram_avail"] = int([l for l in open("/proc/meminfo") if l.startswith("MemAvailable")][0].split()[1]) / 1048576
    except Exception:  # noqa
        sg["ram_avail"] = None
    sg["cpu_psi"], sg["mem_psi"], sg["io_psi"] = num("/proc/pressure/cpu"), num("/proc/pressure/memory"), num("/proc/pressure/io")
    try:
        sg["ssd_free"] = shutil.disk_usage(ROOT).free / 2**30
    except Exception:  # noqa
        sg["ssd_free"] = None
    try:
        sg["chat_age"] = time.time() - os.path.getmtime(CHAT_HOLD)
    except OSError:
        sg["chat_age"] = None          # файла нет -> чат не обнаружен (не «занят»)
    return sg

def decide(sg, rung, idle_since, now, stop=False):
    """Чистая функция: (режим, новая ступень, причина). Режимы: YIELD (оборвать всё), HOLD (не наращивать), FILL."""
    if stop: return "YIELD", 0, "stop_beacon"
    if sg.get("chat_age") is not None and sg["chat_age"] < CHAT_FRESH_S: return "YIELD", 0, "chat_active"
    v, r, ss = sg.get("vram_total"), sg.get("ram_avail"), sg.get("ssd_free")
    if v is not None and sg.get("vram_used") is not None and v - sg["vram_used"] < VRAM_RES: return "YIELD", 0, "vram_reserve"
    if r is not None and r < RAM_RES: return "YIELD", 0, "ram_reserve"
    if ss is not None and ss < SSD_RES: return "HOLD", rung, "ssd_reserve"
    if (sg.get("cpu_psi") or 0) > 15 or (sg.get("mem_psi") or 0) > 5 or (sg.get("io_psi") or 0) > 30: return "HOLD", max(0, rung - 1), "psi_pressure"
    if now - idle_since < IDLE_S: return "HOLD", 0, "chat60_wait"
    u = sg.get("gpu_util")
    if u is None: return "HOLD", rung, "gpu_unknown"
    if u > HI: return "HOLD", max(0, rung - 1), "gpu_above_ceiling"
    if u < LO and rung < min(RUNG_MAX, len(LADDER) - 1): return "FILL", rung + 1, "gpu_below_target"
    return "FILL", max(rung, 1 if u < HI else 0), "in_band"

PROCS, PLOCK, CANCEL = set(), threading.Lock(), threading.Event()

def cancel_all():
    CANCEL.set()
    with PLOCK:
        for p in list(PROCS):
            try: p.terminate()
            except Exception: pass

def curl_call(cfg, system, user, max_tokens=6000, temperature=0.2, model=None):
    """Отменяемый вызов каскада: curl в отдельном процессе (nice 19), обрыв = закрытие соединения (генерация прекращается)."""
    chain = [model] if model else S.model_chain(cfg)
    last = {"error": "нет модели"}
    for name in chain:
        if CANCEL.is_set(): return None, {"error": "yielded_to_chat", "model": name}
        if name is None:
            name, err = S.model_name(cfg)
            if err: last = {"error": err}; continue
        body = json.dumps({"model": name, "temperature": temperature, "max_tokens": max_tokens,
                           "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}, ensure_ascii=False).encode()
        t0 = time.time()
        try:
            p = subprocess.Popen(["nice", "-n", "19", "curl", "-s", "-m", "170", "-H", "Content-Type: application/json", "--data-binary", "@-", cfg.api + "/chat/completions"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            with PLOCK: PROCS.add(p)
            out, _ = p.communicate(body)
            with PLOCK: PROCS.discard(p)
            if CANCEL.is_set() or p.returncode in (-15, -9): return None, {"error": "yielded_to_chat", "model": name}
            txt = json.loads(out)["choices"][0]["message"]["content"]
            if not isinstance(txt, str) or not txt.strip(): last = {"error": "пустой ответ модели", "model": name}; continue
            return txt, {"model": name, "latency_s": round(time.time() - t0, 3), "resp_sha256": S.sha256_bytes(txt.encode())}
        except Exception as ex:  # noqa
            last = {"error": "%s: %s" % (type(ex).__name__, str(ex)[:120]), "model": name}
    return None, last

def main():
    cfg = S.Cfg(); S.ensure_dirs(cfg)
    lk = open(cfg.p("gpu_gov.lock"), "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("HOLD: governor уже запущен"); return 3
    try: os.nice(19)
    except Exception: pass
    subprocess.run(["ionice", "-c3", "-p", str(os.getpid())], capture_output=True)
    S.call_model = curl_call                     # рой пишет только через отменяемый вызов
    done, inflight, stats, lock = set(), [0], {}, threading.Lock()
    rung, idle_since, last_up, last_state = 0, time.time(), 0, 0

    def pending():
        out = []
        for fn in sorted(os.listdir(cfg.p("needs"))):
            pid = "P-" + re.sub(r"[^\w.-]", "_", fn[:-5])
            if fn.endswith(".json") and pid not in done and not os.path.exists(cfg.p("proposals", pid + ".json")): out.append(fn)
        return out

    def work(fn):
        try:
            pid, dec, det = S.propose_from_need(cfg, cfg.p("needs", fn))
            if det.get("model_meta", {}).get("error") == "yielded_to_chat": done.discard(pid); dec = "YIELDED"
            else: S.receipt(cfg, "propose", pid, dec, via="gpu_governor", **det)
            with lock: stats[dec] = stats.get(dec, 0) + 1
        except Exception: 
            with lock: stats["EXC"] = stats.get("EXC", 0) + 1
        finally:
            with lock: inflight[0] -= 1

    while True:
        now = time.time()
        sg = signals()
        if sg["chat_age"] is not None and sg["chat_age"] < CHAT_FRESH_S: idle_since = now
        mode, new_rung, why = decide(sg, rung, idle_since, now, stop=bool(S.stop_beacons(cfg)))
        if mode == "YIELD":
            if inflight[0]: cancel_all()
            rung = 0
        else:
            CANCEL.clear()
            if new_rung > rung and now - last_up < 20: new_rung = rung      # рост не чаще раза в 20 с
            if new_rung > rung: last_up = now
            rung = new_rung
        workers = LADDER[rung] if mode == "FILL" else 0
        if mode == "FILL":
            room = workers - inflight[0]
            for fn in pending()[:max(0, room)]:
                with lock: inflight[0] += 1
                done.add("P-" + re.sub(r"[^\w.-]", "_", fn[:-5]))
                threading.Thread(target=work, args=(fn,), daemon=True).start()
        if now - last_state > 5:
            last_state = now
            S.atomic_write(cfg.p("state", "body_state.json"), json.dumps({
                "schema": "nox.body.v1", "ts": S.now(), "mode": mode, "reason": why, "rung": rung, "workers": workers, "inflight": inflight[0],
                "gpu_util": sg["gpu_util"], "vram_used_gib": sg["vram_used"], "vram_total_gib": sg["vram_total"], "ram_avail_gib": sg["ram_avail"],
                "ssd_free_gib": sg["ssd_free"], "psi_cpu10": sg["cpu_psi"], "psi_mem10": sg["mem_psi"], "psi_io10": sg["io_psi"],
                "chat": "UNKNOWN" if sg["chat_age"] is None else ("ACTIVE" if sg["chat_age"] < CHAT_FRESH_S else "IDLE"),
                "chat_idle_s": None if sg["chat_age"] is None else round(sg["chat_age"], 1), "stats": stats, "note": "None = UNKNOWN, не 0"}, ensure_ascii=False))
        time.sleep(1)

if __name__ == "__main__":
    sys.exit(main())
