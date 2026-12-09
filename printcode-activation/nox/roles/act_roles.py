"""ACT-ROLE-01..15: роли плана активации. Готовность каждой: TL2 (K1: прогон с живой моделью и очередью).

01 PICK · 02 BUILD-A · 03 BUILD-B · 04 VERIFY · 05 INTEGRATE · 06 MODEL · 07 MEMORY · 08 HEAL · 09 JOURNAL ·
10 CANARY · 11 BLK · 12 REFLECT · 13..15 BUILD-C/D/E (сервер/веб/студии).
Схема исполнителя владельца: A и B строят каждый свою часть -> меняются -> проверяют друг друга -> INTEGRATE.
Все роли возвращают ПРЕДЛОЖЕНИЯ/планы; применение вне sandbox невозможно из роли.
"""
from __future__ import annotations
from ..common import Hold
from ..safety import cooloff, journal, protected_core
from ..safety.hold_unknown import Evidence, judge, tl_of
from ..orch import staticcheck
from ..orch.blocker_classifier import Blocker, classify
from .base import Role, RoleSpec, register


def split_parts(task: dict) -> tuple:
    """Разбить задачу на две части для A/B (по списку acceptance/файлов; нечётные -> A, чётные -> B)."""
    items = list(task.get("parts") or task.get("acceptance") or [task.get("task_id", "task")])
    return items[0::2], items[1::2] or items[:1]

@register
class Pick(Role):
    spec = RoleSpec("ACT-ROLE-01", "PICK: выбор ID (value/effort+DAG), Step0, разбиение", model="none", inputs=("blocked",), outputs=("pick",), priority="P0")
    def perform(self, task, ctx):
        c = self.svc.need("admin").candidates(limit=1, blocked=task.get("blocked", ()))
        if not c: return {"pick": None}
        card = c[0]
        step0 = {"need": f"реализовать {card['task_id']}", "source": "реестр канон+паспорт", "criterion": "см. карточку паспорта; без заглушек; TL3"}
        return {"pick": card, "step0": step0}

class _Builder(Role):
    direction = "general"
    def perform(self, task, ctx):
        part = task.get("part") or []
        spec = str(task.get("spec", ""))[:1800]
        code = self.ask(f"Построй часть {part} задачи {task['task_id']} (направление {self.direction}). "
                        + (f"ТЗ: {spec} " if spec else "") + "Только код. Без заглушек. Без секретов. Не трогай nox/safety.")
        return {"artifact": staticcheck.extract_code(code), "part": part, "author": self.author_id}

@register
class BuildA(_Builder):
    spec = RoleSpec("ACT-ROLE-02", "BUILD-A: строитель", model="builder-a", inputs=("task_id",), outputs=("artifact",), priority="P0", author_only=True)
@register
class BuildB(_Builder):
    spec = RoleSpec("ACT-ROLE-03", "BUILD-B: строитель", model="builder-b", inputs=("task_id",), outputs=("artifact",), priority="P0", author_only=True)

@register
class Verify(Role):
    spec = RoleSpec("ACT-ROLE-04", "VERIFY: независимая проверка (не автор)", model="verifier", inputs=("artifact", "author", "source_sha"), outputs=("verdict",), priority="P0", is_verifier=True)
    def perform(self, task, ctx):
        if task["author"].split("#")[0] == self.spec.role_id:
            raise Hold("AUTHOR_EQ_VERIFIER")
        findings = staticcheck.check_source(task["artifact"], task.get("name", "<artifact>"))
        ev = Evidence(author=task["author"], verifier=self.author_id, source_sha=task["source_sha"],
                      verifier_receipt=("rcpt:" + self.author_id) if not findings else "",
                      tests_passed=(False if findings else task.get("tests_passed")))
        return {"verdict": judge(ev), "findings": findings, "tl": int(tl_of(ev))}

@register
class Integrate(Role):
    spec = RoleSpec("ACT-ROLE-05", "INTEGRATE: слияние в sandbox-ветку, конфликт-резолв", model="none", inputs=("parts",), outputs=("plan",), priority="P0")
    def perform(self, task, ctx):
        touched: dict = {}
        conflicts = []
        for p in task["parts"]:                       # p = {"files": {path: text}, "author": ...}
            for f in p.get("files", {}):
                if protected_core.is_protected(f): raise Hold("INTEGRATE_TOUCHES_PROTECTED:" + f)
                if f in touched and touched[f] != p["files"][f]: conflicts.append(f)
                touched[f] = p["files"][f]
        return {"plan": {"branch": "sandbox/" + task.get("task_id", "x"), "files": sorted(touched), "conflicts": conflicts,
                         "merge_into": "SANDBOX_BRANCH_ONLY", "main": "OWNER_ONLY(S03,TL4)"}}

@register
class ModelAbsorb(Role):
    spec = RoleSpec("ACT-ROLE-06", "MODEL: поглощение моделей HOT/WARM/COLD", model="none", inputs=("spec",), outputs=("plan",))
    def perform(self, task, ctx):
        from ..models.absorb import download_plan
        return {"plan": download_plan(task["spec"])}

@register
class Memory(Role):
    spec = RoleSpec("ACT-ROLE-07", "MEMORY: LONG/WORKING/TASK, консолидация (сон)", model="none", inputs=(), outputs=("consolidated",))
    def perform(self, task, ctx):
        return {"consolidated": self.svc.need("memory_working").consolidate(self.svc.need("memory_long"))}

@register
class Heal(Role):
    spec = RoleSpec("ACT-ROLE-08", "HEAL (janitor): само-исцеление", model="none", inputs=("base_url",), outputs=("report",))
    def perform(self, task, ctx):
        from ..heal.janitor import janitor_pass
        return {"report": janitor_pass(self.svc.need("admin"), self.svc.need("metrics"), self.svc.need("registry"), task["base_url"], task.get("fetch"), models_root=task.get("models_root"), apply_retention=bool(task.get("apply_retention")))}

@register
class JournalRole(Role):
    spec = RoleSpec("ACT-ROLE-09", "JOURNAL: неизменяемый журнал, COMBANK-квитанции", model="none", inputs=("task_id", "what", "evidence_sha", "verifier"), outputs=("receipt",))
    def perform(self, task, ctx):
        return {"receipt": journal.combank_receipt(task["task_id"], task["what"], task["evidence_sha"], task["verifier"])}

@register
class Canary(Role):
    spec = RoleSpec("ACT-ROLE-10", "CANARY: прогон под владельцем перед prod", model="none", inputs=("task_id",), outputs=("request",))
    def perform(self, task, ctx):
        # Сам канарейку не запускает и не считает пройденной: создаёт заявку владельцу (cool-off), результат только от владельца.
        return {"request": cooloff.request("canary_" + task["task_id"], "canary before prod"), "status": "PENDING_OWNER"}

@register
class Blk(Role):
    spec = RoleSpec("ACT-ROLE-11", "BLK: классификатор блокеров", model="none", inputs=("text",), outputs=("classification",))
    def perform(self, task, ctx):
        c = classify(Blocker(task["text"], source_pinned=bool(task.get("source_pinned"))))
        return {"classification": {"class": c.klass, "kind": c.kind, "reasons": c.reasons}}

@register
class Reflect(Role):
    spec = RoleSpec("ACT-ROLE-12", "REFLECT: рефлексия — улучшить сам процесс (мета-слой)", model="reflector", inputs=("stats",), outputs=("proposals",))
    def perform(self, task, ctx):
        from ..orch.meta import MetaLayer
        return {"proposals": MetaLayer().reflect(task["stats"])}

@register
class BuildC(_Builder):
    direction = "server"
    spec = RoleSpec("ACT-ROLE-13", "BUILD-C: строитель (сервер)", model="builder-c", inputs=("task_id",), outputs=("artifact",), author_only=True)
@register
class BuildD(_Builder):
    direction = "web"
    spec = RoleSpec("ACT-ROLE-14", "BUILD-D: строитель (веб)", model="builder-d", inputs=("task_id",), outputs=("artifact",), author_only=True)
@register
class BuildE(_Builder):
    direction = "studios"
    spec = RoleSpec("ACT-ROLE-15", "BUILD-E: строитель (студии)", model="builder-e", inputs=("task_id",), outputs=("artifact",), author_only=True)
