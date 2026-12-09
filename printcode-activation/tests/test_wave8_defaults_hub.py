"""WAVE-8c: дефолты координатора в конфиге (PIN_ON_DEPLOY, порты, 60/30/best_of 3), план HOT/WARM, хаб-шина роя AUTO, явный evaluator-optimizer."""
import json, os, threading, time, unittest
from pathlib import Path
from _env import make_env
from nox.common import Hold
from nox.orch import wiring, hub as HUB, answer_cascade as AC, complexity as CX, step0cascade as S0
from nox.orch.resource_gate import Metrics, GIB
from nox.models import residency as RS, tier_policy, absorb
from nox.models.absorb import ModelSpec
from test_wave6_mind import mk_reg

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/nox_config.example.json").read_text())


class Defaults(unittest.TestCase):
    def test_model_map_heterogeneity_and_roles(self):
        mm = CFG["backend"]["model_map"]; self.assertEqual((mm["body"], mm["r1"], mm["r2"], mm["critic"], mm["fast"], mm["context"], mm["r4"]), ("Qwen3.6-35B-A3B", "QwQ-32B", "Qwen3-32B", "GLM-4.7", "Qwen3.5-9B", "Qwen2.5-14B-1M", "Coder-30B"))
        self.assertEqual(len({mm["r1"], mm["r2"], mm["critic"]}), 3)                                            # CONS-02
        c2 = json.loads(json.dumps(CFG)); c2["backend"]["model_map"]["r2"] = c2["backend"]["model_map"]["r1"]; self.assertIn("r1~r2", wiring.independence_gaps(c2))
        c2 = json.loads(json.dumps(CFG)); c2["backend"]["model_map"]["critic"] = c2["backend"]["model_map"]["r2"]; self.assertIn("r2~critic", wiring.independence_gaps(c2))
    def test_pins_never_invented(self):
        new = [m for m in CFG["models"] if m["name"] in ("body", "fast", "context", "r1", "r2", "srch", "r4", "critic", "assembler")]; self.assertEqual(len(new), 9)
        self.assertTrue(all(m["revision"] == "PIN_ON_DEPLOY" and m["repo"] == "PIN_ON_DEPLOY" and m["license"] == "PIN_ON_DEPLOY" for m in new))
        from nox.models import retention; reg = wiring.build_registry(CFG); self.assertFalse(any(retention.source_verified(reg.get(m["name"])) for m in new))         # без пина retention ничего не удаляет
        self.assertEqual({m["name"]: m["tier"] for m in new}, {"body": "HOT", "fast": "HOT", "context": "HOT", "r1": "HOT", "r2": "HOT", "srch": "WARM", "r4": "WARM", "critic": "WARM", "assembler": "WARM"}); self.assertNotIn("COLD", {m["tier"] for m in new})
    def test_ports_and_numbers(self):
        p = CFG["ports"]; self.assertEqual((p["council_live_api"], p["body_serve"], p["advisor_serve"], p["context"], p["svod_service"], p["comfyui"], p["owner_port_health"]), (8792, 8080, 8081, 8082, 8083, 8500, 8790))
        d = CFG["defaults"]; self.assertEqual((d["idle_timeout_s"], d["hysteresis_s"], d["best_of"], d["return_target_s"], d["step_cap_start"], d["context_window_tokens"]), (60, 30, 3, 1.0, 1, 131072))
        self.assertEqual(CFG["layers"]["body"]["health"], "http://127.0.0.1:8080/health"); self.assertEqual(CFG["council"]["port"], 8792)
    def test_gates_untouched_and_honest_hold_until_pinned(self):
        make_env(); r = wiring.build_live_chat(CFG); self.assertIsNone(r["chat"]); self.assertTrue(r["why"].startswith("HOLD_CONSILIUM:ADVISOR_SOURCE_UNVERIFIED")); self.assertIsNotNone(r["live"])
        self.assertFalse(any(k in json.dumps(CFG) for k in ("EXEC_ENABLED_BY_OWNER=1", "STEP_CAP=15")))
    def test_residency_params_resident_and_wave_roles(self):
        reg = mk_reg()
        for n in ("critic", "asm", "fast", "body", "ctx"): reg.add(ModelSpec(n, f"org/{n}", "d" * 40, "mit", 2.0, "HOT", local_dir=n))
        t = [1000.0]; r = RS.Residency(reg, ("adv1", "adv2", "adv3"), lambda n: True, clock=lambda: t[0], idle_s=20, dwell_s=5, level="medium", wave_roles_warm=True); r.designate_roles("critic", "asm"); r.designate_resident("body", "ctx"); r.designate_fast("fast")
        self.assertEqual(r.target_hot("medium"), ("adv1", "adv2", "adv3", "body", "ctx")); self.assertTrue(all(reg.get(n).pinned for n in ("body", "ctx")))
        make_env(); m = lambda idle: Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, idle, False, True); t[0] += 10; p = r.plan_step(m(30)); self.assertEqual(p.mode, "SWARM")      # idle 20 с и dwell 5 с из конфига, не 60/30
        self.assertNotIn("body", [o["model"] for o in p.ops if o["op"] == "demote"]); self.assertNotIn("ctx", [o["model"] for o in p.ops]); self.assertNotIn("fast", [o["model"] for o in p.ops])      # body/context/fast остаются горячими
    def test_tier_policy_default_plan(self):
        d = tier_policy.default_plan(); self.assertEqual(d["proposed_by"], "coordinator"); self.assertEqual(d["state"], "DEFAULT_SET_AWAITING_OWNER_CONFIRMATION"); self.assertEqual(d["HOT"]["roles"], ["body", "fast", "context"]); self.assertIn("critic", d["WARM"]["roles"]); self.assertTrue(d["COLD"].startswith("нет"))
        make_env(); self.assertEqual(tier_policy.active()["state"], "DRAFT_UNSIGNED")


def _owner(d): (d / "EXEC_ENABLED_BY_OWNER").write_text("1")


class Hubs(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env(); self.cap = [3]; self.h = HUB.Hub(step_cap_fn=lambda: self.cap[0])
    def test_reference_only_blocks_everything(self):
        with self.assertRaises(Hold): self.h.register("lead")
        with self.assertRaises(Hold): self.h.spawn("a", lambda h, c: None)
    def test_publish_subscribe_replay_priority_and_limits(self):
        _owner(self.d); h = self.h; h.register("lead"); h.register("w01"); q = h.subscribe("w01", ["swarm"]); m1 = h.publish("swarm", "lead", "task", "T1"); h.publish("other", "lead", "note", "x")
        self.assertEqual(q.get_nowait()["seq"], m1["seq"]); self.assertTrue(q.empty())
        h.yield_all(); y = q.get_nowait(); self.assertEqual((y["kind"], y["topic"]), ("yield", "owner"))                                  # возврат владельца доходит всем
        late = h.subscribe("w02", ["swarm"], since_seq=0); got = [late.get_nowait()["seq"] for _ in range(late.qsize())]; self.assertEqual(got, sorted(got)); self.assertIn(m1["seq"], got)    # реплей
        for bad in (("swarm", "ghost", "task", "x"), ("swarm", "lead", "weird", "x"), ("swarm", "lead", "note", "x" * 5000), ("swarm", "lead", "note", "ghp_" + "a" * 36)):
            with self.assertRaises(Hold): h.publish(*bad)
        self.assertTrue(any(json.loads(l)["kind"] == "HUB" for l in (self.d / "journal.jsonl").read_text().splitlines()))
    def test_spawn_under_step_cap_and_results(self):
        _owner(self.d); h = self.h; h.register("lead"); q = h.subscribe("lead", ["results"]); ev = threading.Event()
        def slow(hub, ctx): ev.wait(5); return "done:" + ctx["name"]
        h.spawn("a1", slow); h.spawn("a2", slow); h.spawn("a3", slow)
        with self.assertRaisesRegex(Hold, "OVER_STEP_CAP"): h.spawn("a4", slow)                                                       # потолок владельца
        with self.assertRaisesRegex(Hold, "AGENT_EXISTS"): h.spawn("a1", slow)
        ev.set(); h.join(5); r = sorted(q.get(timeout=2)["body"] for _ in range(3)); self.assertEqual(r, ["done:a1", "done:a2", "done:a3"]); self.cap[0] = 0
        with self.assertRaises(Hold): h.spawn("a5", slow)
    def test_stop_closes_hub_fail_closed(self):
        _owner(self.d); h = self.h; h.register("lead"); q = h.subscribe("lead", ["x"]); (self.d / "STOP").write_text("x")
        with self.assertRaisesRegex(Hold, "HUB_STOPPED"): h.publish("x", "lead", "note", "n")
        self.assertTrue(h.closed); self.assertEqual(q.get_nowait()["kind"], "stop")
    def test_queue_overflow_drops_oldest(self):
        _owner(self.d); h = self.h; h.register("lead"); q = h.subscribe("s", ["t"])
        for i in range(HUB.QUEUE + 5): h.publish("t", "lead", "note", str(i))
        self.assertEqual(h.dropped, 5); self.assertEqual(q.qsize(), HUB.QUEUE)
    def test_pool_publishes_to_hub(self):
        from nox.orch.pool_loop import PoolLoop
        _owner(self.d); p = PoolLoop(lambda i: None, lambda: None, hub=self.h); self.h.register("w01"); q = self.h.subscribe("lead", ["swarm"]); p._record(0, "DONE"); self.assertEqual(q.get_nowait()["body"], "DONE")


class EvalOpt(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); _owner(self.d); self.reg = mk_reg()
        for n in ("critic", "asm"): self.reg.add(ModelSpec(n, f"org/{n}", "d" * 40, "mit", 2.0, "HOT", local_dir=n))
        self.res = RS.Residency(self.reg, ("adv1", "adv2"), lambda n: True); self.res.mark_observed(["adv1", "adv2"]); self.res.designate_roles("critic", "asm"); self.res.mark_observed(["adv1", "adv2", "critic", "asm"]); self.calls = []
        from nox.memory.working import WorkingMemory; w = WorkingMemory(); w.put("паспорт-задача", "факт"); self.src = S0.Sources(working=w)
    GOOD = "Ответ: итог [S1]. Что ещё стоит запросить: данные. Следующий шаг: проверка."
    def run_(self, critic, asm, **kw):
        def call(m, p):
            self.calls.append(m); return critic(p) if m == "critic" else asm(p) if m == "asm" else "- нап\nтекст [S1]"
        return AC.respond("что в паспорт-задача?", self.res.adv, self.res, call, self.src, roles=AC.Roles("critic", "asm"), complexity_info=CX.classify("q", None, 2, "simple"), best_of=1, **kw)
    def test_converges_after_one_optimization(self):
        n = {"c": 0}
        def critic(p):
            if "ПРОВЕРЬ итог" in p: n["c"] += 1; return "REMARK: добавь" if n["c"] == 1 else "OK"
            return "OK"
        r = self.run_(critic, lambda p: self.GOOD)
        eo = r["assemble"]["eval_opt"]; self.assertEqual([e["remarks"] for e in eo], [1, 0]); self.assertTrue(r["assemble"]["converged"]); self.assertEqual(r["assemble"]["gate"], "REPAIRED"); self.assertEqual(r["public"]["evaluator_optimizer"]["converged"], True)
    def test_clean_first_round_no_optimization(self):
        r = self.run_(lambda p: "OK", lambda p: self.GOOD); self.assertEqual(len(r["assemble"]["eval_opt"]), 1); self.assertEqual(r["assemble"]["gate"], "OK"); self.assertEqual(self.calls.count("asm"), 1)
    def test_unresolved_is_visible_not_hidden(self):
        r = self.run_(lambda p: "REMARK: всегда" if "ПРОВЕРЬ итог" in p else "OK", lambda p: self.GOOD); self.assertFalse(r["assemble"]["converged"]); self.assertEqual(len(r["assemble"]["eval_opt"]), 2)
        r = self.run_(lambda p: "REMARK: всегда" if "ПРОВЕРЬ итог" in p else "OK", lambda p: self.GOOD, eo_rounds=3); self.assertEqual(len(r["assemble"]["eval_opt"]), 3)
    def test_quality_gate_drives_optimize(self):
        outs = iter(["Ответ: коротко [S1]", self.GOOD, self.GOOD]); r = self.run_(lambda p: "OK", lambda p: next(outs)); self.assertTrue(r["assemble"]["converged"]); self.assertTrue(r["assemble"]["quality_repaired"])
if __name__ == "__main__": unittest.main()
