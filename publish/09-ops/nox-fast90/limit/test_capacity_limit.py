import time
import unittest

from capacity_limit import derive, reserve_writer_gpu, writer_decision

NOW = 100000

def row(w, t, *, passed=True, end=NOW-1, begin=None, **kw):
    d = dict(profile="same-install", writers=w, cpu_tests=t,
             started_at=end-301 if begin is None else begin, finished_at=end,
             offered_writers=w+2, offered_cpu_tests=t+2, reached_writers=w,
             reached_cpu_tests=t, chat_samples=3, chat_p95_ms=24 if passed else 101,
             chat_headroom_mib=64, oom=False, failed_jobs=0)
    return dict(d, **kw)

class Limit(unittest.TestCase):
    def setUp(self):
        self.rows = [row(i,0) for i in range(1,6)] + [row(0,i) for i in range(1,4)]
        self.rows += [row(6,0,passed=False), row(0,4,passed=False), row(4,2)]

    def d(self, rows=None, **kw):
        cfg = dict(expected_profile="same-install", chat_reserve_mib=64,
                   chat_p95_limit_ms=100, now=NOW)
        return derive(self.rows if rows is None else rows, **(cfg | kw))

    def test_strict_integer_floor_and_measured_joint_case(self):
        plan = self.d()
        self.assertEqual((plan.status,plan.measured_writers,plan.measured_cpu_tests), ("READY",5,3))
        self.assertEqual((plan.writer_cap,plan.cpu_test_cap), (4,2))
        self.assertEqual(self.d(self.rows[:-1]).reason, "measured_mixed_pair_not_proven")

    def test_missing_saturation_or_old_data_goes_hold(self):
        without = self.rows[:8]+self.rows[9:]
        self.assertEqual(self.d(without).reason, "measured_maximum_not_proven")
        self.assertEqual(self.d(without, hard_writer_max=5).status, "READY")
        self.assertEqual(self.d(self.rows[:-1] + [row(4,2,end=NOW-4000)]).status, "HOLD")
        self.assertEqual(self.d(self.rows[:-1] + [row(4,2,begin=NOW-20)]).status, "HOLD")
        self.assertEqual(self.d(self.rows[:-1] + [row(4,2,end=NOW+1)]).status, "HOLD")

    def test_incomplete_measurement_contradictory_peak_and_chat_reserve(self):
        self.assertEqual(self.d(self.rows+[row(7,0)]).status, "HOLD")
        self.assertEqual(self.d(self.rows+[row(4,2,chat_headroom_mib=63)]).status, "HOLD")
        self.assertEqual(self.d(self.rows[:-1]+[row(4,2,reached_cpu_tests=1)]).status, "HOLD")
        self.assertEqual(self.d([row(1,0),row(2,0,passed=False),row(0,1,passed=False)]).reason,
                         "measured_writer_cap_is_zero")

    def test_writer_config_enforces_opt_in_limits_and_chat(self):
        plan = self.d()
        def gate(**kw):
            cfg = dict(enabled=True, active_writers=3, active_cpu_tests=2,
                       chat_active=False, host_reserved=True, now=NOW)
            return writer_decision(plan, **(cfg | kw))
        self.assertEqual(gate(), "ELIGIBLE_FOR_EXISTING_BROKER")
        self.assertEqual(gate(enabled=False), "NOT_RUN")
        for kw in (dict(active_writers=4),dict(active_cpu_tests=3),
                   dict(chat_active=True),dict(host_reserved=False),dict(now=plan.valid_until+1)):
            self.assertEqual(gate(**kw), "HOLD")

    def test_existing_budget_authoritatively_denies_or_reserves(self):
        from budget import Budget, Device
        b = Budget(margin_mib=1)
        now = time.monotonic()
        b.update([Device("gpu-exact", 10, 4, now), Device("gpu-other",10,10,now)])
        cfg = dict(budget=b,need_mib=4,gpu="gpu-exact",deadline=now+5)
        self.assertIsNone(reserve_writer_gpu("HOLD", **cfg))
        self.assertIsNone(reserve_writer_gpu("ELIGIBLE_FOR_EXISTING_BROKER", **cfg))
        self.assertFalse(b.leases)
        ticket = reserve_writer_gpu("ELIGIBLE_FOR_EXISTING_BROKER", **(cfg | {"need_mib":3}))
        self.assertEqual(ticket.device, "gpu-exact")
