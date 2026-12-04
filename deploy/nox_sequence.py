# -*- coding: utf-8 -*-
"""nox_sequence: цепочка «разгрузить -> догрузить ВСЁ на диск -> включить тяжёлое/GPU-тир (on-demand)». Только stdlib, запуск `python3 -I`.
Идемпотентна (flock state/sequence.lock), состояние state/sequence.json, отчёт control_reports/sequence.txt. Обучение OFF, веса не удаляются.
ЭТАП 1  nox_mem_arch.py --apply (если ещё не прогнан: нет «MEM ARCH конец» в mem_arch.txt или нет state/nox_compute.env; --force-stage1 — прогнать заново).
ЭТАП 2  (тяжёлые HEAVY/body-mtp/gated качаются ТОЛЬКО при разрешении владельца в state/owner_consent.json) докачка недостающих МАПНУТЫХ моделей (model_map.json/роли) ТОЛЬКО НА ДИСК; gpt-oss-120b и HEAVY, не закрывающие роль, НЕ качаем (слово владельца) (NOX_PLACEMENT=disk, CUDA_VISIBLE_DEVICES='', службы не поднимаем, зеркало hf-mirror.com
        задаёт load_all_models до импорта huggingface_hub). Фазы по приоритету: 2a лёгкие роли -> 2b GPU-тир (совет) -> 2c HEAVY, но только те, без которых мапнутая роль остаётся HOLD. Защита диска: пол NOX_DL_FLOOR_GB (по умолч. 12) внутри загрузчика + сторож: свободно < NOX_SEQ_STOP_GB (10) -> стоп.
ЭТАП 3  GPU-тир ON-DEMAND: state/nox_gpu_ondemand.env + блок в state/nox_compute.env + state/gpu_ondemand.json. НЕ резидент: тело :8104 и каскад
        не вытесняются; модель, не влезающая в свободную VRAM рядом с телом, помечается «грузится с временным вытеснением по запросу».
ЭТАП 4  отчёт + итоговая строка «ЦЕПОЧКА: этап N/4».
env: NOX_ROOT NOX_SEQ_STOP_GB(10) NOX_DL_FLOOR_GB(12) NOX_DL_WORKERS(6) NOX_SEQ_PHASE_MAX_S(14400) NOX_SEQ_RETRY(6, ожидание чужой загрузки по 300 с).
CLI: nox_sequence.py [--apply] [--dry] [--force-stage1] [--only 1|2|3]"""
import os, sys, re, json, time, ast, glob, shutil, signal, subprocess, threading, fcntl

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get("NOX_ROOT", "/workspace/nox"); ST = R + "/state"; CR = R + "/control_reports"; REP = CR + "/sequence.txt"
STATE = ST + "/sequence.json"; GB = 1e9
STOP_GB = float(os.environ.get("NOX_SEQ_STOP_GB", "10")); FLOOR_GB = os.environ.get("NOX_DL_FLOOR_GB", "12")
PHASE_MAX = float(os.environ.get("NOX_SEQ_PHASE_MAX_S", "14400")); RETRY = int(os.environ.get("NOX_SEQ_RETRY", "6"))
DRY = "--dry" in sys.argv; FORCE1 = "--force-stage1" in sys.argv
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
STOPPED = threading.Event()

def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a); print(s, flush=True)
    try:
        os.makedirs(CR, exist_ok=True); open(REP, "a", encoding="utf-8").write(s + "\n")
    except Exception: pass
def sh(c, t=60):
    try: return subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as ex: return "ERR " + str(ex)[:80]
def free_gb():
    try: return shutil.disk_usage(R).free / GB
    except OSError: return -1.0
def load_state():
    try: return json.load(open(STATE, encoding="utf-8"))
    except Exception: return {}
def save_state(s):
    if DRY: return
    s["_ts"] = time.strftime("%F %T"); os.makedirs(ST, exist_ok=True); json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def ram_line():
    try:
        sys.path.insert(0, HERE); import ram_budget as RB
        b = RB.compute("/dev/shm/nox"); return "cgroup %s/%s ГБ, ram_budget=%s ГБ" % (b.get("cgroup_usage_gb"), b.get("cgroup_limit_gb"), b.get("budget_gb"))
    except Exception as ex: return "ram_budget n/a (%s)" % str(ex)[:60]
def snap(label):
    log("[%s] RAM: %s | /dev/shm: %s | диск: %s | GPU used,total МБ: %s" % (label, ram_line(), sh("df -BG /dev/shm | tail -1"), sh("df -BG %s | tail -1" % R),
        sh("nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1") or "n/a"))

# ---------------- сторож диска + запуск потомка ----------------
def run_guarded(cmd, env, tmax, tag):
    """запуск в своей группе процессов; сторож убивает группу при свободном диске < STOP_GB или по таймауту. -> (rc, stdout, stopped_reason)"""
    if DRY: log("[dry] %s: %s" % (tag, cmd)); return 0, "", None
    p = subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=R, start_new_session=True)
    why = {"r": None}; done = threading.Event()
    def guard():
        t0 = time.time()
        while not done.wait(15):
            f = free_gb()
            if 0 <= f < STOP_GB: why["r"] = "диск: свободно %.1f ГБ < порога %.0f ГБ" % (f, STOP_GB)
            elif time.time() - t0 > tmax: why["r"] = "таймаут фазы %.0f с" % tmax
            if why["r"]:
                try: os.killpg(p.pid, signal.SIGTERM); time.sleep(10); os.killpg(p.pid, signal.SIGKILL)
                except Exception: pass
                return
    threading.Thread(target=guard, daemon=True).start()
    out = []
    for line in p.stdout:
        line = line.rstrip("\n"); out.append(line)
        if re.search(r"КАЧАЮ|ГОТОВО|FAIL|SKIP|нет места|ПРОПУСК|ПЛАН|итог загрузки|ИСКЛЮЧЕНО", line): log("  | " + line[:240])
    p.wait(); done.set()
    return p.returncode, "\n".join(out), why["r"]

# ---------------- карта моделей ----------------
def py_consts():
    """GPU_TIER/HEAVY/KNOWN_GB из load_all_models.py без импорта (импорт имеет побочные эффекты)."""
    out = {}
    try:
        for n in ast.parse(open(HERE + "/load_all_models.py", encoding="utf-8").read()).body:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("GPU_TIER", "HEAVY", "KNOWN_GB", "GATED"):
                try: out[n.targets[0].id] = ast.literal_eval(n.value)
                except Exception: pass
    except Exception: pass
    return out
def model_names():
    try: return [e["name"] for e in json.load(open(HERE + "/model_map.json", encoding="utf-8")) if e.get("repo")]
    except Exception: return []
BASE_SKIP = "gpt-oss-120b"   # владелец не использует; не качать
GATE_EXTRA = {"body-mtp"}    # GPU-тир, 22.7 ГБ: в реестре «тяжёлая по согласию»
CONSENT = ST + "/owner_consent.json"   # пишет ТОЛЬКО владелец: {"heavy": true, "gated": true, "names": ["flux2-klein-4b", ...]}
def hold_names(K):
    """что НЕ качаем без отдельного согласия владельца: gpt-oss-120b + HEAVY + body-mtp + GATED (кроме явно разрешённых в state/owner_consent.json)."""
    try: c = json.load(open(CONSENT, encoding="utf-8"))
    except Exception: c = {}
    H = set(K.get("HEAVY", {})) | GATE_EXTRA; G = set(K.get("GATED", {})); ok = set(c.get("names") or [])
    if c.get("heavy") is True: ok |= H
    if c.get("gated") is True: ok |= G
    return ({BASE_SKIP} | H | G) - (ok - {BASE_SKIP})
def heavy_split(miss_names):
    """HEAVY из недостающих делим: нужные (роль мапнута и больше нечем закрыть) / лишние (роль закрывает другая модель или роли нет)."""
    K = py_consts(); H = set(K.get("HEAVY", {})); need, extra = [], []
    try:
        sys.path.insert(0, HERE + "/razum"); import roles as ROLES
        mp = [e for e in json.load(open(HERE + "/model_map.json", encoding="utf-8")) if e.get("repo")]
        role = {e["name"]: ROLES.classify(e) for e in mp}
    except Exception as ex:
        log("heavy_split: roles недоступны (%s) — все HEAVY считаю лишними (безопасно)" % str(ex)[:80]); return [], [n for n in miss_names if n in H]
    for n in miss_names:
        if n not in H: continue
        r = role.get(n); covered = r and any(m != n and role.get(m) == r and m not in miss_names and m != BASE_SKIP for m in role)
        (extra if (not r or r in ("none", "other", None) or covered) else need).append(n)
    return need, extra
def loader_env(tier_gpu, heavy, skip, extra=None):
    e = dict(os.environ)
    e.update({"NOX_ROOT": R, "NOX_DEPLOY_DIR": HERE, "NOX_PLACEMENT": "disk", "NOX_CPU_THREADS": "auto", "NOX_LOAD_SERVE": "0", "NOX_LOAD_UPDATE_DOC": "0",
              "NOX_LOAD_GPU_TIER": "1" if tier_gpu else "0", "NOX_LOAD_HEAVY": "1" if heavy else "0", "NOX_LOAD_SKIP": skip, "CUDA_VISIBLE_DEVICES": "", "NOX_VRAM_SAFE": "1",
              "NOX_DL_FLOOR_GB": FLOOR_GB, "NOX_DL_WORKERS": os.environ.get("NOX_DL_WORKERS", "6"), "NOX_RAM_HEADROOM_GB": os.environ.get("NOX_RAM_HEADROOM_GB", "16"),
              "NOX_HF_CACHE": R + "/.cache/hf_seq", "NOX_MIRROR": os.environ.get("NOX_MIRROR", "https://hf-mirror.com")})
    e.update(extra or {}); return e
def plan_missing_ex(tier_gpu, heavy, skip):
    """СТРУКТУРИРОВАННАЯ инвентаризация: (items, status). status.ok=True ТОЛЬКО если --plan реально отработал
    (rc==0, не остановлен сторожем, и в выводе есть строка-маркер 'ПЛАН:'). Иначе ok=False и пустой список НЕ считается
    'всё на диске' — это неизвестность (ошибка/обрыв плана), а не готовность."""
    if DRY: return [], {"ok": True, "rc": 0, "why": None, "reason": "dry"}
    rc, out, why = run_guarded("bash %s/load_all_models.sh --plan" % HERE, loader_env(tier_gpu, heavy, skip), 600, "plan")
    miss = [(n, g) for n, g in re.findall(r"MISSING\s+(\S+)\s+\S*\s+~([\d.?]+)", out)]
    complete = (rc == 0) and (why is None) and ("ПЛАН:" in out)   # план доведён до конца
    reason = "ok" if complete else ("stopped:" + why if why else ("rc=%s" % rc if rc else "нет маркера 'ПЛАН:' (план не завершён)"))
    return miss, {"ok": complete, "rc": rc, "why": why, "reason": reason}
def plan_missing(tier_gpu, heavy, skip):
    """список недостающих (MISSING) имён; совместимость со старыми вызовами. Статус — через plan_missing_ex."""
    return plan_missing_ex(tier_gpu, heavy, skip)[0]

# ---------------- ЭТАП 1 ----------------
def stage1(S):
    log("=== ЭТАП 1/4: РАЗГРУЗКА RAM + АРХИТЕКТУРА (nox_mem_arch.py --apply) ===")
    ma = CR + "/mem_arch.txt"; done = os.path.isfile(ma) and "MEM ARCH конец" in open(ma, errors="replace").read() and os.path.isfile(ST + "/nox_compute.env")
    snap("до этапа 1")
    if done and not FORCE1: log("mem_arch уже прогнан (mem_arch.txt «конец» + nox_compute.env) — повтор не нужен")
    else:
        rc, out, why = run_guarded("python3 -I %s/nox_mem_arch.py" % HERE, loader_env(False, False, os.environ.get("NOX_LOAD_SKIP", "gpt-oss-120b"), {"NOX_LOAD_SERVE": "1"}), 2700, "mem_arch")
        log("mem_arch rc=%s%s | хвост: %s" % (rc, (" СТОП: " + why) if why else "", " | ".join(out.strip().splitlines()[-3:])[:300]))
        if rc != 0 or why: S["stage1"] = "fail"; return False
    snap("после этапа 1")
    for l in (sh("grep -E 'ram_budget: ДО|освобождено из tmpfs' %s | tail -2" % ma) or "").splitlines(): log("  mem_arch:", l[-260:])
    S["stage1"] = "ok"; return True

# ---------------- ЭТАП 2 ----------------
def stage2(S):
    log("=== ЭТАП 2/4: ДОКАЧКА ВСЕХ МОДЕЛЕЙ НА ДИСК (NOX_PLACEMENT=disk, VRAM не трогаем; пол %s ГБ, стоп <%.0f ГБ) ===" % (FLOOR_GB, STOP_GB))
    d0 = free_gb(); K = py_consts(); known = K.get("KNOWN_GB", {})
    hold = hold_names(K); log("ПО СОГЛАСИЮ (не качаем, нет разрешения в %s): %s" % (CONSENT, ", ".join(sorted(hold))))
    raw, pst0 = plan_missing_ex(True, True, ",".join(sorted(hold)))
    if not pst0["ok"]: log("ВНИМАНИЕ: начальная инвентаризация НЕ завершена (%s) — пустой список не трактуем как 'всё на диске'" % pst0["reason"])
    need_h, extra_h = heavy_split([n for n, _ in raw])
    all_miss = [(n, g) for n, g in raw if n not in extra_h]
    if extra_h: log("HEAVY не качаем (роль закрыта другой моделью или нет в картах ролей): %s" % ", ".join(extra_h))
    if need_h: log("HEAVY нужны для мапнутых ролей: %s" % ", ".join(need_h))
    HSKIP = ",".join(sorted(hold | set(extra_h)))
    log("недостающих моделей: %d (~%.1f ГБ по KNOWN_GB); диск свободно %.1f ГБ" % (len(all_miss), sum(known.get(n, 0) for n, _ in all_miss), d0))
    for n, g in all_miss: log("  MISSING %-26s ~%s ГБ" % (n, g))
    phases = [("2a лёгкие роли (CPU)", False, False, HSKIP), ("2b GPU-тир мапнутый (совет, без gpt-oss-120b) только на диск", True, False, HSKIP)]
    if need_h: phases.append(("2c HEAVY, нужные мапнутым ролям, только на диск", True, True, HSKIP))
    got, nodisk, failed, stopped = [], [], [], None
    for title, g, h, skip in phases:
        if STOPPED.is_set() or stopped: break
        miss = [n for n, _ in plan_missing(g, h, skip)]
        if not miss: log("[%s] нечего качать" % title); continue
        log("[%s] к загрузке %d: %s | диск свободно %.1f ГБ" % (title, len(miss), ", ".join(miss), free_gb()))
        need_gb = sum(known.get(n, 0) for n in miss)
        if free_gb() - need_gb < STOP_GB + 2:
            log("  [%s] нужно ~%.1f ГБ при свободных %.1f (порог %.0f): качаю по приоритету, что не влезет — в «не поместилось»" % (title, need_gb, free_gb(), STOP_GB))
        for att in range(RETRY + 1):
            rc, out, why = run_guarded("bash %s/load_all_models.sh" % HERE, loader_env(g, h, skip), PHASE_MAX, title)
            if why: stopped = why; log("[%s] СТОП: %s" % (title, why)); break
            if "ПРОПУСК скачивания" in out and att < RETRY:
                log("[%s] чужая загрузка (dl_daemon/download_all) идёт — жду 300 с (%d/%d)" % (title, att + 1, RETRY)); time.sleep(300); continue
            break
        rep = {}
        try: rep = json.load(open(ST + "/load_all_models_report.json", encoding="utf-8"))
        except Exception: pass
        still = [n for n in miss if n not in (rep.get("present") or []) and n not in (rep.get("downloaded") or [])] if rep else []
        got += [n for n in (rep.get("downloaded") or []) if n in miss]
        for n, w in (rep.get("skipped") or {}).items():
            if n in miss: nodisk.append((n, str(w)[:120]))
        for n, w in (rep.get("failed") or {}).items():
            if n in miss: failed.append((n, str(w)[:120]))
        log("[%s] итог: скачано %d из %d | диск свободно %.1f ГБ" % (title, len([n for n in got if n in miss]), len(miss), free_gb()))
    # финальная инвентаризация: доверяем «пусто = всё на диске» ТОЛЬКО при завершённом плане (verified)
    if stopped: after, verified, vreason = None, False, "остановлено сторожем до финальной проверки"
    else:
        after, pstf = plan_missing_ex(True, True, HSKIP); verified = pstf["ok"]; vreason = pstf["reason"]
        if not verified: log("финальная инвентаризация НЕ завершена (%s) — остаток считаю НЕИЗВЕСТНЫМ, не 'нет'" % vreason)
    complete = bool(verified and after is not None and not after)   # полностью готово только когда проверено И ничего не недостаёт
    S["stage2"] = {"missing_before": [n for n, _ in all_miss], "downloaded": sorted(set(got)), "no_space": nodisk, "failed": failed, "stopped": stopped,
                   "missing_after": (after if verified else None), "verified": verified, "verify_reason": vreason, "complete": complete,
                   "unknown": (not verified), "disk_free_before": round(d0, 1), "disk_free_after": round(free_gb(), 1)}
    S["stage2_ok"] = complete; return not stopped

# ---------------- ЭТАП 3 ----------------
BEGIN = "# >>> nox_sequence gpu-ondemand (не править; пишет deploy/nox_sequence.py)"; END = "# <<< nox_sequence gpu-ondemand"
def stage3(S):
    log("=== ЭТАП 3/4: ВКЛЮЧЕНИЕ ТЯЖЁЛОГО/GPU-ТИРА В РЕЖИМЕ ПО ЗАПРОСУ (не резидент) ===")
    K = py_consts(); gpu = set(K.get("GPU_TIER", [])); heavy = set(K.get("HEAVY", {})); known = K.get("KNOWN_GB", {})
    hold = hold_names(K); HS = ",".join(sorted(hold))
    miss = {n for n, _ in plan_missing(True, True, HS)} if not DRY else set()
    names = [n for n in model_names() if (n in gpu or n in heavy) and n not in miss and n not in hold and not n.startswith("body")]  # тело резидент, не on-demand
    q = sh("nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1")
    try: used, total = [float(x) for x in q.split(",")]
    except Exception: used = total = None
    free_mb = (total - used) if total else None
    rows = []
    for n in names:
        gb = known.get(n); mode = "on-demand (влезает рядом с телом)"
        if gb is None: mode = "on-demand (размер неизвестен: проба перед загрузкой)"
        elif free_mb is not None and gb * 1024 * 1.15 > free_mb: mode = "грузится с временным вытеснением по запросу (не влезает рядом с телом; не резидент)"
        elif free_mb is None: mode = "on-demand (VRAM не измерена)"
        rows.append({"name": n, "tier": "GPU" if n in gpu else "HEAVY", "gb": gb, "mode": mode})
    envtxt = [BEGIN, "# режим on-demand: тяжёлые/GPU-тир ДОСТУПНЫ на диске и грузятся в VRAM только на время запроса, постоянно резидентными НЕ становятся.",
              "# Тело :8104 и каскад не вытесняются навсегда; после генерации модель выгружается. Обучение OFF.",
              'export NOX_GPU_ONDEMAND=1', 'export NOX_GPU_RESIDENT=0', 'export NOX_GPU_EVICT_BODY=0', 'export NOX_GPU_UNLOAD_AFTER=1',
              'export NOX_LOAD_GPU_TIER=1', 'export NOX_LOAD_HEAVY=0', 'export NOX_LOAD_SKIP="%s"' % HS, 'export NOX_LOAD_SERVE=1', 'export NOX_PLACEMENT=disk',
              'export NOX_GPU_REGISTRY="${NOX_ROOT:-/workspace/nox}/state/gpu_ondemand.json"', END]
    if DRY: log("[dry] блок env:\n" + "\n".join(envtxt))
    else:
        os.makedirs(ST, exist_ok=True)
        open(ST + "/nox_gpu_ondemand.env", "w", encoding="utf-8").write("\n".join(envtxt) + "\n")
        p = ST + "/nox_compute.env"; cur = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
        cur = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", cur, flags=re.S)
        if cur and not cur.endswith("\n"): cur += "\n"
        open(p, "w", encoding="utf-8").write(cur + "\n".join(envtxt) + "\n")
        try:
            pj = json.load(open(ST + "/compute_policy.json", encoding="utf-8"))
        except Exception: pj = {}
        pj.update({"NOX_GPU_ONDEMAND": "1", "NOX_GPU_RESIDENT": "0", "NOX_GPU_EVICT_BODY": "0", "NOX_LOAD_GPU_TIER": "1", "NOX_LOAD_HEAVY": "0", "NOX_LOAD_SKIP": HS, "_gpu_mode": "on-demand"})
        json.dump(pj, open(ST + "/compute_policy.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump({"ts": time.strftime("%F %T"), "mode": "on-demand", "resident": False, "vram_free_mb_at_enable": free_mb, "body_port": 8104, "models": rows},
                  open(ST + "/gpu_ondemand.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("GPU-тир включён on-demand: ДА (резидент: НЕТ; VRAM при включении свободно %s МБ; тело :8104 не тронуто)" % (int(free_mb) if free_mb is not None else "n/a"))
    for r in rows: log("  доступна %-22s %-5s ~%s ГБ — %s" % (r["name"], r["tier"], r["gb"], r["mode"]))
    for n in sorted((gpu | heavy) & miss): log("  НЕ на диске (недоступна): %s" % n)
    for n in sorted(hold - {BASE_SKIP}): log("  ПО СОГЛАСИЮ (не качалась, не включена): %s" % n)
    log("  gpt-oss-120b: исключена (владелец не использует), не качается и не включается")
    S["stage3"] = {"models": [r["name"] for r in rows], "evict_marked": [r["name"] for r in rows if "вытеснением" in r["mode"]]}; return True

def main():
    os.makedirs(ST, exist_ok=True); os.makedirs(CR, exist_ok=True)
    lk = open(ST + "/sequence.lock", "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("sequence уже выполняется (flock) — выхожу"); return 0
    if not DRY and not ONLY:
        try: open(REP, "w").close()
        except OSError: pass
    log("=== NOX SEQUENCE %s%s === root=%s deploy=%s | обучение OFF, веса не удаляются" % (time.strftime("%FT%T"), " (DRY)" if DRY else "", R, HERE))
    S = load_state(); reached = 0
    try:
        if ONLY in (None, "1"):
            if not stage1(S): raise SystemExit
            reached = 1; save_state(S)
        else: reached = 1
        if ONLY in (None, "2"):
            ok2 = stage2(S); save_state(S)
            if not ok2: log("этап 2 остановлен защитой диска — этап 3 НЕ включаем (тяжёлое без полной догрузки не включаем)"); raise SystemExit
            reached = 2
        else: reached = 2
        if ONLY in (None, "3"):
            stage3(S); reached = 3; save_state(S)
        else: reached = 3
        log("=== ЭТАП 4/4: ОТЧЁТ ===")
        s2 = S.get("stage2") or {}
        rest = "неизвестно (проверка не завершена: %s)" % s2.get("verify_reason", "?") if not s2.get("verified") else (", ".join(s2.get("missing_after") or []) or "нет")
        log("этап 1: %s | этап 2[%s]: скачано %d из %d, не поместилось: %s, ошибки: %s, остаток недокачано: %s, диск %.1f -> %.1f ГБ | этап 3: GPU-тир on-demand: %s, доступно %d моделей (с вытеснением по запросу: %s)" % (
            S.get("stage1", "?"), "ГОТОВО" if s2.get("complete") else ("НЕ ЗАВЕРШЕНО" if not s2.get("verified") else "НЕПОЛНО"),
            len(s2.get("downloaded", [])), len(s2.get("missing_before", [])), ", ".join("%s (%s)" % tuple(x) for x in s2.get("no_space", [])) or "нет",
            ", ".join(n for n, _ in s2.get("failed", [])) or "нет", rest, s2.get("disk_free_before", 0), s2.get("disk_free_after", 0),
            "да" if S.get("stage3") else "нет", len((S.get("stage3") or {}).get("models", [])), ", ".join((S.get("stage3") or {}).get("evict_marked", [])) or "нет"))
        reached = 4
    except SystemExit: pass
    finally:
        save_state(S); log("ЦЕПОЧКА: этап %d/4" % reached)
    return 0
if __name__ == "__main__": sys.exit(main())
