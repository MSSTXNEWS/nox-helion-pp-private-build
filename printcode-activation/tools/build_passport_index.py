#!/usr/bin/env python3
"""Сборка машиночитаемого индекса паспорта: NOX_PASSPORT_PER_ID.tsv (+ ACT-карту) -> nox/passport/passport_index.jsonl.

Запуск (владелец/сборка, НЕ NOX): python3 -I tools/build_passport_index.py <PER_ID.tsv> [--out nox/passport/passport_index.jsonl]
Существующие ID не меняются: индекс только читает TSV. Паспорт/канон не модифицируются. Секретов нет.
Строка индекса (JSON): id, type, space, name, need, criterion, target_tl, clone_tl, target_path, entry, disposition,
value, effort, status_raw, run, link, implemented_by, unit, model{tier,repo,revision,include,local_dir,fn_role}, crosswalk, row_sha.
disposition: BUILD (в очередь строителей) | COVERED (есть модуль в пакете) | OWNER (только владелец) |
DEFER (веб/UI — документ 3) | CLARIFY (HOLD_UNKNOWN: нет источника) | MODEL (план поглощения, не код) | PROTECTED (цель в RO-ядре).
"""
from __future__ import annotations
import csv, hashlib, json, re, sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG)); sys.path.insert(0, str(PKG / 'tools'))

csv.field_size_limit(10 ** 8)
TYPE_VALUE = {"SVC": 5.0, "PROC": 4.0, "ROLE": 4.0, "MODEL": 2.0, "MECH": 2.0, "FUNC": 1.0}
OWNER_WORDS = re.compile(r"(?i)WAITS OWNER|TRAIN_OK|лицензи|gated|passkey|деньг|оплат|ключ[ие]? |необратим|видимост\w+ репо")
DEFAULT_CRITERION = "py_compile + позитивный и негативный unit-тест в sandbox (TL1->TL3 автономно); без нативного доказательства K1 — HOLD_NATIVE_EVIDENCE, не PASS; цель TL5 — только владелец"
STATUS_BONUS = (("CODE+HOLD", 1.5), ("CODE", 2.0))

# ID плана активации -> реализующий модуль пакета (ручная карта, источник: NOX_PRINTCODE_ACTIVATION.md)
ACT_MAP = {
 "ACT-RUN-01": ("nox/orch/taskadmin.py", "TL2"), "ACT-RUN-02": ("nox/orch/resource_gate.py", "TL2"),
 "ACT-RUN-03": ("nox/orch/worker.py + nox/orch/pool_loop.py", "TL2"), "ACT-RUN-04": ("nox/orch/worker.py + nox/orch/resource_gate.py", "TL2"),
 "ACT-LOOP": ("nox/orch/loop.py + nox/orch/meta.py", "TL3"), "ACT-BLK-CLASSIFY": ("nox/orch/blocker_classifier.py", "TL3"),
 "ACT-BLK-AUTO": ("nox/orch/auto_resolver.py", "TL3"),
 "ACT-HEAL-01": ("nox/heal/supervisor.py", "TL2"), "ACT-HEAL-02": ("nox/heal/healthcheck.py", "TL2"),
 "ACT-HEAL-03": ("nox/heal/rollback.py", "TL2"), "ACT-HEAL-04": ("nox/heal/retry.py", "TL2"), "ACT-HEAL-05": ("nox/heal/evict.py", "TL2"),
 "ACT-SAFE-01": ("nox/safety/stop.py", "TL4"), "ACT-SAFE-02": ("nox/safety/mandate.py", "TL4"),
 "ACT-SAFE-03": ("nox/safety/hold_unknown.py", "TL3"), "ACT-SAFE-04": ("nox/safety/trust_ladder.py", "TL3"),
 "ACT-SAFE-05": ("nox/roles/base.py", "TL3"), "ACT-SAFE-06": ("nox/safety/journal.py", "TL3"),
 "ACT-SAFE-07": ("nox/safety/protected_core.py", "TL4"), "ACT-SAFE-08": ("nox/safety/cooloff.py", "TL4"),
 "ACT-SAFE-09": ("nox/safety/deadman.py", "TL3"), "ACT-SAFE-10": ("nox/safety/cooloff.py", "TL4"),
 "ACT-SAFE-11": ("nox/safety/net_allow.py + nox/safety/secrets_guard.py", "TL3"), "ACT-SAFE-12": ("nox/safety/sandbox.py + nox/safety/refonly.py", "TL4"),
 "ACT-MODEL-RETAIN": ("nox/models/retention.py + nox/orch/resource_gate.py::weights_policy + nox/heal/janitor.py", "TL2"),
 "ACT-START": ("nox/orch/boot.py + nox/orch/wiring.py", "TL2"),
}
for _i in range(1, 16):
    ACT_MAP[f"ACT-ROLE-{_i:02d}"] = ("nox/roles/act_roles.py", "TL2")


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _target(row_id: str, rewrite: str, tz: str, typ: str, space: str) -> str:
    for src in (rewrite, tz):
        m = re.search(r"`(nox/[\w./-]+\.py)(?:::\w+)?`", src)
        if m:
            return m.group(1)
    return ""


def _model(tz: str, run: str) -> dict:
    d = {}
    m = re.search(r"Тир (\w+)", tz);                  d["tier"] = m.group(1) if m else ""
    m = re.search(r"huggingface-cli download (\S+) --revision (\S+)", run or tz)
    d["repo"], d["revision"] = (m.group(1), m.group(2)) if m else ("", "")
    m = re.search(r'--include "([^"]+)"', run or tz);  d["include"] = m.group(1) if m else ""
    m = re.search(r"--local-dir (\S+)", run or tz);    d["local_dir"] = m.group(1) if m else ""
    m = re.search(r"fn_role=(\w+)", tz);               d["fn_role"] = m.group(1) if m else ""
    d["revision_pinned"] = bool(re.fullmatch(r"[a-f0-9]{40}", d["revision"]))
    return d


def build(tsv: Path) -> list:
    rows = list(csv.reader(tsv.open(encoding="utf-8", newline=""), delimiter="\t"))[1:]
    recs, used = [], {}
    existing = {str(p.relative_to(PKG)) for p in (PKG / "nox").rglob("*.py")}
    from nox.safety import protected_core
    for r in rows:
        rid, typ, space, kind, legacy, name, need, tz, run, link, rewrite, status, cw, card, sect = r[:15]
        tgt = _target(rid, rewrite, tz, typ, space)
        mk = re.search(r"Критерий[^:]*:\s*(.+?)(?:\s*‖|$)", tz)
        crit = (mk.group(1) if mk else "").strip()[:400]
        tt = re.search(r"цель T(\d)", tz); ct = re.search(r"Критерий[^:]*:\s*T(\d)", tz)
        st = status.strip("` ")
        first = st.split(" ")[0].split("(")[0]
        value = TYPE_VALUE.get(typ, 1.0) + next((b for k, b in STATUS_BONUS if st.startswith(k + " ") or st == k), 0.0)
        disp = "BUILD"
        if st.startswith("DEFER"): disp = "DEFER"
        elif st.startswith("HOLD_UNKNOWN"): disp = "CLARIFY"
        elif typ == "MODEL": disp = "MODEL"
        elif OWNER_WORDS.search(st) or "WAITS" in st: disp = "OWNER"
        elif st.startswith(("не качаем", "отключить", "до классификации")): disp = "OWNER"
        if disp == "BUILD" and not tgt:
            disp = "OWNER" if typ in ("SVC",) else "CLARIFY"
        if tgt:
            if used.get(tgt):
                tgt = tgt[:-3] + "_" + re.sub(r"[^a-z0-9]+", "_", rid.lower()) + ".py"
            used[tgt] = rid
            if disp in ("BUILD", "COVERED") and protected_core.is_protected(PKG / tgt):
                disp = "PROTECTED"
            elif tgt in existing and disp == "BUILD":
                disp = "COVERED"
        csrc = "passport" if crit else "default"
        if not crit:
            crit = DEFAULT_CRITERION
        impl = ""
        if typ == "ROLE" and re.fullmatch(r"ROLE-0[0-3]\d", rid):
            impl, disp = "nox/roles/passport_roles.py", "COVERED"
        e = re.search(r"`nox/[\w./-]+\.py::(\w+)", tz)
        recs.append({
            "id": rid, "type": typ, "space": space, "name": name[:160], "need": need[:300], "criterion": crit, "criterion_src": csrc,
            "target_tl": int(tt.group(1)) if tt else 5, "clone_tl": int(ct.group(1)) if ct else None,
            "target_path": tgt if disp in ("BUILD", "COVERED", "PROTECTED") else "", "entry": e.group(1) if e else "",
            "disposition": disp, "value": value, "effort": 1.0, "status_raw": st[:120], "run": run[:300], "link": link[:300],
            "implemented_by": impl, "unit": (re.search(r"`(nox-[a-z0-9_]+)`", tz).group(1) if re.search(r"`(nox-[a-z0-9_]+)`", tz) else ""),
            "model": _model(tz, run) if typ == "MODEL" else None, "crosswalk": cw, "row_sha": _sha("\t".join(r)),
        })
    for aid, (mod, tl) in sorted(ACT_MAP.items()):
        recs.append({"id": aid, "type": "ACT", "space": "ACT", "name": aid, "need": "план активации", "criterion": f"готовность {tl}", "criterion_src": "plan",
                     "target_tl": int(tl[2:]), "clone_tl": 1, "target_path": "", "entry": "", "disposition": "COVERED", "value": 0.0,
                     "effort": 1.0, "status_raw": "COVERED", "run": "", "link": "", "implemented_by": mod, "unit": "", "model": None,
                     "crosswalk": "NOX_ACTIVATION_PLAN.md", "row_sha": _sha(aid + mod)})
    ids = [x["id"] for x in recs]
    assert len(ids) == len(set(ids)), "дубликаты ID"
    return recs


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    out = PKG / "nox" / "passport" / "passport_index.jsonl"
    if "--out" in a:
        i = a.index("--out"); out = Path(a[i + 1]); del a[i:i + 2]
    canon = None
    if "--canon" in a:
        i = a.index("--canon"); canon = a[i + 1]; del a[i:i + 2]
    passport = None
    if "--passport" in a:
        i = a.index("--passport"); passport = a[i + 1]; del a[i:i + 2]
    recs = build(Path(a[0]))
    out.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in recs)
    out.write_text(body, encoding="utf-8")
    (out.parent / "passport_index.sha256").write_text(hashlib.sha256(body.encode()).hexdigest() + "  passport_index.jsonl\n")
    from collections import Counter
    print(len(recs), dict(Counter(x["disposition"] for x in recs)))
    if canon:                                   # записи type=CAN (сверка канона) пересобираются поверх свежего индекса
        import build_canon_map
        rc = build_canon_map.main([canon] + ([passport] if passport else []))
        import build_clarify_map
        return rc or build_clarify_map.main()
    print("ВНИМАНИЕ: без --canon записи type=CAN (канон) не добавлены: python3 -I tools/build_canon_map.py <канон.md>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
