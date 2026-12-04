# SRV-CASCADE-006-V4-01 · Engine memory preflight

Candidate for the existing resource broker; no admission, queue, memory
allocation, process push, device probe or production wiring. Call `evaluate`
between a trusted measurement adapter and the existing broker. Its
`ELIGIBLE_FOR_BROKER` is never a grant. The existing broker must re-observe and
reserve atomically before dispatching.

A profile identifies exact engine build/model/dtype/placement, measured stage
(prefill, decode, audio, vision, or expert switch), a specific measured scenario
(cold, warm, eviction or mixed workload), and number of slots. Profile byte
vectors give *incremental* costs against the sampled resident baseline. Any
non-applicable cost has an explicit verified zero. Use disjoint component
measurements to avoid double accounting. For each host or device pool the
candidate takes max(component sum, simultaneous measured incremental peak) and
then adds explicit reserve. Host is physical RAM availability constrained by
every cgroup ancestor; swap and SSD are never added. GPU pools stay separate.

Covered by synthetic tests: missing/stale measurement or mismatched profile,
required weights and peripheral costs, per-slot KV/SSM/MTP, ancestor RAM
ceiling, no double count of peak, no pooled GPU admission. The K1 residency
table, actual peaks/copy/page-fault measurements, interactive starvation test,
optional downshift policy, and live broker wiring remain NOT_RUN. The candidate
does not assert that engine estimates are measurements or that a successful
fixture is a release receipt.

Test: `python3 -B -m unittest -v test_engine_budget`.
