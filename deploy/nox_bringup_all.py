#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NOX BRINGUP ALL — мегаскрипт: аудит -> фундамент -> фикс мозга -> подъём всего -> 24/7 -> догон -> финал.
Оркестрирует ГОТОВОЕ (nox_full_enable.sh, load_all_models.sh, fix_cascade_reliable.sh, ram_budget.py, disk_cleanup.sh, web_smoke.py, night/nox_live_verify.sh),
сам ничего из них не переписывает. Идемпотентен; запуск: python3 -I nox_bringup_all.py --apply  (в фоне: nohup setsid ... &).
Режимы: --plan (только аудит, ничего не меняет) | --apply (полный цикл) | --watch (вечный сторож 24/7 под supervisor) | --patch-brain DIR (применить фиксы мозга к каталогу razum).
КАНОН: обучение OFF (не трогаем); удаляем только по sha+манифесту через disk_cleanup.sh (здесь НЕ вызывается с --apply); ключи/деньги/внешние аккаунты не трогаем;
саморабота = только стейджинг; в web-live не пишем (смена ветки веба только через nox_full_enable.sh: staging -> web_smoke.py -> автооткат).
Самодостаточен (запуск под -I: соседние модули не импортируются)."""
import os, sys, re, json, time, glob, shutil, subprocess, signal, socket, fcntl, urllib.request

R = os.environ.get("NOX_ROOT", "/workspace/nox"); os.environ["NOX_ROOT"] = R
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("NOX_DEPLOY_DIR") or (R + "/control_repo/deploy" if os.path.isfile(R + "/control_repo/deploy/fix_cascade_reliable.sh") else HERE)
CR = R + "/control_reports"; ST = R + "/state"; LG = R + "/logs"
REP = CR + "/bringup.txt"; INV = CR + "/bringup_inventory.txt"
PY = R + "/venv/bin/python" if os.access(R + "/venv/bin/python", os.X_OK) else "python3"
TS = time.strftime("%Y%m%d_%H%M%S")
MARK = "# NOX_BRINGUP_P"            # маркер идемпотентности патчей мозга
for d in (CR, ST, LG, R + "/ops", ST + "/bringup"): os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- утилиты
def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def _same_file(a, b):
    try: return os.path.samestat(os.fstat(a), os.stat(b))
    except Exception: return False
def L(*a):
    m = "%s %s" % (now(), " ".join(str(x) for x in a)); print(m, flush=True)
    if not _same_file(1, REP):                       # если stdout уже >> bringup.txt — не дублируем
        try: open(REP, "a", encoding="utf-8").write(m + "\n")
        except Exception: pass
def sh(cmd, t=60, env=None):
    """bash -c с жёстким таймаутом (убивает всю группу). -> (rc, out)."""
    try:
        p = subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True,
                             env=dict(os.environ, **(env or {})), cwd=R)
        try: o, _ = p.communicate(timeout=t); return p.returncode, o
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid, signal.SIGKILL)
            except Exception: pass
            o, _ = p.communicate(); return 124, (o or "") + "\n(таймаут %ss)" % t
    except Exception as e: return 1, "(ошибка: %s)" % e
def bg(cmd, log, env=None):
    """полностью отвязанный фон (переживает reset/конец слота)."""
    subprocess.Popen(["bash", "-c", cmd], stdout=open(log, "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                     env=dict(os.environ, **(env or {})), cwd=R, close_fds=True)
def http(url, t=6, data=None):
    try:
        rq = urllib.request.Request(url, data=(json.dumps(data).encode() if data is not None else None), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(rq, timeout=t) as r: return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception as e: return 0, str(e)
def rd(p, n=None):
    try:
        s = open(p, encoding="utf-8", errors="replace").read(); return s if n is None else s[-n:]
    except Exception: return ""
def jl(p):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return {}
def jw(p, d):
    json.dump(d, open(p + ".tmp", "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(p + ".tmp", p)
def lock(name):
    f = open(ST + "/" + name, "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
    except Exception: return None
def gb(n): return round(n / 1e9, 1)

PORTS = {"body": 8104, "brain": 8790, "gateway": 8793, "web": 8080}
def up(name):
    p = PORTS[name]
    if name == "brain":
        c, o = http("http://127.0.0.1:%d/health" % p); return c == 200 and ('"ok"' in o.replace(" ", "") or "ACTIVE" in o)
    c, _ = http("http://127.0.0.1:%d/%s" % (p, "" if name == "web" else "health")); return 200 <= c < 400 or (name == "gateway" and c in (401, 404, 405))

def sup():
    rc, o = sh("supervisorctl status", 20); d = {}
    for l in o.splitlines():
        m = re.match(r"(\S+)\s+(RUNNING|STOPPED|STARTING|BACKOFF|FATAL|EXITED|UNKNOWN)", l)
        if m: d[m.group(1)] = m.group(2)
    return d
def sup_confdir():
    rc, o = sh("grep -rl 'program:nox_' /etc/supervisor* 2>/dev/null | grep -E '\\.conf$' | head -1", 15)
    p = o.strip().splitlines()[0] if o.strip() else ""
    return os.path.dirname(p) if p else "/etc/supervisor/conf.d"
def sup_programs():
    """{программа: {conf, autostart, autorestart, command}} из конфигов supervisor."""
    out = {}
    for c in glob.glob("/etc/supervisor*/**/*.conf", recursive=True) + glob.glob("/etc/supervisord.conf"):
        cur = None
        for l in rd(c).splitlines():
            m = re.match(r"\s*\[program:([^\]]+)\]", l)
            if m: cur = m.group(1); out[cur] = {"conf": c, "autostart": None, "autorestart": None, "command": ""}; continue
            if cur:
                k = re.match(r"\s*(autostart|autorestart|command)\s*=\s*(.*)", l)
                if k: out[cur][k.group(1)] = k.group(2).strip()
    return out
def gpu_gb():
    rc, o = sh("nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits", 15)
    try: return int(float(o.strip().splitlines()[0]) / 1024)
    except Exception: return None

# ---------------------------------------------------------------- 1) АУДИТ / ИНВЕНТАРЬ
def inventory():
    L("== 1) АУДИТ/ИНВЕНТАРЬ ==")
    out = ["# NOX BRINGUP INVENTORY %s host=%s" % (now(), socket.gethostname())]
    cfg = ""                                         # текст конфигов, где модели «замаплены в роли»
    cfgs = [D + "/model_map.json", D + "/model_pins.json", ST + "/nox_env.json", ST + "/seniors_map.json"] + \
           glob.glob(R + "/**/llama-swap*.y*ml", recursive=False) + glob.glob(R + "/*/llama-swap*.y*ml") + glob.glob(R + "/*/*swap*.y*ml") + glob.glob(R + "/router/**/*.json", recursive=True)[:20]
    for c in dict.fromkeys(cfgs): cfg += rd(c).lower()
    out.append("\n## МОДЕЛИ (вес, путь, замаплена-ли; конфиги: %d файлов)" % len(cfgs))
    seen = set(); tot = 0; unm = 0; t0 = time.time()
    for root in (R + "/models", "/dev/shm/nox", R + "/hf_cache", R + "/gguf"):
        if not os.path.isdir(root): continue
        for dp, dn, fn in os.walk(root):
            if time.time() - t0 > 150: out.append("(обход прерван по времени)"); break
            ms = [f for f in fn if re.search(r"\.(gguf|safetensors|bin|pt|onnx)$", f)]
            if not ms: continue
            sz = 0
            for f in ms:
                try: sz += os.path.getsize(os.path.join(dp, f))
                except Exception: pass
            if sz < 50e6: continue
            key = os.path.realpath(dp)
            if key in seen: continue
            seen.add(key); tot += sz
            nm = os.path.basename(dp).lower(); stems = {re.sub(r"\.(gguf|safetensors|bin)$", "", ms[0].lower())[:28], nm[:28]}
            mapped = any(s and s in cfg for s in stems)
            if not mapped: unm += sz
            out.append("%7.1f GB  %-9s %s  (%d файл.)" % (sz / 1e9, "MAPPED" if mapped else "unmapped", dp, len(ms)))
    out.append("ИТОГО весов: %.1f GB; немапнутых: %.1f GB (удаление — ТОЛЬКО ранее одобренные 123 ГБ по sha+манифесту; здесь не удаляем)" % (tot / 1e9, unm / 1e9))
    out.append("\n## КОД (/workspace/nox, файлы .py/.sh по верхнему каталогу)")
    for e in sorted(os.scandir(R), key=lambda e: e.name):
        if not e.is_dir() or e.name in ("models", "venv", "node_modules", ".git", "hf_cache", "_to_delete") or e.name.startswith("."): continue
        n = 0
        for dp, dn, fn in os.walk(e.path):
            dn[:] = [x for x in dn if x not in ("node_modules", ".git", "venv", "__pycache__")]
            n += sum(1 for f in fn if f.endswith((".py", ".sh")));
            if n > 5000: break
        if n: out.append("  %-24s %d файлов кода" % (e.name, n))
    rz = set(os.listdir(D + "/razum")) if os.path.isdir(D + "/razum") else set()
    live = set(os.listdir(R + "/razum")) if os.path.isdir(R + "/razum") else set()
    miss = sorted(f for f in rz - live if f.endswith(".py"))
    out.append("  razum: в deploy %d .py, на сервере %d; НЕ развёрнуто на сервере: %s" % (len([f for f in rz if f.endswith('.py')]), len([f for f in live if f.endswith('.py')]), ", ".join(miss) or "—"))
    out.append("\n## SUPERVISOR (определено -> состояние)")
    pr = sup_programs(); sv = sup()
    for k in sorted(set(pr) | set(sv)):
        out.append("  %-28s %-9s autostart=%s autorestart=%s" % (k, sv.get(k, "(нет в status)"), pr.get(k, {}).get("autostart"), pr.get(k, {}).get("autorestart")))
    out.append("\n## ПОРТЫ/ЭНДПОИНТЫ")
    for k in PORTS: out.append("  %-8s :%d  %s" % (k, PORTS[k], "UP" if up(k) else "DOWN"))
    h = http("http://127.0.0.1:8790/health")[1]; out.append("  brain /health: " + h[:600].replace("\n", " "))
    rl = (jl_str(h).get("brain") or {}).get("roles") or {}
    out.append("\n## КАРТА: что есть -> что поднято -> чего не хватает")
    out.append("  роли ACTIVE: %s" % (sorted(k for k, v in rl.items() if v == "ACTIVE") or "—"))
    out.append("  роли HOLD  : %s" % (sorted(k for k, v in rl.items() if v != "ACTIVE") or "—"))
    out.append("  не RUNNING в supervisor: %s" % ([k for k, v in sv.items() if v != "RUNNING"] or "—"))
    out.append("  порты DOWN: %s" % ([k for k in PORTS if not up(k)] or "—"))
    open(INV, "w", encoding="utf-8").write("\n".join(out) + "\n"); L("инвентарь записан:", INV, "(%d строк)" % len(out))
def jl_str(s):
    try: return json.loads(s)
    except Exception: return {}

# ---------------------------------------------------------------- 2) ФУНДАМЕНТ
def foundation():
    L("== 2) ФУНДАМЕНТ ==")
    rc, o = sh("nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv,noheader", 20); L("GPU:", o.strip() or "нет nvidia-smi")
    g = gpu_gb(); env = jl(ST + "/nox_env.json")
    if g:                                             # клэмп NOX_VRAM_GB (был баг =200)
        cur = env.get("NOX_VRAM_GB")
        try: bad = cur is None or float(cur) > g * 1.05
        except Exception: bad = True
        if bad: env["NOX_VRAM_GB"] = str(g); jw(ST + "/nox_env.json", env); L("NOX_VRAM_GB: %s -> %s (клэмп по реальному VRAM)" % (cur, g))
        else: L("NOX_VRAM_GB=%s ок (VRAM %s ГБ)" % (cur, g))
        for pc in {v["conf"] for v in sup_programs().values()}:        # хардкод 200 в конфигах supervisor -> правим с бэкапом
            t = rd(pc)
            if re.search(r"NOX_VRAM_GB\W{0,3}200\b", t):
                shutil.copy2(pc, pc + ".bak_bringup"); open(pc, "w").write(re.sub(r"(NOX_VRAM_GB\W{0,3})200\b", r"\g<1>%d" % g, t)); L("конфиг supervisor %s: NOX_VRAM_GB=200 -> %d (бэкап .bak_bringup)" % (pc, g))
    else: L("GPU не обнаружен (CPU-режим): клэмп пропущен")
    rc, o = sh("%s -I %s/ram_budget.py --json" % (PY, D), 30); L("ram_budget:", o.strip()[:400])
    rc, o = sh("df -h /dev/shm /workspace | cat; free -g | head -2", 15); L(o.strip())
    try:
        fr = shutil.disk_usage(R).free
        if fr < 20e9: L("ВНИМАНИЕ: на /workspace свободно %.1f ГБ (<20). Чистка — только disk_cleanup.sh --plan (удаление по sha+манифесту требует отдельного слота/согласия)" % (fr / 1e9)); sh("bash %s/disk_cleanup.sh --plan" % D, 120)
    except Exception: pass
    rc, o = sh("curl -s -m10 -o /dev/null -w '%{http_code}' https://hf-mirror.com/", 15); L("hf-mirror.com HTTP:", o.strip(), "(huggingface.co/modelscope недоступны; HF_ENDPOINT выставляется загрузчиком до импорта)")
    rc, o = sh("%s -c 'import huggingface_hub' 2>&1 | tail -1" % PY, 20)
    if o.strip(): rc, o2 = sh("%s -m pip install -q --no-cache-dir huggingface_hub 2>&1 | tail -2" % PY, 150); L("pip huggingface_hub:", o2.strip() or "ок")
    else: L("huggingface_hub: ок")

# ---------------------------------------------------------------- 3) ФИКС МОЗГА
def patch_text(path, subs, tag):
    """subs: [(old, new)] — точная замена, идемпотентно по маркеру MARK+tag. -> 'applied'|'already'|'nomatch'."""
    t = rd(path)
    if (MARK + tag) in t: return "already"
    n = t
    for old, new in subs:
        if old not in n: return "nomatch"
        n = n.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(n); return "applied"
def patch_brain(dr):
    """Фиксы мозга в каталоге razum (live или deploy). Каждый патч независим, идемпотентен."""
    res = {}
    sc = dr + "/smart_chat.py"; co = dr + "/common.py"
    # P1: who=[] -> реальный список ЖИВЫХ советников (state/live_advisors.json пишет проба; пусто -> поведение прежнее, шлюз :8793 как был)
    res["P1_who"] = patch_text(sc, [
        ("def chat(q, source=\"owner\", force_depth=None, memory=True, rid=None):",
         MARK + "1\ndef _live_advisors():\n    \"\"\"Реальные советники: только реально ответившие на пробе (state/live_advisors.json) и существующие в ADVISORS.\"\"\"\n"
         "    try:\n        import json as _j\n        d = _j.load(open(os.environ.get(\"NOX_ROOT\", \"/workspace/nox\") + \"/state/live_advisors.json\", encoding=\"utf-8\"))\n"
         "        return [a for a in d.get(\"live\", []) if a in ADVISORS][:MAX_PAR]\n    except Exception:\n        return []\n\n"
         "def chat(q, source=\"owner\", force_depth=None, memory=True, rid=None):"),
        ("        who = []                                          # swap-советники мертвы", "        who = _live_advisors()                            # BRINGUP: проверенные живые (было [] — swap-советники мертвы"),
    ], "1")
    # P2: depth() доходит до 3 (старшие d>=3) для очень тяжёлых/явно «советных» запросов; env NOX_DEPTH3=0 выключает
    res["P2_depth3"] = patch_text(sc, [
        ("    return 2 if (n > 400 or (hard and n > 80)) else 1 if (n > 60 or hard) else 0",
         MARK + "2\n    ql = q.lower()\n    if os.environ.get(\"NOX_DEPTH3\", \"1\") == \"1\" and (n > 1500 or (hard and n > 700) or any(w in ql for w in (\"консилиум\", \"созови совет\", \"мнение старших\", \"/council\"))):\n        return 3\n"
         "    return 2 if (n > 400 or (hard and n > 80)) else 1 if (n > 60 or hard) else 0"),
    ], "2")
    # P3: логпробы -> calibrate (ostatok уже умеет logprobs; common.ask запрашивает и запоминает их потоково-локально)
    res["P3_logprobs_common"] = patch_text(co, [
        ("def ask(name_or_port, messages, max_tokens=512, temp=0.6, timeout=300):",
         MARK + "3\nimport threading as _th\n_TL = _th.local()\ndef last_logprobs():\n    return getattr(_TL, \"lp\", None)\n\n"
         "def ask(name_or_port, messages, max_tokens=512, temp=0.6, timeout=300):"),
        ("        req = urllib.request.Request(base + \"/v1/chat/completions\",",
         "        if os.environ.get(\"NOX_LOGPROBS\", \"1\") == \"1\": payload[\"logprobs\"] = True\n        req = urllib.request.Request(base + \"/v1/chat/completions\","),
        ("            m = json.load(r)[\"choices\"][0][\"message\"]",
         "            _c = json.load(r)[\"choices\"][0]; m = _c[\"message\"]\n            try:\n                _l = [x[\"logprob\"] for x in ((_c.get(\"logprobs\") or {}).get(\"content\") or []) if \"logprob\" in x]\n                _TL.lp = _l or None\n            except Exception: _TL.lp = None"),
    ], "3")
    res["P3_logprobs_chat"] = patch_text(sc, [
        ("    out[\"confidence\"] = calibrate(out[\"final\"] or \"\")",
         "    try:\n        from common import last_logprobs as _llp; _lp = _llp()\n    except Exception: _lp = None\n    out[\"confidence\"] = calibrate(out[\"final\"] or \"\", _lp)   " + MARK + "3c"),
    ], "3c")
    # P4: гейт записи M0/M1 (по умолч. OFF: пишем только при state/memory_consent ИЛИ NOX_MEM_WRITE=1 — согласие владельца)
    res["P4_memgate"] = patch_text(sc, [
        ("    if memory and out[\"final\"]:\n        mem().add(0,",
         "    if memory and out[\"final\"] and (os.environ.get(\"NOX_MEM_WRITE\") == \"1\" or os.path.exists(os.environ.get(\"NOX_ROOT\", \"/workspace/nox\") + \"/state/memory_consent\")):   " + MARK + "4 гейт согласия\n        mem().add(0,"),
    ], "4")
    return res

def compile_ok(dr):
    bad = []
    for f in ("smart_chat.py", "common.py", "ostatok.py", "memory.py"):
        rc, o = sh("%s -m py_compile %s/%s" % (PY, dr, f), 30)
        if rc: bad.append("%s: %s" % (f, o.strip()[-200:]))
    return bad
def probe_advisors():
    """Проба живых советников реальным вызовом common.ask (только существующие url; 25с на каждого)."""
    code = ("import sys,json,os\nsys.path.insert(0,%r)\nfrom common import ask,url\nimport smart_chat as S\nlive=[]\n"
            "for a in S.ADVISORS:\n    try:\n        if url(a) and ask(a,[{'role':'user','content':'ответь одним словом: тест'}],max_tokens=8,timeout=25): live.append(a)\n    except Exception: pass\n"
            "json.dump({'live':live,'ts':%r},open(%r,'w'))\nprint('LIVE',live)\n") % (R + "/razum", now(), ST + "/live_advisors.json")
    rc, o = sh("cd %s/razum && %s -c %s" % (R, PY, json.dumps(code)), 200); L("проба советников:", o.strip().splitlines()[-1] if o.strip() else "нет вывода")
def cascade_selftest():
    """d>=2 и d>=3 отвечают non-null. -> ('PASS'|'FAIL'|'INCONCLUSIVE', детали)."""
    det = []; hold = False; ok = True
    for d in (2, 3):
        c, o = http("http://127.0.0.1:8790/chat", t=300, data={"q": "Сравни два подхода к кэшированию в веб-сервисе и дай рекомендацию, коротко.", "source": "owner", "depth": d})
        j = jl_str(o); fin = j.get("final"); path = str(j.get("path"))
        det.append("d%d http=%s path=%s final=%s" % (d, c, path, ("len%d" % len(fin)) if fin else "NULL"))
        if not fin:
            if path.startswith("HOLD:body-down"): hold = True
            else: ok = False
    return ("PASS" if ok and not hold else "INCONCLUSIVE" if ok and hold else "FAIL"), "; ".join(det)
def restart_brain(tag):
    rc, o = sh("NOX_CASCADE_CALLER=%s timeout 1700 bash %s/fix_cascade_reliable.sh 2>&1 | tail -15" % (tag, D), 1750); L("fix_cascade_reliable rc=%s\n%s" % (rc, o.strip()[-900:]))
    for _ in range(30):
        if up("brain"): return True
        time.sleep(5)
    return up("brain")
def brain_fix():
    L("== 3) ФИКС МОЗГА ==")
    live = R + "/razum"
    if not os.path.isdir(live): L("каталога %s нет — мозг не развёрнут; ставлю deploy/razum (cp -n)" % live); os.makedirs(live, exist_ok=True)
    for f in glob.glob(D + "/razum/*.py") + glob.glob(D + "/razum/*.json"):   # «догнать написанное»: докладываем ТОЛЬКО отсутствующие файлы, живые не затираем
        t = os.path.join(live, os.path.basename(f))
        if not os.path.exists(t): shutil.copy2(f, t); L("развёрнут недостающий файл мозга:", os.path.basename(f))
    bak = ST + "/bringup/brain_bak_" + TS; os.makedirs(bak, exist_ok=True)
    for f in ("smart_chat.py", "common.py", "ostatok.py", "memory.py"):
        if os.path.exists(live + "/" + f): shutil.copy2(live + "/" + f, bak + "/" + f)
    res = patch_brain(live); L("патчи мозга:", json.dumps(res, ensure_ascii=False))
    bad = compile_ok(live)
    if bad: L("py_compile FAIL -> откат из", bak, bad); revert(bak, live); return "FAIL(compile)"
    if any(v == "nomatch" for v in res.values()): L("часть патчей не совпала с живым кодом (nomatch) — они пропущены, остальные применены")
    changed = any(v == "applied" for v in res.values())
    if changed or not up("brain"):
        if not restart_brain("bringup_brain"):
            L("мозг не поднялся после патчей -> ОТКАТ"); revert(bak, live); restart_brain("bringup_revert"); return "FAIL(brain-down) откат выполнен"
    probe_advisors()
    verdict, det = cascade_selftest(); L("САМОТЕСТ КАСКАДА:", verdict, det)
    if verdict == "FAIL" and changed:
        L("самотест FAIL после наших правок -> git-подобный откат (restore из %s) и рестарт" % bak); revert(bak, live); restart_brain("bringup_revert")
        v2, d2 = cascade_selftest(); L("самотест после отката:", v2, d2); return "FAIL (откат правок; после отката %s)" % v2
    return verdict + " " + det
def revert(bak, live):
    for f in glob.glob(bak + "/*.py"): shutil.copy2(f, live + "/" + os.path.basename(f))

# ---------------------------------------------------------------- 4/5) ПОДЪЁМ ВСЕГО + 24/7
def redesign_pin():
    rc, o = sh("git ls-remote --heads https://github.com/MSSTXNEWS/nox-helion-pp-private-build web-live-redesign | cut -c1-40", 40)
    tip = o.strip().splitlines()[0] if o.strip() else ""
    return tip if re.fullmatch(r"[0-9a-f]{40}", tip) else ""
def full_enable():
    """nox_full_enable.sh (готовое): preflight, флаги, каскад+веб, редизайн через smoke+автооткат, load_all_models (фон), selfwork, features(STAGING), иллюстрации."""
    lk = ST + "/full_enable/lock"
    env = {"NOX_DEPLOY_DIR": D, "NOX_LOAD_HEAVY": "0", "NOX_ENABLE_CRITIC": "0"}   # тяжёлый тир Создателя и критик — OFF
    tip = redesign_pin()
    if tip: env["NOX_REDESIGN_SHA"] = tip; L("редизайн-пин: tip origin/web-live-redesign = %s" % tip)
    L("запускаю nox_full_enable.sh в фоне (лог logs/bringup_full_enable.log)")
    bg("bash %s/nox_full_enable.sh" % D, LG + "/bringup_full_enable.log", env)
def wait_s2(maxs=1900):
    t0 = time.time(); time.sleep(8)
    while time.time() - t0 < maxs:
        lat = rd(ST + "/full_enable/latest").strip()
        if lat and glob.glob(lat + "/done/s2.*"): return glob.glob(lat + "/done/s2.*")[0].rsplit(".", 1)[1]
        time.sleep(15)
    return "timeout"
KEY = re.compile(r"^(nox_(llama|swap|body|razum|brain|gateway|llm7|advis|web|control_poll|selfwork|model_manager|night_absorb|cpu_|bringup)|nox_.*(gateway|razum|web))", re.I)
def supervisor_247():
    L("== 5) 24/7 (supervisor) ==")
    os.makedirs(R + "/ops", exist_ok=True)
    dst = R + "/ops/nox_bringup_all.py"
    try:
        if os.path.abspath(__file__) != dst: shutil.copy2(os.path.abspath(__file__), dst)
    except Exception as e: L("копия сторожа:", e)
    cd = sup_confdir(); conf = cd + "/nox_bringup_watch.conf"
    body = ("[program:nox_bringup_watch]\ncommand=/bin/bash -lc 'cd %s && exec python3 -I %s --watch'\ndirectory=%s\nautostart=true\nautorestart=true\nstartretries=999\n"
            "stdout_logfile=%s/agent/out/nox_bringup_watch.log\nredirect_stderr=true\n") % (R, dst, R, R)
    if rd(conf) != body:
        try: open(conf, "w").write(body); L("добавлена программа nox_bringup_watch (сторож 24/7: автоподъём после рестарта контейнера):", conf)
        except Exception as e: L("не записал", conf, e)
    fixed = []
    for name, p in sup_programs().items():
        if "gpu" in name.lower() or name == "nox_bringup_watch" or not KEY.match(name): continue
        t = rd(p["conf"]); n = t
        for k in ("autostart", "autorestart"):
            if p.get(k) not in ("true", "unexpected" if k == "autorestart" else "true"):
                sec = re.search(r"(\[program:%s\][^\[]*)" % re.escape(name), n)
                if not sec: continue
                s0 = sec.group(1); s1 = re.sub(r"(?m)^%s\s*=.*$" % k, "%s=true" % k, s0) if re.search(r"(?m)^%s\s*=" % k, s0) else s0.rstrip("\n") + "\n%s=true\n" % k
                n = n.replace(s0, s1, 1)
        if n != t: shutil.copy2(p["conf"], p["conf"] + ".bak_bringup"); open(p["conf"], "w").write(n); fixed.append(name)
    L("autostart/autorestart=true выставлено для:", fixed or "— (уже везде)")
    rc, o = sh("supervisorctl reread; supervisorctl update", 90); L("supervisor reread/update:", o.strip()[-300:])
    sv = sup(); pr = sup_programs()
    for name, stt in sv.items():                       # запускаем ключевые, не RUNNING (не 'start all': GPU-службы намеренно выключены)
        if stt != "RUNNING" and KEY.match(name) and "gpu" not in name.lower() and pr.get(name, {}).get("autostart") in (None, "true"):
            rc, o = sh("supervisorctl start %s" % name, 60); L("start %s: %s" % (name, o.strip()[-120:]))

# ---------------------------------------------------------------- 6) ДОГОН
_last = {}
def repair(name):
    """один заход починки сервиса (с паузой >=300с между заходами на один сервис)."""
    if time.time() - _last.get(name, 0) < 300: return
    _last[name] = time.time(); sv = sup()
    def sup_start(rx):
        for n, s in sv.items():
            if re.search(rx, n, re.I) and s != "RUNNING" and "gpu" not in n.lower(): L("repair %s: supervisorctl start %s -> %s" % (name, n, sh("supervisorctl start %s" % n, 60)[1].strip()[-80:]))
    if name == "body": sup_start(r"llama|swap|body")
    elif name == "gateway": sup_start(r"gateway|llm7|advis")
    elif name == "brain": restart_brain("bringup_repair")
    elif name == "web": L("repair web:", sh("timeout 300 bash %s/serve_web_8080.sh 2>&1 | tail -3" % D, 320)[1].strip()[-200:])
def models_loading(): return sh("pgrep -f 'load_all_models' | head -1", 10)[1].strip() != ""
def roles():
    j = jl_str(http("http://127.0.0.1:8790/health")[1]); r = (j.get("brain") or {}).get("roles") or {}
    return r
def catchup(max_s=2700, step=60):
    L("== 6) ДОГОН до полного подъёма (до %d мин) ==" % (max_s // 60)); t0 = time.time(); it = 0
    while True:
        it += 1; st = {k: up(k) for k in PORTS}; r = roles(); sv = sup()
        notrun = [n for n, s in sv.items() if s != "RUNNING" and KEY.match(n) and "gpu" not in n.lower()]
        hold = sorted(k for k, v in r.items() if v != "ACTIVE"); load = models_loading()
        L("итерация %d: %s | роли ACTIVE=%d HOLD=%s | supervisor!RUNNING=%s | load_all_models=%s" % (it, "/".join("%s=%s" % (k, "UP" if v else "DOWN") for k, v in st.items()), sum(1 for v in r.values() if v == "ACTIVE"), hold or "—", notrun or "—", "идёт" if load else "нет"))
        for k, v in st.items():
            if not v: repair(k)
        for n in notrun: sh("supervisorctl start %s" % n, 60)
        if all(st.values()) and not notrun and not hold and not load: L("ВСЁ ACTIVE"); return True
        if all(st.values()) and not notrun and (time.time() - t0 > max_s * 0.6) and not load and it > 3:
            L("сервисы подняты; роли HOLD=%s ждут весов/согласия (не поднимаются без скачивания/тира Создателя)" % hold); return False
        if time.time() - t0 > max_s: L("лимит времени догона; сторож 24/7 продолжит"); return False
        time.sleep(step)

# ---------------------------------------------------------------- 8) ФИНАЛ
def final(brain_res, full_res):
    L("== 8) ФИНАЛЬНЫЙ СТАТУС ==")
    for c in ("df -h /workspace /dev/shm | cat", "nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader", "supervisorctl status"):
        L("$ " + c + "\n" + sh(c, 30)[1].strip())
    r = roles(); L("роли ACTIVE: %s | HOLD: %s" % (sorted(k for k, v in r.items() if v == "ACTIVE") or "—", sorted(k for k, v in r.items() if v != "ACTIVE") or "—"))
    v, d = cascade_selftest(); L("САМОТЕСТ КАСКАДА (финал):", v, d)
    L("фикс мозга:", brain_res, "| full_enable s2:", full_res)
    lat = rd(ST + "/full_enable/latest").strip(); L("full_enable сентинелы:", sorted(os.listdir(lat + "/done")) if lat and os.path.isdir(lat + "/done") else "—")
    L("ПОДНЯТО: %s | НЕ поднято: %s" % ([k for k in PORTS if up(k)] or "—", [k for k in PORTS if not up(k)] or "—"))
    L("ТРЕБУЕТ СОГЛАСИЯ ВЛАДЕЛЬЦА: обучение (OFF), тяжёлый тир моделей NOX_LOAD_HEAVY, критик CompassVerifier, запись памяти M0/M1 (state/memory_consent), playwright для веб-смока (control/approved/A9), удаление 123 ГБ немапнутых (sha+манифест), любые ключи/деньги/внешние аккаунты")
    sh("NOX_DEPLOY_DIR=%s bash %s/night/nox_live_verify.sh" % (D, D), 600); L("night/nox_live_verify.sh выполнен (строки VERIFY в full_enable.txt и state/verify/live_verify.txt)")
    L("=== BRINGUP конец ===")

# ---------------------------------------------------------------- сторож 24/7
def watch():
    lk = lock("bringup_watch.lock")
    if not lk: print("сторож уже работает"); return
    L("сторож 24/7 стартовал pid=%d" % os.getpid()); time.sleep(int(os.environ.get("NOX_WATCH_BOOT_DELAY", "60"))); last_state = None; last_load = 0
    while True:
        try:
            st = {k: up(k) for k in PORTS}
            for k, v in st.items():
                if not v: repair(k)
            empty = (not os.path.isdir("/dev/shm/nox")) or (not os.listdir("/dev/shm/nox"))
            if empty and time.time() - last_load > 6 * 3600 and not models_loading():
                last_load = time.time(); L("сторож: tmpfs пуст (рестарт контейнера?) -> load_all_models.sh в фоне (CPU, без VRAM)")
                bg("CUDA_VISIBLE_DEVICES='' NOX_VRAM_SAFE=1 NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 NOX_LOAD_UPDATE_DOC=0 timeout 10800 bash %s/load_all_models.sh" % D, LG + "/bringup_watch_load.log")
            cur = json.dumps(st, sort_keys=True)
            if cur != last_state: L("сторож: состояние", cur); last_state = cur
        except Exception as e: L("сторож: исключение", e)
        time.sleep(180)

# ---------------------------------------------------------------- main
def main():
    a = sys.argv[1:]
    if "--patch-brain" in a: print(json.dumps(patch_brain(a[a.index("--patch-brain") + 1]), ensure_ascii=False)); return
    if "--watch" in a: return watch()
    lk = lock("bringup.lock")
    if not lk: print("bringup уже выполняется (state/bringup.lock)"); return
    L("=== NOX BRINGUP ALL старт pid=%d mode=%s D=%s ===" % (os.getpid(), "apply" if "--apply" in a else "plan", D))
    inventory()
    if "--apply" not in a: L("--plan: на этом всё (ничего не менялось)"); return
    try: foundation()
    except Exception as e: L("фундамент: исключение", e)
    brain_res = "не выполнялось"
    try: brain_res = brain_fix()
    except Exception as e: L("фикс мозга: исключение", e); brain_res = "ERR %s" % e
    L("итог фикса мозга:", brain_res)
    full_res = "не запускался"
    try:
        full_enable(); full_res = wait_s2(); L("full_enable s2 =", full_res)
    except Exception as e: L("full_enable: исключение", e)
    try: supervisor_247()
    except Exception as e: L("24/7: исключение", e)
    try: catchup()
    except Exception as e: L("догон: исключение", e)
    try: inventory()
    except Exception as e: L("инвентарь(финал):", e)
    final(brain_res, full_res)

if __name__ == "__main__": main()
