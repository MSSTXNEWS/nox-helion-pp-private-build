# -*- coding: utf-8 -*-
"""ram_budget: бюджет RAM для загрузки моделей в tmpfs (/dev/shm). stdlib. Канон: «тело :8104 не убивать».
tmpfs входит в память cgroup КОНТЕЙНЕРА, поэтому считаем по cgroup, а не по хосту:
  budget = min(свободно tmpfs, cgroup_limit - cgroup_usage - headroom [, host MemAvailable - headroom])
  headroom = max(NOX_RAM_HEADROOM_GB (по умолч. 40), 25% от cgroup_limit)
env: NOX_RAM_BUDGET_GB (жёсткий верх: бюджет не больше; при известном cgroup всё равно не выше limit-usage-8ГБ),
     NOX_RAM_FALLBACK_CAP_GB (лимит cgroup не определён -> абсолютный потолок, по умолч. 32; + WARNING).
CLI: python3 -I ram_budget.py [--ramdir D] [--mount-size] [--json]   -> печатает бюджет в ГБ (целое, вниз)."""
import os, sys, json, shutil

GB = 1e9
HARD_FLOOR_GB = 8.0          # при известном cgroup: никогда не оставляем меньше этого запаса, даже при NOX_RAM_BUDGET_GB

def _num(p):
    try:
        s = open(p).read().strip()
        return None if s in ("max", "") else int(s.split()[0])
    except Exception: return None

def _cg_dirs():
    """кандидаты каталогов cgroup: свой (по /proc/self/cgroup) и родители вверх до корня, затем корень монтирования."""
    out = []
    try:
        for l in open("/proc/self/cgroup"):
            parts = l.strip().split(":", 2)
            if len(parts) < 3: continue
            hid, ctrl, path = parts
            if hid == "0" or "memory" in ctrl.split(","):
                base = "/sys/fs/cgroup" if hid == "0" else "/sys/fs/cgroup/memory"
                p = path
                while True:
                    out.append((base + p).rstrip("/") or base)
                    if p in ("", "/"): break
                    p = os.path.dirname(p)
    except Exception: pass
    out += ["/sys/fs/cgroup", "/sys/fs/cgroup/memory"]
    seen = []; [seen.append(x) for x in out if x not in seen]
    return seen

def cgroup_mem():
    """-> (limit_bytes|None, usage_bytes|None, reclaimable_bytes, src). limit берём минимальный по цепочке родителей."""
    lim = None; src = None
    for d in _cg_dirs():
        for f in ("memory.max", "memory.limit_in_bytes"):
            v = _num(d + "/" + f)
            if v is not None and v < (1 << 60):          # v1 «без лимита» = ~9.2e18
                if lim is None or v < lim: lim = v; src = d + "/" + f
    use = None; recl = 0
    for d in _cg_dirs():
        for f in ("memory.current", "memory.usage_in_bytes"):
            v = _num(d + "/" + f)
            if v is not None: use = v; stat = d; break
        if use is not None: break
    if use is not None:
        try:
            for l in open(stat + "/memory.stat"):
                k, _, v = l.partition(" ")
                if k in ("inactive_file", "total_inactive_file"): recl = int(v)     # чистый page cache, вытесняем; tmpfs (shmem) сюда НЕ входит
        except Exception: pass
    return lim, use, recl, src

def host_avail_gb():
    try:
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable"): return int(l.split()[1]) * 1024 / GB
    except Exception: pass
    return None

def compute(ramdir=None, with_tmpfs=True):
    """-> dict(budget_gb, ...). Никогда не бросает исключений; при сомнении — меньше."""
    ramdir = ramdir or os.environ.get("NOX_RAMDIR", "/dev/shm/nox")
    head0 = float(os.environ.get("NOX_RAM_HEADROOM_GB", "40"))
    ov = os.environ.get("NOX_RAM_BUDGET_GB", "").strip()
    cap = float(os.environ.get("NOX_RAM_FALLBACK_CAP_GB", "32"))
    r = dict(warnings=[]); terms = {}
    lim, use, recl, src = cgroup_mem()
    hav = host_avail_gb()
    if with_tmpfs:
        try:
            os.makedirs(ramdir, exist_ok=True); terms["tmpfs_free"] = shutil.disk_usage(ramdir).free / GB
        except Exception: terms["tmpfs_free"] = 0.0
    if lim is not None and use is not None:
        head = max(head0, 0.25 * lim / GB)
        terms["cgroup_free_minus_headroom"] = (lim - max(0, use - recl)) / GB - head
        r.update(cgroup_limit_gb=round(lim / GB, 1), cgroup_usage_gb=round(use / GB, 1), headroom_gb=round(head, 1), cgroup_src=src)
        if hav is not None: terms["host_avail_minus_headroom"] = hav - head
    else:
        head = head0
        r["warnings"].append("WARNING: лимит/использование cgroup не определены (limit=%s usage=%s) -> консервативный потолок %.0f ГБ" % (lim, use, cap))
        terms["fallback_cap"] = cap
        if hav is not None: terms["host_avail_minus_headroom"] = hav - head
        r["headroom_gb"] = head
    b = min(terms.values()) if terms else 0.0
    if ov:
        try:
            o = float(ov); b = min(o, terms.get("tmpfs_free", o))
            if "cgroup_free_minus_headroom" in terms:         # пол безопасности остаётся даже при override
                b = min(b, (lim - max(0, use - recl)) / GB - HARD_FLOOR_GB)
            r["override_gb"] = o
        except ValueError: r["warnings"].append("WARNING: NOX_RAM_BUDGET_GB=%r не число — игнорирую" % ov)
    r["terms"] = {k: round(v, 1) for k, v in terms.items()}; r["budget_gb"] = max(0.0, round(b, 2))
    return r

def critical(ramdir=None):
    """True, если запас cgroup опасно мал (свободно < max(HARD_FLOOR, 10% лимита)) -> загрузчик обязан остановиться ради тела."""
    lim, use, recl, _ = cgroup_mem()
    if lim is None or use is None: return False
    return (lim - max(0, use - recl)) / GB < max(HARD_FLOOR_GB, 0.10 * lim / GB)

def budget_gb(ramdir=None, with_tmpfs=True): return compute(ramdir, with_tmpfs)["budget_gb"]

if __name__ == "__main__":
    a = sys.argv[1:]; rd = a[a.index("--ramdir") + 1] if "--ramdir" in a else None
    r = compute(rd, with_tmpfs="--mount-size" not in a)
    for w in r["warnings"]: print(w, file=sys.stderr)
    print(json.dumps(r, ensure_ascii=False) if "--json" in a else int(r["budget_gb"]))
