#!/usr/bin/env python3
"""Offline ONLY. Native OwnerPort/lease/COMBANK/STOP must still be checked on K1."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).parent))
import nox_auto15_native_megafleet_v12_8 as fleet

def valid_snapshot():
    return {
        "schema": fleet.OWNER_SCHEMA,
        "native_attested": True,
        "queue_is_incumbent": True,
        "owner_cas_healthy": True,
        "stop_healthy": True,
        "s03_healthy": True,
        "combank_healthy": True,
        "stop_active": False,
        "owner_epoch": 17,
        "stop_epoch": 21,
        "queue_revision": 29,
        "sample_age_s": 1.0,
        "owner_capabilities": list(fleet.REQUIRED_CAPS),
        "cpu_pct": 45.0,
        "gpu_pct": 35.0,
        "ram_headroom_pct": 24.0,  # capacity = 6
        "vram_headroom_pct": 20.0,
        "free_disk_gib": 16.0,
        "chat_p95_ms": 105.0,
        "chat_baseline_p95_ms": 100.0,
        "chat_state": "IDLE",
        "chat_idle_stable_pulses": 3,
        "active_leases": [],
    }

def lease(n):
    return {"slot_id":f"AUTO-{n:02d}", "task_id":f"PAS-{n:04d}",
            "revision":1,"fence":n,"stop_epoch":21}

class DynamicCapacityRegression(unittest.TestCase):
    def assert_hold(self, expected, s, role):
        with self.assertRaisesRegex(fleet.Hold,expected):
            fleet.verify_snapshot(s,role)

    def test_auto15_eligible_when_capacity_six_idle(self):
        s=valid_snapshot()
        self.assertIs(fleet.verify_snapshot(s,"15"),s)

    def test_any_specialty_eligible_when_capacity_six_idle(self):
        s=valid_snapshot()
        for role in fleet.ROLES:
            self.assertIs(fleet.verify_snapshot(s,role),s)

    def test_global_lease_capacity_six_rejects_seventh(self):
        s=valid_snapshot()
        s["active_leases"]=[lease(i) for i in range(1,7)]
        self.assert_hold("WAIT_NATIVE_RESOURCE_CAPACITY",s,"15")

    def test_six_capacity_not_reserved_by_lowest_number(self):
        s=valid_snapshot()
        s["active_leases"]=[lease(i) for i in range(1,6)]
        self.assertIs(fleet.verify_snapshot(s,"15"),s)

    def test_active_role_cannot_claim_second_task(self):
        s=valid_snapshot()
        s["active_leases"]=[lease(15)]
        self.assert_hold("WAIT_NATIVE_SLOT_ALREADY_LEASED",s,"15")

    def test_stop_active_rejects(self):
        s=valid_snapshot(); s["stop_active"]=True
        self.assert_hold("HOLD_STOP_ACTIVE_OR_UNKNOWN",s,"15")

    def test_stop_fencing_capability_mandatory(self):
        s=valid_snapshot()
        s["owner_capabilities"].remove("stop_epoch_fence")
        self.assert_hold("HOLD_NATIVE_OWNER_CAPABILITIES",s,"15")

    def test_stale_snapshot_rejects(self):
        s=valid_snapshot();s["sample_age_s"]=31
        self.assert_hold("HOLD_STALE_NATIVE_SNAPSHOT",s,"15")

    def test_busy_chat_rejects(self):
        s=valid_snapshot();s["chat_state"]="BUSY"
        self.assert_hold("HOLD_CHAT_PRIORITY",s,"15")

    def test_chat_p95_regression_rejects(self):
        s=valid_snapshot();s["chat_p95_ms"]=140
        self.assert_hold("HOLD_CHAT_P95_REGRESSION",s,"15")

    def test_duplicate_task_leases_rejected(self):
        s=valid_snapshot()
        a,b=lease(1),lease(2);b["task_id"]=a["task_id"]
        s["active_leases"]=[a,b]
        self.assert_hold("HOLD_DUPLICATE_OR_INVALID_LEASE",s,"15")

    def test_low_disk_capacity_one_global(self):
        s=valid_snapshot();s["free_disk_gib"]=7
        self.assertIs(fleet.verify_snapshot(s,"15"),s)
        s["active_leases"]=[lease(1)]
        self.assert_hold("WAIT_NATIVE_RESOURCE_CAPACITY",s,"15")

    def test_resource_hard_ceiling_rejects(self):
        s=valid_snapshot();s["cpu_pct"]=91
        self.assert_hold("HOLD_RESOURCE_CEILING",s,"15")

    def test_original_atomic_owner_gate_retained(self):
        import inspect
        source=inspect.getsource(fleet.work_once)
        self.assertIn("claim_and_start_exact",source)
        self.assertIn("expected_queue_revision",source)
        self.assertIn("owner_epoch=s",source)
        self.assertIn("stop_epoch=s",source)
        self.assertIn("resource_permit_sha256",source)
        self.assertIn("max_cpu_pct=INFER_CAP_CPU",source)
        self.assertIn("max_gpu_pct=INFER_CAP_GPU",source)
        self.assertNotIn("os.system",source)

if __name__=="__main__":
    unittest.main()
