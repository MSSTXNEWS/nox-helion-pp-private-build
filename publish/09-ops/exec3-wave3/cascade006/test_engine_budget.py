from dataclasses import replace
import unittest

from engine_budget import FIXED, PER_SLOT, GPU, HostLimit, Profile, evaluate


class BudgetCheck(unittest.TestCase):
    def setUp(self):
        self.dev = ("GPU-a", "GPU-b")
        self.v = lambda host=0, a=0, b=0: {"host": host, "GPU-a": a, "GPU-b": b}
        self.p = Profile("build-model-config", "prefill", "mixed-post-cold", 995, 2, self.dev,
                         {k: self.v() for k in FIXED},
                         tuple({k: self.v() for k in PER_SLOT} for _ in range(2)),
                         self.v(20, 2, 2), self.v(5, 1, 1))
        self.args = dict(identity=self.p.identity, stage="prefill",
                         measurement="mixed-post-cold", slots=2, gpu_ids=self.dev,
                         gpus={"GPU-a": GPU(48, 14), "GPU-b": GPU(48, 40)},
                         host_available=128, cgroups=(HostLimit("/worker", 10, None), HostLimit("/", 90, 128)),
                         ancestor_paths=("/worker", "/"), observed_at=999, now=1000)

    def e(self, p=None, **kw):
        return evaluate(self.p if p is None else p, **(dict(self.args, **kw)))

    def test_components_slots_and_peak_not_double_charged(self):
        p = replace(self.p, components={**self.p.components, "host_copy": self.v(4, 0, 0),
                                         "ple": self.v(0, 2, 0), "projector": self.v(0, 1, 0),
                                         "codec": self.v(0, 2, 0)},
                    slot_components=tuple({**s, "kv": self.v(3, 2, 0), "ssm": self.v(1, 0, 1)}
                                          for s in self.p.slot_components))
        r = self.e(p)
        self.assertEqual(r["status"], "ELIGIBLE_FOR_BROKER")
        self.assertIs(r["granted"], False)
        self.assertEqual(r["required_bytes"], self.v(25, 10, 3))

    def test_14_headroom_not_enough_for_20_even_with_another_device(self):
        p = replace(self.p, components={**self.p.components, "weights": self.v(a=20)})
        r = self.e(p)
        self.assertEqual(r["status"], "HOLD")
        self.assertEqual(r["insufficient"], ["GPU-a"])

    def test_effective_host_limit_min_of_all_ancestors_and_physical(self):
        p = replace(self.p, incremental_peak=self.v(38, 2, 2))
        self.assertEqual(self.e(p)["insufficient"], ["host"])
        self.assertEqual(self.e(host_available=24)["insufficient"], ["host"])
        self.assertEqual(self.e(cgroups=self.args["cgroups"][:1])["reason"], "INCOMPLETE_HOST_OR_CGROUP_SAMPLE")

        self.assertEqual(self.e(cgroups=(HostLimit("/a/b", 10, None), HostLimit("/", 90, 128)),
                                ancestor_paths=("/a/b", "/"))["reason"], "INCOMPLETE_HOST_OR_CGROUP_SAMPLE")

    def test_missing_and_unknown_never_accepted(self):
        self.assertEqual(self.e(replace(self.p, components={k: self.v() for k in FIXED if k!="ple"}))["reason"], "MISSING_OR_INVALID_MEASUREMENT")
        self.assertEqual(self.e(replace(self.p, slot_components=self.p.slot_components[:1]))["reason"], "MISSING_OR_INVALID_MEASUREMENT")
        self.assertEqual(self.e(replace(self.p, incremental_peak=self.v(a=None)))["reason"], "MISSING_OR_INVALID_MEASUREMENT")
        self.assertEqual(self.e(gpus={})["reason"], "DEVICE_SAMPLE_MISSING_OR_INVALID")

    def test_stale_future_wrong_stage_and_engine_build(self):
        self.assertEqual(self.e(observed_at=980)["reason"], "STALE_OR_UNKNOWN_SAMPLE")
        self.assertEqual(self.e(observed_at=1001)["reason"], "STALE_OR_UNKNOWN_SAMPLE")
        self.assertEqual(self.e(replace(self.p, measured_at=1001))["reason"], "STALE_OR_UNKNOWN_PROFILE")
        self.assertEqual(self.e(identity="different-build")["reason"], "PROFILE_MISMATCH")
        self.assertEqual(self.e(stage="decode")["reason"], "PROFILE_MISMATCH")
