#!/usr/bin/env python3
"""Idempotent: selfheal.process_blockers tolerates blockers.json as dict / list of str / list of dict (K1 file had str entries -> TypeError).
Non-dict or non-AUTO entries are never auto-released. Usage: patch_selfheal.py <selfheal.py>"""
import sys
f = sys.argv[1]; s = open(f).read()
if "NORMALIZED_BLK" in s: print("already"); sys.exit(0)
a = '    bl = jload(os.path.join(HEAL, "blockers.json"), []) or []\n'
assert a in s
b = a + '''    # NORMALIZED_BLK
    if isinstance(bl, dict): bl = [dict(v, id=v.get("id", k)) if isinstance(v, dict) else {"id": str(k), "class": "OWNER"} for k, v in bl.items()]
    bl = [x if isinstance(x, dict) and "id" in x else {"id": str(x), "class": "OWNER"} for x in bl]
'''
s = s.replace(a, b, 1)
s = s.replace('        ok, ev = run_check(b["check"])', '        if not isinstance(b.get("check"), dict): continue\n        ok, ev = run_check(b["check"])', 1)
open(f, "w").write(s); print("patched")
