"""Bounded project-local council. Input and output are data for the ordinary NOX body.

The host owns the participant catalog and both callbacks. A review uses schema
nox.council.review/v1 and four arrays: claims (id,text,evidence_ids), conflicts
(id,claims, exactly two IDs), hypotheses and questions (id,text). Local claim IDs
are scoped to one review. Subsequent reviews can reference canonical claim IDs
from request.context. The verification service binds each evidence ID to the
exact claim bytes; a positive result is an explicit trusted-host attestation.
"""
import asyncio
import hashlib
import json
import math
import os
import re
import stat
import time
import unicodedata
from pathlib import Path

IDENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,95}\Z")
WIRE_LIMIT = 128 * 1024


def identifier(value):
    return isinstance(value, str) and bool(IDENT.fullmatch(value))


def plain(value, limit):
    return isinstance(value, str) and 0 < len(value) <= limit and bool(value.strip())


def stable_id(kind, value):
    normalized = " ".join(unicodedata.normalize("NFKC", value).casefold().split()).strip(" ?!.")
    return kind + "-" + hashlib.sha256(normalized.encode()).hexdigest()[:24]


def bounded_integer(value, minimum, maximum):
    return type(value) is int and minimum <= value <= maximum


def fresh(worker):
    now = time.time()
    since, until = worker.get("verified_at", 0), worker.get("expires_at", 2**62)
    return (type(since) is int and type(until) is int and since <= now < until
            and worker.get("verified") is True)


def review(value):
    keys = {"claims", "conflicts", "hypotheses", "questions"}
    if (not isinstance(value, dict) or set(value) != keys | {"schema"}
            or value["schema"] != "nox.council.review/v1"):
        raise ValueError("review_schema")
    for field in keys:
        items = value[field]
        if type(items) is not list or len(items) > 8:
            raise ValueError("review_size")
        ids = set()
        for obj in items:
            expected = {"id", "claims"} if field == "conflicts" else {"id", "text"}
            if field == "claims":
                expected.add("evidence_ids")
            if (not isinstance(obj, dict) or set(obj) != expected or not identifier(obj["id"])
                    or obj["id"] in ids):
                raise ValueError("review_item")
            ids.add(obj["id"])
            if "text" in expected and not plain(obj["text"], 1200):
                raise ValueError("review_text")
            if field in ("claims", "conflicts"):
                refs = obj["evidence_ids" if field == "claims" else "claims"]
                if (type(refs) is not list or not 1 <= len(refs) <= 4
                        or not all(identifier(x) for x in refs) or len(set(refs)) != len(refs)
                        or (field == "conflicts" and len(refs) != 2)):
                    raise ValueError("review_refs")
    return value


class WaveEnd(Exception):
    pass


async def interruptible(coroutine, deadline, stop):
    """STOP and the absolute run deadline apply even while waiting for a verifier."""
    task = asyncio.ensure_future(coroutine)
    try:
        while True:
            if stop and stop():
                raise WaveEnd("stopped")
            left = deadline - time.monotonic()
            if left <= 0:
                raise WaveEnd("deadline")
            await asyncio.wait({task}, timeout=min(left, .05))
            if task.done():
                if stop and stop():
                    raise WaveEnd("stopped")
                if time.monotonic() >= deadline:
                    raise WaveEnd("deadline")
                return task.result()
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def adaptive_run(summary, registered, infer, verify, *, max_waves=7, max_models=5,
                       max_seconds=20.0, stop=None, project="NOX", on_wave=None):
    if (not plain(summary, 6000) or not identifier(project)
            or not bounded_integer(max_waves, 1, 20) or not bounded_integer(max_models, 1, 10)
            or type(max_seconds) not in (int, float) or not math.isfinite(max_seconds)
            or not 0 < max_seconds <= 3600 or type(registered) not in (list, tuple)
            or len(registered) > 100 or not callable(infer) or not callable(verify)
            or (on_wave is not None and not callable(on_wave))):
        raise ValueError("invalid_council_configuration")
    catalog = {}
    for row in registered:
        if not isinstance(row, dict) or row.get("project") != project or not identifier(row.get("id")):
            continue
        if row["id"] in catalog:
            raise ValueError("duplicate_worker_id")
        if fresh(row):
            catalog[row["id"]] = row
    workers = list(catalog)[:max_models]
    result = {"schema":"nox.council.result/v1", "author":"body", "eligible_workers":workers,
              "waves":[], "calls":0, "verification_calls":0, "reason":"no_verified_workers",
              "claims":[], "conflicts":[], "hypotheses":[], "unresolved_questions":[]}
    claims, conflicts, hypotheses, questions = {}, {}, {}, {}
    initial = {"id":stable_id("q", summary), "text":summary}
    focus, asked = initial, set()
    deadline = time.monotonic() + max_seconds
    verification_limit = asyncio.Semaphore(max(1, max_models))
    true_evidence = set()

    async def attest(pair):
        async with verification_limit:
            if (stop and stop()) or time.monotonic() >= deadline:
                return False
            result["verification_calls"] += 1
            text, eid = pair
            try:
                ok = await verify(eid, text) is True
            except Exception:
                return False
            if ok:
                true_evidence.add(pair)
            return ok

    async def examine(worker_id, request, wave_attestations):
        try:
            report = review(await infer(worker_id, request))
        except Exception:
            return None, "invalid_or_unavailable_review"

        async def check(claim, eid):
            pair = (claim["text"], eid)
            if pair in true_evidence:
                return True
            # One verifier operation per exact pair in a wave, even when every worker
            # reports the same source concurrently. Failed probes may retry next wave.
            if pair not in wave_attestations:
                wave_attestations[pair] = asyncio.create_task(attest(pair))
            return await wave_attestations[pair]

        refs = [(claim, eid) for claim in report["claims"] for eid in claim["evidence_ids"]]
        verdicts = await asyncio.gather(*(check(claim, eid) for claim, eid in refs))
        validated = {}
        for (claim, eid), ok in zip(refs, verdicts):
            if ok:
                validated.setdefault(claim["id"], []).append(eid)
        return (report, validated), None

    for number in range(1, max_waves + 1):
        if stop and stop():
            result["reason"] = "stopped"
            break
        active = [key for key in workers if fresh(catalog[key])]
        if not active:
            result["reason"] = "no_verified_workers"
            break
        asked.add(focus["id"])
        # Bounded snapshots are neutral evidence data. Each backend receives its own copy.
        context = {"claims":list(claims.values())[-16:], "conflicts":list(conflicts.values())[-8:],
                   "hypotheses":list(hypotheses.values())[-8:]}
        tasks = []
        wave_attestations = {}
        for worker_id in active:
            req = {"schema":"nox.council.request/v1", "project":project, "worker_id":worker_id,
                   "wave":number, "summary":summary, "question":focus, "context":context}
            tasks.append(examine(worker_id, json.loads(json.dumps(req)), wave_attestations))
        result["calls"] += len(active)
        frame = {"number":number, "question":dict(focus), "worker_ids":active, "gain":0, "errors":{}}
        result["waves"].append(frame)
        try:
            batch = await interruptible(asyncio.gather(*tasks), deadline, stop)
        except WaveEnd as exc:
            result["reason"] = str(exc)
            break

        # Merge only complete waves. Unverified records cannot authorize claims or conflicts.
        proposal_gain = 0
        for worker_id, (entry, error) in zip(active, batch):
            if error or not fresh(catalog[worker_id]):
                frame["errors"][worker_id] = error or "registration_expired"
                continue
            report, verified = entry
            aliases = {}
            for claim in report["claims"]:
                sources = verified.get(claim["id"], [])
                if not sources:
                    frame["errors"].setdefault(worker_id, "unverified_claim")
                    continue
                # Different literal claims may normalize to identical prose. Keep statements
                # separate if their exact bytes differ: a verifier certifies those bytes.
                cid = "c-" + hashlib.sha256(claim["text"].encode()).hexdigest()[:24]
                aliases[claim["id"]] = cid
                stored = claims.setdefault(cid, {"id":cid, "text":claim["text"], "evidence_ids":[]})
                new_sources = set(sources).difference(stored["evidence_ids"])
                stored["evidence_ids"].extend(sorted(new_sources))
                frame["gain"] += len(new_sources)
            for item in report["conflicts"]:
                pair = sorted({aliases.get(k, k) for k in item["claims"]})
                if len(pair) != 2 or not all(k in claims for k in pair):
                    frame["errors"].setdefault(worker_id, "unknown_conflict_endpoint")
                    continue
                xid = stable_id("x", "|".join(pair))
                if xid not in conflicts:
                    conflicts[xid] = {"id":xid, "claims":pair, "status":"reported_disagreement"}
                    frame["gain"] += 1
            for key, dest, prefix in (("hypotheses", hypotheses, "h"), ("questions", questions, "q")):
                for item in report[key]:
                    item_id = stable_id(prefix, item["text"])
                    if item_id not in dest and item_id != initial["id"]:
                        dest[item_id] = {"id":item_id, "text":item["text"]}
                        proposal_gain += 1
        if on_wave is not None:
            # The observer receives a copy. Telemetry failure cannot change synthetic evidence.
            try:
                on_wave(json.loads(json.dumps(frame)))
            except Exception:
                frame["observer_error"] = True
        if not claims and not hypotheses and not questions:
            result["reason"] = "no_gain"
            break
        # Allow a first exploratory round to propose a concrete question without promoting
        # its conjectures to facts. Later rounds must yield evidence or a new disagreement.
        if frame["gain"] == 0 and not (number == 1 and proposal_gain):
            result["reason"] = "no_gain"
            break
        if number == max_waves:
            result["reason"] = "wave_limit"
            break
        for conflict in conflicts.values():
            xid = stable_id("q", conflict["id"])
            questions.setdefault(xid, {"id":xid, "text":"Какое проверяемое свидетельство различает "
                                                        + " и ".join(conflict["claims"]) + "?"})
        focus = next((q for q in questions.values() if q["id"] not in asked), None)
        if focus is None and number == 1 and hypotheses:
            h = next(iter(hypotheses.values()))
            focus = {"id":stable_id("q", h["id"]), "text":"Как проверить гипотезу " + h["id"] + "?"}
            questions[focus["id"]] = focus
        if focus is None:
            result["reason"] = "questions_exhausted"
            break

    result.update(claims=list(claims.values()), conflicts=list(conflicts.values()),
                  hypotheses=list(hypotheses.values()),
                  unresolved_questions=[dict(q, attempted=q["id"] in asked) for q in questions.values()])
    return result


async def post_local(port, path, data):
    # Fixed loopback transport with operator-owned ports. No redirects, proxy, DNS or user URLs.
    raw = json.dumps(data, ensure_ascii=False).encode()
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    try:
        headers = (f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Type: application/json\r\n"
                   f"Content-Length: {len(raw)}\r\nConnection: close\r\n\r\n")
        writer.write(headers.encode() + raw)
        await writer.drain()
        head = await reader.readuntil(b"\r\n\r\n")
        lines = head.split(b"\r\n")
        if len(head) > 16384 or lines[0].split()[1:2] != [b"200"]:
            raise ValueError("upstream_status")
        fields = [line.split(b":", 1) for line in lines[1:] if line]
        lengths = [int(v.strip()) for k, v in fields if k.lower() == b"content-length"]
        if len(lengths) != 1 or not 0 < lengths[0] <= WIRE_LIMIT or any(k.lower()==b"transfer-encoding" for k,v in fields):
            raise ValueError("response_framing")
        return json.loads(await reader.readexactly(lengths[0]))
    finally:
        writer.close()


class HostCouncil:
    def __init__(self, config):
        if (not isinstance(config, dict) or config.get("schema") != "nox.council.host/v1"
                or config.get("project") != "NOX" or not bounded_integer(config.get("verifier_port"), 1, 65535)
                or type(config.get("workers")) is not list or not 1 <= len(config["workers"]) <= 100):
            raise ValueError("invalid_host_manifest")
        self.project = config["project"]
        self.max_models = config.get("max_models", 5)
        self.max_waves = config.get("max_waves", 7)
        self.max_seconds = config.get("max_seconds", 20)
        if (not bounded_integer(self.max_models, 2, 10) or not bounded_integer(self.max_waves, 1, 20)
                or type(self.max_seconds) not in (int, float) or not 1 <= self.max_seconds <= 25):
            raise ValueError("invalid_host_budget")
        self.registered = []
        self.ports = {}
        self.verifier_port = config["verifier_port"]
        for w in config["workers"]:
            if (not isinstance(w, dict) or not identifier(w.get("id")) or w["id"] in self.ports
                    or w.get("project") != "NOX" or type(w.get("verified")) is not bool
                    or type(w.get("verified_at")) is not int or type(w.get("expires_at")) is not int
                    or not bounded_integer(w.get("port"), 1, 65535)):
                raise ValueError("invalid_worker_manifest")
            self.ports[w["id"]] = w["port"]
            self.registered.append(w)

    async def infer(self, worker_id, request):
        return await post_local(self.ports[worker_id], "/v1/council/review", request)

    async def verify(self, evidence_id, claim_text):
        sha = hashlib.sha256(claim_text.encode()).hexdigest()
        base = {"project":"NOX","evidence_id":evidence_id,"claim_sha256":sha}
        verdict = await post_local(self.verifier_port, "/v1/council/verify",
                                   dict(base, schema="nox.council.verify/v1", claim_text=claim_text))
        return isinstance(verdict, dict) and verdict.get("schema")=="nox.council.verdict/v1" and (
            verdict.get("verified") is True and all(verdict.get(k)==v for k,v in base.items()))


def from_host_env():
    if os.environ.get("NOX_ADAPTIVE_COUNCIL") != "1":
        return None
    path = Path(os.environ.get("NOX_COUNCIL_MANIFEST", ""))
    if not path.is_absolute():
        raise ValueError("absolute_manifest_required")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as fp:
        info = os.fstat(fp.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022 or info.st_uid not in (0, os.getuid())
                or info.st_size > 16384):
            raise ValueError("manifest_permissions_or_size")
        raw = fp.read(16385)
        if len(raw)>16384:
            raise ValueError("manifest_size")
    return HostCouncil(json.loads(raw))
