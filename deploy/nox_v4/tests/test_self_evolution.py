"""Synthetic, offline contract tests; no model, runtime or retirement is exercised."""
import copy
import hashlib
import hmac
import json
import multiprocessing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import self_evolution as E
import taskpacket as T

KEY = b"test-only-verifier-key-not-a-production-secret"
BASE = "1" * 40


def h(label):
    return hashlib.sha256(label.encode()).hexdigest()


def manifest(packet_id):
    return dict(schema=E.SCHEMA, evolution_id="e1", task_id="existing-task-1",
                packet_id=packet_id, author_id="author", hypothesis="native implementation improves latency without regression",
                base_commit=BASE, mode="native_code",
                baseline=dict(id="old", kind="code", sha256=h("old")),
                teacher=dict(id="teacher", kind="expert", sha256=h("teacher")),
                candidate=dict(id="candidate", kind="code", sha256=h("candidate")),
                capabilities=["code", "memory"],
                compatibility_profile=dict(artifact_sha256=h("candidate"), base_sha256=None,
                    tokenizer_sha256=None, vocab_sha256=None, template_sha256=None,
                    modality="text", projector_sha256=None, runtime_sha256=h("runtime"),
                    kernel_sha256=h("kernel"), dtype="not_applicable", attention_backend="not_applicable",
                    gpu_cc="cpu", alignment_mode="not_applicable"),
                evaluation=dict(suite_sha256=h("suite"), evaluator_sha256=h("evaluator"),
                    dataset_sha256=h("dataset"), holdout_sha256=h("holdout"), environment_sha256=h("test-environment"),
                    verifier_id="independent", required_checks=["heldout", "neighbor", "review"],
                    required_phases=["load", "run", "reload"],
                    metrics={"quality": dict(direction="higher", max_regression=0),
                             "latency_s": dict(direction="lower", max_regression=0)},
                    objective="latency_s", min_gain=0.1, peak_limits=dict(ram_bytes=1000000, vram_bytes=0)),
                runtime_target=dict(deployment_id="test-target-not-real-K1", environment_sha256=h("production-environment")),
                retirement=dict(required_capabilities=["code", "memory"],
                    source_files=[dict(path="fixtures/teacher.model", sha256=h("teacher-file"))],
                    restore_uri="fixture://durable-restore", restore_sha256=h("restore-bundle")))


def sign(payload, key=KEY, signer="independent"):
    return dict(signer_id=signer, payload=copy.deepcopy(payload),
                signature=hmac.new(key, E.DOMAIN + E.canonical(payload).encode(), hashlib.sha256).hexdigest())


def contender(db, barrier, out, event_id):
    store = E.Store(db, verifier_keys={"independent": KEY}, max_receipt_age_s=60)
    try:
        barrier.wait(timeout=5)
        try:
            store.transition("e1", "begin", expected_version=0, event_id=event_id)
            out.put("accepted")
        except E.ContractError as exc:
            out.put(str(exc))
    finally:
        store.close()


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.packets = T.Store(str(self.root / "packets"))
        self.packet = T.build_packet(sheet_id="fixture", canon_id="fixture", file_id="fixture",
            export_sha256=h("source"), repo="fixture/repo", base_commit=BASE, files=["fixtures/native.py"],
            expected_action="implement", allowed_tools=["edit", "test"], acceptance_ids=["heldout", "neighbor", "review"],
            constraints=[], desc="synthetic test packet")
        self.packets.import_packet(self.packet)
        self.m = manifest(self.packet["packet_id"])
        self.path = str(self.root / "contract.sqlite")
        self.store = self.open_store()
        self.store.propose(self.m, self.packets)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def open_store(self):
        return E.Store(self.path, verifier_keys={"independent": KEY}, max_receipt_age_s=60)

    def begin(self):
        self.store.transition("e1", "begin", expected_version=0, event_id="begin")

    def payload(self, action, version, event_id=None):
        return dict(schema=E.SCHEMA, evolution_id="e1", manifest_sha256=E.digest(self.m),
                    candidate_sha256=self.m["candidate"]["sha256"], action=action,
                    expected_version=version, event_id=event_id or action,
                    observed_at=1000, run_id="independent-run-" + action)

    def evaluation(self):
        p = self.payload("accept", 1)
        p.update(baseline_sha256=self.m["baseline"]["sha256"],
                 suite_sha256=self.m["evaluation"]["suite_sha256"],
                 evaluator_sha256=self.m["evaluation"]["evaluator_sha256"],
                 dataset_sha256=self.m["evaluation"]["dataset_sha256"],
                 holdout_sha256=self.m["evaluation"]["holdout_sha256"],
                 environment_sha256=self.m["evaluation"]["environment_sha256"],
                 scope="test", status="PASS", coverage=["code", "memory"],
                 checks=dict(heldout="PASS", neighbor="PASS", review="PASS"),
                 metrics=dict(quality=dict(baseline=0.9, candidate=0.9), latency_s=dict(baseline=2, candidate=1)),
                 transfer=dict(mode=self.m["mode"], status="PASS", teacher_sha256=self.m["teacher"]["sha256"],
                               candidate_sha256=self.m["candidate"]["sha256"], evidence_sha256=h("transfer-evidence")),
                 compatibility=dict(status="PASS", profile_sha256=E.digest(self.m["compatibility_profile"])),
                 footprint=dict(profile_sha256=E.digest(self.m["compatibility_profile"]), unit="bytes",
                    device_driver_sha256=h("device-driver"), tested_shape="fixture fixed input and concurrency",
                    phases={phase: dict(ram_bytes=100, vram_bytes=0, interval_s=1,
                           cpu_util_pct=80, gpu_util_pct=0) for phase in ["load", "run", "reload"]}))
        return p

    def accept(self):
        self.begin()
        return self.move("accept", 1, self.evaluation())

    def runtime(self, action="activate", version=2):
        p = self.payload(action, version)
        p.update(self.m["runtime_target"], scope="runtime", status="PASS", runtime_epoch="epoch-1",
                 observed_artifact_sha256=self.m["candidate"]["sha256"])
        return p

    def activate(self):
        self.accept()
        return self.move("activate", 2, self.runtime())

    def retirement(self):
        p = self.runtime("retire", 3)
        graph = dict(complete=True, revision="inventory-1", roots=["candidate", "service"],
                     nodes=dict(candidate=["library"], library=[], service=["candidate"], teacher=[]))
        p.update(active_leases=0, inventory_revision="inventory-1", dependency_graph=graph,
                 graph_sha256=E.digest(graph), source_files=copy.deepcopy(self.m["retirement"]["source_files"]),
                 teacher_capabilities=["code", "memory"],
                 cold_start=dict(status="PASS", teacher_absent=True, candidate_sha256=self.m["candidate"]["sha256"],
                    graph_sha256=E.digest(graph), suite_sha256=self.m["evaluation"]["suite_sha256"], coverage=["code", "memory"]),
                 recovery=dict(status="PASS", restore_uri=self.m["retirement"]["restore_uri"],
                    restore_sha256=self.m["retirement"]["restore_sha256"],
                    restored_artifact_sha256=self.m["teacher"]["sha256"], receipt_sha256=h("restore-run")))
        return p

    def move(self, action, version, payload, event_id=None):
        return self.store.transition("e1", action, expected_version=version,
            event_id=event_id or action, receipt=sign(payload), now=1010)

    def test_complete_pipeline_is_evidence_only_and_survives_reopen(self):
        self.activate()
        result = self.move("retire", 3, self.retirement())
        self.assertEqual(result["state"], "RETIREMENT_ELIGIBLE")
        self.store.close()
        self.store = self.open_store()
        self.assertEqual(self.store.get("e1")["version"], 4)
        self.assertEqual(self.store.queue_binding("e1")["task_id"], "existing-task-1")
        self.assertFalse((self.root / "queue.jsonl").exists())

    def test_step0_rejects_missing_inactive_tampered_and_wrong_base(self):
        for mutation in ("missing", "inactive", "tampered", "base"):
            with self.subTest(mutation=mutation):
                m = copy.deepcopy(self.m)
                m["evolution_id"] = mutation
                if mutation == "missing":
                    m["packet_id"] = "absent"
                elif mutation == "base":
                    m["base_commit"] = "2" * 40
                elif mutation == "inactive":
                    self.packets._set_active("fixture", "absent")
                else:
                    packet = copy.deepcopy(self.packet)
                    packet["desc"] = "changed"
                    Path(self.packets._file(packet["packet_id"])).write_text(json.dumps(packet))
                with self.assertRaises((E.ContractError, T.PacketError)):
                    self.store.propose(m, self.packets)
                Path(self.packets._file(self.packet["packet_id"])).write_text(json.dumps(self.packet))
                self.packets._set_active("fixture", self.packet["packet_id"])

    def test_manifest_copy_and_immutable_suite_before_evaluation(self):
        original = self.store.get("e1")["manifest"]
        self.m["evaluation"]["suite_sha256"] = h("different")
        self.assertEqual(self.store.get("e1")["manifest"], original)
        with self.assertRaisesRegex(E.ContractError, "immutable"):
            self.store.propose(self.m, self.packets)

    def test_same_author_or_untrusted_verifier_cannot_register(self):
        for verifier in ["author", "unknown"]:
            m = copy.deepcopy(self.m)
            m["evolution_id"] = verifier
            m["evaluation"]["verifier_id"] = verifier
            with self.assertRaises(E.ContractError):
                self.store.propose(m, self.packets)

    def test_manifest_cannot_omit_step0_acceptance_check(self):
        m = copy.deepcopy(self.m)
        m["evaluation"]["required_checks"].remove("review")
        with self.assertRaisesRegex(E.ContractError, "acceptance checks omitted"):
            self.store.propose(m, self.packets)

    def test_actual_multiprocess_cas_has_one_winner(self):
        ctx = multiprocessing.get_context("fork")
        barrier, out = ctx.Barrier(2), ctx.Queue()
        processes = [ctx.Process(target=contender, args=(self.path, barrier, out, "begin-" + str(i))) for i in range(2)]
        for process in processes:
            process.start()
        for process in processes:
            process.join(8)
            self.assertEqual(process.exitcode, 0)
        self.assertCountEqual([out.get(timeout=1), out.get(timeout=1)], ["accepted", "stale CAS"])
        self.assertEqual(self.store.get("e1")["version"], 1)

    def test_receipt_mutation_bad_key_and_wrong_signer_block(self):
        self.begin()
        p = self.evaluation()
        tampered = sign(p)
        tampered["payload"]["metrics"]["quality"]["candidate"] = 1
        for envelope in [tampered, sign(p, key=b"wrong" * 10), sign(p, signer="author")]:
            with self.subTest(envelope=envelope["signer_id"]):
                with self.assertRaises(E.ContractError):
                    self.store.transition("e1", "accept", expected_version=1, event_id="accept", receipt=envelope, now=1010)
        self.assertEqual(self.store.get("e1")["state"], "EVALUATING")

    def test_signed_receipt_still_requires_exact_identity_and_freshness(self):
        self.begin()
        bad = {"suite_sha256": h("changed-suite"), "candidate_sha256": h("other"),
               "evaluator_sha256": h("changed-evaluator"), "dataset_sha256": h("changed-dataset"),
               "holdout_sha256": h("changed-holdout"),
               "baseline_sha256": h("other"), "manifest_sha256": h("other"),
               "environment_sha256": h("other"), "expected_version": 0,
               "observed_at": 0, "event_id": "other", "scope": "runtime"}
        for field, value in bad.items():
            with self.subTest(field=field):
                p = self.evaluation()
                p[field] = value
                with self.assertRaises(E.ContractError):
                    self.move("accept", 1, p)

    def test_regression_missing_coverage_check_gain_and_measurement_reject(self):
        self.begin()
        mutations = [lambda p: p["metrics"]["quality"].update(candidate=0.89),
                     lambda p: p.update(coverage=["code"]),
                     lambda p: p["checks"].pop("review"),
                     lambda p: p["checks"].update(heldout="FAIL"),
                     lambda p: p["metrics"]["latency_s"].update(candidate=2),
                     lambda p: p["footprint"].update(unit="GB"),
                     lambda p: p["footprint"]["phases"].pop("reload"),
                     lambda p: p["footprint"]["phases"]["run"].update(vram_bytes=1),
                     lambda p: p["compatibility"].update(profile_sha256=h("wrong-profile")),
                     lambda p: p["transfer"].update(teacher_sha256=h("wrong-teacher")),
                     lambda p: p["transfer"].update(mode="expert"),
                     lambda p: p["metrics"]["quality"].update(candidate=float("nan"))]
        for i, mutate in enumerate(mutations):
            with self.subTest(case=i):
                p = self.evaluation()
                mutate(p)
                with self.assertRaises(E.ContractError):
                    self.move("accept", 1, p)

    def test_accepted_is_not_active_and_test_receipt_cannot_activate(self):
        self.accept()
        self.assertEqual(self.store.get("e1")["state"], "ACCEPTED")
        p = self.runtime()
        p["scope"] = "test"
        with self.assertRaisesRegex(E.ContractError, "runtime"):
            self.move("activate", 2, p)
        p = self.runtime()
        p["observed_artifact_sha256"] = h("old-runtime")
        with self.assertRaises(E.ContractError):
            self.move("activate", 2, p)
        with self.assertRaises(E.ContractError):
            self.move("retire", 2, self.retirement())

    def test_runtime_epoch_change_needs_new_signed_activation(self):
        self.activate()
        p = self.retirement()
        p["runtime_epoch"] = "epoch-2"
        with self.assertRaises(E.ContractError):
            self.move("retire", 3, p)
        p = self.runtime("activate", 3)
        p.update(runtime_epoch="epoch-2", event_id="reactivate")
        self.move("activate", 3, p, "reactivate")
        p = self.retirement()
        p.update(runtime_epoch="epoch-2", expected_version=4)
        self.assertEqual(self.move("retire", 4, p)["state"], "RETIREMENT_ELIGIBLE")

    def test_retirement_requires_full_live_graph_cold_start_and_recovery(self):
        self.activate()
        mutations = [lambda p: p.update(active_leases=1), lambda p: p.update(active_leases=None),
                     lambda p: p["dependency_graph"].update(complete=False),
                     lambda p: p["dependency_graph"]["nodes"]["library"].append("teacher"),
                     lambda p: p["dependency_graph"]["nodes"].pop("library"),
                     lambda p: p["dependency_graph"]["roots"].append("teacher"),
                     lambda p: p.update(inventory_revision="stale"),
                     lambda p: p.update(teacher_capabilities=["code", "memory", "voice"]),
                     lambda p: p["cold_start"].update(teacher_absent=False),
                     lambda p: p["cold_start"].update(coverage=["code"]),
                     lambda p: p["recovery"].update(status="UNKNOWN"),
                     lambda p: p["recovery"].update(restore_sha256=h("wrong-restore")),
                     lambda p: p["source_files"][0].update(sha256=h("different-file"))]
        for i, mutate in enumerate(mutations):
            with self.subTest(case=i):
                p = self.retirement()
                mutate(p)
                # Sign a coherent graph, so graph failures test closure, not just digest mismatch.
                p["graph_sha256"] = E.digest(p["dependency_graph"])
                p["cold_start"]["graph_sha256"] = p["graph_sha256"]
                with self.assertRaises(E.ContractError):
                    self.move("retire", 3, p)

    def test_expert_integration_does_not_imply_teacher_independence(self):
        m = copy.deepcopy(self.m)
        m.update(mode="expert", evolution_id="expert")
        self.store.propose(m, self.packets)
        p = self.retirement()
        p["dependency_graph"]["nodes"]["candidate"] = ["teacher"]
        p["graph_sha256"] = E.digest(p["dependency_graph"])
        p["cold_start"]["graph_sha256"] = p["graph_sha256"]
        with self.assertRaisesRegex(E.ContractError, "transitive dependency"):
            E.verify_retirement(m, p, self.runtime())

    def test_text_retokenized_distillation_is_valid_manifest(self):
        m = copy.deepcopy(self.m)
        m.update(mode="distill", evolution_id="distill")
        m["compatibility_profile"].update(alignment_mode="text_retokenized", tokenizer_sha256=h("different-tokenizer"))
        self.store.propose(m, self.packets)
        self.assertEqual(self.store.get("distill")["state"], "PROPOSED")

    def test_identical_replay_after_restart_does_not_append_second_acceptance(self):
        self.accept()
        self.store.close()
        self.store = self.open_store()
        result = self.move("accept", 1, self.evaluation())
        self.assertTrue(result["replayed"])
        self.assertEqual(self.store.get("e1")["version"], 2)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM events").fetchone()[0], 2)
        p = self.evaluation()
        p["run_id"] = "different-run"
        with self.assertRaisesRegex(E.ContractError, "event ID reused"):
            self.move("accept", 1, p)

    def test_failure_between_state_and_evidence_write_rolls_back_both(self):
        self.store.db.execute("CREATE TEMP TRIGGER fail_event BEFORE INSERT ON events BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        with self.assertRaises(sqlite3.DatabaseError):
            self.begin()
        self.assertEqual(self.store.get("e1")["state"], "PROPOSED")
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM events").fetchone()[0], 0)

    def test_cli_reads_binding_and_fails_closed_on_invalid_transition(self):
        key = self.root / "verifier.key"
        key.write_bytes(KEY)
        trust = self.root / "trust.json"
        trust.write_text(json.dumps(dict(max_receipt_age_s=60, verifier_key_files={"independent": str(key)})))
        command = [sys.executable, E.__file__, "--db", self.path, "--trust", str(trust)]
        r = subprocess.run(command + ["binding", "e1"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["packet_id"], self.packet["packet_id"])
        r = subprocess.run(command + ["transition", "e1", "activate", "--version", "0", "--event-id", "bad"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(json.loads(r.stderr)["status"], "HOLD")

    def test_malformed_manifest_and_receipt_shapes_fail_as_contract_errors(self):
        for field in ["evaluation", "runtime_target", "retirement", "compatibility_profile"]:
            for value in [None, [], "invalid", 7]:
                with self.subTest(field=field, value=value):
                    m = copy.deepcopy(self.m)
                    m[field] = value
                    with self.assertRaises(E.ContractError):
                        self.store.propose(m, self.packets)
        m = copy.deepcopy(self.m)
        m["evaluation"]["peak_limits"] = []
        with self.assertRaises(E.ContractError):
            self.store.propose(m, self.packets)
        for field in ["objective", "metrics"]:
            m = copy.deepcopy(self.m)
            m["evaluation"][field] = []
            with self.assertRaises(E.ContractError):
                self.store.propose(m, self.packets)
        m = copy.deepcopy(self.m)
        m["mode"] = []
        with self.assertRaises(E.ContractError):
            self.store.propose(m, self.packets)
        with self.assertRaises(E.ContractError):
            self.store.propose([], self.packets)
        self.begin()
        for field in ["transfer", "checks", "metrics", "compatibility", "footprint", "coverage"]:
            for value in [None, [], "invalid", 7]:
                with self.subTest(field=field, value=value):
                    p = self.evaluation()
                    p[field] = value
                    with self.assertRaises(E.ContractError):
                        self.move("accept", 1, p)
        for envelope in [[], None, "invalid", {"signer_id": [], "payload": {}, "signature": "x"}]:
            with self.assertRaises(E.ContractError):
                self.store.transition("e1", "accept", expected_version=1, event_id="accept", receipt=envelope, now=1010)
        for mutate in [lambda p: p["metrics"].update(quality=[]),
                       lambda p: p["footprint"].update(phases=[]),
                       lambda p: p["footprint"]["phases"].update(load=7)]:
            p = self.evaluation()
            mutate(p)
            with self.assertRaises(E.ContractError):
                self.move("accept", 1, p)
        self.move("accept", 1, self.evaluation())
        self.move("activate", 2, self.runtime())
        for field in ["dependency_graph", "cold_start", "recovery", "teacher_capabilities"]:
            for value in [None, [], "invalid", 7]:
                with self.subTest(field=field, value=value):
                    p = self.retirement()
                    p[field] = value
                    with self.assertRaises(E.ContractError):
                        self.move("retire", 3, p)

    def test_cli_malformed_manifest_returns_hold_without_traceback(self):
        key = self.root / "verifier.key"
        key.write_bytes(KEY)
        trust = self.root / "trust.json"
        trust.write_text(json.dumps(dict(max_receipt_age_s=60, verifier_key_files={"independent": str(key)})))
        invalid = self.root / "invalid.json"
        command = [sys.executable, E.__file__, "--db", self.path, "--trust", str(trust),
                   "propose", str(invalid), "--packet-root", str(self.root / "packets")]
        for content in ["[]", "{invalid json}"]:
            invalid.write_text(content)
            r = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(json.loads(r.stderr)["status"], "HOLD")

    def test_invalid_metric_direction_is_contract_error_and_cli_hold(self):
        key = self.root / "verifier.key"
        key.write_bytes(KEY)
        trust = self.root / "trust.json"
        trust.write_text(json.dumps(dict(max_receipt_age_s=60, verifier_key_files={"independent": str(key)})))
        invalid = self.root / "invalid-direction.json"
        command = [sys.executable, E.__file__, "--db", self.path, "--trust", str(trust),
                   "propose", str(invalid), "--packet-root", str(self.root / "packets")]
        for value in [[], {}]:
            m = copy.deepcopy(self.m)
            m["evaluation"]["metrics"]["quality"]["direction"] = value
            with self.subTest(value=value, interface="Python"):
                with self.assertRaisesRegex(E.ContractError, "metric direction"):
                    E.validate_manifest(m)
            with self.subTest(value=value, interface="CLI"):
                invalid.write_text(json.dumps(m))
                r = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(json.loads(r.stderr)["status"], "HOLD")
                self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
