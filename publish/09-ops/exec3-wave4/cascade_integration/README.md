# A one-device measured-profile handoff

The module combines the wave-3 `engine_budget.evaluate` check with the **original**
`publish/04-cascade/cascade-exec3/budget.py` atomic reservation. Run with both
module directories on PYTHONPATH; do not copy/fork the budget. This is an
opt-in library, not installed on K1. The opt-out result must not be interpreted
as an authorization; legacy policy is owned separately by the existing caller.

Host memory is only checked against a measured snapshot here. The result
`GPU_RESERVATION_ONLY` is not a host reservation or dispatch permission. The
existing scheduler needs its own authoritative host resource coordination; it
must also confirm stopped work before releasing the legacy GPU lease. Multi-GPU
placement is rejected instead of splitting it into unrelated leases.

Local:
`PYTHONPATH=<wave3/cascade006>:<repo/publish/04-cascade/cascade-exec3> python3 -B -m unittest -v test_schedule_checked`.

K1 measurement, whole-lived mixed workload, host scheduler, and live switch
remain NOT_RUN.
