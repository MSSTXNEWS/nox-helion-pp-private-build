#!/usr/bin/env python3
"""Improve accepted NOX modules against the latest canon. Static gate + model review + rollback. Nothing is executed or approved.
modes: run | rollback <id> | status"""
import ast, hashlib, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
import nox_own as o
CANON = o.OWN + "/canon.txt"; LOG = o.OWN + "/patches.jsonl"
RISKY = r"\b(subprocess|socket|urllib|requests|httpx|ctypes|pickle)\b|os\.(system|popen|remove|unlink|rmdir|exec\w*)|shutil\.rmtree|\beval\s*\(|\bexec\s*\("
RULES = ("Rules of the current NOX canon: one mind, one S03 memory, one BUS-603, extend existing organs, no new services or schedulers, "
         "results carry evidence and rollback, respect STOP, bounded resources.")
def halted(): return os.path.lexists(o.ROOT + "/STOP") or os.path.exists(o.OWN + "/PAUSE")
canon = open(CANON, errors="replace").read() if os.path.exists(CANON) else ""
paras = [p for p in re.split(r"\n\s*\n|\n(?=\* )", canon) if 80 < len(p) < 2500]
rev = hashlib.sha256(canon.encode()).hexdigest()[:12]
def near(text, n=3000):
    words = {w for w in re.findall(r"\w{5,}", text.lower())}
    best = sorted(paras, key=lambda p: -len(words & set(re.findall(r"\w{5,}", p.lower()))))[:4]
    return "\n".join(best)[:n]
def public(tree): return {x.name for x in tree.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not x.name.startswith("_")}
def one(p):
    if halted() or p.get("status") != "OWN_UNTESTED" or p.get("canon") == rev: return
    d = o.OWN + "/mod/" + p["id"]; pp = d + "/passport.json"
    try:
        old = open(d + "/module.py").read()
        if len(old) > 9000: return
        a = o.ask("%s\nRELATED CANON TEXT:\n%s\n\nUse the module below only as a base: optimize it, adapt it to the canon and complete what is missing for its capability. Keep every public name. Add no new network, process or deletion calls. Return the full module, under 220 lines.\n```python\n%s\n```" % (RULES, near(p.get("capability", "") + " " + p["id"]), old))
        m = re.search(r"```(?:python)?\n(.*?)```", a, re.S); new = (m.group(1) if m else a).strip() + "\n"
        why = ""
        try:
            t0, t1 = ast.parse(old), ast.parse(new)
            if not public(t0) <= public(t1): why = "lost public names"
            elif len(re.findall(RISKY, new)) > len(re.findall(RISKY, old)): why = "new risky calls"
        except SyntaxError: why = "syntax"
        if not why:
            v = o.ask("Compare two Python modules. Answer only PASS or FAIL. PASS only if NEW keeps all behaviour of OLD, has no obvious bug and no stub.\nOLD:\n%s\nNEW:\n%s" % (old[:6000], new[:8000]))
            if not v.strip().upper().startswith("PASS"): why = "review"
        if not why:
            os.replace(d + "/module.py", d + "/module.py.v1")
            open(d + "/module.py", "w").write(new)
        p.update(canon=rev, improve=why or "applied", at=int(time.time()))
        json.dump(p, open(pp, "w"), ensure_ascii=False)
        open(LOG, "a").write(json.dumps({"id": p["id"], "result": p["improve"], "canon": rev, "sha": hashlib.sha256((old if why else new).encode()).hexdigest()[:16], "at": p["at"]}) + "\n")
        print(p["improve"], p["id"], flush=True)
    except Exception as e: print("ERROR", p.get("id"), type(e).__name__, str(e)[:100], flush=True)
LIST = o.OWN + "/legacy_list.md"
def grow_one(row):
    cid, text = row
    d = o.OWN + "/mod/grown__" + cid
    if halted() or os.path.exists(d + "/passport.json"): return
    try:
        have = [p["id"] + ": " + p.get("capability", "")[:80] for p in o.passports() if p.get("status") == "OWN_UNTESTED"]
        words = {w for w in re.findall(r"\w{4,}", text.lower())}
        have.sort(key=lambda x: -len(words & set(re.findall(r"\w{4,}", x.lower()))))
        a = o.ask("%s\nDIRECTION %s: %s\nRELATED CANON TEXT:\n%s\nExisting modules you may rely on by idea only (do not import them): %s\nWrite one self-contained Python module (standard library only, under 200 lines) giving the working core of this direction. No network, process or deletion calls, no stubs. It must record evidence of each action and allow undoing state changes." % (RULES, cid, text[:700], near(text), "; ".join(have[:5])))
        m = re.search(r"```(?:python)?\n(.*?)```", a, re.S); code = (m.group(1) if m else a).strip() + "\n"
        status = "OWN_UNTESTED"
        try:
            if not public(ast.parse(code)): status = "REJECTED_EMPTY"
            elif re.search(RISKY, code): status = "BLOCKED_BY_CHECK"
        except SyntaxError: status = "REJECTED_SYNTAX"
        if status == "OWN_UNTESTED" and not o.ask("Review this Python module. Answer only PASS or FAIL. PASS only if it has no obvious bug, no stub and does what is asked: %s\n%s" % (text[:300], code[:9000])).strip().upper().startswith("PASS"):
            status = "REJECTED_REVIEW"
        os.makedirs(d, exist_ok=True)
        open(d + "/module.py", "w").write(code)
        json.dump({"id": "grown__" + cid, "status": status, "capability": text[:300], "source": "canon " + rev + " " + cid, "commit": "-", "license": "own", "canon": rev}, open(d + "/passport.json", "w"), ensure_ascii=False)
        print("GROW", status, cid, flush=True)
    except Exception as e: print("ERROR", cid, type(e).__name__, str(e)[:100], flush=True)
def rows():
    if not os.path.exists(LIST): return []
    out = {}
    for line in open(LIST, errors="replace"):
        m = re.match(r"\|\s*\**((?:LEG-REC|LEG-SYN)-\d+)\**\s*\|(.*)", line)
        if m: out.setdefault(m.group(1), m.group(2).strip(" |"))
    return list(out.items())
if __name__ == "__main__":
    mode = sys.argv[1] if sys.argv[1:] else "status"
    if mode == "run":
        if not paras: sys.exit("no canon")
        with ThreadPoolExecutor(6) as ex: list(ex.map(one, list(o.passports())))
            list(ex.map(grow_one, rows()))
        print("BRAIN", o.brain())
    elif mode == "rollback":
        d = o.OWN + "/mod/" + re.sub(r"[^\w.\-]", "", sys.argv[2]); os.replace(d + "/module.py.v1", d + "/module.py"); print("rolled back", o.brain())
    else:
        s = {}
        for p in o.passports():
            if p.get("improve"): s[p["improve"]] = s.get(p["improve"], 0) + 1
        print(s)
