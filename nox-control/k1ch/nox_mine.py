#!/usr/bin/env python3
"""nox_mine: rewrite the owner's own .py/.sh files into NOX modules (originals stay). Passports go to own/mod, so nox_own.brain() packs them."""
import ast, hashlib, json, os, re, time
from concurrent.futures import ThreadPoolExecutor
import nox_own as o
SRC = os.environ.get("NOX_SRC", o.OWN + "/owner_src")
SEC = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|xox[bp]-[\w-]{10,}|rpa_[A-Za-z0-9]{20,}|\d{8,10}:AA[\w-]{30,}|(?i:(password|passwd|api_?key|secret|token|pwd))[\"']?\s*[:=]\s*[\"'][^\"'\s${}<>]{8,}[\"'])")
def chunks(t, py, n=int(os.environ.get("NOX_CHUNK", "9000"))):
    lines = t.splitlines(True); cuts = []
    if py:
        try: cuts = [x.lineno - 1 for x in ast.parse(t).body]
        except SyntaxError: pass
    parts = ["".join(lines[a:b]) for a, b in zip([0] + cuts, cuts + [len(lines)])] if cuts else lines
    out = [""]
    for p in parts:
        if out[-1] and len(out[-1]) + len(p) > n: out.append("")
        out[-1] += p
    return [c for c in out if c.strip()]
def one(path):
    rel = os.path.relpath(path, SRC)
    name = "owner__" + re.sub(r"\W+", "_", os.path.splitext(rel)[0])[-90:] + "_" + hashlib.sha256(rel.encode()).hexdigest()[:6]
    out = o.OWN + "/mod/" + name
    if os.path.exists(out + "/passport.json"): return
    try:
        t = open(path, encoding="utf-8", errors="replace").read()
        rec = {"id": name, "source": rel, "commit": "owner", "license": "owner", "status": "", "at": int(time.time())}
        code, cap = [], ""
        if SEC.search(t): rec["status"] = "BLOCKED_BY_CHECK"
        elif len(t) > 90000: rec["status"] = "TOO_BIG"
        else:
            cs = chunks(t, path.endswith(".py"))
            for i, c in enumerate(cs):
                a = o.ask("This is the owner's own code, part %d of %d of %s. Rewrite this part as part of the single NOX brain in Python. Keep ALL functionality and public names, drop dead code, do not invent features. First line: # CAPABILITY: <one sentence>. Then code only.\nSOURCE:\n<<<\n%s\n>>>" % (i + 1, len(cs), rel, c[:12000]))
                m = re.search(r"```(?:python)?\n(.*?)```", a, re.S); code.append((m.group(1) if m else a).strip())
                k = re.search(r"#\s*CAPABILITY:\s*(.+)", a); cap = cap or (k.group(1).strip() if k else "")
        code = "\n\n".join(code); rec["capability"] = cap
        if not rec["status"]:
            try:
                tree = ast.parse(code)
                rec["status"] = "OWN_UNTESTED" if any(isinstance(x, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) for x in tree.body) else "REJECTED_EMPTY"
            except SyntaxError: rec["status"] = "REJECTED_SYNTAX"
        os.makedirs(out, exist_ok=True)
        if code: open(out + "/module.py", "w").write(code + "\n")
        json.dump(rec, open(out + "/passport.json", "w"), ensure_ascii=False)
        print(rec["status"], rel, flush=True)
    except Exception as e: print("ERROR", rel, type(e).__name__, str(e)[:120], flush=True)
todo = [os.path.join(c, f) for c, _, fs in os.walk(SRC) for f in fs if f.endswith((".py", ".sh"))]
print("FILES", len(todo), flush=True)
with ThreadPoolExecutor(int(os.environ.get("NOX_MINE_WORKERS", "5"))) as ex: list(ex.map(one, sorted(todo)))
print("BRAIN", o.brain()); print("DONE")
