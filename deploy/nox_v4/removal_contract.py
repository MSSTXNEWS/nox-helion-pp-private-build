# -*- coding: utf-8 -*-
"""SRV-MODEL-005-V4-01: КОНТРАКТ снятия моделей (замена допуска «открытый порт / первый weight-like файл»). stdlib, `python3 -I`.

ЭТОТ МОДУЛЬ НИЧЕГО НЕ УДАЛЯЕТ САМ ПО СЕБЕ: dry-run — по умолчанию; --apply исполняется ТОЛЬКО при state/owner_consent.json с plan_sha ТОЧНО этого плана
(гейт 3: физическое снятие — решение владельца). Тесты используют подставной remover; os.remove в тестах не вызывается.

Контракт позиции (item):  planned -> replacement_verified -> quiesced -> committed   |   blocked(reason)   |   partial(reason)
  * replacement_verified = квитанция покрытия КОНКРЕТНОЙ функции, языков и версии (state/successor_receipts.json: реальные задачи, verified_by, receipt_id,
    идентичность файлов преемника), полный artifact set преемника, имена cov существуют в действительной карте. Порт/health/longctx.py/grep fallback — НЕ доказательство.
  * Блокируют позицию: ошибка SHA (ERR), неполный/пустой artifact set (tokenizer.model — не веса), неизвестная доступность процессов (/proc виден не полностью),
    реальный путь вне разрешённого корня (symlink родителя), файл открыт (хоть один из набора -> блок ВСЕЙ позиции: частично занятый набор не режется).
  * До удаления фиксируются st_dev/st_ino/size/mtime_ns/sha256; единый lease (flock) покрывает остановку загрузчика, закрытие mmap и commit.
  * Частичный результат: роль НЕ отключается, общий статус УДАЛЕНО не выдаётся, дальнейшая очистка останавливается (stop-on-partial).
  * Повторный запуск идемпотентен; восстановление после остановки между шагами — по journal + state; освобождённые байты = только committed позиции.
Роль отключается (NOX_LOAD_SKIP) ТОЛЬКО для committed позиций.
"""
import fcntl, glob, hashlib, json, os, re, shutil, socket, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V

GB = 1e9
STRICT_WEIGHT_EXT = (".gguf", ".safetensors", ".onnx", ".bin", ".pt", ".pth", ".ckpt", ".npz")   # .model (sentencepiece tokenizer) — НЕ веса
META_EXT = (".json", ".txt", ".vocab", ".tiktoken", ".merges", ".model", ".yaml", ".yml")
CORE = re.compile(r"(^|/)(body|opus-?35b|qwen3\.6|huihui|glm-?4|coder-?30b|qwq|gpt-oss|nemotron|adv-qwen3-30b|cascade|stewards|mistral-small|gemma-?3-27)", re.I)
TRAIN = re.compile(r"train|lora|adapter|checkpoint|ckpt|finetune|fine-tune|dataset|optimizer|nox_v\d", re.I)
NON_MODEL_COVERAGE = {"razum"}      # код-модуль, а не checkpoint: покрытие только по квитанции
STATES = ("planned", "replacement_verified", "quiesced", "committed", "blocked", "partial")
PLAN_SCHEMA = "nox.removal.plan.v2"
HOLD_EXIT = 75
PARTIAL_EXIT = 74


def removal_policy(max_gb=60, max_core=2):
    return dict(version="replacement-proof-v2", max_gb=max_gb, max_core=max_core,
                core_pattern=CORE.pattern, core_flags=CORE.flags,
                train_pattern=TRAIN.pattern, train_flags=TRAIN.flags,
                weight_extensions=list(STRICT_WEIGHT_EXT),
                non_model_coverage=sorted(NON_MODEL_COVERAGE),
                quiescence="full-proc-visibility-no-open-members",
                stop_on_partial=True)


# ---------------- примитивы ----------------
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def real_inside(p, roots):
    """-> (ok, realpath). Реальный путь (после ВСЕХ symlink родителей) обязан лежать внутри одного из разрешённых корней."""
    rp = os.path.realpath(p)
    for r in roots:
        rr = os.path.realpath(r)
        if rp == rr or rp.startswith(rr + os.sep):
            return True, rp
    return False, rp


def http_health(port, timeout=0.8):
    """-> dict(status=UP|DOWN|UNHEALTHY|EMPTY|TIMEOUT, http=int|None). UP только при HTTP 200 на /health. Открытый TCP, 503, пустой ответ, таймаут — не UP."""
    try:
        s = socket.create_connection(("127.0.0.1", int(port)), timeout=timeout)
    except OSError:
        return dict(status="DOWN", http=None)
    try:
        s.settimeout(timeout)
        try:
            s.sendall(b"GET /health HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
            data = s.recv(256)
        except socket.timeout:
            return dict(status="TIMEOUT", http=None)
        except OSError:
            return dict(status="EMPTY", http=None)
        if not data:
            return dict(status="EMPTY", http=None)
        m = re.match(rb"HTTP/\d\.\d\s+(\d{3})", data)
        if not m:
            return dict(status="EMPTY", http=None)
        code = int(m.group(1))
        return dict(status="UP" if code == 200 else "UNHEALTHY", http=code)
    finally:
        try: s.close()
        except OSError: pass


PF_KTHREAD = 0x00200000


def is_kthread(pd):
    """Ядровой тред (kthreadd и дети): флаг PF_KTHREAD в /proc/<pid>/stat (поле 9, читается без root). Не читается/не распознан -> False (остаётся блокирующим)."""
    try:
        with open(pd + "/stat") as f: st = f.read()
        return bool(int(st[st.rindex(")") + 2:].split()[6]) & PF_KTHREAD)
    except (OSError, ValueError, IndexError):
        return False


def open_files_vis(proc="/proc"):
    """-> (set(realpath), visibility). visibility FULL только если прочитаны fd и maps ВСЕХ процессов; иначе PARTIAL/UNKNOWN (позиции блокируются)."""
    out, bad, seen, kth = set(), 0, 0, 0
    if not os.path.isdir(proc):
        return out, dict(status="UNKNOWN", unreadable=0, seen=0, why="нет /proc")
    me = str(os.getpid())
    for pd in glob.glob(proc + "/[0-9]*"):
        if pd.endswith("/" + me):
            continue
        seen += 1
        try:
            for fd in os.listdir(pd + "/fd"):
                try: out.add(os.path.realpath(os.readlink(pd + "/fd/" + fd)))
                except OSError: pass
            with open(pd + "/maps", errors="replace") as mf:
                for l in mf:
                    i = l.find("/")
                    if i > 0:
                        out.add(os.path.realpath(l[i:].split(" (deleted)")[0].strip()))
        except (ProcessLookupError, FileNotFoundError):
            seen -= 1                                          # процесс завершился между glob и чтением: видимость не потеряна
        except OSError:                                        # PermissionError и пр.: чужой процесс не прочитан -> видимость неполная
            if is_kthread(pd):                                 # ядровой тред не держит файлы модели: не даёт ложный UNKNOWN (проверка занятости остальных НЕ ослаблена)
                kth += 1
            else:
                bad += 1
    vis = dict(status="FULL" if bad == 0 else "PARTIAL", unreadable=bad, seen=seen, kthreads_skipped=kth)
    return out, vis


def artifact_set(d):
    """Полнота набора файлов каталога. -> dict(status=COMPLETE|INCOMPLETE|NO_WEIGHTS|MISSING, weights, problems). tokenizer.model/конфиги — не веса."""
    if not d or not os.path.isdir(d):
        return dict(status="MISSING", weights=[], problems=["каталога нет"])
    weights, names, problems = [], set(), []
    for dp, dn, fn in os.walk(d):
        for f in fn:
            p = os.path.join(dp, f); names.add(os.path.relpath(p, d))
            fl = f.lower()
            if fl.endswith((".incomplete", ".part", ".tmp")): problems.append("недокачан: " + f)
            if fl.endswith(STRICT_WEIGHT_EXT) and not os.path.islink(p):
                try:
                    if os.path.getsize(p) > (1 << 20): weights.append(os.path.relpath(p, d))
                except OSError: pass
    if not weights:
        return dict(status="NO_WEIGHTS", weights=[], problems=problems + ["нет файлов весов (tokenizer/конфиги не считаются)"])
    shards = {}
    for w in weights:
        m = re.search(r"-(\d{5})-of-(\d{5})\.", w)
        if m: shards.setdefault((re.sub(r"-\d{5}-of-\d{5}", "", w), int(m.group(2))), set()).add(int(m.group(1)))
    for (base, n), have in shards.items():
        miss = sorted(set(range(1, n + 1)) - have)
        if miss: problems.append("шарды %s: нет %s из %d" % (base, miss, n))
    for idx in [w for w in names if w.endswith(".safetensors.index.json")]:
        try:
            wm = json.load(open(os.path.join(d, idx), encoding="utf-8")).get("weight_map", {})
            for sh in sorted(set(wm.values())):
                if sh not in names: problems.append("в index.json указан %s, файла нет" % sh)
        except (OSError, ValueError):
            problems.append("index.json нечитаем: " + idx)
    return dict(status="INCOMPLETE" if problems else "COMPLETE", weights=sorted(weights), problems=problems)


def identity(p):
    st = os.stat(p)
    return dict(st_dev=st.st_dev, st_ino=st.st_ino, size=st.st_size, mtime_ns=st.st_mtime_ns)


# ---------------- окружение (подставляется в тестах) ----------------
class Env:
    def __init__(self, root=None, remover=None, opener=None, prober=None, hasher=None):
        self.R = root or os.environ.get("NOX_ROOT", "/workspace/nox")
        self.ST = self.R + "/state"; self.CR = self.R + "/control_reports"; self.MODELS = self.R + "/models"; self.SHM = os.environ.get("NOX_SHM", "/dev/shm")
        self.remove = remover or self._refuse_remove
        self.open_files = opener or open_files_vis
        self.probe = prober or http_health
        self.sha = hasher or sha256_file

    @staticmethod
    def _refuse_remove(path):
        raise PermissionError("физическое удаление недоступно: remover не подставлен (гейт 3)")


# ---------------- карта / позиции ----------------
def load_map(env, explicit=None):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for p in (explicit, os.environ.get("NOX_MODEL_MAP"), here + "/model_map.json", env.R + "/control_repo/deploy/model_map.json", env.R + "/deploy/model_map.json"):
        if p and os.path.isfile(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
                if isinstance(d, dict): d = d.get("models") or d.get("map") or []
                return [e for e in d if isinstance(e, dict) and e.get("name")], p
            except Exception: continue
    return [], None


def check_cov_names(items, by_name):
    """Имена cov обязаны существовать в действительной карте (иначе покрытие молча уходило бы в проверку порта). -> {item_id: [неизвестные имена]}."""
    bad = {}
    for it in items:
        miss = [n for n in it["cov"]["names"] if n not in by_name and n not in NON_MODEL_COVERAGE]
        if miss: bad[it["id"]] = miss
    return bad


def abs_p(env, p): return p if os.path.isabs(p) else os.path.join(env.R, p)


def gather_files(env, it, by_name, cover_real):
    """Файлы позиции с идентичностью. Возвращает dict(files, problems, core_touch). Выход realpath за корень / CORE / TRAIN / папка старшей — блок/отсев."""
    problems, files, core_touch = [], [], False
    toks = set(it.get("tokens", [])) if it.get("map", "x") is None else set()
    dirs = []
    if it.get("map", "x") is None:
        for dp, dn, fn in os.walk(env.MODELS):
            if set(dp.split("/")) & toks: dirs.append(dp)
    else:
        e = by_name.get(it["name"])
        if e and e.get("path"):
            d = abs_p(env, e["path"]); ok, rp = real_inside(d, [env.MODELS])
            if os.path.exists(d) and not ok:
                problems.append("реальный путь %s вне %s (symlink родителя?)" % (rp, env.MODELS))
            elif os.path.realpath(d) in cover_real:
                problems.append("папка позиции совпадает с папкой старшей — не трогаю")
            else:
                dirs.append(d)
    shm_tok = (toks | {it["name"]}) if it.get("map", "x") is not None else toks
    if it.get("map", "x") is not None and by_name.get(it["name"], {}).get("path"):
        shm_tok |= {os.path.basename(abs_p(env, by_name[it["name"]]["path"]))}
    if it.get("ctx"): shm_tok |= {"qwen25-14b-1m" if "14b" in it["name"] else "qwen25-7b-1m"}
    cand = []
    for d in dirs:
        for dp, dn, fn in os.walk(d):
            for f in fn: cand.append((os.path.join(dp, f), "disk"))
    if os.path.isdir(env.SHM):
        for dp, dn, fn in os.walk(env.SHM):
            comps = set(dp.split("/"))
            for f in fn:
                if (comps & shm_tok) or f in shm_tok or os.path.splitext(f)[0] in shm_tok: cand.append((os.path.join(dp, f), "shm"))
    for p, where in cand:
        if os.path.islink(p): problems.append("симлинк-файл пропущен: " + p); continue
        ok, rp = real_inside(p, [env.MODELS] if where == "disk" else [env.SHM])
        if not ok: problems.append("реальный путь файла %s вне разрешённого корня" % rp); continue
        if any(rp == c or rp.startswith(c + os.sep) for c in cover_real): continue
        if CORE.search(p): core_touch = True; continue
        if TRAIN.search(p): continue
        try:
            idn = identity(p)
        except OSError as ex:
            problems.append("stat %s: %s" % (p, ex)); continue
        if idn["size"] > 0: files.append(dict(path=p, real=rp, where=where, **idn))
    return dict(files=files, problems=problems, core_touch=core_touch)


def load_receipts(env):
    rows = V.jload(env.ST + "/successor_receipts.json", {}) or {}
    return rows if isinstance(rows, dict) else {}


def receipt_fingerprint(receipt):
    return V.sha256_obj(receipt) if isinstance(receipt, dict) else None


def plan_fingerprint(plan):
    fields = ("path", "real", "where", "st_dev", "st_ino", "size", "mtime_ns", "sha256")
    return V.sha256_obj(dict(
        schema=plan["schema"], model_map=plan["map"], model_map_sha=plan["model_map_sha"],
        scope_sha=plan["scope_sha"], policy=plan["policy"], core_hit=plan["core_hit"],
        visibility=plan["visibility"].get("status"),
        items=[dict(id=r["id"], name=r["name"], fn=r["fn"], langs=r["langs"],
                    covered_by=r["covered_by"], receipt=r["receipt"], receipt_sha=r["receipt_sha"],
                    state=r["state"], planned_bytes=r["planned_bytes"],
                    files=[{k: f[k] for k in fields} for f in r["files"]]) for r in plan["items"]]))


def coverage(env, it, by_name, receipts, name_bad):
    """Квитанция покрытия функции/языков/версии + полный artifact set преемника. -> (ok, [причины])."""
    why = []
    if it["id"] in name_bad: why.append("cov-имена не найдены в карте: %s" % name_bad[it["id"]])
    r = receipts.get(it["id"])
    if not isinstance(r, dict) or not r: return False, why + ["нет квитанции покрытия (функция=%s, языки=%s): порт/longctx/grep — не доказательство" % (it.get("fn"), it.get("langs"))]
    for k in ("receipt_id", "verified_by", "successor", "function", "languages", "version", "real_tasks"):
        if not r.get(k): why.append("квитанция без поля " + k)
    if r.get("function") != it.get("fn"): why.append("квитанция покрывает функцию %r, нужна %r" % (r.get("function"), it.get("fn")))
    need = set(it.get("langs") or [])
    if "*" not in need and not need <= set(r.get("languages") or []) and "*" not in (r.get("languages") or []): why.append("языки квитанции %s не покрывают %s" % (r.get("languages"), sorted(need)))
    if r.get("successor") not in (it["cov"]["names"] or ["holder"]) and r.get("successor") != "holder": why.append("преемник %r не из списка покрытия %s" % (r.get("successor"), it["cov"]["names"]))
    sn = r.get("successor")
    if sn in by_name and by_name[sn].get("path"):
        a = artifact_set(abs_p(env, by_name[sn]["path"]))
        if a["status"] != "COMPLETE": why.append("artifact set преемника %s: %s %s" % (sn, a["status"], a["problems"][:2]))
        successor_files = r.get("successor_files")
        if not isinstance(successor_files, list):
            successor_files = []
        root = abs_p(env, by_name[sn]["path"])
        seen = set()
        for f in successor_files:    # идентичность преемника не менялась после проверки
            rel = f.get("rel") if isinstance(f, dict) else None
            if (not isinstance(rel, str) or os.path.isabs(rel) or rel in seen
                    or any(part in ("", ".", "..") for part in rel.split(os.sep))):
                why.append("некорректный или повторный путь в квитанции преемника")
                continue
            seen.add(rel)
            p = os.path.join(root, rel)
            if not real_inside(p, [root])[0]:
                why.append("путь квитанции преемника вне каталога: " + rel)
                continue
            try:
                cur = identity(p)
                if cur["size"] != f.get("size") or cur["mtime_ns"] != f.get("mtime_ns"): why.append("преемник изменился после проверки: " + f["rel"])
            except OSError: why.append("файл преемника исчез: " + f["rel"])
        if not seen or not set(a["weights"]) <= seen:
            why.append("квитанция преемника не фиксирует каждый файл весов")
    elif sn not in NON_MODEL_COVERAGE and sn != "holder":
        why.append("преемник %r не найден в карте" % sn)
    return (not why), why


# ---------------- план и состояние ----------------
def build_plan(env, items, mp, mpath, *, max_gb=60, max_core=2):
    items = list(items)
    by_name = {e["name"]: e for e in mp}
    name_bad = check_cov_names(items, by_name)
    cover_real = set()
    for it in items:
        for cn in it["cov"]["names"]:
            e = by_name.get(cn)
            if e and e.get("path"): cover_real.add(os.path.realpath(abs_p(env, e["path"])))
    receipts = load_receipts(env); opened, vis = env.open_files(); rows = []; core_hit = 0
    for it in items:
        g = gather_files(env, it, by_name, cover_real); blocked = list(g["problems"]); hashed = []
        if g["core_touch"]: core_hit += 1; blocked.append("резолв задел CORE-путь (защита)")
        ok_cov, cwhy = coverage(env, it, by_name, receipts, name_bad)
        if not ok_cov: blocked += cwhy
        if vis["status"] != "FULL": blocked.append("доступность процессов UNKNOWN (/proc: %s, нечитаемых %s) — блок" % (vis["status"], vis.get("unreadable")))
        if it.get("map", "x") is not None:
            e = by_name.get(it["name"])
            if e and e.get("path") and not any(f["where"] == "disk" for f in g["files"]) and os.path.isdir(abs_p(env, e["path"])):
                a = artifact_set(abs_p(env, e["path"]))
                if a["status"] in ("INCOMPLETE", "NO_WEIGHTS") and g["files"]: blocked.append("artifact set снимаемой позиции %s: %s" % (a["status"], a["problems"][:2]))
        busy = [f["real"] for f in g["files"] if f["real"] in opened or f["path"] in opened]
        if busy: blocked.append("набор частично занят (%d файлов открыто) — блок ВСЕЙ позиции" % len(busy))
        for f in g["files"]:           # sha256 на точном плане (только для позиций, прошедших остальные проверки); ERR блокирует позицию
            if blocked:
                hashed.append(dict(f, sha256="NOT_COMPUTED(blocked)")); continue
            try: h = env.sha(f["path"])
            except OSError: h = None
            if not isinstance(h, str) or not re.fullmatch(r"[a-f0-9]{64}", h):
                h = "ERR"; blocked.append("ошибка SHA: " + f["path"])
            hashed.append(dict(f, sha256=h))
        proof = receipts.get(it["id"])
        if not hashed and not blocked:
            blocked.append("нет точного набора файлов к снятию")
        rows.append(dict(id=it["id"], name=it["name"], fn=it.get("fn"), langs=it.get("langs"), covered_by=it["cov"]["names"], files=hashed, planned_bytes=sum(f["size"] for f in hashed),
                         state="blocked" if blocked else "replacement_verified", reason=blocked,
                         receipt=proof.get("receipt_id") if isinstance(proof, dict) else None,
                         receipt_sha=receipt_fingerprint(proof)))
    plan = dict(schema=PLAN_SCHEMA, map=mpath, model_map_sha=V.sha256_obj(mp),
                scope_sha=V.sha256_obj(items), policy=removal_policy(max_gb, max_core),
                items=rows, core_hit=core_hit, visibility=vis)
    plan["plan_sha"] = plan_fingerprint(plan)
    return plan


def write_plan_once(env, plan):
    p = "%s/consolidate_plan.%s.json" % (env.ST, plan["plan_sha"][:12]); os.makedirs(env.ST, exist_ok=True)
    try:
        with open(p, "x", encoding="utf-8") as f: json.dump(plan, f, ensure_ascii=False, indent=1, sort_keys=True)
    except FileExistsError: pass
    return p


def consent_ok(env, plan):
    c = V.jload(env.ST + "/owner_consent.json", {}) or {}
    x = c.get("consolidate_remove") if isinstance(c, dict) else None
    if not isinstance(x, dict) or plan.get("schema") != PLAN_SCHEMA:
        return False
    try:
        return bool(x.get("approved_by") == "owner" and x.get("plan_sha") == plan["plan_sha"] == plan_fingerprint(plan))
    except (KeyError, TypeError, ValueError):
        return False


def journal(env, **kw): V.jappend(env.ST + "/consolidate_journal.jsonl", kw)


def lease(env):
    os.makedirs(env.ST, exist_ok=True); fh = open(env.ST + "/model_residency.lock", "a+")
    try: fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: fh.close(); return None
    fh.seek(0); fh.truncate(); fh.write(json.dumps(dict(owner="consolidate", pid=os.getpid(), ts=time.time()))); fh.flush(); return fh


def apply_plan(env, plan, max_gb=60, max_core=2):
    """Исполнение плана ТОЛЬКО при согласии владельца. Двухфазно по позиции: (1) проверка всех файлов, (2) удаление; стоп при partial."""
    state = V.jload(env.ST + "/consolidate_state.json", {}) or {}
    try:
        exact_plan = (plan.get("schema") == PLAN_SCHEMA and plan.get("policy") == removal_policy(max_gb, max_core)
                      and plan.get("plan_sha") == plan_fingerprint(plan))
    except (KeyError, TypeError, ValueError):
        exact_plan = False
    if not exact_plan:
        for r in plan["items"]:
            if r["state"] == "replacement_verified":
                r["state"], r["reason"] = "blocked", ["план или политика изменились после расчёта plan_sha"]
        return plan
    total = sum(r["planned_bytes"] for r in plan["items"] if r["state"] == "replacement_verified") / GB
    if total > max_gb or plan["core_hit"] > max_core:
        for r in plan["items"]:
            if r["state"] == "replacement_verified": r["state"], r["reason"] = "blocked", ["аномалия: %.1f ГБ > %s или CORE-касаний %d > %d" % (total, max_gb, plan["core_hit"], max_core)]
        return plan
    lk = lease(env)
    if lk is None:
        for r in plan["items"]:
            if r["state"] == "replacement_verified": r["state"], r["reason"] = "blocked", ["lease занят другим процессом (загрузчик/serving/consolidate)"]
        return plan
    stop = False
    try:
        for r in plan["items"]:
            if stop and r["state"] == "replacement_verified": r["state"], r["reason"] = "blocked", ["остановка после partial: дальнейшая очистка не выполняется"]; continue
            previous = state.get(r["id"], {})
            if previous.get("state") == "committed" and previous.get("plan_sha") == plan["plan_sha"] and all(not os.path.lexists(f["path"]) for f in r["files"]):
                r["state"], r["freed_bytes"] = "committed", previous.get("freed_bytes", 0)
                continue
            if r["state"] != "replacement_verified": continue
            if not r["files"] or not r["receipt_sha"] or r["receipt_sha"] != receipt_fingerprint(load_receipts(env).get(r["id"])):
                r["state"], r["reason"] = "blocked", ["точная квитанция преемника изменилась или недоступна под lease"]
                journal(env, ev="blocked", id=r["id"], why=r["reason"]); continue
            opened, vis = env.open_files()                         # перепроверка под lease
            if vis["status"] != "FULL" or any(f["real"] in opened for f in r["files"]):
                r["state"], r["reason"] = "blocked", ["под lease: процессы UNKNOWN либо набор занят"]; journal(env, ev="blocked", id=r["id"], why=r["reason"]); continue
            r["state"] = "quiesced"; journal(env, ev="quiesced", id=r["id"], plan_sha=plan["plan_sha"])
            bad = []
            for f in r["files"]:                                    # фаза 1: идентичность + sha ДО первого удаления
                try:
                    cur = identity(f["path"])
                    if any(cur[k] != f[k] for k in ("st_dev", "st_ino", "size", "mtime_ns")): bad.append("идентичность изменилась: " + f["path"]); continue
                    if env.sha(f["path"]) != f["sha256"]: bad.append("sha256 не совпал: " + f["path"])
                except OSError as ex: bad.append("%s: %s" % (f["path"], ex))
            if bad:
                r["state"], r["reason"] = "blocked", bad; journal(env, ev="blocked", id=r["id"], why=bad); continue
            freed, removed = 0, []
            try:
                for f in r["files"]:                                # фаза 2: удаление
                    env.remove(f["path"]); removed.append(f["path"]); freed += f["size"]; journal(env, ev="removed", id=r["id"], path=f["path"], size=f["size"])
            except Exception as ex:
                r["state"], r["reason"], r["removed_files"], r["freed_bytes"] = "partial", ["сбой удаления: %s (удалено %d из %d)" % (ex, len(removed), len(r["files"]))], removed, freed
                journal(env, ev="partial", id=r["id"], removed=len(removed)); stop = True; continue
            left = [f["path"] for f in r["files"] if os.path.exists(f["path"])]
            if left: r["state"], r["reason"], r["freed_bytes"] = "partial", ["после удаления остались: %s" % left[:3]], freed; stop = True; continue
            r["state"], r["freed_bytes"] = "committed", freed; state[r["id"]] = dict(state="committed", freed_bytes=freed, plan_sha=plan["plan_sha"], ts=time.time()); V.jsave_atomic(env.ST + "/consolidate_state.json", state)
            journal(env, ev="committed", id=r["id"], freed=freed)
    finally:
        lk.seek(0); lk.truncate(); fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    return plan


def disable_roles(env, committed_names):
    """NOX_LOAD_SKIP только для committed. (Вызывается лишь после apply_plan.)"""
    if not committed_names: return None
    pj = V.jload(env.ST + "/compute_policy.json", {}) or {}
    cur = pj.get("NOX_LOAD_SKIP") or os.environ.get("NOX_LOAD_SKIP") or "gpt-oss-120b"
    skip = sorted({x.strip() for x in cur.split(",") if x.strip()} | set(committed_names)); pj["NOX_LOAD_SKIP"] = ",".join(skip)
    V.jsave_atomic(env.ST + "/compute_policy.json", pj); return pj["NOX_LOAD_SKIP"]


def report(env, plan, applied, consent):
    L = ["=== NOX CONSOLIDATE (контракт v4) %s mode=%s plan_sha=%s ===" % (time.strftime("%FT%T"), "APPLY" if applied else "DRY", plan["plan_sha"][:16]),
         "доступность процессов: %s; owner_consent: %s" % (plan["visibility"].get("status"), "ЕСТЬ для этого плана" if consent else "НЕТ (ждёт owner_consent.json c plan_sha) — удаление недоступно")]
    tot_plan = tot_freed = 0; counts = {}
    for r in plan["items"]:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
        tot_plan += r["planned_bytes"] if r["state"] != "blocked" else 0; tot_freed += r.get("freed_bytes", 0) if r["state"] == "committed" else 0
        L.append("  %-9s %-22s %-22s %s%s" % (r["id"], r["name"], r["state"].upper(), "; ".join(r["reason"])[:240] if r["reason"] else "ok", ("  [%.2f ГБ]" % (r["planned_bytes"] / GB)) if r["files"] else ""))
    L.append("ИТОГ: позиций по состояниям %s; к снятию (replacement_verified) %.2f ГБ; ОСВОБОЖДЕНО (только committed) %.2f ГБ" % (counts, tot_plan / GB, tot_freed / GB))
    if any(r["state"] == "partial" for r in plan["items"]): L.append("ВНИМАНИЕ: есть partial — полного отключения/освобождения НЕ заявляется")
    os.makedirs(env.CR, exist_ok=True)
    open(env.CR + "/consolidate.txt", "w", encoding="utf-8").write("\n".join(L) + "\n"); return L


def main(items, argv, env=None):
    env = env or Env(remover=os.remove if "--i-understand-physical-removal" in argv else None)
    apply = "--apply" in argv
    os.makedirs(env.ST, exist_ok=True)
    mp, mpath = load_map(env)
    if len(mp) < 40:
        print("HOLD: model_map.json не найдена/мала (%d, %s) — НИЧЕГО не трогаю" % (len(mp), mpath)); return HOLD_EXIT
    plan = build_plan(env, items, mp, mpath); path = write_plan_once(env, plan); consent = consent_ok(env, plan)
    # совместимый tsv-манифест (path,size,sha256,where,id,name,reason)
    with open(env.ST + "/consolidate_manifest.tsv", "w", encoding="utf-8") as mf:
        mf.write("path\tsize\tsha256\twhere\tid\tname\tstate\n")
        for r in plan["items"]:
            for f in r["files"]: mf.write("%s\t%d\t%s\t%s\t%s\t%s\t%s\n" % (f["path"], f["size"], f["sha256"], f["where"], r["id"], r["name"], r["state"]))
    applied = False
    if apply:
        if not consent:
            print("ОТКАЗ: --apply без owner_consent.json для plan_sha=%s — физическое снятие ждёт согласия владельца" % plan["plan_sha"][:16])
        elif env.remove is Env._refuse_remove:
            print("ОТКАЗ: remover не подставлен (нужен явный --i-understand-physical-removal)")
        else:
            plan = apply_plan(env, plan)
            applied = True
            disable_roles(env, [r["name"] for r in plan["items"] if r["state"] == "committed"])
    for ln in report(env, plan, applied, consent): print(ln)
    states = {r["state"] for r in plan["items"]}
    if "partial" in states:
        return PARTIAL_EXIT
    if (apply and (not applied or states != {"committed"})) or (not apply and states != {"replacement_verified"}):
        return HOLD_EXIT
    return 0
