"""Conservative offline calibration of NOX writer and CPU-test concurrency.

Consume only measurements from the host's trusted staging runner. Model text,
plan prose, machine CPU/GPU counts and old receipts are not capability data.
No worker, probe, scheduler, download, subprocess or live change is performed.
"""
from dataclasses import dataclass
import time

MIN_SECONDS = 300
MAX_AGE = 3600
MAX_LEVEL = 512
_FIELDS = {"profile", "writers", "cpu_tests", "started_at", "finished_at",
           "offered_writers", "offered_cpu_tests", "reached_writers",
           "reached_cpu_tests", "chat_samples", "chat_p95_ms",
           "chat_headroom_mib", "oom", "failed_jobs"}


def _int(value, minimum=0, maximum=1 << 60):
    return type(value) is int and minimum <= value <= maximum


@dataclass(frozen=True)
class Plan:
    status: str
    reason: str
    profile: str
    measured_writers: int
    measured_cpu_tests: int
    writer_cap: int
    cpu_test_cap: int
    generated_at: int
    valid_until: int


def derive(observations, *, expected_profile, chat_reserve_mib, chat_p95_limit_ms,
           hard_writer_max=None, hard_cpu_max=None, now=None):
    """Require the tested range 1..N and saturated failing N+1 or hard ceiling.

    A hard ceiling is optional and may only be supplied if already enforced by
    the existing host scheduler, not picked to make an incomplete run pass.
    For independent maxima use rows (writers,0) and (0,cpu_tests). Also require
    a fresh run of the exact 90%-scaled pair: two safe maxima in isolation do
    not establish that their simultaneous combination can protect the chat.
    """
    now = int(time.time()) if now is None else now
    def hold(reason):
        return Plan("HOLD", reason, expected_profile, 0, 0, 0, 0, now, now)
    if (type(expected_profile) is not str or not expected_profile or not _int(now, 1)
            or not _int(chat_reserve_mib, 1) or not _int(chat_p95_limit_ms, 1)
            or any(v is not None and not _int(v, 0, MAX_LEVEL)
                   for v in (hard_writer_max, hard_cpu_max))
            or type(observations) not in (list, tuple) or len(observations) > 4096):
        return hold("invalid_calibration_inputs")
    rows = {}
    for row in observations:
        if type(row) is not dict or row.keys() != _FIELDS:
            return hold("invalid_observation_schema")
        if row["profile"] != expected_profile:
            continue
        w, c = row["writers"], row["cpu_tests"]
        if (not _int(w, maximum=MAX_LEVEL) or not _int(c, maximum=MAX_LEVEL)
                or not all(_int(row[k]) for k in _FIELDS - {"profile", "oom"})
                or type(row["oom"]) is not bool):
            return hold("invalid_observation_values")
        start, end = row["started_at"], row["finished_at"]
        if not (0 <= now-end <= MAX_AGE and end-start >= MIN_SECONDS):
            continue
        if not (row["offered_writers"] >= w == row["reached_writers"]
                and row["offered_cpu_tests"] >= c == row["reached_cpu_tests"]
                and row["chat_samples"] >= 3 and row["chat_p95_ms"] > 0):
            continue
        passed = (not row["oom"] and row["failed_jobs"] == 0
                  and row["chat_headroom_mib"] >= chat_reserve_mib
                  and row["chat_p95_ms"] <= chat_p95_limit_ms)
        # Any contradictory fresh evidence at the same level blocks that
        # level. Expire this decision when its oldest evidence expires.
        before = rows.get((w,c))
        rows[(w,c)] = (passed, end) if before is None else (
            passed and before[0], min(end, before[1]))

    def bound(writer, hard):
        def row(n):
            return rows.get((n,0) if writer else (0,n))
        limit = hard if hard is not None else MAX_LEVEL-1
        used = []
        n = 0
        while n < limit:
            point = row(n+1)
            if point is None or not point[0]:
                break
            used.append(point[1])
            n += 1
        if hard is None or n != hard:
            blocker = row(n+1)
            if blocker is None or blocker[0]:
                return None, []
            used.append(blocker[1])
        # Do not claim a maximum if a saturated higher level also passed.
        highest = hard if hard is not None and n == hard else MAX_LEVEL
        if any((row(q) or (False,0))[0] for q in range(n+1, highest+1)):
            return None, []
        return n, used

    writers, we = bound(True, hard_writer_max)
    cpu_tests, ce = bound(False, hard_cpu_max)
    if writers is None or cpu_tests is None:
        return hold("measured_maximum_not_proven")
    wc, cc = (9*writers)//10, (9*cpu_tests)//10
    if wc == 0:
        return hold("measured_writer_cap_is_zero")
    paired = rows.get((wc, cc))
    if paired is None or not paired[0]:
        return hold("measured_mixed_pair_not_proven")
    until = min([paired[1], *we, *ce]) + MAX_AGE
    return Plan("READY", "measured_and_chat_reserve_verified", expected_profile,
                writers, cpu_tests, wc, cc, now, until)


def writer_decision(plan, *, enabled=False, active_writers, active_cpu_tests,
                    chat_active, host_reserved, now=None):
    """Evaluate inside the host's existing atomic writer scheduling gate.

    Does not claim a writer slot, CPU slot, host resource or GPU lease.
    Recheck chat after taking an actual authoritative host reservation.
    """
    if enabled is not True:
        return "NOT_RUN"
    now = int(time.time()) if now is None else now
    if (not isinstance(plan, Plan) or plan.status != "READY" or not _int(now, 1)
            or not _int(plan.writer_cap, 1, MAX_LEVEL) or not _int(plan.cpu_test_cap, maximum=MAX_LEVEL)
            or not _int(plan.generated_at, 1) or not _int(plan.valid_until, 1)
            or not plan.generated_at <= now <= plan.valid_until
            or not _int(active_writers) or not _int(active_cpu_tests)
            or chat_active is not False or host_reserved is not True
            or active_writers >= plan.writer_cap or active_cpu_tests > plan.cpu_test_cap):
        return "HOLD"
    return "ELIGIBLE_FOR_EXISTING_BROKER"


def reserve_writer_gpu(decision, *, budget, need_mib, gpu, deadline, cap_mib=None):
    """Optional second hard gate via the existing atomic GPU Budget.

    A lease is not a host writer grant. Call only while already holding the
    existing writer admission slot, and only for GPU-backed writer jobs.
    """
    if (decision != "ELIGIBLE_FOR_EXISTING_BROKER" or not _int(need_mib, 1)
            or type(gpu) is not str or not gpu.startswith("gpu-")
            or type(deadline) not in (int,float) or not 0 <= deadline <= 1e15
            or (cap_mib is not None and not _int(cap_mib, 1))):
        return None
    from budget import Budget
    if not isinstance(budget, Budget):
        return None
    return budget.reserve(need_mib, deadline=deadline, eligible=(gpu,), cap_mib=cap_mib)
