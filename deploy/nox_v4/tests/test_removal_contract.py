import http.server, json, os, shutil, socket, sys, tempfile, threading, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import removal_contract as RC, v4common as V
FULL = lambda: (set(), dict(status="FULL", unreadable=0, seen=1))
def mkenv(opener=None, hasher=None, moved=None):
    root = tempfile.mkdtemp(); trash = tempfile.mkdtemp(); moved = moved if moved is not None else []
    def mover(p): moved.append(p); shutil.move(p, os.path.join(trash, os.path.basename(p) + "." + str(len(moved))))   # «удаление» = перенос в tmp-корзину: os.remove в тестах не вызывается
    env = RC.Env(root=root, remover=mover, opener=opener or FULL, prober=RC.http_health, hasher=hasher); env.SHM = tempfile.mkdtemp(); return env, moved
def wf(path, size=2 << 20):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(b"x" * size)
def item(i="X1", name="old", succ="new", fn="embedding", langs=("ru", "es")):
    return dict(id=i, name=name, fn=fn, langs=list(langs), cov=dict(names=[succ], ports=[]), note="t")
def mkmap(env, names):
    return [dict(name=n, path="models/%s" % n) for n in names]
def receipt(env, i="X1", succ="new", fn="embedding", langs=("ru", "es"), files=("w.gguf",)):
    sf = [dict(rel=r, size=os.stat(os.path.join(env.R, "models", succ, r)).st_size, mtime_ns=os.stat(os.path.join(env.R, "models", succ, r)).st_mtime_ns) for r in files]
    V.jsave_atomic(env.ST + "/successor_receipts.json", {i: dict(receipt_id="r1", verified_by="reviewer", successor=succ, function=fn, languages=list(langs), version="v1", real_tasks=["t1"], successor_files=sf)})
class Srv:
    def __init__(self, mode):
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(s):
                if mode == "503": s.send_response(503); s.end_headers()
                elif mode == "200": s.send_response(200); s.end_headers(); s.wfile.write(b"ok")
                elif mode == "empty": s.connection.close()
                elif mode == "hang": __import__("time").sleep(3)
            def log_message(s, *a): pass
        self.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); self.port = self.s.server_port; threading.Thread(target=self.s.serve_forever, daemon=True).start()
    def close(self): self.s.shutdown(); self.s.server_close()
class T(unittest.TestCase):
    def test_false_admit_1_503_empty_timeout_with_open_tcp(self):
        for mode, st in (("503", "UNHEALTHY"), ("empty", "EMPTY"), ("hang", "TIMEOUT"), ("200", "UP")):
            s = Srv(mode)
            try: self.assertEqual(RC.http_health(s.port, timeout=0.5)["status"], st, mode)
            finally: s.close()
        l = socket.socket(); l.bind(("127.0.0.1", 0)); l.listen(1); port = l.getsockname()[1]      # открытый TCP, никто не отвечает
        try: self.assertNotEqual(RC.http_health(port, timeout=0.3)["status"], "UP")
        finally: l.close()
    def test_false_admit_2_tokenizer_only_is_not_weights(self):
        env, _ = mkenv(); wf(env.R + "/models/new/tokenizer.model"); a = RC.artifact_set(env.R + "/models/new"); self.assertEqual(a["status"], "NO_WEIGHTS")
        wf(env.R + "/models/sh/m-00001-of-00003.gguf"); wf(env.R + "/models/sh/m-00003-of-00003.gguf"); b = RC.artifact_set(env.R + "/models/sh"); self.assertEqual(b["status"], "INCOMPLETE"); self.assertIn("[2]", b["problems"][0])
        wf(env.R + "/models/ok/m.safetensors"); open(env.R + "/models/ok/model.safetensors.index.json", "w").write(json.dumps({"weight_map": {"a": "m.safetensors", "b": "gone.safetensors"}})); self.assertEqual(RC.artifact_set(env.R + "/models/ok")["status"], "INCOMPLETE")
        wf(env.R + "/models/part/w.gguf"); wf(env.R + "/models/part/w2.gguf.incomplete", 10); self.assertEqual(RC.artifact_set(env.R + "/models/part")["status"], "INCOMPLETE")
        wf(env.R + "/models/good/w.gguf"); self.assertEqual(RC.artifact_set(env.R + "/models/good")["status"], "COMPLETE")
    def plan(self, env, names=("old", "new"), it=None):
        for n in names: wf(env.R + "/models/%s/w.gguf" % n)
        it = it or item(); return RC.build_plan(env, [it], mkmap(env, list(names)), "t")
    def test_no_receipt_blocks_even_if_port_up_and_successor_present(self):
        env, _ = mkenv(); p = self.plan(env); r = p["items"][0]; self.assertEqual(r["state"], "blocked"); self.assertTrue(any("нет квитанции" in x for x in r["reason"]))
    def test_receipt_function_language_version_and_successor_completeness(self):
        env, _ = mkenv(); self.plan(env); receipt(env); self.assertEqual(RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")["items"][0]["state"], "replacement_verified")
        receipt(env, fn="rerank"); self.assertEqual(RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")["items"][0]["state"], "blocked")
        receipt(env, langs=("ru",)); r = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")["items"][0]; self.assertTrue(any("языки" in x for x in r["reason"]))
        receipt(env); os.remove(env.R + "/models/new/w.gguf"); wf(env.R + "/models/new/tokenizer.model"); r = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")["items"][0]; self.assertTrue(any("artifact set преемника" in x for x in r["reason"]))
    def test_false_admit_3_hash_error_blocks_position(self):
        def h(p): raise OSError("io")
        env, _ = mkenv(hasher=h); self.plan(env); receipt(env); r = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")["items"][0]; self.assertEqual(r["state"], "blocked"); self.assertTrue(any("ошибка SHA" in x for x in r["reason"]))
    def test_false_admit_4_partially_busy_set_blocks_whole_position(self):
        env, moved = mkenv(); wf(env.R + "/models/old/a.gguf"); wf(env.R + "/models/old/b.gguf"); wf(env.R + "/models/new/w.gguf"); receipt(env)
        env.open_files = lambda: ({os.path.realpath(env.R + "/models/old/b.gguf")}, dict(status="FULL", unreadable=0, seen=1))
        p = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t"); self.assertEqual(p["items"][0]["state"], "blocked"); self.assertTrue(any("частично занят" in x for x in p["items"][0]["reason"]))
    def test_proc_visibility_unknown_blocks(self):
        env, _ = mkenv(opener=lambda: (set(), dict(status="PARTIAL", unreadable=3, seen=10))); self.plan(env); receipt(env); r = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")["items"][0]
        self.assertEqual(r["state"], "blocked"); self.assertTrue(any("UNKNOWN" in x for x in r["reason"]))
    def test_parent_symlink_escape_blocks(self):
        env, _ = mkenv(); outside = tempfile.mkdtemp(); wf(outside + "/victim/w.gguf"); os.makedirs(env.R + "/models", exist_ok=True); os.symlink(outside, env.R + "/models/linkdir"); wf(env.R + "/models/new/w.gguf"); receipt(env)
        mp = [dict(name="old", path="models/linkdir/victim"), dict(name="new", path="models/new")]; r = RC.build_plan(env, [item()], mp, "t")["items"][0]
        self.assertEqual(r["state"], "blocked"); self.assertEqual(r["files"], []); self.assertTrue(any("вне" in x for x in r["reason"])); self.assertTrue(os.path.exists(outside + "/victim/w.gguf"))
    def test_apply_requires_owner_consent_and_exact_plan_sha(self):
        env, moved = mkenv(); self.plan(env); receipt(env); mp = mkmap(env, ["old", "new"]); p = RC.build_plan(env, [item()], mp, "t"); self.assertFalse(RC.consent_ok(env, p))
        V.jsave_atomic(env.ST + "/owner_consent.json", {"consolidate_remove": {"approved_by": "owner", "plan_sha": "0" * 64}}); self.assertFalse(RC.consent_ok(env, p))
        V.jsave_atomic(env.ST + "/owner_consent.json", {"consolidate_remove": {"approved_by": "owner", "plan_sha": p["plan_sha"]}}); self.assertTrue(RC.consent_ok(env, p))
        for a in ([RC.Env(root=env.R)]):    # remover по умолчанию отказывает физическому удалению
            with self.assertRaises(PermissionError): a.remove("/nonexistent")
    def test_commit_exact_bytes_roles_only_for_committed_and_idempotent(self):
        env, moved = mkenv(); wf(env.R + "/models/old/a.gguf", 3 << 20); wf(env.R + "/models/old/b.gguf", 1 << 20); wf(env.R + "/models/new/w.gguf"); receipt(env); it = item()
        p = RC.build_plan(env, [it], mkmap(env, ["old", "new"]), "t"); self.assertEqual(p["items"][0]["planned_bytes"], 4 << 20)
        p = RC.apply_plan(env, p); r = p["items"][0]; self.assertEqual(r["state"], "committed"); self.assertEqual(r["freed_bytes"], 4 << 20); self.assertEqual(len(moved), 2)
        self.assertEqual(RC.disable_roles(env, ["old"]), "gpt-oss-120b,old")
        p2 = RC.build_plan(env, [it], mkmap(env, ["old", "new"]), "t"); p2 = RC.apply_plan(env, p2); self.assertEqual(len(moved), 2)    # повтор: ничего больше не трогается
    def test_partial_stops_cleanup_and_does_not_disable_role(self):
        env, moved = mkenv(); calls = []
        def flaky(p):
            calls.append(p)
            if len(calls) == 2: raise OSError("EIO")
            shutil.move(p, p + ".moved")
        env.remove = flaky; wf(env.R + "/models/old/a.gguf"); wf(env.R + "/models/old/b.gguf"); wf(env.R + "/models/old2/c.gguf"); wf(env.R + "/models/new/w.gguf")
        V.jsave_atomic(env.ST + "/successor_receipts.json", {i: dict(receipt_id="r", verified_by="v", successor="new", function="embedding", languages=["ru", "es"], version="1", real_tasks=["t"],
                          successor_files=[dict(rel="w.gguf", size=2 << 20, mtime_ns=os.stat(env.R + "/models/new/w.gguf").st_mtime_ns)]) for i in ("X1", "X2")})
        its = [item("X1", "old"), item("X2", "old2")]; p = RC.build_plan(env, its, mkmap(env, ["old", "old2", "new"]), "t"); p = RC.apply_plan(env, p)
        self.assertEqual(p["items"][0]["state"], "partial"); self.assertEqual(p["items"][1]["state"], "blocked"); self.assertTrue(any("после partial" in x for x in p["items"][1]["reason"]))
        self.assertEqual(len(calls), 2); self.assertIsNone(RC.disable_roles(env, [r["name"] for r in p["items"] if r["state"] == "committed"]))
        L = RC.report(env, p, True, True); self.assertTrue(any("полного отключения" in x for x in L)); self.assertFalse(any("УДАЛЕНО" in x for x in L))
    def test_identity_change_between_plan_and_commit_blocks_before_any_removal(self):
        env, moved = mkenv(); wf(env.R + "/models/old/a.gguf"); wf(env.R + "/models/old/b.gguf"); wf(env.R + "/models/new/w.gguf"); receipt(env); p = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "t")
        with open(env.R + "/models/old/b.gguf", "ab") as f: f.write(b"y")           # файл изменился после плана
        p = RC.apply_plan(env, p); self.assertEqual(p["items"][0]["state"], "blocked"); self.assertEqual(moved, [])
    def test_lease_single_owner(self):
        env, _ = mkenv(); a = RC.lease(env); self.assertIsNotNone(a); self.assertIsNone(RC.lease(env))
        import fcntl; fcntl.flock(a, fcntl.LOCK_UN); a.close()
    def test_cov_names_match_real_map_and_original_typos_detected(self):
        spec = __import__("importlib.util").util.spec_from_file_location("cr", os.path.join(HERE, "..", "..", "nox_consolidate_remove.py")); m = __import__("importlib.util").util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(m)
        mp = json.load(open(os.path.join(HERE, "..", "..", "model_map.json"), encoding="utf-8")); by = {e["name"]: e for e in mp}
        self.assertEqual(RC.check_cov_names(m.ITEMS, by), {})
        typo = [dict(i) for i in m.ITEMS]; typo[6] = dict(typo[6], cov=dict(names=["qwen3-4b-thinking"], ports=[8303])); self.assertEqual(RC.check_cov_names(typo, by), {typo[6]["id"]: ["qwen3-4b-thinking"]})
        self.assertTrue(all(i.get("fn") and i.get("langs") for i in m.ITEMS))
    def test_cli_apply_without_consent_refuses_and_dry_removes_nothing(self):
        env, moved = mkenv(); wf(env.R + "/models/old/a.gguf"); wf(env.R + "/models/new/w.gguf"); receipt(env); mp = [dict(name="n%d" % i, path="models/n%d" % i) for i in range(40)] + mkmap(env, ["old", "new"])
        json.dump(mp, open(env.R + "/map.json", "w")); os.environ["NOX_MODEL_MAP"] = env.R + "/map.json"
        try:
            self.assertEqual(RC.main([item()], ["x", "--apply", "--i-understand-physical-removal"], env), RC.HOLD_EXIT); self.assertEqual(moved, []); self.assertTrue(os.path.exists(env.R + "/models/old/a.gguf"))
            self.assertEqual(RC.main([item()], ["x"], env), 0); self.assertEqual(moved, [])
        finally: os.environ.pop("NOX_MODEL_MAP", None)
    def test_exact_consent_binds_same_id_receipt_content_policy_and_map(self):
        env, _ = mkenv(); self.plan(env); receipt(env); mp = mkmap(env, ["old", "new"])
        before = RC.build_plan(env, [item()], mp, "map")
        V.jsave_atomic(env.ST + "/owner_consent.json", {"consolidate_remove": {"approved_by": "owner", "plan_sha": before["plan_sha"]}})
        self.assertTrue(RC.consent_ok(env, json.loads(json.dumps(before))))
        self.assertFalse(RC.consent_ok(env, RC.build_plan(env, [item()], mp, "map", max_core=1)))
        new_map = [dict(e, inference_profile="different") for e in mp]
        self.assertFalse(RC.consent_ok(env, RC.build_plan(env, [item()], new_map, "map")))
        changed = RC.load_receipts(env)
        changed["X1"]["real_tasks"] = ["different-test-evidence"]
        V.jsave_atomic(env.ST + "/successor_receipts.json", changed)
        after = RC.build_plan(env, [item()], mp, "map")
        self.assertEqual(before["items"][0]["receipt"], after["items"][0]["receipt"])
        self.assertNotEqual(before["items"][0]["receipt_sha"], after["items"][0]["receipt_sha"])
        self.assertFalse(RC.consent_ok(env, after))

    def test_replacement_receipt_change_after_plan_blocks_mock_apply(self):
        env, moved = mkenv(); self.plan(env); receipt(env); mp = mkmap(env, ["old", "new"])
        plan = RC.build_plan(env, [item()], mp, "map")
        records = RC.load_receipts(env)
        records["X1"]["version"] = "v2"
        V.jsave_atomic(env.ST + "/successor_receipts.json", records)
        self.assertEqual(RC.apply_plan(env, plan)["items"][0]["state"], "blocked")
        self.assertEqual(moved, [])

    def test_unbound_policy_and_tampered_candidate_neither_move_files(self):
        env, moved = mkenv(); self.plan(env); receipt(env); mp = mkmap(env, ["old", "new"])
        plan = RC.build_plan(env, [item()], mp, "map")
        self.assertEqual(RC.apply_plan(env, plan, max_gb=61)["items"][0]["state"], "blocked")
        plan = RC.build_plan(env, [item()], mp, "map")
        plan["items"][0]["files"][0]["size"] += 1
        self.assertEqual(RC.apply_plan(env, plan)["items"][0]["state"], "blocked")
        self.assertEqual(moved, [])

    def test_successor_receipt_without_all_weight_files_is_hold(self):
        env, _ = mkenv(); self.plan(env); receipt(env)
        wf(env.R + "/models/new/required-extra.gguf")
        row = RC.build_plan(env, [item()], mkmap(env, ["old", "new"]), "map")["items"][0]
        self.assertEqual(row["state"], "blocked")
        self.assertTrue(any("каждый файл весов" in why for why in row["reason"]))

    def test_cli_blocked_dry_reports_nonzero_hold(self):
        env, moved = mkenv(); self.plan(env)
        mp = [dict(name="n%d" % i, path="models/n%d" % i) for i in range(40)] + mkmap(env, ["old", "new"])
        V.jsave_atomic(env.R + "/map.json", mp)
        with __import__("unittest.mock", fromlist=["patch"]).patch.dict(os.environ, {"NOX_MODEL_MAP": env.R + "/map.json"}):
            self.assertEqual(RC.main([item()], ["x"], env), RC.HOLD_EXIT)
        self.assertEqual(moved, [])

    def test_kernel_threads_do_not_cause_unknown_but_real_unreadable_process_does(self):
        proc = tempfile.mkdtemp()
        def mkp(pid, flags, readable):
            d = os.path.join(proc, str(pid)); os.makedirs(d)
            open(d + "/stat", "w").write("%d (kworker/0:1) S 2 0 0 0 -1 %d 0 0 0 0 0 0 0 0 20 0 1 0 1 0 0" % (pid, flags))
            if readable: os.makedirs(d + "/fd"); open(d + "/maps", "w").write("")
            else: open(d + "/fd", "w").write("")                           # listdir -> NotADirectoryError (OSError): имитация нечитаемого процесса без зависимости от root
        mkp(901, RC.PF_KTHREAD, False); mkp(902, 0x400000, True)          # ядровой нечитаемый + обычный читаемый
        out, vis = RC.open_files_vis(proc); self.assertEqual((vis["status"], vis["unreadable"], vis["kthreads_skipped"]), ("FULL", 0, 1))
        mkp(903, 0x400000, False)                                          # реальный процесс не прочитан -> блок сохраняется
        out, vis = RC.open_files_vis(proc); self.assertEqual((vis["status"], vis["unreadable"]), ("PARTIAL", 1))
        shutil.rmtree(proc)
if __name__ == "__main__": unittest.main()
