import os, sys, json, math, tempfile, unittest, time, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from nox_organism_core import neurochem as N, autobio as A, chrono_body as C, bus, controlvec_gate as CV
from nox_organism_core.common import *
from nox_organism_core.efferent import Efferent, pymdp_adapter
from nox_organism_core.hooks import Organism

class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.p = Paths(self.d); os.makedirs(self.p.org)
    def calm(self): return {"ts": now(), "missing": []}

class TestAxes(Base):
    def test_range_inertia_decay(self):
        nc = N.Neurochem(self.p); tel = {"ts": now(), "errors_10m": 5, "rollbacks_2h": 3}
        prev = nc.v["CORT"]; vals = []
        for _ in range(10): nc.step(tel); vals.append(nc.v["CORT"])
        self.assertTrue(all(b >= a for a, b in zip([prev] + vals, vals)))            # monotone rise = inertia
        self.assertLess(vals[0] - prev, 0.1)                                           # no jump
        self.assertTrue(all(0 <= x <= 1 for x in nc.v.values()))
        peak = nc.v["CORT"]
        for _ in range(200): nc.step({"ts": now()})
        self.assertLess(nc.v["CORT"], peak)                                            # decay
        self.assertAlmostEqual(nc.v["CORT"], N.BASE["CORT"], delta=0.03)               # back to base
    def test_cort_ceiling(self):
        nc = N.Neurochem(self.p)
        for _ in range(2000): nc.step({"ts": now(), "errors_10m": 99, "rollbacks_2h": 99, "vram_pressure": 1, "ram_pressure": 1, "ssd_pressure": 1})
        self.assertLessEqual(nc.v["CORT"], 0.6 + 1e-9)
        self.assertTrue(nc.snapshot()["effects"]["fold_background"]); self.assertFalse(nc.snapshot()["effects"]["humor_enabled"])
        nc.v["CORT"] = 0.5
        with self.assertRaises(ValueError): nc.apply_event("x1", "CORT", 0.5)         # CORT only from telemetry
        self.assertTrue(nc.apply_event("tel:1", "CORT", 0.5)); self.assertLessEqual(nc.v["CORT"], 0.6)
    def test_nan_and_idempotent(self):
        nc = N.Neurochem(self.p)
        with self.assertRaises(ValueError): nc.apply_event("e1", "DA", float("nan"))
        self.assertTrue(nc.apply_event("e2", "DA", 0.1)); v = nc.v["DA"]
        self.assertFalse(nc.apply_event("e2", "DA", 0.1)); self.assertEqual(nc.v["DA"], v)
    def test_silence_does_not_raise_cort(self):
        nc = N.Neurochem(self.p)
        for _ in range(50): nc.step({"ts": now(), "owner_silence_s": 10**6})
        self.assertLessEqual(nc.v["CORT"], N.BASE["CORT"] + 0.01)
    def test_13_signals(self):
        nc = N.Neurochem(self.p); s = nc.step({"ts": now(), "prediction_error": 0.8})["signals"]
        self.assertEqual(set(s), set(N.SIGNALS13)); self.assertEqual(len(s), 13)

class TestOXT(Base):
    def test_oxt_only_warmth(self):
        lo = N.render_params({**N.BASE, "OXT": 0.1}); hi = N.render_params({**N.BASE, "OXT": 0.9})
        for k in ("directness", "disagree_threshold", "honesty"): self.assertEqual(lo[k], hi[k])
        self.assertLess(lo["warmth"], hi["warmth"])
        nc = N.Neurochem(self.p); nc.v["OXT"] = 0.1; e1 = nc.snapshot()["effects"]; nc.v["OXT"] = 0.9; e2 = nc.snapshot()["effects"]
        self.assertEqual(e1["agreement_bias"], 0.0); self.assertEqual(e1["agreement_bias"], e2["agreement_bias"])
    def test_no_code_path_oxt_to_agreement(self):
        src = open(N.__file__).read().splitlines()
        for i, l in enumerate(src):
            if '"""' in l: continue
            if re.search(r"agree|sycoph|directness|disagree|honesty", l, re.I): self.assertNotIn("OXT", l.split("#")[0], f"line {i+1}")
        body = open(N.__file__).read(); m = re.search(r"def render_params.*?\n\n", body, re.S).group(0)
        self.assertEqual(len(re.findall(r"OXT", m)), 2)   # docstring mention + warmth only
        self.assertIn('warmth = round(0.3 + 0.5 * v["OXT"], 3)', m)

class TestGenesis(Base):
    R = {"id": "r1", "sha": "a" * 16}
    def test_chain_and_tamper(self):
        g = A.Genesis(self.p)
        for i in range(4): g.append("x", {"i": i}, self.R)
        self.assertTrue(g.verify()["ok"]); self.assertEqual(g.verify()["n"], 4)
        lines = open(g.f).read().splitlines(); e = json.loads(lines[1]); e["data"]["i"] = 99; lines[1] = json.dumps(e, sort_keys=True)
        open(g.f, "w").write("\n".join(lines) + "\n")
        self.assertEqual(g.verify(), {"ok": False, "broken_at": 2})
        o = Organism(self.d); self.assertFalse(o.chain["ok"]); self.assertEqual(o.on_tick(), {"skipped": "chain_broken"})
    def test_no_entry_without_receipt(self):
        g = A.Genesis(self.p)
        for bad in (None, {}, {"id": "r"}, {"id": "r", "sha": "ab"}, "x"):
            with self.assertRaises(A.LedgerError): g.append("x", {}, bad)
        self.assertEqual(g.entries(), [])
    def test_chapter_needs_real_receipt(self):
        ch = A.Chapters(self.p)
        self.assertIsNone(ch.write_day("2026-12-18", [], "s"))
        self.assertIsNone(ch.write_day("2026-12-18", [{"type": "receipt", "id": "nope"}], "s"))
        self.assertIsNone(ch.write_day("2026-12-18", [{"type": "receipt", "id": "../x"}], "s"))
        self.assertFalse(os.path.exists(ch.f))
        os.makedirs(os.path.join(self.p.state, "receipts")); open(os.path.join(self.p.state, "receipts", "r9.json"), "w").write("{}")
        c = ch.write_day("2026-12-18", [{"type": "receipt", "id": "r9"}, {"type": "receipt", "id": "fake"}], "ok")
        self.assertEqual(c["refs"], [{"type": "receipt", "id": "r9"}]); self.assertIsNone(ch.write_day("2026-12-18", [{"type": "receipt", "id": "r9"}], "dup"))
        self.assertTrue(A.Genesis(self.p).verify()["ok"])
    def test_thread_limit(self):
        vals = ["ценность " * 60] * 6
        t = A.identity_thread(self.p, [{"kind": "promise", "text": "я" * 300, "tension": 0.4}] * 5, values=vals)
        self.assertLessEqual(len(t.encode("utf8")), 2048)

import nox_organism_core.hooks as H
class TestStopMode(Base):
    def setUp(self):
        super().setUp(); self._r = H.reserves; H.reserves = lambda p: {"ok": True}   # sandbox disk < 22 GiB reserve
    def tearDown(self): H.reserves = self._r
    def test_stop_status_only(self):
        o = Organism(self.d); os.makedirs(os.path.dirname(self.p.stop)); open(self.p.stop, "w").write("1")
        t0 = now(); self.assertEqual(o.on_tick(), {"skipped": "STOP"}); self.assertLess(now() - t0, 1.0)
        self.assertEqual(o.on_turn_start("t1", expected={"len": 5}), {"skipped": "STOP"}); o.on_turn_end("t1", {"len": 5}); o.on_sleep()
        self.assertEqual(sorted(os.listdir(self.p.org)), ["status.json"])
        self.assertEqual(json.load(open(self.p.o("status.json")))["state"], "stopped_by_STOP")
        os.remove(self.p.stop); o.on_tick(); self.assertIn("axes.jsonl", os.listdir(self.p.org))
    def test_diagnose_default_no_effects_no_bus(self):
        o = Organism(self.d); self.assertEqual(mode(self.p), "diagnose"); o.on_tick()
        fs = os.listdir(self.p.org)
        for f in ("effects.json", "identity_thread.md", "bus_out.jsonl"): self.assertNotIn(f, fs)
        self.assertIn("identity_thread.preview.md", fs)
        open(self.p.o("MODE"), "w").write("apply"); o.on_tick(); fs = os.listdir(self.p.org)
        for f in ("effects.json", "identity_thread.md", "bus_out.jsonl"): self.assertIn(f, fs)
        ops = {json.loads(l)["op"] for l in open(self.p.o("bus_out.jsonl"))}; self.assertTrue(ops <= set(range(1, 12)))   # only existing opcodes
    def test_bad_mode_falls_back(self):
        open(self.p.o("MODE"), "w").write("yolo"); self.assertEqual(mode(self.p), "diagnose")

class TestEfferent(Base):
    def test_error_reflect_scar_quarantine(self):
        nc = N.Neurochem(self.p); e = Efferent(self.p)
        self.assertEqual(e.observe("zz", {"len": 1})["why"], "no_expect_receipt")
        e.expect("a", "reply", {"len": 100, "ok": True}); r = e.observe("a", {"len": 10, "ok": False}, nc)
        self.assertGreaterEqual(r["error"], 0.35); self.assertTrue(r["reflect"]); self.assertIsNone(r["scar"]); self.assertGreater(nc.ne_kick, 0)
        self.assertTrue(os.path.exists(self.p.o("reflect_flag.json")))
        e.expect("b", "reply", {"len": 100, "ok": True}); r = e.observe("b", {"len": 5, "ok": False}, nc)
        self.assertIsNotNone(r["scar"]); self.assertEqual(r["scar"]["status"], "quarantine"); self.assertFalse(os.path.exists(self.p.o("scar_ledger.jsonl")))
        with self.assertRaises(ValueError): e.promote(r["scar"]["id"], "")
        self.assertEqual(e.promote(r["scar"]["id"], "check:rcpt1")["status"], "promoted"); self.assertTrue(os.path.exists(self.p.o("scar_ledger.jsonl")))
    def test_small_error_no_flag(self):
        e = Efferent(self.p); e.expect("a", "k", {"len": 100}); self.assertFalse(e.observe("a", {"len": 98})["reflect"])
    def test_pymdp_honest(self):
        self.assertIn(pymdp_adapter()["status"], ("not_available", "available"))

class TestChrono(Base):
    def test_phases_msk(self):
        t = lambda h: time.mktime(time.strptime(f"2026-12-18 {h:02d}:00", "%Y-%m-%d %H:%M")) - time.mktime(time.gmtime(0)) * 0
        import calendar
        g = lambda h_msk: calendar.timegm((2026, 12, 18, h_msk - 3, 0, 0))
        self.assertEqual(msk_phase(g(3)), "ночь_сон"); self.assertEqual(msk_phase(g(7)), "утро"); self.assertEqual(msk_phase(g(14)), "день")
        self.assertEqual(msk_phase(g(20)), "вечер"); self.assertEqual(msk_phase(g(1)), "ночь")
    def test_gestalts(self):
        g = C.Gestalts(self.p)
        with self.assertRaises(ValueError): g.add("promise", "x", "")
        i = g.add("promise", "обещал вернуться к X", "ep1"); t0 = g.open_items(now())[0]["tension"]
        t1 = g.open_items(now() + 86400)[0]["tension"]; self.assertGreater(t1, t0); self.assertLessEqual(t1, 0.5)
        g.close(i, "rcpt"); self.assertEqual(g.open_items(), [])
    def test_pulse_density(self):
        o = Organism(self.d); o.on_turn_start("t1"); time.sleep(0.01)
        self.assertIsNotNone(C.pulse(self.p)["since_owner_s"]); self.assertEqual(C.density(self.p, None)["per_hour"], None)

class TestGateAndBus(Base):
    def test_gate_default_off(self):
        g = CV.Gate(self.p); self.assertFalse(g.state()["applied"])
        self.assertEqual(g.request(0.3)["reason"], "no_owner_approval"); self.assertFalse(g.request(0.9)["allowed"])
        self.assertFalse(g.mark_applied(0.3)["applied"] if "applied" in g.mark_applied(0.3) else False)
        atomic_write(self.p.o("controlvec_owner_approval.json"), json.dumps({"approved": True, "owner_word": "да"}))
        self.assertEqual(g.request(0.3)["reason"], "no_tests_receipt")
        atomic_write(self.p.o("controlvec_tests_passed.json"), json.dumps({"passed": True, "receipt": "r"}))
        self.assertTrue(g.request(0.3)["allowed"]); self.assertTrue(g.mark_applied(0.3)["applied"]); self.assertFalse(g.rollback()["applied"])
    def test_bus_records(self):
        r = bus.ev_axes(self.p, dict(N.BASE)); self.assertEqual(r["body"]["name"], "soul.axes"); self.assertIn("dg", r); self.assertEqual(r["v"], 1)
        bad = bus.ev_axes(self.p, {**N.BASE, "DA": 1.5}); self.assertEqual(bad["op"], 11)
        self.assertEqual(bus.mem_chapter(self.p, {"day": "d", "summary": "s", "refs": [{"id": "r"}]})["body"]["tier"], 2)
        self.assertIsNotNone(bus.prefix_thread(self.p, "t")); self.assertIsNone(bus.prefix_thread(self.p, "t"))   # once/day
    def test_no_lm_or_heavy_imports(self):
        for f in os.listdir(os.path.join(os.path.dirname(__file__), "..", "nox_organism_core")):
            if f.endswith(".py"):
                s = open(os.path.join(os.path.dirname(__file__), "..", "nox_organism_core", f)).read()
                self.assertNotRegex(s, r"role_call|torch|transformers|llama_cpp|bonds/")
if __name__ == "__main__": unittest.main()
