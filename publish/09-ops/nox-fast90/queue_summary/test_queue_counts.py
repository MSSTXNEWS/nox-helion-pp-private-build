import json
from pathlib import Path
import tempfile
import unittest
from queue_counts import counts

class Counter(unittest.TestCase):
    def test_overlap_blocked_and_review_are_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); state=root/"state"; sw=state/"selfwork"; sw.mkdir(parents=True)
            (state/"nox_work.json").write_text(json.dumps({"open":[{"id":"a","desc":"code"},{"id":"b","desc":"code"}]}))
            (sw/"queue.jsonl").write_text('{"id":"a","desc":"code"}\n{"id":"c","desc":"code"}\n')
            (sw/"done.json").write_text('{"b":{"status":"blocked"},"c":{"status":"ready_for_review"},"old":{"status":"ready_for_review"}}')
            (sw/"holds.json").write_text('{"a":{},"b":{}}')
            result=counts(root)
            self.assertEqual((result["queue_ids"],result["open_remaining"],result["held_open"]),(3,1,1))
            self.assertEqual((result["blocked"],result["ready_for_review"]),(1,1))
            self.assertIsNone(result["independently_accepted"])
    def test_no_source_does_not_read_as_empty_queue(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                counts(Path(d))
