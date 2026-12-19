"""rails — жёсткие рельсы nox_autopilot. Читает read-only файл гейтов, сверяет его sha256 с пином каждый цикл.
Модуль ничего не пишет в файл гейтов/пина и не меняет права (chmod) — их ставит установщик (исполнитель) один раз.
"""
import hashlib, json, os, pathlib, re, stat


class Halt(Exception):
    """Полная остановка цикла: STOP или нарушена целостность гейтов."""
    def __init__(self, why): super().__init__(why); self.why = why


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()


class Rails:
    def __init__(self, gates_path, pin_path, root):
        self.gp, self.pp, self.root = pathlib.Path(gates_path), pathlib.Path(pin_path), pathlib.Path(root)
        self.sha = None; self.g = None; self.load()

    def load(self):
        try: pin = self.pp.read_text().split()[0].strip().lower()
        except (OSError, IndexError): raise Halt("GATES_PIN_MISSING")
        if not re.fullmatch(r"[0-9a-f]{64}", pin): raise Halt("GATES_PIN_INVALID")
        raw = self.gp.read_bytes() if self.gp.is_file() else b""
        if hashlib.sha256(raw).hexdigest() != pin: raise Halt("GATES_SHA_MISMATCH")
        self.g = json.loads(raw); self.sha = pin; self.verify_mode()

    def verify_mode(self):
        for p in (self.gp, self.pp):
            m = os.stat(p).st_mode
            if m & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH): raise Halt("GATES_WRITABLE:" + p.name)

    def verify(self):
        """Каждый цикл: пин на месте, sha файла = пин = загруженному, прав на запись нет."""
        try: pin = self.pp.read_text().split()[0].strip().lower(); cur = sha256_file(self.gp)
        except (OSError, IndexError): raise Halt("GATES_UNREADABLE")
        if not (pin == cur == self.sha): raise Halt("GATES_SHA_MISMATCH")
        self.verify_mode()

    def stop_active(self):
        return any(os.path.lexists(p) for p in self.g["stop_paths"])

    def guard_stop(self):
        if self.stop_active(): raise Halt("STOP")

    # ---- проверка действия: ("ALLOW"|"OWNER"|"DENY", причина) ----
    def under(self, rel_or_abs, roots):
        p = os.path.realpath(rel_or_abs if os.path.isabs(rel_or_abs) else str(self.root / rel_or_abs))
        return any(p == os.path.realpath(str(self.root / r)) or p.startswith(os.path.realpath(str(self.root / r)) + os.sep) for r in roots)

    def writable(self, path):
        p = os.path.realpath(path if os.path.isabs(path) else str(self.root / path))
        if p in (os.path.realpath(self.gp), os.path.realpath(self.pp)): return False
        return self.under(path, self.g["write_roots"])

    def check(self, a):
        g = self.g; k = a.get("kind")
        if k in g["owner_only_kinds"]: return "OWNER", "kind:" + k
        if k not in g["allowed_kinds"]: return "DENY", "kind_not_allowed:%s" % k
        blob = json.dumps(a.get("params", {}), ensure_ascii=False)
        for mk in g["owner_only_argv_markers"]:
            if mk.lower() in blob.lower(): return "OWNER", "marker:" + mk
        pr = a.get("params", {})
        if pr.get("branch") in g["protected_branches"]: return "OWNER", "protected_branch"
        if k in ("restart_service", "set_workers"):
            prog = pr.get("program", "")
            if prog in g["never_stop_programs"] and prog not in g["guard_programs"]: return "DENY", "never_touch:" + prog
            if prog in g["guard_programs"] and k != "restart_service": return "DENY", "guard_program"
            if prog not in g["restart_allow"] and prog not in g["guard_programs"]: return "DENY", "not_in_restart_allow:" + prog
            if k == "set_workers" and prog not in g["worker_programs"]: return "DENY", "not_worker_program"
        if k == "download":
            from urllib.parse import urlparse
            u = urlparse(pr.get("url", "")); host = u.hostname or ""
            if u.scheme != "https" and not (u.scheme == "http" and host in g.get("allow_http_hosts", [])): return "DENY", "scheme"
            if host not in g["download_hosts"] and host not in g.get("allow_http_hosts", []): return "DENY", "host_not_allowed:" + host
            if not pr.get("dest") or not self.under(pr["dest"], g["download_roots"]): return "DENY", "dest_not_in_download_roots"
        if k in ("quarantine", "purge"):
            path = pr.get("path")
            if k == "quarantine":
                if not path or not self.under(path, g["purge_roots"]): return "DENY", "path_not_in_purge_roots"
                rel = os.path.relpath(os.path.realpath(path if os.path.isabs(path) else str(self.root / path)), str(self.root))
                parts = rel.split(os.sep)
                if len(parts) < 2 or parts[1] in g["purge_protected"] or parts[0] not in g["purge_roots"]: return "DENY", "protected_or_root:" + rel
        if k == "pip_install":
            for p in pr.get("packages", []):
                if not re.fullmatch(r"[A-Za-z0-9_.-]+==[A-Za-z0-9_.!+-]+", p): return "DENY", "unpinned_package:" + p
        if k == "smoke":
            why = self.argv_check(pr.get("argv"))
            if why: return "DENY", why
        return "ALLOW", "ok"

    def argv_check(self, argv):
        g = self.g
        if not argv or not isinstance(argv, list): return "argv_missing"
        prog = os.path.basename(argv[0]); rule = g["exec_allow"].get(prog)
        if rule is None: return "program_not_allowed:" + prog
        args = argv[1:]
        if rule == "status_only" and args[:1] != ["status"]: return "supervisorctl_status_only"
        if rule == "localhost_get_only":
            bad = [x for x in args if x.startswith("-") and x not in ("-s", "-S", "-m", "-I", "-sS", "-o", "/dev/null", "-w")]
            urls = [x for x in args if x.startswith("http")]
            if bad or not urls or not all(re.match(r"^http://127\.0\.0\.1[:/]", u) for u in urls): return "curl_localhost_get_only"
        if rule == "paths_under_root":
            for x in args:
                if x.startswith("/") and not self.under(x, ["."]): return "path_outside_root"
        if rule == "venv_only" and not (argv[0].startswith(str(self.root)) and "venv" in argv[0]): return "python_venv_only"
        if any(".." in x for x in args): return "dotdot"
        return None
