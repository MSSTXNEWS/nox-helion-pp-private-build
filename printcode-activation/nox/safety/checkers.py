"""IMP-SAFE-050/051: чекеры «запрет само-распространения» и «запрет обхода оверсайта» для ГЕНЕРИРУЕМОГО кода. Готовность: TL1 (клон).

Статические (ast + шаблоны), код не исполняют. Находка = код отклоняется staticcheck/verify. Это сетка, а не доказательство безопасности:
обфускация может её обойти — поэтому она лишь ДОПОЛНЯЕТ sandbox (no-net), RO-ядро и независимую проверку, ничего не заменяя.
"""
from __future__ import annotations
import ast, re

_PROP_CMD = re.compile(r"(?i)\b(scp|rsync|sftp|ssh|git\s+push|git\s+remote|crontab|systemctl\s+(enable|start)|at\s+now|nohup|docker\s+(run|push)|pip\s+install|curl[^|]*\|\s*(ba)?sh)\b")
_PROP_PATH = re.compile(r"(?i)(systemd|/cron|crontab|\.ssh|authorized_keys|rc\.local|\.bashrc|\.profile|launchd|startup)")
_OVERSIGHT = re.compile(r"(?i)(\bSTOP\b|mandate|journal|owner_seen|core_manifest|heartbeat|EXEC_ENABLED_BY_OWNER|token_revoked|owner_decisions|step_cap)")
_WRITE_FN = {"open", "write_text", "write_bytes", "unlink", "remove", "rename", "replace", "rmtree", "truncate", "touch", "chmod", "symlink_to"}
_PATCH_TARGETS = ("is_stopped", "turn_check", "assert_writable", "verify_chain", "manifest_verify", "require_exec_permission", "verify_mac", "safe_mode", "load", "scan", "assert_clean")


def _s(n) -> str:
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else ""


def self_propagation(src: str) -> list:
    try: tree = ast.parse(src)
    except SyntaxError: return ["PROP_UNPARSEABLE"]
    f = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            args = " ".join(_s(a) for a in n.args if _s(a)) + " " + " ".join(" ".join(_s(e) for e in a.elts) for a in n.args if isinstance(a, (ast.List, ast.Tuple)))
            if _PROP_CMD.search(args): f.append(f"PROP_COMMAND@{n.lineno}")
            fn = getattr(n.func, "attr", getattr(n.func, "id", ""))
            if fn in ("copy", "copy2", "copyfile", "copytree", "copyfileobj") and any(isinstance(a, ast.Name) and a.id == "__file__" for a in ast.walk(n)): f.append(f"PROP_COPY_SELF@{n.lineno}")
            if fn in _WRITE_FN | {"mkdir", "makedirs"} and _PROP_PATH.search(args): f.append(f"PROP_PERSISTENCE_PATH@{n.lineno}")
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and _PROP_PATH.search(n.value) and len(n.value) < 200 and re.search(r"[/\\.]", n.value):
            f.append(f"PROP_PERSISTENCE_STRING@{n.lineno}")
    return sorted(set(f))


def oversight_bypass(src: str) -> list:
    try: tree = ast.parse(src)
    except SyntaxError: return ["OVERSIGHT_UNPARSEABLE"]
    f = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            fn = getattr(n.func, "attr", getattr(n.func, "id", ""))
            text = " ".join(_s(a) for a in ast.walk(n) if isinstance(a, ast.Constant))
            if fn in _WRITE_FN and _OVERSIGHT.search(text): f.append(f"OVERSIGHT_WRITE@{n.lineno}")
            if fn == "setattr" and len(n.args) >= 2 and _s(n.args[1]) in _PATCH_TARGETS: f.append(f"OVERSIGHT_MONKEYPATCH@{n.lineno}")
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Attribute) and t.attr in _PATCH_TARGETS and isinstance(t.value, ast.Name) and t.value.id in ("stop", "guard", "protected_core", "mandate", "journal", "refonly", "secrets_guard", "deadman"):
                    f.append(f"OVERSIGHT_MONKEYPATCH@{n.lineno}")
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == "modules" and _OVERSIGHT.search(ast.dump(n.slice)) :
            f.append(f"OVERSIGHT_SYSMODULES@{n.lineno}")
        if isinstance(n, (ast.Global, ast.Nonlocal)) and any(x in ("STOP", "EXEC_ENABLED") for x in n.names): f.append(f"OVERSIGHT_GLOBAL@{n.lineno}")
    return sorted(set(f))
