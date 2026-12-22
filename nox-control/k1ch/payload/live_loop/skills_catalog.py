#!/usr/bin/env python3
"""Каталог SKILL.md из staging/vendor. Только читает файлы; код из репозиториев не запускает и не импортирует."""
import collections, json, os, re
V = "/workspace/nox/staging/vendor"; H = "/workspace/nox/staging/live_loop"
CODE = (".py", ".sh", ".js", ".ts", ".mjs", ".cjs", ".rb", ".ps1")

def read(p, n=200000):
    try: return open(p, encoding="utf-8", errors="replace").read(n)
    except OSError: return ""

def front(t):
    m = re.match(r"(?s)^---\n(.*?)\n---\n?(.*)$", t)
    if not m: return {}, t
    d, key = {}, None
    for line in m[1].splitlines():
        k = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if k: key = k[1]; d[key] = "" if k[2] in (">", "|", ">-", "|-") else k[2].strip().strip('"\'')
        elif key and line.startswith((" ", "\t")): d[key] = (d[key] + " " + line.strip()).strip()
    return d, m[2]

def license_of(d):
    while d.startswith(V + "/"):
        names = sorted(n for n in os.listdir(d) if n.lower().startswith(("license", "copying")))
        if names:
            t = read(os.path.join(d, names[0]), 4000).lower()
            rel = os.path.relpath(os.path.join(d, names[0]), V)
            if "apache license" in t or "apache-2.0" in t: return "Apache-2.0", rel
            if "permission is hereby granted, free of charge" in t or "mit license" in t: return "MIT", rel
            return "ОГРАНИЧИТЕЛЬНАЯ/НЕИЗВЕСТНАЯ", rel
        d = os.path.dirname(d)
    return None, None

def main():
    out = []
    for root, dirs, files in os.walk(V):
        dirs[:] = [d for d in dirs if d != ".git" and not os.path.islink(os.path.join(root, d))]
        if "SKILL.md" not in files or os.path.islink(os.path.join(root, "SKILL.md")): continue
        text = read(os.path.join(root, "SKILL.md")); fm, body = front(text)
        code = []
        for r2, d2, f2 in os.walk(root):
            d2[:] = [d for d in d2 if not os.path.islink(os.path.join(r2, d))]
            code += [os.path.relpath(os.path.join(r2, f), root) for f in f2 if f.lower().endswith(CODE)]
        lic, licf = license_of(root)
        key = bool(re.search(r"[A-Z0-9]+_(API_KEY|TOKEN|SECRET)\b|(?i:\bapi[ _-]?key\b)", text))
        net = bool(re.search(r"~~|\bMCP\b|WebFetch|WebSearch|(?i:web search|\bcurl |connector)", text))
        hold = []
        if lic is None: hold.append("нет лицензии")
        elif lic not in ("Apache-2.0", "MIT"): hold.append("лицензия ограничительная или неизвестная")
        if code: hold.append("есть исполняемый код (не запускаем)")
        if key: hold.append("упоминает ключ/токен")
        if net: hold.append("нужна сеть/коннектор/MCP")
        out.append({"name": fm.get("name") or os.path.basename(root), "description": fm.get("description", "")[:600],
                    "path": os.path.relpath(os.path.join(root, "SKILL.md"), V), "license": lic, "license_file": licf,
                    "has_scripts": bool(code), "scripts_n": len(code), "needs_key": key, "needs_network": net,
                    "status": "HOLD" if hold else "TEXT_OK", "hold_reasons": hold, "excerpt": "" if hold else body.strip()[:1500]})
    out.sort(key=lambda s: s["path"])
    with open(H + "/skills_catalog.json", "w") as f: json.dump({"schema": "nox.staging.skills.v1", "skills": out}, f, ensure_ascii=False, indent=1)
    reasons = collections.Counter(r for s in out for r in s["hold_reasons"])
    repos = collections.Counter((s["path"].split("/")[0], s["status"]) for s in out)
    print(json.dumps({"total": len(out), "text_ok": sum(s["status"] == "TEXT_OK" for s in out), "hold": sum(s["status"] == "HOLD" for s in out),
                      "hold_reasons": dict(reasons), "by_repo": {"%s:%s" % k: v for k, v in sorted(repos.items())}}, ensure_ascii=False))

if __name__ == "__main__":
    main()
