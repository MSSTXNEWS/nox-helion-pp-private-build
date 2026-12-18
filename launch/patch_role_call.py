#!/usr/bin/env python3
"""Idempotent patch of services/nox_svc/common.py role_call: reasoning roles (mind, analyze) need a big token floor, else content is empty.
Applied to services_src BEFORE bootstrap --apply. Usage: patch_role_call.py <common.py>"""
import sys
f = sys.argv[1]; s = open(f).read()
if "REASONING_FLOOR" in s: print("already"); sys.exit(0)
a = '    st, body = http("http://127.0.0.1:8200/v1/chat/completions",'
assert a in s
s = s.replace(a, '    REASONING_FLOOR = {"mind": 1800, "analyze": 1800}\n    max_tokens = max(max_tokens, REASONING_FLOOR.get(role, 0)); timeout = max(timeout, 240 if role in REASONING_FLOOR else timeout)\n' + a, 1)
s = s.replace('try: return json.loads(body)["choices"][0]["message"]["content"], "ok"', 'try:\n        c = json.loads(body)["choices"][0]["message"]["content"]\n        return (c, "ok") if c and c.strip() else (None, "empty")', 1)
open(f, "w").write(s); print("patched")
