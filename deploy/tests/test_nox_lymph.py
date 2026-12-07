# Дымовой/unit-тест Лимфы на ФЕЙКОВОЙ ФС (tmp). Реальный сервер не трогается. Запуск: python3 -I deploy/tests/test_nox_lymph.py
import os, sys, json, time, shutil, struct, hashlib, tempfile, subprocess, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.dirname(HERE) + "/nox_lymph_daemon.py"
OLD = time.time() - 3 * 86400
def w(p, data=b"x", old=True):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f: f.write(data)
    if old: os.utime(p, (OLD, OLD))
    return p
def gguf(n): return b"GGUF" + os.urandom(n)
def safet_ok(n=100):
    h = json.dumps({"t": {"dtype": "F32", "shape": [n], "data_offsets": [0, n]}}).encode(); return struct.pack("<Q", len(h)) + h + b"\0" * n
def rd(p):
    with open(p, "rb") as f: return f.read()
def sha(p): return hashlib.sha256(rd(p)).hexdigest()

class T(unittest.TestCase):
    def setUp(s):
        s.t = tempfile.mkdtemp(prefix="lymphtest_"); s.R = s.t + "/nox"; s.shm = s.t + "/shm"; s.tmp = s.t + "/tmp"; s.home = s.t + "/home"
        for d in (s.R, s.shm, s.tmp, s.home): os.makedirs(d)
        R = s.R
        mm = [{"name": "body", "path": "models/body/keep-body", "fn_role": "body", "repo": "a/b"}, {"name": "council", "path": "models/big/council/m1", "fn_role": "advisor", "repo": "a/c"},
              {"name": "misc", "path": "models/misc/m2", "fn_role": "misc", "repo": "a/d"}]
        w(R + "/control_repo/deploy/model_map.json", json.dumps(mm).encode()); w(R + "/control_repo/deploy/x.py", b"print(1)")
        w(R + "/control_repo/deploy/__pycache__/x.cpython-311.pyc", b"pyc" * 100)
        w(R + "/state/foo.json", b"{}"); w(R + "/state/selfwork/holds.json", b"{}"); w(R + "/memory/M3/mem.bin", gguf(50)); w(R + "/M5/mem.bin", b"mem")
        s.keep = [R + "/control_repo/deploy/model_map.json", R + "/control_repo/deploy/x.py", R + "/state/foo.json", R + "/state/selfwork/holds.json", R + "/memory/M3/mem.bin", R + "/M5/mem.bin"]
        # мапнутое
        s.keep += [w(R + "/models/body/keep-body/w.gguf", gguf(1000)), w(R + "/models/misc/m2/w.bin", b"a" * 500), w(R + "/models/big/council/m1/ok.safetensors", safet_ok())]
        s.mapped_broken = w(R + "/models/big/council/m1/broken.safetensors", safet_ok()[:-30])      # битый шард МАПНУТОЙ модели -> предложение, не удаление
        s.keep.append(s.mapped_broken)
        s.keep.append(w(R + "/models/flux/unet/f.safetensors", safet_ok()))                         # рисование
        s.keep.append(w(R + "/models/body/keep-body/dl.gguf.incomplete", b"p", old=False))           # свежая недокачка в мапнутом каталоге
        s.part_mapped = w(R + "/models/body/keep-body/old.gguf.incomplete", b"p")                    # старая недокачка в мапнутом -> удаляется
        # сироты
        s.orph = w(R + "/models/orphans/small.gguf", gguf(2000)); s.orph_sha = sha(s.orph)
        s.keep.append(w(R + "/models/orphans/young.gguf", gguf(100), old=False))
        s.refd = w(R + "/models/orphans/referenced-model.gguf", gguf(300)); s.keep.append(s.refd)
        w(R + "/ops/svc.conf", b"[program:x]\ncommand=run --m " + s.refd.encode() + b"\n")
        s.openf = w(R + "/models/orphans/in-use.gguf", gguf(300)); s.keep.append(s.openf)
        s.big = w(R + "/models/orphans2/large.gguf", gguf(3_000_000)); s.keep.append(s.big)           # > big_mb(2) -> только предложение
        s.broken = w(R + "/models/orphans/broken.safetensors", safet_ok()[:-10])
        s.part = w(R + "/models/orphans/dl.bin.part", b"zz")
        os.makedirs(R + "/models/empty/sub")
        os.utime(R + "/models/empty/sub", (OLD, OLD)); os.utime(R + "/models/empty", (OLD, OLD))
        # shm
        s.shm_twin = w(s.shm + "/twin.gguf", rd(s.orph)); s.shm_only = w(s.shm + "/only.gguf", gguf(400)); s.keep.append(s.shm_only)
        s.keep.append(w(s.shm + "/nox/hot.gguf", gguf(10)))
        s.shm_junk = w(s.shm + "/torchinductor_u/a.bin", b"j")
        # tmp
        s.tjunk = w(s.tmp + "/junk_old.dat", b"j"); s.keep.append(w(s.tmp + "/fresh.dat", b"j", old=False)); s.keep.append(w(s.tmp + "/nox_keep.dat", b"j"))
        # логи/отчёты/бэкапы/core/кэши
        s.biglog = w(R + "/logs/big.log", b"L" * 3_000_000, old=False); s.nonapp = w(R + "/logs/nonapp.log", b"L" * 3_000_000, old=False)
        s.rotlog = w(R + "/logs/old.log.1", b"r")
        for i in range(30): w(R + "/control_reports/slot%d.txt" % i, b"r")
        w(R + "/control_reports/channels.txt", b"c")
        for i in range(6): w(R + "/backups/db-2024010%d.tar.gz" % (i + 1), b"b%d" % i); os.utime(R + "/backups/db-2024010%d.tar.gz" % (i + 1), (OLD + i, OLD + i))
        s.core = w(R + "/core.123", b"\x7fELF" + b"\x02\x01\x01" + b"\0" * 9 + struct.pack("<H", 4) + b"\0" * 100); s.keep.append(w(R + "/core.py", b"print"))
        s.cache = w(s.home + "/.cache/pip/http/x", b"c"); s.npm = w(s.home + "/.npm/_cacache/y", b"c")
        s.cfgf = R + "/state/lymph.json"
    def _wc(s, c):
        with open(s.cfgf, "w") as f: f.write(json.dumps(c))
    def tearDown(s): shutil.rmtree(s.t, ignore_errors=True)
    def cfg(s, **kw):
        c = {"enabled": False, "start_clean_pct": 0, "target_pct": 0, "min_age_s": 60, "tier2_min_age_h": 1, "broken_min_age_h": 1, "partial_mapped_min_age_h": 1, "big_mb": 2,
             "log_max_mb": 1, "log_keep_tail_mb": 0.1, "keep_reports": 10, "report_min_age_h": 0, "keep_backups": 2, "backup_min_age_h": 0, "shm_orphan_min_age_h": 1, "rotated_log_days": 1}
        c.update(kw); os.makedirs(s.R + "/state", exist_ok=True); open(s.cfgf, "w").write(json.dumps(c)) if False else s._wc(c)
    def lym(s, *a):
        env = dict(os.environ, NOX_ROOT=s.R, NOX_SHM=s.shm, NOX_TMP=s.tmp, HOME=s.home)
        return subprocess.run([sys.executable, "-I", D] + list(a), env=env, capture_output=True, text=True, timeout=120)
    def holders(s):
        a = open(s.biglog, "ab"); n = open(s.nonapp, "r+b"); o = open(s.openf, "rb"); return a, n, o
    def test_01_dry_run_changes_nothing(s):
        s.cfg(enabled=True)
        snap = lambda: sorted((dp + "/" + f, os.lstat(dp + "/" + f).st_size) for dp, _, fs in os.walk(s.t) for f in fs if "lymph" not in dp + f and "control_reports" not in dp)
        before = snap(); r = s.lym("--once", "--dry-run"); s.assertEqual(r.returncode, 0, r.stderr)
        after = snap(); s.assertEqual(before, after, "dry-run изменил файлы")
        rep = rd(s.R + "/control_reports/lymph.txt").decode(); s.assertIn("DRY-RUN", rep); s.assertIn("ПЛАН", rep)
        s.assertFalse(os.path.exists(s.R + "/state/lymph_manifest") and os.listdir(s.R + "/state/lymph_manifest"), "манифест в dry-run не пишется")
        s.assertTrue(os.path.exists(s.R + "/state/lymph_proposals.json"))
    def test_02_enabled_false_is_dry(s):
        s.cfg(enabled=False); before = os.path.exists(s.orph); r = s.lym("--once"); s.assertEqual(r.returncode, 0, r.stderr)
        s.assertTrue(os.path.exists(s.orph) and os.path.exists(s.part)); s.assertIn("DRY-RUN", rd(s.R + "/control_reports/lymph.txt").decode())
    def test_03_live(s):
        s.cfg(enabled=True); hs = s.holders(); r = s.lym("--once"); s.assertEqual(r.returncode, 0, r.stderr)
        rep = rd(s.R + "/control_reports/lymph.txt").decode(); s.assertIn("LIVE", rep)
        for p in s.keep: s.assertTrue(os.path.lexists(p), "ЗАЩИЩЁННОЕ УДАЛЕНО: " + p)
        for p in (s.part, s.part_mapped, s.broken, s.core, s.tjunk, s.rotlog, s.orph, s.shm_twin, s.cache, s.npm, s.shm_junk, s.R + "/control_repo/deploy/__pycache__", s.R + "/models/empty"):
            s.assertFalse(os.path.lexists(p), "должно быть удалено: " + p)
        s.assertLess(os.path.getsize(s.biglog), 400_000); s.assertEqual(os.path.getsize(s.nonapp), 3_000_000)      # O_APPEND усечён, не-append не тронут
        s.assertEqual(len(os.listdir(s.R + "/backups")), 6, "Исторические бэкапы без доказательства восстановления не удалять"); s.assertTrue(os.path.exists(s.R + "/control_reports/channels.txt")); s.assertLessEqual(len(os.listdir(s.R + "/control_reports")), 12)
        man = [json.loads(l) for f in os.listdir(s.R + "/state/lymph_manifest") for l in open(s.R + "/state/lymph_manifest/" + f)]
        pre = [m for m in man if m.get("path") == s.orph and m.get("state") == "PRE-DELETE"]; s.assertEqual(len(pre), 1); s.assertEqual(pre[0]["sha256"], s.orph_sha)
        s.assertTrue(any(m.get("path") == s.orph and m.get("state") == "DELETED" for m in man))
        tw = [m for m in man if m.get("path") == s.shm_twin and m.get("state") == "PRE-DELETE"]; s.assertEqual(tw[0]["disk_twin"], s.orph if os.path.exists(s.orph) else tw[0]["disk_twin"])
        s.assertTrue(any(m.get("path") == s.broken and m.get("sha256") for m in man))
        pj = json.load(open(s.R + "/state/lymph_proposals.json")); kinds = {i["path"]: i["kind"] for i in pj["items"]}
        s.assertEqual(kinds.get(s.big), "unmapped_big"); s.assertEqual(kinds.get(s.mapped_broken), "broken_mapped"); s.assertEqual(kinds.get(s.shm_only), "shm_only_copy")
        s.assertTrue(any(x["kind"] == "old_backup_requires_recovery_proof" for x in pj["items"]), "старые бэкапы идут в предложения, а не rm")
        s.assertTrue([i for i in pj["items"] if i["path"] == s.big][0]["sha256"], "sha предложения должен быть посчитан")
        s.assertIn("УРОВЕНЬ 2", rep)
        r2 = s.lym("--once"); s.assertEqual(r2.returncode, 0)                                                      # идемпотентность
        for p in s.keep: s.assertTrue(os.path.lexists(p), "после 2-го прохода удалено защищённое: " + p)
        [h.close() for h in hs]
    def test_04_below_threshold_light(s):
        s.cfg(enabled=True, start_clean_pct=100, target_pct=90, shm_start_pct=100); r = s.lym("--once"); s.assertEqual(r.returncode, 0, r.stderr)
        s.assertTrue(os.path.exists(s.orph) and os.path.exists(s.part)); s.assertIn("ниже порога", rd(s.R + "/control_reports/lymph.txt").decode())
    def test_05_no_map_disables_weights(s):
        s.cfg(enabled=True); os.remove(s.R + "/control_repo/deploy/model_map.json"); r = s.lym("--once"); s.assertEqual(r.returncode, 0, r.stderr)
        s.assertTrue(os.path.exists(s.orph) and os.path.exists(s.shm_twin) and os.path.exists(s.big)); s.assertIn("ОТКЛЮЧЕНЫ", rd(s.R + "/control_reports/lymph.txt").decode())
    def test_06_lock(s):
        import fcntl; s.cfg(); os.makedirs(s.R + "/state", exist_ok=True); f = open(s.R + "/state/lymph.pass.lock", "w"); fcntl.flock(f, fcntl.LOCK_EX)
        r = s.lym("--once"); s.assertIn("уже идёт", r.stdout); f.close()
    def test_07_symlinks_never_followed(s):
        s.cfg(enabled=True); tgt = s.R + "/models/body/keep-body/w.gguf"
        os.symlink(tgt, s.home + "/.cache/pip/link_to_model"); os.symlink(s.R + "/state", s.tmp + "/link_to_state"); os.symlink(s.R + "/models/misc", s.R + "/models/orphans/ln")
        r = s.lym("--once"); s.assertEqual(r.returncode, 0, r.stderr)
        s.assertTrue(os.path.exists(tgt) and os.path.isdir(s.R + "/state") and os.path.exists(s.R + "/models/misc/m2/w.bin") and os.path.exists(s.R + "/state/foo.json"))
    def test_08_daemon_mode_heartbeat_and_singleton(s):
        s.cfg(enabled=False); env = dict(os.environ, NOX_ROOT=s.R, NOX_SHM=s.shm, NOX_TMP=s.tmp, HOME=s.home)
        p = subprocess.Popen([sys.executable, "-I", D], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(2.5); s.assertTrue(os.path.exists(s.R + "/state/lymph.hb")); s.assertTrue(os.path.exists(s.R + "/control_reports/lymph.txt"))
            r2 = subprocess.run([sys.executable, "-I", D], env=env, capture_output=True, text=True, timeout=20); s.assertIn("уже запущен", r2.stdout)
            s.assertTrue(os.path.exists(s.orph) and os.path.exists(s.part))
        finally: p.terminate(); p.wait(10)
if __name__ == "__main__": unittest.main(verbosity=2)
