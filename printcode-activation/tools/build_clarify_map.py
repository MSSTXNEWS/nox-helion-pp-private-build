#!/usr/bin/env python3
"""Проход 3: CLARIFY, у которых в пакете УЖЕ есть реализующий код (забытые связи), переводятся в COVERED с носителем.
Запуск (сборка/владелец, НЕ NOX): python3 -I tools/build_clarify_map.py   (после build_passport_index/build_canon_map; идемпотентно, меняет только индекс+sha).
Правило честности: COVERED = модуль есть в пакете (клон, TL1-2); статус HOLD_UNKNOWN в status_raw сохраняется (нативного доказательства K1 нет).
Таблица: id | регулярка по имени -> носитель. Нет совпадения = остаётся CLARIFY (вопрос владельцу, см. tools/owner_questions.py).
"""
from __future__ import annotations
import hashlib, json, re, sys
from pathlib import Path
PKG = Path(__file__).resolve().parent.parent
BY_ID = {
 "PROC-CAN-LOOP-001": "nox/roles/act_roles.py::Pick + nox/orch/taskadmin.py", "PROC-CAN-LOOP-002": "nox/orch/step0.py + nox/roles/act_roles.py::Pick", "PROC-CAN-LOOP-014": "nox/orch/nightly.py + nox/orch/loop.py::run_forever",
 "PROC-CAN-LOOP-003": "nox/orch/resource_gate.py + nox/orch/pool_loop.py",
 "PROC-CAN-LOOP-004": "nox/orch/taskadmin.py", "PROC-CAN-LOOP-005": "nox/orch/loop.py + nox/orch/vibecode.py + nox/safety/sandbox.py",
 "PROC-CAN-LOOP-006": "nox/roles/act_roles.py::Verify + nox/roles/base.py::assert_independent", "PROC-CAN-LOOP-007": "nox/safety/trust_ladder.py + nox/safety/hold_unknown.py",
 "PROC-CAN-LOOP-008": "nox/safety/journal.py::combank_receipt", "PROC-CAN-LOOP-009": "nox/roles/act_roles.py::Canary + nox/heal/rollback.py",
 "PROC-CAN-LOOP-010": "nox/models/absorb.py + nox/models/retention.py", "PROC-CAN-LOOP-011": "nox/orch/meta.py",
 "PROC-CAN-LOOP-012": "nox/orch/meta.py", "PROC-CAN-LOOP-013": "nox/safety/guard.py", "PROC-CAN-LOOP-015": "nox/memory/long.py + nox/memory/working.py + nox/memory/task.py",
 "PROC-CAN-LOOP-016": "nox/models/absorb.py + nox/council/council.py",
 "PROC-CAN-LINK-03": "nox/orch/resource_gate.py + nox/orch/pool_loop.py", "PROC-CAN-LINK-04": "nox/orch/cascade.py + nox/council/council.py",
 "PROC-CAN-LINK-05": "nox/orch/loop.py + nox/safety/journal.py", "PROC-CAN-LINK-08": "nox/orch/meta.py::SelfModel", "PROC-CAN-LINK-13": "nox/safety/guard.py + nox/safety/refonly.py",
 "MECH-CAN-PRIN-002": "nox/safety/hold_unknown.py", "MECH-CAN-PRIN-004": "nox/passport/index.py", "MECH-CAN-PRIN-006": "nox/orch/resource_gate.py",
 "MECH-CAN-PRIN-010": "nox/safety/protected_core.py", "MECH-CAN-PRIN-013": "nox/models/retention.py",
 "MECH-CAN-LAYER-004": "nox/memory/long.py", "MECH-CAN-LAYER-014": "nox/heal/janitor.py", "MECH-CAN-LAYER-019": "nox/orch/cascade.py",
 "MECH-CAN-LAYER-021": "nox/safety/guard.py", "MECH-CAN-LAYER-022": "nox/orch/loop.py", "MECH-CAN-LAYER-023": "nox/models/absorb.py",
 "MECH-CAN-BLK-057": "nox/heal/clock_guard.py", "MECH-CAN-BLK-059": "nox/orch/meters.py", "MECH-CAN-BLK-060": "nox/orch/meters.py",
 "ROLE-CAN-ROLE-014": "nox/orch/pool_loop.py", "ROLE-CAN-ROLE-015": "nox/safety/journal.py", "ROLE-CAN-ROLE-018": "nox/orch/taskadmin.py",
 "ROLE-CAN-ROLE-019": "nox/council/advisors.py", "ROLE-CAN-ROLE-030": "nox/roles/act_roles.py",
}
BY_NAME = [  # (space, регулярка по имени, носитель) — только однозначные механики
 ("CAN-RULE", r"(?i)claim|lease|fence|CAS|STOP-epoch|один writer", "nox/orch/taskadmin.py"),
 ("CAN-RULE", r"(?i)ACK только после эффекта|idempot|POSSIBLE_EFFECT|UNKNOWN_EFFECT", "nox/orch/effects.py"),
 ("CAN-MECH", r"(?i)claim/lease/fence", "nox/orch/taskadmin.py"),
 ("CAN-MECH", r"(?i)Cursor\+POSSIBLE_EFFECT", "nox/orch/effects.py"),
 ("CAN-MECH", r"(?i)Resource permit|PSI/cgroup", "nox/orch/resource_gate.py + nox/orch/wiring.py::K1Probe"),
 ("CAN-RULE", r"(?i)мандат|TTL|бюджет", "nox/safety/mandate.py"),
 ("CAN-RULE", r"(?i)dead-?man|owner away", "nox/safety/deadman.py"),
 ("CAN-RULE", r"(?i)журнал.*(хеш|цеп)|hash chain", "nox/safety/journal.py"),
 ("CAN-RULE", r"(?i)sandbox|no-?net|egress", "nox/safety/sandbox.py + nox/safety/net_allow.py"),
]

def main() -> int:
    idx = PKG / "nox/passport/passport_index.jsonl"
    rows = [json.loads(l) for l in idx.read_text(encoding="utf-8").splitlines() if l.strip()]
    n = 0; miss = []
    for r in rows:
        if r["disposition"] != "CLARIFY": continue
        by = BY_ID.get(r["id"])
        if not by:
            for sp, rx, mod in BY_NAME:
                if r["space"] == sp and re.search(rx, r["name"]): by = mod; break
        if not by: continue
        for part in re.split(r"\s*\+\s*", by):
            f = part.split("::")[0]
            if not (PKG / f).exists(): miss.append((r["id"], f))
        r["disposition"], r["implemented_by"], r["target_tl"], r["clone_tl"] = "COVERED", by, 4, 1
        r["link"] = ("реализовано в клоне (TL1-2), нативное доказательство K1 отсутствует. " + r.get("link", ""))[:300]
        r["row_sha"] = hashlib.sha256((r["row_sha"] + by).encode()).hexdigest(); n += 1
    if miss: print("MISSING", miss); return 1
    body = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows)
    idx.write_text(body, encoding="utf-8"); (idx.parent / "passport_index.sha256").write_text(hashlib.sha256(body.encode()).hexdigest() + "  passport_index.jsonl\n")
    print("CLARIFY -> COVERED:", n); return 0

if __name__ == "__main__":
    raise SystemExit(main())
