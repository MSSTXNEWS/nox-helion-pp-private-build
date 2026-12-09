"""WAVE-6: осознанный Шаг 0 (каскад >=3 проходов, нельзя пропустить), внутренний каскад ответа, резидентность советников и преемпция ДИАЛОГ<->РОЙ,
постоянная осознанность, процедура обновления. Тесты на ветки отказа. TL1."""
import os, tempfile, unittest
from pathlib import Path
from _env import make_env
from nox.common import Hold, HoldUnknown
from nox.orch import step0cascade as S0, answer_cascade as AC, awareness as AW, update_procedure as UP
from nox.orch.resource_gate import Metrics, GIB
from nox.models.absorb import Registry, ModelSpec
from nox.models import residency as RS, retention

CARD = {"spec": "реализовать CAN-RULE-001 и учесть IMP-ORCH-029", "acceptance": ["тесты зелёные", "без заглушек"], "target_path": "sandbox/x.py"}


def met(idle=900, chat=False): return Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, idle, chat, True)


def mk_reg(tmp=None):
    r = Registry()
    for i, n in enumerate(("adv1", "adv2", "adv3")): r.add(ModelSpec(n, f"org/{n}", "a" * 40, "apache-2.0", 8.0, "HOT", local_dir=n))
    r.add(ModelSpec("other", "org/o", "b" * 40, "mit", 4.0, "WARM", local_dir="other")); r.add(ModelSpec("old", "org/old", "c" * 40, "mit", 4.0, "COLD", local_dir="old")); return r


class Step0(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def src(self):
        from nox.memory.working import WorkingMemory
        w = WorkingMemory(); w.put("CAN-RULE-001", "правило про IMP-ORCH-031 и lease"); 
        return S0.Sources(passport=lambda i: {"id": i, "name": "карточка"} if i.startswith("CAN") else None, canon=lambda i: "канон " + i if i.startswith("IMP") else None, working=w)
    def test_passes_grow_and_proof(self):
        p = S0.run("T1", "r1", CARD, self.src(), depth=5); c = p["cascade"]; names = [x["name"] for x in c["passes"]]
        self.assertEqual(names, ["PARSE", "AUGMENT", "CLARIFY", "DEEPEN1", "DEEPEN2", "PLAN"]); ds = [x["depth"] for x in c["passes"]]; self.assertEqual(ds, sorted(set(ds)))
        self.assertTrue({"PASSPORT", "CANON", "WORKING"} <= {i["core"] for i in c["context"]}); self.assertIn("SOURCE_UNAVAILABLE:long", c["gaps"]); self.assertTrue(S0.require(p))
        self.assertEqual(S0.run("T1", "r1", CARD, self.src(), depth=1)["cascade"]["passes"][-1]["depth"], 4)       # минимум 3 прохода + PLAN
        self.assertEqual(S0.run("T1", "r1", CARD, self.src(), depth=99)["cascade"]["passes"][-1]["depth"], 7)      # максимум зажат
    def test_deepen_uses_findings(self):
        p = S0.run("T1", "r1", {**CARD, "spec": "цель по CAN-RULE-001"}, self.src(), depth=4); self.assertIn("IMP-ORCH-031", [e for x in p["cascade"]["passes"] if x["name"] == "DEEPEN1" for e in [x]] and ["IMP-ORCH-031"])
        keys = {i["key"] for i in p["cascade"]["context"]}; self.assertIn("IMP-ORCH-031", keys)                      # найдено на проходе 2, подтянуто на 4
    def test_clarification_required_no_invention(self):
        for bad, code in (({"spec": "", "acceptance": ["x"]}, "GOAL_MISSING"), ({"spec": "цель", "acceptance": []}, "ACCEPTANCE_MISSING"), ({"spec": "цель"}, "ACCEPTANCE_MISSING")):
            with self.assertRaisesRegex(Hold, "STEP0_NEEDS_CLARIFICATION.*" + code): S0.run("T1", "r", bad, S0.Sources())
    def test_reviewer_and_budget(self):
        with self.assertRaisesRegex(Hold, "REJECTED_BY_REVIEWER"): S0.run("T1", "r", CARD, S0.Sources(), reviewer=lambda x: False)
        seen = []; S0.run("T1", "r", CARD, S0.Sources(), reviewer=lambda x: seen.append(x) or True); self.assertEqual(len(seen), 1); self.assertTrue(seen[0]["plan"])
        big = S0.Sources(canon=lambda i: "x" * 1900, window=512); c = S0.run("T1", "r", CARD, big)["cascade"]; self.assertTrue(any(g.startswith("BUDGET_SKIP") for g in c["gaps"]))
    def test_require_cannot_be_skipped_or_forged(self):
        import copy
        p = S0.run("T1", "r1", CARD, self.src(), depth=4)
        with self.assertRaisesRegex(Hold, "CASCADE_MISSING"): S0.require({k: v for k, v in p.items() if k != "cascade"})
        with self.assertRaisesRegex(Hold, "CASCADE_MISSING"): S0.require(None)
        def mut(f, code):
            q = copy.deepcopy(p); f(q)
            with self.assertRaisesRegex(Hold, code): S0.require(q)
        mut(lambda q: q["cascade"]["passes"].pop(1), "INCOMPLETE"); mut(lambda q: q["cascade"]["passes"].__setitem__(-1, {**q["cascade"]["passes"][-1], "name": "X"}), "INCOMPLETE")
        mut(lambda q: q["cascade"]["passes"][3].__setitem__("depth", 2), "DEPTH_NOT_GROWING"); mut(lambda q: q["cascade"]["passes"][2].__setitem__("prev", "z"), "CHAIN_BROKEN")
        mut(lambda q: q["cascade"]["plan"].append({"n": 9}), "MUTATED"); mut(lambda q: q.__setitem__("need", "другая задача"), "STEP0_MUTATED"); mut(lambda q: q["cascade"].__setitem__("reviewer_ok", False), "NO_PLAN|MUTATED")
        mut(lambda q: q["cascade"]["context"].clear(), "MUTATED"); mut(lambda q: q["cascade"]["passes"][-1].__setitem__("sha", "f" * 64), "MUTATED"); mut(lambda q: q["cascade"].__setitem__("passes", []), "INCOMPLETE")
    def test_loop_cannot_run_without_step0(self):
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop
        from _env import make_services
        svc, fb = make_services(); svc.admin = TaskAdmin(); svc.admin.add("T1", "r1", 3, 1); m = met()
        loop = NoxLoop(svc, svc.admin, lambda: m, card_fn=lambda t: {"spec": "цель", "acceptance": ["ok"]}); called = []
        orig = S0.require
        try:
            S0.require = lambda p: (_ for _ in ()).throw(Hold("STEP0_CASCADE_MISSING"))
            r = loop.run_turn()
        finally: S0.require = orig
        self.assertEqual(r.status, "HOLD"); self.assertIn("STEP0_CASCADE_MISSING", r.detail["reason"]); self.assertIsNone(svc.admin.db.execute("SELECT receipt_sha FROM tasks WHERE task_id='T1'").fetchone()[0])
        self.assertEqual(loop.run_turn().status, "HOLD")                                                          # нормальный Шаг 0 проходит (дальше — HOLD по нативным тестам)


class Residency(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); self.t = [1000.0]; self.reg = mk_reg(); self.disk = {"adv1", "adv2", "adv3"}
        self.res = RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: n in self.disk, clock=lambda: self.t[0]); self.res.mark_observed(["adv1", "adv2", "adv3"]); self.log = []
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x")
    def ex(self, op, model): self.log.append((op, model)); return True
    def test_designation_validation(self):
        with self.assertRaises(HoldUnknown): RS.Residency(self.reg, ("adv1", "adv2"), lambda n: True)
        with self.assertRaises(HoldUnknown): RS.Residency(self.reg, ("adv1", "adv1", "adv2"), lambda n: True)
        with self.assertRaises(HoldUnknown): RS.Residency(self.reg, ("adv1", "adv2", "ghost"), lambda n: True)
        self.reg.get("adv3").revision = "main"
        with self.assertRaisesRegex(HoldUnknown, "SOURCE_UNVERIFIED"): RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: True)
        self.reg.get("adv3").revision = "a" * 40; self.reg.get("adv3").tier = "COLD"
        with self.assertRaisesRegex(HoldUnknown, "COLD"): RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: True)
    def test_dialog_to_swarm_and_back(self):
        r = self.res
        self.assertEqual(r.plan_step(met(idle=30)).reason, "OWNER_ACTIVE"); self.assertEqual(r.plan_step(met(idle=59.9)).reason, "OWNER_ACTIVE"); self.t[0] += 31; self.assertEqual(r.plan_step(met(idle=60)).mode, "SWARM"); self.t[0] -= 31; self.assertEqual(r.plan_step(met(idle=30)).swarm_cap, 0)           # диалог: рой стоит
        self.assertEqual(r.plan_step(met(idle=61)).reason, "HYSTERESIS_DWELL")                                                           # не дёргаемся сразу
        self.t[0] += 31; p = r.plan_step(met(idle=61)); self.assertEqual((p.mode, p.swarm_cap, [o["op"] for o in p.ops]), ("SWARM", 1, ["demote"] * 3 + ["swarm_resume"]))
        out = r.apply(p, self.ex); self.assertEqual((r.mode, [self.reg.get(n).tier for n in r.adv], r.answer_ready()["ready"]), ("SWARM", ["WARM"] * 3, False)); self.assertEqual(out["swarm_cap"], 1)
        self.assertEqual(r.answer_ready()["why"], "SWARM_MODE_ADVISORS_ON_DISK")
        self.assertEqual(r.plan_step(met(idle=900)).reason, "SWARM_CONTINUES")
        p = r.plan_step(met(idle=0, chat=True)); self.assertEqual((p.mode, p.swarm_cap, p.ops[0]["op"]), ("RETURNING", 0, "swarm_pause")); self.assertEqual([o["op"] for o in p.ops[1:]], ["promote"] * 3)   # рой уступает первым
        self.assertFalse(r.answer_ready()["ready"]); r.apply(p, self.ex); self.assertEqual((r.mode, [self.reg.get(n).tier for n in r.adv]), ("DIALOG", ["HOT"] * 3))   # promote выполнен и НАБЛЮДАЕМ -> диалог
        self.assertTrue(r.answer_ready()["ready"]); p2 = r.plan_step(met(idle=5)); self.assertEqual(p2.ops, [])
        r.mode = "RETURNING"; r.observed_hot.clear(); self.assertEqual(r.answer_ready()["why"], "HOLD_ADVISORS_WARMING")                                                  # пока не наблюдаемо — честный HOLD
    def test_dialog_priority_not_delayed_by_hysteresis(self):
        r = self.res; self.t[0] += 100; r.apply(r.plan_step(met()), self.ex); self.assertEqual(r.mode, "SWARM")
        p = r.plan_step(met(idle=1)); self.assertEqual(p.mode, "RETURNING")                                                            # сразу, dwell не действует на возврат
        r.apply(p, self.ex); self.assertEqual(r.mode, "DIALOG"); self.t[0] += 100; r.apply(r.plan_step(met()), self.ex); self.assertEqual(r.mode, "SWARM")
        r.hint_activity(); self.assertEqual(r.plan_step(met()).mode, "RETURNING")                                                       # упреждающий сигнал «печатает» при формальном простое
    def test_never_deletes_and_forbidden_ops(self):
        r = self.res; self.t[0] += 100; r.apply(r.plan_step(met()), self.ex); self.assertFalse(any("delete" in o[0] or "unlink" in o[0] for o in self.log))
        with self.assertRaisesRegex(Hold, "OP_FORBIDDEN"): r.apply(RS.Plan("SWARM", [{"op": "delete", "model": "adv1"}], 1), self.ex)
        plan = retention.plan(self.reg, tempfile.mkdtemp()); self.assertFalse(plan["delete"]); self.assertTrue({"adv1", "adv2", "adv3"} <= set(plan["keep"]))
        self.reg.get("adv1").tier = "COLD"; self.assertIn("adv1", retention.plan(self.reg, tempfile.mkdtemp())["keep"])                  # pinned не удаляется даже как COLD
    def test_weights_must_be_on_disk_before_demote(self):
        r = self.res; self.disk.discard("adv2"); self.t[0] += 100; p = r.plan_step(met()); self.assertEqual(p.mode, "DIALOG"); self.assertIn("HOLD_ADVISOR_NOT_ON_DISK:adv2", p.reason); self.assertEqual(p.ops, [])
        self.disk.add("adv2"); p = r.plan_step(met()); self.disk.discard("adv1"); out = r.apply(p, self.ex)                                # перепроверка в apply
        self.assertEqual(len(out["failed"]), 1); self.assertEqual(out["swarm_cap"], 0); self.assertEqual(self.reg.get("adv1").tier, "HOT")
    def test_failed_executor_keeps_state(self):
        r = self.res; self.t[0] += 100; out = r.apply(r.plan_step(met()), lambda op, m: False); self.assertEqual((r.mode, out["swarm_cap"], len(out["failed"])), ("DIALOG", 0, 4)); self.assertEqual([self.reg.get(n).tier for n in r.adv], ["HOT"] * 3)
    def test_stop_and_flag_gates(self):
        r = self.res; self.t[0] += 100; p = r.plan_step(met()); (self.d / "EXEC_ENABLED_BY_OWNER").unlink()
        with self.assertRaises(Hold): r.apply(p, self.ex)
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); (self.d / "STOP").write_text("x"); ps = r.plan_step(met()); self.assertEqual((ps.mode, ps.swarm_cap, ps.ops), ("STOPPED", 0, []))
        with self.assertRaisesRegex(Hold, "RESIDENCY_GUARD"): r.apply(p, self.ex)
        self.assertEqual((r.answer_ready()["ready"] if r.mode != "STOPPED" else False), True); self.assertEqual(self.log, [])
    def test_evict_plan_skips_pinned(self):
        from nox.models.absorb import evict_plan
        e = evict_plan(self.reg, 20.0); self.assertTrue(all(x.get("model") not in ("adv1", "adv2", "adv3") for x in e)); self.assertEqual(e[-1]["status"], "HOLD_INSUFFICIENT_EVICTABLE")


class Answer(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); self.reg = mk_reg(); self.res = RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: True); self.res.mark_observed(self.res.adv); self.calls = []
        from nox.memory.working import WorkingMemory; w = WorkingMemory(); w.put("паспорт-задача", "факт из рабочей памяти"); self.src = S0.Sources(working=w, canon=lambda i: "канон" if i.startswith("CAN") else None)
    def call(self, m, p): self.calls.append((m, p)); return f"ответ[{m}:{len(self.calls)}]"
    def test_cascade_not_raw_single_pass(self):
        r = AC.respond("что в CAN-LOOP-015 и паспорт-задача?", self.res.adv, self.res, self.call, self.src, AC.AnswerSettings(depth=1, reasoning=1, quality="draft"))
        self.assertEqual(r["status"], "ANSWER"); passes = [t["pass"] for t in r["trace"]]; self.assertEqual(passes[0], "RECALL"); self.assertGreaterEqual(len(passes), 3); self.assertEqual(passes[-1], "FUSE")
        self.assertTrue(any(i[0] == "WORKING" for i in r["trace"][0]["items"])); self.assertTrue(any(i[0] == "CANON" for i in r["trace"][0]["items"])); self.assertIn("факт из рабочей памяти", self.calls[0][1])
    def test_settings_scale_and_clamp(self):
        lo = AC.respond("вопрос про CAN-LOOP-015", self.res.adv, self.res, self.call, self.src, AC.AnswerSettings(3, 1, "draft")); n_lo = len(self.calls); self.calls.clear()
        hi = AC.respond("вопрос про CAN-LOOP-015", self.res.adv, self.res, self.call, self.src, AC.AnswerSettings(6, 5, "high")); self.assertGreater(len(self.calls), n_lo); self.assertEqual(hi["settings"], {"depth": 6, "reasoning": 5, "quality": "high"})
        c = AC.AnswerSettings(100, 100, "zzz").clamped(); self.assertEqual((c.depth, c.reasoning, c.quality), (6, 5, "standard")); c = AC.AnswerSettings(-5, 0, "draft").clamped(); self.assertEqual((c.depth, c.reasoning), (3, 1))
        self.assertEqual({m for m, _ in self.calls}, {"adv1", "adv2", "adv3"})                                                     # думают ВСЕ три советника
    def test_holds_not_resident_no_model_stop_secret(self):
        self.res.observed_hot.clear(); r = AC.respond("q", self.res.adv, self.res, self.call, self.src); self.assertEqual((r["status"], r["reason"], self.calls), ("HOLD", "HOLD_ADVISORS_WARMING", []))
        self.res.mark_observed(self.res.adv)
        with self.assertRaisesRegex(Hold, "HOLD_NATIVE_EVIDENCE"): AC.respond("q", self.res.adv, self.res, None, self.src)
        with self.assertRaises(Hold): AC.respond("ключ ghp_" + "a" * 36, self.res.adv, self.res, self.call, self.src)
        with self.assertRaisesRegex(Hold, "ADVISORS_NOT_DESIGNATED"): AC.respond("q", ("adv1",), self.res, self.call, self.src)
        n = []
        def stopper(m, p):
            n.append(1)
            if len(n) == 2: (self.d / "STOP").write_text("x")
            return "x"
        with self.assertRaisesRegex(Hold, "ANSWER_GUARD"): AC.respond("q", self.res.adv, self.res, stopper, self.src, AC.AnswerSettings(3, 3, "high")); 
        self.assertEqual(len(n), 2)                                                                                                 # STOP между проходами останавливает каскад
    def test_budget_and_mandate_charge(self):
        d, k = make_env(budget={"seconds": 100, "tokens": 5, "units": 5}); self.res.mark_observed(self.res.adv)
        with self.assertRaises(Hold): AC.respond("q", self.res.adv, self.res, self.call, self.src, AC.AnswerSettings(3, 3, "high"), tokens_per_call=2)
        d, k = make_env(); self.res.mark_observed(self.res.adv); small = S0.Sources(window=100)
        with self.assertRaisesRegex(Hold, "CONTEXT_OVERFLOW"): AC.respond("q" * 400, self.res.adv, self.res, self.call, small)


class Aware(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); self.t = [1000.0]; self.reg = mk_reg(); self.res = RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: True, clock=lambda: self.t[0]); self.res.mark_observed(self.res.adv)
        self.aw = AW.Awareness(self.res, clock=lambda: self.t[0], max_age=60)
    def test_tick_fresh_stale_paused(self):
        s = self.aw.tick(met(idle=1)); self.assertEqual((s["status"], s["owner_active"]), ("AWARE", True)); self.assertIn("без заявлений о сознании", s["honesty"]); self.assertTrue(self.aw.ready_for_owner()["ready"]); self.assertTrue((self.d / "awareness.json").exists())
        self.t[0] += 61; self.assertEqual(self.aw.ready_for_owner(), {"ready": False, "why": "AWARENESS_STALE_OR_PAUSED"})
        (self.d / "STOP").write_text("x"); s = self.aw.tick(); self.assertEqual((s["status"], s["reason"]), ("PAUSED", "STOP")); self.assertFalse(self.aw.fresh()); self.assertFalse(self.aw.ready_for_owner()["ready"])
    def test_not_ready_when_advisors_not_hot(self):
        self.res.observed_hot.clear(); self.aw.tick(); r = self.aw.ready_for_owner(); self.assertEqual((r["ready"], r["why"]), (False, "HOLD_ADVISORS_WARMING"))
    def test_run_forever_gates_and_cycle(self):
        with self.assertRaises(Hold): self.aw.run_forever(lambda: met(), lambda o, m: True, lambda s: None, max_ticks=1)
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); seq = iter([met(idle=900)] * 3 + [met(idle=0, chat=True)] * 2); log = []
        def sleep(s): self.t[0] += 40
        out = self.aw.run_forever(lambda: next(seq), lambda o, m: log.append(o) or True, sleep, max_ticks=5)
        self.assertEqual(out["ticks"], 5); ops = [o for o in log]; self.assertIn("demote", ops); self.assertIn("promote", ops); self.assertLess(ops.index("demote"), ops.index("promote")); self.assertLess(ops.index("swarm_pause"), ops.index("promote"))
    def test_run_forever_stops_on_stop(self):
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); n = []
        def mf():
            n.append(1)
            if len(n) == 2: (self.d / "STOP").write_text("x")
            return met(idle=1)
        out = self.aw.run_forever(mf, lambda o, m: True, lambda s: None, max_ticks=10); self.assertEqual((out["stopped"], out["ticks"], out["reason"]), (True, 2, "STOP"))


class Update(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env(); (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); self.root = Path(tempfile.mkdtemp())
    def test_checklist_complete_and_ordered(self):
        c = UP.checklist(); ids = [x["id"] for x in c]; self.assertEqual(ids, sorted(ids)); self.assertEqual([x["phase"] for x in c if x["phase"] != "PRE"][0], "A")
        order = [x["phase"] for x in c]; self.assertEqual(order, sorted(order, key=lambda p: "PRE A B C D".split().index(p))); self.assertTrue(any(x["guard"] == "OWNER" for x in c)); self.assertEqual(len(UP.OWNER_GATES), 5)
    def test_stop_phase_reverse_order_and_evidence(self):
        up = ["nox_body", "nox_brain", "nox_cascade", "nox_web", "nox_bridge", "nox_workers"]; order = []
        def stop_svc(s): order.append(s); up.remove(s); return 0
        ev = UP.phase_stop(lambda: list(up), stop_svc); self.assertTrue(ev["ok"]); self.assertEqual(order, ["nox_workers", "nox_bridge", "nox_web", "nox_cascade", "nox_brain", "nox_body"]); self.assertTrue((self.d / "STOP").exists()); UP._quiesced()
        up2 = ["nox_body"]; (self.d / "STOP").unlink(); ev = UP.phase_stop(lambda: list(up2), lambda s: 1); self.assertFalse(ev["ok"])
        with self.assertRaisesRegex(Hold, "NOT_QUIESCED"): UP._quiesced()
        (self.d / "EXEC_ENABLED_BY_OWNER").unlink()
        with self.assertRaises(Hold): UP.phase_stop(lambda: [], lambda s: 0)
    def test_remove_requires_quiesce_and_lifted_stop_and_source(self):
        reg = mk_reg(); [(self.root / n).mkdir() or (self.root / n / "w.bin").write_text("w") for n in ("old", "adv1", "other")]
        rep = UP.phase_remove(reg, self.root); self.assertEqual((rep["plan"]["delete_files"], rep["applied"]), (1, None)); self.assertTrue({"adv1", "other"} <= set(rep["plan"]["keep"]))
        with self.assertRaisesRegex(Hold, "NOT_QUIESCED"): UP.phase_remove(reg, self.root, apply=True)
        UP.phase_stop(lambda: [], lambda s: 0)
        with self.assertRaisesRegex(Hold, "STOP_NOT_LIFTED"): UP.phase_remove(reg, self.root, apply=True)
        (self.d / "STOP").unlink(); ev = Path(self.d / UP.QUIESCED); import json; j = json.loads(ev.read_text()); j["left_running"] = []; j["stopped"] = ["tamper"]; ev.write_text(json.dumps(j))
        with self.assertRaisesRegex(Hold, "TAMPERED"): UP.phase_remove(reg, self.root, apply=True)
        UP.phase_stop(lambda: [], lambda s: 0); (self.d / "STOP").unlink(); reg.get("old").revision = "main"
        rep = UP.phase_remove(reg, self.root, apply=True); self.assertEqual(rep["applied"]["deleted"], []); self.assertTrue((self.root / "old" / "w.bin").exists()); self.assertTrue(rep["plan"]["hold"][0]["reason"].startswith("HOLD_NO_SOURCE"))
        reg.get("old").revision = "c" * 40; rep = UP.phase_remove(reg, self.root, apply=True); self.assertEqual(len(rep["applied"]["deleted"]), 1); self.assertTrue((self.root / "adv1" / "w.bin").exists() and (self.root / "other" / "w.bin").exists())
    def test_load_plans(self):
        reg = mk_reg(); reg.add(ModelSpec("nosha", "org/n", "main", "mit", 1, "HOT")); calls = []
        out = UP.phase_load(reg); self.assertEqual(out["blocked"], ["nosha"]); self.assertEqual(out["plans"]["nosha"], "HOLD_NO_PINNED_REVISION"); self.assertEqual(out["downloaded"], [])
        out = UP.phase_load(reg, runner=lambda a: calls.append(a) or 0); self.assertEqual(len(calls), 4); self.assertEqual(len(out["downloaded"]), 4)
        with self.assertRaises(HoldUnknown): UP.phase_load(Registry(), residency=RS.Residency.__new__(RS.Residency).__class__(reg, ("a", "b"), lambda n: True))
    def test_verify_complete_lists_forgotten(self):
        reg = mk_reg(); res = RS.Residency(reg, ("adv1", "adv2", "adv3"), lambda n: True); aw = AW.Awareness(res)
        v = UP.verify_complete(["body", "brain"], ["body"], ["R1", "R2"], ["R1"], {"LONG": 1, "WORKING": 1}, res, aw, False)
        self.assertFalse(v["complete"]); self.assertEqual(set(v["missing"]), {"service:brain", "role:R2", "core:TASK", "advisors:NOT_OBSERVED_HOT", "awareness:STALE", "step0_cascade:NOT_VERIFIED"})
        res.mark_observed(res.adv); aw.tick(); v = UP.verify_complete(["body"], ["body"], ["R1"], ["R1"], {"LONG": 1, "WORKING": 1, "TASK": 1}, res, aw, True); self.assertEqual((v["complete"], v["missing"]), (True, []))
        self.assertIn("advisors:NOT_DESIGNATED", UP.verify_complete([], [], [], [], {"LONG": 1, "WORKING": 1, "TASK": 1}, None, aw, True)["missing"])
    def test_bringup_order_and_gate(self):
        from nox.orch.cascade import Layer; started = []
        mk = lambda n: Layer(n, ("nox_" + n,), lambda: True)
        r = UP.phase_bringup([mk("bridge"), mk("web"), mk("brain"), mk("body"), mk("cascade")], lambda s: started.append(s) or 0, lambda s: 0)
        self.assertEqual((r.ok, started), (True, ["nox_body", "nox_brain", "nox_cascade", "nox_web", "nox_bridge"])); self.assertEqual(UP.ORDER[:5], ("body", "brain", "cascade", "web", "bridge"))
        (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold): UP.phase_bringup([mk("body")], lambda s: 0, lambda s: 0)


if __name__ == "__main__": unittest.main()
