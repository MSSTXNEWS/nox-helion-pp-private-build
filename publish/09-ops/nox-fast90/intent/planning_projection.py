"""Read-only NOX taskpacket planning and COMBANK advice projection."""
from dataclasses import dataclass
import hashlib
import json
import re


SCHEMA = "nox.task_packet.v1"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:#-]{0,159}", re.ASCII)
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}", re.ASCII)
HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)
PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", re.ASCII)
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", re.ASCII)
ACTIONS = frozenset({"implement", "edit", "fix", "test", "refactor"})
BLOCKED_COMPONENTS = frozenset({
    ".", "..", ".git", ".github", ".ssh", ".aws", ".codex", ".agents", ".env",
})


class PlanningError(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise PlanningError(reason)


def _looks(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def _text(value, label, maximum):
    need(type(value) is str and 0 < len(value) <= maximum and value == value.strip()
         and all(ord(ch) >= 32 or ch == "\n" for ch in value), "invalid " + label)
    return value


def _path(value):
    need(_looks(value, PATH) and len(value) <= 240, "invalid scoped path")
    components = tuple(value.split("/"))
    need(all(part.lower() not in BLOCKED_COMPONENTS and not part.lower().startswith(".env.")
             for part in components), "protected path outside software scope")
    return components


def _canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


@dataclass(frozen=True)
class Criterion:
    id: str
    text: str


@dataclass(frozen=True)
class Profile:
    """Trusted registry entry; library does not grant or request authorization."""
    id: str
    revision: str
    repo: str
    allowed_roots: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    criteria: tuple[Criterion, ...]


@dataclass(frozen=True)
class Plan:
    plan_id: str
    task_id: str
    canon_id: str
    packet_id: str
    content_hash: str
    repo: str
    base_sha: str
    intended_goal: str
    action: str
    bounded_paths: tuple[str, ...]
    accepted_criteria: tuple[Criterion, ...]
    verifier_profile: str
    verifier_profile_revision: str
    stage_only: bool = True


@dataclass(frozen=True)
class Advisory:
    lesson_id: str
    review_receipt_id: str
    use: str = "reference_only"


def project_plan(packet, *, packet_api, approved_packet_sha256, approved_base_sha, profile_id, profiles):
    """Project a verified active task only. No lesson data is accepted here.

    Supply the existing taskpacket module and an independent trusted registry,
    active packet digest, and exact base revision pinned by the owner/caller.
    A matching digest is integrity evidence, not proof of authorization.
    """
    need(type(packet) is dict and packet.get("schema") == SCHEMA, "unsupported taskpacket")
    need(packet.get("task_type") == "code", "not ordinary software work")
    for field in ("sheet_id", "canon_id"):
        need(_looks(packet.get(field), ID), "invalid stable task ID")
    need(_looks(approved_packet_sha256, HEX), "active packet pin required")
    try:
        problems = packet_api.validate_packet(packet)
        actual = packet_api.packet_hash(packet)
    except (AttributeError, TypeError, ValueError, UnicodeError, RecursionError):
        raise PlanningError("invalid taskpacket") from None
    need(not problems and actual == packet.get("content_hash") == approved_packet_sha256
         and packet.get("packet_id") == "pk-" + approved_packet_sha256[:16], "taskpacket integrity failed")
    need(_looks(approved_base_sha, SHA) and packet.get("base_commit") == approved_base_sha, "base SHA mismatch")
    need(_looks(profile_id, ID) and type(profiles) is dict, "approved verifier profile required")
    profile = profiles.get(profile_id)
    need(type(profile) is Profile and profile.id == profile_id and _looks(profile.revision, HEX),
         "unknown or unpinned verifier profile")
    repo = packet.get("repo")
    need(_looks(repo, REPO) and repo == profile.repo and all(p not in (".","..") for p in repo.split("/")),
         "unapproved repository")
    goal = _text(packet.get("desc"), "intended goal", 2000)
    action = _text(packet.get("expected_action"), "action", 200)
    verb, sep, target = action.partition(":")
    need(verb in ACTIONS and (not sep or target == packet["sheet_id"]), "unapproved action form")
    raw_paths = packet.get("files")
    need(type(raw_paths) is list and 1 <= len(raw_paths) <= 64
         and type(profile.allowed_roots) is tuple and 1 <= len(profile.allowed_roots) <= 64,
         "bounded literal paths and allowlist required")
    paths = tuple(raw_paths)
    parsed = tuple(_path(p) for p in paths)
    scopes = tuple(_path(p) for p in profile.allowed_roots)
    need(len(set(paths)) == len(paths) and all(any(p[:len(root)] == root for root in scopes) for p in parsed),
         "paths outside approved scope")
    tools = packet.get("allowed_tools")
    need(type(tools) is list and 1 <= len(tools) <= 40 and all(_looks(tool, ID) for tool in tools)
         and type(profile.allowed_tools) is tuple and all(_looks(tool, ID) for tool in profile.allowed_tools)
         and set(tools) <= set(profile.allowed_tools), "unapproved tools")
    ids = packet.get("acceptance_ids")
    need(type(ids) is list and 1 <= len(ids) <= 32 and all(_looks(v, ID) for v in ids)
         and len(set(ids)) == len(ids), "invalid acceptance identifiers")
    need(type(profile.criteria) is tuple and 1 <= len(profile.criteria) <= 128
         and all(type(c) is Criterion and _looks(c.id, ID) for c in profile.criteria),
         "approved measurable criteria required")
    refs = {c.id: c for c in profile.criteria}
    need(len(refs) == len(profile.criteria) and set(ids) <= refs.keys(), "acceptance criteria not approved")
    criteria = tuple(Criterion(i, _text(refs[i].text, "criterion", 1200)) for i in ids)
    # Bind approved criteria and allowlist text in addition to the taskpacket hash.
    binding = [approved_packet_sha256, profile.id, profile.revision,
               sorted(profile.allowed_roots), sorted(profile.allowed_tools),
               [[criterion.id, criterion.text] for criterion in criteria]]
    plan_id = "plan-" + hashlib.sha256(_canon(binding)).hexdigest()
    return Plan(plan_id, packet["sheet_id"], packet["canon_id"], packet["packet_id"], approved_packet_sha256,
                repo, approved_base_sha, goal, action, paths, criteria, profile.id, profile.revision)


def _tags(values, count=24):
    return type(values) is list and len(values) <= count and all(_looks(x, ID) for x in values)


def project_advice(retrieved, *, context_tags, verify_receipt, limit=8):
    """Accept COMBANK retrieve() rows; re-check independent receipt provenance.

    verify_receipt must bind the complete row and its reviewed independent
    evidence. Candidate code has no access to this callback. Output is opaque
    references only: no cause/patch/title/instructions/acceptance override.
    """
    need(_tags(context_tags) and callable(verify_receipt)
         and type(limit) is int and 1 <= limit <= 32, "invalid advisory policy")
    got = set(context_tags)
    advice = []
    used = set()
    for row in retrieved:
        if type(row) is not dict or row.get("kind") != "verified" or row.get("outcome") != "pass":
            continue
        key = row.get("id")
        receipt = row.get("review_receipt")
        applies, excludes, evidence = (row.get(k) for k in ("applies", "excludes", "evidence"))
        if not (_looks(key, ID) and key not in used and _looks(receipt, ID)
                and _tags(applies) and applies and _tags(excludes) and _tags(evidence) and evidence
                and _looks(row.get("task_id"), ID) and _looks(row.get("spec_id"), ID)
                and type(row.get("patch_ref")) is str and row["patch_ref"].strip()
                and set(applies) <= got and not got.intersection(excludes)):
            continue
        try:
            if verify_receipt(dict(row, applies=list(applies), excludes=list(excludes), evidence=list(evidence))) is not True:
                continue
        except (ValueError, TypeError, OSError):
            continue
        advice.append(Advisory(key, receipt))
        used.add(key)
        if len(advice) >= limit:
            break
    return tuple(advice)
