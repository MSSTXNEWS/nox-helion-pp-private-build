import json, os, subprocess, sys, tempfile, threading, time, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import worktrees as W
def sh(*a, cwd=None): return subprocess.run(a, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()
def wr(d, rel, txt):
    os.makedirs(os.path.dirname(os.path.join(d, rel)) or d, exist_ok=True)
    with open(os.path.join(d, rel), "w") as f: f.write(txt)
def mkrepo():
    d = tempfile.mkdtemp(); sh("git", "init", "-q", "-b", "main", d); sh("git", "config", "user.email", "t@t", cwd=d); sh("git", "config", "user.name", "t", cwd=d)
    wr(d, "ser.py", "def ser(x): return {'value': x}\n"); wr(d, "rd.py", "def rd(d): return d.get('value', d.get('amount'))\n")
    wr(d, "shared.py", "A = 1\n" + "\n" * 8 + "B = 2\n"); wr(d, "t_contract.py", "from ser import ser\nfrom rd import rd\nassert rd(ser(3)) == 3\n")
    sh("git", "add", "-A", cwd=d); sh("git", "commit", "-qm", "base", cwd=d); return d
def branch(repo, name, files, root):
    w = W.create_worktree(repo, "w-" + name, "main", root)
    for k, v in files.items(): wr(w["path"], k, v)
    W.commit_all(w, name); sh("git", "branch", "-f", name, w["branch"], cwd=repo); return w
class T(unittest.TestCase):
    def test_real_worktree_receipt_and_refusal(self):
        repo = mkrepo(); root = tempfile.mkdtemp(); w = W.create_worktree(repo, "a", "main", root)
        self.assertTrue(w["verified"]); self.assertNotEqual(w["toplevel"], w["main_toplevel"]); self.assertEqual(w["head"], sh("git", "rev-parse", "main", cwd=repo))
        self.assertTrue(any(os.path.realpath(x["worktree"]) == os.path.realpath(w["path"]) for x in W.list_worktrees(repo)))
        with self.assertRaises(W.IsolationError): W.create_worktree(repo, "a", "main", root)        # branch/path уже заняты — не молча в исходном
        with self.assertRaises(W.IsolationError): W.create_worktree(repo, "b", "nonexistent-ref", root)
        with self.assertRaises(W.IsolationError): W.create_worktree(tempfile.mkdtemp(), "c", "main", root)
        self.assertTrue(W.remove_worktree(repo, w))
    def test_integration_same_file_both_patches_kept_and_pair_conflict_blocks(self):
        repo = mkrepo(); root = tempfile.mkdtemp()
        branch(repo, "A", {"shared.py": "A = 10\n" + "\n" * 8 + "B = 2\n"}, root); branch(repo, "B", {"shared.py": "A = 1\n" + "\n" * 8 + "B = 20\n"}, root)
        r = W.integrate_branches(repo, "main", ["A", "B"], ["python3 -c \"import shared; assert shared.A == 10 and shared.B == 20\""], sandbox=False, root=root)
        self.assertTrue(r["merge_ok"], r); self.assertEqual(r["conflicts"], []); self.assertEqual(len(r["tree_sha"]), 40)
        branch(repo, "C", {"shared.py": "A = 99\n" + "\n" * 8 + "B = 2\n"}, root)
        r2 = W.integrate_branches(repo, "main", ["A", "C"], ["true"], sandbox=False, root=root); self.assertFalse(r2["merge_ok"]); self.assertEqual(r2["conflicts"], ["shared.py"])
        # канонический контрактный случай: каждый зелёный отдельно, вместе красный
        branch(repo, "S", {"ser.py": "def ser(x): return {'amount': x}\n"}, root); branch(repo, "R", {"rd.py": "def rd(d): return d['value']\n"}, root)
        r3 = W.integrate_branches(repo, "main", ["S", "R"], ["python3 t_contract.py"], sandbox=False, root=root)
        self.assertTrue(all(r3["solo_green"].values())); self.assertFalse(r3["merge_ok"]); self.assertIn("соло PASS", r3["blocked_reason"])
        self.assertTrue(W.receipt_valid(r, r["target_sha"], r["tree_sha"])); self.assertFalse(W.receipt_valid(r, "other", r["tree_sha"]))
    def test_sandbox_proven_by_environment(self):
        W._PROFILE.clear(); prof = W.sandbox_profile()
        if not prof["tool"]: self.skipTest("нет unshare: sandbox fail-closed проверяется ниже")
        rc = W.prove_sandbox(); self.assertTrue(rc["proven"], rc); self.assertEqual(rc["probe"]["net_open"], False); self.assertFalse(rc["python_E_s_is_isolation"])
        ws = tempfile.mkdtemp(); r = W.sandbox_run([sys.executable, "-I", "-c", "open('/etc/zz_x','w')"], ws); self.assertEqual(r["status"], "FAIL")
        r = W.sandbox_run([sys.executable, "-I", "-c", "open('a.txt','w').write('1')"], ws); self.assertEqual(r["status"], "PASS"); self.assertTrue(os.path.exists(ws + "/a.txt"))
        r = W.sandbox_run(["sh", "-c", "sleep 5"], ws, timeout=1); self.assertEqual(r["status"], "TIMEOUT")
    def test_integration_inside_sandbox(self):
        W._PROFILE.clear()
        if not W.sandbox_profile()["tool"]: self.skipTest("нет unshare")
        repo = mkrepo(); root = tempfile.mkdtemp(); branch(repo, "S", {"ser.py": "def ser(x): return {'value': x}\n"}, root)
        r = W.integrate_branches(repo, "main", ["S"], ["python3 t_contract.py"], sandbox=True, root=root); self.assertTrue(r["merge_ok"], r); self.assertTrue(r["sandboxed"])
    def test_sandbox_fail_closed_without_isolation(self):
        W._PROFILE.clear(); W._PROFILE.update(tool=None, net=False, fs=False, why=["нет unshare"]); ws = tempfile.mkdtemp()
        try:
            self.assertEqual(W.sandbox_run(["true"], ws)["status"], "NO_SANDBOX"); self.assertTrue(W.sandbox_run(["true"], ws, synthetic=True)["unsandboxed"])
        finally: W._PROFILE.clear()
    def test_paths_escape(self):
        ws = tempfile.mkdtemp(); self.assertEqual(W.check_paths_within(ws, ["a/b.py", "../x", "/etc/passwd"]), ["../x", "/etc/passwd"])
        os.symlink("/tmp", ws + "/lnk"); self.assertEqual(W.check_paths_within(ws, ["lnk/x.py"]), ["lnk/x.py"])
    def test_gpu_admission_single_cross_process_and_recheck(self):
        d = tempfile.mkdtemp(); a = W.GpuAdmission(d); l1 = a.acquire("selfwork", "gen"); self.assertIsNotNone(l1)
        code = "import sys; sys.path.insert(0, %r); import worktrees as W; a = W.GpuAdmission(%r); l = a.acquire('other', 'x', timeout=1.2, poll=0.2); print('GOT' if l else 'NONE')" % (os.path.join(HERE, ".."), d)
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip(); self.assertEqual(out, "NONE")          # другой ПРОЦЕСС не обходит лимит
        self.assertEqual(a.holders()[0]["owner"], "selfwork"); l1.release()
        self.assertIsNone(a.acquire("selfwork", "gen", recheck=lambda: False)); l2 = a.acquire("selfwork", "gen", recheck=lambda: True); self.assertIsNotNone(l2); l2.release()
        ev = threading.Event(); ev.set(); self.assertIsNone(a.acquire("s", "g", cancel=ev))
        self.assertEqual(W.GpuAdmission(d, slots=3).slots, 1); self.assertEqual(W.GpuAdmission(d, slots=2, proven_profile=dict(proven=True, slots=2, receipt="r1")).slots, 2)
    def test_cpu_budget_and_parallel_stop(self):
        b = W.cpu_budget(); self.assertGreaterEqual(b["workers"], 1); self.assertLessEqual(b["workers"], b["cpus"])
        ev = threading.Event(); out = W.run_parallel({"a": lambda: dict(status="PASS"), "b": lambda: dict(status="PASS")}, workers=2, cancel=ev); self.assertEqual(out["a"]["status"], "PASS")
        ev.set(); self.assertEqual(W.run_parallel({"a": lambda: dict(status="PASS")}, cancel=ev)["a"]["status"], "CANCELLED")
if __name__ == "__main__": unittest.main()
