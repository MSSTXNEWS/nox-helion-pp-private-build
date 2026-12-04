"""Offline regression for poller-to-router UTC receipt freshness."""
import ast
from datetime import datetime, timezone
import os
from pathlib import Path
import tempfile
import time
import unittest

from nox_receipt_router import encode, snapshot

NOW = 1796424000  # chosen clock, no dependency on wall time


def load_poller_header():
    # The real executable poller has production startup at module import.
    # Compile only its actual pure formatter; never import or run the poller.
    path = Path(__file__).with_name("nox_control_poll.py")
    tree = ast.parse(path.read_text(encoding="utf-8"))
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                    and n.name == "receipt_header")
    scope = {"time": time}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), scope)
    return scope["receipt_header"]


class ReceiptFreshnessTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "control_reports").mkdir()
        (self.root / "state").mkdir()
        self.header = load_poller_header()

    def put(self, slot, body, mtime=NOW):
        p = self.root / "control_reports" / (slot + ".txt")
        p.write_text(body, encoding="utf-8")
        os.utime(p, (mtime, mtime))
        return p

    def test_touched_old_rc_zero_keeps_actual_old_time(self):
        old = NOW - 3600
        self.put("slot421", self.header("slot421.cmd", 0, old - 1, old) + "raw private body")
        got = snapshot(self.root, now=NOW)
        row = got["slots"][0]
        self.assertEqual(row["id"], "slot421")
        self.assertEqual(row["result"], 0)
        observed = datetime.strptime(row["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        self.assertEqual(observed.timestamp(), old)
        self.assertGreater(NOW - observed.timestamp(), 120)
        self.assertNotIn(b"raw private body", encode(got))

    def test_legacy_mismatch_future_or_wrong_file_are_not_fresh(self):
        a = self.header("slot421.cmd", 0, NOW - 1, NOW)
        self.put("slot421", a.splitlines()[0] + "\n$ old report\n")
        b = self.header("slot422.cmd", 0, NOW - 61, NOW - 60)
        c = self.header("slot422.cmd", 0, NOW - 1, NOW)
        self.put("slot422", b.splitlines()[0] + "\n" + c.splitlines()[1] + "\n")
        self.put("slot423", self.header("slot423.cmd", 0, NOW + 1, NOW + 2))
        self.put("slot424", self.header("slot999.cmd", 0, NOW - 1, NOW))
        self.assertEqual(snapshot(self.root, now=NOW)["slots"], [])

    def test_poller_header_uses_utc_under_nonutc_host_clock(self):
        old = os.environ.get("TZ")
        try:
            os.environ["TZ"] = "GMT-7"
            time.tzset()
            header = self.header("slot422.cmd", "TIMEOUT", NOW - 1, NOW)
        finally:
            if old is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old
            time.tzset()
        utc = datetime.fromtimestamp(NOW, timezone.utc)
        self.assertIn(utc.strftime("%Y-%m-%d %H:%M:%S") + "  rc=TIMEOUT", header.splitlines()[0])
        self.assertEqual(header.splitlines()[1], "# nox-receipt-time " + utc.strftime("%Y-%m-%dT%H:%M:%SZ"))
        self.put("slot422", header)
        self.assertEqual(snapshot(self.root, now=NOW)["slots"][0]["result"], "TIMEOUT")


if __name__ == "__main__":
    unittest.main()
