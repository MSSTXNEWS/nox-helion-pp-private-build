#!/usr/bin/env python3
"""Сверка паспорта/канона с кодом пакета (read-only): у каждого ID — носитель (код/очередь/владелец/DEFER/CLARIFY/MODEL/XREF).
Запуск: python3 -I tools/coverage_report.py [--passport P.md] [--canon C.md] [--tsv docs/COVERAGE.tsv] [--sync docs/SYNC.json]
Печатает: ID паспорта/канона, которых НЕТ в индексе (дрейф) — это FAIL (rc=1); и ID индекса без носителя (BUILD без target_path, COVERED с отсутствующим файлом) — FAIL.
Пишет docs/COVERAGE.tsv (id, type, disposition, носитель) и docs/SYNC.json (SHA паспорта/канона/индекса на момент сверки). Секретов нет; сеть не используется.
"""
from __future__ import annotations
import csv, hashlib, json, re, sys
from collections import Counter
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
PAT = re.compile(r"(?<![A-Z]-)\b(?:SVC|PROC|ROLE|MODEL)-[A-Z0-9-]*\d{2,4}\b|\b(?:FUNC|MECH)-[A-Z0-9]+-\d{2,4}\b|\bACT-[A-Z]+(?:-[A-Z0-9]+)?\b|\bCAN-(?:BLK|GAP|CHAT|OWN|FORG|CODE|LOOP|LINK|LAYER|ROLE)-\d{2,4}\b")


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()


def carrier(r: dict) -> str:
    d = r["disposition"]
    if d == "BUILD": return "очередь строителей: " + r["target_path"]
    if d in ("COVERED", "PROTECTED"): return r["implemented_by"] or r["target_path"]
    return {"OWNER": "владелец (state/owner_queue)", "CLARIFY": "HOLD_UNKNOWN: вопрос владельцу", "DEFER": "документ 3 (веб/UI)",
            "MODEL": "план поглощения моделей (retention/absorb)", "XREF": "crosswalk " + r.get("crosswalk", "")}.get(d, "?")


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    from nox.passport import index
    recs = index.load()
    problems = []
    for r in recs.values():
        if r["disposition"] == "BUILD" and not r["target_path"]: problems.append(("BUILD_NO_TARGET", r["id"]))
        if r["disposition"] == "COVERED" and r["implemented_by"]:
            for part in re.split(r"\s*\+\s*", r["implemented_by"]):
                f = part.split("::")[0].strip()
                if f.startswith("nox/") and "*" not in f and not (PKG / f).exists(): problems.append(("COVERED_FILE_MISSING", r["id"] + " " + f))
    sync = {"index_sha256": _sha(PKG / "nox/passport/passport_index.jsonl"), "records": len(recs)}
    for key, name in (("passport", opt("--passport")), ("canon", opt("--canon"))):
        if not name: continue
        p = Path(name)
        if not p.exists(): problems.append(("SOURCE_MISSING", name)); continue
        ids = set(PAT.findall(p.read_text(encoding="utf-8")))
        known = set(recs) | {x for r in recs.values() for x in PAT.findall(json.dumps(r, ensure_ascii=False))}
        unknown = sorted(i for i in ids if i not in known and not i.startswith(("CAN-LOOP", "CAN-LINK", "CAN-LAYER", "CAN-ROLE", "ACT-")))
        sync[key] = {"path": p.name, "sha256": _sha(p), "bytes": p.stat().st_size, "ids": len(ids), "unknown_ids": unknown[:200], "unknown_count": len(unknown)}
        for u in unknown[:50]: problems.append((f"{key.upper()}_ID_NOT_IN_INDEX", u))
    tsv = Path(opt("--tsv", PKG / "docs/COVERAGE.tsv"))
    with tsv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t"); w.writerow(["id", "type", "disposition", "carrier", "target_tl", "clone_tl"])
        for r in sorted(recs.values(), key=lambda x: x["id"]): w.writerow([r["id"], r["type"], r["disposition"], carrier(r), r["target_tl"], r["clone_tl"] or ""])
    sync["by_disposition"] = dict(Counter(r["disposition"] for r in recs.values()))
    sync["by_type_disposition"] = {f"{t}/{d}": n for (t, d), n in sorted(Counter((r["type"], r["disposition"]) for r in recs.values()).items())}
    Path(opt("--sync", PKG / "docs/SYNC.json")).write_text(json.dumps(sync, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps({"records": len(recs), "by_disposition": sync["by_disposition"], "problems": len(problems)}, ensure_ascii=False))
    for p in problems[:60]: print("PROBLEM", *p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
