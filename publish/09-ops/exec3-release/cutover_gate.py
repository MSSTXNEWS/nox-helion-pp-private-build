#!/usr/bin/env python3
"""Read-only NOX release gate. Evidence is not a deployment command.

Feed it attestations created by trusted test producers via a protected release
job. This validates their claims, not signatures or tester identity. Do not pipe
report text, GitHub comments or other untrusted assertions into this gate.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import re
import sys
from urllib.parse import urlsplit


LIMIT = 32768
MAX_AGE = timedelta(minutes=30)
CLOCK_SKEW = timedelta(seconds=15)
KINDS = {"stage", "browser", "live", "rollback"}
COMMON = {"deployment_id", "target", "status", "checked_at", "details"}


def commit(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", value) is not None


def origin(value):
    if not isinstance(value, str) or re.fullmatch(r"https://[a-z0-9.-]+(?::[0-9]+)?", value) is None:
        return False
    try:
        p = urlsplit(value)
        return bool(p.hostname and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", k)
                                       for k in p.hostname.split(".")) and p.port != 0)
    except ValueError:
        return False


def timestamp(value):
    if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", value) is None:
        raise ValueError("checked_at")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def parse(raw):
    if len(raw) > LIMIT:
        raise ValueError("oversized evidence")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def verified(kind, details, deployment):
    if not isinstance(details, dict):
        return False
    if kind == "stage":
        count = details.get("checks_passed")
        return details.get("integrity_verified") is True and type(count) is int and count >= 11
    if kind == "browser":
        turns = details.get("real_turns")
        return (details.get("owner_authenticated") is True and details.get("ordinary_entry") is True
                and details.get("observed_deployment_id") == deployment
                and type(turns) is int and turns >= 2)
    if kind == "live":
        return (details.get("nonempty_backend_response") is True and details.get("no_hold") is True
                and details.get("observed_deployment_id") == deployment)
    previous = details.get("restored_deployment_id")
    return (details.get("rehearsed") is True and details.get("restored_entry_healthy") is True
            and commit(previous) and previous != deployment)


def evaluate(evidence, deployment, target, now=None):
    if not commit(deployment) or not origin(target):
        return ["INPUT:INVALID_EXPECTATION"]
    if not isinstance(evidence, dict) or set(evidence) - KINDS:
        return ["INPUT:INVALID_SCHEMA"]
    now = now or datetime.now(timezone.utc)
    errors = []
    for kind in sorted(KINDS):
        if kind not in evidence:
            errors.append(kind + ":MISSING")
            continue
        row = evidence[kind]
        if not isinstance(row, dict) or set(row) != COMMON:
            errors.append(kind + ":INVALID_SCHEMA")
            continue
        status = row["status"]
        if status != "PASS":
            errors.append(kind + ":" + (status if status in ("FAIL", "HOLD", "NOT_RUN") else "INVALID_STATUS"))
            continue
        if row["deployment_id"] != deployment or row["target"] != target:
            errors.append(kind + ":MISMATCH")
            continue
        try:
            age = now - timestamp(row["checked_at"])
        except (ValueError, OverflowError):
            errors.append(kind + ":INVALID_TIMESTAMP")
            continue
        if age > MAX_AGE or age < -CLOCK_SKEW:
            errors.append(kind + ":STALE_OR_FUTURE")
        elif not verified(kind, row["details"], deployment):
            errors.append(kind + ":UNPROVEN")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deployment-id", required=True, help="Expected full Git commit, not taken from evidence")
    parser.add_argument("--target", required=True, help="Expected candidate HTTPS origin, not taken from evidence")
    args = parser.parse_args()
    try:
        reasons = evaluate(parse(sys.stdin.buffer.read(LIMIT + 1)), args.deployment_id, args.target)
    except (ValueError, RecursionError, OSError):
        reasons = ["INPUT:UNREADABLE_OR_INVALID"]
    print(json.dumps({"decision": "HOLD" if reasons else "READY_FOR_REVIEW", "reasons": reasons}))
    return 1 if reasons else 0


if __name__ == "__main__":
    raise SystemExit(main())
