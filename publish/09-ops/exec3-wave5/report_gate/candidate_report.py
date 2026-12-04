"""Offline NOX canary receipt validation. No service or model is contacted."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
import re
import stat


PREFIX = b"NOX/canary-report/v1\0"
ID = re.compile(r"[A-Za-z0-9._-]{1,128}", re.ASCII)
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}", re.ASCII)
HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z", re.ASCII)
LIMIT = 64 * 1024
POLICY = {"schema","profile","run_id","producer","instance","source_revision","artifacts","key_sha256",
          "model","isolation_runner","expected_probes","not_before","expires_at"}
REPORT = {"schema","mode","run_id","producer","instance","source_revision","artifacts","status","started_at",
          "finished_at","isolation","calls"}
ISOLATION = {"runner","bind_host","isolated_state","working_service_unchanged","healthy_before",
             "healthy_after","candidate_started_at","candidate_stopped_at","evidence_sha256"}
CALL = {"kind","model","request_sha256","answer_sha256","generation_id","backend_event_sha256",
        "started_at","finished_at","status","prompt_tokens","generated_tokens"}


class Hold(ValueError):
    pass


def check(ok, reason="INVALID_INPUT"):
    if not ok:
        raise Hold(reason)


def field(obj, names):
    return type(obj) is dict and obj.keys() == names


def exact(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def ts(value):
    check(exact(value, UTC), "TIMESTAMP")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        raise Hold("TIMESTAMP") from None


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def authenticate(key, report):
    """Only the independently trusted observing producer may use the live key."""
    check(type(key) is bytes and len(key) == 32)
    return {"report":report, "hmac_sha256":hmac.new(key, PREFIX + canonical(report), "sha256").hexdigest()}


def _artifact_pins(obj):
    return (type(obj) is dict and 1 <= len(obj) <= 64
            and all(exact(k, ID) and exact(v, HEX) for k, v in obj.items()))


def validate(policy, packet, key, *, now=None):
    """Returns an authenticated-producer verdict, not independent observation."""
    now = now or datetime.now(timezone.utc)
    try:
        check(field(policy, POLICY) and policy["schema"] == "nox.canary.policy.v1")
        check(policy["profile"] in ("LIVE", "FIXTURE"))
        for f in ("run_id", "producer", "instance", "model", "isolation_runner"):
            check(exact(policy[f], ID))
        check(exact(policy["source_revision"], SHA) and _artifact_pins(policy["artifacts"]))
        before, expires = ts(policy["not_before"]), ts(policy["expires_at"])
        check(before < expires <= before + timedelta(hours=1) and before <= now <= expires,
              "RUN_WINDOW")
        check(type(key) is bytes and len(key) == 32 and exact(policy["key_sha256"], HEX)
              and hmac.compare_digest(hashlib.sha256(key).hexdigest(), policy["key_sha256"]),
              "UNTRUSTED_PRODUCER")
        check(field(packet, {"report","hmac_sha256"}) and exact(packet["hmac_sha256"], HEX))
        report = packet["report"]
        check(field(report, REPORT) and report["schema"] == "nox.canary.report.v1")
        signature = authenticate(key, report)["hmac_sha256"]
        check(hmac.compare_digest(packet["hmac_sha256"], signature), "UNTRUSTED_PRODUCER")
        check(policy["profile"] == "LIVE" and report["mode"] == "LIVE", "FIXTURE_OR_NONLIVE")
        check(all(report[f] == policy[f] for f in ("run_id","producer","instance","source_revision","artifacts")),
              "DEPLOYMENT_IDENTITY")
        check(report["status"] == "PASS", "PRODUCER_DID_NOT_PASS")
        started, finished = ts(report["started_at"]), ts(report["finished_at"])
        check(before <= started < finished <= now <= expires and now-finished <= timedelta(minutes=10), "STALE_REPORT")
        isolation = report["isolation"]
        check(field(isolation, ISOLATION) and isolation["runner"] == policy["isolation_runner"]
              and isolation["bind_host"] == "127.0.0.1" and exact(isolation["evidence_sha256"], HEX)
              and all(isolation[f] is True for f in ("isolated_state","working_service_unchanged","healthy_before","healthy_after")),
              "ISOLATION")
        cursor, down = ts(isolation["candidate_started_at"]), ts(isolation["candidate_stopped_at"])
        check(started <= cursor < down <= finished, "TIMESTAMP")
        calls, pins = report["calls"], policy["expected_probes"]
        check(type(calls) is list and type(pins) is list and len(calls) == len(pins) == 2, "MODEL_EVIDENCE")
        run_ids, events, probes = set(), set(), set()
        for call, pin in zip(calls, pins):
            check(field(call, CALL) and field(pin, {"request_sha256","answer_sha256"}), "MODEL_EVIDENCE")
            check(call["kind"] == "real_local_model" and call["model"] == policy["model"] and call["status"] == "PASS"
                  and type(call["generated_tokens"]) is int and call["generated_tokens"] > 0
                  and type(call["prompt_tokens"]) is int and call["prompt_tokens"] > 0
                  and exact(call["generation_id"], ID) and exact(call["backend_event_sha256"], HEX),
                  "MODEL_EVIDENCE")
            check(all(exact(pin[f], HEX) and call[f] == pin[f] for f in pin), "MODEL_EVIDENCE")
            since, until = ts(call["started_at"]), ts(call["finished_at"])
            check(cursor <= since < until <= down, "TIMESTAMP")
            cursor = until
            run_ids.add(call["generation_id"])
            events.add(call["backend_event_sha256"])
            probes.add(call["request_sha256"])
        check(len(run_ids) == len(events) == len(probes) == 2, "MODEL_EVIDENCE")
    except Hold as exc:
        return str(exc)
    except (TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        return "INVALID_INPUT"
    return "PASS_ATTESTED_LIVE"


def private_file(path, maximum=LIMIT):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        check(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and meta.st_uid == os.geteuid()
              and not meta.st_mode & 0o077 and meta.st_size <= maximum)
        value = f.read(maximum + 1)
    check(len(value) <= maximum)
    return value


def decode(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            check(k not in result)
            result[k] = v
        return result

    def reject(_):
        raise Hold("INVALID_INPUT")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy", required=True, help="trusted, owner-only policy JSON")
    p.add_argument("--report", required=True, help="owner-only authenticated report JSON")
    p.add_argument("--key", required=True, help="owner-only live or fixture key, lowercase hex")
    args = p.parse_args(argv)
    try:
        policy = decode(private_file(args.policy))
        packet = decode(private_file(args.report))
        encoded = private_file(args.key, 65).removesuffix(b"\n").decode("ascii")
        check(exact(encoded, HEX))
        result = validate(policy, packet, bytes.fromhex(encoded))
    except (OSError, ValueError, TypeError, RecursionError, UnicodeError):
        result = "INVALID_INPUT"
    print(json.dumps({"decision":result, "independent_observation":False}, separators=(",", ":")))
    return 0 if result == "PASS_ATTESTED_LIVE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
