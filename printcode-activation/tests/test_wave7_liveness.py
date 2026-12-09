"""WAVE-7: OwnerPort (сигнал простоя 60 с, возврат/yield), честные сигналы жизни, приватность, включатель владельца, наложение на метрики, интеграция с преемпцией. TL1."""
import json, unittest
from _env import make_env
from nox.common import Hold
from nox.orch import liveness as LV
from nox.orch.resource_gate import Metrics, GIB
from nox.memory.working import WorkingMemory
from nox.memory.long import LongMemory
from nox.memory.task import TaskMemory
from nox.models import residency as RS
from test_wave6_mind import mk_reg


def met(idle=900, chat=False): return Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, idle, chat, True)


class Live(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); (self.d / "EXEC_ENABLED_BY_OWNER").write_text("1"); self.t = [1.7e9]; self.reg = mk_reg(); self.disk = {"adv1", "adv2", "adv3"}
        self.res = RS.Residency(self.reg, ("adv1", "adv2", "adv3"), lambda n: n in self.disk, clock=lambda: self.t[0]); self.res.mark_observed(self.res.adv)
        self.yields = []; self.p = LV.OwnerPort(residency=self.res, window=8192, yielder=lambda: self.yields.append(1), clock=lambda: self.t[0])
    def test_no_payload_accepted(self):
        for bad in ({"kind": "idle", "text": "секрет"}, {"kind": "idle", "device": "a", "input": "x"}, {"kind": "active", "keys": [1]}):
            with self.assertRaisesRegex(Hold, "PAYLOAD_FORBIDDEN"): self.p.signal(bad)
        with self.assertRaises(Hold): self.p.signal({"kind": "boom"})
        with self.assertRaises(Hold): self.p.signal(b"x" * 600)
        self.assertFalse(any("секрет" in l for l in (self.d / "journal.jsonl").read_text().splitlines()) if (self.d / "journal.jsonl").exists() else False)
    def test_idle_then_active_yields_and_hints(self):
        self.p.signal({"kind": "idle", "device": "web1", "ts": (self.t[0] - 60) * 1000}); self.t[0] += 5
        self.assertAlmostEqual(self.p.server_idle(), 65.0, 1)
        out = self.p.signal({"kind": "active", "device": "web1"}); self.assertTrue(out["yield_requested"]); self.assertEqual(out["deadline_s"], 1.0); self.assertEqual(self.yields, [1])
        self.assertTrue(self.res._hint); p=self.res.plan_step(met()); self.assertEqual((p.reason, p.swarm_cap), ("OWNER_ACTIVE", 0))        # серверная преемпция увязана с сигналом
        self.assertEqual(self.p.server_idle(), 0.0)
    def test_overlay_only_tightens(self):
        m = met(idle=900)
        self.assertEqual(self.p.overlay(m), m)                                                               # нет сигнала -> без изменений
        self.p.signal({"kind": "active", "device": "a"}); self.t[0] += 30; o = self.p.overlay(m); self.assertEqual(o.idle_seconds, 30)
        self.t[0] += 600; self.assertEqual(self.p.overlay(met(idle=20)).idle_seconds, 20)                    # клиент не может «увеличить» простой выше серверного
        self.assertTrue(self.p.overlay(met()).chat_busy is False)
        self.p.signal({"kind": "typing", "device": "a"}); self.assertTrue(self.p.overlay(met()).chat_busy)
    def test_owner_can_disable(self):
        self.p.set_enabled(False); self.assertIsNone(self.p.server_idle())
        with self.assertRaisesRegex(Hold, "DISABLED_BY_OWNER"): self.p.signal({"kind": "idle", "device": "a"})
        self.assertEqual(self.p.live_signals()["owner"]["status"], "HOLD"); self.assertEqual(self.p.overlay(met(idle=77)).idle_seconds, 77)
        self.p.set_enabled(True); self.p.signal({"kind": "idle", "device": "a"})
    def test_presence_real_only(self):
        self.assertEqual(self.p.presence()["data"]["state"], "listen")
        self.t[0] += 100; self.res.apply(self.res.plan_step(met()), lambda o, m: True); self.assertEqual(self.p.presence()["data"]["state"], "dream")
        self.p.trace.record({"type": "RUN_STARTED"}); self.assertEqual(self.p.presence()["data"]["state"], "think")
        self.p.trace.record({"type": "TEXT_MESSAGE_START"}); self.assertEqual(self.p.presence()["data"]["state"], "speak")
        self.p.trace.record({"type": "RUN_FINISHED"}); self.assertNotIn(self.p.presence()["data"]["state"], ("think", "speak"))
        self.assertEqual(LV.OwnerPort(clock=lambda: 1.0).presence()["status"], "NA")
        from nox.safety import stop; stop.engage("t"); self.assertEqual(self.p.presence()["status"], "HOLD")      # STOP -> не «думает»
    def test_signals_honest_hold(self):
        s = self.p.live_signals()
        self.assertEqual(s["memory_cores"]["status"], "NA"); self.assertEqual(s["cascade"]["status"], "NA"); self.assertEqual(s["sleep"]["status"], "HOLD"); self.assertEqual(s["continuity"]["status"], "HOLD")
        self.assertEqual(s["away"]["status"], "NA"); self.assertEqual(s["supercontext"]["data"]["context_holder_1m"][:4], "HOLD"); self.assertIsNone(s["preemption"]["data"]["return_deadline_s"])
        self.assertIn("HOLD_NATIVE_EVIDENCE", s["preemption"]["data"]["return_deadline_note"]); self.assertEqual(LV.OwnerPort(clock=lambda: 1.0).live_signals()["supercontext"]["status"], "HOLD")
        for k, v in s.items():
            if isinstance(v, dict) and "status" in v: self.assertIn(v["status"], ("LIVE", "HOLD", "NA"), k); self.assertTrue(v["source"], k)
    def test_cores_and_context_from_data(self):
        w = WorkingMemory(); w.put("k", "v" * 300); lm = LongMemory(self.d / "l.sqlite"); lm.put("a", "b", "src"); tm = TaskMemory("T1"); tm.note("x", "y")
        p = LV.OwnerPort(residency=self.res, long=lm, working=w, task=tm, window=8192, clock=lambda: self.t[0]); s = p.live_signals()
        self.assertEqual(s["memory_cores"]["data"], {"LONG": {"facts": 1}, "WORKING": {"items": 1}, "TASK": {"items": 1}}); sc = s["supercontext"]["data"]
        self.assertEqual((sc["window"], sc["reserve_generation"]), (8192, 4096)); self.assertTrue(0 < sc["used_est"] < 8192)
        p2 = LV.OwnerPort(working=w, clock=lambda: 1.0); self.assertEqual(p2.live_signals()["memory_cores"]["missing"], ["LONG", "TASK"])
    def test_stage_trace_wrap_and_ring(self):
        ev = [{"type": "STATE_SNAPSHOT", "snapshot": {"stage": "router"}}, {"type": "RUN_STARTED"}, {"type": "TEXT_MESSAGE_START"}, {"type": "RUN_FINISHED"}]
        self.assertEqual(list(self.p.trace.wrap(iter(ev))), ev)
        st = self.p.live_signals()["cascade"]; self.assertEqual(st["status"], "LIVE"); self.assertEqual([x["stage"] for x in st["data"]["stages"]], ["run", "answer", "done"])
        for i in range(200): self.p.trace.record({"type": "STATE_SNAPSHOT", "snapshot": {"stage": f"s{i}"}})
        self.assertLessEqual(len(self.p.trace.stages), LV.STAGES_MAX)
    def test_away_only_after_real_idle_and_silence_when_empty(self):
        self.p.signal({"kind": "active", "device": "a"}); self.t[0] += 5; self.p.signal({"kind": "idle", "device": "a", "ts": self.t[0] * 1000}); self.t[0] += 120
        self.assertEqual(self.p.live_signals()["away"]["reason"], "NO_COMPLETED_AWAY")
        self.p.signal({"kind": "active", "device": "a"}); a = self.p.live_signals()["away"]; self.assertEqual((a["status"], a["reason"]), ("NA", "NO_EVENTS_WHILE_AWAY"))     # только OWNER_SIGNAL -> молчим
        from nox.safety import journal; journal.append("LOOP_TURN", "loop", "ACCEPTED"); self.p._rep = (0.0, None); a = self.p.live_signals()["away"]
        self.assertEqual(a["status"], "LIVE"); self.assertIn("LOOP_TURN", a["data"]["events"]); self.assertNotIn("OWNER_SIGNAL", a["data"]["events"])
    def test_continuity_file(self):
        (self.d / "continuity.json").write_text(json.dumps({"goal": "g", "unfinished": ["t1"], "device": "pc", "secret_extra": 1}))
        c = self.p.live_signals()["continuity"]; self.assertEqual(c["status"], "LIVE"); self.assertNotIn("secret_extra", c["data"])
    def test_route_http_contract(self):
        r = lambda m, pth, b=b"": LV.route(self.p, m, pth, b)
        c, _, body = r("POST", "/owner/idle", json.dumps({"device": "w"}).encode()); self.assertEqual(c, 200)
        c, _, body = r("POST", "/owner/active", json.dumps({"device": "w", "text": "x"}).encode()); self.assertEqual(c, 409); self.assertIn("PAYLOAD_FORBIDDEN", body[0].decode())
        self.assertEqual(r("POST", "/owner/active", b"{bad")[0], 400); self.assertEqual(r("GET", "/presence/state")[0], 200); self.assertEqual(r("GET", "/live/signals")[0], 200)
        self.assertEqual(r("GET", "/owner/idle")[0], 404); self.assertEqual(r("POST", "/owner/signal", b'{"enabled":false}')[0], 200); self.assertEqual(r("POST", "/owner/idle", b"{}")[0], 409)
        self.assertEqual(r("POST", "/owner/signal", b'{"enabled":"no"}')[0], 409); self.assertEqual(r("POST", "/owner/idle", b"x" * 600)[0], 409)
    def test_server_mounts_live_not_in_health_only(self):
        from nox.council.server import make_app
        a = make_app(None, False, self.p); self.assertEqual(a("/live/signals")[0], 200); self.assertEqual(a("/owner/idle", "POST", b"{}")[0], 200)
        b = make_app(None, True, self.p); self.assertEqual(b("/live/signals")[0], 503)
    def test_awareness_uses_overlay_tightening(self):
        from nox.orch import awareness as AW
        aw = AW.Awareness(residency=self.res, clock=lambda: self.t[0]); self.t[0] += 100; self.p.signal({"kind": "active", "device": "a"}); self.t[0] += 10
        aw.run_forever(lambda: met(idle=900), lambda o, m: True, lambda s: None, max_ticks=1, overlay=self.p.overlay)
        self.assertEqual(self.res.mode, "DIALOG")                                                            # клиент активен 10 с назад: без наложения рой уже занял бы карту
        self.t[0] += 100; aw.run_forever(lambda: met(idle=900), lambda o, m: True, lambda s: None, max_ticks=1, overlay=self.p.overlay); self.assertEqual(self.res.mode, "SWARM")
        self.p.signal({"kind": "active", "device": "a"}); aw.run_forever(lambda: met(idle=900), lambda o, m: True, lambda s: None, max_ticks=1, overlay=self.p.overlay); self.assertEqual(self.res.mode, "DIALOG")   # возврат
    def test_stale_hint_expires(self):
        self.t[0] += 100; self.res.hint_activity(); self.assertEqual(self.res.plan_step(met()).reason, "OWNER_ACTIVE"); self.t[0] += RS.HINT_TTL_S + 1
        self.assertEqual(self.res.plan_step(met()).mode, "SWARM")                                              # без этого зависший hint вечно блокировал бы самодописание
if __name__ == "__main__": unittest.main()
