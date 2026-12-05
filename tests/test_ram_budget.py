# -*- coding: utf-8 -*-
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from deploy import ram_budget as rb
except ModuleNotFoundError:
    from pathlib import Path
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from deploy import ram_budget as rb


class RamAdmissionTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"NOX_RAM_HEADROOM_GB": "8"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for target, result in ((rb._cg_dirs, [str(self.root / "kid"), str(self.root)]),
                               (rb.host_avail_gb, 1000.0)):
            mock = patch.object(rb, target.__name__, return_value=result)
            mock.start()
            self.addCleanup(mock.stop)

    def put(self, rel, limit, usage, version=2, reclaim=None):
        d = self.root / rel
        d.mkdir(exist_ok=True)
        if version == 2:
            lim, use = "memory.max", "memory.current"
        else:
            lim, use = "memory.limit_in_bytes", "memory.usage_in_bytes"
        (d / lim).write_text(str(int(limit * rb.GB)) if isinstance(limit, (int, float)) else limit)
        if usage is not None:
            (d / use).write_text(str(int(usage * rb.GB)))
        if reclaim is not None:
            (d / "memory.stat").write_text("inactive_file %d\n" % (reclaim * rb.GB))

    def test_parent_consumption_counts_siblings(self):
        self.put("kid", 100, 8)
        self.put(".", 120, 85)
        r = rb.compute(with_tmpfs=False)
        self.assertEqual((r["budget_gb"], r["cgroup_usage_gb"], r["headroom_gb"]), (5.0, 85.0, 30.0))
        self.assertEqual(rb.cgroup_mem()[:2], (120 * rb.GB, 85 * rb.GB))

    def test_child_can_be_more_restrictive(self):
        self.put("kid", 64, 46)
        self.put(".", 120, 50)
        self.assertEqual(rb.budget_gb(with_tmpfs=False), 2.0)

    def test_v1_pair_and_unlimited_child(self):
        self.put("kid", "9223372036854771712", 3, version=1)
        self.put(".", 64, 47, version=1)
        self.assertEqual(rb.budget_gb(with_tmpfs=False), 1.0)

    def test_mixed_controller_usage_is_not_borrowed(self):
        self.put("kid", 64, 12, version=1)
        self.put(".", 120, None, version=2)
        (self.root / "memory.usage_in_bytes").write_text("5")
        self.assertEqual(rb.budget_gb(with_tmpfs=False), 0.0)
        self.assertTrue(rb.critical())

    def test_override_never_relaxes_cgroup_reserve(self):
        self.put("kid", 100, 60, reclaim=40)
        with patch.dict(os.environ, {"NOX_RAM_BUDGET_GB": "99"}):
            self.assertEqual(rb.budget_gb(with_tmpfs=False), 15.0)

    def test_override_never_relaxes_host_or_fallback(self):
        with patch.dict(os.environ, {"NOX_RAM_FALLBACK_CAP_GB": "12", "NOX_RAM_BUDGET_GB": "90"}):
            self.assertEqual(rb.budget_gb(with_tmpfs=False), 12.0)
            with patch.object(rb, "host_avail_gb", return_value=11.0):
                self.assertEqual(rb.budget_gb(with_tmpfs=False), 3.0)

    def test_override_and_tmpfs_are_independent_upper_caps(self):
        self.put("kid", 100, 60)
        with patch.dict(os.environ, {"NOX_RAM_BUDGET_GB": "9.999"}):
            with patch.object(rb.shutil, "disk_usage", return_value=type("DU", (), {"free": 5 * rb.GB})):
                self.assertEqual(rb.budget_gb(self.root / "tmpfs"), 5.0)
            self.assertEqual(rb.budget_gb(with_tmpfs=False), 9.99)

    def test_any_ancestor_crossing_critical_threshold_is_detected(self):
        self.put("kid", 100, 8)
        self.put(".", 120, 115)
        self.assertTrue(rb.critical())
        self.assertEqual(rb.budget_gb(with_tmpfs=False), 0.0)

    def test_bad_env_values_use_defaults_with_warnings(self):
        with patch.dict(os.environ, {"NOX_RAM_HEADROOM_GB": "NaN", "NOX_RAM_FALLBACK_CAP_GB": "inf", "NOX_RAM_BUDGET_GB": "-1"}):
            r = rb.compute(with_tmpfs=False)
        self.assertEqual(r["budget_gb"], 32.0)
        self.assertEqual(len(r["warnings"]), 4)


if __name__ == "__main__":
    unittest.main()
