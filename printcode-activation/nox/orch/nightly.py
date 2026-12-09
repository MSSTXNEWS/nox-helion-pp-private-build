"""CAN-LOOP-014 режим 24/7: утренний отчёт владельцу (read-only сводка за период). Готовность: TL2 (K1: живой журнал).

morning_report(since_ts) читает журнал/proposals/TaskAdmin-статусы и пишет state/morning_report.json (атомарно): сколько оборотов, вердиктов, предложений
(ждут приёмки владельца), остановок, аномалий, расход мандата. Ничего не исполняет и не меняет, кроме самого файла отчёта. Цепь журнала проверяется;
порванная цепь -> в отчёте chain_ok=False (и guard уже ставит STOP).
"""
from __future__ import annotations
import json
from collections import Counter
from ..common import state_dir, now, atomic_write_json, read_json
from ..safety import journal, mandate

def morning_report(since_ts: float = 0.0) -> dict:
    sd = state_dir(); kinds, verdicts, anomalies = Counter(), Counter(), []
    jp = sd / "journal.jsonl"
    if jp.exists():
        for line in jp.read_text(encoding="utf-8").splitlines():
            try: r = json.loads(line)
            except ValueError: continue
            if r.get("ts", 0) < since_ts: continue
            kinds[r["kind"]] += 1
            if r["kind"] == "LOOP_TURN": verdicts[r["message"]] += 1
            if r["kind"] in ("ANOMALY", "LOOP_ERROR"): anomalies.append(r["message"][:80])
    pdir = sd / "proposals"; props = sorted(p.name for p in pdir.glob("*.json")) if pdir.is_dir() else []
    try: rem = mandate.remaining()
    except Exception: rem = None
    rep = {"ts": now(), "since": since_ts, "chain_ok": journal.verify_chain(), "events": dict(kinds), "verdicts": dict(verdicts),
           "anomalies": anomalies[:20], "proposals_waiting_owner": len(props), "proposal_files": props[:50], "mandate_remaining": rem,
           "stopped": (sd / "STOP").exists(), "note": "PROPOSED не принято; main/DONE — только владелец (owner_tool accept)"}
    atomic_write_json(sd / "morning_report.json", rep)
    return rep
