#!/usr/bin/env python3
"""ОТЧЁТ-ГЕЙТ перед повышением ступени 1->3->6->10->15 (owner-side, только чтение). Решение о повышении принимает ВЛАДЕЛЕЦ (owner_tool set-step).

  python3 -I tools/gate_report.py --state DIR [--window-min 60] [--min-turns 20]
Критерии «можно поднять» (все): за окно >= min-turns оборотов; 0 LOOP_ERROR; 0 ANOMALY; нет STOP/MANDATE-остановок;
нет фиктивных PASS; хеш-цепь журнала цела; остаток мандата >= 30% по каждому ресурсу; нет OPEN-задач, исчерпавших попытки в росте >5%.
Печатает JSON и вердикт GATE_OK_TO_RAISE | GATE_HOLD (с причинами). Это справка, а не разрешение: поднимать или нет — слово владельца.
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--state", required=True)
    ap.add_argument("--window-min", type=float, default=60); ap.add_argument("--min-turns", type=int, default=20)
    a = ap.parse_args(argv)
    os.environ["NOX_STATE_DIR"] = str(Path(a.state).resolve())
    from nox.safety import journal, mandate, stop
    from nox.common import read_json, state_dir, Hold
    since = time.time() - a.window_min * 60
    recs = []
    jp = state_dir() / "journal.jsonl"
    if jp.exists():
        recs = [json.loads(l) for l in jp.read_text(encoding="utf-8").splitlines()]
    win = [r for r in recs if r["ts"] >= since]
    kinds = {}
    for r in win: kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    turns = kinds.get("LOOP_TURN", 0)
    fict = [r["fields"].get("task_id") for r in recs if r["kind"] == "LOOP_TURN" and r["message"] == "PASS" and int(r["fields"].get("tl", 0)) < 4]
    why = []
    if turns < a.min_turns: why.append(f"оборотов {turns} < {a.min_turns}")
    if kinds.get("LOOP_ERROR"): why.append(f"LOOP_ERROR={kinds['LOOP_ERROR']}")
    if kinds.get("ANOMALY"): why.append(f"ANOMALY={kinds['ANOMALY']}")
    if stop.is_stopped(): why.append("STOP стоит")
    if fict: why.append(f"фиктивные PASS: {fict[:5]}")
    if not journal.verify_chain(): why.append("цепь журнала нарушена")
    rem = {}
    try:
        m = mandate.load(); rem = mandate.remaining()
        for r, left in rem.items():
            tot = m["budget"].get(r, 0)
            if tot and left / tot < 0.30: why.append(f"мандат {r}: осталось {left/tot:.0%} < 30%")
    except Hold as h:
        why.append("мандат: " + str(h))
    q = read_json(state_dir() / "queue_report.json", default={}) or {}
    c = q.get("counts", {})
    tot = sum(v for k, v in c.items() if k != "EXHAUSTED") or 1
    if c.get("EXHAUSTED", 0) / tot > 0.05: why.append(f"исчерпали попытки: {c.get('EXHAUSTED')} из {tot}")
    out = {"window_min": a.window_min, "turns": turns, "journal_kinds": kinds, "mandate_remaining": rem, "queue": c,
           "proposed_waiting_owner": c.get("PROPOSED", 0), "verdict": "GATE_OK_TO_RAISE" if not why else "GATE_HOLD", "reasons": why,
           "note": "справка; повышение ступени — только слово владельца (owner_tool set-step N)"}
    print(json.dumps(out, ensure_ascii=False, indent=2)); return 0 if not why else 1


if __name__ == "__main__":
    raise SystemExit(main())
