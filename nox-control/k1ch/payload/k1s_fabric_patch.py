#!/usr/bin/env python3
"""k1s: честный учёт swarm_100ch_fabric: done только за реальный handler (real:True). Идемпотентно, с backup и compile-проверкой."""
import re, sys, time, pathlib, shutil, py_compile, os
F = pathlib.Path("/workspace/nox/organs/swarm/swarm_100ch_fabric.py")
src = F.read_text(encoding="utf-8")
if "REAL_HANDLER_V23" in src:
    print("ALREADY_PATCHED"); sys.exit(0)
WRAP = '''
LEGACY = [0]; OKN = [0]
def _load_handlers():
    import importlib.util
    sp = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox")) / "organs/swarm/safe_handlers.py"
    spec = importlib.util.spec_from_file_location("safe_handlers_k1s", str(sp)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def exec_channel_task(ch_id, task):
    """REAL_HANDLER_V23: done только с реальной проверкой/артефактом. Шаблонная заглушка больше не считается выполненной."""
    t0 = time.time(); tid = str(task['task_id']); h = str(task.get('handler', '')); rec = {'ts': int(time.time()), 'ch': ch_id, 'lane': 'REAL_HANDLER_V23', 'task_id': tid, 'handler': h, 'real': True}
    try:
        sh = _load_handlers(); carrier = str(task.get('carrier', '')); title = str(task.get('title', ''))
        if h == 'code_check':
            cp = pathlib.Path(carrier)
            if not cp.is_absolute(): cp = ROOT / cp
            if not carrier or not cp.exists(): r = {'ok': False, 'err': 'CARRIER_MISSING'}
            else: r = sh.handle_code_check(str(cp))
        elif h == 'search': r = sh.handle_search(title, live=True)
        elif h == 'translate': r = sh.handle_translate(title, live=True)
        else: r = {'ok': False, 'err': 'NO_REAL_HANDLER:' + h}
        rec.update(ok=bool(r.get('ok')), detail={k: v for k, v in r.items() if k != 'ok'}, sha12=r.get('sha12'))
    except Exception as e:
        rec.update(ok=False, detail={'err': repr(e)[:150]})
    rec['ms'] = max(1, int((time.time() - t0) * 1000)); return rec
'''
n1 = src.count("def exec_channel_task(")
assert n1 == 1, n1
src = src.replace("def exec_channel_task(", "def _exec_channel_task_stub_legacy(", 1)
# вставить WRAP перед record_and_upload
i = src.index("def record_and_upload(")
src = src[:i] + WRAP.lstrip("\n") + src[i:]
old = "done.add(o['task_id']); ch_counts[int(o.get('ch', 0)) % 100] += 1"
assert src.count(old) == 1, src.count(old)
new = ("_real = bool(o.get('real')); LEGACY[0] += (not _real); OKN[0] += (_real and bool(o.get('ok'))); "
       "(done.add(o['task_id']), ch_counts.__setitem__(int(o.get('ch', 0)) % 100, ch_counts[int(o.get('ch', 0)) % 100] + 1)) if _real else None")
src = src.replace(old, new, 1)
assert src.count("done = set()") == 1
src = src.replace("done = set()", "done = set(); LEGACY[0] = 0; OKN[0] = 0", 1)
assert src.count("STAT_F.write_text(json.dumps(st") == 1
src = src.replace("STAT_F.write_text(json.dumps(st", "st.update(real_done_ok=OKN[0], legacy_stub_excluded=LEGACY[0], accounting='REAL_HANDLER_V23'); STAT_F.write_text(json.dumps(st", 1)
tmp = pathlib.Path("/tmp/fabric_k1s.py"); tmp.write_text(src, encoding="utf-8"); py_compile.compile(str(tmp), doraise=True)
bak = F.with_name(F.name + ".bak_k1s_%d" % int(time.time())); shutil.copy2(F, bak)
F.write_text(src, encoding="utf-8"); py_compile.compile(str(F), doraise=True)
print("PATCHED", bak)
