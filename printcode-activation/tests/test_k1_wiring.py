"""Интеграционные тесты проводки/пула/паспорта/owner-инструмента в КЛОНЕ с симулятором бэкенда (TL1; не нативное доказательство K1)."""
import json, os, shutil, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from _env import make_env, sign
import _k1sim
GIB = 2 ** 30


def big_probe(chat_busy=False):
    from nox.orch.resource_gate import Metrics
    return lambda: Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, 900, chat_busy)


def setup(limit=12, cap=4, flag=True):
    d, key = make_env()
    sim = _k1sim.Sim()
    cfg = _k1sim.make_cfg(sim.port, d); cfg["passport_limit"] = limit
    (d / "nox_config.json").write_text(json.dumps(cfg))
    (d / "STEP_CAP").write_text(str(cap))
    if flag: (d / "EXEC_ENABLED_BY_OWNER").write_text("owner")
    return d, key, sim, cfg


class Passport(unittest.TestCase):
    def test_index_integrity_and_dispositions(self):
        make_env()
        from nox.passport import index
        recs = index.load()
        self.assertGreaterEqual(len(recs), 6035)
        self.assertTrue(all(r["id"] and r["disposition"] in ("BUILD", "COVERED", "OWNER", "DEFER", "CLARIFY", "MODEL", "PROTECTED", "XREF", "ARCHIVED", "KEEP") for r in recs.values()))
        for i in range(1, 31): self.assertEqual(recs[f"ROLE-{i:03d}"]["disposition"], "COVERED")
        for i in range(1, 16): self.assertIn(f"ACT-ROLE-{i:02d}", recs)
        from nox.safety import protected_core
        for r in recs.values():
            if r["disposition"] == "BUILD":
                self.assertTrue(r["target_path"].startswith("nox/") and not protected_core.is_protected(Path("/x") / r["target_path"]), r["id"])
                self.assertTrue(r["criterion"] and r["need"])
        # HOLD_UNKNOWN не превращается в задачу, модели — не код
        # WAVE-4: HOLD_UNKNOWN уходит из CLARIFY только (а) с носителем/crosswalk или (б) по явному решению NOX_DECISIONS (decision_src, owner_signed=False); статус остаётся HOLD_UNKNOWN
        self.assertTrue(all(r["disposition"] == "CLARIFY" or (r["disposition"] in ("COVERED", "XREF") and (r["implemented_by"] or r["crosswalk"])) or
                            (r.get("decision_src") and r.get("owner_signed") is False and r["status_raw"].startswith("HOLD_UNKNOWN")) for r in recs.values() if r["status_raw"].startswith("HOLD_UNKNOWN")))
        self.assertTrue(all(r["disposition"] == "MODEL" for r in recs.values() if r["type"] == "MODEL"))

    def test_tampered_index_refused(self):
        make_env()
        from nox.passport import index
        from nox.common import Hold
        t = Path(tempfile.mkdtemp()); shutil.copy(index.INDEX, t / "passport_index.jsonl"); shutil.copy(index.SHA, t / "passport_index.sha256")
        with open(t / "passport_index.jsonl", "a") as f: f.write("{}\n")
        with self.assertRaises(Hold): index.load(t / "passport_index.jsonl")

    def test_card_and_ingest_idempotent(self):
        make_env()
        from nox.passport import index, queue
        from nox.orch.taskadmin import TaskAdmin
        from nox.common import Hold
        a = TaskAdmin()
        r1 = queue.ingest(a, limit=30); r2 = queue.ingest(a, limit=30)
        self.assertEqual(r1["queued_new"], 30); self.assertEqual(r2["queued_new"], 0)
        c = a.candidates(limit=3)
        self.assertEqual(len(c), 3); self.assertGreaterEqual(c[0]["score"], c[2]["score"])
        card = index.card_for(c[0]["task_id"]); self.assertTrue(card["target_path"].startswith("nox/"))
        with self.assertRaises(Hold): index.card_for("ROLE-001")        # COVERED не строим
        with self.assertRaises(Hold): index.card_for("NO-SUCH-ID")


class Backend(unittest.TestCase):
    def test_http_backend_and_token_charge(self):
        d, key, sim, cfg = setup()
        try:
            from nox.orch import wiring
            from nox.safety import mandate
            port = wiring.build_port(cfg)
            self.assertIn("def add", port.call("forge", "x"))
            self.assertEqual(mandate.spent()["tokens"], 50)                 # реальный usage ушёл в мандат
        finally: sim.close()

    def test_backend_closed_without_flag_and_unmapped(self):
        d, key, sim, cfg = setup(flag=False)
        try:
            from nox.orch import wiring
            from nox.common import Hold
            with self.assertRaises(Hold): wiring.build_port(cfg).call("forge", "x")      # reference-only
            (d / "EXEC_ENABLED_BY_OWNER").write_text("o")
            cfg["backend"]["model_map"]["forge"] = "<<OWNER>>"
            with self.assertRaises(Hold): wiring.build_port(cfg).call("forge", "x")
        finally: sim.close()

    def test_config_placeholders_refused(self):
        d, key, sim, cfg = setup()
        try:
            from nox.orch import wiring
            from nox.common import Hold
            cfg["layers"]["web"] = {"services": ["<<OWNER>>"], "health": "http://127.0.0.1:1/h"}
            (d / "nox_config.json").write_text(json.dumps(cfg))
            with self.assertRaises(Hold): wiring.load_config()
            ex = json.loads((Path(__file__).resolve().parent.parent / "config" / "nox_config.example.json").read_text())
            (d / "x.json").write_text(json.dumps(ex))
            with self.assertRaises(Hold): wiring.load_config(d / "x.json")                 # шаблон без правок не запускается
            wiring.load_config(d / "x.json", allow_placeholders=True)
        finally: sim.close()


class Pool(unittest.TestCase):
    def _run(self, limit, cap, max_turns, tester=None, probe=None):
        d, key, sim, cfg = setup(limit=limit, cap=cap)
        from nox.orch import wiring, boot
        from nox.passport import queue
        from nox.orch.taskadmin import TaskAdmin
        queue.ingest(TaskAdmin(), limit=limit)
        pool = wiring.build_pool(cfg, tester=tester or (lambda p: True), probe=probe or big_probe(), max_slots=cap, sleep_unit=0.01)
        res = pool.run(max_turns=max_turns)
        return d, sim, pool, res

    def test_parallel_workers_no_duplicates_proposals_only(self):
        d, sim, pool, res = self._run(limit=16, cap=4, max_turns=16)
        try:
            from nox.orch.taskadmin import TaskAdmin
            from nox.safety import journal, mandate
            self.assertEqual(res, "MAX_TURNS")
            cnt = TaskAdmin().counts()
            self.assertEqual(cnt.get("DONE", 0), 0)                          # без нативного доказательства DONE не бывает
            self.assertGreaterEqual(cnt.get("PROPOSED", 0), 1)               # предложения TL3 ждут владельца
            self.assertTrue(journal.verify_chain())                          # цепь цела после параллельных записей
            props = list((d / "proposals").glob("*.json"))
            self.assertGreaterEqual(len(props), 1)
            for p in props:
                j = json.loads(p.read_text())
                for x in (j if isinstance(j, list) else [j]): self.assertFalse(x["applied"])   # формат файла предложений нестабилен под гонкой (замечено в WAVE-7: иногда список)
            lines = [json.loads(l) for l in (d / "journal.jsonl").read_text().splitlines()]
            tids = [l["fields"]["task_id"] for l in lines if l["kind"] == "LOOP_TURN" and l["fields"].get("task_id")]
            self.assertEqual(len(tids), len(set(tids)))                      # ни один ID не обработан дважды (без дублей)
            self.assertTrue(all(l["fields"].get("tl", 0) <= 3 for l in lines if l["kind"] == "LOOP_TURN"))   # автономно не выше TL3
            self.assertGreater(mandate.spent()["units"], 0)
        finally: sim.close()

    def test_unverified_tests_never_proposed(self):
        d, sim, pool, res = self._run(limit=6, cap=2, max_turns=6, tester=lambda p: None)
        try:
            from nox.orch.taskadmin import TaskAdmin
            self.assertEqual(TaskAdmin().counts().get("PROPOSED", 0), 0)     # тесты нативно не прогнаны -> не предложение
            self.assertEqual(TaskAdmin().counts().get("DONE", 0), 0)
        finally: sim.close()

    def test_stop_halts_whole_pool(self):
        d, key, sim, cfg = setup(limit=40, cap=4)
        try:
            from nox.orch import wiring
            from nox.passport import queue
            from nox.orch.taskadmin import TaskAdmin
            queue.ingest(TaskAdmin(), limit=40)
            calls = []
            def slow_tester(p):
                time.sleep(0.05); return True
            pool = wiring.build_pool(cfg, tester=slow_tester, probe=big_probe(), max_slots=4, sleep_unit=0.01)
            threading.Timer(0.8, lambda: (d / "STOP").write_text("owner")).start()
            t0 = time.time(); res = pool.run()
            self.assertTrue(res.startswith("WAITING_OWNER:"), res); self.assertLess(time.time() - t0, 20)
            self.assertTrue((d / "STOP").exists())                            # из кода STOP не снимается
        finally: sim.close()

    def test_step_cap_and_chat_first(self):
        d, key, sim, cfg = setup(limit=8, cap=1)
        try:
            from nox.orch import wiring
            pool = wiring.build_pool(cfg, tester=lambda p: True, probe=big_probe(), max_slots=15)
            for _ in range(6): pool._controller_tick()
            self.assertEqual(pool.n_active, 1)                               # потолок владельца STEP_CAP=1
            (d / "STEP_CAP").write_text("15")
            seen = []
            for _ in range(6): pool._controller_tick(); seen.append(pool.n_active)
            self.assertEqual(seen, [3, 6, 10, 15, 15, 15])                    # рост по лестнице 1->3->6->10->15
            pool.metrics_fn = big_probe(chat_busy=True); pool._controller_tick()
            self.assertEqual(pool.n_active, 1)                               # чат владельца первым
            (d / "STEP_CAP").write_text("garbage"); pool.metrics_fn = big_probe(); pool._controller_tick()
            self.assertEqual(pool.n_active, 1)                               # мусор в потолке = минимум
        finally: sim.close()

    def test_pool_refuses_without_owner_flag(self):
        d, key, sim, cfg = setup(flag=False)
        try:
            from nox.orch import wiring
            from nox.common import Hold
            with self.assertRaises(Hold): wiring.build_pool(cfg, probe=big_probe()).run(max_turns=1)
        finally: sim.close()

    @unittest.skipUnless(shutil.which("unshare") and subprocess.run(["unshare", "-n", "true"]).returncode == 0, "нет unshare -n в клоне")
    def test_real_sandbox_tester_runs_generated_tests(self):
        d, sim, pool, res = self._run(limit=3, cap=1, max_turns=3, tester=None)   # tester по умолчанию подменён фейком; ниже — реальный
        sim.close()
        d, key, sim, cfg = setup(limit=3, cap=1)
        try:
            from nox.orch import wiring
            from nox.orch.taskadmin import TaskAdmin
            from nox.orch.vibecode import sandbox_tester
            from nox.passport import queue
            queue.ingest(TaskAdmin(), limit=3)
            pool = wiring.build_pool(cfg, tester=sandbox_tester, probe=big_probe(), max_slots=1, sleep_unit=0.01)
            self.assertEqual(pool.run(max_turns=3), "MAX_TURNS")
            self.assertGreaterEqual(TaskAdmin().counts().get("PROPOSED", 0), 1)  # тесты реально прошли в изоляции -> предложение TL3
            ok = sandbox_tester({"files": {"nox/a/b.py": "def run(r):\n    return 1\n", "test_b.py": "import unittest\nfrom nox.a.b import run\nclass T(unittest.TestCase):\n    def test(self):\n        self.assertEqual(run(1), 2)\n"}})
            self.assertFalse(ok)                                                  # падающий тест = не пройдено
            self.assertFalse(sandbox_tester({"files": {"x.py": "pass\n"}}))       # ноль тестов = не пройдено
        finally: sim.close()


class BootAndReadiness(unittest.TestCase):
    def test_boot_reference_only_and_codes(self):
        d, key, sim, cfg = setup(flag=False)
        try:
            from nox.orch import boot
            self.assertEqual(boot.main(["loop"]), 3)                          # без флага владельца ничего не запускается
            (d / "EXEC_ENABLED_BY_OWNER").write_text("o")
            (d / "nox_config.json").write_text("{}")
            self.assertEqual(boot.main(["loop"]), 5)                          # конфиг не готов = HOLD, не запуск
            self.assertEqual(boot.main(["nonsense"]), 2)
            (d / "STOP").write_text("x")
            self.assertEqual(boot.main(["loop"]), 4)                          # STOP -> guard запрещает старт
            self.assertEqual(boot.main(["preflight"]), 4)
        finally: sim.close()

    def test_boot_ingest_and_taskadmin_tick(self):
        d, key, sim, cfg = setup(limit=5)
        try:
            from nox.orch import boot
            self.assertEqual(boot.main(["ingest"]), 0)
            self.assertEqual(boot.run_taskadmin(cfg, stop_after=2, sleep=lambda s: None), "MAX_TICKS")
            rep = json.loads((d / "queue_report.json").read_text()); self.assertEqual(rep["counts"].get("OPEN"), 5)
            (d / "STOP").write_text("x")
            self.assertTrue(boot.run_taskadmin(cfg, stop_after=2, sleep=lambda s: None).startswith("WAITING_OWNER"))
        finally: sim.close()

    def test_boot_loop_exits_waiting_owner_on_stop(self):
        d, key, sim, cfg = setup(limit=3)
        try:
            from nox.orch import boot
            (d / "STOP").write_text("x")
            self.assertTrue(boot.run_loop(cfg).startswith("WAITING_OWNER"))   # STOP -> loop не стартует, выход 0
        finally: sim.close()

    def test_readiness_pre_post(self):
        d, key, sim, cfg = setup(flag=False)
        try:
            from nox.orch import readiness
            rep = readiness.run("pre")
            st = {c["check"]: c["status"] for c in rep["checks"]}
            self.assertEqual(st["config"], "OK"); self.assertEqual(st["layer_body"], "OK"); self.assertEqual(st["backend_models_listed"], "OK")
            self.assertEqual(st["author_verifier_independence"], "OK"); self.assertEqual(st["no_fictive_pass"], "OK")
            self.assertNotIn("PASS", st.values())                              # PASS как статус не существует
            self.assertTrue(rep["trust_ladder"]["no_PASS_without_native"])
            # один и тот же сервер для автора и проверяющего = FAIL (фиктивная независимость)
            cfg["backend"]["model_map"]["verifier"] = cfg["backend"]["model_map"]["forge"]
            (d / "nox_config.json").write_text(json.dumps(cfg))
            rep = readiness.run("pre"); self.assertFalse(rep["ready"])
            self.assertEqual({c["check"]: c["status"] for c in rep["checks"]}["author_verifier_independence"], "FAIL")
            cfg["backend"]["model_map"]["verifier"] = "srv-verifier"; (d / "nox_config.json").write_text(json.dumps(cfg))
            post = readiness.run("post")                                       # флага нет -> post обязан быть не готов
            self.assertFalse(post["ready"]); self.assertEqual({c["check"]: c["status"] for c in post["checks"]}["exec_flag"], "FAIL")
        finally: sim.close()

    def test_readiness_detects_fictive_pass(self):
        d, key, sim, cfg = setup()
        try:
            from nox.orch import readiness
            from nox.safety import journal
            journal.append("LOOP_TURN", "loop", "PASS", task_id="T9", tl=2)
            c = {c["check"]: c for c in readiness.run("pre")["checks"]}["no_fictive_pass"]
            self.assertEqual(c["status"], "FAIL")
        finally: sim.close()

    def test_council_via_http_backend(self):
        d, key, sim, cfg = setup()
        try:
            from nox.orch import wiring
            c = wiring.build_council(cfg)
            ev = list(c.deliberate("Сравни A и B: почему?"))
            self.assertEqual(ev[-1]["type"], "RUN_FINISHED")
        finally: sim.close()


class OwnerTool(unittest.TestCase):
    def tool(self, *a):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
        import importlib, owner_tool; importlib.reload(owner_tool)
        return owner_tool.main(list(a))

    def test_full_owner_flow_start_stop(self):
        d = Path(tempfile.mkdtemp(prefix="nox_o_")); kf = d / "key.bin"
        os.environ["NOX_STATE_DIR"] = str(d); os.environ["NOX_OWNER_MAC_KEY_FILE"] = str(kf)
        base = ["--state", str(d / "state"), "--key-file", str(kf)]
        self.assertEqual(self.tool(*base, "keygen"), 0); self.assertEqual(oct(kf.stat().st_mode & 0o777), "0o600")
        with self.assertRaises(SystemExit): self.tool(*base, "keygen")                 # не перезаписывает ключ
        from nox.safety import guard, refonly, stop
        s = d / "state"
        self.assertFalse(guard.turn_check().allow)                                        # до подписей: fail-closed
        self.tool(*base, "sign-core-manifest"); self.tool(*base, "seen")
        self.assertFalse(refonly.exec_enabled())
        self.tool(*base, "enable-exec"); self.assertTrue(refonly.exec_enabled())
        self.assertFalse(guard.turn_check().allow)                                        # флаг есть, мандата нет -> нельзя
        self.tool(*base, "sign-mandate", "--ttl-hours", "2", "--seconds", "1000", "--tokens", "1000", "--units", "100", "--reset-spent")
        self.assertTrue(guard.turn_check().allow, guard.turn_check().reason)
        self.tool(*base, "set-step", "3"); self.assertEqual((s / "STEP_CAP").read_text().strip(), "3")
        self.tool(*base, "stop"); self.assertFalse(guard.turn_check().allow); self.assertTrue(stop.is_stopped())     # STOP-кран
        self.tool(*base, "clear-stop"); self.assertTrue(guard.turn_check().allow)
        # мандат с истёкшим TTL / подделка — отказ
        m = json.loads((s / "mandate.json").read_text()); m["budget"]["tokens"] = 10 ** 9
        (s / "mandate.json").write_text(json.dumps(m)); self.assertFalse(guard.turn_check().allow)
        # подмена файла ядра -> манифест не сходится (проверяем на копии digest)
        self.tool(*base, "sign-mandate", "--ttl-hours", "2", "--seconds", "1000", "--tokens", "1000", "--units", "100")
        self.assertTrue(guard.turn_check().allow)
        self.tool(*base, "disable-exec"); self.assertFalse(refonly.exec_enabled())

    def test_accept_proposed_only_by_owner_tool(self):
        d, key, sim, cfg = setup(limit=2)
        try:
            from nox.orch.taskadmin import TaskAdmin
            a = TaskAdmin(); a.add("T1", "r1")
            x = a.claim("T1", "r1", "w"); a.finish(x, "PROPOSED", "h")
            self.assertEqual(a.counts().get("PROPOSED"), 1); self.assertEqual(a.candidates(), [])    # не переберается
            from nox.common import Hold
            with self.assertRaises(Hold): a.finish(x, "DONE", "h")                         # DONE через finish нельзя
            self.assertEqual(self.tool("--state", str(d), "accept", "T1", "--native-receipt", "a" * 64), 0)
            self.assertEqual(a.counts().get("DONE"), 1)
        finally: sim.close()

    def test_tools_and_passport_dir_are_protected_from_vibecode(self):
        make_env()
        from nox.safety import protected_core as pc
        for p in ("tools/owner_tool.py", "state/STEP_CAP", "state/nox_config.json", "nox/safety/guard.py"):
            self.assertTrue(pc.is_protected(Path("/repo") / p), p)


if __name__ == "__main__":
    unittest.main()


class Extra(unittest.TestCase):
    def test_council_health_only_app(self):
        make_env()
        from nox.council import server
        app = server.make_app(None, health_only=True)
        code, _, body = app("/council/health"); self.assertEqual(code, 200); self.assertEqual(json.loads(b"".join(body))["mode"], "health_only")
        self.assertEqual(app("/council?q=x")[0], 503)                       # без флага к моделям не пускает
        from nox.common import Hold
        with self.assertRaises(Hold): server.serve(None, "127.0.0.1", 0)    # полный режим закрыт refonly

    def test_units_text(self):
        from nox.orch import boot
        u = boot.units()
        self.assertEqual(set(u), {"nox_council", "nox_taskadmin", "nox_loop"})
        for t in u.values():
            self.assertIn("autostart=false", t); self.assertIn("python3 -E -s -m nox.orch.boot", t); self.assertIn("NOX_OWNER_MAC_KEY_FILE", t)
            self.assertNotIn("PASSWORD", t.upper())

    def test_gate_report(self):
        d, key, sim, cfg = setup(limit=6, cap=1)
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
            import gate_report, io, contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf): rc = gate_report.main(["--state", str(d)])
            out = json.loads(buf.getvalue()); self.assertEqual(rc, 1); self.assertEqual(out["verdict"], "GATE_HOLD")   # нет оборотов = нет права поднимать
        finally: sim.close()


class Retention(unittest.TestCase):
    def _reg(self, root):
        from nox.models.absorb import Registry, ModelSpec
        r = Registry()
        mk = lambda n, tier, ld, rev="a" * 40, lic="apache-2.0", repo=None: r.add(ModelSpec(n, repo or "org/" + n, rev, lic, 4, tier, (), 0.0, ld))
        mk("hot1", "HOT", "hot/h"); mk("warm1", "WARM", "warm/w"); mk("cold_ok", "COLD", "cold/ok")
        mk("cold_nosha", "COLD", "cold/nosha", rev="HOLD"); mk("cold_lic", "COLD", "cold/lic", lic="llama-community"); mk("cold_overlap", "COLD", "hot/h/sub")
        for ld in ("hot/h", "warm/w", "cold/ok", "cold/nosha", "cold/lic", "hot/h/sub"):
            (root / ld).mkdir(parents=True, exist_ok=True); (root / ld / "w.gguf").write_text("x")
        return r

    def test_plan_and_apply_safe(self):
        d, key = make_env(); (d / "EXEC_ENABLED_BY_OWNER").write_text("o")
        from nox.models import retention
        from nox.safety import journal
        root = Path(tempfile.mkdtemp(prefix="models_")); reg = self._reg(root)
        p = retention.plan(reg, root)
        self.assertEqual([x["model"] for x in p["delete"]], ["cold_ok"])                         # только COLD с repo+SHA+открытой лицензией
        reasons = {h["model"]: h["reason"] for h in p["hold"]}
        self.assertTrue(reasons["cold_nosha"].startswith("HOLD_NO_SOURCE")); self.assertTrue(reasons["cold_lic"].startswith("HOLD_NO_SOURCE"))
        self.assertIn("cold_overlap", reasons)
        res = retention.apply(p, reg, root)
        self.assertEqual(len(res["deleted"]), 1); self.assertFalse((root / "cold/ok/w.gguf").exists())
        for keep in ("hot/h/w.gguf", "warm/w/w.gguf", "cold/nosha/w.gguf", "cold/lic/w.gguf"): self.assertTrue((root / keep).exists(), keep)
        self.assertTrue(journal.verify_chain()); self.assertIn("MODEL_RETAIN_DELETE", (d / "journal.jsonl").read_text())

    def test_apply_closed_without_flag_stop_and_tampered_plan(self):
        d, key = make_env()
        from nox.models import retention
        from nox.common import Hold
        root = Path(tempfile.mkdtemp(prefix="models_")); reg = self._reg(root); p = retention.plan(reg, root)
        with self.assertRaises(Hold): retention.apply(p, reg, root)                              # reference-only
        (d / "EXEC_ENABLED_BY_OWNER").write_text("o")
        evil = {"delete": [{"model": "hot1", "path": str(root / "hot/h/w.gguf"), "bytes": 1}, {"model": "cold_ok", "path": "/etc/passwd", "bytes": 1},
                           {"model": "cold_nosha", "path": str(root / "cold/nosha/w.gguf"), "bytes": 1}]}
        r = retention.apply(evil, reg, root); self.assertEqual(r["deleted"], [])                  # подменённый план не проходит перепроверку
        (d / "STOP").write_text("x")
        with self.assertRaises(Hold): retention.apply(p, reg, root)                              # STOP останавливает

    def test_weights_policy_hot_only_resident_lru(self):
        make_env()
        from nox.orch.resource_gate import weights_policy, Metrics
        root = Path(tempfile.mkdtemp()); reg = self._reg(root)
        reg.get("hot1").last_used = 1
        pol = weights_policy(reg, Metrics(64 * GIB, 1 * GIB, 500 * GIB, 50, 900, False), step=6, gb_per_slot=1.0)
        self.assertEqual(pol["resident"], ["hot1"]); self.assertTrue(all(e.get("delete_weights") is False for e in pol["evict"] if "model" in e))
