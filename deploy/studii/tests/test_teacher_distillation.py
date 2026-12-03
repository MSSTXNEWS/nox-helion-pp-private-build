"""Synthetic teacher records and offline executor fixtures; no model, deployment or live deletion."""
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

STUDII = Path(__file__).resolve().parents[1]


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, STUDII / file)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def dump(file, rows):
    file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class Distillation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state = self.root / "state"
        self.train = self.state / "train"
        self.train.mkdir(parents=True)
        self.common = module("studii_common", "common.py")
        self.common.ROOT, self.common.STATE = str(self.root), str(self.state)
        with patch.dict(sys.modules, common=self.common):
            self.mod = module("studii_train", "train_infra.py")
        env = patch.dict(os.environ, NOX_LORA_CMD="externally_configured_fixture",
                         NOX_EVAL_CMD="externally_configured_fixture")
        env.start()
        self.addCleanup(env.stop)
        self.pins = [{"teacher_id":"suite/math", "revision":"a"*40}, {"teacher_id":"suite/units", "revision":"b"*40}]
        self.gold = [{**p, "id":str(i), "prompt":"holdout "+str(i), "expected":"gold "+str(i)} for i,p in enumerate(self.pins)]
        self.outputs = [{**p, "prompt":"training "+str(i), "response":"teacher reply "+str(i)} for i,p in enumerate(self.pins)]
        self.reviews = [dict(output_sha256=self.mod.output_sha(row), verified_by="independent-grader",
                             passed=True, training_allowed=True, evidence_ref="measurement:"+str(i))
                        for i,row in enumerate(self.outputs)]
        (self.train/"teachers.json").write_text(json.dumps(self.pins))
        (self.train/"student.json").write_text(json.dumps({"student_id":"suite/student","revision":"c"*40}))
        self.save()
        self.calls = []
        self.mode = "ok"

    def save(self):
        dump(self.train/"heldout.jsonl", self.gold)
        dump(self.train/"teacher_outputs.jsonl", self.outputs)
        dump(self.train/"verified_outputs.jsonl", self.reviews)

    def fixture(self, command, **kw):
        self.calls.append(command)
        out = Path(kw["out"])
        if command == "NOX_LORA_CMD":
            self.assertEqual(kw["student_revision"], "c"*40)
            if self.mode == "stub":
                (out/"adapter_config.json").write_text("{}")
                return True, ""
            header = json.dumps({"lora_A.weight":{"dtype":"F32","shape":[1,1],"data_offsets":[0,4]},
                                 "lora_B.weight":{"dtype":"F32","shape":[1,1],"data_offsets":[4,8]}}).encode()
            (out/"adapter_model.safetensors").write_bytes(len(header).to_bytes(8,"little")+header+struct.pack("<ff",0.25,0.5))
            return True, ""
        requests = [json.loads(line) for line in Path(kw["requests"]).read_text().splitlines()]
        self.assertTrue(all("expected" not in row for row in requests))
        args = {k:v for k,v in kw.items() if k not in ("out","requests")}
        answers = {row["id"]:"gold "+row["id"] for row in requests}
        record = dict(args,soul=.91,core=.86,heldout_answers=answers)
        if self.mode == "wrong_answer":
            record["heldout_answers"]["1"]="false"
        if self.mode == "wrong_sha":
            record["adapter_sha"]="d"*64
        if self.mode == "withdraw":
            self.reviews[1]["training_allowed"]=False
            self.save()
        if self.mode == "tamper":
            (out/"adapter_model.safetensors").write_bytes(b"deleted after evaluation")
        (out/"eval.json").write_text(json.dumps(record))
        return self.mode != "eval_failed", ""

    def run_batch(self, n=2):
        with patch.object(self.mod, "_cmd", side_effect=self.fixture):
            return self.mod.run_pipeline(n)

    def test_gate_closed_and_rejected_pipeline_never_runs_legacy(self):
        self.assertEqual(self.run_batch()["status"],"GATED")
        (self.state/"TRAIN_OK").touch()
        with patch.object(self.mod, "run_pipeline", return_value={"status":"REJECTED"}), patch.object(self.mod.subprocess,"run") as run:
            self.assertEqual(self.mod.run_night()["status"],"REJECTED")
            run.assert_not_called()

    def test_teacher_scoping_verification_privacy_and_dedup(self):
        unrelated = dict(self.outputs[0], revision="f"*40)
        spoofed = dict(self.outputs[1], response="new answer", passed=True, training_allowed=True)
        self.outputs += [self.outputs[0],unrelated,spoofed,{"prompt":"private trace","response":"private answer"}]
        self.save()
        batch=self.mod.build_sft(str(self.root/"work"))
        self.assertEqual(batch["examples"],2)
        self.assertEqual([t["examples"] for t in batch["teachers"]],[1,1])
        self.assertNotIn("private",Path(batch["path"]).read_text())
        self.reviews.append(dict(self.reviews[0],training_allowed=False))
        self.save()
        self.assertEqual(self.mod.build_sft(str(self.root/"other"))["examples"],1)
        (self.state/"TRAIN_OK").touch()
        self.assertEqual(self.run_batch(1)["status"],"HOLD")
        self.assertFalse(self.calls)

    def test_accepted_versioned_batch_replays_without_training_and_keeps_teachers(self):
        (self.state/"TRAIN_OK").touch()
        store = self.root/"models"
        store.mkdir()
        owned = store/"something-unique"
        owned.write_text("irreplaceable")
        result=self.run_batch()
        self.assertEqual(result["status"],"DONE",result)
        self.assertEqual(result["gate"]["heldout_passed"],True)
        self.assertEqual(result["sft"]["teachers"],[dict(p, examples=1) for p in self.pins])
        self.assertEqual(self.mod.ledger_verify(),{"ok":True,"n":1})
        self.assertEqual(self.run_batch()["status"],"ALREADY_ACCEPTED")
        self.assertEqual(self.calls,["NOX_LORA_CMD","NOX_EVAL_CMD"])
        self.assertEqual(len(list(self.train.glob("sft-run-*"))),1)
        for path in (store,self.root,self.train,owned):
            notice=self.mod.retire_teacher(dict(self.pins[0],path=str(path)),result["ledger"])
            self.assertEqual(notice["status"],"pending_gc")
            self.assertFalse(notice["removed"])
            self.assertNotIn("path",notice)
            self.assertEqual(owned.read_text(),"irreplaceable")
        self.assertEqual(self.mod.retire_teacher(dict(self.pins[0],revision="f"*40),result["ledger"])["status"],"HOLD")
        self.assertEqual(self.mod.retire_teacher(self.pins[0],"f"*64)["status"],"HOLD")

    def test_collection_never_copies_legacy_private_traces(self):
        traces=self.state/"razum_traces"
        traces.mkdir()
        dump(traces/"chat.jsonl",[{"prompt":"private message","reply":"private answer"}])
        receipt=self.mod.collect()
        self.assertEqual(receipt["examples"],2)
        files=list((self.state/"train_corpus").rglob("*"))
        payload=" ".join(p.read_text() for p in files if p.is_file())
        self.assertNotIn("private",payload)
        self.assertNotIn("teacher reply",payload)

    def test_same_prompt_in_holdout_blocks_every_teacher_before_training(self):
        (self.state/"TRAIN_OK").touch()
        self.gold[1]["prompt"]=self.outputs[0]["prompt"].upper()
        self.save()
        self.assertEqual(self.run_batch()["status"],"HOLD")
        self.assertFalse(self.calls)

    def test_stale_or_false_acceptance_paths_are_closed(self):
        (self.state/"TRAIN_OK").touch()
        for mode in ("stub","eval_failed","wrong_sha","wrong_answer","tamper","withdraw"):
            with self.subTest(mode=mode):
                self.mode=mode
                result=self.run_batch()
                self.assertIn(result["status"],("HOLD","REJECTED","GATED"),result)
                self.assertFalse((self.state/"genesis_ledger.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
