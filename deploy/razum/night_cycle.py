"""One opt-in nightly maintenance pass on the existing 600-second manager heartbeat."""

import contextlib
import fcntl
import json
import sqlite3
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
from datetime import datetime
from zoneinfo import ZoneInfoNotFoundError

import distill_cache
import night_studio


def run(root=None, now=None):
    dbpath, folder = night_studio.paths(root)
    if not dbpath.is_file() or not night_studio.status(root)["enabled"]:
        return {"status": "disabled"}
    try:
        when = night_studio.local_time(now)
    except (ValueError, ZoneInfoNotFoundError):
        return {"status": "invalid_time_zone"}
    if not 1 <= when.hour < 6:
        return {"status": "outside_hours"}
    folder.mkdir(exist_ok=True)
    with (folder / "night_cycle.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "busy"}
        night = when.date().isoformat()
        with contextlib.closing(sqlite3.connect(dbpath, timeout=2)) as db:
            with db:
                db.execute(
                    "CREATE TABLE IF NOT EXISTS night_pass(night TEXT PRIMARY KEY, report TEXT, attempts INTEGER NOT NULL DEFAULT 0)"
                )
                db.execute(
                    "INSERT OR IGNORE INTO night_pass VALUES(?,NULL,0)", (night,)
                )
                old, attempts = db.execute(
                    "SELECT report,attempts FROM night_pass WHERE night=?", (night,)
                ).fetchone()
                if old:
                    return {
                        "status": "already_ran",
                        "night": night,
                        "receipt": json.loads(old),
                    }
                if attempts >= 3:
                    return {"status": "retry_limit", "night": night}
                db.execute(
                    "UPDATE night_pass SET attempts=attempts+1 WHERE night=?", (night,)
                )
            studio = night_studio.tick(root, when)
            if studio["status"] == "disabled":
                return {"status": "disabled"}
            base = Path(root or os.getenv("NOX_ROOT", "/workspace/nox")).resolve()
            home = Path(__file__).resolve().parent
            distill = _family(
                home / "night_distill.py", ["tick", "--root", str(base)], base, 1200
            )
            # The historical authorization must be present independently of studio opt-in.
            gate = base / "state/TRAIN_OK"
            train = next(
                (
                    p
                    for p in (
                        home.parent / "studii/train_infra.py",
                        base / "control_repo/deploy/studii/train_infra.py",
                        base / "studii/train_infra.py",
                    )
                    if p.is_file()
                ),
                None,
            )
            if not gate.is_file() or gate.is_symlink():
                generative = {"status": "GATED", "reason": "state/TRAIN_OK absent"}
            elif train is None:
                generative = {"status": "HOLD", "reason": "train_infra unavailable"}
            else:
                generative = _family(train, ["night"], base, 7200)
            cache = None
            if distill.get("status") == "accepted":
                cache = distill_cache.stage_intermediate(
                    distill, root=root, now=when.timestamp()
                )
            sweep = distill_cache.collect(root=root, now=when.timestamp())
            try:
                from night_distill import coverage

                inventory = coverage()
            except (ImportError, OSError, ValueError):
                inventory = {}
            receipt = {
                "role_coverage": inventory,
                "night": night,
                "studio": studio["status"],
                "project": (studio.get("project") or {}).get("id"),
                "distill": {
                    k: distill[k]
                    for k in (
                        "status",
                        "reason",
                        "receipt_sha",
                        "student_sha256",
                        "family",
                    )
                    if k in distill
                },
                "generative_sft": {
                    k: generative[k] for k in ("status", "reason") if k in generative
                },
                "generative_ledger": (generative.get("pipeline") or {}).get("ledger"),
                "cached_diagnostic": cache,
                "gc": sweep,
            }
            # A retry after a process crash reconciles the dated studio row and the
            # distiller's content-addressed candidate. Completed decisions run just once.
            with db:
                db.execute(
                    "UPDATE night_pass SET report=? WHERE night=?",
                    (json.dumps(receipt, ensure_ascii=False), night),
                )
            return {"status": "completed", "receipt": receipt}


def _family(script, arguments, root, timeout):
    """Each family runs in its own session with its own sibling common.py, behind a hard deadline."""
    if not script.is_file():
        return {"status": "HOLD", "reason": "module_unavailable"}
    try:
        proc = subprocess.Popen(
            [sys.executable, str(script), *arguments],
            cwd=script.parent,
            env={**os.environ, "NOX_ROOT": str(root)},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            raw, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.communicate()
            return {"status": "HOLD", "reason": "family_timeout"}
        if proc.returncode != 0:
            return {"status": "HOLD", "reason": "family_failed"}
        result = json.loads(raw)
        if not isinstance(result, dict) or not isinstance(result.get("status"), str):
            raise ValueError("invalid family response")
        return result
    except (OSError, ValueError, TypeError):
        return {"status": "HOLD", "reason": "family_unavailable"}


def dispatch(root=None, now=None):
    """Start one bounded worker and immediately return to the existing resource manager."""
    dbpath, folder = night_studio.paths(root)
    if not dbpath.exists() or not night_studio.status(root)["enabled"]:
        return {"status": "disabled"}
    try:
        when = night_studio.local_time(now)
    except (ValueError, ZoneInfoNotFoundError):
        return {"status": "invalid_time_zone"}
    if not 1 <= when.hour < 6:
        return {"status": "outside_hours"}
    folder.mkdir(exist_ok=True)
    with (folder / "dispatch.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "running"}
        with contextlib.closing(sqlite3.connect(dbpath, timeout=2)) as db:
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='night_pass'"
            ).fetchone():
                seen = db.execute(
                    "SELECT report,attempts FROM night_pass WHERE night=?",
                    (when.date().isoformat(),),
                ).fetchone()
                if seen and (seen[0] or seen[1] >= 3):
                    return {"status": "already_ran" if seen[0] else "retry_limit"}
        script = Path(__file__).resolve()
        base = Path(root or os.getenv("NOX_ROOT", "/workspace/nox")).resolve()
        process = subprocess.Popen(
            [sys.executable, str(script), str(base), when.isoformat()],
            cwd=script.parent,
            env={**os.environ, "NOX_ROOT": str(base)},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            pass_fds=(lock.fileno(),),
            start_new_session=True,
        )
        threading.Thread(target=process.wait, daemon=True).start()
    return {"status": "started"}


if __name__ == "__main__":
    print(
        json.dumps(
            run(sys.argv[1], datetime.fromisoformat(sys.argv[2])), ensure_ascii=False
        )
    )
