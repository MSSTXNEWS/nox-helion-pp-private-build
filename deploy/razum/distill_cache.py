"""Private disposable cache for accepted distillation diagnostics and optional pinned weight copies."""

import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import uuid
import time
import urllib.request

DAY = 86400
HEX = re.compile(r"[0-9a-f]{64}")
# This allowlist has no core, holder, student or offline-start weights.
WEIGHT_GROUPS = {"vad"}


def _base(root):
    return (
        Path(root or os.getenv("NOX_ROOT", "/workspace/nox"))
        / "state"
        / "distill_disposable"
    )


def _valid_sha(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def _accepted(root, receipt, student):
    if not _valid_sha(receipt) or not _valid_sha(student):
        return False
    try:
        from night_distill import verify_acceptance

        return verify_acceptance(root, receipt, student) is True
    except (ImportError, OSError, ValueError, TypeError, sqlite3.Error):
        return False


@contextlib.contextmanager
def _store(root, create=False):
    base = _base(root)
    if base.parent.is_symlink() or base.is_symlink():
        raise ValueError("unsafe cache directory")
    if create:
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not base.is_dir():
        yield None
        return
    cachefd = os.open(base, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if create:
            try:
                os.mkdir("blobs", mode=0o700, dir_fd=cachefd)
            except FileExistsError:
                pass
        try:
            blobs = os.open(
                "blobs", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=cachefd
            )
        except FileNotFoundError:
            yield None
            return
        try:
            registry = base / "registry.sqlite3"
            if registry.is_symlink() or (
                registry.exists() and not stat.S_ISREG(registry.stat().st_mode)
            ):
                raise ValueError("invalid registry")
            if not create and not registry.is_file():
                yield None
                return
            with contextlib.closing(sqlite3.connect(registry, timeout=3)) as db:
                if create:
                    with db:
                        db.execute("""CREATE TABLE IF NOT EXISTS entry(
                            digest TEXT PRIMARY KEY,kind TEXT NOT NULL,receipt TEXT NOT NULL,student TEXT NOT NULL,
                            born REAL NOT NULL,source TEXT NOT NULL,reacquired INTEGER NOT NULL,bytes INTEGER NOT NULL)""")
                        db.execute(
                            "CREATE TABLE IF NOT EXISTS access(digest TEXT, at REAL NOT NULL)"
                        )
                        db.execute(
                            "CREATE TABLE IF NOT EXISTS policy(name TEXT PRIMARY KEY,enabled INTEGER NOT NULL)"
                        )
                yield db, blobs
        finally:
            os.close(blobs)
    finally:
        os.close(cachefd)


def set_weight_eviction(enabled, root=None):
    if type(enabled) is not bool:
        raise ValueError("explicit boolean required")
    with _store(root, True) as (db, _), db:
        db.execute(
            "INSERT OR REPLACE INTO policy VALUES('weight_eviction',?)", (int(enabled),)
        )
    return enabled


def _publish(data, kind, receipt, student, source, reacquired, root, now):
    digest = hashlib.sha256(data).hexdigest()
    with _store(root, True) as (db, blobs), db:
        db.execute("BEGIN IMMEDIATE")
        # A SHA-verified immutable file or one replacing an abandoned partial staging file.
        tmp = "stage-" + uuid.uuid4().hex
        fd = os.open(
            tmp,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=blobs,
        )
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            # Existing storage has one stable inode, including during a live lease.
            try:
                os.link(
                    tmp,
                    digest,
                    src_dir_fd=blobs,
                    dst_dir_fd=blobs,
                    follow_symlinks=False,
                )
            except FileExistsError:
                with os.fdopen(_open_blob(blobs, digest), "rb") as existing:
                    if hashlib.file_digest(existing, "sha256").hexdigest() != digest:
                        return {"status": "corrupt_existing_copy"}
            os.unlink(tmp, dir_fd=blobs)
            db.execute(
                "INSERT OR IGNORE INTO entry VALUES(?,?,?,?,?,?,?,?)",
                (
                    digest,
                    kind,
                    receipt,
                    student,
                    now,
                    source,
                    int(reacquired),
                    len(data),
                ),
            )
        finally:
            try:
                os.unlink(tmp, dir_fd=blobs)
            except FileNotFoundError:
                pass
    return {"status": "cached", "digest": digest, "bytes": len(data), "kind": kind}


def stage_intermediate(result, root=None, now=None):
    """Make a disposable derivative of the accepted teacher/student comparison; no arbitrary source path or bytes."""
    if not isinstance(result, dict):
        return {"status": "unverified"}
    receipt = result.get("receipt_sha")
    student = result.get("student_sha256")
    if result.get("status") != "accepted" or not _accepted(root, receipt, student):
        return {"status": "unverified"}
    # This output contains only recoverable diagnostic metadata. Golden examples, teacher
    # outputs of unknown reproducibility, accepted students and original receipts live elsewhere.
    value = {
        "kind": "accepted_teacher_comparison",
        "receipt_sha256": receipt,
        "student_sha256": student,
    }
    data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return _publish(
        data,
        "teacher_diagnostic",
        receipt,
        student,
        "verified_receipt",
        False,
        root,
        time.time() if now is None else now,
    )


def _weight_info(group):
    if group not in WEIGHT_GROUPS:
        raise ValueError(
            "only registered disposable optional weight copies are accepted"
        )
    meta = json.loads(Path(__file__).with_name("micro_models.json").read_text())[group]
    return meta, meta["files"][0]


def stage_weight_copy(group, data, receipt_sha256, student_sha256, root=None, now=None):
    """An explicit opt-in stages a separate copy, after independently reading the pinned publisher."""
    meta, item = _weight_info(group)
    if (
        not isinstance(data, bytes)
        or len(data) != item["bytes"]
        or hashlib.sha256(data).hexdigest() != item["sha256"]
    ):
        return {"status": "unverified_weight"}
    if not _accepted(root, receipt_sha256, student_sha256):
        return {"status": "unverified"}
    with _store(root) as store:
        if not store or store[0].execute(
            "SELECT enabled FROM policy WHERE name='weight_eviction'"
        ).fetchone() != (1,):
            return {"status": "weight_eviction_disabled"}
    try:
        with urllib.request.urlopen(item["url"], timeout=10) as response:
            second = response.read(item["bytes"] + 1)
    except OSError:
        return {"status": "reacquisition_failed"}
    if second != data:
        return {"status": "reacquisition_failed"}
    source = group + "@" + meta["revision"]
    return _publish(
        data,
        "weight_copy",
        receipt_sha256,
        student_sha256,
        source,
        True,
        root,
        time.time() if now is None else now,
    )


def _open_blob(blobs, digest):
    if not _valid_sha(digest):
        raise ValueError("invalid digest")
    fd = os.open(digest, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=blobs)
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        os.close(fd)
        raise ValueError("not a private regular file")
    return fd


@contextlib.contextmanager
def lease(digest, root=None, now=None):
    """Read a registered private copy. Holding this handle blocks erasure across processes."""
    with _store(root) as store:
        if not store:
            raise KeyError(digest)
        db, blobs = store
        with db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                "SELECT 1 FROM entry WHERE digest=?", (digest,)
            ).fetchone():
                raise KeyError(digest)
            fd = _open_blob(blobs, digest)
            try:
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BaseException:
                os.close(fd)
                raise
            db.execute(
                "INSERT INTO access VALUES(?,?)",
                (digest, time.time() if now is None else now),
            )
        with os.fdopen(fd, "rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != digest:
                raise ValueError("copy integrity failure")
            handle.seek(0)
            yield handle


def collect(root=None, now=None):
    now = time.time() if now is None else now
    report = {"status": "checked", "removed": 0, "bytes": 0, "retained": {}}

    def keep(reason):
        report["retained"][reason] = report["retained"].get(reason, 0) + 1

    with _store(root) as store:
        if not store:
            return report
        db, blobs = store
        with db:
            db.execute("BEGIN IMMEDIATE")
            enabled = db.execute(
                "SELECT enabled FROM policy WHERE name='weight_eviction'"
            ).fetchone() == (1,)
            for (
                digest,
                kind,
                receipt,
                student,
                born,
                source,
                reacquired,
                size,
            ) in db.execute("SELECT * FROM entry").fetchall():
                if (
                    not _valid_sha(digest)
                    or type(size) is not int
                    or size < 0
                    or kind not in {"teacher_diagnostic", "weight_copy"}
                ):
                    keep("unrecognized")
                    continue
                if now - born < (30 * DAY if kind == "weight_copy" else 3 * DAY):
                    keep("retention")
                    continue
                if kind == "weight_copy":
                    if not enabled:
                        keep("weight_opt_in_required")
                        continue
                    group = source.split("@", 1)[0]
                    if group not in WEIGHT_GROUPS:
                        keep("protected")
                        continue
                    meta, item = _weight_info(group)
                    if (
                        not reacquired
                        or source != group + "@" + meta["revision"]
                        or item["sha256"] != digest
                        or size != item["bytes"]
                    ):
                        keep("unverified_weight")
                        continue
                    n, last = db.execute(
                        "SELECT count(*),max(at) FROM access WHERE digest=? AND at>=?",
                        (digest, now - 30 * DAY),
                    ).fetchone()
                    if n >= 3 or (last is not None and last >= now - 7 * DAY):
                        keep("recent_or_frequent")
                        continue
                else:
                    expected = {
                        "kind": "accepted_teacher_comparison",
                        "receipt_sha256": receipt,
                        "student_sha256": student,
                    }
                    derived = hashlib.sha256(
                        json.dumps(
                            expected, sort_keys=True, separators=(",", ":")
                        ).encode()
                    ).hexdigest()
                    if source != "verified_receipt" or derived != digest:
                        keep("unbound_diagnostic")
                        continue
                if not _accepted(root, receipt, student):
                    keep("acceptance_unverified")
                    continue
                try:
                    fd = _open_blob(blobs, digest)
                except FileNotFoundError:
                    # A crash between unlink and SQLite commit leaves a stale row. No other path is considered.
                    db.execute("DELETE FROM entry WHERE digest=?", (digest,))
                    db.execute("DELETE FROM access WHERE digest=?", (digest,))
                    continue
                except (OSError, ValueError):
                    keep("unsafe_object")
                    continue
                with os.fdopen(fd, "rb") as handle:
                    try:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        keep("leased")
                        continue
                    st = os.fstat(fd)
                    observed = hashlib.file_digest(handle, "sha256").hexdigest()
                    linked = os.stat(digest, dir_fd=blobs, follow_symlinks=False)
                    if (
                        (st.st_ino, st.st_dev) != (linked.st_ino, linked.st_dev)
                        or st.st_size != size
                        or observed != digest
                    ):
                        keep("integrity")
                        continue
                    os.unlink(digest, dir_fd=blobs)
                    os.fsync(blobs)
                    db.execute("DELETE FROM entry WHERE digest=?", (digest,))
                    db.execute("DELETE FROM access WHERE digest=?", (digest,))
                    report["removed"] += 1
                    report["bytes"] += size
    return report
