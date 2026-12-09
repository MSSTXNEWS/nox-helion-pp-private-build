#!/usr/bin/env python3
"""Применить решения NOX_DECISIONS.md (K-01..K-17) к индексу паспорта. Запуск (сборка/владелец, НЕ NOX): python3 -I tools/apply_decisions.py
Порядок цепочки: build_passport_index -> build_canon_map -> build_clarify_map -> apply_decisions (последним; идемпотентно: трогает только записи со статусом CLARIFY).

Что делает:
 * группа BUILD -> disposition BUILD (в очередь строителей; цель nox/spec/<space>/<id>.py, value 0.5 как index.effective);
 * группа CLOSE -> ARCHIVED (архив, в очередь не идёт); группа KEEP -> KEEP (держим до условия: K1/TRAIN_OK/замеры);
 * веб-пункты (CAN-CHAT, CAN-TASK со scope WEB) -> DEFER (документ 3, веб);
 * пункт с реализующим кодом в пакете (CARRIERS) -> COVERED + implemented_by (TL1-2 в клоне; нативного доказательства K1 нет).
Источник решения = архитектор-решатель по поручению владельца, НЕ подпись владельца: поля decision_src, owner_signed=false, orig_disposition=CLARIFY.
Подписанное решение владельца (state/owner_decisions.json) имеет приоритет — index.effective() откатывает такие записи к CLARIFY и применяет решение владельца.
Паспорт/канон не меняются; ID не переименовываются; в индекс добавляются только поля-указатели.
"""
from __future__ import annotations
import csv, hashlib, json, re, sys
from collections import Counter
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
SRC = "NOX_DECISIONS.md 2026-12-09"

GROUP = {  # space -> (решение, код K)
 "CAN-RULE": ("BUILD", "K-01"), "CAN-FGT": ("KEEP", "K-02"), "CAN-TASK": ("BUILD", "K-03"), "CAN-MECH": ("BUILD", "K-04"), "CAN-REQ": ("KEEP", "K-05"),
 "CAN-PROM": ("CLOSE", "K-06"), "CAN-GAP": ("KEEP", "K-07"), "CAN-CHAT": ("DEFER", "K-08"), "CAN-LAYER": ("BUILD", "K-09"), "CAN-PRIN": ("BUILD", "K-10"),
 "CAN-ROLE": ("BUILD", "K-11"), "CAN-NIGHT": ("BUILD", "K-12"), "CAN-LINK": ("BUILD", "K-13"), "CAN-BLK": ("KEEP", "K-14"), "CAN-FORG": ("BUILD", "K-15"),
 "CODE": ("KEEP", "K-16"), "BLK": ("KEEP", "K-17"),
}
OVERRIDE = {  # id -> (решение, примечание)
 "MECH-CAN-GAP-25": ("CLOSE", "K-07: закрыт приборами meters.py"), "MECH-CAN-GAP-26": ("CLOSE", "K-07: закрыт приборами meters.py"),
 "CAN-BLK-018": ("BUILD", "K-17: дефолтная матрица (черновик, подпись владельца ВО-42)"), "CAN-BLK-040": ("KEEP", "K-17: бенч на железе (K1)"),
 "PROC-CAN-FORG-007": ("KEEP", "K-15: канал control-слотов = удалённое исполнение кода, только после трёхстороннего diff владельцем (BLK-017)"),
}
CARRIERS = {  # id -> носитель в пакете (только то, что реально есть и покрыто tests/test_wave4_*.py)
 "MECH-CAN-MECH-004": "nox/orch/durable.py", "MECH-CAN-MECH-005": "nox/memory/hybrid.py", "MECH-CAN-MECH-007": "nox/rules/compaction.py",
 "MECH-CAN-MECH-022": "nox/models/tier_policy.py", "MECH-CAN-MECH-129": "nox/rules/compaction.py", "MECH-CAN-MECH-124": "nox/orch/durable.py",
 "MECH-CAN-MECH-152": "nox/orch/durable.py", "MECH-CAN-MECH-151": "nox/orch/claim.py + nox/orch/taskadmin.py", "MECH-CAN-MECH-176": "nox/rules/guards.py::done_requires + nox/roles/base.py::assert_independent",
 "PROC-CAN-TASK-128": "nox/orch/claim.py + nox/orch/taskadmin.py", "PROC-CAN-TASK-159": "nox/safety/taint.py", "PROC-CAN-TASK-160": "nox/safety/trifecta.py",
 "PROC-CAN-TASK-161": "nox/safety/deadman.py + nox/safety/heartbeat.py", "PROC-CAN-TASK-080": "nox/safety/isolation.py + nox/safety/sandbox.py",
 "MECH-CAN-RULE-410": "nox/models/residency.py::Residency", "CAN-BLK-018": "nox/models/tier_policy.py", "ROLE-CAN-ROLE-020": "nox/rules/layers.py::logical_roles_check", "ROLE-CAN-ROLE-023": "nox/rules/layers.py::logical_roles_check",
 "ROLE-CAN-ROLE-009": "nox/rules/layers.py::ROLES", "ROLE-CAN-ROLE-010": "nox/rules/layers.py::ROLES", "ROLE-CAN-ROLE-011": "nox/rules/layers.py::ROLES",
 "ROLE-CAN-ROLE-012": "nox/rules/layers.py::ROLES", "ROLE-CAN-ROLE-013": "nox/rules/layers.py::ROLES", "ROLE-CAN-ROLE-021": "nox/rules/layers.py::ROLES", "ROLE-CAN-ROLE-022": "nox/rules/layers.py::ROLES",
 "PROC-CAN-NIGHT-01": "nox/rules/night.py::check_council_reliability", "PROC-CAN-NIGHT-02": "nox/rules/night.py::check_cascade_invariants",
 "PROC-CAN-NIGHT-04": "nox/rules/night.py::check_roles", "PROC-CAN-NIGHT-11": "nox/rules/night.py::check_canon_audit",
 "PROC-CAN-FORG-001": "nox/rules/forgotten.py::advisors_status", "PROC-CAN-FORG-002": "nox/rules/forgotten.py::modelscope_enabled", "PROC-CAN-FORG-003": "nox/rules/forgotten.py::validate_cpu_roles",
 "PROC-CAN-FORG-004": "nox/rules/forgotten.py::check_reasoning_budget", "PROC-CAN-FORG-006": "nox/rules/forgotten.py::priority_plan",
}

def _rule_carriers() -> dict:
    from nox.rules.guards import RULE_CARRIERS
    return dict(RULE_CARRIERS)

def _wave5() -> dict:
    from nox.rules.governance import GOV_CARRIERS
    from nox.rules.mechanisms import MECH_CARRIERS
    return {**GOV_CARRIERS, **MECH_CARRIERS}

def _extra() -> dict:
    from nox.rules import layers
    d = {k: "nox/rules/layers.py::LAYERS" for k, v in layers.validate_layers().items() if v == "BUILT_CLONE"}   # контракты без носителя остаются BUILD
    d.update({k: "nox/rules/layers.py::Link (NOT_MEASURED до K1)" for k in layers.LINKS})
    return d

def _exists(carrier: str) -> bool:
    for part in re.split(r"\s*\+\s*", carrier):
        f = part.split("::")[0].split(" ")[0]
        if f and not (PKG / f).exists(): return False
    return True

def main() -> int:
    idx = PKG / "nox/passport/passport_index.jsonl"
    rows = [json.loads(l) for l in idx.read_text(encoding="utf-8").splitlines() if l.strip()]
    log, stat = [], Counter()
    car = {**CARRIERS, **_rule_carriers(), **_extra(), **_wave5()}
    miss = [(k, v) for k, v in car.items() if not _exists(v)]
    if miss: print("MISSING_CARRIER", miss); return 1
    slug = lambda x: "".join(c if c.isalnum() else "_" for c in x.lower())
    for r in rows:      # проход 2 (WAVE-5): ранее применённые решения BUILD, для которых теперь есть носитель -> COVERED
        if r.get("decision_src") and r["disposition"] == "BUILD" and r["id"] in car:
            by = car[r["id"]]; r["disposition"], r["implemented_by"], r["target_tl"], r["clone_tl"] = "COVERED", by, 4, 1
            r["link"] = ("реализовано в клоне (TL1), нативное доказательство K1 отсутствует. " + r.get("link", ""))[:300]
            r["row_sha"] = hashlib.sha256((r["row_sha"] + "COVERED" + by).encode()).hexdigest()
            stat[(r["space"], "COVERED(w5)")] += 1; log.append((r["id"], r["space"], "BUILD", "COVERED", by))
    for r in rows:
        if r["disposition"] != "CLARIFY": continue
        g = GROUP.get(r["space"])
        if g is None: continue
        act, k = g; note = ""
        if r["id"] in OVERRIDE: act, note = OVERRIDE[r["id"]]
        if act == "DEFER" or (r["space"] == "CAN-TASK" and "scope WEB" in r.get("status_raw", "")): act, note = "DEFER", (note or "K-03/K-08: веб/UI, документ 3")
        orig = r["disposition"]
        if r["id"] in car and act in ("BUILD", "KEEP", "DEFER") and act != "KEEP":
            new, by = "COVERED", car[r["id"]]
        else:
            new, by = {"BUILD": "BUILD", "CLOSE": "ARCHIVED", "KEEP": "KEEP", "DEFER": "DEFER"}[act], ""
        r["orig_disposition"], r["decision"], r["decision_src"], r["owner_signed"] = orig, act, f"{SRC} {k}", False
        if note: r["decision_note"] = note
        r["disposition"] = new
        if new == "BUILD":
            r["value"], r["target_path"] = 0.5, f"nox/spec/{slug(r['space'])}/{slug(r['id'])}.py"
        if new == "COVERED":
            r["implemented_by"], r["target_tl"], r["clone_tl"] = by, 4, 1
            r["link"] = ("реализовано в клоне (TL1), нативное доказательство K1 отсутствует. " + r.get("link", ""))[:300]
        r["row_sha"] = hashlib.sha256((r["row_sha"] + new + by + act).encode()).hexdigest()
        stat[(r["space"], new)] += 1; log.append((r["id"], r["space"], orig, new, by or note))
    body = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows)
    idx.write_text(body, encoding="utf-8"); (idx.parent / "passport_index.sha256").write_text(hashlib.sha256(body.encode()).hexdigest() + "  passport_index.jsonl\n")
    with (PKG / "docs/DECISIONS_APPLIED.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t"); w.writerow(["id", "space", "from", "to", "carrier_or_note"]); w.writerows(sorted(log))
    print("applied:", len(log)); [print(" ", k, v) for k, v in sorted(stat.items())]
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
