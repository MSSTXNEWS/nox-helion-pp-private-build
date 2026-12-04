from pathlib import Path
import tempfile
import time
import unittest

from ops_canary import collect


class Canaries(unittest.TestCase):
    def test_existing_nox_file_shapes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            state = root/"state"
            state.mkdir()
            now = int(time.time())
            (state/"poller.hb").write_text(str(now))
            (state/"integration_report.json").write_text(
                '{"roles_closed":{"brain":{"url":"private"},"model/x":true},'
                '"roles_missing":["blocked"]}')
            data = collect(root, now=now)
            self.assertEqual(data["freshness_subject"],"control_poller")
            self.assertEqual(data["freshness"],"LIVE")
            self.assertEqual(data["roles"],{"brain":"DISCOVERED","blocked":"HOLD"})
            self.assertNotIn("private",repr(data))
            stale = collect(root, now=now+91)
            self.assertEqual(stale["freshness"],"STALE")
            self.assertEqual(stale["roles"]["brain"],"HOLD")

    def test_symlink_and_future_report_do_not_confirm_live(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            state = root/"state"
            state.mkdir()
            external = root/"other"
            now = int(time.time())
            external.write_text(str(now))
            receipt = state/"poller.hb"
            receipt.symlink_to(external)
            self.assertEqual(collect(root,now=now)["freshness"],"UNKNOWN")
            receipt.unlink()
            receipt.write_text(str(now+1))
            self.assertEqual(collect(root,now=now)["freshness"],"UNKNOWN")
            (state/"integration_report.json").write_text('['*600000)
            self.assertEqual(collect(root,now=now)["roles"],{})


if __name__ == "__main__":
    unittest.main()
