#!/usr/bin/env python3
"""ПРОВЕРКА РОЯ (owner-side, ТОЛЬКО ЧТЕНИЕ): сколько воркеров РЕАЛЬНО работают и над оригинальными TaskID паспорта.
  python3 -I tools/swarm_check.py --state DIR [--window-min 10] [--expect N]
Признак «воркер работает»: в окне есть его CLAIMED-задача (taskadmin.sqlite, worker=w01..) ИЛИ запись журнала LOOP_TURN с task_id (журнал не хранит имя воркера: считаем по CLAIMED).
«Оригинальный TaskID»: task_id есть в индексе паспорта (nox/passport) и revision задачи == row_sha записи индекса (карточка не подменена). Чужой/сочинённый ID -> ORIGINAL_MISMATCH.
Вердикт: SWARM_OK(N) | SWARM_HOLD(причины). --expect N: нужно >= N активных воркеров (ступень). Файлов не пишет."""
from __future__ import annotations
import argparse, json, os, sqlite3, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--state", required=True); ap.add_argument("--window-min", type=float, default=10); ap.add_argument("--expect", type=int, default=1)
    a = ap.parse_args(argv); os.environ["NOX_STATE_DIR"] = str(Path(a.state).resolve())
    from nox.common import state_dir
    from nox.passport import index
    db = state_dir() / "taskadmin.sqlite"; why = []
    if not db.exists(): print(json.dumps({"verdict": "SWARM_HOLD", "why": ["нет taskadmin.sqlite (taskadmin не запускался)"]}, ensure_ascii=False)); return 1
    recs = index.load(); since = time.time() - a.window_min * 60
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
    rows = c.execute("SELECT worker,task_id,revision,status,claimed_at FROM tasks WHERE worker IS NOT NULL AND (status='CLAIMED' AND claimed_at>=? OR claimed_at>=?)", (since, since)).fetchall()
    by: dict = {}; bad = []
    for w, tid, rev, st, ts in rows:
        r = recs.get(tid)
        if r is None or r.get("row_sha") != rev: bad.append({"worker": w, "task_id": tid, "reason": "NOT_IN_INDEX" if r is None else "REVISION_NE_ROW_SHA"}); continue
        by.setdefault(w, set()).add(tid)
    n = len(by)
    if bad: why.append(f"ORIGINAL_MISMATCH:{len(bad)}")
    if n < a.expect: why.append(f"активных воркеров {n} < {a.expect}")
    shared = [t for t in {t for s in by.values() for t in s} if sum(t in s for s in by.values()) > 1]
    if shared: why.append(f"одна задача у нескольких воркеров: {shared[:5]}")
    out = {"verdict": "SWARM_OK" if not why else "SWARM_HOLD", "active_workers": n, "workers": {w: sorted(t)[:5] for w, t in sorted(by.items())}, "original_ids_checked": sum(len(s) for s in by.values()), "bad": bad[:10], "why": why, "window_min": a.window_min}
    print(json.dumps(out, ensure_ascii=False)); return 0 if not why else 1


if __name__ == "__main__": sys.exit(main())
