#!/usr/bin/env python3
"""Read a NOX receipt locally. No network, writes, raw logs, or command execution."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

SLOT = re.compile(r"slot[0-9]{1,3}\Z")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")
HEADER = re.compile(
    rb"# (slot[0-9]{1,3})[.]cmd +([0-9]{4}-[0-9]{2}-[0-9]{2}) "
    rb"([0-9]{2}:[0-9]{2}:[0-9]{2}) +rc=(-?[0-9]{1,3}|TIMEOUT|ERR)"
    rb"(?: +\([0-9]{1,9}(?:s|\xd1\x81)\))? *\r?\n?\Z"
)
JSON_LIMIT = 16384
LINE_LIMIT = 256
SKEW = 3
EXIT = {
    "FRESH_SUCCESS": 0, "STALE": 2, "SLOT_MISSING": 3,
    "SLOT_FAILED": 4, "INVALID": 5, "POLL_STALE": 6,
    "POLL_UNKNOWN": 7, "BEFORE_WINDOW": 8, "UNAVAILABLE": 9,
}


def timestamp(value):
    if not isinstance(value, str) or not UTC.fullmatch(value):
        raise ValueError("invalid timestamp")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    ).timestamp()


def object_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def require_shape(data, fields):
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("unexpected record schema")


def result_ok(value):
    return (
        type(value) is int and -999 <= value <= 999
        or isinstance(value, str) and value in ("TIMEOUT", "ERR")
    )


def parse_router(raw, slot, now):
    if len(raw) > JSON_LIMIT:
        raise ValueError("oversized snapshot")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs)
    require_shape(data, {"schema", "as_of", "poller_age_s", "slots"})
    if data["schema"] != "nox.receipt-router.v1":
        raise ValueError("unsupported schema")
    snapshot = timestamp(data["as_of"])
    age = data["poller_age_s"]
    if age is not None and (type(age) is not int or age < 0):
        raise ValueError("invalid poller age")
    if snapshot > now + SKEW:
        raise ValueError("snapshot from future")
    entries = data["slots"]
    if not isinstance(entries, list) or len(entries) > 12:
        raise ValueError("invalid slot list")
    slots = set()
    matched = None
    for entry in entries:
        require_shape(entry, {"id", "at", "result"})
        sid = entry["id"]
        if not isinstance(sid, str) or not SLOT.fullmatch(sid) or sid in slots:
            raise ValueError("invalid slot id")
        slots.add(sid)
        date = timestamp(entry["at"])
        result = entry["result"]
        if date > snapshot + SKEW or date > now + SKEW or not result_ok(result):
            raise ValueError("invalid slot metadata")
        if sid == slot:
            matched = date, result
    return snapshot, age, matched


def parse_text(raw, slot, now):
    if len(raw) > LINE_LIMIT:
        raise ValueError("oversized report header")
    m = HEADER.fullmatch(raw.removeprefix(b"\xef\xbb\xbf"))
    if not m or m[1].decode("ascii") != slot:
        raise ValueError("invalid report header")
    observed = timestamp(f"{m[2].decode('ascii')}T{m[3].decode('ascii')}Z")
    if observed > now + SKEW:
        raise ValueError("header from future")
    val = m[4].decode("ascii")
    return observed, int(val) if val.lstrip("-").isdigit() else val


def read_receipt(path, mode):
    # On Linux walk every component with no-follow flags, then reject non-files.
    # Windows fall back to explicit reparse checks for every path component.
    path = Path(os.path.abspath(path))
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    if os.name == "posix" and os.open in os.supports_dir_fd:
        fdir = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        directory = os.open(path.anchor, fdir)
        try:
            for part in path.parts[1:-1]:
                child = os.open(part, fdir, dir_fd=directory)
                os.close(directory)
                directory = child
            fd = os.open(path.name, flags | os.O_NOFOLLOW, dir_fd=directory)
        finally:
            os.close(directory)
    else:
        for part in (*reversed(path.parents), path):
            meta = part.lstat()
            reparse = getattr(meta, "st_file_attributes", 0) & 0x400
            if reparse or stat.S_ISLNK(meta.st_mode):
                raise ValueError("linked receipt path")
        fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as receipt:
        if not stat.S_ISREG(os.fstat(receipt.fileno()).st_mode):
            raise ValueError("receipt is not regular")
        if mode == "router":
            return receipt.read(JSON_LIMIT + 1)
        return receipt.readline(LINE_LIMIT + 1)


def evaluate(path, mode, slot, since, max_age, poll_limit, now=None):
    """Report only receipt evidence. A fresh success is not a live-service probe."""
    now = time.time() if now is None else now
    report = {"slot": slot, "source": mode, "live_service_checked": False}
    try:
        raw = read_receipt(path, mode)
        if mode == "router":
            snapshot, poll_age, matched = parse_router(raw, slot, now)
            if now - snapshot > max_age:
                return dict(report, status="STALE", evidence="snapshot")
            if matched is None:
                return dict(report, status="SLOT_MISSING")
            if poll_age is None:
                return dict(report, status="POLL_UNKNOWN")
            if poll_age + max(0, now - snapshot) > poll_limit:
                return dict(report, status="POLL_STALE")
        else:
            matched = parse_text(raw, slot, now)
        observed, result = matched
        report.update(
            receipt_utc=datetime.fromtimestamp(observed, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            result=result,
        )
        if observed < since:
            return dict(report, status="BEFORE_WINDOW")
        if now - observed > max_age:
            return dict(report, status="STALE", evidence="slot")
        return dict(report, status="FRESH_SUCCESS" if result == 0 else "SLOT_FAILED")
    except FileNotFoundError:
        return dict(report, status="UNAVAILABLE")
    except (OSError, ValueError, RecursionError, OverflowError):
        return dict(report, status="INVALID")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--router", type=Path, help="NOX receipt-router latest.json")
    source.add_argument("--slot-report", type=Path, help="local PC Store slot report")
    parser.add_argument("--slot", required=True)
    parser.add_argument("--since", required=True, help="release attempt start in UTC")
    parser.add_argument("--max-age", type=int, default=120)
    parser.add_argument("--max-poller-age", type=int, default=90)
    args = parser.parse_args(argv)
    if not SLOT.fullmatch(args.slot) or not all(
        1 <= val <= 900 for val in (args.max_age, args.max_poller_age)
    ):
        parser.error("invalid slot or age threshold")
    try:
        since = timestamp(args.since)
    except ValueError:
        parser.error("--since must be UTC (YYYY-MM-DDTHH:MM:SSZ)")
    path, mode = (args.router, "router") if args.router else (args.slot_report, "slot-report")
    report = evaluate(path, mode, args.slot, since, args.max_age, args.max_poller_age)
    print(json.dumps(report, sort_keys=True))
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())

