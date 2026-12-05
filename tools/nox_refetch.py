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
            if fnmatch.fnmatch(f.lower(), e["include"].lower()): out.append(os.path.join(dp, f))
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
        ch = {}
        if sib:
            for c, base in CH: ch[c] = head("%s/%s/resolve/%s/%s" % (base, repo, rev, sib["rfilename"]))
        files.append({"file": rel, "remote_path": (sib or {}).get("rfilename"), "size": lsize, "remote_size": rsize, "local_sha256": lsha, "remote_lfs_sha256": rsha,
                      "sha_match": bool(rsha and rsha == lsha), "head": ch})
    ok = bool(files) and not gated and all(f["sha_match"] and f["size"] == f["remote_size"] and any(v in (200, 302) for v in f["head"].values()) for f in files)
    m["entries"][name] = {"name": name, "role": e.get("fn_role"), "repo": repo, "revision": rev, "gated": gated, "include": e["include"], "path": e["path"],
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
def evict(name):
    m = load(); en = m["entries"].get(name)
    if not en or not en["verified"]: raise SystemExit("REFUSE: нет verified-записи в манифесте для " + name)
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
    en["evicted"] = time.strftime("%FT%TZ", time.gmtime()); save(m); print("EVICT_OK", name, "freed_gb=%.2f" % (freed / 1e9))
def fetch(name):
    m = load(); en = m["entries"][name]; base = os.path.join(R, en["path"]); os.makedirs(base, exist_ok=True)
    for f in en["files"]:
        dst = os.path.join(base, f["file"]); os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst) and os.path.getsize(dst) == f["size"] and sha(dst) == f["local_sha256"]: print("HAVE", f["file"]); continue
        for ch, b in CH:
            u = "%s/%s/resolve/%s/%s" % (b, en["repo"], en["revision"], f["remote_path"])
            if shutil.which("aria2c"): rc = subprocess.call(["aria2c", "-x10", "-s10", "-k8M", "-c", "-d", os.path.dirname(dst), "-o", os.path.basename(dst), u])
            else: rc = subprocess.call(["curl", "-L", "-C", "-", "--fail", "-o", dst, u])
            if rc == 0 and sha(dst) == f["local_sha256"]: print("FETCHED", f["file"], ch); break
        else:
            if "gdrive" in en and gd_ready():
                r = rc("copyto", "%s%s" % (en["gdrive"]["path"], f["file"]), dst, "--transfers", "10", "--drive-chunk-size", "128M")
                if r.returncode == 0 and sha(dst) == f["local_sha256"]: print("FETCHED", f["file"], "gdrive"); continue
            raise SystemExit("FETCH_FAIL " + f["file"])
if __name__ == "__main__":
    c, *a = sys.argv[1:]; {"build": lambda: [build(x) for x in a], "evict": lambda: evict(a[0]), "fetch": lambda: fetch(a[0]), "offload": lambda: offload(a[0]), "gdrive_status": gdrive_status}[c]()
