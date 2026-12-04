import hashlib
from pathlib import Path
import tempfile
import unittest

from verify_stage import INPUTS, OUTPUTS, _pins, assess


class VerifyStageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.stage = Path(self.temp.name) / "stage"
        self.stage.mkdir()
        (self.stage / "acceptance").write_bytes(b"VERIFIED_STAGING_ONLY\n")
        d = self.stage / "candidate"
        d.mkdir()
        self.runtime = d / "service.py"
        self.runtime.write_bytes(b"good")
        self.fixture = {
            "acceptance": hashlib.sha256(b"VERIFIED_STAGING_ONLY\n").hexdigest(),
            "candidate/service.py": hashlib.sha256(b"good").hexdigest(),
        }

    def test_inventory(self):
        self.assertEqual(len(_pins(INPUTS)), 45)
        self.assertEqual(len(_pins(OUTPUTS)), 7)
        self.assertFalse(_pins(INPUTS).keys() & _pins(OUTPUTS).keys())

    def test_exact_hashes_and_acceptance(self):
        self.assertEqual(assess(self.stage, self.fixture)["status"], "PASS")
        self.runtime.write_bytes(b"bad")
        result = assess(self.stage, self.fixture)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["issues"], [{"path": "candidate/service.py", "code": "checksum_mismatch"}])

    def test_missing_runtime_cannot_pass_on_marker(self):
        self.runtime.unlink()
        self.assertEqual(assess(self.stage, self.fixture)["verified"], 1)

    def test_final_symlink_rejected_even_with_matching_content(self):
        copy = self.stage / "target"
        self.runtime.rename(copy)
        self.runtime.symlink_to(copy)
        self.assertEqual(assess(self.stage, self.fixture)["status"], "FAIL")

    def test_parent_symlink_rejected(self):
        real = self.stage / "real"
        self.runtime.parent.rename(real)
        self.runtime.parent.symlink_to(real, target_is_directory=True)
        self.assertEqual(assess(self.stage, self.fixture)["status"], "FAIL")

    def test_stage_symlink_rejected(self):
        link = self.stage.parent / "link"
        link.symlink_to(self.stage, target_is_directory=True)
        self.assertEqual(assess(link, self.fixture)["verified"], 0)

    def test_fifo_rejected_without_blocking(self):
        import os
        self.runtime.unlink()
        os.mkfifo(self.runtime)
        self.assertEqual(assess(self.stage, self.fixture)["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
