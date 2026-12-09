#!/usr/bin/env python3
"""IMP-X-020: машинный индекс улучшений NOX_PASSPORT_CANON_IMPROVEMENTS.md (357) + запись в passport_index (type=IMP, append-only указатели).
Запуск (сборка/владелец, НЕ NOX): python3 -I tools/build_imp_index.py <NOX_PASSPORT_CANON_IMPROVEMENTS.md>   (после apply_decisions; идемпотентно).
Статус записи: СЕЙЧАС+есть код -> COVERED (носитель + тест в клоне, TL1); СЕЙЧАС без кода -> BUILD (очередь); ПОСЛЕ K1 -> KEEP; РЕШЕНИЕ ВЛАДЕЛЬЦА -> OWNER.
Существующие ID паспорта/канона не меняются; IMP-ID собственные, привязка к ID паспорта — в поле crosswalk.
"""
from __future__ import annotations
import hashlib, json, re, sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
IMPL = {  # IMP -> носитель (WAVE-4 = новый код; EXISTING = был в пакете до WAVE-4)
 "IMP-ORCH-001": "nox/orch/durable.py::Checkpointer", "IMP-ORCH-002": "nox/orch/nodepolicy.py::run_with_timeout", "IMP-ORCH-003": "nox/orch/nodepolicy.py::run_saga",
 "IMP-ORCH-004": "nox/orch/durable.py::DrainControl", "IMP-ORCH-013": "nox/orch/claim.py::claim_next", "IMP-ORCH-014": "nox/orch/claim.py::claim_next",
 "IMP-ORCH-015": "nox/orch/durable.py::idem_key", "IMP-ORCH-030": "nox/orch/resilience.py::TaskStateMachine", "IMP-ORCH-032": "nox/orch/resilience.py::PoisonQuarantine",
 "IMP-ORCH-033": "nox/orch/resilience.py::backoff", "IMP-ORCH-034": "nox/orch/resilience.py::CircuitBreaker", "IMP-ORCH-044": "nox/orch/resilience.py::Dedup",
 "IMP-SERV-011": "nox/orch/resilience.py::build_prompt",
 "IMP-MEM-001": "nox/memory/bitemporal.py", "IMP-MEM-003": "nox/memory/bitemporal.py::BiTemporalMemory.forget", "IMP-MEM-009": "nox/memory/vault.py", "IMP-MEM-015": "nox/memory/hybrid.py",
 "IMP-CONS-001": "nox/council/selfconsistency.py", "IMP-CONS-007": "nox/council/poll.py::Panel", "IMP-CONS-008": "nox/council/poll.py::verify_judge",
 "IMP-CONS-009": "nox/council/poll.py::Panel.judge_pair", "IMP-CONS-010": "nox/council/poll.py::Panel.judge_pair", "IMP-CONS-039": "nox/rules/guards.py::done_requires",
 "IMP-VIBE-001": "nox/vibe/testfirst.py", "IMP-VIBE-006": "nox/vibe/diffedit.py", "IMP-VIBE-010": "nox/vibe/structural.py", "IMP-VIBE-011": "nox/vibe/gates.py", "IMP-VIBE-002": "nox/vibe/miniagent.py",
 "IMP-ORCH-029": "nox/orch/scheduling.py", "IMP-ORCH-028": "nox/orch/scheduling.py", "IMP-ORCH-045": "nox/orch/scheduling.py", "IMP-ORCH-024": "nox/orch/scheduling.py", "IMP-ORCH-022": "nox/orch/scheduling.py", "IMP-ORCH-035": "nox/orch/scheduling.py", "IMP-ORCH-026": "nox/orch/scheduling.py", "IMP-ORCH-046": "nox/orch/scheduling.py", "IMP-ORCH-031": "nox/orch/scheduling.py", "IMP-CONS-011": "nox/council/protocol.py", "IMP-CONS-013": "nox/council/protocol.py", "IMP-CONS-014": "nox/council/protocol.py", "IMP-CONS-033": "nox/council/protocol.py", "IMP-CONS-035": "nox/council/protocol.py", "IMP-CONS-037": "nox/council/protocol.py", "IMP-CONS-031": "nox/council/protocol.py", "IMP-MEM-021": "nox/memory/policy.py", "IMP-MEM-024": "nox/memory/policy.py", "IMP-MEM-026": "nox/memory/policy.py", "IMP-MEM-029": "nox/memory/policy.py", "IMP-MEM-030": "nox/memory/policy.py", "IMP-MEM-031": "nox/memory/policy.py", "IMP-MEM-049": "nox/memory/policy.py", "IMP-SAFE-024": "nox/safety/proofs.py", "IMP-SAFE-025": "nox/safety/proofs.py", "IMP-SAFE-049": "nox/safety/proofs.py", "IMP-VIBE-026": "nox/safety/proofs.py", "IMP-OBS-017": "nox/safety/proofs.py", "IMP-OBS-019": "nox/safety/proofs.py", "IMP-OBS-022": "nox/safety/proofs.py", "IMP-OBS-024": "nox/safety/proofs.py", "IMP-OBS-035": "nox/safety/proofs.py", "IMP-OBS-039": "nox/safety/proofs.py",
 "IMP-SAFE-001": "nox/safety/isolation.py", "IMP-SAFE-016": "nox/safety/trifecta.py", "IMP-SAFE-018": "nox/safety/taint.py", "IMP-SAFE-022": "nox/safety/mandate_token.py",
 "IMP-SAFE-023": "nox/safety/heartbeat.py", "IMP-SAFE-050": "nox/safety/checkers.py::self_propagation", "IMP-SAFE-051": "nox/safety/checkers.py::oversight_bypass",
 "IMP-OBS-001": "nox/obs/otel.py", "IMP-OBS-002": "nox/obs/otel.py", "IMP-OBS-003": "nox/obs/otel.py", "IMP-OBS-018": "nox/rules/layers.py::ROLES",
 "IMP-X-020": "tools/build_imp_index.py",
 # уже было в пакете до WAVE-4 (EXISTING)
 "IMP-SAFE-027": "nox/safety/journal.py", "IMP-SAFE-037": "nox/safety/journal.py::redact + nox/safety/secrets_guard.py", "IMP-SAFE-042": "nox/safety/hold_unknown.py",
 "IMP-SAFE-043": "nox/safety/trust_ladder.py", "IMP-SAFE-052": "nox/orch/blocker_classifier.py", "IMP-SAFE-054": "nox/models/retention.py",
 "IMP-ORCH-027": "nox/orch/taskadmin.py", "IMP-ORCH-023": "nox/orch/pool_loop.py + nox/orch/resource_gate.py", "IMP-MEM-027": "nox/memory/long.py",
}
EXISTING = {"IMP-SAFE-027", "IMP-SAFE-037", "IMP-SAFE-042", "IMP-SAFE-043", "IMP-SAFE-052", "IMP-SAFE-054", "IMP-ORCH-027", "IMP-ORCH-023", "IMP-MEM-027"}
THEME = {"ORCH": "ORCH", "SERV": "SERV", "MEM": "MEM", "CONS": "CONS", "VIBE": "VIBE", "SAFE": "SAFE", "OBS": "OBS", "X": "X"}


def parse(md: str) -> list:
    out = []
    for m in re.finditer(r"\*\*(IMP-([A-Z]+)-(\d+))\*\* - (.+?)  \n(.*?)Привязка: (.*?) \| Парето: (P\d) \| Риск для ядра: (\S+) \| Статус: \*\*(.+?)\*\*", md, re.S):
        iid, th, n, title, body, link, par, risk, st = m.groups()
        what = re.search(r"Что/зачем: (.*?)  \n", body, re.S)
        out.append({"imp": iid, "theme": th, "title": title.strip(), "what": (what.group(1).strip() if what else ""), "links": link.strip(), "pareto": par, "risk": risk,
                    "status": "NOW" if st.startswith("СЕЙЧАС") else "AFTER_K1" if st.startswith("ПОСЛЕ") else "OWNER"})
    return out


def exists(c: str) -> bool:
    return all((PKG / p.strip().split("::")[0].split(" ")[0]).exists() for p in re.split(r"\s*\+\s*", c))


def main() -> int:
    md = Path(sys.argv[1]).read_text(encoding="utf-8")
    items = parse(md)
    if len(items) != 357: print("PARSE_COUNT", len(items)); return 1
    bad = [(k, v) for k, v in IMPL.items() if not exists(v)]
    if bad: print("MISSING_CARRIER", bad); return 1
    idx = PKG / "nox/passport/passport_index.jsonl"
    rows = [json.loads(l) for l in idx.read_text(encoding="utf-8").splitlines() if l.strip() and json.loads(l).get("type") != "IMP"]
    names = {i["imp"] for i in items}
    recs, imp_rows = [], []
    for it in items:
        c = IMPL.get(it["imp"])
        disp = "COVERED" if c else {"NOW": "BUILD", "AFTER_K1": "KEEP", "OWNER": "OWNER"}[it["status"]]
        st = ("EXISTING_BEFORE_WAVE4" if it["imp"] in EXISTING else "IMPLEMENTED_CLONE_TL1") if c else {"NOW": "QUEUED", "AFTER_K1": "HOLD_K1", "OWNER": "HOLD_OWNER"}[it["status"]]
        r = {"id": it["imp"], "type": "IMP", "space": it["theme"], "name": it["title"][:160], "need": it["what"][:300] or it["title"], "criterion": "позитивный и негативный unit-тест в клоне (TL1); нативное доказательство K1 — отдельно (HOLD_NATIVE_EVIDENCE)",
             "target_tl": 3, "clone_tl": 1 if c else 0, "target_path": f"nox/spec/imp/{it['imp'].lower().replace('-', '_')}.py" if disp == "BUILD" else "", "entry": "", "disposition": disp,
             "value": 3.0 if it["pareto"] == "P1" else 2.0 if it["pareto"] == "P2" else 1.0, "effort": 1.0, "status_raw": st, "run": "", "link": ("Привязка: " + it["links"])[:300],
             "implemented_by": c or "", "unit": "", "model": None, "crosswalk": it["links"][:200], "criterion_src": "improvements", "pareto": it["pareto"], "core_risk": it["risk"]}
        r["row_sha"] = hashlib.sha256(json.dumps(r, sort_keys=True, ensure_ascii=False).encode()).hexdigest(); recs.append(r); imp_rows.append({**r, "improvements_status": it["status"]})
    body = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rows + recs)
    idx.write_text(body, encoding="utf-8"); (idx.parent / "passport_index.sha256").write_text(hashlib.sha256(body.encode()).hexdigest() + "  passport_index.jsonl\n")
    (PKG / "docs/IMP_INDEX.jsonl").write_text("".join(json.dumps({k: x[k] for k in ("id", "space", "name", "pareto", "core_risk", "improvements_status", "disposition", "status_raw", "implemented_by", "crosswalk")}, ensure_ascii=False, sort_keys=True) + "\n" for x in imp_rows), encoding="utf-8")
    from collections import Counter
    print("IMP:", len(recs), dict(Counter(r["disposition"] for r in recs)), "implemented:", sum(1 for r in recs if r["implemented_by"]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
