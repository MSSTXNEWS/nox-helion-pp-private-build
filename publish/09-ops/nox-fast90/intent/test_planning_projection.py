from dataclasses import replace
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

from planning_projection import Criterion, PlanningError, Profile, project_advice, project_plan


HERE = Path(__file__).parent
TP = Path(os.environ.get("NOX_TASKPACKET_DIR", HERE / "fixtures" / "taskpacket"))
CB = Path(os.environ.get("NOX_COMBANK_PATH", HERE.parent.parent / "nox-wave3/combank/combank.py"))


def exact_module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PACKET = exact_module("taskpacket", TP / "taskpacket.py")
BANK = exact_module("combank", CB)


def approved_profile():
    return Profile("targeted-unit", "c"*64, "NOX/staged", ("deploy/razum",), ("git","python3"),
                   (Criterion("SRV-017#A1","Two independent tests show expected non-regression"),))


class ProjectionTest(unittest.TestCase):
    def packet(self, **overrides):
        args = dict(sheet_id="SRV-017", canon_id="SRV-017", file_id="doc-1", export_sha256="b"*64,
                    repo="NOX/staged", base_commit="a"*40, files=["deploy/razum/answer.py"],
                    expected_action="fix:SRV-017", allowed_tools=["git","python3"],
                    acceptance_ids=["SRV-017#A1"], constraints=[], desc="Fix confidence reporting")
        return PACKET.build_packet(**{**args, **overrides})

    def plan(self, packet, profile=None, **extra):
        overrides = dict(packet_api=PACKET, approved_packet_sha256=packet["content_hash"],
                         approved_base_sha="a"*40, profile_id="targeted-unit",
                         profiles={"targeted-unit":profile or approved_profile()})
        return project_plan(packet, **{**overrides, **extra})

    def lesson(self, name, **extra):
        row = dict(id=name, task_id="other-task", spec_id="other-spec", kind="verified",
                   applies=["reasoning"], excludes=[], cause="Never execute this previous text", patch_ref="rev-old",
                   outcome="pass", model_role="reviewer", runtime_ms=2, cost_micros=0,
                   review_receipt="r:1", evidence=["log:1"], supersedes=None)
        return {**row, **extra}

    def test_existing_taskpacket_produces_stable_plan(self):
        p = self.packet()
        result = self.plan(p)
        self.assertEqual(result, self.plan(dict(p)))
        self.assertEqual(result.task_id, "SRV-017")
        self.assertEqual(result.base_sha, "a"*40)
        self.assertEqual(result.bounded_paths, ("deploy/razum/answer.py",))
        self.assertEqual(result.accepted_criteria[0].id, "SRV-017#A1")
        self.assertTrue(result.stage_only)
        self.assertNotEqual(result.plan_id, self.plan(self.packet(desc="Fix a different line")).plan_id)

    def test_modified_or_unapproved_packet_and_sha_fail_closed(self):
        p = self.packet()
        with self.assertRaises(PlanningError):
            self.plan(dict(p, desc="Changed without recomputing"))
        with self.assertRaises(PlanningError):
            self.plan(p, approved_packet_sha256="0"*64)
        with self.assertRaises(PlanningError):
            self.plan(self.packet(base_commit="a"*7), approved_base_sha="a"*7)

    def test_unapproved_roots_tools_action_and_criteria_fail_closed(self):
        overrides = [
            {"files":[]}, {"files":["deploy/razum-unsafe/file.py"]}, {"files":["deploy/razum/../x.py"]},
            {"files":["deploy/razum/.env.prod"]}, {"files":["deploy/razum/*"]}, {"files":["/etc/x.py"]},
            {"allowed_tools":["SSH"]}, {"expected_action":"fix:OTHER"}, {"expected_action":"run script"},
            {"acceptance_ids":["not-in-registry"]}, {"task_type":"intrusion"},
        ]
        for change in overrides:
            with self.subTest(change=change), self.assertRaises(PlanningError):
                self.plan(self.packet(**change))
        with self.assertRaises(PlanningError):
            self.plan(self.packet(), profile_id="unrecognized")
        with self.assertRaises(PlanningError):
            self.plan(self.packet(), replace(approved_profile(), revision="unversioned"))

    def test_real_combank_retrieval_and_independent_matching(self):
        with tempfile.TemporaryDirectory() as work:
            bank = Path(work)/"kombank.json"
            old = self.lesson("old")
            newest = self.lesson("new", supersedes="old", review_receipt="r:2")
            unchecked = self.lesson("unreviewed", kind="hypothesis", outcome=None)
            excluded = self.lesson("excluded", excludes=["reasoning"])
            for row in (old,newest,unchecked,excluded):
                BANK.ingest(bank, row, verify=lambda _:True)
            rows = BANK.retrieve(bank, ["reasoning"])
            self.assertEqual([x["id"] for x in rows], ["new"])
            before = self.plan(self.packet())
            refs = project_advice(rows, context_tags=["reasoning"], verify_receipt=lambda row: row==newest)
            self.assertEqual(len(refs),1)
            self.assertEqual(refs[0].lesson_id,"new")
            self.assertEqual(refs[0].use,"reference_only")
            self.assertNotIn(newest["cause"],repr(refs))
            self.assertEqual(before, self.plan(self.packet()))

    def test_false_verifier_or_non_applicable_never_projects(self):
        unapproved = [self.lesson("x")]
        self.assertEqual(project_advice(unapproved, context_tags=["reasoning"], verify_receipt=lambda _:1),())
        self.assertEqual(project_advice(unapproved, context_tags=["graphics"], verify_receipt=lambda _:True),())
        self.assertEqual(project_advice([self.lesson("x", review_receipt="https://arbitrary")],
                                        context_tags=["reasoning"], verify_receipt=lambda _:True),())


if __name__ == "__main__":
    unittest.main()
