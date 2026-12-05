import importlib.util
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

FILE = Path(__file__).resolve().parents[1] / "deploy/razum/dialog_ctx.py"
spec = importlib.util.spec_from_file_location("nox_dialog_candidate", FILE)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

class Inline:
    def __init__(self):self.jobs=[]
    def submit(self,job):self.jobs.append(job)

class T(unittest.TestCase):
    def setUp(self):
        self.fake=Inline()
        self.ctx=patch.multiple(d,_COMPACT_POOL=self.fake,_COMPACT_SLOTS=threading.BoundedSemaphore(2),persist_ok=lambda:False,_cc=lambda:{"keep_turns":2})
        self.ctx.start();self.addCleanup(self.ctx.stop)
    def test_many_turns_coalesce(self):
        x=d.Dialog("fixture")
        for i in range(10):x.add_turn(str(i),"answer")
        self.assertEqual(len(self.fake.jobs),1)
        with patch.object(x,"_compress_once",return_value=True) as f:self.fake.jobs[0]()
        self.assertFalse(x._compacting);f.assert_called_once()
    def test_global_backpressure_keeps_history(self):
        xs=[d.Dialog(str(i)) for i in range(3)]
        for x in xs:
            for i in range(5):x.add_turn(str(i),"answer")
        self.assertEqual(len(self.fake.jobs),2);self.assertEqual(len(xs[2].turns),5)
        with patch.object(xs[0],"_compress_once",return_value=True):self.fake.jobs[0]()
        xs[2].add_turn("retry","answer");self.assertEqual(len(self.fake.jobs),3)
    def test_manual_compression_cannot_overlap(self):
        x=d.Dialog("fixture")
        with x._compression_lock, patch.object(x,"_compress_once") as f:
            self.assertFalse(x.compress());f.assert_not_called()
    def test_worker_error_releases_capacity(self):
        x=d.Dialog("fixture")
        self.assertTrue(x._schedule_compression())
        with patch.object(x,"_compress_once",side_effect=ValueError("test")):
            with self.assertRaises(ValueError):self.fake.jobs[0]()
        self.assertFalse(x._compacting)
        self.assertTrue(x._schedule_compression())
