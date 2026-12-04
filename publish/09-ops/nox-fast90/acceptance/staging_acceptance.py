"""NOX isolated-staging acceptance records; never applies or executes a patch."""
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import hmac
import json
import os
import re
import stat
import time

PREFIX = b"NOX/isolated-stage-receipt/v1\0"
ZERO = "0" * 64
MAX_AGE = timedelta(minutes=10)
FILE_LIMIT = 4 * 1024 * 1024
LINE_LIMIT = 8192
ID = re.compile(r"[A-Za-z0-9._-]{1,72}\Z", re.ASCII)
SHA = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z", re.ASCII)
HEX = re.compile(r"[a-f0-9]{64}\Z", re.ASCII)
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", re.ASCII)
# Only explicitly isolated code families. No scheduler/control/workflow/build/deploy paths.
PATH = re.compile(r"publish/(?:01-backend|03-memory|04-cascade|08-tests)/"
                  r"(?:[A-Za-z0-9][A-Za-z0-9_.-]*/){1,6}"
                  r"[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:py|js|mjs|ts|tsx)\Z", re.ASCII)
PROPOSAL = {"author", "base", "candidate", "files"}
RECEIPT = {"schema", "author", "verifier", "run_id", "checked_at", "scope", "status",
           "base", "candidate", "manifest_sha256", "evidence_sha256"}
EVENT = {"sequence", "previous_sha256", "event_sha256", "decision", "scope", "accepted_at",
         "author", "verifier", "run_id", "base", "candidate", "manifest_sha256",
         "evidence_sha256", "receipt_sha256"}


class Hold(ValueError):
    """Fail closed without leaking verifier secrets or untrusted receipt fields."""


def need(ok, reason="INVALID_INPUT"):
    if not ok:
        raise Hold(reason)


def match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def fields(obj, names):
    return type(obj) is dict and obj.keys() == names


def stamp(value):
    need(match(UTC, value), "INVALID_TIMESTAMP")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        raise Hold("INVALID_TIMESTAMP") from None


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def manifest_sha256(files):
    need(type(files) is dict and 1 <= len(files) <= 64, "INVALID_MANIFEST")
    for path, digest in files.items():
        need(match(PATH, path) and len(path) <= 180 and match(HEX, digest),
             "PATH_OR_DIGEST_NOT_ALLOWED")
    return sha(files)


def seal(key, report):
    """Verifier-side helper; never give the builder this key."""
    need(type(key) is bytes and len(key) == 32, "UNTRUSTED_VERIFIER")
    return hmac.digest(key, PREFIX + canonical(report), "sha256").hex()


def candidate_record(proposal, packet, current_base, trusted_verifiers, *, now=None):
    """Pure authorization reduction. Current base must come from trusted stage metadata."""
    now = datetime.now(timezone.utc) if now is None else now
    need(isinstance(now, datetime) and now.tzinfo is not None)
    need(fields(proposal, PROPOSAL), "INVALID_PROPOSAL")
    need(match(ID, proposal["author"]) and match(SHA, proposal["base"])
         and match(SHA, proposal["candidate"]) and proposal["candidate"] != proposal["base"],
         "INVALID_PROPOSAL")
    need(match(SHA, current_base) and proposal["base"] == current_base, "BASE_MISMATCH")
    manifest = manifest_sha256(proposal["files"])
    need(fields(packet, {"receipt", "hmac_sha256"}) and match(HEX, packet["hmac_sha256"]),
         "UNTRUSTED_VERIFIER")
    report = packet["receipt"]
    need(fields(report, RECEIPT) and report["schema"] == "nox.isolated-stage.receipt.v1",
         "INVALID_RECEIPT")
    verifier = report["verifier"]
    need(type(trusted_verifiers) is dict and match(ID, verifier) and match(ID, report["run_id"])
         and verifier.casefold() != proposal["author"].casefold(), "INDEPENDENT_VERIFIER_REQUIRED")
    key = trusted_verifiers.get(verifier)
    need(type(key) is bytes and len(key) == 32, "UNTRUSTED_VERIFIER")
    need(all(match(SHA, report[f]) for f in ("base", "candidate"))
         and all(match(HEX, report[f]) for f in ("manifest_sha256", "evidence_sha256"))
         and match(UTC, report["checked_at"]), "INVALID_RECEIPT")
    need(report["scope"] == "isolated-staging" and report["status"] == "PASS",
         "NO_ISOLATED_STAGE_PASS")
    need(hmac.compare_digest(seal(key, report), packet["hmac_sha256"]), "UNTRUSTED_VERIFIER")
    need(report["author"] == proposal["author"] and report["base"] == current_base
         and report["candidate"] == proposal["candidate"]
         and hmac.compare_digest(report["manifest_sha256"], manifest), "RECEIPT_IDENTITY_MISMATCH")
    checked = stamp(report["checked_at"])
    need(timedelta(0) <= now - checked <= MAX_AGE, "STALE_OR_FUTURE_RECEIPT")
    return {"decision": "ACCEPTED_ISOLATED_STAGING_ONLY", "scope": "isolated-staging",
            "accepted_at": now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "author": proposal["author"], "verifier": verifier, "run_id": report["run_id"],
            "base": current_base, "candidate": proposal["candidate"], "manifest_sha256": manifest,
            "evidence_sha256": report["evidence_sha256"], "receipt_sha256": sha(packet)}


def _unique(items):
    result = {}
    for key, value in items:
        need(key not in result, "LEDGER_INVALID")
        result[key] = value
    return result


def reduce_ledger(raw):
    """Validate the entire local chain and return the immutable recorded events."""
    need(type(raw) is bytes and len(raw) <= FILE_LIMIT, "LEDGER_LIMIT")
    need(not raw or raw.endswith(b"\n"), "TRUNCATED_LEDGER")
    previous, seen_runs, seen_candidates, events = ZERO, set(), set(), []
    for number, line in enumerate(raw.splitlines(), start=1):
        need(0 < len(line) <= LINE_LIMIT, "LEDGER_LIMIT")
        try:
            event = json.loads(line.decode(), object_pairs_hook=_unique)
        except (ValueError, RecursionError, UnicodeError):
            raise Hold("LEDGER_INVALID") from None
        need(fields(event, EVENT) and type(event["sequence"]) is int and event["sequence"] == number
             and event["previous_sha256"] == previous and match(HEX, event["event_sha256"])
             and event["scope"] == "isolated-staging"
             and event["decision"] == "ACCEPTED_ISOLATED_STAGING_ONLY", "LEDGER_INVALID")
        for field in ("author", "verifier", "run_id"):
            need(match(ID, event[field]), "LEDGER_INVALID")
        need(event["author"].casefold() != event["verifier"].casefold()
             and event["base"] != event["candidate"]
             and all(match(SHA, event[f]) for f in ("base", "candidate"))
             and all(match(HEX, event[f]) for f in
                     ("manifest_sha256", "receipt_sha256", "evidence_sha256")), "LEDGER_INVALID")
        stamp(event["accepted_at"])
        expected = sha({k: v for k, v in event.items() if k != "event_sha256"})
        need(hmac.compare_digest(event["event_sha256"], expected), "BROKEN_CHAIN")
        pair = (event["verifier"].casefold(), event["run_id"])
        need(pair not in seen_runs and event["candidate"] not in seen_candidates, "LEDGER_REPLAY")
        seen_runs.add(pair)
        seen_candidates.add(event["candidate"])
        previous = expected
        events.append(event)
    return tuple(events)


def append_acceptance(path, proposal, packet, current_base, trusted_verifiers, *, now=None):
    """Append one local policy event, or return an existing identical acceptance."""
    record = candidate_record(proposal, packet, current_base, trusted_verifiers, now=now)
    flags = os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "rb+", buffering=0) as f:
        meta = os.fstat(f.fileno())
        need(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and meta.st_uid == os.geteuid()
             and not meta.st_mode & 0o077, "UNSAFE_LEDGER")
        until = time.monotonic() + 2.0
        while True:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                need(time.monotonic() < until, "LEDGER_BUSY")
                time.sleep(0.01)
        raw = f.read(FILE_LIMIT + 1)
        events = reduce_ledger(raw)
        for event in events:
            if event["candidate"] == record["candidate"] or (
                    event["verifier"], event["run_id"]) == (record["verifier"], record["run_id"]):
                need(event["receipt_sha256"] == record["receipt_sha256"]
                     and event["author"] == record["author"], "REPLAY_OR_CANDIDATE_CONFLICT")
                return event
        record.update(sequence=len(events) + 1,
                      previous_sha256=events[-1]["event_sha256"] if events else ZERO)
        record["event_sha256"] = sha(record)
        line = canonical(record) + b"\n"
        need(len(raw) + len(line) <= FILE_LIMIT, "LEDGER_LIMIT")
        need(f.write(line) == len(line), "LEDGER_SHORT_WRITE")
        os.fsync(f.fileno())
        return record
