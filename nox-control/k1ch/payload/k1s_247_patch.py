#!/usr/bin/env python3
"""k1s: swarm_247 — FIX-вердикт критика даёт один ремонт-проход по замечаниям (раньше сразу QUARANTINE). Критик не ослабляется: PASS нужен тот же. Идемпотентно."""
import re, time, pathlib, shutil, py_compile, sys
F = pathlib.Path("/workspace/nox/organs/swarm/swarm_247_engine.py"); s = F.read_text(encoding="utf-8")
if "K1S_REPAIR" in s: print("ALREADY_PATCHED"); sys.exit(0)
m = re.search(r"^([ \t]+)tms = int\(\(time\.time\(\) - t0\) \* 1000\)\n", s, re.M); assert m and s.count("tms = int((time.time() - t0) * 1000)") == 1
ind = m.group(1); one = "\t" if "\t" in ind else "    "
body = '''# K1S_REPAIR: один ремонт-проход по замечаниям критика; затем тот же критик, PASS обязателен
if (not dry) and verd == 'FIX' and mech['ok'] and not (STOP.exists() or chat_busy()):
    rp = 'Fix the issues in this Python module and return ONLY one python code block (stdlib only, <=35 lines, self_test()->dict with "ok":True). Reviewer notes: ' + str(crit)[:300] + chr(10) + code[:1600]
    raw3, st3, fms3 = call_role('think', rp, 700, 65, 0.1); gms += fms3
    if raw3:
        c3 = extract_code(raw3); m3 = verify_py(c3)
        if m3['ok'] and not (STOP.exists() or chat_busy()):
            rc3, cs3, cms3 = call_role('analyze', 'Concise code review for ' + tid + '. Check valid stdlib & self_test(). Answer in 1 line starting STRICTLY with PASS or FIX.' + chr(10) + c3[:1800], 1800, 240, 0.05)
            cms += cms3
            if rc3:
                fl3 = rc3.splitlines()[0].upper()
                if 'PASS' in fl3 and 'FIX' not in fl3 and 'FAIL' not in fl3:
                    code, mech, verd, crit = c3, m3, 'PASS', rc3[:300]
'''
blk = "".join((ind + l if l.strip() else l) if True else l for l in body.splitlines(True))
# внутренние отступы: тело if — на один уровень глубже
out = []
depth_lines = body.splitlines()
for l in depth_lines:
    out.append(l)
fixed = []
lvl = 0
for l in depth_lines:
    if l.startswith("#") or l.startswith("if "): fixed.append(ind + l)
    elif l.startswith("    if raw3") or l.startswith("    rp ") or l.startswith("    raw3"): fixed.append(ind + one + l.strip())
    else:
        n = (len(l) - len(l.lstrip())) // 4; fixed.append(ind + one * n + l.strip())
new = "\n".join(fixed) + "\n"
s2 = s[:m.start()] + new + s[m.start():]
tmp = pathlib.Path("/tmp/e247_k1s.py"); tmp.write_text(s2, encoding="utf-8"); py_compile.compile(str(tmp), doraise=True)
bak = F.with_name(F.name + ".bak_k1s_%d" % int(time.time())); shutil.copy2(F, bak); F.write_text(s2, encoding="utf-8"); py_compile.compile(str(F), doraise=True); print("PATCHED", bak)
