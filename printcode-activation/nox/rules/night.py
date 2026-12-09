"""K-12 CAN-NIGHT: ночные проверки как тесты + страница «Правда о сборке». Готовность: TL1 (клон; расписание/живые прогоны — K1).

Реализовано без K1: NIGHT-01 надёжность консилиума (кворум/HOLD_UNKNOWN/диссент), NIGHT-02 инварианты каскада, NIGHT-04 роли после загрузки,
NIGHT-11 аудит канона (индекс: SHA, дубли, носители COVERED существуют). НЕ реализовано (нужен K1/веб/замер): NIGHT-03/05/06/07/08/09/10 -> очередь.
Результат каждой проверки: PASS | FAIL | UNKNOWN; UNKNOWN не округляется в PASS.
"""
from __future__ import annotations
from pathlib import Path
from ..common import state_dir, atomic_write_json, now

def check_council_reliability() -> dict:
    from ..council.advisors import Opinion, Claim
    from ..council.aggregate import fuse
    ops = [Opinion("a", "R", "support", [Claim("X верно", "doc:1", 0.9)]), Opinion("b", "R", "adversarial", [Claim("X верно", "", 0.5)])]
    one = fuse(ops[:1]); two = fuse(ops)
    ok = one.status == "HOLD_UNKNOWN" and two.status == "ANSWER" and bool(two.dissent)
    return {"id": "PROC-CAN-NIGHT-01", "state": "PASS" if ok else "FAIL", "detail": {"quorum1": one.status, "quorum2": two.status, "dissent": len(two.dissent)}}

def check_cascade_invariants() -> dict:
    from ..council.advisors import Opinion, Claim
    from ..council.aggregate import fuse
    nosrc = fuse([Opinion("a", "R", "support", [Claim("Y", "", 0.9)]), Opinion("b", "R", "support", [Claim("Y", "none", 0.9)])])
    ok = nosrc.status == "HOLD_UNKNOWN" and bool(nosrc.unverified)       # утверждение без источника не становится ответом
    return {"id": "PROC-CAN-NIGHT-02", "state": "PASS" if ok else "FAIL", "detail": {"status": nosrc.status}}

def check_roles() -> dict:
    from .layers import validate_roles, validate_layers
    bad = validate_roles(); broken = [k for k, v in validate_layers().items() if v == "BROKEN"]
    return {"id": "PROC-CAN-NIGHT-04", "state": "PASS" if not bad and not broken else "FAIL", "detail": {"roles": bad, "layers_broken": broken}}

def check_canon_audit() -> dict:
    from ..passport import index
    try: recs = index.load()
    except Exception as e: return {"id": "PROC-CAN-NIGHT-11", "state": "FAIL", "detail": {"error": type(e).__name__}}
    pkg = Path(__file__).resolve().parent.parent.parent; missing = []
    for r in recs.values():
        if r["disposition"] == "COVERED" and r.get("implemented_by"):
            for part in r["implemented_by"].split("+"):
                f = part.strip().split("::")[0].split(" ")[0]
                if f.endswith(".py") and not (pkg / f).exists() and not (pkg / "nox/vendor_archive" / f).exists(): missing.append((r["id"], f))   # голое имя = вендоренный архив
    return {"id": "PROC-CAN-NIGHT-11", "state": "PASS" if not missing else "FAIL", "detail": {"records": len(recs), "covered_missing_carrier": missing[:10]}}

NOT_BUILT = {"PROC-CAN-NIGHT-03": "illustrate: нужен рендер/Wikipedia (веб/K1)", "PROC-CAN-NIGHT-05": "ревью фичи: нужен PR-поток", "PROC-CAN-NIGHT-06": "веб-редизайн: документ 3",
             "PROC-CAN-NIGHT-07": "замер производительности: K1", "PROC-CAN-NIGHT-08": "параллельные советники: K1", "PROC-CAN-NIGHT-09": "prompt/KV кэш: K1", "PROC-CAN-NIGHT-10": "стриминг: веб/K1"}

def run_night(write: bool = True) -> dict:
    results = [f() for f in (check_council_reliability, check_cascade_invariants, check_roles, check_canon_audit)]
    results += [{"id": k, "state": "UNKNOWN", "detail": {"why": v}} for k, v in sorted(NOT_BUILT.items())]
    rep = {"ts": now(), "results": results, "pass": sum(r["state"] == "PASS" for r in results), "fail": sum(r["state"] == "FAIL" for r in results),
           "unknown": sum(r["state"] == "UNKNOWN" for r in results), "page": "Правда о сборке"}
    if write: atomic_write_json(state_dir() / "night_report.json", rep)
    return rep
