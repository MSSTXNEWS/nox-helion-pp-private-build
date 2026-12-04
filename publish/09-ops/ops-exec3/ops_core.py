"""NOX Sheet 3 staged safety core. No production hooks or action executors."""
from dataclasses import dataclass
import hashlib
import json
import re
import sqlite3

_SHA = re.compile(r"[a-f0-9]{64}\Z")
_GIT = re.compile(r"[a-f0-9]{40}(?:[a-f0-9]{24})?\Z")
_ID = re.compile(r"[a-zA-Z0-9_.:-]{1,128}\Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Request:
    action_id: str
    task_id: str
    capability: str
    destination: str
    payload_sha: str   # Canonical payload digest calculated by trusted dispatcher.
    risk: str
    writes: bool = False
    external: bool = False
    sources: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Approval:
    binding: str
    key_id: str
    granted_at: int
    expires_at: int
    generation: int


@dataclass(frozen=True)
class Mandate:
    capabilities: frozenset[str]
    expires_at: int
    remaining: int
    revoked: bool = False


def binding(req):
    return digest([req.action_id, req.task_id, req.capability,
                   req.destination, req.payload_sha, req.risk,
                   req.writes, req.external, sorted(req.sources)])


def verdict(req, *, now, generation, stopped=False, owner_away=False,
            dry_run=False, allowed=frozenset(), mandate=None,
            approvals=(), cooldown=60):
    """Pure advisory verdict. Inputs are loaded by trusted server adapters only.

    Approval records here are already authenticated. The dispatcher must enforce
    one-shot consumption and budget deduction atomically, and recheck cancellation.
    """
    if stopped:
        return "HOLD:KILL_SWITCH"
    if (type(now) is not int or type(generation) is not int
            or type(cooldown) is not int or cooldown < 60
            or req.risk not in {"safe", "review", "irreversible"}
            or req.sources - {"trusted", "private", "untrusted"}
            or not _SHA.fullmatch(req.payload_sha)
            or not all(_ID.fullmatch(x) for x in
                       [req.action_id, req.task_id, req.capability])
            or not isinstance(req.destination, str)
            or not req.destination or len(req.destination) > 1024):
        return "HOLD:INVALID_REQUEST"
    if req.capability not in allowed:
        return "HOLD:CAPABILITY"
    if mandate is not None and (mandate.revoked or now >= mandate.expires_at
                                 or mandate.remaining <= 0
                                 or req.capability not in mandate.capabilities):
        return "HOLD:MANDATE"
    if dry_run:
        return "DRY_RUN"
    if owner_away and (req.writes or req.external or req.risk != "safe"):
        return "HOLD:OWNER_AWAY"
    if req.external and {"private", "untrusted"}.issubset(req.sources):
        return "HOLD:ISOLATE_DATA"
    if "untrusted" in req.sources and (req.writes or req.external):
        return "HOLD:QUARANTINED_SOURCE"
    if req.risk == "safe" and not req.writes and not req.external:
        return "READY:READ_ONLY"
    key = binding(req)
    approved = {a.key_id for a in approvals
                if _ID.fullmatch(a.key_id) and a.binding == key
                and a.generation == generation
                and a.granted_at <= now < a.expires_at}
    if req.risk == "irreversible":
        eligible = {a.key_id for a in approvals
                    if a.key_id in approved and a.binding == key
                    and a.generation == generation and a.granted_at <= now-cooldown
                    and now < a.expires_at}
        if len(eligible) < 2:
            return "HOLD:DUAL_APPROVAL_AND_COOLDOWN"
    elif not approved:
        return "HOLD:APPROVAL"
    return "READY:REVIEWED"


def role_status(*, discovered=False, artifact=False, contract=False,
                consumer=False, quality=False, activated=False, fresh=False):
    """Only contiguous evidence advances the role; stale runtime is not LIVE."""
    stage = "NOT_RUN"
    for flag, next_stage in [(discovered, "DISCOVERED"), (artifact, "ARTIFACT_OK"),
                             (contract, "CONTRACT_OK"), (consumer and fresh, "SERVING"),
                             (quality, "QUALITY_PASS"), (activated, "ACTIVE")]:
        if flag is not True:
            break
        stage = next_stage
    return stage


def stage2_status(*, failed=False, stopped=False, missing=(), finished=False):
    if failed:
        return "failed"
    if stopped:
        return "stopped"
    if missing or not finished:
        return "partial"
    return "completed"


def deployment_status(*, configured=False, static=False, staged=False,
                      consumer=False, result_verified=False, rollback_verified=False):
    if staged and consumer and result_verified and rollback_verified:
        return "VERIFIED_INTEGRATION"
    if staged:
        return "STAGED"
    if static:
        return "STATIC_READY"
    return "CONFIGURED_ONLY" if configured else "NOT_RUN"


def evidence_status(evidence, verify):
    """Return terminal result from pinned postcondition verifier, never stdout."""
    fields = ("task_id", "run_id", "request_id", "profile", "verifier_version")
    try:
        if (not all(isinstance(evidence.get(f), str) and _ID.fullmatch(evidence[f]) for f in fields)
                or not _GIT.fullmatch(evidence["git_sha"])
                or type(evidence["started_at"]) is not int
                or type(evidence["completed_at"]) is not int
                or evidence["completed_at"] < evidence["started_at"]
                or type(evidence["command_exit"]) is not int
                or not isinstance(evidence["artifact_hashes"], dict)
                or not evidence["artifact_hashes"]
                or not all(_ID.fullmatch(k) and _SHA.fullmatch(v)
                           for k, v in evidence["artifact_hashes"].items())
                or not isinstance(evidence["independent_postcondition"], str)
                or not _ID.fullmatch(evidence["independent_postcondition"])):
            return "HOLD:INVALID_EVIDENCE"
    except (AttributeError, KeyError, TypeError):
        return "HOLD:INVALID_EVIDENCE"
    if evidence["command_exit"] != 0:
        return "FAIL:COMMAND_EXIT"
    try:
        outcome = verify(evidence)
    except Exception:
        return "HOLD:VERIFIER_ERROR"
    if outcome is True:
        return "SUCCESS"
    if outcome is False:
        return "FAIL:POSTCONDITION"
    return "HOLD:POSTCONDITION_UNKNOWN"


class EvidenceJournal:
    """Append-only SQLite interface; externally retain the returned head.

    Local triggers stop accidental SQL mutations. A host administrator can
    rewrite local records; only a separately retained checkpoint detects that.
    """

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS ops_evidence_v1(
            seq INTEGER PRIMARY KEY, body TEXT NOT NULL, prev TEXT NOT NULL,
            hash TEXT NOT NULL UNIQUE);
        CREATE TRIGGER IF NOT EXISTS ops_evidence_no_update_v1
        BEFORE UPDATE ON ops_evidence_v1 BEGIN SELECT RAISE(ABORT,'append only'); END;
        CREATE TRIGGER IF NOT EXISTS ops_evidence_no_delete_v1
        BEFORE DELETE ON ops_evidence_v1 BEGIN SELECT RAISE(ABORT,'append only'); END;
        """)

    def close(self):
        self.db.close()

    def append(self, event):
        body = canonical(event)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT seq, hash FROM ops_evidence_v1 ORDER BY seq DESC LIMIT 1").fetchone()
            seq, prev = (row[0]+1, row[1]) if row else (1, "0"*64)
            head = digest([seq, prev, body])
            self.db.execute("INSERT INTO ops_evidence_v1 VALUES (?,?,?,?)", (seq, body, prev, head))
        return seq, head

    def verify(self, anchor=None):
        expected, prev = 1, "0"*64
        if anchor is not None and (not isinstance(anchor, tuple) or len(anchor) != 2):
            return False
        matched = anchor is None or anchor == (0, prev)
        for seq, body, link, head in self.db.execute("SELECT * FROM ops_evidence_v1 ORDER BY seq"):
            if seq != expected or link != prev or head != digest([seq, prev, body]):
                return False
            if anchor == (seq, head):
                matched = True
            expected, prev = seq+1, head
        return matched

def check_ui_claims(*, disclosure=False, live_badge=False, status="NOT_RUN",
                    copy="", notification=""):
    """Targeted regression checks for owner-approved copy fixtures; not e2e."""
    findings = []
    if not disclosure:
        findings.append("MISSING_AI_DISCLOSURE")
    if live_badge and status not in {"SERVING", "QUALITY_PASS", "ACTIVE"}:
        findings.append("FALSE_LIVE")
    if re.search(r"я живой|я живая|чувствую по[- ]настоящему|i am truly alive",
                 copy.casefold()):
        findings.append("UNSUPPORTED_PERSONHOOD_CLAIM")
    if re.search(r"ты меня бросил|ты меня бросила|подвед[её]шь меня|don't break your streak",
                 notification.casefold()):
        findings.append("MANIPULATIVE_NOTICE")
    return tuple(findings)
