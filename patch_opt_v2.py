#!/usr/bin/env python3
# NOX self_impl.py optimization patch v2. Safe: verifies each edit matches exactly once,
# backs up, py_compiles the result before replacing. Aborts (changes nothing) on compile fail.
# Preserves CRLF line endings of the source file.
import io, os, sys, time, py_compile

F = os.environ.get("NOX_SELF_IMPL", "/workspace/nox/agent/nox_ops/subagents/self_impl.py")

# Each edit: (id, old, new) with '\n' separators; converted to the file's newline at match time.
REPS = [
    # ---- base speed edits (ported from patch_speed.py) ----
    ("eff_cache_def",
     'def _eff_load(samples=5, gap=0.2):',
     '_EFFLOAD_CACHE = {"t": 0.0, "v": 0.0}\ndef _eff_load(samples=5, gap=0.2):',
     '_EFFLOAD_CACHE = {"t": 0.0, "v": 0.0}'),  # sentinel: old survives in new, so detect prior apply
    ("eff_cache_check",
     '    if os.path.exists(ST + "/self_impl_effload.off"): return os.getloadavg()[0]\n    tot = 0',
     '    if os.path.exists(ST + "/self_impl_effload.off"): return os.getloadavg()[0]\n    _n = time.time()\n    if _n - _EFFLOAD_CACHE["t"] < 12: return _EFFLOAD_CACHE["v"]\n    tot = 0'),
    ("eff_return",
     '    return tot / float(samples)',
     '    _v = tot / float(samples); _EFFLOAD_CACHE["t"] = time.time(); _EFFLOAD_CACHE["v"] = _v; return _v'),
    # coder_healthy: threshold 60 -> 25, sleep 10 -> 3
    ("coder_wait",
     'def coder_healthy(curl, wait_s=60):',
     'def coder_healthy(curl, wait_s=25):'),
    ("coder_sleep",
     '        if time.time() - t0 >= wait_s: return False\n        time.sleep(10)',
     '        if time.time() - t0 >= wait_s: return False\n        time.sleep(3)'),
    # atomic module write (temp + fsync + os.replace)
    ("atomic_write",
     '    live = IMPL + "/%s.py" % sid\n    if os.path.exists(live): os.replace(live, live + ".bak_%d" % int(time.time()))\n    c["code"] = _none_safe_gen(c["code"])\n    with open(live, "w", encoding="utf-8") as fh: fh.write(c["code"])',
     '    live = IMPL + "/%s.py" % sid\n    c["code"] = _none_safe_gen(c["code"])\n    _tmp = live + ".new.%d" % os.getpid()\n    with open(_tmp, "w", encoding="utf-8") as fh:\n        fh.write(c["code"]); fh.flush(); os.fsync(fh.fileno())\n    if os.path.exists(live): os.replace(live, live + ".bak_%d" % int(time.time()))\n    os.replace(_tmp, live)'),

    # ---- new edit 1: hint cache (_HINT_CACHE) via thin cached wrappers ----
    ("hint_cache_exemplar",
     'def _exec06_exemplar(item):   # EXEC06_EXEMPLAR t1323u: ближайший проверенный модуль-образец (по словам заголовка/цели). Выкл.: state/progress/self_impl_exemplars.off',
     '_HINT_CACHE = {}\n'
     'def _exec06_exemplar(item):\n'
     '    _k = ("ex", str(item.get("id")))\n'
     '    if _k in _HINT_CACHE: return _HINT_CACHE[_k]\n'
     '    _r = _exec06_exemplar_impl(item); _HINT_CACHE[_k] = _r; return _r\n'
     'def _exec06_exemplar_impl(item):   # EXEC06_EXEMPLAR t1323u: ближайший проверенный модуль-образец (по словам заголовка/цели). Выкл.: state/progress/self_impl_exemplars.off'),
    ("hint_cache_readymade",
     'def _readymade_hint(item):   # LISKA_RM_WIRE t1463u: готовые решения (аноним. поиск GitHub/HF с бокса, разрешающие лицензии) -> подсказка кодеру. Выкл: state/dispatch/readymade.off',
     'def _readymade_hint(item):\n'
     '    _k = ("rm", str(item.get("id")))\n'
     '    if _k in _HINT_CACHE: return _HINT_CACHE[_k]\n'
     '    _r = _readymade_hint_impl(item); _HINT_CACHE[_k] = _r; return _r\n'
     'def _readymade_hint_impl(item):   # LISKA_RM_WIRE t1463u: готовые решения (аноним. поиск GitHub/HF с бокса, разрешающие лицензии) -> подсказка кодеру. Выкл: state/dispatch/readymade.off'),

    # ---- new edit 2: accept cache (_ACCEPT_CACHE) via thin cached wrappers ----
    # keys namespaced ("ad",path)/("ea",path): both functions receive the same candidate
    # path values, so a bare path key would collide (tuple result vs bool result).
    ("accept_cache_detail",
     'def _accept_detail(iid, path):   # T91_SPECGATE: подробности приёмки job-spec для цикла правок',
     '_ACCEPT_CACHE = {}\n'
     'def _accept_detail(iid, path):\n'
     '    _k = ("ad", path)\n'
     '    if _k in _ACCEPT_CACHE: return _ACCEPT_CACHE[_k]\n'
     '    _r = _accept_detail_impl(iid, path); _ACCEPT_CACHE[_k] = _r; return _r\n'
     'def _accept_detail_impl(iid, path):   # T91_SPECGATE: подробности приёмки job-spec для цикла правок'),
    ("accept_cache_exec06",
     'def _exec06_accept(iid, path):   # EXEC06_JOBSPEC: приёмка кандидата по job-spec (ops/exec06_accept.py), True если спеки нет',
     'def _exec06_accept(iid, path):\n'
     '    _k = ("ea", path)\n'
     '    if _k in _ACCEPT_CACHE: return _ACCEPT_CACHE[_k]\n'
     '    _r = _exec06_accept_impl(iid, path); _ACCEPT_CACHE[_k] = _r; return _r\n'
     'def _exec06_accept_impl(iid, path):   # EXEC06_JOBSPEC: приёмка кандидата по job-spec (ops/exec06_accept.py), True если спеки нет'),

    # ---- cache clear at start of implement_available (new; see dependency logic below) ----
    ("clear_caches",
     'def implement_available(allow_local_fallback):\n    # Existing sibling workers supply a no-argument coder selection hook.',
     'def implement_available(allow_local_fallback):\n    __CLEARS__\n    # Existing sibling workers supply a no-argument coder selection hook.'),

    # ---- new edit 3: Locked around RMW writes ----
    ("lock_impl_fail",
     '    if not good:\n        fails[iid] = fails.get(iid, 0) + 1; jwrite(P + "/impl_fail.json", fails)',
     '    if not good:\n        with Locked(P + "/impl_fail.json"): fails[iid] = fails.get(iid, 0) + 1; jwrite(P + "/impl_fail.json", fails)'),
    ("lock_bandit_upd",
     'def bandit_upd(a, ok):\n    b = jread(P + "/bandit.json", {}) or {}\n    r = b.setdefault(a, {"s": 0, "f": 0}); r["s" if ok else "f"] += 1\n    jwrite(P + "/bandit.json", b)',
     'def bandit_upd(a, ok):\n    with Locked(P + "/bandit.json"):\n        b = jread(P + "/bandit.json", {}) or {}\n        r = b.setdefault(a, {"s": 0, "f": 0}); r["s" if ok else "f"] += 1\n        jwrite(P + "/bandit.json", b)'),
    ("lock_mark_dead",
     'def mark_dead(cname, why):\n    dead = jread(DEAD_F, {}) or {}; dead[cname] = time.time() + 900; jwrite(DEAD_F, dead); LOG(ev="coder_skip_15min", coder=cname, why=str(why)[:120])',
     'def mark_dead(cname, why):\n    with Locked(DEAD_F):\n        dead = jread(DEAD_F, {}) or {}; dead[cname] = time.time() + 900; jwrite(DEAD_F, dead); LOG(ev="coder_skip_15min", coder=cname, why=str(why)[:120])'),
    ("lock_adv_cooldown",
     '                _hot.add(_prov); _c = jread(P + "/adv_cooldown.json", {}) or {}; _c[_prov] = time.time() + 180\n                jwrite(P + "/adv_cooldown.json", {k: v for k, v in _c.items() if float(v) > time.time()})',
     '                with Locked(P + "/adv_cooldown.json"):\n                    _hot.add(_prov); _c = jread(P + "/adv_cooldown.json", {}) or {}; _c[_prov] = time.time() + 180\n                    jwrite(P + "/adv_cooldown.json", {k: v for k, v in _c.items() if float(v) > time.time()})'),

    # ---- new edit 4: hoist allowed_coders/routes() before the loop ----
    ("hoist_allowed_coders",
     '    for i, ap in enumerate(bandit_pick(_nv)):\n'
     '        if os.path.exists(OFF) or _eff_load(2) > LOAD_MAX * 1.5: break\n'
     '        t0 = time.time()\n'
     '        mdl = txt = None; cname = None\n'
     '        allowed_coders = [c for c in routes() if not CODER_FORCE or c[0] == CODER_FORCE]',
     '    _allowed0 = [c for c in routes() if not CODER_FORCE or c[0] == CODER_FORCE]\n'
     '    for i, ap in enumerate(bandit_pick(_nv)):\n'
     '        if os.path.exists(OFF) or _eff_load(2) > LOAD_MAX * 1.5: break\n'
     '        t0 = time.time()\n'
     '        mdl = txt = None; cname = None\n'
     '        allowed_coders = _allowed0'),

    # ---- new edit 5: count fail in specgate except block ----
    ("specgate_except_fail",
     '        except Exception as e: LOG(ev="specgate_error", task=iid, err=repr(e)[:200]); set_item(f, iid, claimed_by=None); return {"task": iid, "ok": False}',
     '        except Exception as e: LOG(ev="specgate_error", task=iid, err=repr(e)[:200]); fails[iid] = fails.get(iid, 0) + 1; jwrite(P + "/impl_fail.json", fails); set_item(f, iid, claimed_by=None); return {"task": iid, "ok": False}'),

    # ---- new edit 6: pick_items task-file cache keyed by mtime (self-invalidates on claim) ----
    ("pickcache_def",
     'def pick_items(limit):',
     '_TASKS_CACHE = {}\n'
     'def _cached_rows(f):\n'
     '    try: m = os.path.getmtime(f)\n'
     '    except OSError: return []\n'
     '    _c = _TASKS_CACHE.get(f)\n'
     '    if _c and _c[0] == m: return _c[1]\n'
     '    _rows = list(rows_of(jread(f, {}) or {}))\n'
     '    _TASKS_CACHE[f] = (m, _rows); return _rows\n'
     'def pick_items(limit):',
     '_TASKS_CACHE = {}'),  # sentinel: old survives in new, detect prior apply
    ("pickcache_use",
     '        for r in rows_of(jread(f, {}) or {}):',
     '        for r in _cached_rows(f):'),
]

# ---- read file preserving CRLF ----
with io.open(F, "r", encoding="utf-8", newline="") as fh:
    src = fh.read()
NL = "\r\n" if "\r\n" in src else "\n"

def enc(s):
    # convert generic '\n' separators to the file's newline
    return s.replace("\n", NL) if NL != "\n" else s

# ---- pass 1: decide which edits apply ----
applied_ids = set()
skipped = []        # (id, reason)
plan = []           # (id, old_enc, new_enc)
for rep in REPS:
    rid, old, new = rep[0], rep[1], rep[2]
    sentinel = rep[3] if len(rep) > 3 else None
    if rid == "clear_caches":
        continue  # handled after, depends on cache edits
    o = enc(old); n = enc(new)
    if sentinel and enc(sentinel) in src:
        skipped.append((rid, "уже пропатчено")); continue
    cnt = src.count(o)
    if cnt == 1:
        plan.append((rid, o, n)); applied_ids.add(rid)
    elif cnt == 0 and src.count(n) >= 1:
        skipped.append((rid, "уже пропатчено"))
    else:
        skipped.append((rid, "найдено %d раз (нужно 1)" % cnt))

# clear_caches: build the clear statement only for caches whose defs are applied
clears = []
if "hint_cache_exemplar" in applied_ids: clears.append("_HINT_CACHE.clear()")
if "accept_cache_detail" in applied_ids: clears.append("_ACCEPT_CACHE.clear()")
for rep in REPS:
    rid, old, new = rep[0], rep[1], rep[2]
    if rid != "clear_caches":
        continue
    o = enc(old)
    if not clears:
        skipped.append((rid, "нет активных кэшей для очистки")); break
    n = enc(new).replace("__CLEARS__", "; ".join(clears))
    cnt = src.count(o)
    if cnt == 1:
        plan.append((rid, o, n)); applied_ids.add(rid)
    elif cnt == 0 and ("_HINT_CACHE.clear()" in src or "_ACCEPT_CACHE.clear()" in src):
        skipped.append((rid, "уже пропатчено"))
    else:
        skipped.append((rid, "найдено %d раз (нужно 1)" % cnt))
    break

# ---- pass 2: apply ----
out = src
done = []
for rid, o, n in plan:
    if out.count(o) == 1:
        out = out.replace(o, n, 1); done.append(rid)
    else:
        skipped.append((rid, "при применении найдено %d раз" % out.count(o)))

if not done:
    print("Нечего применять. Пропущено:")
    for rid, why in skipped: print("  - %s: %s" % (rid, why))
    sys.exit(0)

# ---- backup + compile-gated atomic replace ----
ts = int(time.time())
bak = F + ".bak_opt_%d" % ts
with io.open(bak, "w", encoding="utf-8", newline="") as fh:
    fh.write(src)
tmp = F + ".optpatch.%d.tmp" % os.getpid()
with io.open(tmp, "w", encoding="utf-8", newline="") as fh:
    fh.write(out)
try:
    py_compile.compile(tmp, doraise=True)
except Exception as e:
    os.remove(tmp)
    print("ABORT: результат не компилируется: %s" % e)
    print("Оригинал НЕ тронут. Бэкап-копия исходника: %s" % bak)
    sys.exit(1)

os.replace(tmp, F)
print("OK: применено правок=%d" % len(done))
for rid in done: print("  + %s" % rid)
if skipped:
    print("Пропущено=%d:" % len(skipped))
    for rid, why in skipped: print("  - %s: %s" % (rid, why))
print("Бэкап: %s" % bak)
print("Откат: cp '%s' '%s' && supervisorctl restart nox_self_impl:* nox_module_impl" % (bak, F))
