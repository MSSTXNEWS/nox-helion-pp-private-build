#!/usr/bin/env python3
"""nox_refetch: refetch-манифест для cold-весов (запись ПЕРЕД удалением) и точечный вынос.
  build  <name>...  : собрать/обновить state/refetch_manifest.json (HF API: ревизия, LFS sha256, размер; HEAD источников; локальный sha256). Ничего не удаляет.
  evict  <name>     : удалить ровно файл(ы) модели, только если manifest.verified и local_sha==remote_sha, файл не открыт, модель не держит активную роль-процесс. Один за раз.
  fetch  <name>     : докачать из манифеста (10 потоков по умолч., каналы HF -> hf-mirror -> gdrive), проверить sha256.
  offload <name>    : скопировать веса модели на gdrive:NOX_WEIGHTS/<name>/ (rclone, md5-сверка Drive) и записать в манифест; НЕ удаляет локальное.
  gdrive_status     : есть ли rclone, конфиг, токен (значение не печатается), доступность remote.
Приоритет источников при fetch: HF, hf-mirror, затем gdrive (если токен введён владельцем).
Без токенов/ключей. Обучение не затрагивает."""
import json, os, sys, hashlib, fnmatch, time, urllib.request, urllib.error, subprocess, shutil
R = os.environ.get("NOX_ROOT", "/workspace/nox"); MAN = R + "/state/refetch_manifest.json"
MAP = R + "/control_repo/deploy/model_map.json"
CH = [("hf", "https://huggingface.co"), ("hf-mirror", "https://hf-mirror.com")]
def jget(u, t=25):
    r = urllib.request.Request(u, headers={"User-Agent": "nox-refetch/1"})
    with urllib.request.urlopen(r, timeout=t) as f: return json.load(f)
def head(u, t=25):
    r = urllib.request.Request(u, method="HEAD", headers={"User-Agent": "nox-refetch/1"})
    try:
        with urllib.request.urlopen(r, timeout=t) as f: return f.status
    except urllib.error.HTTPError as e: return e.code
    except Exception as e: return "ERR:" + type(e).__name__
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""): h.update(b)
    return h.hexdigest()
RC = R + "/bin/rclone" if os.path.exists(R + "/bin/rclone") else (shutil.which("rclone") or "rclone")
RCONF = os.environ.get("NOX_RCLONE_CONF", R + "/state/rclone/rclone.conf"); GD = os.environ.get("NOX_GDRIVE_ROOT", "gdrive:NOX_WEIGHTS")
def rc(*a, t=3600):
    return subprocess.run([RC, "--config", RCONF] + list(a), capture_output=True, text=True, timeout=t)
def gd_ready():
    try:
        c = open(RCONF).read()
        return "[gdrive]" in c and any(l.strip().startswith("token") and l.split("=", 1)[1].strip() for l in c.splitlines() if "=" in l)
    except Exception: return False
def gdrive_status():
    have = os.path.exists(RC) or bool(shutil.which("rclone"))
    print("rclone_bin=%s conf=%s token_set=%s" % (have, os.path.exists(RCONF), gd_ready()))
    if have and gd_ready():
        r = rc("lsd", GD, t=60); print("remote_ok=%s %s" % (r.returncode == 0, r.stderr[-120:]))
def offload(name):
    if not gd_ready(): raise SystemExit("BLOCKED: токен gdrive не введён владельцем (state/rclone/rclone.conf)")
    m = load(); en = m["entries"].get(name)
    if not en or not en["verified"]: raise SystemExit("REFUSE: нет verified-записи в манифесте для " + name)
    base = os.path.join(R, en["path"]); dst = "%s/%s/" % (GD, name)
    r = rc("copy", base, dst, "--include", en["include"], "--transfers", "4", "--drive-chunk-size", "128M", "--checksum"); 
    if r.returncode: raise SystemExit("OFFLOAD_FAIL " + r.stderr[-200:])
    r = rc("check", base, dst, "--include", en["include"], "--one-way", t=3600)
    if r.returncode: raise SystemExit("OFFLOAD_CHECK_FAIL " + r.stderr[-200:])
    en["gdrive"] = {"path": dst, "verified_md5": time.strftime("%FT%TZ", time.gmtime())}; save(m); print("OFFLOAD_OK", name, dst)
def load(): 
    try: return json.load(open(MAN))
    except Exception: return {"schema": "nox.refetch_manifest.v1", "entries": {}}
def save(m):
    os.makedirs(os.path.dirname(MAN), exist_ok=True); t = MAN + ".tmp"; json.dump(m, open(t, "w"), ensure_ascii=False, indent=1); os.replace(t, MAN)
def entry(name):
    for e in json.load(open(MAP)):
        if e["name"] == name: return e
    raise SystemExit("нет в карте: " + name)
def local_files(e):
    d = os.path.join(R, e["path"]); out = []
    for dp, _, fs in os.walk(d):
        for f in fs:
            if any(fnmatch.fnmatch(f.lower(), i.strip().lower()) for i in e["include"].split(",") if i.strip()): out.append(os.path.join(dp, f))
    return out
def build(name):
    e = entry(name); m = load(); repo = e["repo"]
    info = {}
    for ch, base in CH:
        try: info[ch] = jget("%s/api/models/%s?blobs=true" % (base, repo)); 
        except Exception as ex: info[ch] = {"err": str(ex)[:80]}
    api = info["hf"] if "siblings" in info.get("hf", {}) else info["hf-mirror"]
    rev = api.get("sha"); gated = api.get("gated", False)
    files = []
    for lf in local_files(e):
        rel = os.path.relpath(lf, os.path.join(R, e["path"]))
        sib = next((s for s in api.get("siblings", []) if s["rfilename"] == rel or s["rfilename"].endswith("/" + rel) or os.path.basename(s["rfilename"]) == os.path.basename(rel)), None)
        rsha = (sib or {}).get("lfs", {}).get("sha256"); rsize = (sib or {}).get("size")
        lsha = sha(lf); lsize = os.path.getsize(lf)
        if sib and not rsha and lsize < (8 << 20):   # малый не-LFS файл: sha256 источника берём скачиванием (<8 МБ)
            for _c, _b in CH:
                try:
                    with urllib.request.urlopen(urllib.request.Request("%s/%s/resolve/%s/%s" % (_b, repo, rev, sib["rfilename"]), headers={"User-Agent": "nox-refetch/1"}), timeout=40) as _r: rsha = hashlib.sha256(_r.read()).hexdigest()
                    break
                except Exception: pass
        ch = {}
        if sib:
            for c, base in CH: ch[c] = head("%s/%s/resolve/%s/%s" % (base, repo, rev, sib["rfilename"]))
        files.append({"file": rel, "remote_path": (sib or {}).get("rfilename"), "size": lsize, "remote_size": rsize, "local_sha256": lsha, "remote_lfs_sha256": rsha,
                      "sha_match": bool(rsha and rsha == lsha), "head": ch})
    ok = bool(files) and not gated and all(f["sha_match"] and f["size"] == f["remote_size"] and any(v in (200, 302) for v in f["head"].values()) for f in files)
    _old = m["entries"].get(name, {})
    m["entries"][name] = {"pc_files": _old.get("pc_files", {}), "name": name, "role": e.get("fn_role"), "repo": repo, "revision": rev, "gated": gated, "include": e["include"], "path": e["path"],
        "channels": ["hf:https://huggingface.co", "mirror:https://hf-mirror.com", "modelscope:UNVERIFIED"], "files": files, "total_gb": round(sum(f["size"] for f in files) / 1e9, 2),
        "verified": ok, "checked": time.strftime("%FT%TZ", time.gmtime()), "on_demand_refetch": True}
    save(m); print("MANIFEST", name, "verified=%s files=%d gb=%.2f gated=%s rev=%s" % (ok, len(files), m["entries"][name]["total_gb"], gated, rev))
    for f in files: print("  ", f["file"], f["size"], "sha_match=%s" % f["sha_match"], f["head"])
def busy(paths):
    """файл занят, если на него ссылается fd или mmap любого процесса (/proc), либо lsof видит его. Не удаётся прочитать /proc -> считаем занятым."""
    want = {os.path.realpath(p) for p in paths}
    try: pids = [x for x in os.listdir("/proc") if x.isdigit()]
    except Exception: return True
    for pid in pids:
        try:
            for fd in os.listdir("/proc/%s/fd" % pid):
                try:
                    if os.path.realpath(os.readlink("/proc/%s/fd/%s" % (pid, fd))) in want: return True
                except OSError: pass
            with open("/proc/%s/maps" % pid) as f:
                if any(w in f.read() for w in want): return True
        except PermissionError: return True
        except (FileNotFoundError, ProcessLookupError): pass
    return False
def evict(name, allow_pc=False):
    m = load(); en = m["entries"].get(name)
    pcok = bool(allow_pc and en and en.get("files") and all((en.get("pc_files", {}).get(f["file"]) or {}).get("sha_verified") and en["pc_files"][f["file"]].get("size") == f["size"] for f in en["files"]))
    if not en or not (en["verified"] or pcok): raise SystemExit("REFUSE: нет verified-источника/sha-подтверждённой копии на ПК для " + name)
    e = entry(name); fs = local_files(e); want = {f["file"]: f for f in en["files"]}
    base = os.path.join(R, e["path"])
    for p in fs:
        rel = os.path.relpath(p, base)
        if rel not in want or os.path.getsize(p) != want[rel]["size"]: raise SystemExit("REFUSE: файл не совпал с манифестом " + rel)
    if busy(fs): raise SystemExit("REFUSE: файл открыт процессом")
    freed = 0
    for p in fs:
        rel = os.path.relpath(p, base)
        if sha(p) != want[rel]["local_sha256"]: raise SystemExit("REFUSE: sha изменился " + rel)
        freed += os.path.getsize(p); os.remove(p); print("REMOVED", p)
    os.makedirs(R + "/state/vacated", exist_ok=True)   # существующий механизм: dl_daemon/download_all/load_all_models пропускают такие записи
    json.dump({"name": name, "reason": "refetch_manifest", "on_demand_refetch": True, "ts": time.strftime("%FT%TZ", time.gmtime())}, open(R + "/state/vacated/%s.manifest.json" % name, "w"))
    en["evicted"] = time.strftime("%FT%TZ", time.gmtime()); save(m); print("EVICT_OK", name, "freed_gb=%.2f" % (freed / 1e9))
def pget(url, dst, size, n=10, chunk=64 << 20):
    """10 потоков Range-запросов (aria2c на сервере нет), запись pwrite в предвыделенный файл, 3 повтора на кусок."""
    from concurrent.futures import ThreadPoolExecutor
    fd = os.open(dst, os.O_RDWR | os.O_CREAT); os.ftruncate(fd, size)
    def part(o):
        e = min(o + chunk, size) - 1
        for k in range(3):
            try:
                r = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (o, e), "User-Agent": "nox-refetch/1"})
                with urllib.request.urlopen(r, timeout=90) as f:
                    pos = o
                    while True:
                        b = f.read(1 << 20)
                        if not b: break
                        os.pwrite(fd, b, pos); pos += len(b)
                    if pos == e + 1: return True
            except Exception: time.sleep(2 * (k + 1))
        return False
    try:
        with ThreadPoolExecutor(n) as ex: ok = all(ex.map(part, range(0, size, chunk)))
    finally: os.close(fd)
    return ok
def fetch(name):
    import fcntl
    m = load(); en = m["entries"][name]; base = os.path.join(R, en["path"]); os.makedirs(base, exist_ok=True)
    lk = open(R + "/state/.refetch_%s.lock" % name, "w"); fcntl.flock(lk, fcntl.LOCK_EX)   # параллельные запросы ждут одну докачку
    for f in en["files"]:
        dst = os.path.join(base, f["file"]); os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst) and os.path.getsize(dst) == f["size"] and sha(dst) == f["local_sha256"]: print("HAVE", f["file"]); continue
        done = False
        for ch, b in CH:
            u = "%s/%s/resolve/%s/%s" % (b, en["repo"], en["revision"], f["remote_path"])
            if shutil.which("aria2c"): rcode = subprocess.call(["aria2c", "-x10", "-s10", "-k8M", "-c", "-d", os.path.dirname(dst), "-o", os.path.basename(dst), u]); ok = rcode == 0
            else: ok = pget(u, dst + ".part", f["size"]); 
            if ok and not shutil.which("aria2c") and os.path.exists(dst + ".part"): os.replace(dst + ".part", dst)
            if ok and sha(dst) == f["local_sha256"]: print("FETCHED", f["file"], ch); done = True; break
            if os.path.exists(dst): os.remove(dst)
        if not done and "gdrive" in en and gd_ready():
            r = rc("copyto", "%s%s" % (en["gdrive"]["path"], f["file"]), dst, "--transfers", "10", "--drive-chunk-size", "128M")
            done = r.returncode == 0 and sha(dst) == f["local_sha256"]
            if done: print("FETCHED", f["file"], "gdrive")
        if not done: raise SystemExit("FETCH_FAIL " + f["file"])
    try: os.remove(R + "/state/vacated/%s.manifest.json" % name)
    except OSError: pass
    en.pop("evicted", None); save(m); print("FETCH_OK", name)
def ensure(path):
    """по пути весов (из cmd llama-server): если файла нет и он в манифесте — докачать, затем вернуть управление."""
    path = os.path.realpath(path)
    if os.path.exists(path): return
    for n, en in load()["entries"].items():
        base = os.path.join(R, en["path"])
        if any(os.path.realpath(os.path.join(base, f["file"])) == path for f in en["files"]): print("ensure: докачка", n, flush=True); fetch(n); return
    print("ensure: нет в манифесте:", path)
def ondemand_env(m):
    names = sorted(n for n, e in m["entries"].items() if e.get("evicted"))
    f = R + "/state/nox_compute.env"
    try: t = open(f).read()
    except Exception: return
    import re
    t = re.sub(r"\n# >>> NOX ONDEMAND >>>.*?# <<< NOX ONDEMAND <<<\n", "\n", t, flags=re.S)
    t += '\n# >>> NOX ONDEMAND >>>\n# вынесены с диска по refetch-манифесту; загрузчик не тянет их заново, докачка on-demand (tools/nox_refetch.py fetch)\nexport NOX_LOAD_SKIP="${NOX_LOAD_SKIP:-},%s"\n# <<< NOX ONDEMAND <<<\n' % ",".join(names)
    open(f, "w").write(t)
def sweep(a):
    """все модели карты с файлами на диске: build -> verified? -> evict (по одной, крупные первыми). Занятые/без источника ОСТАВЛЯЕМ и перечисляем."""
    dry = "--dry" in a; res = []; ents = []
    for e in json.load(open(MAP)):
        fs = local_files(e)
        if fs: ents.append((sum(os.path.getsize(x) for x in fs), e, fs))
    ents.sort(key=lambda x: -x[0]); freed = 0
    for sz, e, fs in ents:
        n = e["name"]
        if busy(fs): res.append((n, "LEFT", "busy(используется)", sz)); continue
        try: build(n)
        except SystemExit as ex: res.append((n, "LEFT", "build:" + str(ex)[:60], sz)); continue
        except Exception as ex: res.append((n, "LEFT", "нет_источника:" + type(ex).__name__, sz)); continue
        en = load()["entries"][n]
        if not en["verified"]: res.append((n, "LEFT", "нет verified-источника (gated/sha/HEAD)", sz)); continue
        if dry: res.append((n, "WOULD_EVICT", "ok", sz)); continue
        try: evict(n); freed += sz; res.append((n, "EVICTED", "ok", sz)); ondemand_env(load())
        except SystemExit as ex: res.append((n, "LEFT", str(ex)[:70], sz))
    print("=== SWEEP ИТОГ freed_gb=%.2f ===" % (freed / 1e9))
    for r in res: print("%s|%s|%s|%.2f" % (r[0], r[1], r[2], r[3] / 1e9))
    json.dump(res, open(R + "/state/refetch_sweep.json", "w"), ensure_ascii=False, indent=1)
if __name__ == "__main__":
    c, *a = sys.argv[1:]; {"build": lambda: [build(x) for x in a], "evict": lambda: evict(a[0]), "fetch": lambda: fetch(a[0]), "offload": lambda: offload(a[0]), "gdrive_status": gdrive_status, "sweep": lambda: sweep(a), "ensure": lambda: ensure(a[0])}[c]()
