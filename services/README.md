# NOX services v1 (20261218)
7 services: nox_selfheal, nox_advisor_scan, nox_selfimprove, nox_life, nox_swap, nox_absorb, nox_bus (adapters from accel/).
Install: `bash /workspace/nox/services/bootstrap.sh [--dry-run|--apply|--rollback]` (default dry-run; idempotent).
Each: code nox_svc/<name>.py, supervisor conf nox_svc_<name>, healthcheck `python -m nox_svc.<name> --health` (heartbeat state/selfheal/hb_*.json), log logs/nox_svc_<name>.log,
rollback `--rollback`, STOP file => services idle, removal => resume. Journal: state/selfheal/journal.jsonl. No consciousness claims; nox_life self-report derives from logs.
Limits: only /workspace/nox, no secrets, moderation untouched, reserves 3GB VRAM/10GB RAM/22GiB SSD, chat priority (role calls skip if chat busy). Gates: advisor=hypotheses only; selfimprove auto only whitelisted bounded tunables with backup+auto-rollback.
