# NOX v12.9 coder fastlane — canonical coding roles, no duplicate models

Source/command published to the existing public ops-activate branch.
Use K1 native poller control/slot607.cmd to attempt activation.
Never place private OwnerPort code, secrets, TaskPackets, S03 or COMBANK data here.

Source identities:
- MOD-004: primary Qwen3-Coder-30B-A3B, historical 127.0.0.1:8813.
- MOD-029: small fallback bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF
  Q4_K_M, SHA256 f530705d447660a4336c329981af164b471b60b974b1d808d57e8ec9fe23b239.
- CODER-01/02/03 = SCOUT/FORGE/JUDGE.
- ROL-037/038/039/040 and existing universal AUTO-01..15 preserved.
- No extra role, queue, production task issuer or replica of MOD-004 weights.

The older brain_boot.py only scans 8090..8200, missing 8813 and 8832.
This release extends the *source candidate* to scan 8813,8832,8833.
It does NOT overwrite unknown live brain_boot.py or restart NOX.

Physical K1 activation:
1. Check exact source blob through the existing poller.
2. Validate real ID/model-map identity; read /v1/models on 8813,8832,8833.
3. Prefer resident MOD-004 if exact coder identity is found. Registry alone
   is not inference proof; limited POST requires approved trusted STOP owner.
4. If no live coder, reuse exact-hash MOD-029 file. If absent, download only
   if measured free disk>=8GiB and RAM>=2GiB, absent STOP markers and no
   conflicting download lock. Pin SHA, stream with size cap and reserve floor.
5. If fallback is pinned on disk, an optional *unprivileged* CPU llama-server
   can be installed via a new exact Supervisor config on port 8833, only if
   approved native owner shows STOP-clear, chat idle and resource budget,
   binary and service account are already present.
6. No unknown service restart, global Supervisor update, host reboot,
   model deletion, S03/COMBANK write, or force-start of protected G4.

K1 exact reports:
- /workspace/nox/control_reports/slot607.txt
- /workspace/nox/control_reports/nox_coder_fastlane_v12_9.json

An HTTP 200 /v1/models is a registry observation, not model generation.
A POST response proves a small model response only, not autonomous coding,
independent review, successful patch application, or COMBANK acceptance.
To enable real coding, the incumbent owner still must bind a READY TaskPacket
to a model-backed handler with sandbox, review, and COMBANK readback.
