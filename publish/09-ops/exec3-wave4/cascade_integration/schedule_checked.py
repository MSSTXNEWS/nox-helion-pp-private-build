"""Optional measured-profile gate for the existing NOX cascade Budget.

Advisory: it does not reserve host RAM, dispatch, or admit any workload.
The existing scheduler still owns GPU leases, host reservations and STOP.
"""
import math
import re
from typing import NamedTuple

from budget import Budget, Lease
from engine_budget import evaluate

MiB = 1 << 20
_GPU = re.compile(r"GPU-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z", re.I)


class Decision(NamedTuple):
    status: str
    reason: str
    gpu_lease: Lease | None = None


def reserve_checked(profile, sample, *, broker, deadline, enabled=False, cap_mib=None):
    """Call the existing broker once, and only for the checked single device.

    `sample` is trusted host data accepted by engine_budget.evaluate. Its wall
    timestamp is checked there; the broker deadline is separately monotonic.
    The existing broker's safety margin remains in effect even if the engine
    profile already includes a reserve. Never fall back to another device,
    generic free-memory arithmetic, or an unchecked reservation on failure.
    """
    if enabled is not True:
        return Decision("NOT_RUN", "measured_gate_disabled")
    if not isinstance(broker, Budget):
        return Decision("HOLD", "existing_budget_required")
    if (type(deadline) not in (int, float) or not 0 <= deadline <= 1e15
            or not math.isfinite(deadline) or
            (cap_mib is not None and (type(cap_mib) is not int or cap_mib <= 0))):
        return Decision("HOLD", "invalid_broker_limits")
    if type(sample) is not dict:
        return Decision("HOLD", "trusted_measurement_required")
    placement = sample.get("gpu_ids")
    if (type(placement) is not tuple or len(placement) != 1
            or type(placement[0]) is not str or _GPU.fullmatch(placement[0]) is None):
        return Decision("HOLD", "expected_one_pinned_gpu")
    try:
        # The API's test clocks/freshness overrides are intentionally not
        # accepted by this wiring. The gate uses its own defaults/time.
        if set(sample) & {"now", "max_profile_age", "max_sample_age"}:
            return Decision("HOLD", "invalid_measurement_contract")
        assessment = evaluate(profile, **sample)
    except (TypeError, ValueError, OverflowError):
        return Decision("HOLD", "invalid_measurement_contract")
    if assessment["status"] != "ELIGIBLE_FOR_BROKER":
        return Decision("HOLD", assessment["reason"])
    device = placement[0]
    need = assessment["required_bytes"][device]
    if need <= 0:
        return Decision("HOLD", "no_measured_gpu_footprint")
    # shadow_admission.parse_devices lowercases driver UUIDs for Budget.Device.
    requested_mib = (need + MiB - 1) // MiB
    lease = broker.reserve(requested_mib, deadline=deadline,
                           eligible=[device.lower()], cap_mib=cap_mib)
    if lease is None:
        return Decision("HOLD", "existing_broker_denied")
    return Decision("GPU_RESERVATION_ONLY", "host_admission_not_granted", lease)
