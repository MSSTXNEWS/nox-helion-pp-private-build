# K1 read-only capacity and coder metadata

Capacity only (no model contact): `python3 -B capacity_inventory.py --volume /workspace/nox`.

Optional metadata probe, only once the owner-approved dedicated numeric-loopback coder endpoint and exact reported alias are known: add `--topology /workspace/nox/state/nox_topology.json --approved-coder-port PORT --approved-coder-alias EXACT_ALIAS`. No discovery, scans, fallbacks, swaps, model loading or inference. A fresh topology must map the exact alias to a dedicated direct resident coder service; only then issue two bounded GETs on that exact local endpoint. READY_METADATA_ONLY is not inference performance, model residency independence, or admission permission. Capacity is point-in-time in the process-visible hierarchy; GPUs are visible devices only. Cgroup CPU minimum is in cores; cgroup memory minimum/headroom, meminfo, and volume are in bytes; GPU values are in MiB. No paths, model inventory payloads, GPU identifiers, or raw logs are printed. Admission remains NOT_RUN.

Run local fixtures: `python3 -B -m unittest -v test_capacity_inventory`. These make no network calls or production modifications. The checked-in model catalog and topology defaults are not live K1 measurements.
