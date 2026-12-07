# NOX AUTO15 v12.8 — guarded physical production worker fleet

Release channel: public GitHub ops-activate → existing K1 control poller → slot606.
This repo is public. Do not place native OwnerPort, tokens, private task content,
S03, COMBANK or user records here.

## What this installs
- 15 distinct supervised OS processes nox_auto15_exec_01..15.
- One read-only management monitor nox_auto15_exec_monitor.
- Exact pinned source at /opt/nox-auto15-native-v12-8/megafleet.py.
- Worker heartbeats, process/PID verification, resource admission, native
  owner adapter binding, crash-safe claim journals, explicit HOLD reasons.
- No second task queue. No model downloads, training, sudo escalation,
  host reboot, deletion, or unapproved restart of incumbent NOX services.

## What it does not claim
- PID count is NOT active TaskID count or completed/accepted tasks.
- The worker loops may remain in HOLD_NATIVE_OWNER_CAPABILITIES until the
  incumbent trusted owner implements exactly the required adapter contract.
- The monitor reports local progress, not independent COMBANK acceptance.
- Supervisor autostart is not proof that supervisord itself starts after host
  reboot or that the Vast.ai container storage survives recreation.

## Native owner contract (not supplied in this public release)
The trusted incumbent adapter must already exist at:
  /workspace/nox/ops/nox_native_owner_port_v12.py
Approved pinned binding:
  /workspace/nox/state/nox_owner_auto15_binding.json
Snapshot schema nox.owner-auto15.v12 must expose owner/queue/STOP epochs,
owner capabilities, live resource and chat measurements, active leases, and
health flags. Required capabilities are exact_select, exact_claim,
idempotent_claim, effect_reconciliation, exact_combank_readback, stop_epoch_fence.
Methods:
  read_attested_snapshot()
  select_ready_task_exact(slot_id,owner_epoch,stop_epoch,queue_revision,
                          resource_class)
  claim_and_start_exact(task_id,task_revision,packet_sha256,
                        resource_permit_sha256,slot_id,
                        expected_queue_revision,owner_epoch,stop_epoch,
                        idempotency_key,max_cpu_pct,max_gpu_pct,resource_class)
  lookup_attempt_exact(idempotency_key)
  read_exact_task_outcome(task_id,revision,run_id,attempt_id,fence,
                          owner_epoch,stop_epoch)
The OwnerPort must atomically validate the selected immutable TaskPacket and
resource permit, issue native lease/fence, execute through its current worker,
check STOP before effects, and read authoritative independent COMBANK acceptance.
No contract compatibility => HOLD, not automatic fallback.

## Exact receipts on K1
  /workspace/nox/control_reports/slot606.txt
  /workspace/nox/control_reports/nox_auto15_native_megaboot_v12_8.json
  /workspace/nox/control_reports/nox_auto15_native_fleet_v12_8.json
  /workspace/nox/state/nox_auto15_native_v12_8/management_status.json
  /workspace/nox/state/nox_auto15_native_v12_8/worker_01..15.json
  /workspace/nox/state/nox_auto15_native_v12_8/claim_01..15.json

## Acceptance
A) 15 unique PIDs with fresh OS /proc identity and heartbeat.
B) 15 unique, genuine, concurrently active native task leases with real
   progress evidenced independently (not provided by the PID monitor alone).
C) Independent reviewer and COMBANK acceptance for each completed TaskID.
D) Proved survival of crashes, STOP, lease fencing and host startup.
No false PASS. Treat unknown effect as HOLD_UNKNOWN; do not retry blind.

Deployment is idempotent for exact pinned source and config. A differing
existing config/source is HOLD, never overwritten. Only newly created
Supervisor programs are started; running incumbent processes are untouched.
No test suites or host reboot are performed by slot606.
