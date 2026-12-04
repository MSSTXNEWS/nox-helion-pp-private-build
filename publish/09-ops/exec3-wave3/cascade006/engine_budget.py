"""SRV-CASCADE-006-V4-01: measured budget preflight; the existing broker owns admission."""
from dataclasses import dataclass
import math
from pathlib import PurePosixPath
import time

# Zero is an explicit measured/verified absence, never an omitted measurement.
FIXED = ("weights", "host_copy", "page_cache", "pinned", "transfer_scratch",
         "ple", "projector", "codec")
PER_SLOT = ("kv", "ssm", "mtp")
STAGES = {"prefill", "decode", "audio", "vision", "expert_switch"}
MAX_BYTES = 1 << 60


@dataclass(frozen=True)
class HostLimit:
    path: str
    current: int
    maximum: int | None  # None only for observed cgroup "max", not unknown


@dataclass(frozen=True)
class GPU:
    total: int
    free: int


@dataclass(frozen=True)
class Profile:
    identity: str  # exact build + model/placement/dtype/config revision from trusted adapter
    stage: str
    measurement: str  # exact cold/warm/eviction scenario revision
    measured_at: float
    slots: int
    placement: tuple
    components: dict
    slot_components: tuple
    incremental_peak: dict  # simultaneous host footprint and per-device increments
    reserve: dict


def _bytes(value):
    return type(value) is int and 0 <= value <= MAX_BYTES


def _now(value):
    return type(value) in (float, int) and 0 <= value <= 1e15 and math.isfinite(value)


def evaluate(profile, *, identity, stage, measurement, slots, gpu_ids, gpus,
             host_available, cgroups, ancestor_paths, observed_at, now=None,
             max_profile_age=3600, max_sample_age=5):
    """Return HOLD or ELIGIBLE_FOR_BROKER for a single explicit placement.

    Resource amounts are bytes; each estimate is incremental over the observed
    baseline, which already includes resident/external usage. Host availability
    is physical memory without swap; read every actual ancestor memory limit.
    The trusted caller supplies the real cgroup paths and measured snapshot.
    Device IDs must match the runtime's pinned placement; no pool summation.
    A positive result is advisory and never reserves memory or starts work.
    """
    def hold(reason, **details):
        return {"status": "HOLD", "reason": reason, "granted": False, **details}

    now = time.time() if now is None else now
    if not (_now(now) and _now(observed_at) and _now(max_sample_age)
            and max_sample_age and 0 <= now-observed_at <= max_sample_age):
        return hold("STALE_OR_UNKNOWN_SAMPLE")
    if (not isinstance(profile, Profile) or type(identity) is not str or not identity
            or type(measurement) is not str or not measurement or type(stage) is not str
            or stage not in STAGES or type(slots) is not int or not 1 <= slots <= 128
            or type(gpu_ids) is not tuple or len(gpu_ids) > 16
            or not all(type(k) is str and k.startswith("GPU-") for k in gpu_ids)
            or len(set(gpu_ids)) != len(gpu_ids)
            or (profile.identity, profile.stage, profile.measurement, profile.slots, profile.placement)
               != (identity, stage, measurement, slots, gpu_ids)):
        return hold("PROFILE_MISMATCH")
    if not (_now(profile.measured_at) and _now(max_profile_age) and max_profile_age
            and 0 <= now-profile.measured_at <= max_profile_age):
        return hold("STALE_OR_UNKNOWN_PROFILE")
    pools = {"host", *gpu_ids}

    def vector(v):
        return type(v) is dict and v.keys() == pools and all(_bytes(n) for n in v.values())

    def categories(v, kinds):
        return type(v) is dict and v.keys() == set(kinds) and all(vector(z) for z in v.values())

    if not (categories(profile.components, FIXED) and type(profile.slot_components) is tuple
            and len(profile.slot_components) == slots
            and all(categories(v, PER_SLOT) for v in profile.slot_components)
            and vector(profile.incremental_peak) and vector(profile.reserve)):
        return hold("MISSING_OR_INVALID_MEASUREMENT")
    if (not _bytes(host_available) or type(gpus) is not dict or type(cgroups) is not tuple
            or type(ancestor_paths) is not tuple or not ancestor_paths
            or not all(type(p) is str and p.startswith("/") for p in ancestor_paths)
            or len(set(ancestor_paths)) != len(ancestor_paths)
            or not all(isinstance(c, HostLimit) for c in cgroups)
            or tuple(c.path for c in cgroups) != ancestor_paths):
        return hold("INCOMPLETE_HOST_OR_CGROUP_SAMPLE")
    first = PurePosixPath(ancestor_paths[0])
    if (str(first) != ancestor_paths[0] or ".." in first.parts
            or tuple(map(str, (first, *first.parents))) != ancestor_paths):
        return hold("INCOMPLETE_HOST_OR_CGROUP_SAMPLE")
    host = host_available
    for limit in cgroups:
        if not _bytes(limit.current) or (limit.maximum is not None and not _bytes(limit.maximum)):
            return hold("INCOMPLETE_HOST_OR_CGROUP_SAMPLE")
        if limit.maximum is not None:
            host = min(host, max(0, limit.maximum-limit.current))
    free = {"host": host}
    for dev in gpu_ids:
        d = gpus.get(dev)
        if not isinstance(d, GPU) or not _bytes(d.total) or not _bytes(d.free) or not 0 <= d.free <= d.total or not d.total:
            return hold("DEVICE_SAMPLE_MISSING_OR_INVALID")
        free[dev] = d.free
    breakdown = tuple(profile.components.values()) + tuple(
        v for per_slot in profile.slot_components for v in per_slot.values())
    needs = {k: max(sum(b[k] for b in breakdown), profile.incremental_peak[k])
             + profile.reserve[k] for k in sorted(pools)}
    insufficient = [k for k in needs if needs[k] > free[k]]
    if insufficient:
        return hold("INSUFFICIENT_POOL_HEADROOM", insufficient=insufficient,
                    required_bytes=needs, free_bytes=free)
    return {"status": "ELIGIBLE_FOR_BROKER", "granted": False,
            "required_bytes": needs, "free_bytes": free, "measurement": measurement}
