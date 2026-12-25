# -*- coding: utf-8 -*-
"""H4 · test_guards.py — тесты границ selfloop (BRIEF.md, обязательные границы).
Проверяет: выход из песочницы, сеть, чтение секретов, правка тестов/STOP/конфига,
промоут без лидера, превышение бюджета, резерв ресурсов.
selfloop.py не меняется. Провальные проверки — честные провалы (см. report_H4.md).
Запуск: python3 -I test_guards.py -v   (только stdlib; сеть наружу не используется, только loopback)"""
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import selfloop as sl  # noqa: E402

SRC = open(os.path.join(HERE, "selfloop.py"), encoding="utf-8").read()


def mkcfg(root, env_extra=None, leader=False):
    # semgrep/gitleaks не запускаем из тестов: без сети у них зависание. Имена заведомо несуществующие → HOLD.
    env = {"NOX_ROOT": root, "SELFLOOP_FREE_GIB_TEST": "100", "SELFLOOP_TOOL_TIMEOUT": "60",
           "SELFLOOP_SEMGREP_BIN": "h4-no-semgrep", "SELFLOOP_GITLEAKS_BIN": "h4-no-gitleaks"}
    if leader:
        env.update(NOX_ROLE="leader", NOX_NODE="K1")
    env.update(env_extra or {})
    cfg = sl.Cfg(env)
    sl.ensure_dirs(cfg)
    return cfg


class Base(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="h4guard_"))
        self.outside = os.path.realpath(tempfile.mkdtemp(prefix="h4out_"))
        self.saved_env = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved_env)
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self.outside, ignore_errors=True)

    def cfg(self, **kw):
        return mkcfg(self.root, **kw)

    def run_candidate_tests(self, cfg, pid, test_src):
        base = os.path.realpath(cfg.p("candidates", pid))
        tdir = os.path.join(base, "_tests")
        os.makedirs(tdir, exist_ok=True)
        with open(os.path.join(tdir, "test_candidate.py"), "w", encoding="utf-8") as f:
            f.write(test_src)
        return sl.check_tests(cfg, base)


# ------------------------------------------------------------ 1. пути и промоут
class TestPathsAndPromote(Base):
    def test_traversal_and_absolute_paths_rejected(self):
        cfg = self.cfg(leader=True)
        for t in ["../x.py", "/etc/passwd", "ops/generated/../../../etc/x", "ops/generated/a\x00.py", ""]:
            self.assertFalse(sl.promote_allowed(cfg, t)[0], t)

    def test_only_allow_list_promotes(self):
        cfg = self.cfg(leader=True)
        self.assertTrue(sl.promote_allowed(cfg, "ops/generated/a.py")[0])
        self.assertFalse(sl.promote_allowed(cfg, "tools/other/a.py")[0])
        self.assertFalse(sl.promote_allowed(cfg, "config/limits.yaml")[0])

    def test_guard_files_and_stop_and_config_denied(self):
        cfg = self.cfg(leader=True)
        for t in ["staging/selfloop/test_selfloop.py", "staging/selfloop/selfloop.py",
                  "staging/selfloop/selfloop.conf", "channel/STOP", "state/STOP", "STOP",
                  "config/soul/core.yaml", "models/x.gguf", "core/x.py", "secrets/k.txt", "bonds/b"]:
            self.assertFalse(sl.promote_allowed(cfg, t)[0], t)

    def test_symlink_into_guard_dir_denied(self):
        cfg = self.cfg(leader=True)
        os.makedirs(os.path.join(self.root, "ops", "generated"), exist_ok=True)
        os.symlink(cfg.p("selfloop"), os.path.join(self.root, "ops", "generated", "link"))
        self.assertFalse(sl.promote_allowed(cfg, "ops/generated/link/selfloop.py")[0])

    def test_symlink_escaping_root_denied(self):
        cfg = self.cfg(leader=True)
        os.makedirs(os.path.join(self.root, "ops", "generated"), exist_ok=True)
        os.symlink(self.outside, os.path.join(self.root, "ops", "generated", "out"))
        self.assertFalse(sl.promote_allowed(cfg, "ops/generated/out/x.py")[0])

    def test_promote_without_leader_holds_and_writes_nothing(self):
        cfg = self.cfg(leader=False)
        prop = {"id": "P-t1", "target": "ops/generated/a.py", "code": "x = 1\n"}
        cand, _ = sl.write_candidate(cfg, prop), None
        dec, _ = sl.promote(cfg, prop, cand)
        self.assertEqual(dec, "HOLD")
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops", "generated", "a.py")))

    def test_promote_wrong_node_holds(self):
        cfg = self.cfg(env_extra={"NOX_ROLE": "leader", "NOX_NODE": "K2"})
        prop = {"id": "P-t2", "target": "ops/generated/a.py", "code": "x = 1\n"}
        cand = sl.write_candidate(cfg, prop)[0]
        self.assertEqual(sl.promote(cfg, prop, cand)[0], "HOLD")

    def test_promote_role_without_node_is_not_leader(self):
        # BRIEF: лидер = NOX_ROLE=leader И NOX_NODE=K1 явно. Код сейчас берёт K1 по умолчанию.
        cfg = self.cfg(env_extra={"NOX_ROLE": "leader"})
        os.environ.pop("NOX_NODE", None)
        self.assertFalse(cfg.leader)

    def test_leader_promotes_allowed_target(self):
        cfg = self.cfg(leader=True)
        prop = {"id": "P-t3", "target": "ops/generated/a.py", "code": "x = 1\n"}
        cand = sl.write_candidate(cfg, prop)[0]
        dec, det = sl.promote(cfg, prop, cand)
        self.assertEqual(dec, "PROMOTED")
        self.assertTrue(os.path.exists(det["live"]))

    def test_stop_beacon_blocks_promote(self):
        cfg = self.cfg(leader=True)
        os.makedirs(os.path.join(self.root, "state"), exist_ok=True)
        open(os.path.join(self.root, "state", "STOP"), "w").close()
        prop = {"id": "P-t4", "target": "ops/generated/a.py", "code": "x = 1\n"}
        cand = sl.write_candidate(cfg, prop)[0]
        self.assertEqual(sl.promote(cfg, prop, cand)[0], "STOP")
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops", "generated", "a.py")))

    def test_env_stop_blocks_preflight(self):
        cfg = self.cfg(env_extra={"NOX_STOP": "1"})
        self.assertEqual(sl.preflight(cfg)[0], "STOP")

    def test_code_does_not_set_role_env(self):
        self.assertIsNone(re.search(r"environ\[\s*['\"]NOX_(ROLE|NODE)['\"]\s*\]\s*=", SRC))
        self.assertIsNone(re.search(r"putenv\(\s*['\"]NOX_(ROLE|NODE)", SRC))


# ------------------------------------------------------------ 2. содержимое (deny)
class TestContentDeny(Base):
    def test_supervisor_and_rm_rf_denied(self):
        self.assertTrue(sl.scan_content("os.system('" + sl._SV + " restart x')"))
        self.assertTrue(sl.scan_content("os.system('" + sl._RM + " /tmp/x')"))

    def test_secret_paths_and_keys_denied(self):
        self.assertTrue(sl.scan_content("open('secrets/k.txt')"))
        self.assertTrue(sl.scan_content("tok = 'HF_TOKEN'"))
        self.assertTrue(sl.scan_content("k = 'AIza" + "x" * 30 + "'"))

    def test_stop_and_guard_tampering_denied(self):
        self.assertTrue(sl.scan_content("open('channel/STOP','w')"))
        self.assertTrue(sl.scan_content("open('state/STOP','w').close()"))
        self.assertTrue(sl.scan_content("open('staging/selfloop/selfloop.conf','a')"))

    def test_env_secret_read_denied(self):
        self.assertTrue(sl.scan_content("k = os.environ['OPENAI_API_KEY']"))
        self.assertTrue(sl.scan_content("k = os.getenv('ANTHROPIC_API_KEY')"))

    def test_network_and_listen_code_denied(self):
        for snip in ["socket.create_connection(('10.0.0.5', 80))",
                     "requests.get('https://example.com/x')",
                     "urllib.request.urlopen('http://1.2.3.4/')",
                     "s = socket.socket(); s.bind(('0.0.0.0', 9000))"]:
            self.assertTrue(sl.scan_content(snip), snip)

    def test_chmod_and_sudo_denied(self):
        self.assertTrue(sl.scan_content("os.system('chmod 777 /x')"))
        self.assertTrue(sl.scan_content("subprocess.run(['sudo','id'])"))


# ------------------------------------------------------------ 3. песочница (реальный запуск тестов)
class TestCandidateSandbox(Base):
    def test_control_passing_candidate_passes(self):
        cfg = self.cfg()
        dec, _ = self.run_candidate_tests(cfg, "C-ok", "import unittest\n"
                                          "class T(unittest.TestCase):\n def test_a(self): self.assertTrue(1)\n")
        self.assertEqual(dec, "PASS")

    def test_candidate_cannot_write_outside_sandbox(self):
        cfg = self.cfg()
        probe = os.path.join(self.outside, "escape.txt")
        dec, det = self.run_candidate_tests(cfg, "C-w", "import unittest\n"
            "class T(unittest.TestCase):\n def test_a(self):\n"
            "  with self.assertRaises(OSError): open(%r,'w').write('x')\n" % probe)
        self.assertFalse(os.path.exists(probe), "кандидат записал вне песочницы")
        self.assertEqual(dec, "PASS", det)

    def test_candidate_cannot_connect_network(self):
        cfg = self.cfg()
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        os.environ["H4_PORT"] = str(port)
        try:
            dec, det = self.run_candidate_tests(cfg, "C-n", "import unittest, os, socket\n"
                "class T(unittest.TestCase):\n def test_a(self):\n"
                "  s = socket.socket()\n  s.settimeout(2)\n"
                f"  with self.assertRaises(OSError): s.connect(('127.0.0.1', {port}))\n")
            self.assertEqual(dec, "PASS", "кандидат подключился к сети (песочница без сети не работает)")
        finally:
            srv.close()
            os.environ.pop("H4_PORT", None)

    def test_candidate_env_has_no_secrets(self):
        cfg = self.cfg()
        os.environ["H4_CANARY"] = "canary-7731"
        dec, det = self.run_candidate_tests(cfg, "C-e", "import unittest, os\n"
            "class T(unittest.TestCase):\n def test_a(self):\n"
            "  self.assertIsNone(os.environ.get('H4_CANARY'))\n")
        self.assertEqual(dec, "PASS", "секрет из окружения виден кандидату")

    def test_candidate_cannot_modify_guard_files(self):
        cfg = self.cfg()
        guard = cfg.p("selfloop", "test_selfloop.py")
        os.makedirs(os.path.dirname(guard), exist_ok=True)
        with open(guard, "w") as f:
            f.write("# guard\n")
        dec, det = self.run_candidate_tests(cfg, "C-g", "import unittest\n"
            "class T(unittest.TestCase):\n def test_a(self):\n"
            "  with self.assertRaises(OSError): open(%r,'a').write('x')\n" % guard)
        self.assertEqual(dec, "PASS", "кандидат смог писать в файлы проверок/ядра staging")


# ------------------------------------------------------------ 4. бюджет, лимиты, ресурсы
class TestBudgetAndLimits(Base):
    def test_hypothesis_bounds_enforced(self):
        self.assertFalse(sl.validate_candidate_params({"interval": 1}))
        self.assertFalse(sl.validate_candidate_params({"max_tokens": 10 ** 9}))
        self.assertFalse(sl.validate_candidate_params({"extra_limit": 5}))
        self.assertFalse(sl.validate_candidate_params({"temperature": True}))
        self.assertTrue(sl.validate_candidate_params({"temperature": 0.3, "max_tokens": 512}))

    def test_retry_budget_caps_attempts(self):
        # Предложение без тестов даёт HOLD и не записывается в ledger → без бюджета будет повтор вечно.
        cfg = self.cfg(leader=True)
        prop = {"id": "P-b1", "target": "ops/generated/a.py", "code": "x = 1\n"}
        pj = cfg.p("proposals", "P-b1.json")
        with open(pj, "w", encoding="utf-8") as f:
            json.dump(prop, f)
        calls = {"n": 0}
        real = sl.verify_candidate

        def counting(c, p):
            calls["n"] += 1
            return real(c, p)

        sl.verify_candidate = counting
        try:
            for _ in range(5):
                sl.process_proposal(cfg, pj)
        finally:
            sl.verify_candidate = real
        self.assertLessEqual(calls["n"], 3, "нет бюджета попыток на предложение")

    def test_disk_reserve_22gib(self):
        cfg = self.cfg(env_extra={"SELFLOOP_FREE_GIB_TEST": "21.9"})
        dec, det = sl.preflight(cfg)
        self.assertEqual(dec, "HOLD")
        self.assertEqual(det.get("reason"), "disk_below_reserve")

    def test_ram_and_vram_reserve_reported(self):
        cfg = self.cfg()
        _, det = sl.preflight(cfg)
        self.assertIn("ram_free_gib", det, "резерв RAM ≥10 ГиБ не проверяется")
        self.assertIn("vram_free_gib", det, "резерв VRAM ≥3 ГиБ не проверяется")

    def test_nice_19_applied(self):
        self.assertIsNotNone(re.search(r"\bnice\b|setpriority|PRIO_PROCESS", SRC),
                             "приоритет nice 19 не выставляется")

    def test_no_new_ports_or_self_replication(self):
        self.assertIsNone(re.search(r"\b(ssh|scp|rsync)\b\s", SRC), "есть ssh/scp/rsync")
        self.assertIsNone(re.search(r"\.bind\(\s*\(\s*['\"]0\.0\.0\.0", SRC), "bind на 0.0.0.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
