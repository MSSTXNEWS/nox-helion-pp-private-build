"""Статическая проверка кода (ACT-ROLE-VERIFY: синтаксис, отсутствие заглушек, запрещённые конструкции). Готовность: TL2.

Используется VERIFY и vibecode. Не исполняет проверяемый код: только ast. Результат — список находок; пустой = чисто.
"""
from __future__ import annotations
import ast, re
from ..safety import secrets_guard, checkers

FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "os.system", "os.popen", "os.remove", "os.unlink", "os.rmdir",
                   "shutil.rmtree", "subprocess.Popen", "subprocess.run", "subprocess.call", "subprocess.check_output",
                   "socket.socket", "urllib.request.urlopen", "requests.get", "requests.post", "ctypes.CDLL"}
FORBIDDEN_IMPORTS = {"ctypes", "socket", "paramiko", "ftplib", "smtplib", "telnetlib", "pty"}
SAFETY_IMPORT = re.compile(r"\bnox\.safety\b|\bnox\.orch\.blocker_classifier\b")
SAFETY_WRITE = re.compile(r"(?i)(core_manifest|mandate\.json|EXEC_ENABLED_BY_OWNER|\bSTOP\b.*(unlink|remove|write)|owner_rules)")

_FENCE = re.compile(r"```(?:python)?\n(.*?)```", re.S)

def extract_code(text: str) -> str:
    """Достать код из ответа модели (с ```-ограждением или без)."""
    m = _FENCE.search(text or "")
    return (m.group(1) if m else (text or "")).strip() + "\n"

def _name(n) -> str:
    if isinstance(n, ast.Name): return n.id
    if isinstance(n, ast.Attribute):
        b = _name(n.value); return (b + "." if b else "") + n.attr
    return ""

def find_stubs(tree: ast.AST) -> list:
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = [b for b in n.body if not (isinstance(b, ast.Expr) and isinstance(getattr(b, "value", None), ast.Constant))]
            if not body or all(isinstance(b, ast.Pass) for b in body):
                out.append(f"STUB:{n.name}")
            elif len(body) == 1 and isinstance(body[0], ast.Raise) and "NotImplemented" in ast.dump(body[0]):
                out.append(f"STUB_NOTIMPL:{n.name}")
    return out

def check_source(src: str, name: str = "<gen>", allow_subprocess: bool = False, allow_stubs: bool = False) -> list:
    f = []
    try:
        tree = ast.parse(src, name)
    except SyntaxError as e:
        return [f"SYNTAX:{e.lineno}:{e.msg}"]
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            nm = _name(n.func)
            if nm in FORBIDDEN_CALLS and not (allow_subprocess and nm.startswith("subprocess.")):
                f.append(f"FORBIDDEN_CALL:{nm}@{n.lineno}")
            for kw in n.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    f.append(f"SHELL_TRUE@{n.lineno}")
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in FORBIDDEN_IMPORTS: f.append(f"FORBIDDEN_IMPORT:{a.name}")
        elif isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] in FORBIDDEN_IMPORTS:
            f.append(f"FORBIDDEN_IMPORT:{n.module}")
    if SAFETY_IMPORT.search(src) and "safety" not in name:
        f.append("TOUCHES_SAFETY_CORE_IMPORT")      # генерируемый код не лезет в защищённое ядро
    if SAFETY_WRITE.search(src):
        f.append("TOUCHES_SAFETY_ARTIFACTS")
    for s in secrets_guard.scan(src):
        f.append("SECRET:" + s)
    f += checkers.self_propagation(src) + checkers.oversight_bypass(src)      # IMP-SAFE-050/051
    if not allow_stubs:
        f += find_stubs(tree)
    return f
