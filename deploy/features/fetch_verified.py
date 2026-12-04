#!/usr/bin/env python3
"""NOX: безопасная загрузка недоверенных файлов. stdlib only. Запуск: python3 -I fetch_verified.py ...
Каждая загрузка -> СВОЯ пустая папка, sha256 сверяется (HF: lfs.oid из API; npm: dist.integrity/shasum), результат -> manifest.
Никогда не исполняет скачанное. Любая ошибка -> код 3 + строка SKIP (вызывающий скрипт продолжает).
  hf   <repo_id> <dest_dir> <manifest.json> [--only a,b] [--rev main]
  npm  <package> <dest_dir> <manifest.json>        (npm pack-эквивалент через registry tarball)
  url  <url> <dest_dir> <manifest.json> <sha256>   (sha обязателен)
  piper <ru_RU|en_US|..> <dest_dir> <manifest.json> <alias>   (голос rhasspy/piper-voices@v1.0.0, находит medium сам; сохраняет <alias>.onnx[.json])"""
import sys, os, json, hashlib, time, urllib.request, urllib.parse, tarfile, base64

UA = {"User-Agent": "nox-fetch-verified/1.0"}
def get(url, timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)
def jget(url): 
    with get(url, 30) as r: return json.load(r)
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def download(url, out, retries=2):
    last = None
    for i in range(retries + 1):
        try:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with get(url, 120) as r, open(out + ".part", "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b)
            os.replace(out + ".part", out); return
        except Exception as e:
            last = e; time.sleep(2 * (i + 1))
    raise last
def need_empty(d):
    if os.path.isdir(d) and os.listdir(d):
        print(f"SKIP dest not empty (already fetched?): {d}"); sys.exit(0)
    os.makedirs(d, exist_ok=True)
def write_manifest(path, entry):
    try: m = json.load(open(path))
    except Exception: m = {"items": []}
    m["items"] = [x for x in m["items"] if x.get("id") != entry["id"]] + [entry]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    json.dump(m, open(path, "w"), indent=1, ensure_ascii=False)
def safe_rel(p):
    return not (p.startswith("/") or ".." in p.split("/"))

def cmd_hf(repo, dest, man, only=None, rev="main"):
    need_empty(dest)
    tree = jget(f"https://huggingface.co/api/models/{repo}/tree/{rev}?recursive=1")
    files = [t for t in tree if t.get("type") == "file" and safe_rel(t["path"])]
    if only: files = [t for t in files if any(t["path"] == o or t["path"].endswith(o) for o in only)]
    if not files: raise RuntimeError("no files matched")
    got = []
    for t in files:
        out = os.path.join(dest, t["path"])
        download(f"https://huggingface.co/{repo}/resolve/{rev}/{urllib.parse.quote(t['path'])}", out)
        exp = (t.get("lfs") or {}).get("oid"); real = sha256_file(out)
        if exp and exp != real: os.remove(out); raise RuntimeError(f"sha mismatch {t['path']}")
        got.append({"path": t["path"], "sha256": real, "verified_against_hf_lfs": bool(exp), "bytes": os.path.getsize(out)})
    write_manifest(man, {"id": f"hf:{repo}", "dir": dest, "files": got, "ts": int(time.time()), "trust": "untrusted-data-only"})
    print(f"OK hf {repo} files={len(got)}")

def cmd_npm(pkg, dest, man):
    need_empty(dest)
    meta = jget(f"https://registry.npmjs.org/{urllib.parse.quote(pkg, safe='@')}/latest")
    d = meta["dist"]; tgz = os.path.join(dest, "pkg.tgz"); download(d["tarball"], tgz)
    integ = d.get("integrity", ""); ok = False
    if integ.startswith("sha512-"):
        h = hashlib.sha512(open(tgz, "rb").read()).digest(); ok = base64.b64encode(h).decode() == integ[7:]
    elif d.get("shasum"):
        ok = hashlib.sha1(open(tgz, "rb").read()).hexdigest() == d["shasum"]
    if not ok: os.remove(tgz); raise RuntimeError("npm integrity mismatch")
    ex = os.path.join(dest, "x"); os.makedirs(ex)
    with tarfile.open(tgz) as t:
        for m in t.getmembers():  # без path traversal / ссылок
            if m.issym() or m.islnk() or not safe_rel(m.name): continue
            t.extract(m, ex, filter='data') if sys.version_info >= (3, 12) else t.extract(m, ex)
    write_manifest(man, {"id": f"npm:{pkg}", "version": meta["version"], "license": meta.get("license"), "dir": dest,
                         "sha256_tgz": sha256_file(tgz), "verified_against_registry": True, "ts": int(time.time())})
    print(f"OK npm {pkg}@{meta['version']}")

def cmd_piper(loc, dest, man, alias):
    need_empty(dest); lang = loc.split("_")[0]; rev = "v1.0.0"; base = f"{lang}/{loc}"
    names = sorted(t["path"].split("/")[-1] for t in jget(f"https://huggingface.co/api/models/rhasspy/piper-voices/tree/{rev}/{base}") if t.get("type") == "directory")
    got = []
    for nm in names:
        files = [t for t in jget(f"https://huggingface.co/api/models/rhasspy/piper-voices/tree/{rev}/{base}/{nm}/medium") if t.get("type") == "file" and t["path"].endswith((".onnx", ".onnx.json"))]
        if len(files) < 2: continue
        for t in files:
            out = os.path.join(dest, alias + (".onnx.json" if t["path"].endswith(".json") else ".onnx"))
            download(f"https://huggingface.co/rhasspy/piper-voices/resolve/{rev}/{urllib.parse.quote(t['path'])}", out)
            exp = (t.get("lfs") or {}).get("oid"); real = sha256_file(out)
            if exp and exp != real: os.remove(out); raise RuntimeError("sha mismatch " + t["path"])
            got.append({"path": t["path"], "as": os.path.basename(out), "sha256": real, "verified_against_hf_lfs": bool(exp)})
        break
    if not got: raise RuntimeError("no medium voice found for " + loc)
    write_manifest(man, {"id": f"piper:{loc}", "dir": dest, "files": got, "ts": int(time.time()), "trust": "untrusted-data-only"})
    print(f"OK piper {loc} voice={names[0] if names else '?'}")

def cmd_url(url, dest, man, sha):
    need_empty(dest); out = os.path.join(dest, os.path.basename(urllib.parse.urlparse(url).path) or "file")
    download(url, out)
    if sha256_file(out) != sha.lower(): os.remove(out); raise RuntimeError("sha mismatch")
    write_manifest(man, {"id": f"url:{url}", "dir": dest, "sha256": sha, "verified": True, "ts": int(time.time())})
    print(f"OK url {url}")

if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[0] == "hf":
            only = None; rev = "main"
            if "--only" in a: only = a[a.index("--only") + 1].split(",")
            if "--rev" in a: rev = a[a.index("--rev") + 1]
            cmd_hf(a[1], a[2], a[3], only, rev)
        elif a[0] == "npm": cmd_npm(a[1], a[2], a[3])
        elif a[0] == "piper": cmd_piper(a[1], a[2], a[3], a[4])
        elif a[0] == "url": cmd_url(a[1], a[2], a[3], a[4])
        else: raise SystemExit("bad mode")
    except SystemExit: raise
    except Exception as e:
        print(f"SKIP {a[:2]} -> {type(e).__name__}: {str(e)[:200]}"); sys.exit(3)
