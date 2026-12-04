"""Counts the live selfwork queue without revealing task IDs or task content."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from datetime import datetime, timezone

LIMIT = 16 * 1024 * 1024

def raw(path,default=None):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except FileNotFoundError:
        if default is not None: return default
        raise
    with os.fdopen(fd,"rb") as f:
        m=os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size>LIMIT:
            raise ValueError("invalid input")
        b=f.read(LIMIT+1)
        if len(b)>LIMIT:
            raise ValueError("oversized input")
        return b

def identity(x):
    if isinstance(x,str):
        x={"desc":"Разобрать и предложить улучшения/план по артефакту: "+x if re.search(r"[/.]",x) and " " not in x else x}
    if not isinstance(x,dict):
        return None
    d=x.get("desc") or x.get("описание") or x.get("title") or x.get("task")
    if not isinstance(d,str) or not d:
        return None
    return str(x.get("id") or "t"+hashlib.sha256(d.encode()).hexdigest()[:10])

def counts(root):
    state=root/"state"
    sw=state/"selfwork"
    first=raw(state/"nox_work.json",b"{}")
    input_queue=raw(sw/"queue.jsonl",b"")
    if first==b"{}" and not input_queue and not (state/"nox_work.json").is_file() and not (sw/"queue.jsonl").is_file():
        raise ValueError("queue sources missing")
    table=json.loads(first)
    done=json.loads(raw(sw/"done.json",b"{}"))
    holds=json.loads(raw(sw/"holds.json",b"{}"))
    if not all(type(v) is dict for v in (table,done,holds)):
        raise ValueError("unsupported schema")
    ordered=table.get("zadachi_open") or table.get("open") or []
    if type(ordered) is not list:
        raise ValueError("invalid queue")
    ids=set(filter(None,map(identity,ordered)))
    bad=0
    for line in input_queue.splitlines():
        if line.strip():
            try:
                key=identity(json.loads(line))
                if key: ids.add(key)
            except (ValueError,TypeError):
                bad+=1
    def state_count(label):
        return sum(type(done.get(k)) is dict and done[k].get("status")==label for k in ids)
    open_ids=ids-set(done)
    return dict(queue_ids=len(ids),open_remaining=len(open_ids),held_open=len(open_ids & set(holds)),
                ready_for_review=state_count("ready_for_review"),blocked=state_count("blocked"),
                independently_accepted=None,unreadable_lines=bad)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("/workspace/nox"))
    args=p.parse_args()
    base={"schema":"nox.queue.counts.v1","observed_at":datetime.now(timezone.utc).isoformat()}
    try:
        report=counts(args.root)
    except (OSError,ValueError,TypeError,RecursionError):
        print(json.dumps({**base,"result":"HOLD","reason":"queue_unavailable_or_invalid"}))
        return 2
    print(json.dumps({**base,"result":"PARTIAL" if report["unreadable_lines"] else "COUNTS",**report}))
    return 0 if not report["unreadable_lines"] else 3

if __name__=="__main__":
    raise SystemExit(main())
