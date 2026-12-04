# -*- coding: utf-8 -*-
"""nox_cleanup_detail: безопасная чистка ВЕСОВ БЕЗ РОЛИ (слот 45). Только stdlib, запуск `python3 -I`.
Шаг 1  МАНИФЕСТ state/cleanup_detail_manifest.tsv (путь, размер, sha256, класс, причина, дубль-чего, mtime) для ВСЕХ весов в $R/models:
        DEL      = вес не относится ни к одной записи model_map.json, не упомянут в конфигах (serve/*.yaml, supervisor, state/*.json), не открыт процессом,
                   не свежий (<NOX_CLEAN_MIN_AGE_H, 2 ч), не в папке с недокачкой, не обучение/чекпойнт, не CORE-имя каскада.
        QUESTION = под вопросом: НЕ удаляется (CORE-имя, в замапленной папке вне include, gpt-oss-120b, обучение, свежий, открыт).
        KEEP     = нужен роли (в model_map/конфигах) — в манифест не пишется, только считается.
Шаг 2  удаление ТОЛЬКО строк DEL из манифеста, с повторной сверкой (размер+mtime+sha256+не открыт). Лимит NOX_CLEAN_MAX_GB (25): больше -> ничего не удаляю (аномалия).
Не трогает: тело :8104, активный каскад, обучение, $R/_to_delete, всё замапленное. Процессы/службы не останавливает.
Отчёт control_reports/cleanup_detail.txt. CLI: nox_cleanup_detail.py [--dry] [--apply]  (по умолчанию --dry)."""
import os, sys, re, json, glob, time, hashlib, fcntl, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.environ.get("NOX_ROOT", "/workspace/nox"); ST = R + "/state"; CR = R + "/control_reports"
MAN = ST + "/cleanup_detail_manifest.tsv"; REP = CR + "/cleanup_detail.txt"; MODELS = R + "/models"
APPLY = "--apply" in sys.argv; GB = 1e9
MIN_AGE = float(os.environ.get("NOX_CLEAN_MIN_AGE_H", "2")) * 3600; MAX_GB = float(os.environ.get("NOX_CLEAN_MAX_GB", "25"))
WEIGHT_EXT = (".gguf", ".safetensors", ".bin", ".onnx", ".pt", ".pth", ".ckpt")
PARTIAL_EXT = (".incomplete", ".part", ".tmp", ".partial", ".aria2", ".crdownload")
CORE = re.compile(r"(^|/)(body|opus-?35b|huihui|glm-?4|coder-?30b|qwen3|qwq|gpt-oss|gemma-?3|mistral-small|stewards|nemotron|t-?lite|silero)", re.I)
TRAIN = re.compile(r"train|lora|adapter|checkpoint|ckpt|finetune|fine-tune|dataset|optimizer|nox_v\d", re.I)
lines = []

def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a); print(s, flush=True); lines.append(s)
def flush_report():
    os.makedirs(CR, exist_ok=True)
    try: open(REP, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    except OSError: pass
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""): h.update(b)
    return h.hexdigest()
def absp(p): return p if os.path.isabs(p) else os.path.join(R, p)
def gb(x): return x / GB

def load_map():
    for p in (os.environ.get("NOX_MODEL_MAP"), HERE + "/model_map.json", R + "/control_repo/deploy/model_map.json"):
        if p and os.path.isfile(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
                if isinstance(d, dict): d = d.get("models") or d.get("map") or []
                return [e for e in d if isinstance(e, dict) and e.get("name") and e.get("path")], p
            except Exception: continue
    return [], None

def config_text():
    """текст конфигов, где могут быть пути к весам: serve/*.yaml (llama-swap), supervisor, state/*.json, deploy/*.json. Источник -> имя."""
    pats = [R + "/serve/*.yaml", R + "/serve/*.yml", R + "/**/serve/*.yaml", R + "/control_repo/deploy/serve/*.yaml", R + "/*.yaml", R + "/config/*.yaml",
            "/etc/supervisor/conf.d/*.conf", "/etc/supervisor/*.conf", ST + "/*.json", ST + "/*.env", ST + "/*.yaml", R + "/control_repo/deploy/*.json"]
    seen, txt = [], []
    for pat in pats:
        for f in glob.glob(pat, recursive=True):
            if f in seen or "cleanup_detail_manifest" in f or not os.path.isfile(f): continue
            try:
                if os.path.getsize(f) > 8 << 20: continue
                txt.append(open(f, encoding="utf-8", errors="replace").read()); seen.append(f)
            except OSError: pass
    return "\n".join(txt), seen

def open_files():
    out = set()
    for pd in glob.glob("/proc/[0-9]*"):
        if pd.endswith("/" + str(os.getpid())): continue
        try:
            for fd in os.listdir(pd + "/fd"):
                try: out.add(os.path.realpath(os.readlink(pd + "/fd/" + fd)))
                except OSError: pass
            for l in open(pd + "/maps", errors="replace"):
                i = l.find("/")
                if i > 0 and ("/models/" in l or "/dev/shm" in l): out.add(os.path.realpath(l[i:].split(" (deleted)")[0].strip()))
        except OSError: continue
    return out

def inc_match(name, pat):
    if not pat: return True
    rx = "^" + re.escape(pat).replace(r"\*", ".*") + "$"
    return bool(re.match(rx, name, re.I))

def main():
    os.makedirs(ST, exist_ok=True); os.makedirs(CR, exist_ok=True)
    lk = open(ST + "/cleanup_detail.lock", "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("cleanup уже выполняется (flock) — выхожу"); return 0
    log("=== NOX CLEANUP DETAIL %s (%s) root=%s ===" % (time.strftime("%FT%T"), "APPLY" if APPLY else "DRY", R))
    free0 = shutil.disk_usage(R).free
    mp, mpath = load_map()
    if len(mp) < 50 or not os.path.isdir(MODELS):
        log("HOLD: карта моделей не найдена/мала (%d записей, %s) или нет %s — НИЧЕГО не удаляю" % (len(mp), mpath, MODELS)); flush_report(); return 0
    log("карта: %s, записей %d" % (mpath, len(mp)))
    mapdirs = {}                                   # abs path -> entry
    for e in mp: mapdirs[os.path.normpath(absp(e["path"]))] = e
    ctext, csrc = config_text(); log("конфиги просканированы: %d файлов" % len(csrc))
    opened = open_files(); log("открыто процессами (веса/мапы): %d путей" % len(opened))
    now = time.time()
    rows, kept, kept_b = [], 0, 0
    # папки с недокачкой
    partial_dirs = set()
    for dp, dn, fn in os.walk(MODELS):
        if any(f.lower().endswith(PARTIAL_EXT) for f in fn): partial_dirs.add(dp)
    for dp, dn, fn in os.walk(MODELS):
        for f in fn:
            if not f.lower().endswith(WEIGHT_EXT): continue
            p = os.path.join(dp, f)
            if os.path.islink(p): continue
            try: st = os.stat(p)
            except OSError: continue
            if st.st_size <= 0: continue
            rp = os.path.realpath(p); rel = os.path.relpath(p, R)
            # 1) принадлежит записи карты?
            owner = None; q = os.path.normpath(p)
            while q.startswith(MODELS) and q != MODELS:
                if q in mapdirs: owner = mapdirs[q]; break
                q = os.path.dirname(q)
            if owner is not None:
                if owner.get("name") == "gpt-oss-120b": rows.append((p, st, "QUESTION", "gpt-oss-120b: в карте, владелец не использует — удалять только по его слову", None))
                elif owner.get("include") and f.lower().endswith(".gguf") and "mmproj" not in f.lower() and not inc_match(f, owner["include"]):
                    rows.append((p, st, "QUESTION", "в замапленной папке '%s', но вне include '%s' (старый квант/дубль?) — не удаляю" % (owner["name"], owner["include"]), None))
                else: kept += 1; kept_b += st.st_size
                continue
            # 2) упомянут в конфигах (сам файл или папка глубиной >= 2 ниже models/)?
            ref = None
            if p in ctext or rel in ctext: ref = "файл упомянут в конфиге"
            else:
                a = os.path.dirname(p)
                while a.startswith(MODELS + "/") and a.count("/") - MODELS.count("/") >= 2:
                    if a in ctext or os.path.relpath(a, R) in ctext: ref = "папка %s упомянута в конфиге" % os.path.relpath(a, R); break
                    a = os.path.dirname(a)
            if ref: kept += 1; kept_b += st.st_size; continue
            # 3) защиты -> QUESTION
            why = None
            if p in opened or rp in opened: why = "открыт процессом"
            elif now - st.st_mtime < MIN_AGE: why = "свежий (<%.0f ч)" % (MIN_AGE / 3600)
            elif dp in partial_dirs: why = "рядом недокачка (.incomplete/.part)"
            elif TRAIN.search(rel): why = "похоже на обучение/чекпойнт"
            elif CORE.search(rel): why = "CORE-имя каскада/тела в пути"
            rows.append((p, st, "QUESTION" if why else "DEL", why or "нет в model_map, нет в конфигах, не открыт, не свежий", None))
    # sha256 + дубли
    mapped_sizes = {}
    need_dup = {r[1].st_size for r in rows}
    for e in mp:
        d = absp(e["path"])
        if not os.path.isdir(d): continue
        for dp, dn, fn in os.walk(d):
            for f in fn:
                if f.lower().endswith(WEIGHT_EXT):
                    try:
                        s = os.stat(os.path.join(dp, f)).st_size
                        if s in need_dup: mapped_sizes.setdefault(s, []).append(os.path.join(dp, f))
                    except OSError: pass
    hashed = {}
    out, tot = [], {"DEL": 0, "QUESTION": 0}
    for p, st, cls, why, _ in rows:
        h = sha256(p) if cls == "DEL" else "-"; dup = ""
        for m in (mapped_sizes.get(st.st_size, []) if cls == "DEL" else []):
            hm = hashed.get(m) or hashed.setdefault(m, sha256(m))
            if hm == h: dup = os.path.relpath(m, R); break
        if dup: why += "; ДУБЛЬ замапленного " + dup
        out.append((os.path.relpath(p, R), st.st_size, h, cls, why, dup, int(st.st_mtime)))
        tot[cls] += st.st_size
    with open(MAN, "w", encoding="utf-8") as mf:
        mf.write("path\tsize\tsha256\tclass\treason\tdup_of\tmtime\n")
        for r in out: mf.write("\t".join(str(x) for x in r) + "\n")
    nd = len([r for r in out if r[3] == "DEL"]); nq = len(out) - nd
    log("манифест: %s | DEL %d файлов %.2f ГБ | QUESTION %d файлов %.2f ГБ | нужны ролям (не в манифесте) %d файлов %.1f ГБ" % (MAN, nd, gb(tot["DEL"]), nq, gb(tot["QUESTION"]), kept, gb(kept_b)))
    for r in out:
        if r[3] == "QUESTION": log("  ПОД ВОПРОСОМ  %7.2f ГБ  %s  [%s]" % (gb(r[1]), r[0], r[4]))
    deleted, skipped, freed = [], [], 0
    if not APPLY: log("DRY: ничего не удалено (запуск с --apply удалит строки DEL)")
    elif gb(tot["DEL"]) > MAX_GB: log("СТОП: к удалению %.1f ГБ > лимита %.0f ГБ (NOX_CLEAN_MAX_GB) — аномально много, НИЧЕГО не удалено; проверь манифест" % (gb(tot["DEL"]), MAX_GB))
    else:
        opened2 = open_files()
        for rel, size, h, cls, why, dup, mt in out:
            if cls != "DEL": continue
            p = os.path.join(R, rel)
            try:
                st = os.stat(p)
                if st.st_size != size or int(st.st_mtime) != mt: skipped.append((rel, "изменился после манифеста")); continue
                if p in opened2 or os.path.realpath(p) in opened2: skipped.append((rel, "открыт процессом")); continue
                if sha256(p) != h: skipped.append((rel, "sha256 не совпал")); continue
                os.remove(p); deleted.append((rel, size)); freed += size
                d = os.path.dirname(p)
                while d.startswith(MODELS + "/") and os.path.normpath(d) not in mapdirs:
                    try: os.rmdir(d)
                    except OSError: break
                    d = os.path.dirname(d)
            except OSError as ex: skipped.append((rel, str(ex)[:80]))
        for rel, s in deleted: log("  УДАЛЕНО %7.2f ГБ  %s" % (gb(s), rel))
        for rel, w in skipped: log("  ПРОПУЩЕНО %s (%s)" % (rel, w))
        log("ИТОГ: удалено %d файлов, %.2f ГБ; пропущено %d; диск свободно %.1f -> %.1f ГБ" % (len(deleted), gb(freed), len(skipped), gb(free0), gb(shutil.disk_usage(R).free)))
    log("=== CLEANUP DETAIL конец ===")
    flush_report(); return 0
if __name__ == "__main__": sys.exit(main())
