"""Verified-only staging extension for the existing state/kombank.json (no second bank)."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile

NS = "selfwork_lessons_v1"
KINDS = {"observation", "hypothesis", "proposed", "verified"}


def _text(x):
    return isinstance(x, str) and 0 < len(x.strip()) <= 500


def _tags(x):
    return isinstance(x, list) and len(x) <= 24 and all(_text(v) for v in x) and len(set(x)) == len(x)


@contextmanager
def _edit(path):
    path = Path(path)
    if path.name != "kombank.json":
        raise ValueError("use the existing kombank.json")
    with open(path.with_suffix(".json.lock"), "a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            with path.open(encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            data = {}
        if type(data) is not dict:
            raise ValueError("invalid bank root")
        yield data
        fd, tmp = tempfile.mkstemp(prefix=".kombank-", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(data, out, ensure_ascii=False, allow_nan=False, sort_keys=True)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, path)
            d = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(d)
            finally:
                os.close(d)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)


def _ns(data):
    section = data.setdefault(NS, {"history": [], "recent": []})
    if type(section) is not dict or set(section) != {"history", "recent"} or any(
        type(section[k]) is not list for k in ("history", "recent")
    ):
        raise ValueError("invalid lesson namespace")
    return section


def _check(event):
    fields = {"id", "task_id", "spec_id", "kind", "applies", "excludes", "cause",
              "patch_ref", "outcome", "model_role", "runtime_ms", "cost_micros",
              "review_receipt", "evidence", "supersedes"}
    if type(event) is not dict or set(event) != fields:
        raise ValueError("invalid event fields")
    if any(not _text(event[k]) for k in ("id", "task_id", "spec_id", "cause", "model_role")):
        raise ValueError("missing compact provenance")
    if not isinstance(event["kind"], str) or event["kind"] not in KINDS or not all(
        _tags(event[k]) for k in ("applies", "excludes", "evidence")
    ):
        raise ValueError("invalid kind or scope")
    if any(type(event[k]) is not int or event[k] < 0 for k in ("runtime_ms", "cost_micros")):
        raise ValueError("invalid measurements")
    if event["supersedes"] is not None and not _text(event["supersedes"]):
        raise ValueError("invalid supersedes")
    if any(event[k] is not None and not _text(event[k]) for k in ("patch_ref","outcome","review_receipt")):
        raise ValueError("invalid references")
    if event["kind"] == "verified":
        if not (event["outcome"] == "pass" and event["applies"] and event["patch_ref"]
                and event["review_receipt"] and event["evidence"]):
            raise ValueError("verified requires passing independent evidence")
    elif event["outcome"] == "pass" or event["supersedes"] is not None:
        raise ValueError("unverified event cannot claim success or supersede")


def ingest(path, event, *, verify=None):
    """verify validates provenance and binds receipt/evidence to this exact record."""
    _check(event)
    with _edit(path) as data:
        ns = _ns(data)
        for old in ns["history"]:
            if old["id"] == event["id"]:
                if old != event:
                    raise ValueError("conflicting duplicate event id")
                return False
        if event["kind"] == "verified" and (verify is None or verify(event) is not True):
            raise ValueError("untrusted review/effect evidence")
        if event["supersedes"] is not None and not any(
            x["id"] == event["supersedes"] and x["kind"] == "verified" for x in ns["history"]
        ):
            raise ValueError("unknown verified lesson to supersede")
        ns["history"].append(event)
        ns["recent"] = list(reversed(ns["history"][-50:]))
        return True


def reflect(path, entry):
    """Staged adapter for to_kombank; all writers must share this lock before activation."""
    if type(entry) is not dict:
        raise ValueError("reflection must be an object")
    with _edit(path) as data:
        history = data.get("само_осознание", [])
        if type(history) is not list:
            raise ValueError("invalid reflection section")
        data["само_осознание"] = [entry, *history[:49]]


def retrieve(path, tags):
    """Read verified lessons newest-first; exact applicability and exclusions only."""
    if not _tags(tags):
        raise ValueError("invalid retrieval context")
    with Path(path).open(encoding="utf-8") as f:
        data = json.load(f)
    history = _ns(data)["history"]
    hidden = {e["supersedes"] for e in history if e["kind"] == "verified"}
    got = set(tags)
    return [e for e in reversed(history) if e["kind"] == "verified" and e["id"] not in hidden
            and set(e["applies"]) <= got and not got.intersection(e["excludes"])]
