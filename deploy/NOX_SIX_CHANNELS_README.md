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

The source is published on the separate `direct-ssh-bridge` branch. The monitor refuses to run unless Supervisor sets `NOX_EXPECTED_HOST` to the checked server hostname. Before activation, confirm the live instance and SSH host key, then pin the reviewed commit and SHA-256, stage the script, and add only the `nox_six_channels` Supervisor program. The existing poller and its queue remain untouched. Review the current instance ID before installation because the passport and GitHub workflow records have shown different IDs.

CPU and `/proc/meminfo` values are diagnostic snapshots; cgroup limits are reported when available. They are not a resource governor. After installation, check `supervisorctl status nox_six_channels`, the six channel statuses, and the timestamp in `control_reports/nox_six_channels.txt`; `RUNNING` alone is not a successful channel read.

