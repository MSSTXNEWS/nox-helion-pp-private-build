from dataclasses import replace
import time
import unittest

from budget import Budget, Device
from engine_budget import FIXED, PER_SLOT, GPU, HostLimit, Profile
from schedule_checked import MiB, reserve_checked


class BrokerHandoff(unittest.TestCase):
    def setUp(self):
        self.dev = "GPU-12345678-9abc-1234-abcd-000000000001"
        self.other = "gpu-12345678-9abc-1234-abcd-000000000002"
        v = lambda host=0, gpu=0: {"host": host, self.dev: gpu}
        self.v = v
        now = time.time()
        self.p = Profile("pinned-engine", "prefill", "voice-and-prefill", now, 1, (self.dev,),
                         {x: v() for x in FIXED}, ({x: v() for x in PER_SLOT},),
                         v(10*MiB, 3*MiB + 1), v(1*MiB, MiB))
        self.s = dict(identity=self.p.identity, stage=self.p.stage, measurement=self.p.measurement,
                      slots=1, gpu_ids=(self.dev,), gpus={self.dev: GPU(48*MiB, 14*MiB)},
                      host_available=40*MiB, cgroups=(HostLimit("/work", 10*MiB, 40*MiB),
                                                      HostLimit("/", 20*MiB, 90*MiB)),
                      ancestor_paths=("/work", "/"), observed_at=now)
        self.b = Budget(margin_mib=1)
        mono = time.monotonic()
        self.b.update([Device(self.dev.lower(), 48, 14, mono), Device(self.other, 48, 48, mono)])

    def r(self, p=None, sample=None, **kw):
        settings = dict(enabled=True, broker=self.b, deadline=time.monotonic()+2)
        return reserve_checked(self.p if p is None else p,
                               self.s if sample is None else sample, **(settings | kw))

    def test_denied_measurements_do_not_create_leases(self):
        self.assertEqual(self.r(replace(self.p, incremental_peak=self.v(gpu=20*MiB))).reason,
                         "INSUFFICIENT_POOL_HEADROOM")
        self.assertEqual(self.r(sample=dict(self.s, host_available=1)).reason,
                         "INSUFFICIENT_POOL_HEADROOM")
        self.assertEqual(self.r(sample=dict(self.s, observed_at=0)).reason, "STALE_OR_UNKNOWN_SAMPLE")
        self.assertEqual(self.b.leases, {})

    def test_default_off_and_no_clock_overrides(self):
        self.assertIsNone(self.r(enabled=False).gpu_lease)
        self.assertEqual(self.r(sample=dict(self.s, now=time.time())).reason, "invalid_measurement_contract")
        self.assertEqual(self.b.leases, {})

    def test_eligible_goes_through_atomic_budget_on_pinned_device(self):
        result = self.r()
        self.assertEqual(result.status, "GPU_RESERVATION_ONLY")
        self.assertEqual(result.gpu_lease.device, self.dev.lower())
        self.assertEqual(result.gpu_lease.mib, 5)  # round up from 4MiB + 1 byte
        self.assertTrue(self.b.accepts(result.gpu_lease.token))
        self.assertIsNotNone(self.r().gpu_lease)
        # Another service can use capacity, so advisory success alone never
        # implies admission. The third 5MiB ticket exceeds the live 13MiB budget.
        self.assertEqual(self.r().reason, "existing_broker_denied")

    def test_no_fallback_to_free_gpu_and_no_expired_deadline(self):
        now = time.monotonic()
        self.b.update([Device(self.dev.lower(), 48, 1, now), Device(self.other, 48, 48, now)])
        self.assertEqual(self.r().reason, "existing_broker_denied")
        self.assertEqual(self.r(deadline=now-1).reason, "existing_broker_denied")
        self.assertEqual(self.r(sample=dict(self.s, gpu_ids=(self.dev, self.other))).reason,
                         "expected_one_pinned_gpu")
        self.assertEqual(self.b.leases, {})
