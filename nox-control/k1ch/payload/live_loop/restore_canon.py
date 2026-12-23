#!/usr/bin/env python3
"""Восстановить полные описания задач: canon_full.jsonl {id, req}. canon_config.jsonl (закреплён по SHA) не меняется.
Запуск: restore_canon.py ПОЛНЫЙ_КАНОН.md [ещё.md ...]"""
import json, re, sys
REF = re.compile(r"\[(A\d\d-\d{5})\]")
def norm(t): return " ".join(re.sub(r"[*\\`]", "", t).split()).lstrip("- ")

by_ref, pool = {}, []
for path in sys.argv[1:]:
    for line in open(path, encoding="utf-8").read().split("\n"):
        cells = [norm(x) for x in (re.split(r"(?<!\\)\|", line)[1:-1] if line.lstrip().startswith("|") else [line])]
        for i, t in enumerate(cells):
            m = REF.match(t)
            if m:  # метка (и код CAN-…) в своих ячейках: склеиваем их с текстом строки
                by_ref.setdefault(m[1], []).append(" ".join(c for c in cells[i:] if c))
            if len(t) >= 60: pool.append(t)
pool.sort()

import bisect
def key(t): return re.sub(r"\W", "", t.replace("|", ""))
keys = {r: [(key(t), t) for t in v] for r, v in by_ref.items()}
def find(req):
    head = norm(req)
    m = REF.match(head)
    if m:
        k = key(head)
        hits = [t for kk, t in keys.get(m[1], []) if kk.startswith(k)]
        if hits:
            best = max(hits, key=len)
            return best if len(key(best)) > len(k) else ""
    if len(head) < 60: return ""
    best = ""
    i = bisect.bisect_left(pool, head)
    while i < len(pool) and pool[i].startswith(head):
        if len(pool[i]) > len(best): best = pool[i]
        i += 1
    return best if len(best) > len(head) else ""

cut = found = 0
with open("canon_full.jsonl", "w", encoding="utf-8") as out:
    for line in open("canon_config.jsonl", encoding="utf-8"):
        c = json.loads(line)
        if len(c["req"]) < 170: continue
        cut += 1
        full = find(c["req"])
        if full:
            found += 1
            out.write(json.dumps({"id": c["id"], "req": full}, ensure_ascii=False) + "\n")
print(json.dumps({"truncated": cut, "restored": found, "not_found": cut - found}))
