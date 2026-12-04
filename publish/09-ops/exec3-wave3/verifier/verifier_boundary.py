"""SRV-SELFWORK-014-V4-01: public projection and independent verdicts.

This module does not run solvers, candidate code or evaluator tests. Run those
only behind distinct sandbox identities; merely choosing different temp
directories does not isolate a Python callback.
"""
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import re
from pathlib import PurePosixPath


_PUBLIC = frozenset({"id", "source", "bug", "region", "user_action", "files", "red_test", "public_tests"})
_REQUIRED = frozenset({"id", "source", "bug", "region", "user_action", "files", "red_test"})
_PRIVATE = frozenset({"closed_test", "good_fix", "bad_fix", "neighbor_tests", "expected", "expected_outputs",
                      "reference_patch", "gold_patch"})
_SHA = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}", flags=re.ASCII)
_SHA256 = re.compile(r"[a-f0-9]{64}", flags=re.ASCII)
_ID = re.compile(r"[A-Za-z0-9_.-]{1,128}", flags=re.ASCII)
_PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", flags=re.ASCII)
_MAX_BUNDLE = 2 * 1024 * 1024
_REQUIRED_STAGES = frozenset({"review", "red_before", "red_after", "neighbor", "closed"})
_OPTIONAL_STAGES = frozenset({"native_ui", "rollback"})


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _text(value, label, maximum=256 * 1024):
    _require(type(value) is str and 0 < len(value) <= maximum and value.strip() and "\0" not in value,
             "invalid " + label)
    try:
        _require(len(value.encode("utf-8", "strict")) <= maximum, "oversize " + label)
    except UnicodeError:
        raise ValueError("invalid " + label) from None
    return value


def _path(value):
    _require(type(value) is str and len(value) <= 240 and _PATH.fullmatch(value)
             and all(part not in (".", "..") and part != ".git" for part in value.split("/")),
             "invalid public path")
    path = PurePosixPath(value)
    _require(not (path.stem.lower() in _PRIVATE), "reserved evaluator filename")
    return value


def public_payload(public):
    """Serialize only curated public inputs. There is no full-task argument."""
    _require(type(public) is dict and _REQUIRED <= public.keys() <= _PUBLIC, "invalid public schema")
    case = public["id"]
    source = public["source"]
    _require(type(case) is str and _ID.fullmatch(case), "invalid case id")
    _require(source in ("own", "public"), "invalid public source")
    files = public["files"]
    _require(type(files) is dict and 1 <= len(files) <= 64, "invalid public files")
    tests = public.get("public_tests", [])
    _require(type(tests) is list and len(tests) <= 32, "invalid public tests")
    view = {"id": case, "source": source, "bug": _text(public["bug"], "bug"),
            "region": _text(public["region"], "region", 4096),
            "user_action": _text(public["user_action"], "user action"),
            "files": {_path(path): _text(code, "public file") for path, code in files.items()},
            "red_test": _text(public["red_test"], "public red test"),
            "public_tests": [_text(test, "public test") for test in tests]}
    packed = json.dumps(view, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    _require(len(packed) <= _MAX_BUNDLE, "oversize public payload")
    return packed


def _private_texts(value, depth=0):
    _require(depth <= 12, "invalid private shape")
    if type(value) is str:
        yield _text(value, "private text")
    elif type(value) is list or type(value) is tuple:
        for x in value:
            yield from _private_texts(x, depth + 1)
    elif type(value) is dict:
        for key, x in value.items():
            _require(type(key) is str, "invalid private key")
            yield from _private_texts(x, depth + 1)
    elif value is not None and type(value) not in (int, float, bool):
        raise ValueError("invalid private shape")


def verifier_export(public, private):
    """Verifier side only. Never invoke this in the solver's process.

    Stops verbatim duplicate private artifacts before exporting public bytes.
    It cannot identify paraphrases or guarantee that public text was curated.
    """
    _require(type(private) is dict and private.keys() <= _PRIVATE and "closed_test" in private,
             "invalid evaluator schema")
    _text(private["closed_test"], "closed test")
    neighbors = private.get("neighbor_tests")
    _require(type(neighbors) in (tuple, list) and 1 <= len(neighbors) <= 32, "neighbor tests required")
    for test in neighbors:
        _text(test, "neighbor test")
    packed = public_payload(public)
    decoded = json.loads(packed)
    public_contents = [decoded["bug"], decoded["region"], decoded["user_action"], decoded["red_test"],
                       *decoded["files"].keys(), *decoded["files"].values(), *decoded["public_tests"]]
    private_total = 0
    for secret in _private_texts(private):
        private_total += len(secret.encode())
        _require(private_total <= _MAX_BUNDLE, "oversize evaluator material")
        canonical = secret.strip()
        _require(len(canonical) < 16 or not any(canonical in text for text in public_contents),
                 "verbatim evaluator material in public view")
    return packed


class Status(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    TIMEOUT = "HARNESS_TIMEOUT"
    ERROR = "HARNESS_ERROR"
    NOT_RUN = "NOT_RUN"


@dataclass(frozen=True)
class Evidence:
    stage: str
    task_id: str
    revision: str
    environment: str
    public_sha256: str
    status: Status


def verdict(public, *, baseline, combined, environment, proofs, extra=()):
    """Validate metadata on receipts from an independently trusted collector.

    Never interpret solver claims as evidence. Verdict is deliberately not a
    pilot result; it is one task decision on one exact revision/environment.
    """
    packed = public_payload(public)
    case = public["id"]
    digest = hashlib.sha256(packed).hexdigest()
    _require(type(baseline) is str and _SHA.fullmatch(baseline)
             and type(combined) is str and _SHA.fullmatch(combined) and baseline != combined,
             "exact distinct baseline and candidate revisions required")
    _require(type(environment) is str and _SHA256.fullmatch(environment), "environment digest required")
    extra = frozenset(extra)
    _require(extra <= _OPTIONAL_STAGES, "unknown optional stage")
    stages = _REQUIRED_STAGES | extra
    matched = {}
    for proof in proofs:
        if (type(proof) is not Evidence or proof.stage not in stages or proof.stage in matched
                or proof.task_id != case or proof.environment != environment or proof.public_sha256 != digest
                or proof.revision != (baseline if proof.stage in ("red_before", "review") else combined)
                or not isinstance(proof.status, Status)):
            return "HOLD_EVIDENCE_MISMATCH"
        matched[proof.stage] = proof.status
    if Status.TIMEOUT in matched.values():
        return Status.TIMEOUT.value
    if Status.ERROR in matched.values():
        return Status.ERROR.value
    if stages != matched.keys() or Status.NOT_RUN in matched.values():
        return "HOLD_NOT_RUN"
    if matched["review"] is not Status.PASS or matched["red_before"] is not Status.FAIL:
        return "HOLD_INVALID_CONTRACT"
    if matched["red_after"] is not Status.PASS:
        return "UNSOLVED"
    if matched["neighbor"] is not Status.PASS:
        return "REJECT_REGRESSION"
    if matched["closed"] is not Status.PASS:
        return "REJECT_CLOSED"
    if any(matched[stage] is not Status.PASS for stage in extra):
        return "REJECT_REQUIRED_PROBE"
    return "ACCEPTED"
