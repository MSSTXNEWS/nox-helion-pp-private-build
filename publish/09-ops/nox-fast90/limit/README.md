# Measured NOX coding parallelism

This file is a policy library; it starts no tests/agents, installs no runtime,
and consumes measurements only after host/test-runner trust is established.
Give `derive` the exact expected installed profile, including host quota,
engine revision, and job mix. No input from model output or GitHub comments.

For each of (coding writer, isolated CPU test), obtain a fresh 5-minute
sustained record for every level 1..N and evidence that N+1 did not sustain the
configured chat latency/memory reserve and operation correctness. An actual
scheduler-enforced hard limit may instead terminate a series; never infer or
invent a hard limit to cover missing data. At each row, reach requested
concurrency with enough queued work and measure at least 3 concurrent chat
responses. Include a separate mixed run at exactly the two 90% scaled limits.
Use each reported cap separately, computed by integer flooring. No data,
expired data, mismatched install, or zero writer cap means HOLD. The duplicate
row policy uses the conservative result until the earlier adverse row expires.

The existing writer scheduler must acquire/own its writer and host reservation
and recheck chat/counters in its atomic admission path. The helper is an
eligibility calculation, not a second store. For GPU-backed work, the existing
Budget lease is still mandatory on the exact selected device, in addition to
writer and host admission. Release it via the existing worker lifecycle only
after actual stop is confirmed.

Offline test (no K1 credentials/data):
```sh
PYTHONPATH=<repo/cascade-exec3> python3 -B -m unittest -v test_capacity_limit
```
