import unittest
from ops_browser import ScreenControl, c16_verdict


class BrowserContracts(unittest.TestCase):
    def test_browser_gate_is_fail_closed(self):
        full = {engine:dict(turns_verified=2, ndjson_deltas=3, history_count=150,
                           image_loaded=True, page_errors=[], evidence_sha256=str(i)*64)
                for i,engine in enumerate(("chromium","firefox","webkit"),1)}
        self.assertEqual(c16_verdict(full), ("PASS", {}))
        self.assertEqual(c16_verdict({"chromium":full["chromium"]})[0],"FAIL")
        full["webkit"]["image_loaded"] = False
        full["firefox"]["evidence_sha256"] = full["chromium"]["evidence_sha256"]
        self.assertEqual(c16_verdict(full)[1], {"firefox":("EVIDENCE_REUSED_ACROSS_BROWSERS",),
                         "webkit":("IMAGE_NOT_PROVEN",)})

    def test_takeover_blocks_old_input_and_expiry_holds(self):
        c = ScreenControl()
        x = c.takeover(by_owner=True,now=100,duration=15)
        self.assertFalse(x.permits_input(actor="agent",epoch=0,now=101))
        self.assertTrue(x.permits_input(actor="owner",epoch=1,now=101))
        self.assertFalse(x.permits_input(actor="agent",epoch=1,now=116))
        self.assertFalse(x.permits_input(actor="owner",epoch=1,now=116))
        with self.assertRaises(PermissionError):
            x.resume(by_owner=False)
        self.assertTrue(x.resume(by_owner=True).permits_input(actor="agent",epoch=2,now=116))


if __name__ == "__main__":
    unittest.main()
