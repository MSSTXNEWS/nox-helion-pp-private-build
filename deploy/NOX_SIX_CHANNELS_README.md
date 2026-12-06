# NOX six-channel status monitor

This is a small, read-only service for the NOX server. It takes six server snapshots in parallel every 30 seconds and writes:

- `/workspace/nox/control_reports/nox_six_channels.json`
- `/workspace/nox/control_reports/nox_six_channels.txt`

The six channels cover server identity/uptime, Supervisor services, CPU/RAM/disk, NVIDIA GPU status, the legacy GitHub poller heartbeat, and names/sizes/timestamps of recent reports.

## Safety and scope

- The program runs fixed local probes only. It does not download models, train weights, alter memory, modify service configurations, change the legacy poller, or execute code from GitHub/Drive/task files.
- The only persistent writes are the two status reports and a lock file under `/workspace/nox`.
- It does not change `control/slot*.cmd`. It must be installed over direct SSH, not through the legacy slot queue.
- `--once` writes one snapshot and exits. With no arguments, it loops every 30 seconds and is intended to run as a separate Supervisor service.
- The PC passport already describes a report-copy bridge to `C:\Users\user1\NOX\PCLINK\server`; once this service is installed, its two new reports will be included in that copy.

## Server install plan

The source is published on the separate `direct-ssh-bridge` branch. To activate it on K1, use a fresh SSH check of the instance identity and pinned host key, then fetch the exact reviewed commit and SHA-256, stage the script, and add only the `nox_six_channels` Supervisor program. The existing poller and its queue remain untouched. Review the current instance ID before installation because the passport and GitHub workflow records have shown different IDs.

No server installation or service start is implied by publishing this source. After installation, check `supervisorctl status nox_six_channels` and the timestamp in `control_reports/nox_six_channels.txt`; `RUNNING` alone is not a successful channel read.

