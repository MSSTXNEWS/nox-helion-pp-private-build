#!/usr/bin/env python3
"""build_registry_glob_fix — собственный патч генератора REGISTRY.json: убирает ложные HOLD:entry_not_found (EL-03, DLT-014).
Причина: запись ищется по точному пути/имени; бинарь лежит под версионным каталогом, другим разделителем (ik_llama-server vs ik-llama-server)
или живёт только как процесс на порту (ik_llama :8111). Цепочка разрешения: 1) path/paths 2) glob/globs (с **) 3) варианты имени
(-,_,. -> *) в каталогах поиска (ограниченная глубина) 4) процесс на port записи (/proc/<pid>/exe). Нет доказательства — HOLD остаётся.
Формат REGISTRY.json: список | {"entries":[...]} | {name:{...}}; поля: name|id, path, paths, glob, globs, port, status.
Добавляются resolved{path,via,size,sha256_12}, status_prev; статус HOLD* -> OK только при найденном факте.
Без --apply исходник не трогается (с --apply: бэкап .bak_<ts>, атомарная замена). Запуск: [--registry P] [--root R] [--apply] [--out P2]
"""
import argparse, fnmatch, glob, hashlib, json, os, pathlib, re, subprocess, sys, time

SEARCH_DIRS = ("bin", "build", "pkg", "swap", "config", "ops", "organs", "features", "services", "venv/bin", "models", "src")
SKIP = {"node_modules", ".git", "__pycache__", "_to_delete_20261219"}
MAX_DEPTH = {"models": 3}
DEFAULT_DEPTH = 4
HASH_LIMIT = 256 * 1024 * 1024


def entries_of(doc):
    if isinstance(doc, list): return [(i, e) for i, e in enumerate(doc) if isinstance(e, dict)]
    if isinstance(doc, dict) and isinstance(doc.get("entries"), list): return [(i, e) for i, e in enumerate(doc["entries"]) if isinstance(e, dict)]
    if isinstance(doc, dict): return [(k, v) for k, v in doc.items() if isinstance(v, dict)]
    return []


def name_variants(name):
    base = re.sub(r"[-_.\s]+", "*", name.strip())
    return {name, base, "*" + base + "*"}


def walk(root, sub, patterns):
    top = root / sub
    if not top.is_dir(): return None
    depth = MAX_DEPTH.get(sub, DEFAULT_DEPTH); base = len(top.parts)
    dir_hit = None
    for dp, dns, fns in os.walk(top):
        dns[:] = sorted(d for d in dns if d not in SKIP)
        if len(pathlib.Path(dp).parts) - base >= depth: dns[:] = []
        for f in sorted(fns):  # файл важнее каталога
            if any(fnmatch.fnmatch(f.lower(), p.lower()) for p in patterns): return pathlib.Path(dp) / f
        for d in dns:
            if dir_hit is None and any(fnmatch.fnmatch(d.lower(), p.lower()) for p in patterns): dir_hit = pathlib.Path(dp) / d
    return dir_hit


def port_exe(port):
    try:
        out = subprocess.run(["ss", "-ltnpH"], capture_output=True, timeout=10).stdout.decode(errors="replace")
    except Exception:
        return None
    for ln in out.splitlines():
        if re.search(r":%d\s" % int(port), ln):
            m = re.search(r"pid=(\d+)", ln)
            if m:
                try: return os.readlink("/proc/%s/exe" % m.group(1)), int(m.group(1))
                except OSError: return None
    return None


def describe(p):
    p = pathlib.Path(p); d = {"path": str(p)}
    try:
        st = p.stat(); d["size"] = st.st_size
        if p.is_file() and st.st_size <= HASH_LIMIT:
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
            d["sha256_12"] = h.hexdigest()[:12]
    except OSError: pass
    return d


def resolve(entry, root, port_lookup=port_exe):
    root = pathlib.Path(root)
    for c in filter(None, [entry.get("path")] + list(entry.get("paths") or [])):
        p = pathlib.Path(c) if os.path.isabs(c) else root / c
        if p.exists(): return dict(describe(p), via="path")
    for g in ([entry["glob"]] if entry.get("glob") else []) + list(entry.get("globs") or []):
        hits = sorted(glob.glob(g if os.path.isabs(g) else str(root / g), recursive=True))
        if hits: return dict(describe(hits[0]), via="glob:" + g, matches=len(hits))
    nm = entry.get("name") or entry.get("id")
    if nm:
        pats = name_variants(str(nm))
        for sub in SEARCH_DIRS:
            hit = walk(root, sub, pats)
            if hit: return dict(describe(hit), via="name_variant:" + sub)
    if entry.get("port"):
        r = port_lookup(entry["port"])
        if r: return dict(describe(r[0]), via="port:%s" % entry["port"], pid=r[1])
    return None


def is_hold(e): return str(e.get("status", "")).upper().startswith("HOLD")


def fix(doc, root, port_lookup=port_exe):
    stat = {"entries": 0, "hold_before": 0, "resolved": 0, "still_hold": 0, "changes": []}
    for key, e in entries_of(doc):
        stat["entries"] += 1
        if not is_hold(e): continue
        stat["hold_before"] += 1
        r = resolve(e, root, port_lookup)
        if r:
            e["status_prev"] = e["status"]; e["status"] = "OK"; e["resolved"] = r; stat["resolved"] += 1
            stat["changes"].append({"key": e.get("name") or e.get("id") or key, "via": r["via"], "path": r["path"]})
        else: stat["still_hold"] += 1
    return stat


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--registry"); ap.add_argument("--root", default=os.environ.get("NOX_ROOT", "/workspace/nox"))
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--out"); a = ap.parse_args(argv)
    reg = pathlib.Path(a.registry) if a.registry else None
    if reg is None:
        for c in glob.glob(str(pathlib.Path(a.root) / "**/REGISTRY.json"), recursive=True)[:50]:
            if "_to_delete" not in c and "node_modules" not in c: reg = pathlib.Path(c); break
    if reg is None or not reg.is_file():
        print(json.dumps({"status": "HOLD", "why": "REGISTRY.json не найден (укажите --registry)"}, ensure_ascii=False)); return 0
    doc = json.loads(reg.read_text()); s = fix(doc, a.root); s["registry"] = str(reg)
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    if a.apply:
        bak = "%s.bak_%d" % (reg, time.time()); pathlib.Path(bak).write_text(reg.read_text()); tmp = str(reg) + ".tmp"
        pathlib.Path(tmp).write_text(text); os.replace(tmp, reg); s["applied"] = True; s["backup"] = bak
    elif a.out: pathlib.Path(a.out).write_text(text); s["out"] = a.out
    print(json.dumps(s, ensure_ascii=False, indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main())
