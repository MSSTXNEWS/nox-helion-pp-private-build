"""Pinned preflight and disposable fixture transaction for the NOX receipt pair."""
import argparse
import configparser
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import tempfile

FILES = ("nox_control_poll.py", "nox_receipt_router.py")
OLD = ("e9ca66780bbff3bfc423670af6d03dc1fe9f36961b389ed30e871545e141192e",
       "409840fff4944f7099ccb29b59caea7c83e7cea2edd33ecccd6b6f13e65c1428")
NEW = ("f2a68bcff01eb17f3ed0fc0a3c019c7195d25cbd887bd0ba9a041fa2b30321b6",
       "104e64f74a356e1e68d505a219fed8d811da4d2e359cf350f51269fb859fd53e")
POLLERS = ("workspace/nox/ops/nox_control_poll.py",
           "workspace/nox/ops/nox_manager/nox_control_poll.py")
ROUTER = "workspace/nox/state/dot_receipts/router.py"
POLL_SECTION, ROUTER_SECTION = "nox_control_poll", "nox_dot_receipts"
CONF_DIR = "etc/supervisor/conf.d"
LIMIT = 256 * 1024
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, *, owner=None):
    """Bounded fixed-source read without following any symlink."""
    parts = Path(path).absolute().parts
    if len(parts) < 2 or any(x in (".", "..") for x in parts):
        raise ValueError("invalid input path")
    dirfd = os.open(parts[0], DIR_FLAGS)
    try:
        for part in parts[1:-1]:
            child = os.open(part, DIR_FLAGS, dir_fd=dirfd)
            os.close(dirfd)
            dirfd = child
        fd = os.open(parts[-1], FILE_FLAGS, dir_fd=dirfd)
        with os.fdopen(fd, "rb") as f:
            mode = os.fstat(f.fileno())
            if (not stat.S_ISREG(mode.st_mode) or mode.st_mode & 0o022 or
                    (owner is not None and mode.st_uid != owner)):
                raise ValueError("unexpected file ownership, mode or type")
            data = f.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError("oversized input")
            return data, stat.S_IMODE(mode.st_mode)
    finally:
        os.close(dirfd)


def pinned(directory, hashes):
    data = tuple(read_regular(directory / name)[0] for name in FILES)
    if tuple(map(digest, data)) != hashes:
        raise ValueError("source digest mismatch")
    return data


def command(root, section, owner):
    # Only the standard dedicated configuration filenames are recognized.
    conf = root / CONF_DIR / (section + ".conf")
    data, _ = read_regular(conf, owner=owner)
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(data.decode("utf-8"))
    return shlex.split(parser["program:" + section]["command"])


def poller_target(args):
    if len(args) != 3 or args[:2] != ["/bin/bash", "-lc"]:
        raise ValueError("unknown poller launcher")
    for path in POLLERS:
        pattern = (r"while true; do (?:timeout -k 20 5400 )?"
                   r"/workspace/nox/(?:venv|\.venv)/bin/python(?:3(?:\.\d+)?)?(?: -I)? "
                   + re.escape("/" + path) + r"; sleep 30; done")
        if re.fullmatch(pattern, args[2]):
            return path
    raise ValueError("unknown poller executable")


def router_target(args):
    if (len(args) != 4 or not args[0].startswith("/") or
            re.fullmatch(r"python(?:3(?:\.\d+)?)?", Path(args[0]).name) is None or
            args[1:] != ["-I", "/" + ROUTER, "--run"]):
        raise ValueError("unknown router launcher")
    return ROUTER


def inspect(root, candidates, old=OLD, new=NEW, owner=0):
    """Only disk state and known configuration; no process or readiness claim."""
    if tuple(map(digest, candidates)) != new:
        raise ValueError("candidate digest mismatch")
    configured_poll = poller_target(command(root, POLL_SECTION, owner))
    configured_router = router_target(command(root, ROUTER_SECTION, owner))
    targets = {}
    versions = set()
    for path, index in [(p, 0) for p in POLLERS] + [(configured_router, 1)]:
        try:
            content, mode = read_regular(root / path, owner=owner)
        except FileNotFoundError:
            if path not in (configured_poll, configured_router):
                continue
            raise
        sha = digest(content)
        if sha not in (old[index], new[index]):
            raise ValueError("unexpected installed digest")
        versions.add("legacy" if sha == old[index] else "candidate")
        targets[path] = (index, content, mode)
    if len(versions) != 1:
        raise ValueError("mixed pair")
    return next(iter(versions)), targets


def replace_file(path, data, mode):
    fd, temp = tempfile.mkstemp(prefix=".receipt-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as buffer:
            os.fchmod(buffer.fileno(), mode)
            buffer.write(data)
            buffer.flush()
            os.fsync(buffer.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def run_fixture(baseline, new, *, fail_after=None):
    """Always creates its own private temporary root, never accepts a live root."""
    old_hashes, new_hashes = tuple(map(digest, baseline)), tuple(map(digest, new))
    with tempfile.TemporaryDirectory(prefix="nox-receipts-fixture-") as tmp:
        root = Path(tmp)
        C = root / CONF_DIR
        C.mkdir(parents=True)
        for section, cmd in (
            (POLL_SECTION, f"/bin/bash -lc 'while true; do /workspace/nox/venv/bin/python /{POLLERS[1]}; sleep 30; done'"),
            (ROUTER_SECTION, f"/usr/bin/python3 -I /{ROUTER} --run"),
        ):
            (C / (section + ".conf")).write_text(f"[program:{section}]\ncommand={cmd}\n", encoding="utf-8")
        for path, item in [(p, 0) for p in POLLERS] + [(ROUTER, 1)]:
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(baseline[item])
            target.chmod(0o600 if item else 0o640)
        _, originals = inspect(root, new, old_hashes, new_hashes, os.geteuid())
        backup = root / "backup"
        backup.mkdir(mode=0o700)
        for name, (_, data, _) in originals.items():
            dest = backup / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                os.fchmod(f.fileno(), 0o600)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        try:
            for n, (target, (idx, _, mode)) in enumerate(originals.items(), 1):
                replace_file(root / target, new[idx], mode)
                if n == fail_after:
                    raise RuntimeError("fixture failure injected")
            status, _ = inspect(root, new, old_hashes, new_hashes, os.geteuid())
            if status != "candidate":
                raise ValueError("fixture replacement did not activate candidate bytes")
            installed = True
        except RuntimeError as err:
            if str(err) != "fixture failure injected":
                raise
            installed = False
        finally:
            # Always rehearse rollback, even after a successful fixture install.
            for target, (_, original, mode) in reversed(tuple(originals.items())):
                archived, _ = read_regular(backup / target, owner=os.geteuid())
                if archived != original:
                    raise ValueError("backup verification failed")
                replace_file(root / target, archived, mode)
            if inspect(root, new, old_hashes, new_hashes, os.geteuid())[1] != originals:
                raise ValueError("restored bytes or modes differ")
        return {"fixture_installed": installed, "rollback_verified": True,
                "files": len(originals), "live_applied": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preflight", "fixture"))
    parser.add_argument("--candidate-dir", type=Path, required=True)
    parser.add_argument("--baseline-dir", type=Path)
    args = parser.parse_args()
    try:
        candidates = pinned(args.candidate_dir, NEW)
        if args.mode == "fixture":
            if args.baseline_dir is None:
                raise ValueError("baseline source directory required for fixture")
            prior = pinned(args.baseline_dir, OLD)
            outcome = run_fixture(prior, candidates)
            fault = run_fixture(prior, candidates, fail_after=1)
            if not outcome["fixture_installed"] or fault["fixture_installed"] or not fault["rollback_verified"]:
                raise ValueError("fixture acceptance failed")
            print(json.dumps({**outcome, "injected_failure_rollback_verified": True}))
        else:
            version, targets = inspect(Path("/"), candidates)
            print(json.dumps({"result":"DISK_PREFLIGHT_ONLY", "installed":version,
                              "paths":sorted(targets), "live_applied":False, "activation_verified":False}))
    except (OSError, ValueError, UnicodeError, KeyError, configparser.Error):
        print(json.dumps({"result":"HOLD", "reason":"missing_or_unrecognized_pair_config_or_source",
                          "live_applied":False}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
