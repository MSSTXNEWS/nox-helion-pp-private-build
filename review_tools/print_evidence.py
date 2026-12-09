"""Read-only evidence checks. No process, queue, network, or filesystem I/O.

Inputs must already come from independently authenticated sources. A match
does not authorize restart, dispatch, migration, or acceptance.
"""
import hashlib
import hmac
import json
import re

HEX = re.compile(r"[a-f0-9]{64}")
NAME = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
STATES = "STOPPED|STARTING|RUNNING|BACKOFF|STOPPING|EXITED|FATAL|UNKNOWN"
ROW = re.compile(r"([A-Za-z0-9_.:-]{1,128})\s+(" + STATES + r")(?:\s+(.*))?")
PID = re.compile(r"pid ([1-9][0-9]{0,9}),\s+uptime\s+\S.*")
ID = ("task_id", "revision", "run_id", "attempt_id", "fence", "owner_epoch", "stop_epoch")

def _num(v):
    return type(v) is int and 0 <= v < 2**63

def _name(v):
    return type(v) is str and NAME.fullmatch(v) is not None

def _hash(v):
    return type(v) is str and HEX.fullmatch(v) is not None

def cursor_prefix(snapshot, checkpoint):
    if type(snapshot) is not bytes or type(checkpoint) is not dict:
        return False
    offset, digest = checkpoint.get("offset"), checkpoint.get("prefix_sha256")
    return (_num(offset) and offset <= len(snapshot) and _hash(digest)
            and (offset == 0 or snapshot[offset - 1] == 10)
            and hmac.compare_digest(hashlib.sha256(memoryview(snapshot)[:offset]).hexdigest(), digest))

def _identity(d):
    if type(d) is not dict:
        return None
    t, rev, run, attempt, fence, owner, stop = (d.get(k) for k in ID)
    if not (_name(t) and _hash(rev) and _name(run) and _name(attempt)
            and _num(fence) and fence > 0 and _num(owner) and owner > 0 and _num(stop)):
        return None
    return (t, rev, run, attempt, fence, owner, stop)

def owner_receipt_matches(expected, observed):
    left = _identity(expected)
    return (left is not None and left == _identity(observed)
            and _name(expected.get("owner_id")) and _name(observed.get("owner_id"))
            and expected["owner_id"] == observed["owner_id"])

def historical_effect_matches(original, separately_verified):
    """Receipt already verified by caller; filename-only ACK is insufficient."""
    exact = _identity(original)
    if exact is None or exact != _identity(separately_verified):
        return False
    return separately_verified.get("disposition") == "APPLIED" and all(
        _hash(original.get(k)) and _hash(separately_verified.get(k))
        and hmac.compare_digest(original[k], separately_verified[k])
        for k in ("row_sha256", "effect_sha256"))

def acceptance_matches(artifact, attempt, effect, review, store, memory):
    exact = _identity(attempt)
    rows = (effect, review, store, memory)
    if type(artifact) is not bytes or not artifact or exact is None or any(
        _identity(r) != exact for r in rows):
        return False
    actor, reviewer = attempt.get("executor_id"), review.get("reviewer_id")
    if not (_name(actor) and _name(reviewer)) or actor == reviewer:
        return False
    if tuple(r.get("status") for r in rows) != ("VERIFIED", "ACCEPT", "ACCEPTED", "REPLAYED"):
        return False
    artifact_sha = hashlib.sha256(artifact).hexdigest()
    if any(not _hash(r.get("artifact_sha256")) or not hmac.compare_digest(r["artifact_sha256"], artifact_sha) for r in rows):
        return False
    signed_body = {k: review[k] for k in (*ID, "reviewer_id", "status", "artifact_sha256")}
    review_sha = hashlib.sha256(json.dumps(signed_body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest()
    receipt = store.get("receipt_id")
    return (_name(receipt) and memory.get("store_receipt_id") == receipt
            and all(_hash(r.get("review_sha256")) and hmac.compare_digest(r["review_sha256"], review_sha)
                    for r in (store, memory)))

def supervisor_matches(samples, required):
    """Two (rc, stdout, stderr) observations with exact required name/PID map."""
    if type(samples) is not tuple or len(samples) != 2 or type(required) is not dict or not required:
        return False
    if not all(_name(n) and _num(p) and p > 1 for n, p in required.items()):
        return False
    for sample in samples:
        if type(sample) is not tuple or len(sample) != 3:
            return False
        rc, output, err = sample
        if type(rc) is not int or rc not in (0, 3) or type(output) is not str or len(output) > 262144 or type(err) is not str or err.strip():
            return False
        rows, running = {}, {}
        for line in output.splitlines():
            if not line.strip():
                continue
            row = ROW.fullmatch(line.strip())
            if row is None or row[1] in rows:
                return False
            rows[row[1]] = row[2]
            if row[2] == "RUNNING":
                pid = PID.fullmatch(row[3] or "")
                if not pid or int(pid[1]) <= 1:
                    return False
                running[row[1]] = int(pid[1])
        if not rows or (rc == 0) != (len(running) == len(rows)):
            return False
        if any(running.get(n) != p for n, p in required.items()):
            return False
    return True

def idle_resource_snapshot(row, now_ns, generation, ram_floor_bytes, vram_floor_mib):
    """Only snapshots through observed_ns; owner must still recheck atomically."""
    if type(row) is not tuple or len(row) != 8 or not all(
        _num(v) for v in (*row, now_ns, generation, ram_floor_bytes, vram_floor_mib)
    ):
        return False
    gen, observed, idle_since, foreground, leases, stop, ram, vram = row
    return (gen == generation > 0 and 0 < idle_since <= observed <= now_ns
            and now_ns - observed <= 2_000_000_000 and observed - idle_since >= 60_000_000_000
            and foreground == leases == stop == 0
            and ram >= ram_floor_bytes > 0 and vram >= vram_floor_mib > 0)

def selftest():
    abc = hashlib.sha256(b"a\n").hexdigest()
    assert cursor_prefix(b"a\npartial", {"offset": 2, "prefix_sha256": abc})
    assert not cursor_prefix(b"a\n", {"offset": True, "prefix_sha256": abc})
    assert not cursor_prefix(b"a\n", {"offset": 1, "prefix_sha256": abc})
    x = dict(task_id="task1", revision=abc, run_id="run1", attempt_id="trial1",
             fence=1, owner_epoch=2, stop_epoch=0, owner_id="owner1", executor_id="worker1")
    assert owner_receipt_matches(x, dict(x))
    assert not owner_receipt_matches(x, dict(x, owner_epoch=True))
    h = dict(x, row_sha256=abc, effect_sha256=abc)
    assert historical_effect_matches(h, dict(h, disposition="APPLIED"))
    assert not historical_effect_matches(h, dict(h, disposition="APPLIED", attempt_id="trial2"))
    r = dict(x, artifact_sha256=abc, reviewer_id="reviewer1", status="ACCEPT")
    sha = hashlib.sha256(json.dumps({k:r[k] for k in (*ID,"reviewer_id","status","artifact_sha256")},
                                    sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()
    e = dict(r, status="VERIFIED")
    b = dict(r, status="ACCEPTED", receipt_id="receipt1", review_sha256=sha)
    m = dict(r, status="REPLAYED", store_receipt_id="receipt1", review_sha256=sha)
    assert acceptance_matches(b"a\n", x, e, r, b, m)
    assert not acceptance_matches(b"changed", x, e, r, b, m)
    assert not acceptance_matches(b"a\n", x, e, r, b, dict(m, store_receipt_id="other"))
    active = "example RUNNING pid 42, uptime 0:00:11\n"
    mixed = (3, active + "optional STOPPED\n", "")
    assert supervisor_matches((mixed, (0, active, "")), {"example": 42})
    assert not supervisor_matches((mixed, (0, active.replace("42", "43"), "")), {"example": 42})
    assert not supervisor_matches((mixed, (0, active, "refused connection")), {"example": 42})
    ns = 1_000_000_000
    row = (1, 61*ns, ns, 0, 0, 0, 10*2**30, 3072)
    assert idle_resource_snapshot(row, 62*ns, 1, 10*2**30, 3072)
    assert not idle_resource_snapshot(row, 64*ns, 1, 10*2**30, 3072)
    assert not idle_resource_snapshot(row, 62*ns, 2, 10*2**30, 3072)
    assert not idle_resource_snapshot((1, 61*ns, ns+1, *row[3:]), 62*ns, 1, 10*2**30, 3072)
    print("17 read-only evidence checks passed")

if __name__ == "__main__":
    selftest()
