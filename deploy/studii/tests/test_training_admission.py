import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import train_infra


class TrainingAdmissionTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name) / "state"
        self.traces = self.state / "studii_traces"
        self.traces.mkdir(parents=True)
        self.permission = self.state / "TRAIN_OK"
        self.pause = self.state / "train_paused.json"
        self.stop = self.state / "NO_TRAIN"
        context = contextlib.ExitStack()
        self.addCleanup(context.close)
        context.enter_context(patch.multiple(train_infra, STATE=str(self.state),
                                            SRC=[str(self.traces)], DST=str(self.state / "train_corpus")))
        self.runner = context.enter_context(patch("subprocess.run", return_value=subprocess.CompletedProcess([], 17)))
        self.collect = context.enter_context(patch.object(train_infra, "collect"))

    def tearDown(self):
        self.runner.assert_not_called()
        self.collect.assert_not_called()

    def test_no_permission_and_explicit_stop(self):
        self.assertEqual(train_infra.run_night()["reason"], "TRAIN_OK_REQUIRED")
        self.permission.touch()
        self.stop.touch()
        self.assertEqual(train_infra.run_night()["reason"], "NO_TRAIN")
        self.assertFalse(train_infra.ready(min_examples=0))

    def test_pause_and_ambiguous_pause_veto(self):
        self.permission.touch()
        for payload, expected in [('{"paused":true}', "TRAIN_PAUSED"), ('{}', "INVALID_PAUSE_STATE"),
                                  ('{"paused":"false"}', "INVALID_PAUSE_STATE"), ('broken', "UNREADABLE_GATE_STATE")]:
            with self.subTest(payload=payload):
                self.pause.write_text(payload)
                decision = train_infra.run_night()
                self.assertEqual((decision["status"], decision["reason"], decision["exit_code"]),
                                 ("GATED", expected, 77))

    def test_insufficient_examples(self):
        self.permission.touch()
        self.pause.write_text('{"paused":false}')
        (self.traces / "sample.jsonl").write_text('{}\n' * 499)
        self.assertEqual(train_infra.run_night()["reason"], "INSUFFICIENT_EXAMPLES")

    def test_full_corpus_requires_transactional_executor(self):
        self.permission.touch()
        (self.traces / "sample.jsonl").write_text('{}\n' * 500)
        result = train_infra.report()
        self.assertEqual(result["traces"], {"studii_traces": 500})
        self.assertFalse(train_infra.ready())
        self.assertEqual(result["train_gate"], "CLOSED")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(train_infra.main(["night"]), 75)
        result = json.loads(output.getvalue())
        self.assertEqual((result["status"], result["reason"]), ("HOLD", "TRANSACTIONAL_EXECUTOR_REQUIRED"))
        self.permission.unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(train_infra.main(["night"]), 77)

    def test_revocation_during_trace_count(self):
        self.permission.touch()

        def count_and_revoke():
            self.permission.unlink()
            return {"studii_traces": 500}

        with patch.object(train_infra, "_trace_counts", side_effect=count_and_revoke):
            self.assertEqual(train_infra.run_night()["reason"], "TRAIN_OK_REQUIRED")

    def test_unreadable_traces(self):
        self.permission.touch()
        (self.traces / "sample.jsonl").write_bytes(b'\xff')
        self.assertEqual(train_infra.run_night()["reason"], "UNREADABLE_TRACES")

    def test_ambiguous_permission_marker(self):
        self.permission.mkdir()
        self.assertEqual(train_infra.run_night()["reason"], "TRAIN_OK_REQUIRED")
        self.permission.rmdir()
        self.permission.symlink_to(self.state / "missing")
        self.assertEqual(train_infra.run_night()["reason"], "TRAIN_OK_REQUIRED")
