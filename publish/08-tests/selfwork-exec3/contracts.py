"""Pure Selfwork staging contracts; no execution, network, or persistence."""
import hashlib
import json
import re
from pathlib import PurePosixPath

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
TOOLS = frozenset(("read_repo", "edit_staging", "verify_staging"))
STATES = ("queued", "leased", "running", "patch_ready", "verified", "reviewed", "accepted")


def digest(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def required(value, label, pattern=None, limit=1024):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label}: missing or invalid text")
    if pattern is not None and not pattern.fullmatch(value):
        raise ValueError(f"{label}: invalid format")
    return value


def file_scope(value):
    required(value, "scope item", limit=400)
    p = PurePosixPath(value)
    if p.is_absolute() or str(p) != value or "\\" in value or any(ord(c) < 32 or ord(c) == 127 for c in value) or any(x in (".", "..", ".git") for x in value.split("/")):
        raise ValueError("scope item: expected canonical repository path")
    return value


def unique(items, label, validate, max_items=100):
    if not isinstance(items, (list, tuple)) or not items or len(items) > max_items:
        raise ValueError(f"{label}: expected non-empty bounded list")
    return sorted(set(validate(v) for v in items))


def task_packet(*, task_id, canon_id, source_file_id, base_commit, goal, scope,
                expected, failure_example, acceptance_ids, tools, source_revision=None,
                export_sha256=None):
    task_id = required(task_id, "task ID", ID)
    if source_revision is None and export_sha256 is None:
        raise ValueError("need a Drive revision or SHA-256 of exact export")
    if source_revision is not None:
        required(source_revision, "source revision", limit=250)
    if export_sha256 is not None:
        required(export_sha256, "export SHA256", SHA)
    tool_names = unique(tools, "tools", lambda v: required(v, "tool", ID))
    if not set(tool_names) <= TOOLS:
        raise ValueError("tool not permitted in staging")
    public = {
        "task_id": task_id, "canon_id": required(canon_id, "canon ID", ID),
        "base_commit": required(base_commit, "base commit", COMMIT),
        "goal": required(goal, "goal", limit=4000).strip(),
        "scope": unique(scope, "scope", file_scope),
        "expected": required(expected, "expected outcome", limit=4000).strip(),
        "failure_example": required(failure_example, "failure example", limit=4000).strip(),
        "acceptance_ids": unique(acceptance_ids, "acceptance IDs", lambda v: required(v, "acceptance ID", ID)),
        "tools": tool_names,
    }
    source = {"file_id": required(source_file_id, "source file", ID),
              "revision": source_revision, "export_sha256": export_sha256}
    packet = {"public": public, "source": source, "mode": "staging", "schema": "nox.selfwork.spec.v1"}
    packet["spec_sha256"] = digest(packet)
    return packet


def validate_packet(packet):
    if not isinstance(packet, dict):
        raise ValueError("invalid packet")
    spec = required(packet.get("spec_sha256"), "spec hash", SHA)
    body = {k: packet[k] for k in ("public", "source", "mode", "schema")}
    if body["mode"] != "staging" or body["schema"] != "nox.selfwork.spec.v1":
        raise ValueError("wrong packet mode or schema")
    if digest(body) != spec:
        raise ValueError("task packet hash mismatch")
    return spec


def solver_view(packet):
    """Only trusted, explicitly mapped top-level public fields are projected."""
    validate_packet(packet)
    p = packet["public"]
    return {
        "task_id": required(p["task_id"], "task ID", ID),
        "spec_sha256": required(packet["spec_sha256"], "spec hash", SHA),
        "base_commit": required(p["base_commit"], "base commit", COMMIT),
        "goal": required(p["goal"], "goal", limit=4000),
        "scope": unique(p["scope"], "scope", file_scope),
        "expected": required(p["expected"], "expected", limit=4000),
        "acceptance_ids": unique(p["acceptance_ids"], "acceptance IDs", lambda v: required(v, "acceptance ID", ID)),
        "tools": unique(p["tools"], "tools", lambda v: required(v, "tool", ID)),
    }


def run_id(packet):
    validate_packet(packet)
    return digest({"task_id": packet["public"]["task_id"], "spec_sha256": packet["spec_sha256"]})


def gate_transition(old, new):
    """Validate a state edge; existing state-store writer must make it atomic."""
    if old not in STATES or new not in STATES or STATES.index(new) != STATES.index(old) + 1:
        raise ValueError("illegal state transition")
    return new


def verified_lesson(packet, evidence, *, reason, applicability, exclusions=()):
    """Build a lesson after an authenticated caller validates evidence origins."""
    spec = validate_packet(packet)
    patch = required(evidence.get("patch_commit"), "patch commit", COMMIT)
    if not (evidence.get("spec_sha256") == spec and evidence.get("tested_commit") == patch
            and evidence.get("reviewed_commit") == patch and evidence.get("accepted_commit") == patch):
        raise ValueError("evidence does not match the same spec and commit")
    if evidence.get("outcome") != "PASS" or evidence.get("kind") != "behavioral":
        raise ValueError("requires behavioral PASS, not review-ready or syntax-only")
    ex = required(evidence.get("executor_family"), "executor family", ID)
    ver = required(evidence.get("verifier_family"), "verifier family", ID)
    if ex.casefold() == ver.casefold():
        raise ValueError("verifier not independent by declared family")
    checks = unique(evidence.get("passed_acceptance_ids"), "passed tests", lambda v: required(v, "acceptance ID", ID))
    if not set(packet["public"]["acceptance_ids"]) <= set(checks):
        raise ValueError("incomplete acceptance coverage")
    return {
        "status": "verified", "task_id": packet["public"]["task_id"], "spec_sha256": spec,
        "patch_commit": patch, "evidence_id": required(evidence.get("evidence_id"), "evidence ID", ID),
        "environment_sha256": required(evidence.get("environment_sha256"), "environment hash", SHA),
        "review_receipt_id": required(evidence.get("review_receipt_id"), "review receipt ID", ID),
        "acceptance_receipt_id": required(evidence.get("acceptance_receipt_id"), "acceptance receipt ID", ID),
        "verifier_family": ver, "executor_family": ex, "acceptance_ids": checks,
        "reason": required(reason, "reason", limit=1500),
        "applicability": required(applicability, "applicability", limit=1500),
        "exclusions": unique(exclusions, "exclusions", lambda v: required(v, "exclusion", limit=400)) if exclusions else [],
    }


def eligible_profiles(profiles, *, role, language, excluded_ids, forbidden_family=None):
    """Conservative shortlist; unknown health or unproven skill is not ready."""
    ranked = []
    skipped = {}
    seen = set()
    for profile in sorted(profiles, key=lambda p: p["id"]):
        name = required(profile["id"], "profile ID", ID)
        if name in excluded_ids or profile.get("checkpoint") in excluded_ids:
            skipped[name] = "excluded"
            continue
        if profile.get("healthy") is not True:
            skipped[name] = "health_not_confirmed"
            continue
        if profile.get("license_accepted") is not True or not profile.get("runtime_profile"):
            skipped[name] = "profile_incomplete"
            continue
        if not profile.get("family") or not profile.get("checkpoint") or (
                forbidden_family and profile["family"].casefold() == forbidden_family.casefold()):
            skipped[name] = "independence_not_confirmed"
            continue
        if profile.get("evidence", {}).get(role, {}).get(language) != "PASS":
            skipped[name] = "role_language_not_proven"
            continue
        if profile["checkpoint"] in seen:
            skipped[name] = "checkpoint_alias"
            continue
        seen.add(profile["checkpoint"])
        ranked.append(name)
    return ranked, skipped
