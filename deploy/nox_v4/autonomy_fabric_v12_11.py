#!/usr/bin/env python3
"""NOX autonomy fabric v12.11: typed Step0, evidence council, model pool,
bounded blocker recovery, and distillation admission.

This is an unprivileged source library. It does NOT issue native TaskIDs,
modify production code, train models, create a second queue or S03, write
COMBANK, ignore STOP, invoke shell, or restart services. Its outputs are
candidates that ONLY the incumbent trusted owner can execute and accept.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import uuid
from collections import defaultdict

SCHEMA = "nox.autonomy-fabric.v12.11"
PROFILES = {
    "fast": (3, 1),
    "deep": (3, 5),
    "pro": (5, 7),
    "mega": (5, 12),
    "max": (5, 20),
}
STAGES = (
    "GOAL_SCOPE", "CANON_SOURCE", "CAUSAL_ANALYSIS",
    "ALTERNATIVE_APPROACH", "GAP_AND_WOW", "DEPENDENCY_DAG",
    "IMPLEMENTATION_IR", "ARTIFACT_PRODUCTION", "TOOL_EVIDENCE",
    "REWORK_AND_FALSIFIERS", "INDEPENDENT_REVIEW", "FINAL_SYNTHESIS",
)
PRO7 = ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11,), (12,))
FIVE_IMPROVEMENTS = (
    "FUNCTIONALITY", "REASONING_AND_MEMORY", "SPEED_AND_RESOURCE",
    "ROBUSTNESS_AND_RECOVERY", "USABILITY_AND_CONTINUITY",
)
ADVISORS = ("ROL-013", "ROL-014", "ROL-017")
EXTENDED = ("ROL-006", "ROL-011")
CODE_ROLES = ("CODER-01", "CODER-02", "CODER-03")
AUTO_IDS = tuple("AUTO-%02d" % n for n in range(1, 16))
ID_RX = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{1,127}\Z")
SHA_RX = re.compile(r"[0-9a-f]{64}\Z")
PROTECTED = frozenset({
    "OWNER_NATIVE_UNBOUND", "STOP_ACTIVE", "STOP_CHANGED",
    "STOP_UNKNOWN", "FENCE_EXPIRED", "LEASE_EXPIRED",
    "COMBANK_UNAVAILABLE", "COMBANK_ACK_UNKNOWN",
    "S03_AUTHORITATIVE_UNBOUND", "S03_ACL_UNKNOWN",
    "PERMISSION_MISSING", "PRIVILEGE_REQUIRED",
    "UNKNOWN_EXTERNAL_EFFECT", "DEPLOY_UNKNOWN", "REVIEWER_NOT_INDEPENDENT",
    "UNTRUSTED_SOURCE", "SECRETS_EXPOSED",
})
AUTO_RECOVERY = {
    "SOURCE_DRIFT": "RELOAD_SOURCE_AND_REBUILD_CANDIDATE",
    "MODEL_UNAVAILABLE": "READ_ONLY_MODEL_ROUTE_PROBE",
    "GPU_BUSY": "CHECKPOINT_AND_WAIT_FOR_RESOURCE_OWNER",
    "RAM_OR_DISK_LOW": "READ_ONLY_RESOURCE_CENSUS",
    "NO_READY_TASKS": "REFINE_EXISTING_SOURCE_TASK",
    "HANDLER_MISSING": "PROPOSE_BUILD_HANDLER_CARD",
    "SANDBOX_UNAVAILABLE": "READ_ONLY_ISOLATION_DIAGNOSIS",
    "TEST_FAILED": "DIAGNOSE_AND_REWORK_ISOLATED_PATCH",
    "PATCH_CONFLICT": "REBASE_NEW_CANDIDATE_FROM_VERIFIED_SHA",
    "BROWSER_FAILURE": "REPRODUCE_IN_AUTHORITATIVE_PREVIEW",
    "MODEL_OUTPUT_BAD": "DIAGNOSE_FORMAT_AND_CHANGE_PROMPT_STRATEGY",
    "CI_STARTUP_FAILURE": "READ_ONLY_CI_JOB_DIAGNOSIS",
    "WORKER_CRASH": "RECONCILE_ATTEMPT_BEFORE_NEW_CLAIM",
    "MISSING_EVIDENCE": "REQUEST_EXACT_EVIDENCE_FROM_APPROVED_SOURCE",
}
class ContractError(ValueError):
    pass

def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def verified_hash(value):
    return isinstance(value, str) and bool(SHA_RX.fullmatch(value))

def one_id(value):
    return isinstance(value, str) and bool(ID_RX.fullmatch(value))

def stable_task_key(packet):
    source = packet.get("source") or {}
    return "st-" + digest({
        "sheet_id": packet.get("sheet_id"),
        "canon_id": packet.get("canon_id"),
        "revision": source.get("revision") or source.get("export_sha256"),
        "content_hash": packet.get("content_hash"),
    })[:24]

def task_inputs(packet):
    """Reuse existing taskpacket.v1, never mint a replacement canonical ID."""
    why = []
    if not isinstance(packet, dict):
        return ["TASKPACKET_NOT_OBJECT"]
    for field in ("sheet_id", "canon_id", "desc", "expected_action"):
        value = packet.get(field)
        valid = one_id(value) if field in ("sheet_id", "canon_id") else (
            isinstance(value, str) and bool(value.strip()))
        if not valid:
            why.append("MISSING_" + field.upper())
    src = packet.get("source")
    if not isinstance(src, dict) or not src.get("file_id"):
        why.append("SOURCE_FILE_ID_MISSING")
    elif not src.get("revision") and not verified_hash(src.get("export_sha256")):
        why.append("SOURCE_REVISION_OR_SHA_MISSING")
    if not verified_hash(packet.get("content_hash")):
        why.append("PACKET_CONTENT_SHA_MISSING")
    if not isinstance(packet.get("repo"), str) or not packet["repo"]:
        why.append("REPO_MISSING")
    if not isinstance(packet.get("base_commit"), str) or not re.fullmatch(r"[a-f0-9]{7,40}", packet["base_commit"]):
        why.append("BASE_COMMIT_MISSING")
    for field in ("files", "constraints", "allowed_tools", "acceptance_ids"):
        if not isinstance(packet.get(field), list):
            why.append("MISSING_LIST_" + field.upper())
    if not packet.get("allowed_tools"):
        why.append("NO_GRANTED_TOOLS")
    if not packet.get("acceptance_ids"):
        why.append("NO_ACCEPTANCE_CRITERIA")
    permission = packet.get("permission")
    if not isinstance(permission, dict) or permission.get("granted") is not True:
        why.append("OWNER_PERMISSION_UNVERIFIED")
    return why

def _cyclic(edges):
    active, visited = set(), set()
    def visit(node):
        if node in active:
            return True
        if node in visited:
            return False
        active.add(node)
        for parent in edges.get(node, ()):
            if visit(parent):
                return True
        active.remove(node)
        visited.add(node)
        return False
    return any(visit(node) for node in edges)

def refine(packet, observations, *, limit=12):
    """Create bounded L0..L4 *proposals*. Never mark native READY.

    Observations must come from real tools, code and receipts; arbitrary LLM
    strings are not evidence. When an operation is insufficient, it remains
    a named WAIT, never an executable task.
    """
    if not isinstance(observations, dict) or not isinstance(observations.get("actions"), list):
        raise ContractError("HOLD_OBSERVATIONS_MISSING")
    if type(limit) is not int or not 1 <= limit <= 12:
        raise ContractError("HOLD_CARD_LIMIT")
    why = task_inputs(packet)
    task_key = stable_task_key(packet) if isinstance(packet, dict) else None
    actions = observations["actions"][:limit]
    steps, edges = [], {}
    for index, step in enumerate(actions, 1):
        if not isinstance(step, dict):
            raise ContractError("HOLD_ACTION_SCHEMA")
        action_id = "act-" + digest({
            "parent": task_key, "effect": step.get("effect"),
            "path": step.get("target"), "index": index,
        })[:20]
        local_wait = []
        for field in ("effect", "target", "handler", "positive_test",
                      "negative_test", "rollback_or_reconcile"):
            if not isinstance(step.get(field), str) or not step[field].strip():
                local_wait.append("WAIT_" + field.upper())
        if not isinstance(step.get("evidence_refs"), list) or not step.get("evidence_refs"):
            local_wait.append("WAIT_EVIDENCE")
        parent_ids = step.get("depends_on") or []
        if not isinstance(parent_ids, list) or any(type(x) is not int or x < 1 or x >= index for x in parent_ids):
            raise ContractError("HOLD_INVALID_DEPENDENCY_LINK")
        deps = ["act-" + digest({"parent": task_key,
            "effect": actions[x - 1].get("effect"),
            "path": actions[x - 1].get("target"), "index": x})[:20]
            for x in parent_ids]
        edges[action_id] = deps
        steps.append({
            "action_id": action_id, "canonical_task_id": packet.get("sheet_id"),
            "effect": step.get("effect"), "target": step.get("target"),
            "handler": step.get("handler"),
            "depends_on": deps, "evidence_refs": step.get("evidence_refs", []),
            "positive_test": step.get("positive_test"),
            "negative_test": step.get("negative_test"),
            "rollback_or_reconcile": step.get("rollback_or_reconcile"),
            "state": "PROPOSED_CANDIDATE" if not local_wait else "WAIT",
            "holds": local_wait,
        })
    if _cyclic(edges):
        raise ContractError("HOLD_DEPENDENCY_CYCLE")
    if not actions:
        why.append("NO_OBSERVED_ACTIONS")
    if len(observations["actions"]) > limit:
        why.append("ACTION_BATCH_REMAINDER_NOT_INSPECTED")
    if any(x["holds"] for x in steps):
        why.append("INCOMPLETE_LEAF_ACTIONS")
    improvements = []
    seen = set()
    for improvement in observations.get("improvement_candidates", []):
        if not isinstance(improvement, dict):
            continue
        category = improvement.get("category")
        if category not in FIVE_IMPROVEMENTS or category in seen:
            continue
        if not improvement.get("evidence_ref") or not improvement.get("test"):
            continue
        seen.add(category)
        improvements.append({
            "category": category, "proposal": improvement.get("proposal"),
            "evidence_ref": improvement["evidence_ref"], "test": improvement["test"],
            "state": "OPTIONAL_PROPOSED_NO_SCOPE_EXPANSION",
        })
    return {
        "schema": SCHEMA, "task_key": task_key,
        "canonical_task_id": packet.get("sheet_id"),
        "source_revision": (packet.get("source") or {}).get("revision"),
        "detail_levels": ["GOAL", "CAPABILITY", "CONTRACT", "TASK", "ACTION"],
        "passes": ["GOAL_SCOPE_UNKNOWNS",
                   "DEPENDENCIES_ALTERNATIVES_FALSIFIERS",
                   "ACCEPTANCE_RESEARCH_BUDGET"],
        "step0": {"original_goal_ref": packet.get("content_hash"),
                  "base_commit": packet.get("base_commit"),
                  "acceptance_ids": packet.get("acceptance_ids"),
                  "forbidden_changes": packet.get("constraints")},
        "actions": steps, "optional_improvements": improvements,
        "holds": sorted(set(why)),
        "state": "STEP0_CANDIDATE_NEEDS_NATIVE_OWNER" if not why else "HOLD_STEP0_INPUTS",
        "native_ready": False, "native_claims_issued": 0,
    }

def wave_plan(profile, open_questions=()):
    """Canonical 12 logical phases over bounded physical waves; no fake agents."""
    if profile not in PROFILES:
        raise ContractError("HOLD_COUNCIL_PROFILE")
    n, maximum = PROFILES[profile]
    if profile == "pro":
        groups = [list(range(a, b + 1)) for a, b in
                  ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 11), (12, 12))]
    elif profile in ("mega", "max"):
        groups = [[x] for x in range(1, 13)]
    else:
        quotient, rem = divmod(12, maximum)
        groups, start = [], 1
        for index in range(maximum):
            length = quotient + (1 if index < rem else 0)
            groups.append(list(range(start, start + length)))
            start += length
    waves = [{"wave": i + 1, "logical_stages": part,
              "stage_names": [STAGES[j - 1] for j in part],
              "roles": list(ADVISORS + EXTENDED if n == 5 else ADVISORS),
              "needs_native_model_permit": True,
              "effect_is_not_combank": True}
             for i, part in enumerate(groups)]
    if profile == "max":
        viable = []
        for q in open_questions:
            if (isinstance(q, dict) and q.get("checkable") is True
                    and q.get("decision_changing") is True and q.get("evidence_target")):
                viable.append(q["evidence_target"])
        for question in viable[:maximum - 12]:
            insertion = next(i for i, w in enumerate(waves)
                             if 11 in w["logical_stages"])
            waves.insert(insertion, {
                "wave": 0, "logical_stages": [10],
                "stage_names": [STAGES[9]],
                "roles": list(ADVISORS + EXTENDED),
                "open_evidence_question": question,
                "needs_native_model_permit": True,
                "effect_is_not_combank": True,
            })
        for i, w in enumerate(waves, 1):
            w["wave"] = i
    return {"schema": SCHEMA, "profile": profile,
            "advisors_logical": n, "max_waves": maximum,
            "planned_waves": len(waves), "waves": waves,
            "independent_review_reserved": True,
            "separate_code_judge": "CODER-03",
            "production_independent_reviewer": "REQUIRED_SEPARATELY",
            "native_executed_waves": 0}

def council_run_key(packet):
    return stable_task_key(packet)

def council_attempt_id():
    return "council-" + uuid.uuid4().hex

def choose_next_wave(gaps, *, rights=(), remaining_compute=0,
                     reserve_review=1):
    """Continue only for decision-changing evidence, not word count or votes."""
    if not isinstance(gaps, list):
        raise ContractError("HOLD_GAPS_SCHEMA")
    if remaining_compute <= reserve_review:
        return {"decision": "STOP_OPTIONAL_WAVES", "reason": "FINAL_REVIEW_RESERVED"}
    rights = set(rights)
    viable = []
    for gap in gaps:
        if not isinstance(gap, dict):
            continue
        if gap.get("checkable") is not True or gap.get("changes_decision") is not True:
            continue
        if not gap.get("evidence_target") or not gap.get("falsifier"):
            continue
        if gap.get("required_tool") and gap["required_tool"] not in rights:
            continue
        gain, cost = gap.get("expected_gain"), gap.get("resource_cost")
        if (type(gain) not in (int, float) or type(cost) not in (int, float)
                or not math.isfinite(gain) or not math.isfinite(cost)
                or gain <= 0 or cost <= 0 or cost + reserve_review > remaining_compute):
            continue
        viable.append((gain / cost, gap))
    if not viable:
        return {"decision": "STOP_OPTIONAL_WAVES",
                "reason": "NO_VERIFIABLE_DECISION_CHANGING_GAP"}
    viable.sort(key=lambda x: -x[0])
    return {"decision": "REQUEST_NATIVE_RESOURCE_PERMIT",
            "question": viable[0][1].get("question"),
            "evidence_target": viable[0][1]["evidence_target"],
            "falsifier": viable[0][1]["falsifier"],
            "estimated_gain_per_cost": viable[0][0]}

def model_pool(models, telemetry):
    """Source-grounded concurrent model and swap placement, not an actual load.

    Only independent MODEL POST attestation qualifies. Slot counts are limited
    by measured free slots. Swap selection is advisory until the incumbent
    GPU owner explicitly permits and reserves GPU/host/RAM resources.
    """
    if not isinstance(models, list) or not isinstance(telemetry, dict):
        raise ContractError("HOLD_MODEL_POOL_SCHEMA")
    flags = ("native_owner_healthy", "stop_clear", "gpu_owner_healthy")
    if any(telemetry.get(k) is not True for k in flags):
        return {"state": "HOLD_OWNER_OR_STOP", "active_routes": [],
                "can_swap": False, "effective_model_calls": 0}
    age = telemetry.get("sample_age_s")
    if (type(age) not in (int, float) or not 0 <= age <= 45):
        return {"state": "HOLD_RESOURCE_SNAPSHOT_STALE", "active_routes": [],
                "can_swap": False, "effective_model_calls": 0}
    ram = telemetry.get("ram_headroom_gib")
    disk = telemetry.get("disk_free_gib")
    if type(ram) not in (int, float) or type(disk) not in (int, float):
        return {"state": "HOLD_RESOURCE_METRICS", "active_routes": [],
                "can_swap": False, "effective_model_calls": 0}
    if not math.isfinite(ram) or not math.isfinite(disk) or ram < 2 or disk < 5:
        return {"state": "HOLD_RESOURCE_RESERVE", "active_routes": [],
                "can_swap": False, "effective_model_calls": 0}
    routes = []
    for item in models:
        if not isinstance(item, dict):
            continue
        if item.get("model_id") not in ("MOD-004", "MOD-029"):
            continue
        if item.get("post_verified") is not True:
            continue
        free = item.get("free_slots")
        total = item.get("total_slots")
        if type(free) is not int or type(total) is not int or not 0 <= free <= total <= 32:
            continue
        if item.get("resident") is True and item.get("model_id") == "MOD-004":
            mode = "GPU_RESIDENT_SHARED"
        elif item.get("model_id") == "MOD-029" and item.get("device") == "cpu":
            mode = "CPU_WARM_SHARED"
        else:
            continue
        slots = free
        if telemetry.get("chat_active") is True and mode == "GPU_RESIDENT_SHARED":
            slots = 0
        routes.append({"model_id": item["model_id"], "mode": mode,
                       "free_calls": slots, "physical_copy_count": 1})
    routes.sort(key=lambda x: (x["model_id"] != "MOD-004", -x["free_calls"]))
    effective = sum(x["free_calls"] for x in routes)
    can_swap = bool(telemetry.get("swap_native_permit") is True
                    and telemetry.get("chat_active") is False
                    and telemetry.get("active_gpu_leases") == 0
                    and ram >= 4 and disk >= 10)
    return {"state": "ROUTE_PLAN_ONLY", "active_routes": routes,
            "effective_model_calls": effective, "worker_contexts_max": 15,
            "can_swap": can_swap, "swap_action": (
                "OWNER_REVALIDATE_AND_RESERVE_REQUIRED" if can_swap
                else "WAIT_NO_PERMIT_OR_FOREGROUND"),
            "model_loads_started": 0, "production_native_tasks_started": 0}

def blocker_action(code, *, owner_verified=False, stop_clear=False,
                   capability_granted=False, attempts=0,
                   previous_approach=None, proposed_approach=None):
    """All blockers are recognized; only bounded, permitted repairs are eligible.

    No native authority means no effectful automatic repair. STOP, owner,
    S03, COMBANK, unknown effects and privileges are never self-overridden.
    """
    if not isinstance(code, str) or not code:
        raise ContractError("HOLD_BLOCKER_CODE")
    if code in PROTECTED or code.startswith("STOP_"):
        return {"state": "HOLD_PROTECTED_BOUNDARY",
                "code": code, "action": "READBACK_OR_REQUEST_OWNER_APPROVAL",
                "automatic_execution": False}
    recipe = AUTO_RECOVERY.get(code)
    if not recipe:
        return {"state": "HOLD_UNKNOWN_BLOCKER",
                "code": code, "action": "SOURCE_GROUNDED_DIAGNOSIS",
                "automatic_execution": False}
    if type(attempts) is not int or attempts < 0:
        raise ContractError("HOLD_ATTEMPT_COUNTER")
    if attempts >= 3:
        return {"state": "HOLD_RETRY_BUDGET",
                "code": code, "action": "REQUIRE_NEW_EVIDENCE_OR_APPROACH",
                "automatic_execution": False}
    if previous_approach and proposed_approach == previous_approach:
        return {"state": "HOLD_IDENTICAL_FAILED_APPROACH",
                "code": code, "action": "SELECT_VERIFIABLY_DIFFERENT_ALTERNATIVE",
                "automatic_execution": False}
    if (not owner_verified or not stop_clear or not capability_granted):
        return {"state": "PROPOSED_REPAIR_REQUIRES_NATIVE_PERMIT",
                "code": code, "action": recipe, "automatic_execution": False}
    if recipe in ("READ_ONLY_MODEL_ROUTE_PROBE", "READ_ONLY_RESOURCE_CENSUS",
                  "READ_ONLY_ISOLATION_DIAGNOSIS", "READ_ONLY_CI_JOB_DIAGNOSIS",
                  "RELOAD_SOURCE_AND_REBUILD_CANDIDATE",
                  "REQUEST_EXACT_EVIDENCE_FROM_APPROVED_SOURCE"):
        return {"state": "AUTHORIZED_CANDIDATE_ACTION", "code": code,
                "action": recipe, "automatic_execution": False,
                "note": "Must still run through approved ToolPort"}
    return {"state": "OWNER_GATED_REPAIR_CANDIDATE", "code": code,
            "action": recipe, "automatic_execution": False,
            "note": "No action executed by this library"}

def distill_plan(experiences, *, min_accepted=32, privacy_approved=False,
                 license_approved=False, eval_suite_pinned=False):
    """Propose distillation ONLY from verified accepted experience.

    Never starts training, downloads weights, exports private transcripts,
    or promotes teacher outputs into accepted facts.
    """
    if type(min_accepted) is not int or min_accepted < 1:
        raise ContractError("HOLD_DISTILL_THRESHOLD")
    rows = []
    seen = set()
    for event in experiences or []:
        if not isinstance(event, dict):
            continue
        if (event.get("state") != "COMBANK_ACCEPTED"
                or event.get("readback_verified") is not True
                or event.get("independent_review_verified") is not True
                or not verified_hash(event.get("artifact_sha256"))
                or not verified_hash(event.get("source_sha256"))
                or not one_id(event.get("task_id"))):
            continue
        if event.get("contains_sensitive") is not False:
            continue
        key = (event["task_id"], event.get("revision"), event["artifact_sha256"])
        if key in seen:
            continue
        seen.add(key)
        rows.append({"task_id": event["task_id"], "revision": event.get("revision"),
                     "artifact_sha256": event["artifact_sha256"],
                     "source_sha256": event["source_sha256"],
                     "family": event.get("task_family", "unknown")})
    gates = []
    if len(rows) < min_accepted:
        gates.append("HOLD_INSUFFICIENT_NATIVE_ACCEPTED_EXPERIENCE")
    if not privacy_approved:
        gates.append("HOLD_PRIVACY_SCOPE")
    if not license_approved:
        gates.append("HOLD_LICENSE_OF_TEACHER_AND_DATA")
    if not eval_suite_pinned:
        gates.append("HOLD_HELDOUT_EVALUATION_NOT_PINNED")
    return {"schema": SCHEMA, "state": ("DATASET_SELECTION_CANDIDATE"
            if not gates else "HOLD_DISTILL_PRECONDITIONS"),
            "eligible_count": len(rows),
            "eligible_source_refs": rows[:1000],
            "distinct_task_ids": len(set(r["task_id"] for r in rows)),
            "gates": gates,
            "requires": ["private_dataset_store", "heldout_by_task_family",
                         "baseline_teacher_quality", "independent_student_eval",
                         "A_B_canary", "owner_GPU_and_disk_permit", "rollback_weights"],
            "weights_trained": False, "model_promoted": False,
            "s03_modified": False, "combank_written": False}

def self_repair_gate(*, task_packet, target_paths, independent_review,
                     owner_permit, release_capability, sandbox_proven):
    """Approve a plan candidate, never grant permissions or apply code."""
    protected_prefixes = (
        "deploy/nox_control_poll", "deploy/nox_v4/taskpacket",
        "deploy/nox_v4/autonomy_fabric", "ops/", "state/",
        "deploy/nox_auto15_native_megafleet", "deploy/nox_receipt_router",
    )
    if any(not isinstance(p, str) or p.startswith(protected_prefixes)
           or p.startswith("/") or ".." in p.split("/") for p in target_paths):
        return {"state": "HOLD_SELF_MODIFY_PROTECTED_BOUNDARY",
                "auto_apply": False}
    holds = task_inputs(task_packet)
    if not independent_review:
        holds.append("HOLD_INDEPENDENT_REVIEW_MISSING")
    if not owner_permit or not release_capability:
        holds.append("HOLD_RELEASE_SCOPE")
    if not sandbox_proven:
        holds.append("HOLD_SANDBOX_NOT_PROVEN")
    return {"state": "CANDIDATE_AWAITING_NATIVE_RELEASE"
            if not holds else "HOLD_SELF_REPAIR",
            "holds": holds, "auto_apply": False,
            "must_readback_native_effect_and_combank": True}

def selftest():
    test_packet = {
        "sheet_id": "TASK-001", "canon_id": "UC-0001",
        "desc": "Correct the false staging completion", "expected_action": "patch",
        "source": {"file_id": "drive-id", "export_sha256": "a" * 64},
        "content_hash": "b" * 64, "repo": "nox/source",
        "base_commit": "a" * 40, "files": ["deploy/x.py"],
        "constraints": ["never change STOP"], "allowed_tools": ["repo.patch"],
        "acceptance_ids": ["TEST-X"], "permission": {"granted": True},
    }
    plan = refine(test_packet, {"actions": [{
        "effect": "blocked is not native DONE", "target": "deploy/x.py",
        "handler": "CODE", "positive_test": "status blocked is in holds",
        "negative_test": "blocked not in done",
        "rollback_or_reconcile": "restore pinned commit",
        "evidence_refs": ["git:a:3"]}]})
    assert plan["state"] == "STEP0_CANDIDATE_NEEDS_NATIVE_OWNER"
    assert not plan["native_ready"]
    assert len(wave_plan("fast")["waves"]) == 1
    assert len(wave_plan("pro")["waves"]) == 7
    assert len(wave_plan("max")["waves"]) == 12
    assert len(wave_plan("max", [{
        "checkable": True, "decision_changing": True,
        "evidence_target": "test A"}])["waves"]) == 13
    assert council_attempt_id() != council_attempt_id()
    assert choose_next_wave([{"checkable": True, "changes_decision": True,
        "evidence_target": "log", "falsifier": "no failed calls",
        "expected_gain": 2, "resource_cost": 1}], remaining_compute=3)["decision"] == "REQUEST_NATIVE_RESOURCE_PERMIT"
    assert blocker_action("STOP_ACTIVE")["state"] == "HOLD_PROTECTED_BOUNDARY"
    assert blocker_action("TEST_FAILED", owner_verified=True, stop_clear=True,
        capability_granted=True)["automatic_execution"] is False
    assert distill_plan([], min_accepted=1)["weights_trained"] is False
    assert model_pool([{"model_id": "MOD-004", "post_verified": True,
        "resident": True, "free_slots": 4, "total_slots": 4}],
        {"native_owner_healthy": True, "stop_clear": True,
         "gpu_owner_healthy": True, "sample_age_s": 1,
         "ram_headroom_gib": 8, "disk_free_gib": 20,
         "chat_active": False, "active_gpu_leases": 1}
        )["effective_model_calls"] == 4
    return {"offline_source_selftest": "PASS",
            "native_K1": "NOT_TESTED", "GPU_models_started": 0,
            "production_tasks_accepted": 0}

def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true", required=True)
    parser.parse_args(argv)
    print(json.dumps(selftest(), ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
