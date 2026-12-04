import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import receipt_health as r


NOW = r.timestamp("2026-12-04T22:09:00Z")
START = r.timestamp("2026-12-04T22:08:00Z")
HEADER = b"# slot421.cmd  2026-12-04 22:08:20  rc=0"


class ReceiptHealth(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / "receipt.txt"

    def check(self, data=None, mode="slot-report", now=NOW, since=START, age=120):
        if data is not None:
            self.path.write_bytes(data)
        return r.evaluate(self.path, mode, "slot421", since, age, 90, now)

    def router(self, **overrides):
        data = {
            "schema": "nox.receipt-router.v1", "as_of": "2026-12-04T22:09:00Z",
            "poller_age_s": 1,
            "slots": [{"id": "slot421", "at": "2026-12-04T22:08:20Z", "result": 0}],
        }
        data.update(overrides)
        return self.check(json.dumps(data).encode(), "router")["status"]

    def test_pasted_and_file_formats(self):
        for data in (HEADER, b"\xef\xbb\xbf" + HEADER + b" (0s)\r\nsecret", HEADER + " (0с)\n".encode()):
            got = self.check(data)
            self.assertEqual(got["status"], "FRESH_SUCCESS")
            self.assertFalse(got["live_service_checked"])
            self.assertNotIn("secret", json.dumps(got))

    def test_old_pass_and_cutover_window(self):
        self.assertEqual(self.check(HEADER, now=NOW + 3600)["status"], "STALE")
        self.assertEqual(self.check(HEADER, since=NOW)["status"], "BEFORE_WINDOW")

    def test_copy_time_does_not_make_old_receipt_current(self):
        self.path.write_bytes(HEADER)
        os.utime(self.path, (NOW + 7200, NOW + 7200))
        self.assertEqual(self.check(now=NOW + 7200)["status"], "STALE")

    def test_nonzero_and_timeout(self):
        for result in (b"rc=72", b"rc=TIMEOUT", b"rc=ERR"):
            data = HEADER.replace(b"rc=0", result)
            self.assertEqual(self.check(data)["status"], "SLOT_FAILED")

    def test_bad_text(self):
        for data in (
            HEADER.replace(b"421", b"420"), HEADER + b"exec",
            b" " * 300, HEADER.replace(b"22:08:20", b"23:08:20"),
            HEADER.replace(b"12-04", b"02-31"),
        ):
            self.assertEqual(self.check(data)["status"], "INVALID")

    def test_router_pulse(self):
        self.assertEqual(self.router(), "FRESH_SUCCESS")
        self.assertEqual(self.router(poller_age_s=91), "POLL_STALE")
        self.assertEqual(self.router(poller_age_s=None), "POLL_UNKNOWN")
        self.assertEqual(self.router(poller_age_s=True), "INVALID")
        self.assertEqual(self.router(as_of="2026-12-04T22:06:00Z", slots=[]), "STALE")
        self.assertEqual(self.router(slots=[]), "SLOT_MISSING")

    def test_bad_router(self):
        entry = {"id": "slot421", "at": "2026-12-04T22:08:20Z", "result": 0}
        self.assertEqual(self.router(slots=[entry, entry]), "INVALID")
        self.assertEqual(self.router(slots=[dict(entry, result=False)]), "INVALID")
        self.assertEqual(self.router(slots=[dict(entry, at="2026-12-04T22:10:00Z")]), "INVALID")
        self.assertEqual(self.router(schema="anything else"), "INVALID")
        self.assertEqual(self.check(b'{"slots":[],"slots":[]}', "router")["status"], "INVALID")

    @unittest.skipUnless(os.name == "posix", "requires POSIX symlink/fifo behavior")
    def test_missing_and_link_and_fifo(self):
        self.assertEqual(self.check()["status"], "UNAVAILABLE")
        target = self.root / "real.txt"
        target.write_bytes(HEADER)
        self.path.symlink_to(target)
        self.assertEqual(self.check()["status"], "INVALID")
        self.path.unlink()
        os.mkfifo(self.path)
        self.assertEqual(self.check()["status"], "INVALID")
        directory = self.root / "linked"
        directory.symlink_to(self.root, target_is_directory=True)
        self.path = directory / "real.txt"
        self.assertEqual(self.check()["status"], "INVALID")


if __name__ == "__main__":
    unittest.main()

