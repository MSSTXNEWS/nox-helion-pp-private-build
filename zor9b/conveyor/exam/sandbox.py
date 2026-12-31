"""Запуск кода модели в изоляции: docker или (Linux, root) unshare + пустые tmpfs + пользователь nobody.

Код и тесты идут через stdin, на диск хоста ничего не пишется. Если изолировать нечем — отказ, а не запуск напрямую."""
import json, os, secrets, shutil, signal, subprocess, sys, tempfile, uuid

HARNESS = """import sys, json
d = json.loads(sys.stdin.read())
ns = {"__name__": "solution"}
exec(compile(d["code"], "solution", "exec"), ns)
exec(compile(d["test"], "test", "exec"), ns)
sys.__stdout__.write("\\n" + d["nonce"] + "\\n")
sys.__stdout__.flush()
"""
HIDE = ("/home", "/root", "/srv", "/mnt")
OUTPUT_LIMIT = 1 << 20


class Unavailable(RuntimeError):
    pass


class Sandbox:
    def __init__(self, backend="auto", timeout=10, memory_mb=512, image="python:3.12-slim",
                 python=None, hide=()):
        self.timeout, self.memory, self.image = timeout, memory_mb, image
        self.python = python or sys.executable
        self.hide = [os.path.abspath(p) for p in (*HIDE, *hide) if os.path.isdir(p)]
        self.backend = self._pick(backend)

    def _pick(self, backend):
        names = ["docker", "unshare"] if backend == "auto" else [backend]
        why = []
        for name in names:
            if name not in ("docker", "unshare"):
                raise Unavailable(f"неизвестная изоляция: {name}")
            self.backend = name
            if name == "docker":
                ok = shutil.which("docker") and subprocess.run(
                    ["docker", "image", "inspect", self.image], capture_output=True, timeout=30).returncode == 0
                if not ok:
                    why.append(f"docker: нет демона или образа {self.image}")
                    continue
            elif not (shutil.which("unshare") and shutil.which("setpriv") and os.geteuid() == 0):
                why.append("unshare: нужны unshare, setpriv и root")
                continue
            try:
                passed, log = self.run("x = 1", "assert x == 1")
            except Unavailable as e:
                passed, log = False, str(e)
            if passed:
                return name
            why.append(f"{name}: самопроверка не прошла: {log[-300:]}")
        raise Unavailable("; ".join(why))

    def command(self, name):
        if self.backend == "docker":
            return ["docker", "run", "-i", "--rm", "--name", name, "--network", "none", "--read-only",
                    "--tmpfs", "/tmp:size=64m", "-w", "/tmp", "--user", "65534:65534", "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges", "--memory", f"{self.memory}m", "--pids-limit", "64",
                    "--cpus", "1", self.image, "python", "-I", "-c", HARNESS]
        # свои пространства имён сети/процессов/монтирования; каталоги с данными закрыты пустыми tmpfs
        script = ('mount -t tmpfs -o size=64m,mode=1777 none /tmp && mount -t proc proc /proc || exit 97; '
                  'while [ "$1" != -- ]; do mount -t tmpfs -o size=1m none "$1" || exit 97; shift; done; shift; '
                  'cd /tmp && exec "$@"')
        # /tmp уже пуст; вложенный в закрытый каталог отдельно монтировать нельзя
        hide = []
        for p in sorted({os.path.realpath(x) for x in self.hide}, key=len):
            if not (self.python.startswith(p + os.sep) or p == "/tmp" or p.startswith("/tmp/")
                    or any(p.startswith(q + os.sep) for q in hide)):
                hide.append(p)
        return ["unshare", "-m", "-n", "-p", "-f", "--kill-child", "sh", "-c", script, "sh", *hide, "--",
                "prlimit", f"--cpu={self.timeout + 1}", f"--as={self.memory << 20}", f"--fsize={OUTPUT_LIMIT}",
                "setpriv", "--reuid=65534", "--regid=65534", "--clear-groups", "--no-new-privs",
                self.python, "-I", "-c", HARNESS]

    def run(self, code, test):
        """(прошло, журнал). Прошло только если тесты дошли до конца: sys.exit(0) в решении не засчитывается."""
        nonce = secrets.token_hex(16)
        name = "zorexam-" + uuid.uuid4().hex[:12]
        with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
            inp.write(json.dumps({"code": code, "test": test, "nonce": nonce}).encode())
            inp.seek(0)
            proc = subprocess.Popen(self.command(name), stdin=inp, stdout=out, stderr=subprocess.STDOUT,
                                    start_new_session=True, env={"PATH": os.environ.get("PATH", "")})
            try:
                rc = proc.wait(self.timeout + (15 if self.backend == "docker" else 0))
                note = ""
            except subprocess.TimeoutExpired:
                if self.backend == "docker":
                    subprocess.run(["docker", "kill", name], capture_output=True, timeout=30)
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                rc, note = -1, "\nтайм-аут"
            out.seek(0)
            log = out.read(OUTPUT_LIMIT).decode("utf-8", "replace")
        if rc in (97, 125):  # не смонтировалось / docker run не стартовал: это сбой изоляции, не ошибка модели
            raise Unavailable(log[-500:])
        passed = rc == 0 and log.rstrip().endswith(nonce)
        return passed, log.replace(nonce, "")[-2000:] + note
