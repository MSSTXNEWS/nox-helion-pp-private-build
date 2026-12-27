#!/usr/bin/env python3
"""Static catalog of all server code: unique files, syntax, public functions. Reads only."""
import ast, hashlib, os, warnings
warnings.simplefilter("ignore")
O = "/workspace/nox/own"; seen = set(); n = bad = dup = 0; funcs = set()
with open(O + "/code_catalog.tsv", "w") as out:
    for d, _, fs in os.walk(O + "/server_code_all"):
        for f in fs:
            if not f.endswith(".py"): continue
            p = os.path.join(d, f); n += 1
            try:
                b = open(p, "rb").read(); h = hashlib.sha256(b).digest()
                if h in seen: dup += 1; continue
                seen.add(h); t = ast.parse(b)
            except Exception: bad += 1; continue
            names = [x.name for x in t.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not x.name.startswith("_")]
            funcs.update(names)
            out.write("%s\t%s\n" % (os.path.relpath(p, O + "/server_code_all"), ",".join(names[:40])))
print("py", n, "duplicates", dup, "broken", bad, "unique_ok", len(seen) - bad, "unique_names", len(funcs))
