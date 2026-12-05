# -*- coding: utf-8 -*-
"""Fail-closed cleanup of disposable HF tmpfs cache; never model storage.

NOX_HF_CACHE_QUIESCED=1 is an operator assertion that cache writers/readers
have been stopped beforehand, not a way to stop them. /proc inspection is an
additional check, not a lock against unrelated processes starting new I/O.
The separate v2 audit records durable intent before each unlink and its result;
legacy manifests are left unchanged.
"""
import csv
import datetime
import errno
import fcntl
import os
from pathlib import Path
import stat
import sys

SUB = ("hub", "xet", "assets")
SHM = Path("/dev/shm")
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def proc_gone(exc, task):
    if exc.errno not in (errno.ENOENT, errno.ESRCH):
        return False
    try:
        task.stat()
    except (FileNotFoundError, ProcessLookupError):
        return True
    return False


def busy_inodes(proc=Path("/proc")):
    """Find both open and memory-mapped objects, including pathname aliases."""
    busy = set()
    for task in proc.iterdir():
        if not task.name.isdecimal():
            continue
        try:
            for fd in (task / "fd").iterdir():
                try:
                    s = fd.stat()
                except (FileNotFoundError, ProcessLookupError):
                    continue  # descriptor was closed during observation
                if stat.S_ISREG(s.st_mode):
                    busy.add((s.st_dev, s.st_ino))
            with (task / "maps").open(encoding="ascii", errors="replace") as maps:
                for line in maps:
                    fields = line.split(maxsplit=5)
                    major, minor = (int(x, 16) for x in fields[3].split(":"))
                    inode = int(fields[4])
                    if inode:
                        busy.add((os.makedev(major, minor), inode))
        except OSError as exc:
            if not proc_gone(exc, task):
                raise
    return busy


def same_file(s):
    return s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def audit_row(stream, writer, event, path, size):
    writer.writerow([datetime.datetime.now(datetime.timezone.utc).isoformat(), path, size, event])
    stream.flush()
    os.fsync(stream.fileno())


def raise_walk_error(exc):
    raise exc


def prune(root, audit, model_root, *, quiesced=False, shm=SHM, scan=busy_inodes):
    if not quiesced:
        raise ValueError("pause all HF cache users before enabling NOX_HF_CACHE_QUIESCED=1")
    root, audit, model_root = Path(root), Path(audit), Path(model_root)
    if root.resolve() != root or root == shm or not root.is_relative_to(shm):
        raise ValueError("cache root is not a real child of /dev/shm")
    model_root = model_root.resolve()
    if root.is_relative_to(model_root) or model_root.is_relative_to(root):
        raise ValueError("cache overlaps model storage")
    if audit.parent.resolve() != audit.parent or audit.is_relative_to(root):
        raise ValueError("unsafe audit path")
    rootfd = os.open(root, DIR_FLAGS)
    try:
        root_device = os.fstat(rootfd).st_dev
        if root_device != shm.stat().st_dev:
            raise ValueError("cache root is on a different filesystem")
        audit.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        if audit.parent.resolve() != audit.parent:
            raise ValueError("unsafe audit directory")
        logfd = os.open(audit.parent, DIR_FLAGS)
        try:
            fd = os.open(audit.name, os.O_APPEND | os.O_CREAT | os.O_WRONLY |
                         os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=logfd)
            with os.fdopen(fd, "a", encoding="utf-8", newline="") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    raise ValueError("audit must be an unaliased regular file")
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                # Prove both the journal and its directory are writable/durable.
                writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
                if os.fstat(stream.fileno()).st_size == 0:
                    writer.writerow(["ts", "path", "bytes", "event"])
                audit_row(stream, writer, "begin", str(root), 0)
                os.fsync(logfd)
                busy = scan()
                count = total = 0
                for sub in SUB:
                    try:
                        top = os.stat(sub, dir_fd=rootfd, follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    if not stat.S_ISDIR(top.st_mode) or top.st_dev != root_device:
                        continue
                    for dp, dirs, names, dfd in os.fwalk(
                        sub, topdown=True, onerror=raise_walk_error,
                        follow_symlinks=False, dir_fd=rootfd,
                    ):
                        if os.fstat(dfd).st_dev != root_device:
                            dirs.clear()
                            continue
                        parent = root / dp
                        for name in names:
                            path = parent / name
                            if any(c in str(path) for c in "\t\r\n"):
                                continue
                            try:
                                old = os.stat(name, dir_fd=dfd, follow_symlinks=False)
                            except FileNotFoundError:
                                continue
                            if (not stat.S_ISREG(old.st_mode) or old.st_dev != root_device
                                    or old.st_nlink != 1 or (old.st_dev, old.st_ino) in busy):
                                continue
                            # Re-scan just before unlink, after the durable intent.
                            audit_row(stream, writer, "intent", str(path), old.st_size)
                            current_busy = scan()
                            try:
                                candidate = os.stat(name, dir_fd=dfd, follow_symlinks=False)
                                anchored = Path(os.readlink(f"/proc/self/fd/{dfd}")) == parent
                            except FileNotFoundError:
                                continue
                            if (not anchored or same_file(candidate) != same_file(old)
                                    or (candidate.st_dev, candidate.st_ino) in current_busy):
                                continue
                            os.unlink(name, dir_fd=dfd)
                            audit_row(stream, writer, "deleted", str(path), candidate.st_size)
                            count += 1
                            total += candidate.st_size
                return count, total
        finally:
            os.close(logfd)
    finally:
        os.close(rootfd)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0] if argv else os.environ.get("NOX_HF_CACHE", "/dev/shm/nox_cache"))
    nox = Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
    model_root = Path(os.environ.get("NOX_RAMDIR", "/dev/shm/nox"))
    try:
        count, total = prune(root, nox / "state/cache_prune_manifest_v2.tsv", model_root,
                             quiesced=os.environ.get("NOX_HF_CACHE_QUIESCED") == "1")
    except (OSError, ValueError, IndexError) as exc:
        print("cache prune HOLD:", exc, file=sys.stderr)
        return 75
    print(f"cache prune: {count} files, {total} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
