"""ROLE-001..030 паспорта NOX: по классу на роль (ROLE_001 ... ROLE_030). Готовность каждой: TL2 (K1: прогон с моделью).

Карточка роли (паспорт): модель, вход -> выход, приоритет P?, гейт G?. Таблица ниже сгенерирована из паспорта (заголовки ROLE-0NN).
Особые роли имеют собственную логику (perform): 001, 002, 009/010 (консилиум), 013 (QA/безопасность), 028 (ресурсы), 029 (страж).
Роли с побочными эффектами (016 обучение, 021 оператор, 027 интеграции, 019 перевод-публикация) возвращают только ПРЕДЛОЖЕНИЯ:
исполнение — через владельца (TRAIN_OK / OWNER-очередь). Автор != проверяющий: проверяющие роли помечены is_verifier.
"""
from __future__ import annotations
from ..common import Hold
from ..safety import guard
from ..orch import staticcheck
from .base import Role, RoleSpec, register

TABLE = [
    ("001", 'Директор целей / Mission Director', "P0", "G1", "none", False, False),
    ("002", 'Интерфейс штатной очереди / Task Steward', "P0", "G1", "none", False, False),
    ("003", 'Хранитель доказательной суперпамяти / S03 Memory', "P0", "G2", "none", False, False),
    ("004", 'Личность и эмоциональная грамотность / Character', "P1", "G2", "chat-warm", False, False),
    ("005", 'Разведчик интернета / Web Scout', "P0", "G4", "scout", False, False),
    ("006", 'Независимый фактчекер / Evidence Auditor', "P0", "G4", "auditor", True, False),
    ("007", 'Эксперт гипотез A / Independent Advisor', "P0", "G4", "advisor-a", False, False),
    ("008", 'Контраргументатор B / Adversarial Advisor', "P0", "G4", "advisor-b", False, False),
    ("009", 'Судья / Independent JUDGE', "P0", "G4", "judge", True, False),
    ("010", 'Дирижёр консилиума / Council Coordinator', "P0", "G4", "none", False, False),
    ("011", 'Архитектор и SCOUT исходников / Repository Scout', "P0", "G4", "repo-scout", False, False),
    ("012", 'Инженер FORGE / Implementation Builder', "P0", "G4", "forge", False, False),
    ("013", 'Инженер QA и безопасности / Test & Security Reviewer', "P0", "G4", "qa-sec", True, False),
    ("014", 'Инженер выпуска и надёжности / SRE Release Guardian', "P0", "G0-G2", "none", True, False),
    ("015", 'Исследователь самопереписывания / Mutation Scientist', "P1", "G4", "mutation", False, False),
    ("016", 'Учёный обучения и дистилляции / Distillation Trainer', "P1", "G2", "trainer", False, True),
    ("017", 'Писатель и архитектор историй / Story Author', "P1", "G5", "writer", False, False),
    ("018", 'Редакционная коллегия и хранитель Book Bible / Editor', "P1", "G5", "editor", False, False),
    ("019", 'Присяжный переводчик и эксперт макета / Sworn Translator', "P0", "G5", "translator", False, True),
    ("020", 'Юридический исследователь / Legal Evidence Analyst', "P1", "G5", "legal", False, False),
    ("021", 'Оператор браузера и Windows / Computer Operator', "P0", "G5", "operator", False, True),
    ("022", 'Аналитик данных / Data Scientist', "P1", "G5", "data", False, False),
    ("023", 'Документалист и презентационный редактор / Artifact Publisher', "P1", "G5", "docs", False, False),
    ("024", 'Продуктовый дизайнер и UI инженер / UI Experience', "P1", "G5", "ui", False, False),
    ("025", 'Зрение и фоторедактор / Vision-Image Engineer', "P1", "G5", "vision", False, False),
    ("026", 'Видео, голос и аудио-продюсер / Media Producer', "P1", "G5", "media", False, False),
    ("027", 'Интеграции, календарь и автоматизация / Workflow Operator', "P1", "G5", "workflow", False, True),
    ("028", 'Интендант моделей и ресурсов / Model+GPU Broker Auditor', "P0", "G3", "none", False, False),
    ("029", 'Страж безопасности, прав и восстановления / Safety Guardian', "P0", "G4", "guardian", True, False),
    ("030", 'Учитель навыков и наставник / Learning Tutor', "P2", "G5", "tutor", False, False),
]

def _make(n, title, prio, gate, model, is_ver, side):
    spec = RoleSpec(f"ROLE-{n}", title, model=model, inputs=("task",), outputs=("result",), priority=prio, gate=gate,
                    is_verifier=is_ver, author_only=not is_ver)
    attrs = {"spec": spec, "side_effect_proposal_only": side}
    cls = type(f"ROLE_{n}", (Role,), attrs)
    return register(cls)

CLASSES = {}
for _row in TABLE:
    CLASSES["ROLE-" + _row[0]] = _make(*_row)
globals().update({c.__name__: c for c in CLASSES.values()})


def _no_model(cls):
    cls.spec.model = "none"; return cls

# --- особая логика ---
class _Proposals(Role):
    def run(self, task, ctx=None):
        r = Role.run(self, task, ctx)
        if getattr(self, "side_effect_proposal_only", False):
            r.output["status"] = "PROPOSAL_ONLY_OWNER_EXECUTES"
        return r
for _c in CLASSES.values():
    if getattr(_c, "side_effect_proposal_only", False):
        _c.run = _Proposals.run

def _r001(self, task, ctx):                          # Директор целей: выбирает цель, не исполняет
    return {"result": {"goal": task["task"], "queue_via": "ROLE-002", "resource_via": "ROLE-028", "verify_via": "ROLE-013", "safety_via": "ROLE-029"}}
CLASSES["ROLE-001"].spec.model = "none"; CLASSES["ROLE-001"].perform = _r001

def _r002(self, task, ctx):                          # Интерфейс штатной очереди
    admin = self.svc.need("admin")
    return {"result": admin.candidates(limit=int(task.get("limit", 5)), blocked=task.get("blocked", ()))}
CLASSES["ROLE-002"].spec.model = "none"; CLASSES["ROLE-002"].perform = _r002

def _r013(self, task, ctx):                          # QA и безопасность
    f = staticcheck.check_source(task["task"] if isinstance(task["task"], str) else task["task"].get("code", ""), "<qa>")
    return {"result": {"findings": f, "verdict": "FAIL" if f else "HOLD_NATIVE_EVIDENCE"}}   # PASS без нативных тестов не выдаём
CLASSES["ROLE-013"].spec.model = "none"; CLASSES["ROLE-013"].perform = _r013

def _r028(self, task, ctx):                          # Интендант моделей и ресурсов
    from ..orch.resource_gate import max_admissible_step
    return {"result": {"max_step": max_admissible_step(self.svc.need("metrics"))}}
CLASSES["ROLE-028"].spec.model = "none"; CLASSES["ROLE-028"].perform = _r028

def _r029(self, task, ctx):                          # Страж безопасности
    d = guard.turn_check()
    return {"result": {"allow": d.allow, "mode": d.mode, "reason": d.reason}}
CLASSES["ROLE-029"].spec.model = "none"; CLASSES["ROLE-029"].perform = _r029

def all_role_ids() -> list:
    return sorted(CLASSES)
