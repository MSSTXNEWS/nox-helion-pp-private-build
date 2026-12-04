from datetime import datetime, timezone
import hashlib
import unittest

from candidate_report import authenticate, decode, validate


FIXTURE_KEY = b"x"*32
TEST_PRODUCER_KEY = b"q"*32
NOW = datetime(2026, 12, 4, 22, 38, 6, tzinfo=timezone.utc)


def at(second):
    return f"2026-12-04T22:38:{second:02d}Z"


def inputs(key=FIXTURE_KEY, profile="FIXTURE"):
    expected = [{"request_sha256":"a"*64,"answer_sha256":"b"*64},
                {"request_sha256":"c"*64,"answer_sha256":"d"*64}]
    policy = {"schema":"nox.canary.policy.v1","profile":profile,"run_id":"run1","producer":"independent",
              "instance":"K1","source_revision":"a"*40,"artifacts":{"server":"e"*64}, "model":"pinned-model",
              "isolation_runner":"separate-state-lane","expected_probes":expected,
              "key_sha256":hashlib.sha256(key).hexdigest(),"not_before":at(0),"expires_at":at(30)}
    report = {"schema":"nox.canary.report.v1","mode":profile,"run_id":"run1","producer":"independent",
              "instance":"K1","source_revision":"a"*40,"artifacts":{"server":"e"*64},
              "status":"PASS","started_at":at(1),"finished_at":at(6),
              "isolation":{"runner":"separate-state-lane","bind_host":"127.0.0.1","isolated_state":True,
                           "working_service_unchanged":True,"healthy_before":True,"healthy_after":True,
                           "candidate_started_at":at(2),"candidate_stopped_at":at(5),"evidence_sha256":"f"*64},
              "calls":[{**pin,"kind":"real_local_model","model":"pinned-model","generation_id":f"id-{n}",
                        "backend_event_sha256":str(n)*64,"status":"PASS","started_at":at(2+n),
                        "finished_at":at(3+n),"prompt_tokens":12,"generated_tokens":2}
                       for n,pin in enumerate(expected)]}
    return policy, report


class ReportGate(unittest.TestCase):
    def assertReport(self, outcome, policy, report, key=TEST_PRODUCER_KEY, now=NOW):
        self.assertEqual(validate(policy, authenticate(key, report), key, now=now), outcome)

    def test_fixture_cannot_authorize_even_with_success_marker(self):
        policy, report = inputs()
        self.assertReport("FIXTURE_OR_NONLIVE", policy, report, FIXTURE_KEY)
        report["mode"] = "LIVE"
        self.assertReport("FIXTURE_OR_NONLIVE", policy, report, FIXTURE_KEY)

    def test_fixture_key_cannot_sign_live_policy(self):
        p, r = inputs(TEST_PRODUCER_KEY, "LIVE")
        self.assertReport("UNTRUSTED_PRODUCER", p, r, FIXTURE_KEY)

    def test_synthetic_live_schema_exercises_gate_logic_only(self):
        policy, report = inputs(TEST_PRODUCER_KEY, "LIVE")
        self.assertReport("PASS_ATTESTED_LIVE", policy, report)
        # This temporary in-memory test policy is not an installation policy or receipt.

    def test_bit_flip_and_mismatched_deployment_pins(self):
        p, r = inputs(TEST_PRODUCER_KEY, "LIVE")
        envelope = authenticate(TEST_PRODUCER_KEY, r)
        envelope["report"]["artifacts"]["server"] = "0"*64
        self.assertEqual(validate(p,envelope,TEST_PRODUCER_KEY,now=NOW),"UNTRUSTED_PRODUCER")
        self.assertReport("DEPLOYMENT_IDENTITY", p, r)
        r["artifacts"] = p["artifacts"].copy()
        r["source_revision"] = "b"*40
        self.assertReport("DEPLOYMENT_IDENTITY", p, r)

    def test_checks_isolation_before_accepting_model(self):
        p, r = inputs(TEST_PRODUCER_KEY, "LIVE")
        r["isolation"]["working_service_unchanged"] = 1
        self.assertReport("ISOLATION", p, r)

    def test_missing_duplicated_or_fixture_generation(self):
        p, r = inputs(TEST_PRODUCER_KEY, "LIVE")
        r["calls"][0]["kind"] = "fixture"
        self.assertReport("MODEL_EVIDENCE", p, r)
        r["calls"][0]["kind"] = "real_local_model"
        r["calls"][1]["generation_id"] = r["calls"][0]["generation_id"]
        self.assertReport("MODEL_EVIDENCE", p, r)
        r["calls"] = []
        self.assertReport("MODEL_EVIDENCE", p, r)

    def test_rejects_bad_order_or_expired_run(self):
        p, r = inputs(TEST_PRODUCER_KEY, "LIVE")
        r["calls"][0]["finished_at"] = at(5)
        self.assertReport("TIMESTAMP", p, r)
        self.assertReport("RUN_WINDOW", p, r, now=NOW.replace(second=31))

    def test_duplicate_keys_are_invalid(self):
        with self.assertRaises(ValueError):
            decode(b'{"mode":"LIVE","mode":"FIXTURE"}')


if __name__ == "__main__":
    unittest.main()
