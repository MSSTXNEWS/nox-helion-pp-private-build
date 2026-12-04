# Read-only Selfwork queue adapter

Run `python3 -B staging_snapshot.py < local-snapshot.json` in the same folder as contracts.py. The input is an object containing `row` (the legacy queue row, before norm discards metadata), `contract` (task_id, canon_id, source_file_id, source_revision or export_sha256, base_commit, expected, failure_example, acceptance_ids, tools), and optional `previous_packet` from an earlier output for the same task. The result is a PROPOSED immutable-by-hash snapshot, a restricted solver view and NEW, UNCHANGED or DRIFT. Conflicting aliases are rejected rather than silently picked. Malformed input exits 2 and reports BLOCKED. Input is stdin; output is stdout. No writes or execution take place. Never send the full packet to a solver; use solver_view.

Run `python3 -B -m unittest -v test_contracts test_staging_snapshot` for the nine automated tests.

This implements a dry-run adapter for SRV-SELFWORK-015-V4-01 and projection for SRV-SELFWORK-014-V4-01. It is not wired into the live queue, Drive or execution service. Production needs a trusted source binder, an atomic writer and independent verification of evidence origin.
