"""Read-only NOX canary adapter; uses the existing runtime files, no live hooks."""
import argparse
import json
import os
import stat
import time
from contextlib import contextmanager

from ops_mission import bridge_snapshot, inspect_mission, token

_DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_MAX_REPORT = 512 * 1024


@contextmanager
def directory(parent, name=None):
    fd = os.open(parent if name is None else name, _DIR,
                 dir_fd=None if name is None else parent)
    try:
        yield fd
    finally:
        os.close(fd)


def read_at(parent, name, cap):
    """Fixed basename; avoid symlinks, special files, and unbounded reads."""
    try:
        fd = os.open(name, _FILE, dir_fd=parent)
        with os.fdopen(fd, "rb") as f:
            before = os.fstat(f.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size > cap:
                return None, None
            data = f.read(cap + 1)
            after = os.fstat(f.fileno())
            if len(data) > cap or (before.st_size, before.st_mtime_ns) != (
                    after.st_size, after.st_mtime_ns):
                return None, None
            return data, int(after.st_mtime)
    except OSError:
        return None, None


def heartbeat_at(state, now):
    raw, mtime = read_at(state, "poller.hb", 64)
    stamp = (raw or b"").strip()
    if not stamp.isascii() or not stamp.isdigit() or not 1 <= len(stamp) <= 12:
        return None
    observed_at = int(stamp)
    return observed_at if abs(observed_at-mtime) <= 3 and observed_at <= now else None


def roles_at(state):
    raw, _ = read_at(state, "integration_report.json", _MAX_REPORT)
    try:
        rep = json.loads(raw)
    except (TypeError, ValueError, RecursionError):
        return {}
    if not isinstance(rep, dict):
        return {}
    closed, missing = rep.get("roles_closed"), rep.get("roles_missing")
    roles = {}
    if isinstance(closed, dict):
        for name in closed:
            if token(name):
                roles[name] = "DISCOVERED"
    if isinstance(missing, list):
        for name in missing:
            if token(name):
                roles[name] = "HOLD"
    return roles


def collect(root, *, now=None):
    now = int(time.time()) if now is None else now
    observed_at = None
    roles, metrics = {}, {}
    try:
        with directory(os.fspath(root)) as fs:
            try:
                info = os.fstatvfs(fs)
                metrics["disk_free_bytes"] = info.f_bavail * info.f_frsize
            except OSError:
                pass
            try:
                with directory(fs, "state") as state:
                    observed_at = heartbeat_at(state, now)
                    roles = roles_at(state)
            except OSError:
                pass
    except OSError:
        pass
    snapshot = bridge_snapshot(now=now, observed_at=observed_at, states=roles,
                               counters=metrics)
    snapshot["freshness_subject"] = "control_poller"
    snapshot["findings"] = list(inspect_mission(snapshot))
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="/workspace/nox")
    args = parser.parse_args()
    snapshot = collect(args.root)
    print(json.dumps(snapshot, ensure_ascii=False))
    return 0 if snapshot["freshness"] == "LIVE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
