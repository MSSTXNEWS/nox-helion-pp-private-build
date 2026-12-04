# NOX GPU admission shadow

The adapter reads the real NOX topology contract (`NOX_TOPOLOGY` or `$NOX_ROOT/state/nox_topology.json`) and fresh per-device NVIDIA measurements. It uses `Budget` only in an isolated in-memory simulation. It never writes state, enqueues, calls models, or dispatches work. Always supply the GPU UUID used by the target runtime and the incremental total runtime footprint in MiB, including KV and scratch; topology `vram_gb` is only a model-size estimate. `WOULD_FIT` is snapshot-only and not a grant. `HOLD` returns code 2 and no false GPU admission. This does not confirm any K1 workload, shared live ledger, or budget result.

Fixture test: `python3 -B test_shadow_admission.py`. On the target, run the CLI only as an explicitly approved local measurement: `python3 -B shadow_admission.py --advisor NAME --gpu-uuid UUID --required-mib INTEGER` (replace placeholders using the tested runtime profile). If the UUID-to-runtime binding or measured footprint is unknown, do not treat the CLI as a live check.

NVIDIA reference: https://docs.nvidia.com/deploy/nvidia-smi/
