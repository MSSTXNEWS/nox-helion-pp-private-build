# Selfwork staging contracts

Local test: `cd publish/08-tests/selfwork-exec3 && python3 -B -m unittest -v test_contracts` (6 tests). No K1 release, network work, second queue, or automatic execution. No Drive source content is in this package.

| Task | Staged scope |
|---|---|
| SRV-SELFWORK-001-V4-01 | Partial: stable run ID and legal state transitions; existing state writer and lease recovery not integrated. |
| SRV-SELFWORK-013-V4-01 | Partial: exact-SHA and independent behavioral evidence gate for lessons; no integration into current KOMBANK writer. |
| SRV-SELFWORK-014-V4-01 | Partial: allowlisted solver view; no isolated live verifier or benchmark claim. |
| SRV-SELFWORK-015-V4-01 | Partial: deterministic packet schema and drift/tamper detection; no live Drive ingestion yet. |
| SRV-SELFWORK-019-V4-01 | Partial: strict profile shortlist with reasons; full catalog and live model evidence not loaded. |

Remaining base task IDs, including benchmarks, are NOT_RUN until a real handler and environment are available. See inventory.json.

Evidence IDs here are structural, not authorization. The current authenticated trusted writer must validate receipt origin before saving a lesson and atomically compare the expected previous state before transition. Relative paths in scope are not a filesystem sandbox; the execution layer must enforce them with containment and symlink protections. Runtime integration is explicitly pending.
