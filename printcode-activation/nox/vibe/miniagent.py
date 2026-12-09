"""IMP-VIBE-002: mini-SWE-agent — минимальный ограниченный агентный цикл (эталон). Готовность: TL1 (клон, фейковый бэкенд); нативный прогон — K1.

Цикл: backend(messages)->текст; в ответе РОВНО одно действие:
  * блоки SEARCH/REPLACE (diffedit)  -> правка В ПАМЯТИ (не на диск);
  * `RUN: <argv через пробел>`       -> команда только из белого списка, только через переданный runner (песочница), вывод усекается;
  * `DONE`                           -> конец; успех лишь если последний RUN-тест прошёл (иначе HOLD_NATIVE_EVIDENCE, не PASS).
Границы: max_steps, max_chars вывода, STOP/мандат проверяются на КАЖДОМ шаге (fail-closed), защищённое ядро/выход из корня/секреты блокирует diffedit,
shell-метасимволы запрещены, runner=None => RUN не исполняется (HOLD). Агент не пишет на диск и не расширяет себе права: результат — предложение.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Optional
from ..common import Hold
from ..safety import guard
from . import diffedit

ALLOWED_CMDS = (("python3", "-m", "pytest"), ("python3", "-m", "unittest"), ("ruff", "check"), ("pyright",))
FORBIDDEN_CHARS = set(";&|`$<>\n\\")
MAX_STEPS = 12
MAX_OUT = 4000
Runner = Callable[[list, dict], tuple]       # (argv, files) -> (rc, output)


@dataclass
class AgentResult:
    status: str                              # DONE_TESTS_PASS | HOLD_NATIVE_EVIDENCE | HOLD_NO_PROGRESS | HOLD_STEP_LIMIT | HOLD_STOP | HOLD_ERROR:<код>
    files: dict = field(default_factory=dict)      # итоговые тексты изменённых файлов
    trace: list = field(default_factory=list)      # [{"step","action","detail"}]
    steps: int = 0


def parse_action(text: str):
    t = (text or "").strip()
    if "<<<<<<< SEARCH" in t: return "edit", t
    first = t.splitlines()[0].strip() if t else ""
    if first.startswith("RUN:"): return "run", first[4:].strip()
    if first == "DONE": return "done", ""
    raise Hold("AGENT_BAD_ACTION")


def check_cmd(cmd: str) -> list:
    if not cmd or any(c in FORBIDDEN_CHARS for c in cmd): raise Hold("AGENT_CMD_METACHAR")
    argv = cmd.split()
    if not any(tuple(argv[:len(a)]) == a for a in ALLOWED_CMDS): raise Hold("AGENT_CMD_NOT_ALLOWED")
    if any(x.startswith("/") or ".." in x.split("/") for x in argv[2:]): raise Hold("AGENT_CMD_PATH")
    return argv


def run_agent(task: str, files: dict, backend: Callable, runner: Optional[Runner] = None, max_steps: int = MAX_STEPS, root: str = ".") -> AgentResult:
    msgs = [{"role": "system", "content": "Одно действие за шаг: SEARCH/REPLACE-блоки | RUN: <cmd> | DONE."}, {"role": "user", "content": task + "\n\n" + diffedit.repo_map(files)}]
    cur = dict(files); changed = {}; res = AgentResult("HOLD_STEP_LIMIT"); last_rc = None; edited_since_run = False
    for step in range(1, max(1, min(max_steps, MAX_STEPS)) + 1):
        d = guard.turn_check()                                       # STOP/мандат/сердцебиение — каждый шаг
        if not d.allow: res.status = "HOLD_STOP"; res.steps = step - 1; res.files = changed; return res
        reply = backend(msgs); res.steps = step
        try:
            kind, arg = parse_action(reply)
            if kind == "edit":
                out = diffedit.apply_edits(cur, diffedit.parse_blocks(arg), root)
                for p, v in out.items(): cur[p] = v["text"]; changed[p] = v["text"]
                edited_since_run = True; obs = "edited:" + ",".join(sorted(out)); res.trace.append({"step": step, "action": "edit", "detail": sorted(out)})
            elif kind == "run":
                argv = check_cmd(arg)
                if runner is None: raise Hold("AGENT_NO_RUNNER")
                rc, out = runner(argv, dict(cur)); last_rc = rc; edited_since_run = False
                obs = f"rc={rc}\n" + str(out)[-MAX_OUT:]; res.trace.append({"step": step, "action": "run", "detail": {"argv": argv, "rc": rc}})
            else:
                res.trace.append({"step": step, "action": "done", "detail": ""}); res.files = changed
                res.status = "DONE_TESTS_PASS" if (last_rc == 0 and not edited_since_run) else "HOLD_NATIVE_EVIDENCE"; return res
        except Hold as h:
            obs = "ERROR:" + str(h); res.trace.append({"step": step, "action": "error", "detail": str(h)})
            if str(h) in ("AGENT_NO_RUNNER",): res.status = "HOLD_ERROR:AGENT_NO_RUNNER"; res.files = changed; return res
        msgs += [{"role": "assistant", "content": reply}, {"role": "user", "content": obs}]
    res.files = changed; return res
