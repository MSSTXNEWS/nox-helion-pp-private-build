# -*- coding: utf-8 -*-
"""ram_budget: бюджет RAM для загрузки моделей в tmpfs (/dev/shm). stdlib. Канон: «тело :8104 не убивать».
tmpfs входит в память cgroup КОНТЕЙНЕРА, поэтому считаем по cgroup, а не по хосту:
  budget = min(свободно tmpfs, остаток каждого cgroup-предка после резерва [, host MemAvailable - headroom])
  headroom = max(NOX_RAM_HEADROOM_GB (по умолч. 40), 25% от лимита, 8 ГБ)
env: NOX_RAM_BUDGET_GB (дополнительный верхний предел; не ослабляет никакие ограничения),
     NOX_RAM_FALLBACK_CAP_GB (лимит cgroup не определён -> абсолютный потолок, по умолч. 32; + WARNING).
CLI: python3 -I ram_budget.py [--ramdir D] [--mount-size] [--json]   -> печатает бюджет в ГБ (целое, вниз)."""
import os, sys, json, shutil, math

GB = 1e9
HARD_FLOOR_GB = 8.0          # при известном cgroup: никогда не оставляем меньше этого запаса, даже при NOX_RAM_BUDGET_GB

def _num(p):
    try:
        with open(p) as f:
            s = f.read().strip()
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
    return list(dict.fromkeys(out))

def _cgroup_pairs():
    """Показания из одного каталога/контроллера, включая все видимые предки."""
    pairs = []
    for d in _cg_dirs():
        for limit_name, use_name in (
            ("memory.max", "memory.current"),
            ("memory.limit_in_bytes", "memory.usage_in_bytes"),
        ):
            src = os.path.join(d, limit_name)
            lim = _num(src)
            if lim is None or not 0 <= lim < (1 << 60):
                continue  # v1 «без лимита» = ~9.2e18
            use = _num(os.path.join(d, use_name))
            pairs.append((lim, use if use is not None and use >= 0 else None, src))
    return pairs

def cgroup_mem():
    """Совместимый кортеж (limit, usage, reclaimable, src) для наиболее тесной пары.

    Reclaimable — только диагностика: page cache не увеличивает бюджет.
    """
    pairs = _cgroup_pairs()
    if not pairs:
        return None, None, 0, None
    lim, use, src = min(pairs, key=lambda x: -math.inf if x[1] is None else x[0] - x[1])
    counts = {}
    if use is not None:
        try:
            with open(os.path.join(os.path.dirname(src), "memory.stat")) as f:
                for line in f:
                    key, val = line.split()
                    if key in ("inactive_file", "total_inactive_file"):
                        counts[key] = max(0, int(val))
        except (OSError, ValueError):
            pass
    return lim, use, counts.get("total_inactive_file", counts.get("inactive_file", 0)), src

def host_avail_gb():
    try:
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable"): return int(l.split()[1]) * 1024 / GB
    except Exception: pass
    return None

def _env_gb(name, default, warnings):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        n = float(raw)
        if not math.isfinite(n) or n < 0:
            raise ValueError
        return n
    except ValueError:
        warnings.append("WARNING: %s=%r не является конечным числом >= 0 — игнорирую" % (name, raw))
        return default

def compute(ramdir=None, with_tmpfs=True):
    """-> dict(budget_gb, ...). При неполном показании конечного лимита — HOLD."""
    ramdir = ramdir or os.environ.get("NOX_RAMDIR", "/dev/shm/nox")
    r = dict(warnings=[])
    terms = {}
    head0 = _env_gb("NOX_RAM_HEADROOM_GB", 40.0, r["warnings"])
    cap = _env_gb("NOX_RAM_FALLBACK_CAP_GB", 32.0, r["warnings"])
    ov = _env_gb("NOX_RAM_BUDGET_GB", None, r["warnings"])
    pairs = _cgroup_pairs()
    hav = host_avail_gb()
    if with_tmpfs:
        try:
            os.makedirs(ramdir, exist_ok=True)
            terms["tmpfs_free"] = shutil.disk_usage(ramdir).free / GB
        except (OSError, ValueError):
            terms["tmpfs_free"] = 0.0
    if pairs:
        def constrain(row):
            lim, use, _ = row
            head = max(head0, HARD_FLOOR_GB, 0.25 * lim / GB)
            return ((lim - use) / GB - head if use is not None else -math.inf, head)
        lim, use, src = min(pairs, key=lambda row: constrain(row)[0])
        free, head = constrain((lim, use, src))
        if use is None:
            free = 0.0
            r["warnings"].append("WARNING: известен конечный лимит, но нет usage (%s) -> бюджет 0" % src)
        terms["cgroup_free_minus_headroom"] = free
        r.update(cgroup_limit_gb=round(lim / GB, 1),
                 cgroup_usage_gb=round(use / GB, 1) if use is not None else None,
                 cgroup_src=src)
    else:
        head = max(head0, HARD_FLOOR_GB)
        terms["fallback_cap"] = cap
        r["warnings"].append("WARNING: лимит cgroup не определён -> консервативный потолок %.0f ГБ" % cap)
    if hav is not None:
        terms["host_avail_minus_headroom"] = hav - head
    r["headroom_gb"] = round(head, 1)
    if ov is not None:
        terms["override_cap"] = ov
        r["override_gb"] = ov
    b = max(0.0, min(terms.values()))
    r["terms"] = {k: round(v, 1) for k, v in terms.items()}
    rounded = round(b, 2)
    if rounded > b:
        rounded = round(rounded - 0.01, 2)
    r["budget_gb"] = max(0.0, rounded)
    return r

def critical(ramdir=None):
    """True, если хотя бы один измеренный предок слишком близок к лимиту."""
    return any(use is None or (lim - use) / GB < max(HARD_FLOOR_GB, 0.10 * lim / GB)
               for lim, use, _ in _cgroup_pairs())

def budget_gb(ramdir=None, with_tmpfs=True): return compute(ramdir, with_tmpfs)["budget_gb"]

if __name__ == "__main__":
    a = sys.argv[1:]; rd = a[a.index("--ramdir") + 1] if "--ramdir" in a else None
    r = compute(rd, with_tmpfs="--mount-size" not in a)
    for w in r["warnings"]: print(w, file=sys.stderr)
    print(json.dumps(r, ensure_ascii=False) if "--json" in a else int(r["budget_gb"]))
