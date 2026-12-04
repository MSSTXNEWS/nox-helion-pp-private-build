# NOX receipt routing

This router updates one bounded status snapshot every 30 seconds. Only the server timestamp, poller age, and recent slot IDs, timestamps and return codes are exported. No logs, model output, command bodies, secrets, or file contents are exported. GitHub publishing still uses the existing ten named incoming lanes under `publish/`; they share one transport. There are not ten independent incoming deploy paths.

Ten outgoing route types run in parallel when configured: local file, authenticated loopback HTTP, HTTPS collector, WebDAV, private GitHub, private GitLab, Drive via rclone, private S3, SFTP and SCP. Each external destination requires a separately approved account, endpoint and appropriately scoped credential. No external destination is enabled at install. The local snapshot can be read via an already authorized SCP connection. Loopback never binds publicly. A route is not considered live until a recipient reads a fresh receipt. Repository writes occur on changes or every five minutes, not on all 30-second samples.

`latest.json` and `routes.json` are under `/workspace/nox/state/dot_receipts/`. `routes.json` distinguishes OK, UNCHANGED, BOUND, HOLD and NOT_CONFIGURED. Run only on the NOX server. Installation uses the existing Supervisor and updates only the dedicated `nox_dot_receipts` process group. It refuses to overwrite an existing different installation. The existing NOX chat, poller and model services are untouched. Supervisor restarts the dedicated process while the instance and its configuration persist. Reimaging or removing the instance is outside this guarantee.

Optional local config: `/workspace/nox/state/dot_receipts/config.json`, owner-only mode 0600. This is **not** a source file. Do not copy secrets to Git or chats. Secret environment variables must be made available to this dedicated process by the owner. Fields by route:

- `loopback`: `port`, `token_env`. Bearer required at `/latest.json`.
- `https` and `webdav`: `url`, `token_env`. HTTPS only; never forwards redirects.
- `github` / `gitlab`: `repo`, `branch`, `token_env`. Dedicated private receipts-only repository and precreated branch; public repositories refused.
- `drive`: `remote`, `folder`. Use a known, preconfigured personal OAuth remote and predetermined separate existing folder, never a shared folder.
- `s3`: `bucket`, `key`. Requires configured AWS CLI and all four public-access blocks.
- `sftp` / `scp`: `host`, `path`. Requires preconfigured SSH identity and verified known_hosts; no password prompt or agent forwarding.

Local verification: `python3 -B deploy/nox_receipt_router.py --self-test`. Credentialed routes require their own end-to-end receipt.

## Receipt completion time

The poller keeps the original first-line shape and renders its timestamp in UTC. The next line is `# nox-receipt-time <UTC RFC3339>`. Router v1 now uses that explicit completion time and requires both timestamps to agree. Copying or touching an old receipt cannot make it current. Unmarked legacy reports remain available on disk and through historical first-line readers, but are excluded from machine-readable freshness snapshots; their local timezone was not declared. No jobs should be rerun just to repopulate old receipts. This is a paired source change only; the existing installer intentionally refuses silently replacing an installed router. Until both candidates are deployed, inspect receipts directly and do not infer completion from file mtime.
