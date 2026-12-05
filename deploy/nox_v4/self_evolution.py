"""Durable self-evolution evidence contract; no executor, trainer, queue or remover.

Trusted callers own this database and verifier keys. HMAC authenticates receipts
inside that boundary; this module does NOT establish process/OS isolation.
Only the existing taskpacket store supplies Step 0. queue_binding() is an adapter
payload for the existing queue, not another queue. ACTIVE means a verifier
observed the pinned runtime; RETIREMENT_ELIGIBLE is historical evidence, never
permission to delete without a fresh, exclusive removal transaction.
"""
import argparse
import hashlib
import hmac
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import taskpacket

SCHEMA = "nox.self_evolution.v1"
DOMAIN = b"NOX/SELF-EVOLUTION/RECEIPT/v1\0"
MODES = {"native_code", "distill", "adapter", "expert"}
PROFILE_FIELDS = {"artifact_sha256", "base_sha256", "tokenizer_sha256",
                  "vocab_sha256", "template_sha256", "modality", "projector_sha256",
                  "runtime_sha256", "kernel_sha256", "dtype", "attention_backend",
                  "gpu_cc", "alignment_mode"}


class ContractError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise ContractError(reason)


def obj(value, label):
    require(isinstance(value, dict), label + " must be an object")
    return value


def canonical(value):
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError) as exc:
        raise ContractError("not canonical JSON") from exc


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def text(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def names(value):
    return (isinstance(value, list) and bool(value) and all(text(x) for x in value)
            and len(value) == len(set(value)))


def validate_manifest(m):
    canonical(m)
    require(isinstance(m, dict) and m.get("schema") == SCHEMA, "manifest schema")
    for key in ("evolution_id", "task_id", "packet_id", "author_id", "hypothesis"):
        require(text(m.get(key)), "manifest " + key)
    require(re.fullmatch(r"[0-9a-f]{40}", str(m.get("base_commit"))) is not None,
            "full base commit required")
    require(text(m.get("mode")) and m["mode"] in MODES, "transfer mode")
    for name in ("baseline", "teacher", "candidate"):
        a = m.get(name, {})
        require(isinstance(a, dict) and text(a.get("id")) and text(a.get("kind"))
                and sha(a.get("sha256")), "artifact " + name)
    require(m["candidate"]["id"] != m["teacher"]["id"], "distinct artifact IDs")
    require(m["candidate"]["sha256"] != m["baseline"]["sha256"], "unchanged candidate")
    require(names(m.get("capabilities")), "capabilities")
    p = m.get("compatibility_profile", {})
    require(isinstance(p, dict) and set(p) == PROFILE_FIELDS, "complete compatibility profile")
    require(p["artifact_sha256"] == m["candidate"]["sha256"], "profile artifact")
    for key, value in p.items():
        if key.endswith("_sha256"):
            require(sha(value) or (value is None and key not in
                    {"artifact_sha256", "runtime_sha256", "kernel_sha256"}), "profile " + key)
        else:
            require(text(value), "profile " + key)
    align = {"shared_vocab", "text_retokenized", "verified_cross_tokenizer"}
    require(p["alignment_mode"] in (align if m["mode"] == "distill" else align | {"not_applicable"}),
            "alignment mode")
    e = m.get("evaluation", {})
    require(isinstance(e, dict), "evaluation")
    for key in ("suite_sha256", "evaluator_sha256", "dataset_sha256", "holdout_sha256", "environment_sha256"):
        require(sha(e.get(key)), "evaluation " + key)
    require(text(e.get("verifier_id")) and e["verifier_id"] != m["author_id"], "independent verifier")
    require(names(e.get("required_checks")) and names(e.get("required_phases")), "required checks/phases")
    metrics = e.get("metrics")
    require(isinstance(metrics, dict) and bool(metrics), "metrics")
    for key, spec in metrics.items():
        require(text(key) and isinstance(spec, dict) and text(spec.get("direction"))
                and spec["direction"] in {"higher", "lower"}, "metric direction")
        require(number(spec.get("max_regression")) and spec["max_regression"] >= 0, "regression budget")
    require(text(e.get("objective")) and e["objective"] in metrics and number(e.get("min_gain"))
            and e["min_gain"] > 0, "positive objective gain")
    limits = obj(e.get("peak_limits"), "peak limits")
    for key in ("ram_bytes", "vram_bytes"):
        require(type(limits.get(key)) is int and limits[key] >= 0, "explicit peak limit")
    target = obj(m.get("runtime_target"), "runtime target")
    require(set(target) == {"deployment_id", "environment_sha256"}, "runtime target fields")
    require(text(target.get("deployment_id")) and sha(target.get("environment_sha256")), "runtime target")
    r = m.get("retirement", {})
    require(isinstance(r, dict) and names(r.get("required_capabilities")), "retirement coverage")
    require(set(r["required_capabilities"]) <= set(m["capabilities"]), "uncovered retirement capability")
    require(text(r.get("restore_uri")) and sha(r.get("restore_sha256")), "durable recovery reference")
    files = r.get("source_files")
    require(isinstance(files, list) and bool(files), "source files")
    require(all(isinstance(f, dict) and text(f.get("path")) and sha(f.get("sha256")) for f in files), "source file identity")
    require(len({f["path"] for f in files}) == len(files), "duplicate source path")


def verify_evaluation(m, p):
    obj(p, "evaluation receipt")
    e = m["evaluation"]
    require(p.get("baseline_sha256") == m["baseline"]["sha256"], "baseline identity")
    for key in ("suite_sha256", "evaluator_sha256", "dataset_sha256", "holdout_sha256", "environment_sha256"):
        require(p.get(key) == e[key], "evaluation identity: " + key)
    require(p.get("scope") == "test" and p.get("status") == "PASS", "evaluation outcome")
    transfer = obj(p.get("transfer"), "transfer receipt")
    require(transfer.get("mode") == m["mode"] and transfer.get("status") == "PASS"
            and transfer.get("teacher_sha256") == m["teacher"]["sha256"]
            and transfer.get("candidate_sha256") == m["candidate"]["sha256"]
            and sha(transfer.get("evidence_sha256")), "transfer evidence identity")
    require(names(p.get("coverage")) and set(p["coverage"]) >= set(m["capabilities"]), "incomplete capability coverage")
    checks = obj(p.get("checks"), "checks")
    require(all(checks.get(c) == "PASS" for c in e["required_checks"]), "missing/failed independent check")
    metrics = obj(p.get("metrics"), "metrics")
    for key, policy in e["metrics"].items():
        values = obj(metrics.get(key), "metric values")
        b, c = values.get("baseline"), values.get("candidate")
        require(number(b) and number(c), "missing/nonfinite metric")
        gain = (c - b) * (1 if policy["direction"] == "higher" else -1)
        require(gain >= -policy["max_regression"], "regression: " + key)
        if key == e["objective"]:
            require(gain >= e["min_gain"], "objective gain not demonstrated")
    compatible = obj(p.get("compatibility"), "compatibility")
    require(compatible.get("profile_sha256") == digest(m["compatibility_profile"])
            and compatible.get("status") == "PASS", "compatibility receipt")
    footprint = obj(p.get("footprint"), "footprint")
    require(footprint.get("profile_sha256") == digest(m["compatibility_profile"])
            and footprint.get("unit") == "bytes" and text(footprint.get("tested_shape"))
            and sha(footprint.get("device_driver_sha256")), "measured footprint identity")
    phases = obj(footprint.get("phases"), "footprint phases")
    for phase in e["required_phases"]:
        f = obj(phases.get(phase), "footprint phase")
        for key in ("ram_bytes", "vram_bytes"):
            require(type(f.get(key)) is int and 0 <= f[key] <= e["peak_limits"][key], "peak memory admission")
        require(number(f.get("interval_s")) and f["interval_s"] > 0, "measurement interval")
        for key in ("cpu_util_pct", "gpu_util_pct"):
            require(number(f.get(key)) and 0 <= f[key] <= 100, "utilization observation")


def verify_runtime(m, p):
    obj(p, "runtime receipt")
    require(p.get("scope") == "runtime" and p.get("status") == "PASS", "runtime observation required")
    for key, value in m["runtime_target"].items():
        require(p.get(key) == value, "runtime target mismatch")
    require(text(p.get("runtime_epoch")) and p.get("observed_artifact_sha256") == m["candidate"]["sha256"],
            "running artifact identity")


def verify_retirement(m, p, active_receipt):
    verify_runtime(m, p)
    obj(active_receipt, "activation receipt")
    require(p.get("runtime_epoch") == active_receipt.get("runtime_epoch"), "runtime changed; re-observe activation")
    require(type(p.get("active_leases")) is int and p["active_leases"] == 0, "active/unknown leases")
    plan = m["retirement"]
    require(p.get("source_files") == plan["source_files"], "retirement source identities")
    require(names(p.get("teacher_capabilities")) and
            set(p["teacher_capabilities"]) == set(plan["required_capabilities"]), "teacher inventory coverage drift")
    graph = obj(p.get("dependency_graph"), "dependency graph")
    require(graph.get("complete") is True and text(graph.get("revision"))
            and p.get("inventory_revision") == graph["revision"], "fresh complete dependency inventory")
    require(sha(p.get("graph_sha256")) and p["graph_sha256"] == digest(graph), "dependency snapshot digest")
    nodes, roots = graph.get("nodes", {}), graph.get("roots", [])
    require(isinstance(nodes, dict) and names(roots) and m["candidate"]["id"] in roots, "live dependency roots")
    for node, deps in nodes.items():
        require(text(node) and isinstance(deps, list) and all(text(d) and d in nodes for d in deps), "incomplete dependency closure")
    require(all(r in nodes for r in roots), "missing live root")
    seen, todo = set(), list(roots)
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo.extend(nodes[node])
    require(m["teacher"]["id"] not in seen, "teacher remains a live transitive dependency")
    cold = obj(p.get("cold_start"), "cold start")
    require(cold.get("status") == "PASS" and cold.get("teacher_absent") is True
            and cold.get("candidate_sha256") == m["candidate"]["sha256"]
            and cold.get("graph_sha256") == p["graph_sha256"]
            and cold.get("suite_sha256") == m["evaluation"]["suite_sha256"]
            and names(cold.get("coverage"))
            and set(cold["coverage"]) >= set(plan["required_capabilities"]), "teacher-absent cold start")
    restore = obj(p.get("recovery"), "recovery")
    require(restore.get("status") == "PASS" and restore.get("restore_uri") == plan["restore_uri"]
            and restore.get("restore_sha256") == plan["restore_sha256"]
            and restore.get("restored_artifact_sha256") == m["teacher"]["sha256"]
            and sha(restore.get("receipt_sha256")), "verified recovery required")


class Store:
    def __init__(self, path, *, verifier_keys, max_receipt_age_s):
        require(number(max_receipt_age_s) and max_receipt_age_s > 0, "trusted freshness policy")
        require(isinstance(verifier_keys, dict) and all(text(k) and isinstance(v, bytes) and len(v) >= 32
                for k, v in verifier_keys.items()), "trusted verifier keys")
        self.keys, self.max_age = dict(verifier_keys), max_receipt_age_s
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS evolutions (
                id TEXT PRIMARY KEY, manifest TEXT NOT NULL, digest TEXT NOT NULL,
                version INTEGER NOT NULL, state TEXT NOT NULL, active_receipt TEXT);
            CREATE TABLE IF NOT EXISTS events (
                evolution_id TEXT NOT NULL, event_id TEXT NOT NULL, request_digest TEXT NOT NULL,
                result TEXT NOT NULL, receipt TEXT,
                PRIMARY KEY(evolution_id, event_id));
        """)

    def close(self):
        self.db.close()

    def _row(self, eid):
        require(text(eid), "evolution identity")
        row = self.db.execute("SELECT * FROM evolutions WHERE id=?", (eid,)).fetchone()
        require(row is not None, "unknown evolution")
        m = json.loads(row["manifest"])
        require(digest(m) == row["digest"], "stored manifest corruption")
        return row, m

    @staticmethod
    def _result(row):
        return {"evolution_id": row["id"], "manifest_sha256": row["digest"],
                "version": row["version"], "state": row["state"]}

    def get(self, eid):
        row, m = self._row(eid)
        return dict(self._result(row), manifest=m)

    def propose(self, manifest, packet_store):
        validate_manifest(manifest)
        # Deep copy through canonical JSON: no caller mutation after freezing.
        frozen = canonical(manifest)
        m = json.loads(frozen)
        packet = packet_store.get(m["packet_id"])
        require(packet and packet_store.verify(m["packet_id"])
                and not taskpacket.validate_packet(packet), "Step 0 missing/corrupt")
        require(packet_store.issue(packet["sheet_id"])["packet_id"] == m["packet_id"]
                and packet["base_commit"] == m["base_commit"], "Step 0 inactive/wrong base")
        require(set(packet["acceptance_ids"]) <= set(m["evaluation"]["required_checks"]),
                "Step 0 acceptance checks omitted")
        require(m["evaluation"]["verifier_id"] in self.keys, "untrusted verifier")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            old = self.db.execute("SELECT digest FROM evolutions WHERE id=?", (m["evolution_id"],)).fetchone()
            if old:
                require(old["digest"] == digest(m), "immutable manifest conflict")
            else:
                self.db.execute("INSERT INTO evolutions VALUES(?,?,?,0,'PROPOSED',NULL)",
                                (m["evolution_id"], frozen, digest(m)))
            result = self.get(m["evolution_id"])
            self.db.commit()
            return result
        except BaseException:
            self.db.rollback()
            raise

    def queue_binding(self, eid):
        row, m = self._row(eid)
        return dict(self._result(row), task_id=m["task_id"], packet_id=m["packet_id"],
                    transfer_mode=m["mode"])

    def _receipt(self, envelope, m, row, action, event_id, now):
        require(isinstance(envelope, dict) and set(envelope) == {"signer_id", "payload", "signature"}, "receipt envelope")
        signer, p = envelope["signer_id"], envelope["payload"]
        require(signer == m["evaluation"]["verifier_id"] and signer in self.keys, "untrusted receipt signer")
        require(isinstance(p, dict) and sha(envelope["signature"]), "receipt shape")
        signature = hmac.new(self.keys[signer], DOMAIN + canonical(p).encode(), hashlib.sha256).hexdigest()
        require(hmac.compare_digest(signature, envelope["signature"]), "receipt authentication")
        for key, value in {"schema": SCHEMA, "evolution_id": row["id"], "manifest_sha256": row["digest"],
                           "candidate_sha256": m["candidate"]["sha256"], "action": action,
                           "event_id": event_id, "expected_version": row["version"]}.items():
            require(p.get(key) == value, "receipt binding: " + key)
        observed = p.get("observed_at")
        require(number(now) and number(observed) and 0 <= now - observed <= self.max_age, "stale/future receipt")
        require(text(p.get("run_id")), "independent run identity")
        return p

    def transition(self, eid, action, *, expected_version, event_id, receipt=None, now=None):
        require(text(action), "transition action")
        require(type(expected_version) is int and expected_version >= 0 and text(event_id), "CAS/event identity")
        request = digest({"action": action, "version": expected_version, "receipt": receipt})
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row, m = self._row(eid)
            old = self.db.execute("SELECT * FROM events WHERE evolution_id=? AND event_id=?", (eid, event_id)).fetchone()
            if old:
                require(old["request_digest"] == request, "event ID reused with different request")
                result = dict(json.loads(old["result"]), replayed=True)
                self.db.commit()
                return result  # Historical result, not a new effect or fresh admission.
            require(row["version"] == expected_version, "stale CAS")
            allowed = {"begin": ({"PROPOSED"}, "EVALUATING"), "accept": ({"EVALUATING"}, "ACCEPTED"),
                       "activate": ({"ACCEPTED", "ACTIVE"}, "ACTIVE"), "retire": ({"ACTIVE"}, "RETIREMENT_ELIGIBLE")}
            require(action in allowed and row["state"] in allowed[action][0], "invalid state transition")
            p, active = None, row["active_receipt"]
            if action != "begin":
                p = self._receipt(receipt, m, row, action, event_id, time.time() if now is None else now)
                if action == "accept":
                    verify_evaluation(m, p)
                elif action == "activate":
                    verify_runtime(m, p)
                    active = canonical(p)
                else:
                    verify_retirement(m, p, json.loads(active))
            else:
                require(receipt is None, "begin does not consume evaluation evidence")
            result = dict(self._result(row), version=row["version"] + 1, state=allowed[action][1], replayed=False)
            self.db.execute("UPDATE evolutions SET version=?,state=?,active_receipt=? WHERE id=? AND version=?",
                            (result["version"], result["state"], active, eid, expected_version))
            self.db.execute("INSERT INTO events VALUES(?,?,?,?,?)",
                            (eid, event_id, request, canonical(result), canonical(receipt)))
            self.db.commit()  # State and evidence commit atomically; external work is outside this transaction.
            return result
        except BaseException:
            self.db.rollback()
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--trust", required=True, help="Trusted JSON: max_receipt_age_s and verifier_key_files mapping")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("propose")
    p.add_argument("manifest")
    p.add_argument("--packet-root", required=True)
    for name in ("show", "binding", "transition"):
        p = sub.add_parser(name)
        p.add_argument("evolution_id")
        if name == "transition":
            p.add_argument("action", choices=("begin", "accept", "activate", "retire"))
            p.add_argument("--version", required=True, type=int)
            p.add_argument("--event-id", required=True)
            p.add_argument("--receipt")
    args = parser.parse_args(argv)
    trust = obj(json.loads(Path(args.trust).read_text()), "trusted configuration")
    key_files = obj(trust.get("verifier_key_files"), "verifier key files")
    require(all(text(k) and text(v) for k, v in key_files.items()), "verifier key paths")
    keys = {k: Path(v).read_bytes() for k, v in key_files.items()}
    store = Store(args.db, verifier_keys=keys, max_receipt_age_s=trust.get("max_receipt_age_s"))
    try:
        if args.command == "propose":
            result = store.propose(json.loads(Path(args.manifest).read_text()), taskpacket.Store(args.packet_root))
        elif args.command == "show":
            result = store.get(args.evolution_id)
        elif args.command == "binding":
            result = store.queue_binding(args.evolution_id)
        else:
            receipt = json.loads(Path(args.receipt).read_text()) if args.receipt else None
            result = store.transition(args.evolution_id, args.action, expected_version=args.version,
                                      event_id=args.event_id, receipt=receipt)
        print(canonical(result))
    finally:
        store.close()


if __name__ == "__main__":
    try:
        main()
    except (ContractError, taskpacket.PacketError, json.JSONDecodeError) as exc:
        print(canonical({"status": "HOLD", "reason": str(exc)}), file=sys.stderr)
        sys.exit(2)
