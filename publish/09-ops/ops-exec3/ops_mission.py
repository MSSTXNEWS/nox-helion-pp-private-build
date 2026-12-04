"""NOX staged Mission Control projections and budget accounting, stdlib only."""
import hashlib
import json
import re
import sqlite3

_ID = re.compile(r"[A-Za-z0-9._:-]{1,80}\Z")
_STATES = frozenset({"NOT_RUN","DISCOVERED","ARTIFACT_OK","CONTRACT_OK",
                     "SERVING","QUALITY_PASS","ACTIVE","HOLD","FAIL","STOPPED"})
_NODE_STATES = frozenset({"queued","running","done","failed","cancelled","held"})
_COUNTERS = frozenset({"queued","running","done","failed","cancelled","held",
                       "disk_free_bytes","ram_free_bytes","vram_free_bytes"})
_GIB = 1024**3


def token(x):
    return isinstance(x, str) and bool(_ID.fullmatch(x))


def counter(x):
    return type(x) is int and 0 <= x <= 2**53-1


def bridge_snapshot(*, now, observed_at, states, counters, max_age=90):
    """Fixed schema projection, no payloads/commands/URLs; stale never LIVE."""
    if type(now) is not int or type(max_age) is not int or max_age < 1:
        raise ValueError("invalid clock")
    age = now-observed_at if type(observed_at) is int else None
    freshness = "LIVE" if age is not None and 0 <= age <= max_age else (
                  "STALE" if age is not None and age > max_age else "UNKNOWN")
    role_states = {k:v for k,v in states.items()
                   if token(k) and isinstance(v,str) and v in _STATES}
    return {"schema":"nox.mission.v1","freshness":freshness,"observed_at":observed_at
            if type(observed_at) is int else None,"age_s":age if age is not None
            and age >= 0 else None,"roles":role_states if freshness == "LIVE" else
            {k:"HOLD" for k in role_states},"metrics":{k:v for k,v in counters.items()
            if k in _COUNTERS and counter(v)}}


def inspect_mission(snapshot, *, min_disk_bytes=2*_GIB):
    """Pure report for the owner; never restarts, cleans, or contacts a service."""
    if snapshot.get("freshness") != "LIVE":
        return ("HOLD:TELEMETRY_NOT_CURRENT",)
    metrics = snapshot.get("metrics",{})
    findings = []
    disk = metrics.get("disk_free_bytes")
    if disk is None:
        findings.append("HOLD:DISK_UNKNOWN")
    elif disk < min_disk_bytes:
        findings.append("WARN:DISK_LOW")
    if any(v == "FAIL" for v in snapshot.get("roles",{}).values()):
        findings.append("WARN:ROLE_FAILED")
    if not findings:
        findings.append("INFO:NO_ISSUE_IN_CHECKED_SIGNALS")
    return tuple(findings)


def agent_graph(events, cursor=0, limit=100):
    """Redacted bounded cursor projection for an authenticated live UI/SSE adapter."""
    if not counter(cursor) or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("invalid cursor")
    result = []
    last = cursor
    gap = False
    for index, event in enumerate(events):
        if index >= 1000:
            break
        n = event.get("seq")
        if not counter(n) or n <= cursor:
            continue
        if n <= last:
            raise ValueError("out of order event stream")
        if n != last+1:
            gap = True
        last = n
        actor, state = event.get("actor"), event.get("state")
        if token(actor) and isinstance(state,str) and state in _NODE_STATES:
            parent = event.get("parent")
            result.append({"seq":n,"actor":actor,"state":state,
                           "parent":parent if token(parent) else None})
        if last-cursor >= limit or len(result) >= limit:
            break
    return {"next_cursor":last,"gap":gap,"events":result}


def checkpoint(projection):
    """Content address for a projection only; not a runtime rewind."""
    return hashlib.sha256(json.dumps(projection,sort_keys=True,ensure_ascii=True,
                                     separators=(",",":"),allow_nan=False).encode()).hexdigest()


class FuelLedger:
    """Atomic multidimensional budget. Only a trusted scheduler opens windows. REPLAY is not a new execution lease."""

    def __init__(self,path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS ops_fuel_windows_v1(
            id TEXT NOT NULL, kind TEXT NOT NULL, cap INTEGER NOT NULL,
            used INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (id,kind));
        CREATE TABLE IF NOT EXISTS ops_fuel_receipts_v1(
            id TEXT NOT NULL, operation TEXT NOT NULL, kind TEXT NOT NULL,
            amount INTEGER NOT NULL, PRIMARY KEY(id,operation));
        """)

    def close(self):
        self.db.close()

    def open(self, window, capacities):
        if not token(window) or not capacities or any(
                not token(k) or not counter(v) for k,v in capacities.items()):
            raise ValueError("invalid budget")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            rows = dict(self.db.execute("SELECT kind,cap FROM ops_fuel_windows_v1 WHERE id=?", (window,)))
            if rows:
                if rows != capacities:
                    raise ValueError("window capacities are immutable")
                return
            self.db.executemany("INSERT INTO ops_fuel_windows_v1 (id,kind,cap) VALUES (?,?,?)",
                                ((window,k,v) for k,v in capacities.items()))

    def reserve(self, window, operation, kind, amount):
        if not all(token(v) for v in (window,operation,kind)) or not counter(amount) or amount == 0:
            return "HOLD:INVALID_BUDGET_REQUEST"
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT kind,amount FROM ops_fuel_receipts_v1 WHERE id=? AND operation=?",
                                  (window,operation)).fetchone()
            if row:
                return "REPLAY" if row == (kind,amount) else "HOLD:CONFLICT"
            changed = self.db.execute("""UPDATE ops_fuel_windows_v1 SET used=used+?
                                          WHERE id=? AND kind=? AND cap-used>=?""",
                                      (amount,window,kind,amount)).rowcount
            if not changed:
                return "HOLD:UNAVAILABLE_BUDGET"
            self.db.execute("INSERT INTO ops_fuel_receipts_v1 VALUES (?,?,?,?)",
                            (window,operation,kind,amount))
        return "RESERVED"
