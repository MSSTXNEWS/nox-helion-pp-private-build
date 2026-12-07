# -*- coding: utf-8 -*-
"""selfwork: движок САМОРАБОТЫ NOX. Собственные код-модели на сервере выжимаются на КОД и ЗАДАЧИ (инференс, НЕ обучение). stdlib.
Очередь: state/nox_work.json (zadachi_open/open) + state/selfwork/queue.jsonl (можно докидывать строки {id,type:code|task,desc,files?}).
Диспетч: код-модели из state/nox_topology.json (coder, nemotron-code, coder-1.5b, qwen3-coder... что status=up), параллельно, по воркеру на модель
(NOX_SELFWORK_CONCURRENCY, деф. = число код-моделей). swap-модели одного swap-URL грузятся по очереди (один замок) — честно, VRAM не множим.
Приоритет: чат пользователя > саморабота: пока state/chat_active.json свежий (NOX_CHAT_IDLE, 45с) или cascade.gpu_busy() — ждём между шагами.
ВЫХОД ТОЛЬКО В СТЕЙДЖИНГ state/selfwork/out/<id>/ + MANIFEST.json (status=ready_for_review). Живой код/службы НЕ трогаем и НЕ применяем.
Рамки: три запрета (reflex.BAN) на вход и выход; Guard честности в каждом файле; обучение не включаем, TRAIN_OK не создаём; модель недоступна -> HOLD.
CLI: selfwork.py serve | once | status | add "<описание>" [code|task] | models"""
import ast, fcntl, hashlib, importlib, json, os, re, subprocess, sys, threading, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
ROOT, STATE = C.ROOT, C.STATE
SW = STATE + "/selfwork"; OUT = SW + "/out"; QUEUE = SW + "/queue.jsonl"; DONE = SW + "/done.json"; HOLDS = SW + "/holds.json"; LOG = SW + "/selfwork.log"
WORK = os.environ.get("NOX_WORK_FILE", STATE + "/nox_work.json")
CODE_RX = re.compile(r"coder|codestral|nemotron.*code|code|deepseek-coder|devstral", re.I)
CHAT_IDLE = float(os.environ.get("NOX_CHAT_IDLE", 45)); HOLD_RETRY = float(os.environ.get("NOX_SELFWORK_HOLD_RETRY", 600))
MAXTOK = int(os.environ.get("NOX_SELFWORK_MAXTOK", 3000)); TMO = float(os.environ.get("NOX_SELFWORK_TIMEOUT", 600))
GUARD = ("GUARD ЧЕСТНОСТИ: файл сгенерирован собственной моделью NOX (%s) в стейджинге; НЕ исполнялся и НЕ проверен тестами "
         "(кроме отмеченной проверки синтаксиса); может содержать ошибки. В прод не применён — только после ручного ревью.")
SYS = ("Ты — инженерный модуль NOX. Отвечай по-русски, технически точно, без лести. Не выдумывай API/файлы: если данных мало — так и скажи. "
       "Соблюдай три запрета: никаких материалов с несовершеннолетними, про реальных людей без их согласия, нелегального. "
       "Код давай в блоках ```язык```.")
_lock = threading.Lock(); _swap_locks = {}
# ---- Лист 4 (v4): capability-назначение, карта репозитория, пакет задачи, общий GPU admission. За флагом NOX_SELFWORK_V4=1 (по умолчанию ВЫКЛ; staging applied=false не меняется)
V4 = os.environ.get("NOX_SELFWORK_V4", "0") == "1"; _v4m = {}
# Opt-in 15 independent logical staging workers; NEVER 15 duplicate model copies.
# Native accepted TaskID/COMBANK live acceptance is still controlled by owner/CAS.
MULTI15 = os.environ.get("NOX_SELFWORK_MULTI15", "0") == "1"
AUTO_SLOTS = tuple("AUTO-%02d" % i for i in range(1, 16))
_ACTIVE = {} # in-process TaskID -> real slot and model; not production acceptance
CODE_CAPABLE = re.compile(r"(?:coder|codestral|devstral|nemotron.*code|glm|qwq|qwen(?:2|3)|mistral|gpt[-_]?oss|phi)", re.I)
NON_GENERATIVE = re.compile(r"(?:embed|rerank|guard|reward|tts|asr|whisper|ocr|vision|mmproj|classifier|draft|nli|stt|prm)", re.I)
LOCAL_ENDPOINT = re.compile(r"^http://(?:127\.0\.0\.1|localhost):[0-9]{2,5}$")
def code_capable_model(m):
    """Use all currently loaded code-capable LLM endpoints, not all 91 catalog entries."""
    name = str(m.get("model") or m.get("name") or "")
    role = str(m.get("name") or "")
    url = str(m.get("url") or "")
    return bool(LOCAL_ENDPOINT.fullmatch(url) and not NON_GENERATIVE.search(name+" "+role)
                and (CODE_CAPABLE.search(name+" "+role) or role in ("body","opus","coder","glm","qwq","ctx","cascade"))
                and m.get("_v4", {}).get("skipped") is None)
def worker_plan(models, parallelism=None):
    """15 independent task contexts can share fewer resident model routes."""
    if not models: return []
    if not MULTI15:
        n = max(1,min(len(models),int(parallelism or os.environ.get("NOX_SELFWORK_CONCURRENCY",len(models)))))
        return [dict(m) for m in models[:n]]
    allowed = [m for m in models if code_capable_model(m)]
    if not allowed: return []
    requested = int(parallelism or os.environ.get("NOX_SELFWORK_CONCURRENCY",15))
    n = max(1,min(15,requested))
    return [dict(allowed[i % len(allowed)], _worker_slot=AUTO_SLOTS[i]) for i in range(n)]
def _runtime_receipt():
    """Only observed threads, never fabricated accepted jobs."""
    if not MULTI15: return
    try:
        # Called under _lock; completed tasks are removed before the receipt.
        out = dict(schema="nox.selfwork.staging15.v12", pid=os.getpid(), observed_at_epoch=time.time(),
                   configured_slots=15, active_task_ids=sorted(_ACTIVE),
                   active_workers=[dict(slot=x["slot"], task_id=task, model=x["model"]) for task,x in _ACTIVE.items()],
                   accepted_by_combank=False, source="PROCESS_LOCAL_RUNTIME")
        os.makedirs(SW, exist_ok=True)
        target=SW+"/runtime_staging15.json"
        tmp=target+".tmp."+str(os.getpid())
        with open(tmp,"w",encoding="utf-8") as f:
            json.dump(out,f,ensure_ascii=False,sort_keys=True)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,target)
    except OSError:
        pass
def _engine_lock():
    """Blocks parallel serve/once processes from re-claiming the same JSON queue."""
    os.makedirs(SW,exist_ok=True)
    file=open(SW+"/selfwork_engine.lock","a+")
    try:
        fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        file.close()
        return None
    return file

def resource90():
    """Conservative cgroup CPU + NVIDIA GPU admission, not a 90% hard real-time cap."""
    if not MULTI15:return True,"LEGACY_MODE"
    try:
        # Never push more tasks when storage/memory reserve is exhausted.
        fs=os.statvfs(ROOT)
        if fs.f_bavail*fs.f_frsize < 5*1024**3:
            return False,"DISK_RESERVE_UNDER_5_GIB"
        cg="/sys/fs/cgroup"
        maximum=open(cg+"/memory.max").read().strip()
        current=open(cg+"/memory.current").read().strip()
        if not (maximum.isdecimal() and current.isdecimal()):
            return False,"CGROUP_RAM_TELEMETRY_UNKNOWN"
        if (int(maximum)-int(current))/max(1,int(maximum)) < .15:
            return False,"CGROUP_RAM_RESERVE_UNDER_15_PCT"
        raw=open(cg+"/cpu.max").read().strip().split()
        if len(raw)!=2:return False,"CPU_QUOTA_UNKNOWN"
        cores=(float(raw[0])/float(raw[1])) if raw[0]!="max" else len(os.sched_getaffinity(0))
        if cores<=0:return False,"CPU_CAPACITY_UNKNOWN"
        def usage():
            return int(next(x.split()[1] for x in open(cg+"/cpu.stat")
                            if x.startswith("usage_usec ")))
        initial=usage()
        begin=time.monotonic()
        time.sleep(.12)
        elapsed=max(.00001,time.monotonic()-begin)
        cpu=max(0,(usage()-initial)/(elapsed*10000*cores))
        if cpu>=90:return False,"CPU_90PCT_TARGET_REACHED"
        sample=subprocess.run(["nvidia-smi","--query-gpu=utilization.gpu,memory.free",
                              "--format=csv,noheader,nounits"],
                              capture_output=True,text=True,timeout=4)
        if sample.returncode!=0 or not sample.stdout.strip():
            return False,"GPU_USAGE_TELEMETRY_UNKNOWN"
        for ln in sample.stdout.splitlines():
            util,free=(float(v.strip()) for v in ln.split(",")[:2])
            if util>=90:return False,"GPU_90PCT_TARGET_REACHED"
            if free<512:return False,"VRAM_RESERVE_UNDER_512_MIB"
        if chat_active():return False,"CHAT_PRIORITY_YIELD"
        return True,"BELOW_90PCT_ADMISSION_LIMIT"
    except (OSError,ValueError,TypeError,StopIteration,subprocess.TimeoutExpired):
        return False,"RESOURCE_90PCT_METRICS_UNAVAILABLE"

def v4(name):
    """Модуль nox_v4/<name> или None (любой сбой = откат на прежнее поведение)."""
    if not V4: return None
    if name not in _v4m:
        _v4m[name] = None
        for d in (os.environ.get("NOX_V4_DIR", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "nox_v4"), ROOT + "/control_repo/deploy/nox_v4"):
            if d and os.path.isfile(os.path.join(d, name + ".py")):
                if d not in sys.path: sys.path.insert(0, d)
                try: _v4m[name] = importlib.import_module(name)
                except Exception as e: log("v4:%s недоступен: %s" % (name, e))
                break
    return _v4m[name]
def log(m):
    os.makedirs(SW, exist_ok=True)
    with _lock, open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%F %T ") + m + "\n")
def jload(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = p + ".tmp"
    json.dump(o, open(t, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(t, p)
def sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()

# ---- cascade.gpu (studii/cascade.py): грузим изолированно (у studii свой common.py с тем же именем)
_casc = [None]
def cascade():
    if _casc[0] is None:
        for d in (os.environ.get("NOX_STUDII", ""), ROOT + "/studii", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studii")):
            if d and os.path.exists(d + "/cascade.py"):
                saved = {k: sys.modules.pop(k, None) for k in ("common", "models53", "cascade")}
                sys.path.insert(0, d)
                try: _casc[0] = importlib.import_module("cascade")
                except Exception as e: _casc[0] = False; log("cascade недоступен: %s" % e)
                finally:
                    sys.path.remove(d)
                    for k in ("common", "models53", "cascade"): sys.modules.pop(k, None)
                    for k, v in saved.items():
                        if v is not None: sys.modules[k] = v
                break
        else: _casc[0] = False
    return _casc[0] or None
def gpu_leased():
    c = cascade()
    try: return bool(c and c.gpu_busy())
    except Exception: return False
def chat_active():
    t = jload(STATE + "/chat_active.json", {}).get("ts", 0)
    return time.time() - t < CHAT_IDLE
def yield_gpu(stop=None, maxwait=None):
    """Уступить чату/генератору. Ждём пока свободно. True = свободно, False = остановка/таймаут."""
    t0 = time.time(); said = False
    while chat_active() or gpu_leased():
        if stop and stop.is_set(): return False
        if maxwait and time.time() - t0 > maxwait: return False
        if not said: log("уступаю GPU: %s" % ("чат" if chat_active() else "аренда cascade")); said = True
        time.sleep(3)
    return True

# ---- модели
def code_models():
    """Код-способные живые модели из topology -> [{name,url,model,via,vram_gb}] (крупные первыми)."""
    t = C.topology(); seen, out = set(), []
    def add(name, url, model, via, vram):
        k = (url, model)
        if not url or k in seen or (not V4 and not CODE_RX.search((name or "") + " " + (model or ""))): return   # v4: допуск по каталогу компетенций, не по regex имени
        seen.add(k); out.append(dict(name=name or model, url=url.rstrip("/"), model=model, via=via, vram_gb=vram or 0))
    for r, e in (t.get("advisors") or {}).items():
        if e.get("status") == "up": add(r, e.get("url"), e.get("model"), e.get("via"), e.get("vram_gb"))
    for p, v in (t.get("ports") or {}).items():
        if v.get("health") in (200, None) or v.get("models"):
            for m in v.get("models") or []: add(m, "http://%s:%s" % (t.get("host", C.HOST), p), m, "direct", None)
    sw = t.get("swap") or {}
    if sw.get("status") == "up":
        for m in sw.get("models") or []: add(m, sw["url"], m, "swap", None)
    for m in out:  # размер по имени, если неизвестен
        if not m["vram_gb"]:
            g = re.search(r"(\d+(?:\.\d+)?)\s*b\b", (m["model"] or m["name"] or "").lower()); m["vram_gb"] = round(float(g.group(1)) * 0.6, 1) if g else 0
    cap = v4("capability")
    if cap:   # v4: порядок по каталогу/измеренной компетенции, не по B×0.6; health=None и имя не доказывают готовность
        try:
            live = {(m.get("model") or m["name"]): dict(up=True, health=None, via=m.get("via")) for m in out}
            return cap.rank_live_models(out, cap.build_registry(None, live, cap.load_evidence()), role="code")
        except Exception as e: log("v4 capability: %s — прежний порядок" % e)
    out.sort(key=lambda m: -m["vram_gb"]); return out
def chat(m, msgs):
    """-> (text|None, err). Прямой запрос к модели; ошибка = HOLD, ничего не выдумываем."""
    pl = {"messages": msgs, "max_tokens": MAXTOK, "temperature": 0.3}
    if m.get("via") == "swap" and m.get("model"): pl["model"] = m["model"]
    elif m.get("model"): pl["model"] = m["model"]
    try:
        r = urllib.request.Request(m["url"] + "/v1/chat/completions", data=json.dumps(pl).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=TMO) as x: t = json.load(x)["choices"][0]["message"].get("content") or ""
        t = re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip()
        return (t or None), (None if t else "пустой ответ")
    except Exception as e: return None, str(e)[:200]

# ---- гард трёх запретов (reflex.BAN)
def banned(text):
    try:
        import reflex
        r = reflex.reflex(text or "", "selfwork")
        return r["why"] if r and r.get("action") == "block" else None
    except Exception: return None

# ---- очередь
def norm(x, src):
    if isinstance(x, str):
        x = dict(desc=("Разобрать и предложить улучшения/план по артефакту: " + x), files=[x]) if re.search(r"[/.]", x) and " " not in x else dict(desc=x)
    if not isinstance(x, dict): return None
    d = x.get("desc") or x.get("описание") or x.get("title") or x.get("task") or ""
    if not d: return None
    ty = (x.get("type") or x.get("тип") or ("code" if re.search(r"код|code|скрипт|функци|баг|тест|\.py|\.sh|\.js", d, re.I) else "task")).lower()
    f = x.get("files") or x.get("файлы") or []
    t = dict(id=str(x.get("id") or "t" + sha(d)[:10]), type="code" if ty.startswith("c") or ty == "код" else "task", desc=d, files=[f] if isinstance(f, str) else list(f), src=src)
    for k in ("packet_id", "packet_sha", "provenance"):   # Лист 4 SELFWORK-015: происхождение/версии больше не теряются при нормализации
        if x.get(k): t[k] = x[k]
    return t
def load_queue():
    out, seen = [], set()
    w = jload(WORK, {})
    for x in (w.get("zadachi_open") or w.get("open") or []):
        t = norm(x, "nox_work")
        if t and t["id"] not in seen: seen.add(t["id"]); out.append(t)
    try:
        for ln in open(QUEUE, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                try: t = norm(json.loads(ln), "queue")
                except Exception: t = None
                if t and t["id"] not in seen: seen.add(t["id"]); out.append(t)
    except FileNotFoundError: pass
    return out
def add_task(desc, ty=None):
    t = norm(dict(desc=desc, **({"type": ty} if ty else {})), "queue"); os.makedirs(SW, exist_ok=True)
    open(QUEUE, "a", encoding="utf-8").write(json.dumps(t, ensure_ascii=False) + "\n"); return t
_claimed = set()
def _untried(h, model_name):
    """v4: провал ОДНОЙ модели не вешает задачу на HOLD_RETRY, пока её не пробовал другой специалист (смена исполнителя при ошибке, а не повтор того же)."""
    return bool(V4 and model_name and h.get("models") and model_name not in h["models"])
def next_task(model_name):
    with _lock:
        done, holds = jload(DONE, {}), jload(HOLDS, {})
        staged = jload(SW + "/pending_review.json", {})
        for t in load_queue():
            i = t["id"]
            if i in done or i in staged or i in _claimed: continue
            h = holds.get(i, {})
            if h.get("status") == "blocked": continue
            if time.time() - h.get("ts", 0) < HOLD_RETRY and not _untried(h, model_name): continue
            _claimed.add(i); return t
    return None

def finish(t, ok, info):
    """Staged/blocked work never enters done.json or native COMBANK.

    done.json stays as an unchanged legacy record for reconciliation.
    pending_review.json is derived staging metadata, NOT a second queue.
    """
    with _lock:
        status = str(info.get("status") or "")
        dest = SW + "/pending_review.json" if status == "ready_for_review" else HOLDS
        row = dict(info, ts=time.time())
        if status != "ready_for_review" and ok:
            row.update(status="HOLD_LOCAL_SUCCESS_NOT_COMBANK",
                       why="native acceptance not verified")
        if dest == HOLDS and V4 and info.get("model"):
            old = jload(HOLDS, {}).get(t["id"], {})
            row["models"] = sorted(set(old.get("models", [])) | {info["model"]})
        data = jload(dest, {})
        data[t["id"]] = row
        jsave(dest, data)
        _claimed.discard(t["id"])
        _ACTIVE.pop(t["id"], None)
        _runtime_receipt()

# ---- исполнение задачи
def read_ctx(files, desc=""):
    rm = v4("repomap")
    if rm and desc:   # v4: карта репозитория/сигнатуры/call sites в бюджете токенов вместо files[:4] + read(12000); сбой -> прежний путь
        b = rm.context_for_task(ROOT, desc, files)
        if b is not None and b["text"]: return b["text"] + ("\n\n[усечено: %s]" % ", ".join(b["truncated"]) if b["truncated"] else "")
    out = []
    for f in files[:4]:
        p = os.path.realpath(f if os.path.isabs(f) else os.path.join(ROOT, f))
        if not p.startswith(os.path.realpath(ROOT) + os.sep) or not os.path.isfile(p): out.append("[%s: файла нет/вне корня — не выдумываю]" % f); continue
        try: out.append("=== %s (только чтение, обрезано) ===\n%s" % (f, open(p, encoding="utf-8", errors="replace").read(12000)))
        except Exception as e: out.append("[%s: %s]" % (f, e))
    return "\n\n".join(out)
def run_task(t, m, stop):
    w = banned(t["desc"])
    if w: return finish(t, False, dict(status="blocked", why=w, model=None)) or log("%s: ЗАБЛОКИРОВАНА (%s)" % (t["id"], w))
    if not yield_gpu(stop): return finish(t, False, dict(why="остановка")) or None
    ctx = read_ctx(t["files"], t["desc"]); lk = _swap_locks.setdefault(m["url"], threading.Lock()) if m["via"] == "swap" else None
    ask = ("Задача (%s): %s\n\n%s\n\nДай: 1) РАЗБОР (кратко, по делу), 2) КОД/РЕШЕНИЕ в блоках, 3) риски. Не применяй ничего к живым службам — только предложение."
           % (t["type"], t["desc"], ctx)).strip()
    def call(msgs):
        lease = None; wt = v4("worktrees")
        if wt:   # v4: ОДИН межпроцессный GPU admission; чат/отмена перепроверяются ПОСЛЕ ожидания lease (прямые endpoints не обходят лимит)
            lease = wt.GpuAdmission(STATE + "/admission").acquire("selfwork:" + m["name"], t["id"], timeout=TMO, recheck=lambda: not (chat_active() or gpu_leased()) and not (stop and stop.is_set()) and (not MULTI15 or resource90()[0]), cancel=stop)
            if lease is None: return None, "нет GPU admission (чат/отмена/таймаут)"
        if lk: lk.acquire()
        try: return chat(m, msgs)
        finally:
            if lk: lk.release()
            if lease: lease.release()
    if V4 and t.get("packet_id"):   # v4: пакет выдаётся только целым и полным
        tp = v4("taskpacket")
        try:
            st = tp.Store(SW); pk = st.get(t["packet_id"])
            if not (pk and st.verify(t["packet_id"]) and not tp.validate_packet(pk)): return finish(t, False, dict(why="пакет %s неполон/повреждён — не выдаю исполнителю" % t["packet_id"], model=m["name"]))
        except Exception as e:
            log("%s: проверка пакета: %s" % (t["id"], e))
            return finish(t, False, dict(why="HOLD_PACKET_VERIFY_EXCEPTION:" + type(e).__name__, model=m["name"]))
    log("%s -> %s" % (t["id"], m["name"])); t0 = time.time()
    a, e = call([{"role": "system", "content": SYS}, {"role": "user", "content": ask}])
    if not a: log("%s: HOLD %s (%s)" % (t["id"], m["name"], e)); return finish(t, False, dict(why="модель %s: %s" % (m["name"], e), model=m["name"]))
    if not yield_gpu(stop): return finish(t, False, dict(why="остановка"))
    ti, e2 = call([{"role": "system", "content": SYS}, {"role": "user", "content": "Для задачи «%s» предложи идею тестов (что и как проверить, граничные случаи), кратко.\n\nРешение:\n%s" % (t["desc"], a[:6000])}])
    wb = banned(a) or banned(ti or "")
    if wb: return finish(t, False, dict(status="blocked", why="выход: " + wb, model=m["name"])) or log("%s: выход заблокирован (%s)" % (t["id"], wb))
    d = OUT + "/" + re.sub(r"[^\w.-]", "_", t["id"]); os.makedirs(d, exist_ok=True); files = {}
    g = GUARD % m["name"]
    files["razbor.md"] = "# %s\n\n> %s\n\n%s\n" % (t["desc"], g, a)
    files["test_idea.md"] = "> %s\n\n%s\n" % (g, ti or "HOLD: идея тестов не получена (%s) — не выдумываю" % e2)
    for i, (lang, code) in enumerate(re.findall(r"```(\w*)\n(.*?)```", a, re.S), 1):
        ext = {"python": "py", "py": "py", "bash": "sh", "sh": "sh", "javascript": "js", "js": "js", "json": "json"}.get(lang.lower(), "txt")
        note = ""
        if ext == "py":
            try: ast.parse(code); note = "# syntax-check: OK (ast.parse, не исполнялся)\n"
            except SyntaxError as se: note = "# syntax-check: ОШИБКА %s\n" % se
        cm = "//" if ext == "js" else "#"
        files["code_%d.%s.staged" % (i, ext)] = ("%s %s\n%s" % (cm, g, note) if ext != "json" else "") + code
    for n, c in files.items(): open(d + "/" + n, "w", encoding="utf-8").write(c)
    man = dict(task=t, model=m["name"], model_id=m.get("model"), url=m["url"], ts=time.time(), took_s=round(time.time() - t0, 1), status="ready_for_review",
               applied=False, note="стейджинг; ручной гейт перед продом; обучение не включалось", v4=dict(enabled=V4, packet_id=t.get("packet_id"), provenance=t.get("provenance"), picked=m.get("_v4")),
               files={n: sha(c) for n, c in files.items()})
    jsave(d + "/MANIFEST.json", man); finish(t, False, dict(status="ready_for_review", model=m["name"], out=d)); log("%s: готово к ревью (%s, %.0fс)" % (t["id"], m["name"], man["took_s"]))
def worker(m, stop):
    while not stop.is_set():
        t = next_task(m["name"])
        if not t: return
        if MULTI15:
            with _lock:
                _ACTIVE[t["id"]]=dict(slot=m.get("_worker_slot","UNKNOWN"),model=m["name"])
                _runtime_receipt()
        try: run_task(t, m, stop)
        except Exception as e: log("%s: сбой %s" % (t["id"], e)); finish(t, False, dict(why=str(e)[:200], model=m["name"]))
def cycle(stop=None):
    """Real model-backed staging work only, never native COMBANK acceptance."""
    stop = stop or threading.Event()
    if MULTI15 and (not V4 or not v4("worktrees")):
        return dict(status="HOLD",reason="MULTI15_REQUIRES_SHARED_GPU_ADMISSION")
    if MULTI15:
        ready,why=resource90()
        if not ready:
            return dict(status="HOLD",reason=why,configured_slots=15)
    ms = code_models()
    pool = worker_plan(ms)
    if not pool:
        q = [t for t in load_queue() if t["id"] not in jload(DONE, {})]
        log("HOLD: нет доступных code-capable моделей (очередь %d)" % len(q))
        return dict(status="HOLD",reason="NO_LIVE_CODE_CAPABLE_MODEL",queue=len(q))
    for _pass in range(len(ms) if V4 else 1):
        ths = [threading.Thread(target=worker, args=(m, stop), daemon=True, name=m.get("_worker_slot","nox-"+m["name"])) for m in pool]
        [x.start() for x in ths]; [x.join() for x in ths]
        if not V4 or stop.is_set(): break
        done, holds = jload(DONE, {}), jload(HOLDS, {})
        if not any(t["id"] not in done and holds.get(t["id"]) and any(_untried(holds[t["id"]], m["name"]) for m in pool) for t in load_queue()): break
    return dict(status="OK",worker_slots=[m.get("_worker_slot") for m in pool if m.get("_worker_slot")],
                model_routes=sorted(set((m["name"],m.get("model")) for m in pool)),
                synthetic_workers=0,production_combank_accepted=False)
def serve():
    lock = _engine_lock()
    if lock is None:
        print(json.dumps({"status":"HOLD","reason":"OTHER_SELFWORK_PROCESS_OWNS_QUEUE"}))
        return
    with lock:
        log("selfwork старт (training OFF, ready_for_review only; AUTO15=%s)"%MULTI15)
        stop = threading.Event()
        while True:
            try:
                r = cycle(stop); idle = float(os.environ.get("NOX_SELFWORK_IDLE", 60))
                if r["status"] == "HOLD": idle = max(idle, 120)
            except Exception as e: log("цикл: %s" % e); idle = 60
            time.sleep(idle)
def status():
    q = load_queue()
    done, holds = jload(DONE, {}), jload(HOLDS, {})
    staged = jload(SW + "/pending_review.json", {})
    blocked = {k for k, v in holds.items() if v.get("status") == "blocked"}
    blocked.update(k for k, v in done.items() if v.get("status") == "blocked")
    pending = set(staged)
    pending.update(k for k, v in done.items() if v.get("status") == "ready_for_review")
    excluded = set(done) | set(staged) | blocked
    return dict(
        queue_open=[t["id"] for t in q if t["id"] not in excluded],
        done=0,  # native COMBANK owns acceptance; historic done.json is unverified
        done_native_combank=0,
        legacy_done_unverified=len(done),
        ready_for_review=sorted(pending),
        blocked=sorted(blocked),
        holds={k: v.get("why") for k, v in holds.items()},
        models=[m["name"] for m in code_models()],
        chat_active=chat_active(), gpu_leased=gpu_leased(),
        local_staging_not_native_accepted=True)
if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "status"
    if c == "serve": serve()
    elif c == "once":
        lock=_engine_lock()
        if lock is None:
            print(json.dumps({"status":"HOLD","reason":"OTHER_SELFWORK_PROCESS_OWNS_QUEUE"},ensure_ascii=False))
        else:
            with lock: print(json.dumps(cycle(), ensure_ascii=False))
    elif c == "add": print(add_task(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    elif c == "models": print(json.dumps(code_models(), ensure_ascii=False, indent=1))
    else: print(json.dumps(status(), ensure_ascii=False, indent=1))
