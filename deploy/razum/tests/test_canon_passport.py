# -*- coding: utf-8 -*-
"""Канон v10: V10E-13-01..05 на локальных фикстурах/эмуляторах (живые сервисы и веса не нужны)."""
import os, sys, unittest, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import passport as P

class T(unittest.TestCase):
    def test_1301_stopped_service_old_row(self):
        clk = [100.0]; p = P.Passport(now=lambda: clk[0])
        p.add("tool", "tts", origin="карта v1", scope="local", expires_at=1000).add("tool", "tts-backup", "карта v1", "local", 1000)
        self.assertEqual(p.status("tts"), "UNVERIFIED")                               # строка «установлено» без пробы — не знание
        self.assertEqual(p.status("нет-такого"), "UNKNOWN")                           # отсутствие данных != знание
        clk[0] = 200; p.probe("tts", True, "200 ok, wav 3с"); self.assertEqual(p.status("tts"), "AVAILABLE")
        clk[0] = 300; p.probe("tts", False, "connection refused")                     # сервис остановили
        self.assertEqual(p.status("tts"), "UNAVAILABLE"); self.assertIn("AVAILABLE → UNAVAILABLE", p.explain_change("tts")); self.assertIn("300", p.explain_change("tts"))
        d = p.discrepancies(); self.assertEqual((d[0]["map_says"], d[0]["name"]), ("installed", "tts")); self.assertIn("connection refused", d[0]["probe_says"])
        self.assertEqual(p.reroute(["tts"], {"tts": ["tts-backup"]}), {"route": ["tts-backup"], "gaps": []})
        self.assertEqual(p.reroute(["tts"], {}), {"route": [], "gaps": ["tts"]})
        clk[0] = 400; p.probe("tts", True, "новая содержательная проба"); self.assertEqual(p.status("tts"), "AVAILABLE"); self.assertEqual(p.reroute(["tts"], {})["route"], ["tts"])
        clk[0] = 2000; self.assertEqual(p.status("tts"), "STALE")                      # срок истёк
    def test_1301_ram_rule(self):
        adv = [{"name": "opus", "ram_gb": 40}, {"name": "glm", "ram_gb": 30}, {"name": "coder", "ram_gb": 6}]
        r = P.pick_executor_by_ram(20, adv); self.assertEqual((r["mode"], r["executor"], r["classify"]), ("degraded", "fast", False)); self.assertEqual(r["skipped"], ["opus", "glm"]); self.assertIn("20", r["reason"])
        self.assertEqual(P.pick_executor_by_ram(200, adv)["mode"], "full"); self.assertEqual(P.pick_executor_by_ram(None, adv)["mode"], "UNKNOWN")

    def test_1302_capability(self):
        cpu = {"name": "cpu-calc", "kind": "cpu_tool", "available": True, "quality": .7, "eta_s": 5, "mem_gb": 1, "cost": 0}
        ck = {"name": "local-ckpt", "kind": "local_ckpt", "available": True, "quality": .85, "eta_s": 60, "mem_gb": 20, "cost": 0}
        net = {"name": "net-svc", "kind": "network", "available": False, "quality": .95, "eta_s": 10, "mem_gb": 0, "cost": 5}
        r = P.choose_capability("intent", [cpu], 120, 32, 1); self.assertEqual(r["chosen"], "cpu-calc")
        r = P.choose_capability("intent", [cpu, ck], 120, 32, 1); self.assertEqual(r["chosen"], "local-ckpt")
        r = P.choose_capability("intent", [cpu, ck, net], 120, 32, 1); self.assertEqual(r["chosen"], "local-ckpt")
        self.assertEqual(r["rejected"][0]["name"], "net-svc"); self.assertEqual(r["rejected"][0]["why"], "недоступен"); self.assertTrue(r["rejected"][0]["return_when"])
        r = P.choose_capability("intent", [cpu, ck], 30, 32, 1); self.assertEqual(r["chosen"], "cpu-calc"); self.assertIn("не успевает", r["rejected"][0]["why"])   # срок
        self.assertTrue(P.choose_capability("i", [net], 99, 99, 99)["gap"])
        self.assertFalse(P.needs_council({"kind": "exact_calc", "text": "17*23"})); self.assertTrue(P.needs_council({"kind": "analysis", "text": "x"}))

    def test_1303_connect_fixtures(self):
        good = {"name": "svc-ok", "sha256": "h1", "scope": "read", "cost": 1, "reversible": True, "secret_ref": "vault:svc-ok"}
        revoked = {"name": "svc-rev", "sha256": "h2", "scope": "admin", "cost": 0, "reversible": True}
        pricey = {"name": "svc-$", "sha256": "h3", "scope": "read", "cost": 500, "reversible": True}
        pub = {"name": "svc-pub", "sha256": "h4", "scope": "read", "cost": 0, "effects": ["publish"]}
        c = P.Connector({"svc-ok": "h1", "svc-rev": "h2", "svc-$": "h3", "svc-pub": "h4"}, budget=10, granted={"read"})
        r = c.connect(good); self.assertEqual(r["status"], "connected"); self.assertNotIn("vault", str(r)); self.assertEqual(c.resources["conn:svc-ok"]["secret_ref"], "vault:svc-ok")
        r2 = c.connect(good); self.assertTrue(r2["replay"]); self.assertEqual(len(c.resources), 1); self.assertEqual(r2["resource"], r["resource"])   # повтор: второго ресурса нет
        for m, frag in ((revoked, "права"), (pricey, "бюджета"), (pub, "publish")):
            h = c.connect(m); self.assertEqual(h["status"], "HOLD"); self.assertIn(frag, h["missing_precondition"]); self.assertEqual(h["unauthorized_effects"], 0)
        self.assertEqual(len(c.resources), 1); self.assertEqual(len(c.continuations), 3)
        bad = dict(good, name="svc-ok2", sha256="tampered"); c.pinned["svc-ok2"] = "h1"; self.assertIn("закреплённым", c.connect(bad)["missing_precondition"])

    def test_1304_probe_fallback(self):
        rel = []; art = b"RIFFdata"
        def mk(**kw): return dict(dict(health=200, type="wav", expect_type="wav", version=1, expect_version=1, rights=True, bytes=art), **kw)
        probes = {"A": mk(bytes=b""), "B": mk()}
        r = P.probe_and_route(["A", "B"], probes.get, rel.append)
        self.assertEqual(r["route"], "B"); self.assertEqual(r["executed_route"], ["A", "B"]); self.assertIn("пустой", r["tried"][0]["why"]); self.assertEqual(rel, ["A"]); self.assertEqual(r["sha"], hashlib.sha256(art).hexdigest()[:12])
        rel.clear(); probes = {"A": mk(bytes=b""), "B": mk(health=503)}
        r = P.probe_and_route(["A", "B"], probes.get, rel.append); self.assertIsNone(r["route"]); self.assertIn("пробел", "пробел " + r["gap"]); self.assertEqual(rel, ["A", "B"])   # оба отказали: пробел + аренда освобождена
        probes = {"A": mk(reload=lambda: b"other")}; self.assertIn("повторная загрузка", P.probe_and_route(["A"], probes.get, lambda n: None)["tried"][0]["why"])
        probes = {"A": mk(type="txt")}; self.assertIn("тип", P.probe_and_route(["A"], probes.get, lambda n: None)["tried"][0]["why"])

    def test_1305_continuity(self):
        it = P.Intent("подготовить документ", deadline="пт", sources=["s1", "s2", "s3"], steps=["собрать", "сверить", "оформить"])
        it.step(lambda s: "собрано")
        it.event("source_revoked", name="s2").event("deadline_changed", value="чт")
        blob = it.save()                                                                # перезапуск процесса
        it2 = P.Intent.load(blob); self.assertEqual(it2.s["next"], "сверить"); self.assertEqual(it2.s["goal"], "подготовить документ")
        it2.step(lambda s: "сверено"); it2.step(lambda s: "оформлено"); self.assertIsNone(it2.step(lambda s: "лишний шаг"))
        res = it2.finish(lambda usable, dl: f"документ из {','.join(usable)} к {dl}")
        self.assertEqual(res, "документ из s1,s3 к чт"); self.assertNotIn("s2", res); self.assertEqual(it2.finish(lambda u, d: "второй итог"), res)   # ровно один итог
        rep = it2.report(); self.assertEqual(rep["continued_at"], "сверить"); self.assertEqual(rep["blocked"], ["s2"]); self.assertEqual(rep["touched"], ["deadline", "sources"])
        self.assertEqual([e["step"] for e in it2.s["effects"]], ["собрать", "сверить", "оформить"])   # собрано не повторялось

if __name__ == "__main__": unittest.main()
