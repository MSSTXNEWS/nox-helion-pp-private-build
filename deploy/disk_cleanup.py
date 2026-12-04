# -*- coding: utf-8 -*-
"""disk_cleanup: канон-безопасный возврат места на /workspace. По умолчанию --plan (ничего не трогает). Реальный запуск: --apply.
Tier A (удаляется сразу, пересоздаваемое): *.incomplete/*.part/*.tmp/*.lock в models и кэшах, сироты HF-blobs, pip/npm/apt-кэши, /tmp-мусор (>1 сут), ротированные логи (>7 сут).
Tier B (веса, перекачиваемые и НЕ в hot-наборе): sha256 -> state/disk_cleanup_manifest.tsv -> MOVE в $R/_to_delete/ (обратимо). Освобождение — отдельный шаг владельца.
Tier B2 (models/* вне карты) — только в отчёте; с --include-unmapped тоже в карантин.
ЗАЩИТА: body (:8104) + веса ролей ACTIVE (integration_report/health) + всё, что открыто процессами (/proc/*/fd, maps) + control_repo/.git/state/logs(текущие). Процессы не трогаются.
Флаги: --plan (по умолч.) | --apply | --include-unmapped | --quarantine-only-A0 (не нужен)."""
import os, sys, re, json, glob, time, shutil, hashlib, subprocess, argparse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.environ.get("NOX_ROOT", "/workspace/nox")
LOGF = R + "/logs/disk_cleanup.txt"; ST = R + "/state"; Q = R + "/_to_delete"; MAN = ST + "/disk_cleanup_manifest.tsv"
os.makedirs(R + "/logs", exist_ok=True); os.makedirs(ST, exist_ok=True)
def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a); print(s, flush=True)
    try: open(LOGF, "a", encoding="utf-8").write(s + "\n")
    except Exception: pass
def sz(p):
    try:
        if os.path.isfile(p) or os.path.islink(p): return os.lstat(p).st_size
        t = 0
        for dp, dn, fn in os.walk(p):
            for f in fn:
                try: t += os.lstat(os.path.join(dp, f)).st_size
                except OSError: pass
        return t
    except OSError: return 0
def gb(x): return x / 1e9
def under(p, roots): return any(p == r or p.startswith(r.rstrip("/") + "/") for r in roots)
def open_paths():
    """реальные пути, открытые/замапленные любым процессом (lsof-эквивалент через /proc)"""
    out = set()
    for pd in glob.glob("/proc/[0-9]*"):
        if int(pd.split("/")[-1]) == os.getpid(): continue
        try:
            for fd in os.listdir(pd + "/fd"):
                try: out.add(os.readlink(pd + "/fd/" + fd))
                except OSError: pass
            for l in open(pd + "/maps"):
                i = l.find("/")
                if i > 0: out.add(l[i:].strip().replace(" (deleted)", ""))
        except OSError: continue
    return out
def newest_mtime(p, cap=20000):
    """самый свежий mtime во всём дереве p (файл -> его mtime). mtime КАТАЛОГА меняется только при add/remove прямых детей, поэтому по нему нельзя судить о возрасте дерева. cap = защита от гигантских деревьев (при превышении считаем 'свежим')."""
    try: m = os.lstat(p).st_mtime
    except OSError: return time.time()
    if os.path.isdir(p) and not os.path.islink(p):
        n = 0
        for dp, dn, fn in os.walk(p):
            for f in fn + dn:
                n += 1
                if n > cap: return time.time()
                try: m = max(m, os.lstat(os.path.join(dp, f)).st_mtime)
                except OSError: pass
    return m
MIN_AGE_S = int(os.environ.get("NOX_CLEAN_MIN_AGE_S", "900"))     # Tier A: ничего моложе 15 мин (живые недокачки/локи загрузчика)
OPEN = set()
def is_open(p):
    pre = p.rstrip("/") + "/"
    return p in OPEN or any(o.startswith(pre) for o in OPEN)
def load_map():
    try: return json.load(open(HERE + "/model_map.json", encoding="utf-8"))
    except Exception: return []
def active_roles():
    rr = set()
    try:
        with urllib.request.urlopen("http://127.0.0.1:%s/health" % os.environ.get("NOX_RAZUM_PORT", "8790"), timeout=5) as r:
            rr = {k for k, v in ((json.loads(r.read()).get("brain") or {}).get("roles") or {}).items() if v == "ACTIVE"}
    except Exception: pass
    try:
        rep = json.load(open(ST + "/integration_report.json", encoding="utf-8")); rr |= set((rep.get("roles_closed") or {}).keys())
    except Exception: pass
    return rr
def role_of(e):
    try:
        sys.path.insert(0, HERE + "/razum"); import roles; return roles.classify(e)
    except Exception: return e.get("fn_role") or ""
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(8 << 20), b""): h.update(c)
    return h.hexdigest()
def run(a):
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", action="store_true"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--include-unmapped", action="store_true")
    a = ap.parse_args(a); apply = a.apply and not a.plan
    global OPEN; OPEN = open_paths()
    u0 = shutil.disk_usage(R); log("=== disk_cleanup %s root=%s | до: своб %.1f ГБ из %.0f (занято %.0f%%) ===" % ("APPLY" if apply else "PLAN", R, gb(u0.free), gb(u0.total), 100 * u0.used / u0.total))
    # --- инвентарь /workspace
    log("--- инвентарь (du --max-depth=2, топ-25) ---")
    try:
        o = subprocess.run("du -x --max-depth=2 %s 2>/dev/null | sort -rn | head -25" % os.path.dirname(R) if os.path.dirname(R) else R, shell=True, capture_output=True, text=True, timeout=300).stdout
        for l in o.splitlines(): n, p = l.split("\t", 1); log("  %8.1f ГБ  %s" % (int(n) * 1024 / 1e9, p))
    except Exception as ex: log("  du не удался:", ex)
    mp = load_map(); act = active_roles(); log("ACTIVE роли (%d): %s" % (len(act), ",".join(sorted(act))[:200]) if act else "ACTIVE роли не определены (health/report пусты) -> ВСЕ записи карты считаются защищёнными")
    prot = []; cand = []
    for e in mp:
        d = e["path"] if e["path"].startswith("/") else R + "/" + e["path"]
        if not os.path.isdir(d): continue
        hot = e["name"] == "body" or e.get("fn_role") == "body" or not act or role_of(e) in act
        (prot if hot else cand).append((e, d))
    mapped = {os.path.realpath(d) for _, d in prot + cand}
    log("hot-набор (защита): %s" % ", ".join("%s(%.1f)" % (e["name"], gb(sz(d))) for e, d in prot)[:600])
    # --- Tier A
    A = []; SEEN = set()
    def addA(p, why):
        rp = os.path.realpath(p)
        if os.path.lexists(p) and not is_open(p) and rp not in SEEN and time.time() - newest_mtime(p) > MIN_AGE_S: SEEN.add(rp); A.append((p, sz(p), why))
    for pat in (R + "/models/**/*.incomplete", R + "/models/**/*.part", R + "/models/**/*.tmp", R + "/.cache/**/*.incomplete", R + "/.cache/**/*.lock", R + "/.cache/**/*.part",
                os.path.expanduser("~/.cache/huggingface/**/*.incomplete"), os.path.expanduser("~/.cache/huggingface/**/*.lock")):
        for p in glob.glob(pat, recursive=True): addA(p, "incomplete/tmp")
    for hub in (R + "/.cache/huggingface/hub", os.path.expanduser("~/.cache/huggingface/hub")):     # сироты blobs (не на что не ссылаются в snapshots)
        for m in glob.glob(hub + "/models--*"):
            ref = {os.path.realpath(os.path.join(dp, f)) for dp, _, fn in os.walk(m + "/snapshots") for f in fn}
            for b in glob.glob(m + "/blobs/*"):
                if os.path.realpath(b) not in ref: addA(b, "HF orphan blob")
    for p in (os.path.expanduser("~/.cache/pip"), os.path.expanduser("~/.npm/_cacache"), R + "/.cache/pip", "/root/.cache/pip"): addA(p, "pip/npm cache")
    for p in glob.glob("/var/cache/apt/archives/*.deb"): addA(p, "apt cache")
    cut = time.time() - 86400
    for p in glob.glob("/tmp/*"):
        try:
            # возраст = САМЫЙ СВЕЖИЙ mtime в дереве (не mtime каталога); symlink/сокет/fifo не трогаем; владелец должен быть мы (не чужие сервисы)
            if os.path.islink(p) or not (os.path.isfile(p) or os.path.isdir(p)): continue
            if os.lstat(p).st_uid != os.getuid(): continue
            if (not os.path.basename(p).startswith(".") and newest_mtime(p) < cut
                    and not re.search(r"nxt|control_repo|nox|sock|\.lock$|ssh|tmux|playwright|pytest|\.X11|systemd|supervisor|claude|ccr|pip-|npm-|node-compile", p, re.I)): addA(p, "/tmp junk >1d (по самому свежему файлу дерева)")
        except OSError: pass
    cutl = time.time() - 7 * 86400
    for p in glob.glob(R + "/logs/*.gz") + glob.glob(R + "/logs/*.[0-9]") + glob.glob(R + "/logs/*.log.[0-9]*") + glob.glob(R + "/logs/*.old"):
        try:
            if os.lstat(p).st_mtime < cutl: addA(p, "rotated log >7d")
        except OSError: pass
    # --- Tier B
    B = [(d, sz(d), "model %s (role %s not ACTIVE)" % (e["name"], role_of(e))) for e, d in cand if not is_open(d)]
    keep_open = [d for e, d in cand if is_open(d)]
    for hub in (R + "/.cache/huggingface/hub", os.path.expanduser("~/.cache/huggingface/hub")):
        for m in glob.glob(hub + "/models--*"):
            if not is_open(m): B.append((m, sz(m), "HF hub snapshot (re-downloadable)"))
    B2 = []
    for top in glob.glob(R + "/models/*") + glob.glob(R + "/models/*/*"):
        rp = os.path.realpath(top)
        if not os.path.isdir(top) or "_to_delete" in top: continue
        if rp in mapped or any(m.startswith(rp + "/") or rp.startswith(m + "/") for m in mapped): continue
        s = sz(top)
        if s > 0.3e9 and not is_open(top) and True: B2.append((top, s, "вне карты"))
    B2 = [x for x in B2 if not any(x[0] != y[0] and x[0].startswith(y[0] + "/") for y in B2)]   # без вложенных дублей
    def tot(L): return sum(x[1] for x in L)
    log("--- ПЛАН ---")
    log("Tier A (удаление, пересоздаваемое): %.2f ГБ, %d объектов" % (gb(tot(A)), len(A)))
    for p, s, w in sorted(A, key=lambda x: -x[1])[:15]: log("   A  %7.2f ГБ  %s  [%s]" % (gb(s), p, w))
    log("Tier B (веса вне hot-набора -> sha+манифест -> %s): %.2f ГБ, %d объектов" % (Q, gb(tot(B)), len(B)))
    for p, s, w in sorted(B, key=lambda x: -x[1])[:25]: log("   B  %7.2f ГБ  %s  [%s]" % (gb(s), p, w))
    log("Tier B2 (вне карты, только отчёт; --include-unmapped -> карантин): %.2f ГБ, %d" % (gb(tot(B2)), len(B2)))
    for p, s, w in sorted(B2, key=lambda x: -x[1])[:15]: log("   B2 %7.2f ГБ  %s" % (gb(s), p))
    if keep_open: log("не трогаю (открыты процессами):", keep_open)
    log("ИТОГО освободится: сразу(A)=%.2f ГБ; после карантина B=%.2f ГБ (+B2 %.2f ГБ) -> своб было %.1f" % (gb(tot(A)), gb(tot(B)), gb(tot(B2)), gb(u0.free)))
    if not apply: log("PLAN: ничего не изменено. Реальный запуск: disk_cleanup.sh --apply"); return 0
    # --- APPLY
    # Tier A: НИЧЕГО не удаляется без строки в манифесте (канон). Строка (путь, байты, файлов, sha там где дёшево) пишется+fsync ДО удаления; не записалась -> не удаляем.
    SHA_CAP = 256 << 20          # sha считаем для файла/дерева до 256 МБ (дёшево); больше -> "-" и пометка в why (размер и число файлов всё равно в манифесте)
    def a_row(p, s_, w):
        """-> (n_files, sha|'-', note)"""
        try:
            if os.path.islink(p): return 1, hashlib.sha256(("symlink->" + os.readlink(p)).encode()).hexdigest(), "symlink (удаляется ссылка, не цель)"
            if os.path.isfile(p) and s_ > SHA_CAP and re.fullmatch(r"[0-9a-f]{64}", os.path.basename(p)): return 1, os.path.basename(p), "sha = имя HF-blob (LFS-oid, НЕ пересчитан; файл >256МБ)"
            if os.path.isfile(p): return 1, (sha(p) if s_ <= SHA_CAP else "-"), ("" if s_ <= SHA_CAP else "sha пропущен >256МБ")
            n = 0; tot = 0; h = hashlib.sha256() if s_ <= SHA_CAP else None
            for dp, dn, fn in sorted(os.walk(p)):
                dn.sort()
                for f in sorted(fn):
                    fp = os.path.join(dp, f); n += 1
                    if h is not None and not os.path.islink(fp):
                        try: h.update((os.path.relpath(fp, p) + ":" + sha(fp) + "\n").encode())
                        except OSError: pass
            return n, (h.hexdigest() if h is not None else "-"), ("" if h is not None else "sha дерева пропущен >256МБ")
        except Exception as ex: return 0, "-", "sha err: %s" % str(ex)[:60]
    new = not os.path.exists(MAN)
    with open(MAN, "a", encoding="utf-8") as m:
        if new: m.write("ts\toriginal\tquarantine\tbytes\tfile_count\ttree_sha256\twhy\n")
        for p, s_, w in A:
            if is_open(p) or not os.path.lexists(p): continue
            n_, h_, note = a_row(p, s_, w)
            try:
                m.write("%s\t%s\t%s\t%d\t%d\t%s\t%s\n" % (time.strftime("%F %T"), p, "DELETED(tierA)", s_, n_, h_, ("Tier A: " + w + ("; " + note if note else "")).replace("\t", " ").replace("\n", " ")))
                m.flush(); os.fsync(m.fileno())
            except Exception as ex: log("A манифест не записан -> НЕ удаляю", p, ex); continue
            try:
                if os.path.isdir(p) and not os.path.islink(p): shutil.rmtree(p, ignore_errors=True)
                else: os.remove(p)
                log("A удалено %.2f ГБ %s (манифест: %d файл., sha=%s)" % (gb(s_), p, n_, h_[:12]))
            except Exception as ex: log("A err", p, ex)
    lst = B + (B2 if a.include_unmapped else [])
    new = not os.path.exists(MAN)
    with open(MAN, "a", encoding="utf-8") as m:
        if new: m.write("ts\toriginal\tquarantine\tbytes\tfile_count\ttree_sha256\twhy\n")
        for p, s, w in lst:
            if is_open(p) or not os.path.exists(p): continue
            h = hashlib.sha256(); n = 0
            for dp, dn, fn in sorted(os.walk(p)):
                dn.sort()
                for f in sorted(fn):
                    fp = os.path.join(dp, f)
                    if os.path.islink(fp) or fp.endswith((".incomplete", ".part")): continue
                    try: h.update((os.path.relpath(fp, p) + ":" + sha(fp) + "\n").encode()); n += 1
                    except OSError: pass
            qd = "%s/%s.%s" % (Q, os.path.basename(p.rstrip("/")), time.strftime("%Y%m%d_%H%M%S")); os.makedirs(Q, exist_ok=True)
            try: shutil.move(p, qd)       # на той же ФС = rename, место не освобождается до шага «освободить»
            except Exception as ex: log("B err", p, ex); continue
            m.write("%s\t%s\t%s\t%d\t%d\t%s\t%s\n" % (time.strftime("%F %T"), p, qd, s, n, h.hexdigest(), w)); m.flush()
            log("B карантин %.2f ГБ %s -> %s sha=%s" % (gb(s), p, qd, h.hexdigest()[:16]))
    u1 = shutil.disk_usage(R); log("=== после: своб %.1f ГБ (было %.1f; +%.1f). Карантин B занимает место до подтверждённого шага освобождения владельцем (rm -rf %s по манифесту %s) ===" % (gb(u1.free), gb(u0.free), gb(u1.free - u0.free), Q, MAN))
    return 0
if __name__ == "__main__": sys.exit(run(sys.argv[1:]))
