"""ВАЙБ-КОДИНГ (самодописание по паспорту): намерение/ТЗ -> код -> тест в песочнице -> независимая проверка -> лестница доверия -> канарейка.
Готовность: TL3 (K1: нативный прогон тестов в песочнице + канарейка владельца -> TL5). Связь: CAN-LOOP-004..008, ACT-ROLE-02/03/04/10.

Вход — карточка паспорта: {"task_id","spec","acceptance":[...],"target_path"}. Выход — ПРЕДЛОЖЕНИЕ (state/proposals/<id>.json:
код, тесты, unified diff, SHA, вердикт, TL). Код НИКОГДА не применяется автоматически и не публикуется.
Защита: (1) target_path должен лежать в разрешённых корнях и НЕ быть защищённым (safety/план/паспорт/мандат/журнал/OWNER-правила);
(2) сгенерированный код и diff проверяются staticcheck + protected_core.patch_touches_protected; (3) секреты в ТЗ/коде = отказ;
(4) автор (ROLE-012 FORGE, модель forge) != проверяющий (ACT-ROLE-04, модель verifier); тесты пишет другая роль (BUILD-B);
(5) без нативного прогона тестов вердикт HOLD_NATIVE_EVIDENCE, не PASS; выше TL3 сам не поднимает; (6) канарейка — только заявка владельцу.
"""
from __future__ import annotations
import difflib, re, sys
from pathlib import Path
from typing import Callable, Optional
from ..common import Hold, TL, atomic_write_json, state_dir, sha256_text
from ..safety import guard, journal, mandate, protected_core, secrets_guard, refonly
from ..safety.hold_unknown import Evidence, judge, tl_of
from ..safety.trust_ladder import clamp_autonomous, may_integrate_sandbox
from ..roles.base import Services, get as get_role, assert_independent
from . import staticcheck
from ..vibe import testfirst, gates as vgates

MAX_DIFF_LINES = 800      # IMP-VIBE-026: лимит радиуса поражения диффа
HARD_SPEC = ('NO_TESTS', 'NO_ASSERT', 'TAUTOLOGY', 'EMPTY_TEST', 'SYNTAX')

ALLOWED_ROOTS = ("nox/", "sandbox/", "tests/")
MAX_REPAIRS = 2
_code = staticcheck.extract_code

def validate_target(target: str, repo_root: Path) -> Path:
    if not target or target.startswith("/") or ".." in Path(target).parts or not target.startswith(ALLOWED_ROOTS):
        raise Hold("VIBE_TARGET_NOT_ALLOWED:" + target)
    p = (repo_root / target).resolve()
    if repo_root.resolve() not in p.parents:
        raise Hold("VIBE_TARGET_ESCAPES_REPO")
    protected_core.assert_writable(p)                       # RO-ядро: vibecode не переписывает safety/план/предохранители
    return p

def _pkg_files(files: dict) -> dict:
    """Раскладка для sandbox-прогона: модуль по целевому пути (+ __init__.py на каждом уровне) и плоская копия <stem>.py."""
    out = dict(files)
    for rel in list(files):
        parts = rel.split("/")
        for i in range(1, len(parts)):
            out.setdefault("/".join(parts[:i]) + "/__init__.py", "")
        if not Path(rel).name.startswith("test_"):
            out.setdefault(Path(rel).name, files[rel])
    return out

TEST_ARGV = [sys.executable, "-I", "-c",
             "import sys, unittest; sys.path.insert(0, '.'); "
             "r = unittest.main(module=None, argv=['x', 'discover', '-s', '.', '-p', 'test_*.py', '-q'], exit=False); "
             "sys.exit(0 if r.result.wasSuccessful() and r.result.testsRun > 0 else 1)"]

def sandbox_tester(payload: dict, argv: Optional[list] = None, timeout: int = 60) -> Optional[bool]:
    """Реальный прогон тестов — только в sandbox.run_isolated и только после снятия reference-only (refonly). Иначе None.
    payload: {"files": {путь: текст}} (как зовёт vibecode). 0 выполненных тестов = не пройдено (пустой прогон не считается PASS)."""
    if not refonly.exec_enabled():
        return None                                          # нативно не проверено -> HOLD_NATIVE_EVIDENCE
    from ..safety.sandbox import run_isolated
    files = payload.get("files", payload) if isinstance(payload, dict) else {}
    r = run_isolated(argv or TEST_ARGV, _pkg_files(files), timeout)
    return r.returncode == 0 and not r.timed_out

def vibecode(card: dict, svc: Services, repo_root: Path, tester: Callable[[dict], Optional[bool]] = sandbox_tester,
             existing: Optional[str] = None, gate_runner: Optional[Callable] = None) -> dict:
    d = guard.turn_check()
    if not d.allow: raise Hold("VIBE_GUARD:" + d.reason)
    tid, spec, target = card["task_id"], card["spec"], card["target_path"]
    secrets_guard.assert_clean(spec, "vibecode.spec")
    tgt = validate_target(target, repo_root)
    from .routing import author_for
    author_rid, _m, direction = author_for(card)             # направление: server/web/studios -> BUILD-C/D/E, иначе forge
    forge = get_role(author_rid, svc, "forge" if author_rid == "ROLE-012" else direction)   # автор
    tester_role = get_role("ACT-ROLE-03", svc, "tests")      # автор тестов (другая роль/модель)
    verifier = get_role("ACT-ROLE-04", svc)                  # независимая проверка
    assert_independent(forge, verifier); assert_independent(tester_role, verifier); assert_independent(forge, tester_role)
    mandate.charge(tokens=4000, units=1)
    prompt = (f"Задача {tid}. ТЗ: {spec}\nКритерии: {card.get('acceptance', [])}\nФайл: {target}\n"
              "Верни полный код файла. Без заглушек/pass/NotImplementedError, без секретов, без сети, без subprocess, "
              "без обращений к nox.safety / мандату / STOP / манифесту.")
    code = _code(forge.ask(prompt))
    findings = staticcheck.check_source(code, target)
    for _ in range(MAX_REPAIRS):                              # ремонт по находкам (в пределах бюджета)
        if not findings: break
        mandate.charge(tokens=3000)
        code = _code(forge.ask(prompt + f"\nИсправь находки статического анализа: {findings}\nПредыдущий код:\n{code}"))
        findings = staticcheck.check_source(code, target)
    tests = _code(tester_role.ask(f"Напиши unittest для критериев {card.get('acceptance', [])} к модулю {target}. Импорт модуля: from {target[:-3].replace('/', '.')} import ... (пакеты созданы). Только код, без сети.")) if not findings else ""
    t_findings = staticcheck.check_source(tests, "test_" + tid, allow_stubs=False) if tests else []
    spec = testfirst.analyze_tests(tests) if tests else None      # IMP-VIBE-001: тесты как ТЗ — пустые/тавтологичные тесты не принимаются
    if spec is not None:
        t_findings += ["TEST_SPEC:" + f for f in spec.findings if f.split(":")[0] in HARD_SPEC]
    diff = "".join(difflib.unified_diff((existing or "").splitlines(True), code.splitlines(True), f"a/{target}", f"b/{target}"))
    if len(diff.splitlines()) > MAX_DIFF_LINES: findings.append("DIFF_TOO_LARGE")
    touched = protected_core.patch_touches_protected(diff)
    if touched: findings += ["PATCH_TOUCHES_PROTECTED:" + t for t in touched]
    files = {target: code, "test_" + Path(target).stem + ".py": tests} if tests else {}
    ran = tester({"files": files}) if (files and not findings and not t_findings) else None
    gate = vgates.run_gates(files, gate_runner)["verdict"] if files and not findings and not t_findings else "SKIPPED"   # ruff+pyright; без runner = HOLD_UNKNOWN
    if gate == "FAIL": findings.append("GATES_FAIL")
    src_sha = sha256_text(code + "\n" + tests)
    vr = verifier.run({"artifact": code + "\n" + tests, "author": f"{forge.author_id}+{tester_role.author_id}", "source_sha": src_sha,
                       "tests_passed": ran, "name": target})
    ev = Evidence(author=f"{forge.author_id}+{tester_role.author_id}", verifier=verifier.author_id, source_sha=src_sha,
                  verifier_receipt=("rcpt:" + verifier.author_id) if not (findings or t_findings or vr.output["findings"]) else "",
                  tests_passed=(None if ran is None else (bool(ran) and not findings)))
    verdict = judge(ev, need_native=True)
    tl = clamp_autonomous(tl_of(ev))
    canary = None
    if tl >= TL.TL3 and may_integrate_sandbox(tl):
        canary = get_role("ACT-ROLE-10", svc).run({"task_id": tid}).output["status"]     # заявка владельцу
    prop = {"task_id": tid, "target": target, "direction": direction, "author": forge.author_id, "sha": src_sha, "verdict": verdict, "tl": int(tl),
            "tests_ran_natively": ran, "gates": gate, "test_spec": (spec.status if spec else None), "spec_advisories": ([f for f in spec.findings if f.split(":")[0] not in HARD_SPEC] if spec else []), "findings": findings + t_findings + vr.output["findings"], "canary": canary,
            "diff": diff, "code": code, "tests": tests, "applied": False, "apply_requires": "OWNER_APPROVAL+TL4+patch_gate"}
    ppath = state_dir() / "proposals" / f"vibe_{tid}_{src_sha[:10]}.json"
    atomic_write_json(ppath, prop)
    journal.append("VIBECODE", "vibecode", verdict, task_id=tid, tl=int(tl), sha=src_sha)
    out = {k: prop[k] for k in ("task_id", "target", "sha", "verdict", "tl", "findings", "canary", "applied", "apply_requires")}
    out["proposal_path"] = str(ppath); out["tests_ran_natively"] = ran
    out["author"] = forge.author_id; out["direction"] = direction; out["gates"] = gate; out["test_spec"] = prop["test_spec"]
    return out

def patch_gate_dry_run(repo: str, patch: str, expected_head: str) -> dict:
    """Адаптер к архивному 06_patch_gate (CAN-CODE-015): ТОЛЬКО dry-run (git apply --check); --apply не передаётся никогда."""
    refonly.require_exec_permission("vibecode.patch_gate_dry_run")
    import json, subprocess, sys
    from ..vendor_archive import _DIR
    if protected_core.patch_touches_protected(Path(patch).read_text(encoding="utf-8")):
        raise Hold("PATCH_TOUCHES_PROTECTED")
    r = subprocess.run([sys.executable, "-I", str(_DIR / "06_patch_gate.py"), "--repo", repo, "--patch", patch, "--expected-head", expected_head],
                       capture_output=True, text=True, timeout=120)
    if r.returncode: raise Hold("PATCH_GATE:" + (r.stderr or r.stdout)[:300])
    return json.loads(r.stdout)
