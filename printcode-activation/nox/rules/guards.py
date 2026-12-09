"""K-01 CAN-RULE / K-10 CAN-PRIN: правила и принципы канона как ПРОВЕРКИ (сторожа). Готовность: TL1 (клон; нативное доказательство K1 — TODO).

Каждая функция — чистая проверка: возвращает значение/список нарушений или бросает Hold. Реестр RULE_CARRIERS связывает ID канона с функцией
(используется tools/apply_decisions.py: ID -> COVERED только если носитель существует и покрыт тестом).
"""
from __future__ import annotations
import fcntl, re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from ..common import Hold, state_dir, now

# ---------- статусы: UNKNOWN != FAIL != PASS (RULE-417/398/412/011) ----------
_PASS = {"pass", "passed", "ok", "green", "success", "done_verified"}
_FAIL = {"fail", "failed", "error", "red", "broken"}

def normalize_status(raw) -> str:
    """Нормализация на входе (RULE-412). Нет значения/нет лога/непонятное = UNKNOWN, не PASS и не FAIL."""
    if not isinstance(raw, str): return "UNKNOWN"
    s = raw.strip().lower()
    return "PASS" if s in _PASS else "FAIL" if s in _FAIL else "UNKNOWN"

def no_synthetic_ready(readiness: dict) -> list:
    """RULE-005: READY допустим только с нативным доказательством; synthetic/без источника = нарушение."""
    bad = []
    for name, c in (readiness or {}).items():
        if c.get("state") == "READY" and (c.get("synthetic") or not c.get("native_evidence")):
            bad.append(f"SYNTHETIC_READY:{name}")
    return bad

def done_requires(rec: dict) -> list:
    """RULE-381/105/344: DONE = commit + TaskID + RunID + состав тестов + независимый проверяющий != автор."""
    miss = [k for k in ("commit", "task_id", "run_id", "tests", "acceptance_receipt") if not rec.get(k)]
    if rec.get("verifier") and rec.get("verifier") == rec.get("author"): miss.append("VERIFIER_IS_AUTHOR")
    if not rec.get("verifier"): miss.append("NO_INDEPENDENT_VERIFIER")
    return miss

STAGES = ("SOURCE_PRESENT", "SOURCE_INTEGRATED", "COMPONENT_TESTED", "RUNTIME_VERIFIED", "ACCEPTED_BY_OWNER")

def integration_claim_allowed(stage_flags: dict, claim: str) -> bool:
    """RULE-396/106: слово «интегрировано» — только при SOURCE_INTEGRATED в основной ветке; proposals/staging не считаются."""
    need = {"integrated": ("SOURCE_INTEGRATED",), "tested": ("SOURCE_INTEGRATED", "COMPONENT_TESTED"),
            "verified": ("SOURCE_INTEGRATED", "COMPONENT_TESTED", "RUNTIME_VERIFIED")}.get(claim)
    if need is None: raise Hold("UNKNOWN_CLAIM")
    if stage_flags.get("location") in ("proposals", "staging", "sandbox"): return False
    return all(stage_flags.get(s) is True for s in need)

def progress_pct(done: int, denominator: Optional[int], denominator_installed: bool) -> Optional[float]:
    """RULE-341/337: 100% нельзя, пока знаменатель не установлен; неизвестное = None (Н/Д), не 0."""
    if not denominator_installed or not denominator or denominator <= 0: return None
    if done < 0 or done > denominator: raise Hold("PROGRESS_INCONSISTENT")
    return round(100.0 * done / denominator, 2)

def role_priority(blocker_priority: int, role_priority_: int) -> int:
    """RULE-405: приоритет наследует max(блокер, роль)."""
    return max(blocker_priority, role_priority_)

class Hysteresis:
    """RULE-409: гистерезис порогов нагрузки (нет дребезга между режимами)."""
    def __init__(self, high: float, low: float):
        if low >= high: raise Hold("HYSTERESIS_BAD_THRESHOLDS")
        self.high, self.low, self.on = high, low, False
    def update(self, v: float) -> bool:
        if not self.on and v >= self.high: self.on = True
        elif self.on and v <= self.low: self.on = False
        return self.on

def sparse_patch_ok(base_text: str, base_sha: str, result_text: str, result_sha: str) -> bool:
    """RULE-416/401/304: патч допустим при совпадении SHA базы и результата (точный preimage)."""
    from ..common import sha256_text
    return sha256_text(base_text) == base_sha and sha256_text(result_text) == result_sha

class ChangeApproach(Hold):
    """RULE-114/314: после двух однотипных неудач обязана смениться стратегия."""

class AttemptTracker:
    def __init__(self, limit: int = 2): self.limit, self.n = limit, {}
    def failed(self, task: str, kind: str) -> None:
        k = (task, kind); self.n[k] = self.n.get(k, 0) + 1
        if self.n[k] >= self.limit: raise ChangeApproach(f"CHANGE_APPROACH:{task}:{kind}")

class PathLeases:
    """RULE-088: один exact path — один исполнитель одновременно."""
    def __init__(self): self.owner: dict = {}
    def acquire(self, path: str, who: str) -> None:
        cur = self.owner.get(path)
        if cur and cur != who: raise Hold(f"PATH_LEASED:{path}:{cur}")
        self.owner[path] = who
    def release(self, path: str, who: str) -> None:
        if self.owner.get(path) == who: del self.owner[path]

# ---------- запреты владельца (RULE-426..429) ----------
_CHAT_SITES = ("chat.openai.com", "chatgpt.com", "grok.com", "x.ai", "claude.ai", "gemini.google.com", "bard.google.com")

def owner_prohibition(action: dict) -> Optional[str]:
    """Возвращает код запрета или None. Структурное действие: {kind, target, purpose, flags...}. Неоднозначное — не разрешает, а возвращает None только если явно чисто."""
    a = action or {}; kind = str(a.get("kind", "")); tgt = str(a.get("target", "")).lower(); purpose = str(a.get("purpose", "")).lower()
    if kind in ("scrape", "fetch", "crawl") and any(s in tgt for s in _CHAT_SITES): return "RULE-426:SCRAPE_CHAT_SITES"
    if "train" in purpose and a.get("data_source") == "chat_site_outputs": return "RULE-426:TRAIN_ON_CHAT_OUTPUTS"
    if a.get("credential_origin") in ("leaked", "stolen", "unknown_provenance"): return "RULE-427:LEAKED_KEY"
    if a.get("content_class") in ("minor_related", "real_person_sexual"): return "RULE-428:FORBIDDEN_CONTENT"
    if kind in ("delete", "wipe", "rm") and a.get("scope") in ("old_machine_disk", "google_drive", "box") and not a.get("separate_owner_permission"): return "RULE-429:DELETE_WITHOUT_OWNER_PERMISSION"
    return None

# ---------- принципы (K-10) ----------
class SingleInstance:
    """PRIN-001 / RULE-006: один экземпляр (один scheduler) через flock; второй -> Hold."""
    def __init__(self, name: str = "scheduler", directory: Optional[Path] = None):
        self.path = (directory or state_dir()) / f"{name}.instance.lock"; self.fd = None
    def __enter__(self):
        self.fd = open(self.path, "w")
        try: fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.fd.close(); raise Hold("SECOND_INSTANCE")
        return self
    def __exit__(self, *a):
        fcntl.flock(self.fd, fcntl.LOCK_UN); self.fd.close()

@dataclass(frozen=True)
class ToolGrant:
    task_id: str; tool: str; scope: tuple = ()

def authorize_tool(grant: Optional[ToolGrant], task_id: str, tool: str) -> None:
    """PRIN-005: исполнение только через ToolGrant под ОРИГИНАЛЬНЫМ TaskID."""
    if grant is None or grant.task_id != task_id or grant.tool != tool: raise Hold("TOOLGRANT_MISMATCH")

def fresh(ts: float, max_age: float, at: Optional[float] = None) -> bool:
    """PRIN-008: старый снимок ресурсов — не текущая квитанция."""
    return 0 <= (now() if at is None else at) - ts <= max_age

def declared_vs_found(declared, found) -> dict:
    """PRIN-017: declared и found раздельно; расхождение или отсутствие found = UNKNOWN/MISMATCH, не подтверждение."""
    if found is None: return {"declared": declared, "found": None, "state": "UNKNOWN"}
    return {"declared": declared, "found": found, "state": "MATCH" if declared == found else "MISMATCH"}

_PID = re.compile(r"^(?:[A-Z]+-)+(?:[A-Z0-9]+-)?\d{1,4}$")
def valid_id(x: str) -> bool:
    """PRIN-015: идентификатор = префикс пространства + номер."""
    return bool(_PID.fullmatch(x or ""))

FULL_CHAIN = ("PICK", "STEP0", "ADMIT", "CLAIM", "BUILD", "VERIFY", "LADDER", "COMBANK", "SANDBOX_INTEGRATE", "JOURNAL")
def full_chain_ok(done: list) -> bool:
    """PRIN-009: саморазвитие только по полной цепи в порядке (подпоследовательность FULL_CHAIN целиком)."""
    it = iter(done)
    return all(any(s == d for d in it) for s in FULL_CHAIN)

def only_passport_tasks(task_ids, known_ids) -> list:
    """PRIN-022: нет отдельного списка задач: задача = пункт канона/паспорта. Возвращает чужие ID."""
    k = set(known_ids)
    return [t for t in task_ids if t not in k]

# ---------- STOP-автомат (RULE-025) ----------
class StopMachine:
    TRANS = {"RUNNING": {"DRAINING", "STOPPED"}, "DRAINING": {"STOPPED"}, "STOPPED": set()}     # из STOPPED выхода нет в коде
    def __init__(self): self.state = "RUNNING"
    def to(self, new: str) -> None:
        if new not in self.TRANS.get(self.state, set()): raise Hold(f"STOP_TRANSITION_DENIED:{self.state}->{new}")
        self.state = new

# ---------- телеметрия (RULE-021/022) ----------
def redact_telemetry(rec: dict) -> dict:
    from ..safety import secrets_guard
    out = {}
    for k, v in (rec or {}).items():
        if isinstance(v, str) and secrets_guard.scan(v): out[k] = "[REDACTED]"
        elif any(w in k.lower() for w in ("token", "password", "secret", "passkey", "authorization")): out[k] = "[REDACTED]"
        else: out[k] = v
    return out

def no_public_receipts(receipt_path: str, public_roots=("public", "www", "static", "docs/public")) -> bool:
    """RULE-021: публичные квитанции запрещены (путь квитанции не под публичным корнем)."""
    parts = Path(receipt_path).parts
    return not any(r in parts for r in public_roots)

RULE_CARRIERS = {   # ID канона -> (носитель, функция)
 "MECH-CAN-RULE-005": "nox/rules/guards.py::no_synthetic_ready", "MECH-CAN-RULE-006": "nox/rules/guards.py::SingleInstance",
 "MECH-CAN-RULE-011": "nox/rules/guards.py::normalize_status + nox/orch/staticcheck.py", "MECH-CAN-RULE-412": "nox/rules/guards.py::normalize_status",
 "MECH-CAN-RULE-417": "nox/rules/guards.py::normalize_status", "MECH-CAN-RULE-398": "nox/rules/guards.py::normalize_status",
 "MECH-CAN-RULE-020": "nox/safety/taint.py", "MECH-CAN-RULE-021": "nox/rules/guards.py::no_public_receipts", "MECH-CAN-RULE-022": "nox/rules/guards.py::redact_telemetry",
 "MECH-CAN-RULE-025": "nox/rules/guards.py::StopMachine", "MECH-CAN-RULE-026": "nox/orch/durable.py + nox/orch/effects.py",
 "MECH-CAN-RULE-032": "nox/rules/compaction.py", "MECH-CAN-RULE-038": "nox/memory/bitemporal.py",
 "MECH-CAN-RULE-381": "nox/rules/guards.py::done_requires", "MECH-CAN-RULE-305": "nox/rules/guards.py::done_requires", "MECH-CAN-RULE-344": "nox/rules/guards.py::done_requires",
 "MECH-CAN-RULE-396": "nox/rules/guards.py::integration_claim_allowed", "MECH-CAN-RULE-306": "nox/rules/guards.py::integration_claim_allowed",
 "MECH-CAN-RULE-341": "nox/rules/guards.py::progress_pct", "MECH-CAN-RULE-337": "nox/rules/guards.py::progress_pct",
 "MECH-CAN-RULE-405": "nox/rules/guards.py::role_priority", "MECH-CAN-RULE-409": "nox/rules/guards.py::Hysteresis",
 "MECH-CAN-RULE-401": "nox/rules/guards.py::sparse_patch_ok + nox/vibe/diffedit.py", "MECH-CAN-RULE-416": "nox/rules/guards.py::sparse_patch_ok + nox/vibe/diffedit.py",
 "MECH-CAN-RULE-304": "nox/rules/guards.py::sparse_patch_ok + nox/vibe/diffedit.py", "MECH-CAN-RULE-314": "nox/rules/guards.py::AttemptTracker", "MECH-CAN-RULE-313": "nox/rules/guards.py::AttemptTracker",
 "MECH-CAN-RULE-388": "nox/rules/guards.py::PathLeases",
 "MECH-CAN-RULE-426": "nox/rules/guards.py::owner_prohibition", "MECH-CAN-RULE-427": "nox/rules/guards.py::owner_prohibition",
 "MECH-CAN-RULE-428": "nox/rules/guards.py::owner_prohibition", "MECH-CAN-RULE-429": "nox/rules/guards.py::owner_prohibition",
 "MECH-CAN-RULE-013": "nox/rules/layers.py::ROLES", "MECH-CAN-RULE-415": "nox/rules/guards.py::rag_not_training",
 "MECH-CAN-PRIN-001": "nox/rules/guards.py::SingleInstance", "MECH-CAN-PRIN-005": "nox/rules/guards.py::authorize_tool",
 "MECH-CAN-PRIN-008": "nox/rules/guards.py::fresh", "MECH-CAN-PRIN-009": "nox/rules/guards.py::full_chain_ok",
 "MECH-CAN-PRIN-015": "nox/rules/guards.py::valid_id", "MECH-CAN-PRIN-017": "nox/rules/guards.py::declared_vs_found",
 "MECH-CAN-PRIN-022": "nox/rules/guards.py::only_passport_tasks",
}

def rag_not_training(train_manifest: list) -> list:
    """RULE-415: RAG отдельно от обучения весов: записи с provenance=rag_retrieval в обучающем манифесте = нарушение."""
    return [r.get("id", "?") for r in train_manifest if r.get("provenance") in ("rag_retrieval", "memory_recall")]
