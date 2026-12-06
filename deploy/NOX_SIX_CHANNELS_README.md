# NOX six-channel status monitor

This is a small status service for the NOX server. It runs six fixed, read-only probes in parallel and writes:

- `/workspace/nox/control_reports/nox_six_channels.json`
- `/workspace/nox/control_reports/nox_six_channels.txt`

The six channels cover server identity/uptime, Supervisor services, CPU/RAM/disk, NVIDIA GPU status, the legacy GitHub poller heartbeat, and names/sizes/timestamps of recent reports.

## Safety and scope

- The program runs fixed local probes only. It does not download models, train weights, alter memory, modify service configurations, change the legacy poller, or execute code from GitHub/Drive/task files.
- Its persistent writes are the two status reports, a lock file, and creation of `/workspace/nox/state` or `/workspace/nox/control_reports` if missing.
- It does not change `control/slot*.cmd`. It must be installed over direct SSH, not through the legacy slot queue.
- `--once` writes one snapshot and exits. With no arguments, it targets a 30-second start-to-start loop; a delayed probe can extend the interval. It is intended to run as a separate Supervisor service.
- The PC passport already describes a report-copy bridge to `C:\Users\user1\NOX\PCLINK\server`; once this service is installed, its two new reports will be included in that copy.

## Server install plan

The source is published on the separate `direct-ssh-bridge` branch. The installer downloads an immutable source commit, checks its SHA-256, and changes only the new `nox_six_channels` Supervisor program. The existing poller and its queue remain untouched. The monitor refuses to run unless Supervisor sets both the checked hostname and instance ID.

Before install, the owner must verify the live instance ID in Vast.ai and the host key already in Windows `known_hosts`. The passport currently names instance `62038702`; another GitHub workflow record names `60509551`. If the live hostname is not exactly `c.62038702`, stop and reconcile the records before proceeding.

Read-only preflight in PowerShell:

```powershell
ssh -T -p 24445 -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 nox-live 'hostname'
```

If the output is `c.62038702` and the Vast.ai dashboard confirms instance `62038702`, the pinned installer can be invoked from that same PC session:

```powershell
$hostName='c.62038702'; $instanceId='62038702'; ssh -T -p 24445 -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 nox-live "NOX_EXPECTED_HOST=$hostName NOX_EXPECTED_INSTANCE_ID=$instanceId bash -c 'set -o pipefail; curl -fsSL --connect-timeout 10 --max-time 90 https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/781d106906ce7882742e69256f14027e19b2673f/deploy/install_nox_six_channels.sh | bash'"
```

The installer checks the hostname/ID pair, refuses mismatched files or symlink paths, pins the monitor source by commit and SHA-256, adds an auto-restarting Supervisor entry, and targets only `nox_six_channels` for update/start. This installs a read-only status service as root; it does not start six model executors. Rollback, if needed, is limited to stopping that service and removing its exact config/source paths, then `supervisorctl reread` and `supervisorctl update nox_six_channels`.

CPU and `/proc/meminfo` values are diagnostic snapshots; cgroup limits are reported when available. They are not a resource governor. After installation, check `supervisorctl status nox_six_channels`, the six channel statuses, and the timestamp in `control_reports/nox_six_channels.txt`; `RUNNING` alone is not a successful channel read.

