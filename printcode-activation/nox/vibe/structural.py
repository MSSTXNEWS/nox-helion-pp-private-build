"""IMP-VIBE-010: хуки структурных правок tree-sitter / ast-grep. Готовность: TL1 (клон; нативные бинарники не проверены).

Бэкенды опциональны: tree-sitter (python-пакет) и ast-grep (бинарь sg/ast-grep). Доступность определяется БЕЗ запуска (find_spec/which).
Нет бэкенда -> честный fallback на stdlib ast (только Python) и поле backend. Запуск ast-grep — только через sandbox.run_isolated (refonly-гейт),
этот модуль лишь строит argv. Установка бэкендов — решение владельца/K1 (TODO).
"""
from __future__ import annotations
import ast, importlib.util, shutil
from ..common import Hold


def available() -> dict:
    return {"tree_sitter": importlib.util.find_spec("tree_sitter") is not None,
            "ast_grep": bool(shutil.which("ast-grep") or shutil.which("sg"))}


def find_defs(src: str, name: str = "") -> list:
    """Структурный поиск определений (fallback stdlib ast): [(kind, name, lineno)]."""
    try: tree = ast.parse(src)
    except SyntaxError as e: raise Hold(f"STRUCT_SYNTAX:{e.lineno}")
    return [(type(n).__name__, n.name, n.lineno) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and (not name or n.name == name)]


def rename_def(src: str, old: str, new: str) -> str:
    """Структурное переименование функции/класса и его вызовов по именам (ast, не regex по тексту). Строки/комментарии не трогаются."""
    if not new.isidentifier(): raise Hold("STRUCT_BAD_IDENT")
    try: tree = ast.parse(src)
    except SyntaxError as e: raise Hold(f"STRUCT_SYNTAX:{e.lineno}")
    spots = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == old:
            spots.append((n.lineno, n.col_offset, "def" if not isinstance(n, ast.ClassDef) else "class", n))
        elif isinstance(n, ast.Name) and n.id == old: spots.append((n.lineno, n.col_offset, "name", n))
    lines = src.split("\n")
    for ln, col, kind, n in sorted(spots, key=lambda s: (-s[0], -s[1])):
        L = lines[ln - 1]
        if kind in ("def", "class"):
            i = L.find(old, col)                      # имя идёт после def/async def/class на той же строке
            lines[ln - 1] = L[:i] + new + L[i + len(old):]
        else:
            lines[ln - 1] = L[:col] + new + L[col + len(old):]
    out = "\n".join(lines)
    try: ast.parse(out)
    except SyntaxError: raise Hold("STRUCT_RESULT_INVALID")
    return out


def astgrep_argv(pattern: str, lang: str = "python", rewrite: str = "", path: str = ".") -> list:
    """argv для sandbox.run_isolated; в argv нет shell. Без rewrite — только поиск."""
    if lang not in ("python", "javascript", "typescript", "rust", "go"): raise Hold("STRUCT_LANG")
    exe = shutil.which("ast-grep") or shutil.which("sg")
    if not exe: raise Hold("HOLD_UNKNOWN:AST_GREP_NOT_INSTALLED")
    argv = [exe, "run", "--pattern", pattern, "--lang", lang]
    if rewrite: argv += ["--rewrite", rewrite]
    return argv + [path]
