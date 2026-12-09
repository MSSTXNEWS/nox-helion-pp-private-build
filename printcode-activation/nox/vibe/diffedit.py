"""IMP-VIBE-006 (Aider-стиль): repo-map и правки блоками SEARCH/REPLACE вместо переписывания файла. Готовность: TL1 (клон).

Формат блока:
    path/to/file.py
    <<<<<<< SEARCH
    старый текст
    =======
    новый текст
    >>>>>>> REPLACE
Правила: SEARCH обязан встретиться РОВНО один раз (иначе Hold — не угадываем); путь не должен выходить из корня и не может быть защищённым ядром
(protected_core.assert_writable); секреты в новом тексте блокируются; результат синтаксически проверяется для .py. apply -> новые тексты в памяти;
запись на диск делает вызывающий (vibecode) через patch-gate. CAN-RULE-416/401: base_sha/result_sha на каждый патч.
"""
from __future__ import annotations
import ast, re
from dataclasses import dataclass
from pathlib import Path
from ..common import Hold, sha256_text
from ..safety import protected_core, secrets_guard

_BLOCK = re.compile(r"^(?P<path>[^\n<>]+?)\n<<<<<<< SEARCH\n(?P<s>.*?)\n?=======\n(?P<r>.*?)\n?>>>>>>> REPLACE[ \t]*$", re.S | re.M)
MAX_BLOCKS = 50


@dataclass
class Edit:
    path: str; search: str; replace: str


def parse_blocks(text: str) -> list:
    eds = [Edit(m["path"].strip().strip("`"), m["s"], m["r"]) for m in _BLOCK.finditer(text or "")]
    if not eds: raise Hold("DIFFEDIT_NO_BLOCKS")
    if len(eds) > MAX_BLOCKS: raise Hold("DIFFEDIT_TOO_MANY_BLOCKS")
    return eds


def apply_edits(files: dict, edits: list, root: str = ".") -> dict:
    """files: {path: text} (текущее содержимое). Возвращает {path: {"base_sha","result_sha","text"}} только для изменённых."""
    work = dict(files); base = {p: sha256_text(t) for p, t in files.items()}; changed = set()
    for e in edits:
        p = e.path
        if p.startswith("/") or ".." in Path(p).parts: raise Hold("DIFFEDIT_PATH_ESCAPE:" + p)
        protected_core.assert_writable(Path(root) / p)
        if p not in work: raise Hold("DIFFEDIT_FILE_UNKNOWN:" + p)
        if not e.search.strip(): raise Hold("DIFFEDIT_EMPTY_SEARCH")
        n = work[p].count(e.search)
        if n != 1: raise Hold(f"DIFFEDIT_SEARCH_{'MISSING' if n == 0 else 'AMBIGUOUS'}:{p}")
        secrets_guard.assert_clean(e.replace, "diffedit")
        work[p] = work[p].replace(e.search, e.replace, 1); changed.add(p)
    out = {}
    for p in sorted(changed):
        if p.endswith(".py"):
            try: ast.parse(work[p])
            except SyntaxError as ex: raise Hold(f"DIFFEDIT_SYNTAX:{p}:{ex.lineno}")
        out[p] = {"base_sha": base[p], "result_sha": sha256_text(work[p]), "text": work[p]}
    return out


def repo_map(files: dict, max_lines: int = 400) -> str:
    """Компактная карта репозитория: файл -> классы/функции с сигнатурами (только ast, без исполнения)."""
    lines = []
    for p in sorted(files):
        if not p.endswith(".py"): continue
        try: tree = ast.parse(files[p])
        except SyntaxError: lines.append(f"{p}: <syntax error>"); continue
        lines.append(f"{p}:")
        for n in tree.body:
            if isinstance(n, ast.ClassDef):
                lines.append(f"  class {n.name}")
                lines += [f"    def {m.name}({', '.join(a.arg for a in m.args.args)})" for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lines.append(f"  def {n.name}({', '.join(a.arg for a in n.args.args)})")
    return "\n".join(lines[:max_lines])
