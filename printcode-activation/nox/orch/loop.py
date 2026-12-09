"""ACT-LOOP (= CAN-LOOP-001..016): ЦЕНТРАЛЬНЫЙ контур осознанного самодописания 24/7. Готовность: TL3 (K1: оборот на живой очереди).

Один ID за оборот (13 шагов плана):
 1 PICK (value/effort+DAG) · 2 Step0 · 3 допуск ресурсов (чат первым, ступень 1->3->6->10->15) · 4 атомарный захват ID ·
 5 сборка в песочнице A/B (каждый свою часть) · 6 перекрёстная проверка + независимая VERIFY (автор != проверяющий) ·
 7 лестница доверия (без нативного доказательства — HOLD_UNKNOWN/HOLD_NATIVE_EVIDENCE, не PASS) · 8 COMBANK-квитанция ·
 9 S03: интеграция только в sandbox-ветку; main — только TL>=4 и владелец · 10 канарейка под владельцем (заявка) ·
 11 запись в неизменяемый журнал · 12 рефлексия (само-мониторинг + мета-слой -> предложения) · 13 следующий ID.
Предохранители проверяются КАЖДЫЙ оборот (guard.turn_check): STOP, мандат TTL+бюджет, dead-man, целостность журнала и ядра.
НЕ делает: не запускается при импорте, не пишет в защищённое ядро, не применяет предложения мета-слоя, не раздувает права.
Запуск (после снятия HOLD владельцем): NoxLoop(...).run_forever(); в reference-only режиме все эффекты закрыты refonly.
"""
from __future__ import annotations
import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Callable, Optional
from ..common import Hold, TL, sha256_text, read_json, state_dir, atomic_write_json
from ..safety import guard, journal, mandate, stop
from ..safety.hold_unknown import Evidence, judge, tl_of
from ..safety.trust_ladder import clamp_autonomous, may_integrate_sandbox, may_integrate_main
from ..roles.base import Services, get as get_role, assert_independent
from . import resource_gate, staticcheck
from .meta import SelfModel, SelfMonitor, MetaLayer
from .taskadmin import TaskAdmin

@dataclass
class TurnResult:
    status: str                    # IDLE|DONE|HOLD|STOPPED|SAFE_MODE|ERROR|YIELD
    task_id: str = ""
    verdict: str = ""
    tl: int = 0
    detail: dict = field(default_factory=dict)

Tester = Callable[[dict], Optional[bool]]     # None = нативно не проверено

def owner_step_cap() -> int:
    """Потолок ступени 1/3/6/10/15 от владельца: state/STEP_CAP (целое). Нет файла/мусор = 1 (fail-closed к минимуму)."""
    try:
        v = int((state_dir() / "STEP_CAP").read_text().strip())
    except (OSError, ValueError):
        return 1
    return max(0, min(v, 15))

class NoxLoop:
    def __init__(self, svc: Services, admin: TaskAdmin, metrics_fn: Callable[[], "resource_gate.Metrics"],
                 tester: Optional[Tester] = None, reflect_every: int = 5, hold_cooldown_turns: int = 10,
                 card_fn: Optional[Callable[[str], dict]] = None, repo_root: Optional[Path] = None, name: str = "loop",
                 step_cap_fn: Optional[Callable[[], int]] = None, opguards=None, step0_sources=None, step0_depth: int = 3, step0_reviewer=None):
        self.svc, self.admin, self.metrics_fn = svc, admin, metrics_fn
        self.card_fn = card_fn or (lambda tid: {})              # паспорт -> карточка (nox.passport.queue.make_card_fn)
        self.repo_root = Path(repo_root) if repo_root else None  # куда владелец применяет предложения (только чтение для диффа)
        self.name = name
        self.opguards = opguards                           # nox.orch.opguards.OpGuards | None (None = стражи выключены)
        self.step_cap_fn = step_cap_fn or owner_step_cap
        self.tester = tester or (lambda art: None)         # по умолчанию нативных тестов нет -> HOLD_NATIVE_EVIDENCE
        self.ladder = resource_gate.Ladder(1)
        from ..roles.base import REGISTRY
        self.selfmodel = SelfModel(sorted(REGISTRY), lambda: self.ladder.step)
        self.monitor, self.meta = SelfMonitor(), MetaLayer()
        self.reflect_every, self.cooldown = reflect_every, hold_cooldown_turns
        self._held: dict = {}                              # task_id -> оборотов до повторной попытки
        from .step0cascade import Sources
        self.step0_sources, self.step0_depth, self.step0_reviewer = step0_sources or Sources(), step0_depth, step0_reviewer
        self.turn_no = 0
        self.proposals: list = []

    # ---- один оборот ----
    def run_turn(self) -> TurnResult:
        t0 = time.time(); self.turn_no += 1
        d = guard.turn_check()                                                  # ACT-SAFE-01/02/06/07/09
        if not d.allow:
            r = TurnResult("STOPPED" if d.mode == "STOPPED" else d.mode, detail={"reason": d.reason})
            self.monitor.record(r.status, time.time() - t0, d.reason); return r
        try:
            r = self._turn()
        except Hold as h:
            r = TurnResult("HOLD", detail={"reason": str(h)})
        except Exception as e:                                                  # любое неожиданное = ERROR, не падение контура
            journal.append("LOOP_ERROR", "loop", type(e).__name__); r = TurnResult("ERROR", detail={"error": type(e).__name__})
        dt = time.time() - t0
        if self.opguards is not None:
            self.opguards.record_turn(0, r.task_id, dt, r.status in ("DONE", "HOLD") and bool(r.task_id))
        try: mandate.charge(seconds=dt, units=1)
        except Hold as h:
            r.detail["mandate"] = str(h)
        self.monitor.record(r.status, dt, r.detail.get("reason", ""))
        self._held = {k: v - 1 for k, v in self._held.items() if v > 1}
        self.selfmodel.persist()
        if self.turn_no % self.reflect_every == 0:                              # шаг 12: рефлексия
            self.proposals += self.meta.reflect(self.monitor.stats())
            for a in self.monitor.anomalies(): journal.append("ANOMALY", "monitor", a)
        return r

    def _turn(self) -> TurnResult:
        m = self.metrics_fn()                                                   # 3: допуск ресурсов
        cap = self.step_cap_fn()                                       # потолок ступени задаёт владелец (state/STEP_CAP)
        step = min(self.ladder.update(m), cap)
        self.ladder.step = min(self.ladder.step, max(cap, 1))
        if m.chat_busy: return TurnResult("YIELD", detail={"reason": "CHAT_FIRST", "step": step})
        if step == 0: raise Hold("RESOURCES_NOT_ADMITTED_OR_STEP_CAP_0")
        if self.opguards is not None:                                           # стражи под флагами владельца (без флагов — выключены)
            og = self.opguards.pre_turn()
            if og: return TurnResult(og[0], detail={"reason": og[1]})
        pick = get_role("ACT-ROLE-01", self.svc).run({"blocked": list(self._held)}).output     # 1-2
        if not pick.get("pick"): return TurnResult("IDLE")
        card = pick["pick"]; tid, rev = card["task_id"], card["revision"]
        card = {**card, **self.card_fn(tid)}                                    # карточка паспорта (потребность, критерий, target_path)
        try:
            a = self.admin.claim(tid, rev, self.name)                           # 4: атомарный захват
        except Hold as h:
            if str(h) in ("TASK_NOT_OPEN", "CLAIM_FENCE_REFUSED"):
                return TurnResult("YIELD", tid, detail={"reason": "CLAIM_CONTENTION"})   # другой воркер взял — это не ошибка
            raise
        released = False
        from . import step0cascade
        try:
            s0 = step0cascade.run(tid, rev, card, self.step0_sources, depth=self.step0_depth, reviewer=self.step0_reviewer)   # 2: осознанный Шаг 0 (>=3 прохода)
            step0cascade.require(s0)                                            # Шаг 0 нельзя пропустить: без доказательства сборка не начинается
            built = self._build_vibe(tid, card) if card.get("target_path") else self._build(tid, rev, card)   # 5-6
            ev = built["evidence"]
            verdict = judge(ev, need_native=True)                               # 7: PASS только с нативным доказательством
            tl = clamp_autonomous(tl_of(ev))
            rcpt = journal.combank_receipt(tid, f"turn {self.turn_no}: {verdict}", ev.source_sha, ev.verifier)   # 8
            integ = None
            if may_integrate_sandbox(tl) and not built["findings"]:             # 9
                integ = get_role("ACT-ROLE-05", self.svc).run({"task_id": tid, "parts": built["parts"]}).output["plan"]
                integ["main_allowed"] = may_integrate_main(tl)
            canary = None
            if integ and tl >= TL.TL3:                                          # 10: только заявка владельцу
                canary = get_role("ACT-ROLE-10", self.svc).run({"task_id": tid}).output["status"]
            if verdict == "PASS":
                self.admin.complete(a, rcpt["hash"], ok=True)
            elif verdict == "HOLD_NATIVE_EVIDENCE" and tl >= TL.TL3 and not built["findings"]:
                self.admin.finish(a, "PROPOSED", rcpt["hash"])                   # предложение TL3: ждёт нативного принятия владельцем
                if built.get("proposal_path") is None:
                    built["proposal_path"] = self._persist_proposal(tid, built, ev, int(tl))
            else:
                self.admin.complete(a, "", ok=False); released = True
                self._held[tid] = self.cooldown                                 # не крутимся на том же ID
            journal.append("LOOP_TURN", "loop", verdict, task_id=tid, tl=int(tl), step0=s0["sha"], step0_cascade=s0["cascade"]["sha"])   # 11
            return TurnResult("DONE" if verdict == "PASS" else "HOLD", tid, verdict, int(tl),
                              {"reason": verdict, "integration": integ, "canary": canary, "findings": built["findings"],
                               "proposal": built.get("proposal_path")})
        except BaseException:
            if not released:
                try: self.admin.complete(a, "", ok=False)
                except Hold: pass
            raise

    def _build(self, tid: str, rev: str, card: dict) -> dict:
        from ..roles.act_roles import split_parts
        pa, pb = split_parts({"task_id": tid, **card})
        A, B = get_role("ACT-ROLE-02", self.svc, "a"), get_role("ACT-ROLE-03", self.svc, "b")
        ra = A.run({"task_id": tid, "part": pa}); rb = B.run({"task_id": tid, "part": pb})
        # перекрёстная проверка: A проверяет B, B проверяет A (проверяющие — разные экземпляры/модели от автора артефакта)
        findings = []
        for art, author in ((ra, A), (rb, B)):
            findings += staticcheck.check_source(art.output["artifact"], f"{tid}:{art.author}")
        V = get_role("ACT-ROLE-04", self.svc)                                   # независимая проверка (не автор)
        assert_independent(A, V); assert_independent(B, V)
        both = ra.output["artifact"] + "\n" + rb.output["artifact"]
        src_sha = sha256_text(both)
        tests = self.tester({"task_id": tid, "artifacts": [ra.output["artifact"], rb.output["artifact"]]})
        vr = V.run({"artifact": both, "author": f"{A.author_id}+{B.author_id}", "source_sha": src_sha, "tests_passed": tests, "name": tid})
        ev = Evidence(author=f"{A.author_id}+{B.author_id}", verifier=V.author_id, source_sha=src_sha,
                      verifier_receipt=("rcpt:" + V.author_id) if not vr.output["findings"] else "",
                      native_receipt="", tests_passed=(None if tests is None else (bool(tests) and not findings)))
        return {"evidence": ev, "findings": findings + vr.output["findings"],
                "parts": [{"files": {f"sandbox/{tid}_a.py": ra.output["artifact"]}, "author": A.author_id},
                          {"files": {f"sandbox/{tid}_b.py": rb.output["artifact"]}, "author": B.author_id}]}

    def _build_vibe(self, tid: str, card: dict) -> dict:
        """Паспортная задача: forge(ROLE-012) пишет модуль, BUILD-B пишет тесты, VERIFY проверяет, тесты — только в sandbox.
        Автор != проверяющий; нативный прогон тестов — через tester (sandbox_tester закрыт refonly). Результат — предложение, не применение."""
        from . import vibecode
        root = self.repo_root or Path(".")
        tgt = card["target_path"]; existing = None
        try:
            f = (root / tgt)
            existing = f.read_text(encoding="utf-8") if f.is_file() else None
        except OSError:
            existing = None
        res = vibecode.vibecode({**{k: card[k] for k in ("task_id", "spec", "acceptance", "target_path")}, "direction": card.get("direction", "")}, self.svc, root,
                                tester=(lambda payload: self.tester({"task_id": tid, **payload})), existing=existing)
        prop = read_json(res["proposal_path"], default={}) or {}
        ev = Evidence(author=f"{res['author']}+ACT-ROLE-03#tests", verifier="ACT-ROLE-04#a", source_sha=res["sha"],
                      verifier_receipt=("rcpt:ACT-ROLE-04#a" if not res["findings"] else ""), native_receipt="",
                      tests_passed=(None if res["tests_ran_natively"] is None else bool(res["tests_ran_natively"]) and not res["findings"]))
        parts = [{"files": {tgt: prop.get("code", "")}, "author": res["author"]}]
        if prop.get("tests"):
            parts.append({"files": {"tests/test_" + Path(tgt).stem + ".py": prop["tests"]}, "author": "ACT-ROLE-03#tests"})
        return {"evidence": ev, "findings": res["findings"], "parts": parts, "proposal_path": res["proposal_path"]}

    def _persist_proposal(self, tid: str, built: dict, ev, tl: int) -> str:
        p = state_dir() / "proposals" / f"loop_{tid}_{ev.source_sha[:10]}.json"
        atomic_write_json(p, {"task_id": tid, "tl": tl, "sha": ev.source_sha, "applied": False,
                              "apply_requires": "OWNER_APPROVAL+TL4+patch_gate", "parts": built["parts"]})
        return str(p)

    # ---- 24/7 ----
    def run_forever(self, max_turns: Optional[int] = None, sleep: Callable[[float], None] = time.sleep) -> str:
        """Крутить обороты. Любая остановка по предохранителю — выход и ожидание владельца (без авто-обхода)."""
        from ..safety import refonly
        refonly.require_exec_permission("loop.run_forever")
        idle = 0
        while max_turns is None or self.turn_no < max_turns:
            r = self.run_turn()
            if r.status in ("STOPPED", "SAFE_MODE") or r.detail.get("mandate"):
                return "WAITING_OWNER:" + (r.detail.get("reason") or r.detail.get("mandate", ""))
            idle = idle + 1 if r.status in ("IDLE", "YIELD", "HOLD") else 0
            sleep(min(300, 2 ** min(idle, 8)) if idle else 1)
        return "MAX_TURNS"
