#!/usr/bin/env python3
"""Idempotent: selfheal.process_blockers tolerates blockers.json as {"blockers":{id:{..}}} / dict / list of str / list of dict.
Non-dict / non-AUTO / check-less entries are never auto-released. Usage: patch_selfheal.py <selfheal.py>"""
import sys
f = sys.argv[1]; s = open(f).read()
UN = '    if isinstance(bl, dict) and isinstance(bl.get("blockers"), dict): bl = bl["blockers"]\n'
if UN in s: print("already"); sys.exit(0)
if "# NORMALIZED_BLK\n" in s:
    s = s.replace("# NORMALIZED_BLK\n", "# NORMALIZED_BLK\n" + UN, 1)
else:
    a = '    bl = jload(os.path.join(HEAL, "blockers.json"), []) or []\n'
    assert a in s
    s = s.replace(a, a + "    # NORMALIZED_BLK\n" + UN +
      '    if isinstance(bl, dict): bl = [dict(v, id=v.get("id", k)) if isinstance(v, dict) else {"id": str(k), "class": "OWNER"} for k, v in bl.items()]\n'
      '    bl = [x if isinstance(x, dict) and "id" in x else {"id": str(x), "class": "OWNER"} for x in bl]\n', 1)
    s = s.replace('        ok, ev = run_check(b["check"])', '        if not isinstance(b.get("check"), dict): continue\n        ok, ev = run_check(b["check"])', 1)
open(f, "w").write(s); print("patched")
