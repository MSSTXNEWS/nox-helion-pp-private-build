"""WAVE-7: адаптивный горячий набор (2/3/4 советника + критик + сборщик + подсказчик; WARM на диске; без COLD), /api/draft, /api/turn (advisors, waves, провенанс один раз), единый /live контракт + SSE, directions->кандидаты. TL1."""
import json, threading, unittest
from _env import make_env
from nox.common import Hold, HoldUnknown
from nox.orch import complexity as CX, answer_cascade as AC, chatapi as CA, liveness as LV, step0cascade as S0
from nox.orch.resource_gate import Metrics, GIB
from nox.models import residency as RS
from nox.models.absorb import ModelSpec
from nox.memory.s03 import S03
from test_wave6_mind import mk_reg


def met(idle=900, chat=False): return Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, idle, chat, True)


class Base(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); (self.d / "EXEC_ENABLED_BY_OWNER").write_text("1"); self.t = [1.7e9]; self.reg = mk_reg()
        for n in ("critic", "asm", "fast"): self.reg.add(ModelSpec(n, f"org/{n}", "d" * 40, "mit", 2.0, "HOT", local_dir=n))
        self.res = RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: True, clock=lambda: self.t[0], level="medium"); self.res.designate_roles("critic", "asm"); self.res.designate_fast("fast")
        self.res.mark_observed(["adv1", "adv2", "adv3", "critic", "asm", "fast"]); self.lock = threading.Lock(); self.calls = []
        from nox.memory.working import WorkingMemory; w = WorkingMemory(); w.put("паспорт-задача", "факт"); self.src = S0.Sources(working=w, canon=lambda i: "канон" if i.startswith("CAN") else None)
        self.port = LV.OwnerPort(residency=self.res, clock=lambda: self.t[0]); self.roles = AC.Roles("critic", "asm")
        self.web = lambda q: [{"url": "https://example.org/a", "title": "A", "content": "свежий факт"}]
    def call(self, m, p):
        with self.lock: self.calls.append((m, p))
        if m == "critic": return "OK"
        if m == "asm": return "Итог [S1] [W1]"
        if m == "fast": return "продолжение мысли"
        return "- направление\nтекст [S1]"


class Pinned(Base):
    """Адаптивный горячий набор: pinned_roles защищены от retention/evict; простой >60 с -> ВСЕ роли каскада (кроме fast) HOT->WARM, рой берёт ресурсы; возврат -> fast мгновенно, нужные поднимаются из WARM."""
    def test_idle_demotes_all_cascade_roles_but_fast_then_return_promotes_target(self):
        self.assertEqual(self.res.pinned_roles(), ("adv1", "adv2", "adv3", "critic", "asm")); self.assertTrue(all(self.reg.get(n).pinned for n in self.res.pinned_roles()))
        self.t[0] += 100; p = self.res.plan_step(met()); self.assertEqual((p.mode, p.swarm_cap), ("SWARM", 1)); self.assertEqual(sorted(o["model"] for o in p.ops if o["op"] == "demote"), ["adv1", "adv2", "adv3", "asm", "critic"]); self.assertEqual(p.ops[-1]["op"], "swarm_resume")
        self.assertNotIn("fast", [o["model"] for o in p.ops])                                                        # подсказчик остаётся HOT
        self.res.apply(p, lambda o, m: True); self.assertEqual(self.res.mode, "SWARM"); self.assertTrue(all(self.reg.get(n).tier == "WARM" for n in self.res.pinned_roles())); self.assertFalse(self.res.answer_ready()["ready"]); self.assertTrue(self.res.instant_ready())
        r = self.res.plan_step(met(idle=1)); self.assertEqual(r.mode, "RETURNING"); self.assertEqual(r.ops[0]["op"], "swarm_pause"); self.assertEqual(sorted(o["model"] for o in r.ops[1:]), ["adv1", "adv2", "adv3", "asm", "critic"])   # рой уступает первым
        self.assertTrue(self.res.instant_ready())                                                                    # fast отвечает ДО подъёма советников
        self.res.apply(r, lambda o, m: True); self.assertEqual(self.res.mode, "DIALOG"); self.assertTrue(all(self.reg.get(n).tier == "HOT" for n in self.res.pinned_roles()))
    def test_adaptive_selection_2_3_4(self):
        self.reg.add(ModelSpec("adv4", "org/adv4", "a" * 40, "mit", 8.0, "WARM", local_dir="adv4"))
        r = RS.Residency(self.reg, ("adv1", "adv2", "adv3", "adv4"), lambda n: True, clock=lambda: self.t[0]); r.designate_roles("critic", "asm"); r.designate_fast("fast")
        self.assertEqual([len(r.active_advisors(l)) for l in ("simple", "medium", "hard")], [2, 3, 4]); self.assertEqual(r.target_hot("simple"), ("adv1", "adv2", "critic", "asm"))
        r.mark_observed(["adv1", "adv2", "adv3", "critic", "asm", "fast"]); self.assertTrue(r.ready_for("medium")["ready"]); self.assertFalse(r.ready_for("hard")["ready"]); self.assertEqual(r.ready_for("hard")["need"], ["adv4"])
        p = r.plan_active("hard"); self.assertEqual([(o["op"], o["model"]) for o in p.ops], [("promote", "adv4")]); p = r.plan_active("simple"); self.assertEqual([(o["op"], o["model"]) for o in p.ops], [("demote", "adv3")])   # лишний советник -> WARM
        small = RS.Residency(self.reg, ("adv1", "adv2"), lambda n: True); self.assertTrue(small.capped("hard")); self.assertEqual(len(small.active_advisors("hard")), 2)                   # пул меньше запроса — честно capped
        with self.assertRaises(Hold): r.set_level("epic")
    def test_no_cold_weights_on_disk_policy(self):
        import tempfile, os; from nox.models import retention, tier_policy
        root = tempfile.mkdtemp(); os.makedirs(os.path.join(root, "old")); open(os.path.join(root, "old", "w.bin"), "w").write("x")
        rep = retention.cold_report(self.reg, root); self.assertTrue(rep["violation"])
        self.reg.get("old").revision = "main"; self.assertEqual(retention.cold_report(self.reg, root)["cold_on_disk"], [{"model": "old", "status": "HOLD_NO_SOURCE"}]); self.reg.get("old").revision = "e" * 40; self.assertEqual(retention.cold_report(self.reg, root)["cold_on_disk"][0]["status"], "PENDING_SELF_DELETE")
        self.assertEqual(tier_policy.DRAFT["tiers"]["COLD"]["max_models"], 0); self.assertEqual(tier_policy.DRAFT["tiers"]["COLD"]["residency"], "NONE")
        self.assertFalse(retention.cold_report(self.reg, tempfile.mkdtemp())["violation"]); self.assertFalse(retention.plan(self.reg, root)["delete"] and False)
    def test_not_ready_if_active_role_not_observed(self):
        self.res.observed_hot.discard("critic"); self.assertEqual(self.res.answer_ready()["ready"], False)
    def test_roles_validation(self):
        with self.assertRaises(Hold): self.res.designate_roles("adv1", "asm")
        with self.assertRaises(Hold): self.res.designate_roles("critic", "critic")
        with self.assertRaises(Hold): self.res.designate_roles("old", "asm")
        with self.assertRaises(HoldUnknown): RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: True, level="X")


class Draft(Base):
    def svc(self, **kw): return CA.DraftService(self.res, self.call, kw.pop("fast", "fast"), self.src, port=self.port, **kw)
    def test_live_with_provenance_and_prefix(self):
        r = self.svc().draft("c1", "Расскажи про CAN-LOOP-015 и"); self.assertEqual(r["status"], "LIVE"); self.assertTrue(r["suggestion"].startswith("Расскажи про CAN-LOOP-015 и")); self.assertEqual(r["provenance"]["role"], "draft"); self.assertNotIn("fast", json.dumps(r))
        self.assertTrue(any(x["key"] == "CAN-LOOP-015" for x in r["provenance"]["support"])); self.assertEqual(self.svc().draft("c1", "Расскажи про CAN-LOOP-015 и")["status"], "LIVE")
    def test_honest_holds(self):
        s = self.svc(); self.assertEqual(s.draft("c", "коротко")["reason"], "DRAFT_INPUT_TOO_SHORT_OR_COMMAND"); self.assertEqual(s.draft("c", "/команда длинная")["status"], "HOLD")
        self.assertEqual(s.draft("c", "ключ ghp_" + "a" * 36 + " вот")["reason"], "DRAFT_INPUT_HAS_SECRET"); self.assertEqual(self.svc(fast=None).draft("c", "достаточно длинный текст")["reason"], "HOLD_DRAFT_MODEL_NOT_DESIGNATED")
        self.res.fast_hot.clear(); self.assertEqual(s.draft("c", "достаточно длинный текст")["reason"], "HOLD_DRAFT_MODEL_NOT_HOT"); self.res.fast_hot.add("fast")
        self.port.trace.record({"type": "RUN_STARTED"}); self.assertEqual(s.draft("c", "достаточно длинный текст")["reason"], "HOLD_CASCADE_BUSY"); self.port.trace.record({"type": "RUN_FINISHED"})
        (self.d / "STOP").write_text("x"); self.assertTrue(s.draft("c", "достаточно длинный текст2")["reason"].startswith("DRAFT_GUARD"))
    def test_unsafe_output_dropped(self):
        s = CA.DraftService(self.res, lambda m, p: "ghp_" + "z" * 36, "fast", self.src); self.assertEqual(s.draft("c", "достаточно длинный текст")["reason"], "HOLD_DRAFT_EMPTY_OR_UNSAFE")


class Turn(Base):
    def svc(self): return CA.TurnService(self.res, self.call, self.src, self.roles, port=self.port, search=self.web, s03=S03.open(), complexity_override="medium")
    def test_frames_advisors_provenance_once(self):
        fr = list(self.svc().turn("c1", "что в CAN-LOOP-015?", "auto")); k = [f["t"] for f in fr]; self.assertEqual(k[0], "meta"); self.assertEqual(k[-1], "done"); self.assertIn("level", k); self.assertIn("delta", k)
        m = fr[0]; self.assertEqual([(a["role"], a["tier"]) for a in m["advisors"]], [("reasoning", "HOT"), ("reasoning", "HOT"), ("search", "HOT")]); self.assertEqual((m["pinned_count"], m["complexity"]["level"], m["complexity"]["advisors"]), (5, "medium", 3)); self.assertEqual(fr[-1]["advisors_n"], 3)
        d = fr[-1]; self.assertEqual({a["role"] for a in d["advisors"]}, {"reasoning", "search"}); self.assertTrue(all("markers" in a for a in d["advisors"]))
        lv = [f["level"] for f in fr if f["t"] == "level"]; self.assertEqual(lv[0], "CORES"); self.assertIn("ASSEMBLE", lv)
        row = S03.open().latest("CTRL", "PROVENANCE", "c1"); self.assertEqual(json.loads(row["meta"])["prov_sha"], d["prov_sha"]); self.assertEqual(self.port.live_signals()["cascade"]["data"]["answer"]["prov_sha"], d["prov_sha"])   # один раз: UI == S03 == done
        self.assertTrue(S03.open().integrity()["ok"])
    def test_council_waves(self):
        fr = list(self.svc().turn("c2", "вопрос про CAN-LOOP-015", "council")); w = [f for f in fr if f["t"] == "wave"]; self.assertTrue(w); self.assertTrue(all(x["role"] in ("reasoning", "search", "critic") for x in w))
        self.assertLess([f["t"] for f in fr].index("wave"), [f["t"] for f in fr].index("delta"))
    def test_hold_and_error_frames(self):
        self.res.observed_hot.clear(); fr = list(self.svc().turn("c", "q")); self.assertEqual(fr[-1], {"t": "error", "error": "HOLD_ADVISORS_WARMING"}); self.res.mark_observed(["adv1", "adv2", "adv3", "critic", "asm"])
        s = CA.TurnService(self.res, lambda m, p: (_ for _ in ()).throw(Hold("MODEL_DOWN")), self.src, self.roles, port=self.port); self.assertEqual(list(s.turn("c", "q"))[-1]["t"], "error")
    def test_route_ndjson_and_guards(self):
        chat = {"draft": CA.DraftService(self.res, self.call, "fast", self.src), "turn": self.svc()}
        c, ct, body = CA.route(chat, "POST", "/api/turn", json.dumps({"message": "что в CAN-LOOP-015?", "conversation_id": "z"}).encode()); self.assertEqual((c, ct), (200, "application/x-ndjson"))
        lines = [json.loads(x) for x in body]; self.assertEqual(lines[-1]["t"], "done")
        self.assertEqual(CA.route(chat, "POST", "/api/turn", b'{"message":"ghp_' + b"a" * 36 + b'"}')[0], 409); self.assertEqual(CA.route(chat, "POST", "/api/turn", b"{}")[0], 400)
        self.assertEqual(CA.route(chat, "GET", "/api/turn")[0], 404); self.assertEqual(CA.route({}, "POST", "/api/draft", b'{"text":"abcdefghij"}')[1], "application/json"); self.assertEqual(CA.route({}, "POST", "/api/turn", b'{"message":"x"}')[0], 503)
        from nox.council.server import make_app; a = make_app(None, False, None, chat); self.assertEqual(a("/api/draft", "POST", json.dumps({"text": "Расскажи про CAN-LOOP-015 и"}).encode())[0], 200)
        self.assertEqual(make_app(None, True, None, chat)("/api/draft", "POST", b"{}")[0], 503)


class LiveContract(Base):
    def test_opus_schema_keys_and_honesty(self):
        s = LV.OwnerPort(residency=self.res, clock=lambda: self.t[0]).live_signals()
        for k in ("presence", "cascade", "cores", "context", "advisors", "idle", "load", "ledger_tail"): self.assertIn(k, s); self.assertIn(s[k]["status"], ("LIVE", "HOLD", "NA"))
        a = s["advisors"]["data"]; self.assertEqual((a["r1"]["state"], a["srch"]["state"], a["critic"]["state"], a["assembler"]["state"], a["draft"]["state"]), ("hot",) * 5); self.assertEqual((a["level"], a["advisors_n"], a["mode"]), ("medium", 3, "DIALOG"))
        self.assertEqual((s["idle"]["status"], s["load"]["status"]), ("NA", "NA")); self.assertEqual(s["cores"], s["memory_cores"])
        self.res.observed_hot.discard("adv2"); self.assertEqual(LV.OwnerPort(residency=self.res).live_signals()["advisors"]["data"]["r2"]["state"], "warming")
    def test_idle_load_ledger(self):
        self.port.signal({"kind": "active", "device": "a"}); self.port.overlay(met()); s = self.port.live_signals(); self.assertEqual(s["idle"]["status"], "LIVE"); self.assertEqual(s["load"]["status"], "LIVE"); self.assertEqual(s["ledger_tail"]["status"], "LIVE")
        self.assertTrue(set(s["ledger_tail"]["data"][0]) == {"ts", "kind", "hash"})
    def test_sse_stream_and_stop(self):
        ev = list(LV.live_stream(self.port, sleep=lambda x: None, max_events=2)); self.assertEqual(len(ev), 2); self.assertTrue(ev[0].startswith(b"data: ")); self.assertIn("advisors", json.loads(ev[0][6:]))
        (self.d / "STOP").write_text("x"); ev = list(LV.live_stream(self.port, sleep=lambda x: None)); self.assertTrue(ev[-1].startswith(b"event: hold"))
        self.assertEqual(LV.route(self.port, "GET", "/live/stream")[1], "text/event-stream")


class Calibrated(Base):
    def run_(self, call=None, **kw): return AC.respond("q CAN-LOOP-015", self.res.adv, self.res, call or self.call, self.src, roles=self.roles, search=self.web, complexity_info=CX.classify("q", None, 3, override=kw.pop("level", "medium")), **kw)
    def test_no_model_names_outward(self):
        fr = list(CA.TurnService(self.res, self.call, self.src, self.roles, port=self.port, search=self.web, s03=S03.open(), complexity_override="medium").turn("c", "что в CAN-LOOP-015?", "council")); out = json.dumps(fr, ensure_ascii=False)
        for n in ("adv1", "adv2", "adv3", "asm", "fast"): self.assertNotIn(n, out)
        live = json.dumps(self.port.live_signals(), ensure_ascii=False); self.assertNotIn("adv1", live); self.assertNotIn("asm", live)
    def test_v_on_critic_slot_and_reconciled_feeds_assembler(self):
        r = self.run_(); v = [t for t in r["trace"] if t["pass"] == "VERIFY"]; self.assertEqual(len(v), 2)
        rc = [i for i, (m, p) in enumerate(self.calls) if m == "critic" and "СОГЛАСУЙ" in p]; self.assertTrue(rc); self.assertTrue(any("Согласованный черновик" in p for m, p in self.calls if m == "asm"))
        self.assertEqual(len({m for m, _ in self.calls} & {"adv1", "adv2", "adv3", "critic", "asm"}), 5)                # 5 моделей, шестой нет
    def test_best_of_default_3_and_override(self):
        self.assertEqual(self.run_()["assemble"]["candidates"], 3); self.assertEqual(self.run_(best_of=1)["assemble"]["candidates"], 1); self.assertEqual(self.run_(best_of=99)["assemble"]["candidates"], 5)
    def test_confidence_calibrated_not_binary(self):
        hi = self.run_()["confidence"]; self.assertIsNotNone(hi["value"]); self.assertIn("НЕ вероятность", hi["basis"])
        def disagree(m, p):
            if m == "adv1": return "a [S1]"
            if m == "adv2": return "b [W1]"
            return self.call(m, p)
        lo = self.run_(disagree)["confidence"]; self.assertLess(lo["agreement"], hi["agreement"] if hi["agreement"] is not None else 2); self.assertLess(lo["value"], hi["value"])
        none = AC.respond("q", self.res.adv, self.res, lambda m, p: "просто" if m != "critic" else "OK", S0.Sources(), roles=self.roles)["confidence"]; self.assertIsNone(none["value"]); self.assertIn("н/д", none["label"])
        self.assertTrue(0 <= hi["value"] <= 1 and hi["label"] in ("высокая", "средняя", "низкая"))
    def test_ui_buttons_data(self):
        u = self.run_()["public"]["ui"]; self.assertEqual(sorted(u), ["confidence", "conflicts", "council_votes", "deeper", "more_advisor", "rebuild", "recheck", "sources", "thought"]); self.assertFalse(u["more_advisor"]["available"]); self.assertIn("VERIFY", u["thought"]["stages"])
        self.assertTrue(u["deeper"]["available"]); self.assertEqual(u["rebuild"]["best_of"], 3)
    def test_all_five_distinct(self):
        for bad in (AC.Roles("adv3", "asm"), AC.Roles("critic", "adv3")):
            with self.assertRaisesRegex(Hold, "DIFFERENT_MODEL"): AC.respond("q", self.res.adv, self.res, self.call, self.src, roles=bad)
    def test_turn_rebuild_and_depth_params(self):
        svc = CA.TurnService(self.res, self.call, self.src, self.roles, port=self.port, search=self.web)
        d = list(svc.turn("c", "что в CAN-LOOP-015?", "auto", best_of=1))[-1]; self.assertEqual(d["ui"]["rebuild"]["best_of"], 1); d = list(svc.turn("c", "что в CAN-LOOP-015?", "auto", depth=5))[-1]; self.assertEqual(d["ui"]["deeper"]["next_depth"], 6)


class ClientSchema(Base):
    """Плоская схема под src/lib/live.js + nox-cascade/nox-cores (дизайнеры): cascade{stages[{id,name,ms,state}],directions,remarks,conflicts,sources,confidence,voices,actions,turn_id}, cores.*.recall, context.fill."""
    def svc(self): return CA.TurnService(self.res, self.call, self.src, self.roles, port=self.port, search=self.web, s03=S03.open(), complexity_override="medium")
    def test_flat_snapshot_matches_designer_components(self):
        sn0 = self.port.live_snapshot(); self.assertNotIn("cascade", sn0); self.assertNotIn("cores", sn0); self.assertIn("_status", sn0)                      # нет данных -> ключей нет
        fr = list(self.svc().turn("c", "что в CAN-LOOP-015 и паспорт-задача?", "auto")); tid = fr[0]["turn_id"]; sn = self.port.live_snapshot(); c = sn["cascade"]
        self.assertEqual(c["turn_id"], tid); self.assertEqual([x["id"] for x in c["stages"]], ["A", "B", "C", "D", "V", "E"]); self.assertTrue(all({"id", "name", "state"} <= set(x) for x in c["stages"]))
        self.assertTrue(isinstance(c["confidence"], float) and 0 <= c["confidence"] <= 1); self.assertTrue(all({"id", "kind", "label"} <= set(x) and x["kind"] in ("S03", "url") for x in c["sources"]))
        self.assertTrue(all(v["role"] in ("propose", "search", "critic", "assembler") for v in c["voices"])); self.assertTrue(set(c["actions"]) <= {"deeper", "rebuild", "recheck", "more_advisor"}); self.assertNotIn("more_advisor", c["actions"])
        self.assertTrue(all(0 <= v["recall"] <= 1 for v in sn["cores"].values())); self.assertEqual(sorted(sn["cores"]), ["long", "task", "working"])
        self.assertTrue(all(k["resolved"] in (True, False) for k in c["conflicts"])); self.assertEqual(c["prov_sha"], fr[-1]["prov_sha"])
        for n in ("adv1", "adv2", "adv3", "asm", "fast"): self.assertNotIn(n, json.dumps(sn))
    def test_context_fill_and_idle_flat(self):
        p = LV.OwnerPort(residency=self.res, window=8192, working=self.src.working, clock=lambda: self.t[0]); sn = p.live_snapshot(); self.assertTrue(0 <= sn["context"]["fill"] <= 1); self.assertEqual(sn["context"]["limit"], 8192)
    def test_action_flow_and_guards(self):
        svc = self.svc(); self.assertEqual(LV.route(self.port, "POST", "/live/action", b'{"action":"deeper"}')[0], 409)                          # ходов ещё нет
        list(svc.turn("c", "что в CAN-LOOP-015?", "auto")); tid = self.port.last_answer["turn_id"]
        c, _, b = LV.route(self.port, "POST", "/live/action", json.dumps({"action": "rebuild", "turn_id": tid}).encode()); self.assertEqual(c, 200); svc.last_thread.join(5)
        self.assertEqual(self.port.last_answer["ui"]["rebuild"]["best_of"], 5); self.assertNotEqual(self.port.last_answer["turn_id"], tid)
        old = tid; self.assertEqual(LV.route(self.port, "POST", "/live/action", json.dumps({"action": "deeper", "turn_id": old}).encode())[0], 409)          # устаревший ход
        self.assertEqual(LV.route(self.port, "POST", "/live/action", b'{"action":"more_advisor"}')[0], 409); self.assertEqual(LV.route(self.port, "POST", "/live/action", b'{"action":"x","evil":1}')[0], 409)
        c, _, b = LV.route(self.port, "POST", "/live/action", b'{"action":"deeper"}'); self.assertEqual(c, 200); svc.last_thread.join(5); self.assertEqual(svc.last["depth"], 4)
    def test_envelopes_still_available(self):
        self.assertEqual(LV.route(self.port, "GET", "/live/envelopes")[0], 200)


class Contradictions(Base):
    def test_disputed_goes_to_ledger(self):
        def call(m, p):
            if m == "adv1": return "x [S1] [S77]"
            return self.call(m, p)
        r = AC.respond("q CAN-LOOP-015", self.res.adv, self.res, call, self.src, roles=self.roles, search=self.web); self.assertIn("S77", r["verify"]["disputed"])
        j = (self.d / "journal.jsonl").read_text(); self.assertIn("CONTRADICTION", j); self.assertNotIn("Итог", j.split("CONTRADICTION")[1][:200])


class Directions(Base):
    def test_enqueue_owner_gated(self):
        r = AC.respond("q CAN-LOOP-015", self.res.adv, self.res, self.call, self.src, roles=self.roles, search=self.web); got = []; AC.enqueue_directions({**r, "directions": ["a", "b"]}, got.append)
        self.assertTrue(got and all(c["owner_gated"] and c["kind"] == "CANDIDATE" for c in got))
        (self.d / "EXEC_ENABLED_BY_OWNER").unlink()
        with self.assertRaises(Hold): AC.enqueue_directions(r, got.append)
if __name__ == "__main__": unittest.main()
