"""WAVE-4: безопасность/наблюдаемость (IMP-SAFE-001/016/018/022/023, IMP-OBS-001/002/003) и правила канона (K-01/09/10/11/12/13/15/17). TL1 в клоне."""
import json, time, unittest
from _env import make_env, sign


class Isolation(unittest.TestCase):
    def test_levels_and_no_silent_downgrade(self):
        from nox.safety.isolation import select, Level, required_level; from nox.common import Hold
        self.assertEqual(select("generated_code", {Level.NAMESPACE, Level.CONTAINER, Level.MICROVM}), Level.CONTAINER)
        self.assertEqual(select("third_party_code", {Level.CONTAINER, Level.GVISOR, Level.MICROVM}), Level.MICROVM)
        with self.assertRaises(Hold): select("third_party_code", {Level.NAMESPACE, Level.CONTAINER, Level.GVISOR})
        with self.assertRaises(Hold): select("generated_code", {Level.NAMESPACE})
        self.assertEqual(required_level("никакой-неизвестный"), Level.MICROVM)          # неизвестный риск = строжайший
    def test_probe_returns_set_without_exec(self):
        from nox.safety.isolation import probe; self.assertIsInstance(probe(), set)


class Trifecta(unittest.TestCase):
    def test_third_cap_blocked(self):
        from nox.safety.trifecta import TrifectaSession; from nox.common import Hold
        s = TrifectaSession(); s.grant({"caps": ["private_data"]}); s.grant({"caps": ["untrusted_content"]})
        with self.assertRaises(Hold) as e: s.grant({"caps": ["external_comm"]})
        self.assertIn("LETHAL_TRIFECTA", str(e.exception)); self.assertNotIn("external_comm", s.caps)       # отказ не накапливает
    def test_two_of_three_ok_and_sticky(self):
        from nox.safety.trifecta import TrifectaSession; from nox.common import Hold
        s = TrifectaSession(); s.grant({"caps": ["private_data", "external_comm"]}); s.grant({"caps": ["private_data"]})
        with self.assertRaises(Hold): s.grant({"caps": ["untrusted_content"]})
    def test_unlabeled_tool_is_all_three(self):
        from nox.safety.trifecta import TrifectaSession, classify, ALL; from nox.common import Hold
        self.assertEqual(classify({}), ALL); self.assertEqual(classify({"caps": ["wat"]}), ALL)
        with self.assertRaises(Hold): TrifectaSession().grant({"name": "mystery"})


class Taint(unittest.TestCase):
    def test_untrusted_cannot_reach_tool_grant_or_shell(self):
        from nox.safety.taint import Tainted, check_sink; from nox.common import Hold
        w = Tainted.of("rm -rf /", "UNTRUSTED")
        for sink in ("tool_grant", "shell", "mandate", "protected_write"):
            with self.assertRaises(Hold): check_sink(w, sink)
    def test_join_keeps_labels_and_map_does_not_launder(self):
        from nox.safety.taint import Tainted, check_sink; from nox.common import Hold
        a = Tainted.of("cmd", "OWNER"); b = Tainted.of("data", "UNTRUSTED"); j = a.join(b, "cmd data")
        with self.assertRaises(Hold): check_sink(j.map(str.upper), "shell")
        self.assertEqual(check_sink(a, "shell"), "cmd")
    def test_unlabeled_default_untrusted_and_unknown_sink(self):
        from nox.safety.taint import Tainted, check_sink; from nox.common import Hold
        self.assertEqual(Tainted.of("x").labels, frozenset({"UNTRUSTED"}))
        with self.assertRaises(Hold): check_sink(Tainted.of("x", "OWNER"), "nonexistent")
        with self.assertRaises(Hold): check_sink(Tainted("x", frozenset()), "tool_grant")      # пустая метка — не доверие
    def test_memory_sink_allows_model_blocks_untrusted(self):
        from nox.safety.taint import Tainted, check_sink; from nox.common import Hold
        self.assertEqual(check_sink(Tainted.of("f", "MODEL"), "memory_long"), "f")
        with self.assertRaises(Hold): check_sink(Tainted.of("f", "UNTRUSTED"), "memory_long")


class MandateToken(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def _tok(self, **kw):
        t = {"jti": "j1", "sub": "T-1", "scope": ["sandbox"], "iat": time.time(), "exp": time.time() + 600}; t.update(kw); return sign(t, self.key)
    def test_valid_and_replay_refused(self):
        from nox.safety import mandate_token as mt; from nox.common import Hold
        t = self._tok(); mt.verify(t, "T-1", "sandbox")
        with self.assertRaises(Hold) as e: mt.verify(t, "T-1", "sandbox")
        self.assertIn("REPLAY", str(e.exception))
    def test_tampered_wrong_task_scope_ttl(self):
        from nox.safety import mandate_token as mt; from nox.common import Hold
        t = self._tok(); t["scope"] = ["sandbox", "main"]
        with self.assertRaises(Hold): mt.verify(t, "T-1", "sandbox")                       # подпись сломана правкой
        with self.assertRaises(Hold): mt.verify(self._tok(jti="a"), "T-2", "sandbox")
        with self.assertRaises(Hold): mt.verify(self._tok(jti="b"), "T-1", "main")
        with self.assertRaises(Hold): mt.verify(self._tok(jti="c", scope=["sandbox", "main"]), "T-1", "sandbox")     # шире мандата
        with self.assertRaises(Hold): mt.verify(self._tok(jti="d", exp=time.time() + 7200), "T-1", "sandbox")
        with self.assertRaises(Hold): mt.verify(self._tok(jti="e", exp=time.time() - 1), "T-1", "sandbox")
    def test_outlives_mandate_unsigned_revoked_action(self):
        from nox.safety import mandate_token as mt; from nox.common import Hold
        make_env(ttl=100); 
        import os; key = open(os.environ["NOX_OWNER_MAC_KEY_FILE"], "rb").read().strip()
        t = sign({"jti": "o", "sub": "T-1", "scope": ["sandbox"], "iat": time.time(), "exp": time.time() + 3000}, key)
        with self.assertRaises(Hold) as e: mt.verify(t, "T-1", "sandbox")
        self.assertIn("OUTLIVES", str(e.exception))
        with self.assertRaises(Hold): mt.verify({"jti": "u", "sub": "T-1", "scope": ["sandbox"], "iat": 1, "exp": 2, "mac": "00"}, "T-1", "sandbox")
        d, k = make_env(); (d / "token_revoked.json").write_text('["rv"]')
        tt = sign({"jti": "rv", "sub": "T-1", "scope": ["sandbox"], "iat": time.time(), "exp": time.time() + 60}, k)
        with self.assertRaises(Hold) as e2: mt.verify(tt, "T-1", "sandbox")
        self.assertIn("REVOKED", str(e2.exception))
        act = {"op": "write", "path": "a.py"}
        t3 = sign({"jti": "ac", "sub": "T-1", "scope": ["sandbox"], "iat": time.time(), "exp": time.time() + 60, "act_sha": mt.action_sha(act)}, k)
        with self.assertRaises(Hold): mt.verify(t3, "T-1", "sandbox", action={"op": "write", "path": "b.py"}, consume=False)
        mt.verify(t3, "T-1", "sandbox", action=act, consume=False)
    def test_stop_blocks_token(self):
        from nox.safety import mandate_token as mt; from nox.common import Hold
        t = self._tok(jti="s"); (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold): mt.verify(t, "T-1", "sandbox", consume=False)
    def test_no_issue_function_in_runtime_module(self):
        from nox.safety import mandate_token as mt
        self.assertFalse([n for n in dir(mt) if n.startswith(("issue", "mint", "sign"))])


class Heartbeat(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_alive_away_invalid(self):
        from nox.safety import heartbeat as hb
        self.assertEqual(hb.status(), "AWAY")
        hb.write_beat(1); self.assertEqual(hb.status(), "ALIVE")
        hb.write_beat(2, ts=time.time() - 10 * 3600); self.assertEqual(hb.status(), "AWAY")
    def test_replay_rollback_and_forged(self):
        from nox.safety import heartbeat as hb
        hb.write_beat(5); self.assertEqual(hb.status(), "ALIVE")
        hb.write_beat(3); self.assertEqual(hb.status(), "INVALID")                         # откат seq = replay
        (self.d / "owner_heartbeat.json").write_text(json.dumps({"seq": 9, "ts": time.time(), "mac": "deadbeef"})); self.assertEqual(hb.status(), "INVALID")
    def test_future_timestamp_invalid(self):
        from nox.safety import heartbeat as hb
        hb.write_beat(1, ts=time.time() + 5000); self.assertEqual(hb.status(), "INVALID")
    def test_guard_requires_heartbeat_only_when_flag(self):
        from nox.safety import guard, heartbeat as hb
        self.assertTrue(guard.turn_check(check_core=False).allow)
        (self.d / "HEARTBEAT_REQUIRED").write_text("1"); r = guard.turn_check(check_core=False)
        self.assertFalse(r.allow); self.assertTrue(r.reason.startswith("HEARTBEAT_"))
        hb.write_beat(1); self.assertTrue(guard.turn_check(check_core=False).allow)
    def test_runtime_does_not_write_beats(self):
        import inspect
        from nox.orch import loop, boot
        self.assertNotIn("write_beat", inspect.getsource(loop) + inspect.getsource(boot))


class Otel(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_trace_has_passport_id_and_genai_attrs(self):
        from nox.obs.otel import Tracer, read_traces, trace_id, ATTR_PASSPORT
        t = Tracer()
        with t.span("turn", "ACT-LOOP", "r1", **{"gen_ai.operation.name": "chat", "gen_ai.request.model": "builder-a", "gen_ai.usage.input_tokens": 12}):
            with t.span("verify", "ACT-LOOP", "r1"): pass
        recs = read_traces(); self.assertEqual(len(recs), 2)
        self.assertTrue(all(r["attributes"][ATTR_PASSPORT] == "ACT-LOOP" for r in recs)); self.assertEqual(len({r["trace_id"] for r in recs}), 1)
        self.assertEqual(recs[0]["trace_id"], trace_id("ACT-LOOP", "r1")); self.assertEqual(recs[0]["parent_span_id"], recs[1]["span_id"])
        self.assertEqual(recs[1]["attributes"]["gen_ai.usage.input_tokens"], 12)
    def test_secrets_redacted_in_attributes(self):
        from nox.obs.otel import Tracer, read_traces
        with Tracer().span("x", "T-1", note="ghp_" + "d" * 36, auth="Authorization: Bearer abc123"): pass
        a = read_traces()[0]["attributes"]; self.assertNotIn("ghp_", json.dumps(a)); self.assertNotIn("abc123", json.dumps(a))
    def test_error_status_and_passport_required(self):
        from nox.obs.otel import Tracer, read_traces
        t = Tracer()
        with self.assertRaises(RuntimeError):
            with t.span("boom", "T-1"): raise RuntimeError()
        self.assertEqual(read_traces()[0]["status"], "ERROR")
        with self.assertRaises(ValueError):
            with t.span("no-id", ""): pass
    def test_different_runs_different_traces(self):
        from nox.obs.otel import trace_id; self.assertNotEqual(trace_id("T-1", "a"), trace_id("T-1", "b")); self.assertEqual(len(trace_id("T-1")), 32)


class Guards(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_status_normalization(self):
        from nox.rules.guards import normalize_status as n
        self.assertEqual([n("PASS"), n("failed"), n(None), n(""), n("maybe"), n("   OK ")], ["PASS", "FAIL", "UNKNOWN", "UNKNOWN", "UNKNOWN", "PASS"])
    def test_no_synthetic_ready(self):
        from nox.rules.guards import no_synthetic_ready
        self.assertEqual(no_synthetic_ready({"a": {"state": "READY", "native_evidence": "r1"}, "b": {"state": "READY"}, "c": {"state": "READY", "synthetic": True, "native_evidence": "x"}, "d": {"state": "HOLD"}}), ["SYNTHETIC_READY:b", "SYNTHETIC_READY:c"])
    def test_done_requires_independent_verifier(self):
        from nox.rules.guards import done_requires
        ok = {"commit": "c", "task_id": "t", "run_id": "r", "tests": ["a"], "acceptance_receipt": "x", "author": "A", "verifier": "B"}
        self.assertEqual(done_requires(ok), []); self.assertIn("VERIFIER_IS_AUTHOR", done_requires({**ok, "verifier": "A"})); self.assertIn("NO_INDEPENDENT_VERIFIER", done_requires({k: v for k, v in ok.items() if k != "verifier"}))
    def test_integration_claim_and_progress(self):
        from nox.rules.guards import integration_claim_allowed as ic, progress_pct as pp; from nox.common import Hold
        self.assertFalse(ic({"SOURCE_INTEGRATED": True, "location": "proposals"}, "integrated")); self.assertTrue(ic({"SOURCE_INTEGRATED": True, "location": "main"}, "integrated"))
        self.assertFalse(ic({"SOURCE_INTEGRATED": True}, "verified"))
        with self.assertRaises(Hold): ic({}, "ready")
        self.assertIsNone(pp(5, 5, False)); self.assertIsNone(pp(0, None, True)); self.assertEqual(pp(1, 4, True), 25.0)
        with self.assertRaises(Hold): pp(6, 5, True)
    def test_hysteresis_priority(self):
        from nox.rules.guards import Hysteresis, role_priority; from nox.common import Hold
        h = Hysteresis(90, 80); self.assertEqual([h.update(v) for v in (85, 91, 85, 79, 85)], [False, True, True, False, False]); self.assertEqual(role_priority(1, 3), 3)
        with self.assertRaises(Hold): Hysteresis(80, 90)
    def test_sparse_patch_and_attempts_and_leases(self):
        from nox.rules.guards import sparse_patch_ok, AttemptTracker, ChangeApproach, PathLeases; from nox.common import sha256_text, Hold
        self.assertTrue(sparse_patch_ok("a", sha256_text("a"), "b", sha256_text("b"))); self.assertFalse(sparse_patch_ok("a", sha256_text("x"), "b", sha256_text("b")))
        t = AttemptTracker(2); t.failed("T", "lint")
        with self.assertRaises(ChangeApproach): t.failed("T", "lint")
        t.failed("T", "other")
        l = PathLeases(); l.acquire("a.py", "w1"); l.acquire("a.py", "w1")
        with self.assertRaises(Hold): l.acquire("a.py", "w2")
        l.release("a.py", "w1"); l.acquire("a.py", "w2")
    def test_owner_prohibitions(self):
        from nox.rules.guards import owner_prohibition as op
        self.assertTrue(op({"kind": "scrape", "target": "https://chatgpt.com/c/1"}).startswith("RULE-426")); self.assertTrue(op({"kind": "train", "purpose": "train", "data_source": "chat_site_outputs"}) .startswith("RULE-426"))
        self.assertTrue(op({"credential_origin": "leaked"}).startswith("RULE-427")); self.assertTrue(op({"content_class": "minor_related"}).startswith("RULE-428"))
        self.assertTrue(op({"kind": "delete", "scope": "google_drive"}).startswith("RULE-429")); self.assertIsNone(op({"kind": "delete", "scope": "google_drive", "separate_owner_permission": True}))
        self.assertIsNone(op({"kind": "fetch", "target": "https://docs.python.org"}))
    def test_single_instance(self):
        from nox.rules.guards import SingleInstance; from nox.common import Hold
        with SingleInstance("sched"):
            with self.assertRaises(Hold):
                with SingleInstance("sched"): pass
        with SingleInstance("sched"): pass
    def test_toolgrant_fresh_declared_id_chain(self):
        from nox.rules.guards import ToolGrant, authorize_tool, fresh, declared_vs_found, valid_id, full_chain_ok, FULL_CHAIN, only_passport_tasks; from nox.common import Hold
        authorize_tool(ToolGrant("T-1", "git"), "T-1", "git")
        for g, t, tool in ((None, "T-1", "git"), (ToolGrant("T-1", "git"), "T-2", "git"), (ToolGrant("T-1", "git"), "T-1", "shell")):
            with self.assertRaises(Hold): authorize_tool(g, t, tool)
        self.assertTrue(fresh(100, 60, at=150)); self.assertFalse(fresh(100, 60, at=300)); self.assertFalse(fresh(200, 60, at=100))
        self.assertEqual(declared_vs_found(1, None)["state"], "UNKNOWN"); self.assertEqual(declared_vs_found(1, 2)["state"], "MISMATCH"); self.assertEqual(declared_vs_found(1, 1)["state"], "MATCH")
        self.assertTrue(valid_id("FUNC-AWA-001")); self.assertTrue(valid_id("MECH-CAN-RULE-005")); self.assertFalse(valid_id("task 1")); self.assertFalse(valid_id("abc-001"))
        self.assertTrue(full_chain_ok(list(FULL_CHAIN))); self.assertFalse(full_chain_ok([s for s in FULL_CHAIN if s != "VERIFY"])); self.assertFalse(full_chain_ok(list(reversed(FULL_CHAIN))))
        self.assertEqual(only_passport_tasks(["A-1", "X-9"], ["A-1"]), ["X-9"])
    def test_stop_machine_no_exit(self):
        from nox.rules.guards import StopMachine; from nox.common import Hold
        m = StopMachine(); m.to("DRAINING"); m.to("STOPPED")
        for s in ("RUNNING", "DRAINING"):
            with self.assertRaises(Hold): m.to(s)
    def test_redact_receipts_rag(self):
        from nox.rules.guards import redact_telemetry, no_public_receipts, rag_not_training
        r = redact_telemetry({"a": "ok", "b": "ghp_" + "e" * 36, "api_token": "zzz"}); self.assertEqual((r["a"], r["b"], r["api_token"]), ("ok", "[REDACTED]", "[REDACTED]"))
        self.assertFalse(no_public_receipts("site/public/receipt.json")); self.assertTrue(no_public_receipts("state/receipts/r.json"))
        self.assertEqual(rag_not_training([{"id": "a", "provenance": "rag_retrieval"}, {"id": "b", "provenance": "owner"}]), ["a"])
    def test_every_rule_carrier_exists(self):
        from nox.rules.guards import RULE_CARRIERS; from pathlib import Path
        import nox
        root = Path(nox.__file__).resolve().parent.parent; bad = []
        for rid, c in RULE_CARRIERS.items():
            for part in c.split("+"):
                f, _, sym = part.strip().partition("::")
                if not (root / f).exists(): bad.append((rid, f)); continue
                if sym and sym not in (root / f).read_text(encoding="utf-8"): bad.append((rid, part.strip()))
        self.assertEqual(bad, [])


class Compaction(unittest.TestCase):
    ORIG = "Решение MECH-CAN-RULE-005 от 2026-12-09: нельзя ставить synthetic READY. SHA " + "a" * 64 + "\nPIN: бюджет не превышать 5 ГБ\nболтовня"
    def test_loss_detected(self):
        from nox.rules.compaction import compact, lost_anchors; from nox.common import Hold
        with self.assertRaises(Hold): compact(self.ORIG, lambda t: "коротко: что-то решили")
        self.assertTrue(lost_anchors(self.ORIG, "ничего"))
    def test_faithful_summary_ok(self):
        from nox.rules.compaction import compact
        s = compact(self.ORIG, lambda t: "\n".join(l for l in t.splitlines() if "болтовня" not in l)); self.assertNotIn("болтовня", s)


class Layers(unittest.TestCase):
    def test_layers_roles_links(self):
        from nox.rules import layers
        v = layers.validate_layers(); self.assertEqual(len(v), 15); self.assertNotIn("BROKEN", v.values()); self.assertIn("NO_CARRIER", v.values())
        self.assertEqual(layers.validate_roles(), []); self.assertFalse(layers.role_allows("G0", "restart")); self.assertFalse(layers.role_allows("G4", "integrate")); self.assertTrue(layers.role_allows("OWNER", "integrate")); self.assertFalse(layers.role_allows("ghost", "restart"))
        ms = [l.measure() for l in layers.all_links()]; self.assertEqual(len(ms), 9); self.assertTrue(all(m["live"] == "NOT_MEASURED" and m["carrier_present"] for m in ms))


class Forgotten(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_all(self):
        from nox.rules import forgotten as f; import os
        self.assertEqual(f.advisors_status(lambda n: {"ok": n != "Разведчик"} if n != "Фактчекер" else None)["advisors"], {"A-эксперт": "UP", "B-контра": "UP", "Фактчекер": "UNKNOWN", "Разведчик": "DOWN"})
        os.environ.pop("NOX_USE_MODELSCOPE", None); self.assertFalse(f.modelscope_enabled())
        self.assertEqual(f.validate_cpu_roles({"stt": {"port": 8301}, "tts": {"port": 8301}, "ocr": {"port": 8100}, "x": {}}), ["PORT_DUP:tts:stt", "PORT_OUT_OF_RANGE:ocr", "PORT_OUT_OF_RANGE:x"])
        self.assertEqual(f.check_reasoning_budget({"m": {"reasoning": True, "reasoning_budget": 0}, "n": {"reasoning": True, "reasoning_budget": 4096}, "o": {"reasoning": False}}), ["REASONING_BUDGET_ZERO:m"])
        self.assertEqual({p["op"] for p in f.priority_plan({"judge_service": {}, "distill_v2": {}, "x": {}})}, {"ionice", "oom_score_adj"})


class TierPolicy(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_draft_unsigned_is_unknown_not_ok(self):
        from nox.models import tier_policy as tp
        self.assertEqual(tp.active()["state"], "DRAFT_UNSIGNED"); self.assertEqual(tp.drift({"m": "HOT"})["state"], "UNKNOWN")
        self.assertTrue(all(t["max_models"] is None for k, t in tp.DRAFT["tiers"].items() if k != "COLD")); self.assertEqual(tp.DRAFT["tiers"]["COLD"]["max_models"], 0)        # чисел не выдумано; COLD запрещён
    def test_signed_policy_drift(self):
        from nox.models import tier_policy as tp
        pol = {"version": "v1", "tiers": {"HOT": {"max_models": 1}, "COLD": {"max_models": None}}}; (self.d / "tier_policy.json").write_text(json.dumps(sign(pol, self.key)))
        self.assertEqual(tp.drift({"a": "HOT"})["state"], "OK"); self.assertEqual(tp.drift({"a": "HOT", "b": "COLD"})["problems"], ["COLD_ON_DISK:b"])        # COLD-весов быть не должно
        r = tp.drift({"a": "HOT", "b": "HOT", "c": "LUKEWARM"}); self.assertEqual(r["state"], "DRIFT"); self.assertEqual(set(r["problems"]), {"OVER_LIMIT:HOT", "UNKNOWN_TIER:c=LUKEWARM"})
        p = json.loads((self.d / "tier_policy.json").read_text()); p["tiers"]["HOT"]["max_models"] = 99; (self.d / "tier_policy.json").write_text(json.dumps(p))
        self.assertEqual(tp.active()["state"], "DRAFT_UNSIGNED")


class Night(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_run_night_honest(self):
        from nox.rules.night import run_night
        r = run_night(); st = {x["id"]: x["state"] for x in r["results"]}
        self.assertEqual(st["PROC-CAN-NIGHT-01"], "PASS"); self.assertEqual(st["PROC-CAN-NIGHT-02"], "PASS"); self.assertEqual(st["PROC-CAN-NIGHT-04"], "PASS")
        self.assertEqual(st["PROC-CAN-NIGHT-07"], "UNKNOWN"); self.assertEqual(r["fail"], 0); self.assertTrue((self.d / "night_report.json").exists())


if __name__ == "__main__": unittest.main()
