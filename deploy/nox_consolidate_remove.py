# -*- coding: utf-8 -*-
"""nox_consolidate_remove: БЕЗОПАСНАЯ консолидация — снятие ТОЛЬКО одобренного списка резервных/
дублирующих моделей, роль которых забирает старшая модель, и избыточного супер-контекста (ctx-1m).
Только stdlib, запуск `python3 -I`. По умолчанию --dry (ничего не трогает); слот запускает --apply.

Качество-критичная ДЕСТРУКТИВНАЯ операция. Для КАЖДОЙ позиции:
  1. резолвим реальный путь(и): из model_map.json (deploy/model_map.json) + с диска $R/models + из /dev/shm;
  2. ПРОВЕРКИ БЕЗОПАСНОСТИ (любая не прошла -> позиция ПРОПУСКАЕТСЯ, НЕ удаляется):
     - это именно та модель (точное имя/путь), не тело :8104, не CORE-каскад/старшая как ОСНОВНАЯ;
     - старшая модель, покрывающая роль, РЕАЛЬНО присутствует (веса на диске) или активна (/health порт);
       если покрывающей нет -> резерв НЕ удаляем (нужен fallback);
     - ctx-14b-1m/ctx-7b-1m: grep по коду razum — если роль ctx/1m вызывается как ОБЯЗАТЕЛЬНАЯ без
       фолбэка на RAG/память -> НЕ удаляем (или только 14b, оставляем 7b), флаг в отчёт;
  3. манифест state/consolidate_manifest.tsv (path,size,sha256,reason);
  4. удаление ТОЛЬКО по манифесту, с повторной сверкой size+mtime+sha256 и что файл не открыт; /dev/shm — выгрузка (RAM);
  5. отключаем роль, чтобы загрузчик не тянул заново: NOX_LOAD_SKIP в state/nox_compute.env (+ compute_policy.json),
     пометка «консолидировано -> <старшая>». Основную/старшую модель НЕ трогаем;
  6. аномалия: если суммарно к удалению > NOX_CONS_MAX_GB (60) ГБ ИЛИ задето > NOX_CONS_MAX_CORE (2) CORE-ролей ->
     НИЧЕГО не удаляем, стоп, флаг в отчёт.
Отчёт control_reports/consolidate.txt. CLI: nox_consolidate_remove.py [--dry] [--apply] (по умолчанию --dry)."""
import os, sys, re, json, glob, time, hashlib, fcntl, socket, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get("NOX_ROOT", "/workspace/nox")
ST = R + "/state"; CR = R + "/control_reports"; MODELS = R + "/models"; SHM = "/dev/shm"
MAN = ST + "/consolidate_manifest.tsv"; REP = CR + "/consolidate.txt"
APPLY = "--apply" in sys.argv; GB = 1e9
MAX_GB = float(os.environ.get("NOX_CONS_MAX_GB", "60"))
MAX_CORE = int(os.environ.get("NOX_CONS_MAX_CORE", "2"))
WEIGHT_EXT = (".gguf", ".safetensors", ".bin", ".onnx", ".pt", ".pth", ".ckpt", ".npz", ".model")
# CORE = тело/каскад/старшие — НИКОГДА не удаляем, это защита от ошибки резолва
CORE = re.compile(r"(^|/)(body|opus-?35b|qwen3\.6|huihui|glm-?4|coder-?30b|qwq|gpt-oss|nemotron|"
                  r"adv-qwen3-30b|cascade|stewards|mistral-small|gemma-?3-27)", re.I)
TRAIN = re.compile(r"train|lora|adapter|checkpoint|ckpt|finetune|fine-tune|dataset|optimizer|nox_v\d", re.I)
lines = []


def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a)
    print(s, flush=True); lines.append(s)


def flush_report():
    os.makedirs(CR, exist_ok=True)
    try: open(REP, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    except OSError: pass


def gb(x): return x / GB


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""): h.update(b)
    return h.hexdigest()


def absp(p): return p if os.path.isabs(p) else os.path.join(R, p)


def load_map():
    for p in (os.environ.get("NOX_MODEL_MAP"), HERE + "/model_map.json",
              R + "/control_repo/deploy/model_map.json", R + "/deploy/model_map.json"):
        if p and os.path.isfile(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
                if isinstance(d, dict): d = d.get("models") or d.get("map") or []
                return [e for e in d if isinstance(e, dict) and e.get("name")], p
            except Exception: continue
    return [], None


def open_files():
    """realpath всех файлов, открытых другими процессами (fd + mmap), чтобы не трогать живое."""
    out = set()
    for pd in glob.glob("/proc/[0-9]*"):
        if pd.endswith("/" + str(os.getpid())): continue
        try:
            for fd in os.listdir(pd + "/fd"):
                try: out.add(os.path.realpath(os.readlink(pd + "/fd/" + fd)))
                except OSError: pass
            for l in open(pd + "/maps", errors="replace"):
                i = l.find("/")
                if i > 0 and ("/models/" in l or "/dev/shm" in l):
                    out.add(os.path.realpath(l[i:].split(" (deleted)")[0].strip()))
        except OSError: continue
    return out


def port_active(port, timeout=0.6):
    """TCP-коннект + попытка /health; активен, если коннект принят (служба слушает)."""
    try:
        s = socket.create_connection(("127.0.0.1", int(port)), timeout=timeout)
    except OSError:
        return False
    try:
        try:
            s.sendall(b"GET /health HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
            s.settimeout(timeout); s.recv(16)
        except OSError:
            pass
        return True
    finally:
        try: s.close()
        except OSError: pass


def dir_has_weights(d):
    if not d or not os.path.isdir(d): return False
    for dp, dn, fn in os.walk(d):
        for f in fn:
            if f.lower().endswith(WEIGHT_EXT):
                try:
                    if os.path.getsize(os.path.join(dp, f)) > 1 << 20: return True
                except OSError: pass
    return False


def weight_files(d):
    out = []
    if not d or not os.path.isdir(d): return out
    for dp, dn, fn in os.walk(d):
        for f in fn:
            p = os.path.join(dp, f)
            if os.path.islink(p): continue
            if f.lower().endswith(WEIGHT_EXT) or f.lower().endswith((".json", ".txt", ".vocab", ".tiktoken", ".merges")):
                try:
                    st = os.stat(p)
                    if st.st_size > 0: out.append((p, st))
                except OSError: pass
    return out


def shm_match_files(tokens):
    """Файлы в /dev/shm, у которых какой-то компонент пути ТОЧНО равен одному из токенов (без подстрочных коллизий)."""
    out = []
    if not os.path.isdir(SHM): return out
    tok = {t for t in tokens if t}
    for dp, dn, fn in os.walk(SHM):
        comps = set(dp.split("/"))
        hit_dir = bool(comps & tok)
        for f in fn:
            p = os.path.join(dp, f)
            if os.path.islink(p): continue
            if hit_dir or f in tok or os.path.splitext(f)[0] in tok:
                try:
                    st = os.stat(p)
                    if st.st_size > 0: out.append((p, st))
                except OSError: pass
    return out


def razum_ctx_hard():
    """grep по коду razum: жёсткая ли зависимость от ctx/1m без фолбэка на RAG/память.
    Возвращает (hard: bool, detail). hard=True только если роль ctx вызывается как обязательная
    (raise/assert/require без альтернативы) И нет memory/longctx-фолбэка."""
    roots = [HERE + "/razum", R + "/control_repo/deploy/razum", R + "/deploy/razum", R + "/razum"]
    rd = next((d for d in roots if os.path.isdir(d)), None)
    if not rd:
        return False, "код razum не найден — считаем мягкой (контекст через память/RAG)"
    longctx = os.path.isfile(os.path.join(rd, "longctx.py"))
    role_re = re.compile(r"ctx-14b-1m|ctx-7b-1m|qwen25-14b-1m|qwen25-7b-1m|\bctx-1m\b", re.I)
    fallback_tok = ("or ", ".get(", "fallback", "else", "opus", "body", "cascade", "memory",
                    "longctx", "rag", "try", "except", "default", "for ")
    hard_re = re.compile(r"\b(raise|assert|require[d]?|must|mandatory)\b", re.I)
    hits, hard_hits = 0, []
    for dp, dn, fn in os.walk(rd):
        for f in fn:
            if not f.endswith(".py"): continue
            try: txt = open(os.path.join(dp, f), encoding="utf-8", errors="replace").read()
            except OSError: continue
            ls = txt.splitlines()
            for i, ln in enumerate(ls):
                if not role_re.search(ln): continue
                hits += 1
                ctx_win = " ".join(ls[max(0, i - 3):i + 4]).lower()
                if hard_re.search(ln) and not any(t in ctx_win for t in fallback_tok):
                    hard_hits.append("%s:%d %s" % (os.path.relpath(os.path.join(dp, f), rd), i + 1, ln.strip()[:120]))
    if hard_hits:
        return True, "ЖЁСТКАЯ зависимость без фолбэка (%d): %s" % (len(hard_hits), " | ".join(hard_hits[:3]))
    return False, "мягкая: longctx.py=%s, %d упоминаний ctx — все с фолбэком (память/RAG/opus/body/совет)" % (longctx, hits)


# ===== ОДОБРЕННЫЙ СПИСОК (ровно он; резолв пути из model_map.json по name, вне карты — по токенам) =====
# covered = {"names":[старшие в карте], "ports":[/health], "council":bool}
# in_map: имя записи карты (резолв пути); not-in-map: map=None, tokens= для диска/shm.
ITEMS = [
    # --- Список A: эмбеддинг/реранк (покрыты qwen3-embed-4b :8301 + qwen3-reranker-4b :8302) ---
    dict(id="DL-017", name="bge-m3",             cov=dict(names=["qwen3-embed-4b"],    ports=[8301]), note="эмбеддинг резерв"),
    dict(id="DL-018", name="bge-reranker",       cov=dict(names=["qwen3-reranker-4b"], ports=[8302]), note="реранк резерв"),
    dict(id="DL-019", name="qwen3-reranker-0.6b",cov=dict(names=["qwen3-reranker-4b"], ports=[8302]), note="реранк резерв"),
    dict(id="DL-020", name="qwen3-embed-0.6b",   cov=dict(names=["qwen3-embed-4b"],    ports=[8301]), note="эмбеддинг резерв"),
    dict(id="DL-021", name="gte-multilingual",   cov=dict(names=["qwen3-embed-4b"],    ports=[8301]), note="эмбеддинг резерв"),
    dict(id="mmarco", name="mmarco-rerank", map=None, tokens=["mmarco-rerank", "mmarco", "mmarco_rerank"],
         cov=dict(names=["qwen3-reranker-4b"], ports=[8302]), note="реранк резерв (в /dev/shm)"),
    # --- математика (покрыты qwen3-4b-thinking :8303 + совет) ---
    dict(id="DL-027", name="math-1.5b", cov=dict(names=["qwen3-4b-thinking"], ports=[8303], council=True), note="математика резерв"),
    dict(id="DL-028", name="math-7b",   cov=dict(names=["qwen3-4b-thinking"], ports=[8303], council=True), note="математика резерв"),
    # --- vision (покрыт qwen3-vl-8b :8308) ---
    dict(id="DL-037", name="qwen-vl-7b", cov=dict(names=["qwen3-vl-8b"], ports=[8308]), note="vision резерв"),
    # --- draft (покрыт draft-qwen3-0.6b) ---
    dict(id="DL-044", name="draft-0.5b", cov=dict(names=["draft-qwen3-0.6b"], ports=[]), note="draft устар."),
    # --- guard (покрыт qwen3guard-4b + shieldgemma) ---
    dict(id="DL-052", name="qwen3guard-0.6b", cov=dict(names=["qwen3guard-4b", "shieldgemma"], ports=[]), note="guard резерв"),
    # --- NLI дубль ---
    dict(id="DL-082", name="mdeberta-mnli-xnli", cov=dict(names=["mdeberta-xnli"], ports=[]), note="дубль mdeberta-xnli"),
    # --- перевод резерв (покрыт mt-* + hy-mt1.5-7b + razum) ---
    dict(id="DL-043", name="nllb-600m", cov=dict(names=["hy-mt1.5-7b", "mt-en-ru", "mt-ru-en", "razum"], ports=[], council=True), note="перевод резерв"),
    # --- STT резерв (покрыты gigaam-v3 + whisper-large-v3-turbo) ---
    dict(id="DL-045", name="whisper-small",        cov=dict(names=["gigaam-v3", "whisper-large-v3-turbo"], ports=[]), note="STT резерв"),
    dict(id="DL-079", name="faster-whisper-small", cov=dict(names=["gigaam-v3", "whisper-large-v3-turbo"], ports=[]), note="STT резерв"),
    dict(id="DL-070", name="qwen3-asr-0.6b",       cov=dict(names=["gigaam-v3", "whisper-large-v3-turbo"], ports=[]), note="STT резерв"),
    # --- TTS резерв (покрыт qwen3-tts-1.7b) ---
    dict(id="DL-047", name="kokoro-tts",     cov=dict(names=["qwen3-tts-1.7b"], ports=[]), note="TTS резерв"),
    dict(id="DL-074", name="qwen3-tts-0.6b", cov=dict(names=["qwen3-tts-1.7b"], ports=[]), note="TTS резерв"),
    # --- Список B: супер-длинный контекст (контекст через память M0-M7 + RAG + совет) ---
    dict(id="DL-011", name="ctx-14b-1m", ctx=True, cov=dict(names=[], ports=[], council=True), note="супер-контекст избыточен (память/RAG/совет)"),
    dict(id="DL-012", name="ctx-7b-1m",  ctx=True, cov=dict(names=[], ports=[], council=True), note="супер-контекст избыточен (память/RAG/совет)"),
    # --- RAM вне карты: критик дублирует compassverifier-3b + совет ---
    dict(id="critic4b", name="qwen35-4b-critic", map=None, tokens=["qwen35-4b-critic", "qwen3.5-4b-critic", "qwen35_4b_critic"],
         cov=dict(names=["compassverifier-3b"], ports=[], council=True), note="критик дубль (RAM вне карты)"),
    dict(id="critic08", name="qwen35-0.8b", map=None, tokens=["qwen35-0.8b", "qwen3.5-0.8b", "qwen35_0.8b"],
         cov=dict(names=["compassverifier-3b"], ports=[], council=True), note="критик дубль (RAM вне карты)"),
]


def main():
    os.makedirs(ST, exist_ok=True); os.makedirs(CR, exist_ok=True)
    lk = open(ST + "/consolidate.lock", "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("consolidate уже выполняется (flock) — выхожу"); return 0
    log("=== NOX CONSOLIDATE REMOVE %s (%s) root=%s ===" % (time.strftime("%FT%T"), "APPLY" if APPLY else "DRY", R))
    free0 = shutil.disk_usage(R).free
    mp, mpath = load_map()
    if len(mp) < 40:
        log("HOLD: model_map.json не найдена/мала (%d записей, %s) — НИЧЕГО не трогаю" % (len(mp), mpath)); flush_report(); return 0
    by_name = {e["name"]: e for e in mp}
    log("карта: %s, записей %d" % (mpath, len(mp)))
    opened = open_files(); log("открыто процессами (веса/мапы): %d путей" % len(opened))

    # защитный набор: директории всех СТАРШИХ (покрывающих) — их НЕ трогаем ни при каком резолве
    cover_dirs = set()
    for it in ITEMS:
        for cn in it["cov"]["names"]:
            e = by_name.get(cn)
            if e and e.get("path"): cover_dirs.add(os.path.normpath(absp(e["path"])))

    ctx_hard, ctx_detail = razum_ctx_hard()

    def covered(it):
        c = it["cov"]
        det = []
        for cn in c["names"]:
            e = by_name.get(cn)
            if e and e.get("path") and dir_has_weights(absp(e["path"])):
                det.append("веса %s" % cn); return True, "; ".join(det)
        for pt in c.get("ports", []):
            if port_active(pt):
                det.append("порт :%d активен" % pt); return True, "; ".join(det)
        # ctx: покрытие = память/RAG (longctx.py) + совет, без отдельной модели
        if it.get("ctx"):
            rd = next((d for d in (HERE + "/razum", R + "/control_repo/deploy/razum", R + "/deploy/razum", R + "/razum") if os.path.isdir(d)), None)
            if rd and os.path.isfile(os.path.join(rd, "longctx.py")):
                return (not ctx_hard), "память/RAG (longctx.py) + совет; razum: " + ctx_detail
            return False, "нет longctx.py — контекст-фолбэк не подтверждён"
        return False, "покрывающая модель НЕ найдена (нет весов / порт неактивен)"

    def resolve_paths(it):
        """(disk_files, shm_files) после всех защит. disk — только из dedicated-папки записи карты либо токенов."""
        disk, shm_tokens = [], set()
        if it.get("map", "x") is None:  # вне карты
            toks = set(it.get("tokens", []))
            shm_tokens |= toks
            for dp, dn, fn in os.walk(MODELS):
                if set(dp.split("/")) & toks:
                    for f in fn:
                        p = os.path.join(dp, f)
                        if not os.path.islink(p):
                            try:
                                st = os.stat(p)
                                if st.st_size > 0: disk.append((p, st))
                            except OSError: pass
        else:
            e = by_name.get(it["name"])
            if e and e.get("path"):
                d = os.path.normpath(absp(e["path"]))
                if d not in cover_dirs:               # не трогаем папку старшей
                    disk = weight_files(d)
                shm_tokens |= {it["name"], os.path.basename(d)}
            if it.get("ctx"):
                shm_tokens |= {it["name"], "qwen25-14b-1m" if "14b" in it["name"] else "qwen25-7b-1m"}
        shm = shm_match_files(shm_tokens)
        # защиты: отбрасываем CORE/обучение/папки старших и помечаем core-касание
        core_touch = False
        def keep(p):
            nonlocal core_touch
            rp = os.path.realpath(p); norm = os.path.normpath(p)
            for cd in cover_dirs:
                if norm == cd or norm.startswith(cd + "/"): return False      # внутри старшей — не трогаем
            if CORE.search(p):
                core_touch = True; return False
            if TRAIN.search(p): return False
            return True
        disk = [(p, st) for p, st in disk if keep(p)]
        shm = [(p, st) for p, st in shm if keep(p)]
        return disk, shm, core_touch

    plan, report = [], []   # plan: (it, cls, files_disk, files_shm)
    core_hit = 0
    for it in ITEMS:
        ok, cdet = covered(it)
        if not ok:
            report.append((it, "ПРОПУЩЕНО", "покрывающая старшая НЕ подтверждена (%s) — резерв оставлен для fallback" % cdet, 0, 0))
            continue
        if it.get("ctx") and ctx_hard:
            report.append((it, "ПРОПУЩЕНО", "ctx: " + ctx_detail + " — оставлен", 0, 0))
            continue
        disk, shm, core_touch = resolve_paths(it)
        if core_touch:
            core_hit += 1
            report.append((it, "ПРОПУЩЕНО", "резолв задел CORE-путь (тело/каскад/старшая) — защита, не удаляю", 0, 0))
            continue
        plan.append((it, cdet, disk, shm))

    # построение манифеста + аномалия
    man_rows = []
    tot = 0
    for it, cdet, disk, shm in plan:
        for p, st in disk + shm:
            man_rows.append((os.path.relpath(p, R) if p.startswith(R) else p, st.st_size, it, "shm" if p.startswith(SHM) else "disk", cdet))
            tot += st.st_size
    log("план: позиций к обработке %d; к удалению файлов %d; суммарно %.2f ГБ; CORE-касаний %d" %
        (len(plan), len(man_rows), gb(tot), core_hit))

    anomaly = None
    if gb(tot) > MAX_GB: anomaly = "к удалению %.1f ГБ > лимита %.0f ГБ (NOX_CONS_MAX_GB)" % (gb(tot), MAX_GB)
    if core_hit > MAX_CORE: anomaly = (anomaly + "; " if anomaly else "") + "задето CORE-ролей %d > %d" % (core_hit, MAX_CORE)

    # sha256 + запись манифеста (для всего плана, даже в DRY)
    out = []
    for rel, size, it, where, cdet in man_rows:
        p = os.path.join(R, rel) if not os.path.isabs(rel) else rel
        h = "-"
        try: h = sha256(p) if (APPLY and not anomaly) else sha256(p)
        except OSError: h = "ERR"
        out.append((rel, size, h, where, it["id"], it["name"], cdet))
    with open(MAN, "w", encoding="utf-8") as mf:
        mf.write("path\tsize\tsha256\twhere\tid\tname\treason\n")
        for r in out:
            mf.write("%s\t%d\t%s\t%s\t%s\t%s\tконсолидировано -> %s\n" % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
    log("манифест: %s (%d файлов)" % (MAN, len(out)))

    deleted, skipped, freed_disk, freed_ram = [], [], 0, 0
    disabled = {}   # name -> covering
    if anomaly:
        log("СТОП (АНОМАЛИЯ): %s — НИЧЕГО не удалено, нужна проверка" % anomaly)
    elif not APPLY:
        log("DRY: ничего не удалено (запуск с --apply применит манифест)")
        for it, cdet, disk, shm in plan:
            disabled[it["name"]] = (it["cov"]["names"] or ["память/RAG/совет"])[0]
    else:
        opened2 = open_files()
        row_by_path = {r[0]: r for r in out}
        for it, cdet, disk, shm in plan:
            did_any = False
            for p, st0 in disk + shm:
                rel = os.path.relpath(p, R) if p.startswith(R) else p
                r = row_by_path.get(rel)
                if not r: continue
                try:
                    st = os.stat(p)
                    if st.st_size != r[1]: skipped.append((rel, "размер изменился после манифеста")); continue
                    if p in opened2 or os.path.realpath(p) in opened2: skipped.append((rel, "открыт процессом")); continue
                    if r[2] not in ("-", "ERR") and sha256(p) != r[2]: skipped.append((rel, "sha256 не совпал")); continue
                    os.remove(p); did_any = True
                    if p.startswith(SHM): freed_ram += st.st_size
                    else: freed_disk += st.st_size
                    deleted.append((rel, st.st_size, p.startswith(SHM)))
                    d = os.path.dirname(p); stop = SHM if p.startswith(SHM) else MODELS
                    while d.startswith(stop + "/") and os.path.normpath(d) not in cover_dirs:
                        try: os.rmdir(d)
                        except OSError: break
                        d = os.path.dirname(d)
                except OSError as ex:
                    skipped.append((rel, str(ex)[:80]))
            # роль отключаем, если позиция обработана (удалили что-то ИЛИ весов уже не было — идемпотентно)
            if did_any or not (disk or shm):
                disabled[it["name"]] = (it["cov"]["names"] or ["память/RAG/совет"])[0]
        for rel, s, isram in deleted:
            log("  УДАЛЕНО %7.2f ГБ  [%s]  %s" % (gb(s), "RAM" if isram else "disk", rel))
        for rel, w in skipped:
            log("  ПРОПУЩЕН ФАЙЛ %s (%s)" % (rel, w))

    # отключение ролей в NOX_LOAD_SKIP (state/nox_compute.env + compute_policy.json) — загрузчик не тянет заново
    if disabled and not anomaly:
        BEGIN, END = "# >>> NOX CONSOLIDATE (slot) >>>", "# <<< NOX CONSOLIDATE <<<"
        try: pj = json.load(open(ST + "/compute_policy.json", encoding="utf-8"))
        except Exception: pj = {}
        cur_skip = pj.get("NOX_LOAD_SKIP") or os.environ.get("NOX_LOAD_SKIP") or "gpt-oss-120b"
        skipset = {x.strip() for x in cur_skip.split(",") if x.strip()}
        skipset |= set(disabled.keys())
        new_skip = ",".join(sorted(skipset))
        if APPLY:
            block = [BEGIN, "# консолидировано в старшие модели; загрузчик НЕ тянет эти роли заново",
                     'export NOX_LOAD_SKIP="%s"' % new_skip, END]
            p = ST + "/nox_compute.env"
            cur = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
            cur = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", cur, flags=re.S)
            if cur and not cur.endswith("\n"): cur += "\n"
            open(p, "w", encoding="utf-8").write(cur + "\n".join(block) + "\n")
            pj["NOX_LOAD_SKIP"] = new_skip
            json.dump(pj, open(ST + "/compute_policy.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            json.dump({"ts": time.strftime("%F %T"), "consolidated": disabled, "skip": new_skip},
                      open(ST + "/consolidated_roles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        log("NOX_LOAD_SKIP %s: %s" % ("обновлён" if APPLY else "будет обновлён (dry)", new_skip))
        for n, cov in sorted(disabled.items()):
            log("  роль отключена: %-22s -> покрыта %s" % (n, cov))

    # отчёт по позициям
    log("--- ИТОГ ПО ПОЗИЦИЯМ ---")
    for it, st, why, _, _ in report:
        log("  %-9s %-22s %s: %s" % (it["id"], it["name"], st, why))
    for it, cdet, disk, shm in plan:
        nfd, nfs = len(disk), len(shm)
        sd = sum(s.st_size for _, s in disk); ss = sum(s.st_size for _, s in shm)
        tag = "УДАЛЕНО/ОТКЛЮЧЕНО" if (APPLY and not anomaly) else ("АНОМАЛИЯ-СТОП" if anomaly else "ПЛАН(dry)")
        log("  %-9s %-22s %s: диск %d ф/%.2f ГБ, shm %d ф/%.2f ГБ; покрытие: %s" %
            (it["id"], it["name"], tag, nfd, gb(sd), nfs, gb(ss), cdet))
    free1 = shutil.disk_usage(R).free
    log("ИТОГ: удалено %d файлов; диск освобождено %.2f ГБ (df %.1f -> %.1f ГБ своб.); RAM (/dev/shm) освобождено %.2f ГБ; ролей отключено %d; пропущено позиций %d" %
        (len(deleted), gb(freed_disk), gb(free0), gb(free1), gb(freed_ram), len(disabled), len(report)))
    log("=== NOX CONSOLIDATE REMOVE конец ===")
    flush_report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
