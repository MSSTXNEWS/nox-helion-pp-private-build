"""WAVE-5: правила канона (Master Governance GOV-0xx, RECALL, Genesis, 03.12) как ПРОВЕРКИ. Готовность: TL1 (клон; нативное доказательство K1 — TODO).

Чистые функции: данные на входе -> список нарушений (пусто = чисто) или Hold. Не исполняют внешних действий. Реестр GOV_CARRIERS: ID канона -> носитель.
Что требует железа/владельца/внешней системы (Windows E2E, GitHub, GPU) — здесь только проверка СТРУКТУРЫ записи/решения, а не факта на хосте.
"""
from __future__ import annotations
import re
from collections import defaultdict
from pathlib import Path
from ..common import Hold, sha256_text, state_dir


def _missing(rec: dict, keys) -> list:
    return [f"MISSING:{k}" for k in keys if not (rec or {}).get(k)]

# ---- нагрузка/исполнители ----
def fairness_ok(counts: dict, tol: float = 2.0) -> list:
    """RULE-008: справедливость AUTO-01..15 — ни один исполнитель не получает > tol x среднего; нулевой при наличии работы = нарушение."""
    if not counts: return []
    avg = sum(counts.values()) / len(counts)
    if avg == 0: return []
    return [f"STARVED:{k}" for k, v in counts.items() if v == 0] + [f"HOG:{k}" for k, v in counts.items() if v > tol * avg]

class GpuBroker:
    """RULE-009 / GOV: один GPU broker — один держатель; второй получает отказ, чат вытесняет (yield) фон."""
    def __init__(self): self.holder, self.prio = None, -1
    def acquire(self, who: str, prio: int = 0) -> bool:
        if self.holder in (None, who): self.holder, self.prio = who, prio; return True
        if prio > self.prio: self.holder, self.prio = who, prio; return True      # приоритет чата вытесняет фон
        return False
    def release(self, who: str) -> None:
        if self.holder == who: self.holder, self.prio = None, -1

def slot_gate(requested: int, owner_cap: int, step: int) -> int:
    """RECALL-04: число слотов не выше потолка владельца и ступени; <1 -> 1 (не 0)."""
    return max(1, min(requested, owner_cap, step))

def wave_size_ok(n: int, proven_capacity: bool) -> bool:
    """GOV-129: до 7 исполнителей, до 14 только при доказанной ёмкости."""
    return n <= 7 or (n <= 14 and proven_capacity)

def agents_vs_roles(roles: int, real_agents: int, virtual: int) -> list:
    """GOV-125: число ролей и число реально запущенных агентов — разные числа; реальные + виртуальные не превышают ролей."""
    return [] if real_agents + virtual <= roles else ["AGENTS_EXCEED_ROLES"]

def partition_disjoint(slots: dict) -> list:
    """GOV-127: подзадачи слотов не пересекаются (нет двух слотов на один путь)."""
    seen, bad = {}, []
    for s, paths in slots.items():
        for p in paths:
            if p in seen and seen[p] != s: bad.append(f"OVERLAP:{p}:{seen[p]}/{s}")
            seen.setdefault(p, s)
    return bad

# ---- модели/каталог/обучение ----
def catalog_vs_installed(catalog: list, installed: dict) -> dict:
    """RULE-014/015: запись каталога != установка. INSTALLED только при записи установки с верифицированным SHA."""
    return {m: ("INSTALLED" if (installed.get(m) or {}).get("sha_verified") else "CATALOG_ONLY") for m in catalog}

def single_active_model(active: list) -> list:
    """RULE-035/204: не смешивать модели — одна активная."""
    return [] if len(set(active)) <= 1 else ["MULTIPLE_ACTIVE_MODELS:" + ",".join(sorted(set(active)))]

def training_allowed(req: dict) -> str:
    """RULE-017/212: обучение — только при state/TRAIN_OK владельца И явном запуске; описание кита запуском не является."""
    if req.get("kind") == "description_only": return "DENY:DESCRIPTION_IS_NOT_LAUNCH"
    if not (state_dir() / "TRAIN_OK").exists(): return "DENY:NO_TRAIN_OK"
    return "ALLOW_WITH_OWNER_FLAG"

def cold_not_deleted(before: set, after: set) -> list:
    """RULE-036/050: холодные контуры не исчезают."""
    return [f"COLD_LOST:{x}" for x in sorted(before - after)]

def distillation_gates(r: dict) -> list:
    """RULE-016: дистилляция идёт только по гейтам: TRAIN_OK, holdout без утечки, независимый судья."""
    return _missing(r, ("train_ok", "holdout_clean", "independent_judge"))

def license_is_provenance(model: dict) -> list:
    """RULE-422: лицензия — запись provenance, а не гейт: поле обязано быть записано, отсутствие не блокирует, но фиксируется."""
    return [] if model.get("license") else ["LICENSE_NOT_RECORDED"]

def one_prefix_per_meaning(items: dict) -> list:
    """RULE-424/406: два смысла — два префикса: один префикс не может обозначать два разных смысла."""
    by = defaultdict(set)
    for ident, meaning in items.items(): by[ident.split("-")[0]].add(meaning)
    return [f"PREFIX_AMBIGUOUS:{p}" for p, m in by.items() if len(m) > 1]

def numbers_consistent(claims: dict) -> list:
    """RULE-043/RECALL-03: числа не умножать — одно имя величины = одно значение во всех источниках. claims: {имя: [значения]}"""
    return [f"NUMBER_CONFLICT:{k}:{sorted(set(map(str, v)))}" for k, v in claims.items() if len(set(map(str, v))) > 1]

# ---- процесс/интеграция ----
def inventory_before_assign(task: dict) -> list:
    """GOV-082: перед назначением — инвентаризация готовых модулей и карта дублей."""
    return _missing(task, ("inventory_sha", "duplicate_map"))

def single_active_doc(registry: list) -> list:
    """GOV-083: реестр CANON — ровно один действующий документ ТЗ с версией/датой/правами."""
    act = [d for d in registry if d.get("active")]
    bad = [] if len(act) == 1 else [f"ACTIVE_DOCS:{len(act)}"]
    for d in act: bad += _missing(d, ("version", "date", "rights"))
    return bad

class HeadGate:
    """GOV-084/085: один канонический HEAD на волну; интегратор не меняет общий HEAD, пока merge-гейты не пройдены серийно."""
    def __init__(self, head: str): self.head, self.gates = head, {}
    def pass_gate(self, name: str, order: int) -> None:
        if order != len(self.gates) + 1: raise Hold("GATES_NOT_SERIAL")
        self.gates[name] = order
    def advance(self, new_head: str, required: int) -> None:
        if len(self.gates) < required: raise Hold("HEAD_ADVANCE_BEFORE_GATES")
        self.head = new_head; self.gates = {}

def task_roles_ok(task: dict) -> list:
    """GOV-087: на TaskID — один ответственный, один резервный рецензент, один проверяющий (все разные)."""
    miss = _missing(task, ("owner", "reserve_reviewer", "verifier"))
    ppl = [task.get(k) for k in ("owner", "reserve_reviewer", "verifier") if task.get(k)]
    return miss + (["ROLES_NOT_DISTINCT"] if len(set(ppl)) != len(ppl) else [])

def matrix_gaps(row: dict) -> list:
    """GOV-089: ТЗ -> исходник -> контракт -> UI -> runtime -> тест -> бинарник: пустое звено = UNKNOWN, не ложное «готово»."""
    cols = ("tz", "source", "contract", "ui", "runtime", "test", "binary")
    return [f"UNKNOWN:{c}" for c in cols if row.get(c) in (None, "")]

def presence_state(found: bool, archive_checked: bool) -> str:
    """GOV-090: необнаруженное = UNKNOWN, пока не проверен архив; ABSENT только после проверки."""
    return "PRESENT" if found else ("ABSENT" if archive_checked else "UNKNOWN")

ARTIFACT_CLASSES = ("template", "screenshot", "mockup", "html_demo", "installed_windows_feature")
def claim_class_ok(claimed: str, actual: str) -> bool:
    """GOV-093: шаблон/скриншот/макет/демо/установленная функция — разные классы; один класс не выдают за другой."""
    if claimed not in ARTIFACT_CLASSES or actual not in ARTIFACT_CLASSES: raise Hold("UNKNOWN_ARTIFACT_CLASS")
    return claimed == actual

def originals_intact(manifest: dict, files: dict) -> list:
    """GOV-094: оригиналы защищены SHA-256 (manifest {путь: sha}; files {путь: байты/текст})."""
    out = []
    for p, want in manifest.items():
        got = files.get(p)
        if got is None: out.append(f"ORIGINAL_MISSING:{p}")
        elif sha256_text(got if isinstance(got, str) else got.decode("latin1")) != want: out.append(f"ORIGINAL_CHANGED:{p}")
    return out

def button_contract_gaps(b: dict) -> list:
    """GOV-095: у каждой видимой кнопки — action ID, обработчик, событие/ACK, STOP и undo."""
    return _missing(b, ("action_id", "handler", "ack_event", "stop_behavior", "undo"))

def dep_gaps(d: dict) -> list:
    """GOV-097: зависимость — версия, источник, лицензия, immutable hash, владелец."""
    g = _missing(d, ("version", "source", "license", "sha256", "owner"))
    if d.get("version") in ("latest", "*", "main"): g.append("UNPINNED_VERSION")
    return g

def ci_failure_gaps(r: dict) -> list:
    """GOV-099: при падении CI — first failing step, stderr, runner, environment, commit."""
    return _missing(r, ("first_failing_step", "stderr", "runner", "environment", "commit"))

def diagnosis_gaps(r: dict) -> list:
    """GOV-100: неудачная диагностика даёт гипотезу и конкретный исправляющий эксперимент."""
    return _missing(r, ("hypothesis", "experiment"))

def external_unavailable(r: dict) -> dict:
    """GOV-101: недоступность runner/API = инфраструктурный BLOCKER с доказательством, а не FAIL кода."""
    return {"class": "INFRA_BLOCKER" if r.get("proof") else "UNKNOWN", "reason": "no_proof" if not r.get("proof") else ""}

def source_manifest_matches(manifest_paths: list, actual_paths: list) -> list:
    """GOV-102: манифест перечисляет ровно те пути, что входят в сборку."""
    m, a = set(manifest_paths), set(actual_paths)
    return [f"NOT_IN_MANIFEST:{p}" for p in sorted(a - m)] + [f"NOT_IN_BUILD:{p}" for p in sorted(m - a)]

def digest_kind(h: str) -> str:
    return {64: "sha256", 40: "sha1"}.get(len(h), "unknown") if re.fullmatch(r"[0-9a-f]+", h or "") else "unknown"

def digests_comparable(a: str, b: str) -> bool:
    """GOV-103: SHA-256 SourceLock и Git SHA-1 сравнивают только внутри своей семантики."""
    ka, kb = digest_kind(a), digest_kind(b)
    if "unknown" in (ka, kb): raise Hold("UNKNOWN_DIGEST")
    return ka == kb

def release_blockers(checks: dict) -> list:
    """GOV-111: Security/ACL/consent/revoke/undo/rollback — стоп-факторы релиза: не-PASS любого = блок (UNKNOWN тоже)."""
    return [f"RELEASE_BLOCK:{k}" for k in ("security", "acl", "consent", "revoke", "undo", "rollback") if checks.get(k) != "PASS"]

def critical_path(deps: dict, cost: dict) -> tuple:
    """GOV-112/130: критический путь по DAG (deps: {id: [зависимости]}); цикл -> Hold. Возвращает (длина, путь)."""
    memo, state = {}, {}
    def f(n):
        if state.get(n) == 1: raise Hold("DEPENDENCY_CYCLE:" + n)
        if n in memo: return memo[n]
        state[n] = 1
        best = max(((f(d)) for d in deps.get(n, [])), default=(0, []), key=lambda x: x[0])
        state[n] = 2; memo[n] = (best[0] + cost.get(n, 1), best[1] + [n]); return memo[n]
    allv = set(deps) | {d for v in deps.values() for d in v}
    return max((f(n) for n in sorted(allv)), default=(0, []), key=lambda x: x[0])

def promise_ok(p: dict) -> bool:
    """GOV-116: «сделаю позже» допустимо только с созданной автоматизацией или внешним владельцем+сроком."""
    return bool(p.get("automation_id") or (p.get("external_owner") and p.get("due")))

def new_candidate_allowed(prev_sha: str, new_sha: str, has_new_evidence: bool) -> bool:
    """GOV-118: новый кандидат/ZIP/PR — только при новом содержании или новом доказательстве (не бесконечная генерация)."""
    return prev_sha != new_sha or has_new_evidence

def dedup_key(task_id: str, component: str, patch: str) -> str:
    """GOV-119: дедуп по TaskID+component+semantic patch (пробелы/комментарии не влияют)."""
    norm = re.sub(r"#.*", "", patch); norm = re.sub(r"\s+", " ", norm).strip()
    return sha256_text(f"{task_id}|{component}|{norm}")

def delete_allowed(r: dict) -> list:
    """GOV-120/RULE-208: удаление/архивирование — после классификации уникальности, доказательства и восстановимости."""
    return _missing(r, ("uniqueness_class", "proof", "restore_manifest"))

def error_record_gaps(r: dict) -> list:
    """GOV-121: запись об ошибке — причина, затронутые версии, владелец, исправление."""
    return _missing(r, ("cause", "affected_versions", "owner", "fix"))

class ErrorLog:
    """GOV-122: повтор той же ошибки автоматически создаёт отдельную задачу на системное устранение."""
    def __init__(self, repeat: int = 2): self.n, self.repeat, self.tasks = {}, repeat, []
    def add(self, sig: str) -> None:
        self.n[sig] = self.n.get(sig, 0) + 1
        if self.n[sig] == self.repeat: self.tasks.append(f"FIX-SYSTEMIC:{sig}")

def schedule_change_ok(change: dict) -> bool:
    """GOV-123: менять расписание/отключать задание можно только назначенному владельцу автоматики."""
    return bool(change.get("automation_owner")) and change.get("actor") == change.get("automation_owner")

def automation_limit_ok(planned: int, platform_limit: int) -> bool:
    """GOV-124: автоматизаций не больше реального лимита платформы."""
    return 0 <= planned <= platform_limit

def integrator_rights(role: str, action: str) -> bool:
    """GOV-128: интегратор — серийно принимает патчи и собирает; разработчик не мерджит в общий HEAD."""
    return (role, action) in {("integrator", "accept_patch"), ("integrator", "build"), ("developer", "propose_patch")}

def scope_change_preserves(old_ids: dict, new_ids: dict) -> list:
    """GOV-131: изменение масштаба ТЗ сохраняет traceability: прежние функции и их веса не пропадают молча."""
    return [f"TRACE_LOST:{k}" for k in old_ids if k not in new_ids] + [f"WEIGHT_CHANGED:{k}" for k in old_ids if k in new_ids and old_ids[k] != new_ids[k]]

def intake_gaps(f: dict) -> list:
    """GOV-133: новая функция проходит intake: польза, стоимость, повторное использование, безопасность."""
    return _missing(f, ("benefit", "cost", "reuse_check", "safety_review"))

def freeze_allows(change: dict, frozen: bool) -> bool:
    """GOV-134: в релизном freeze нет новых необязательных движков; идеи уходят в backlog."""
    return not (frozen and change.get("new_engine") and not change.get("mandatory"))

def report_from_snapshot(report: dict, snapshot_sha: str) -> list:
    """GOV-135/138: отчёт строится из ОДНОГО машинного snapshot; REPORT_GATE PASS требует подтверждения сохранения snapshot, отчёта и ссылки."""
    bad = [] if report.get("snapshot_sha") == snapshot_sha else ["REPORT_NOT_FROM_SNAPSHOT"]
    if report.get("manual_numbers"): bad.append("MANUAL_NUMBERS")
    return bad + _missing(report, ("snapshot_saved", "report_saved", "link_checked"))

def unconfirmed_fields(rec: dict, confirmed: set) -> dict:
    """GOV-137: неподтверждённые поля = «Н/Д», а не 0 и не пусто."""
    return {k: (v if k in confirmed else "Н/Д") for k, v in rec.items()}

def evidence_matrix_visible(view: dict) -> bool:
    """GOV-139: матрица отсутствующих доказательств показывается рядом с готовностью, а не отдельно."""
    return bool(view.get("readiness") is not None and view.get("missing_evidence") is not None and view.get("same_panel"))

def run_result_gaps(r: dict) -> list:
    """GOV-140: результат запуска — delta code/BuildID, доказательство, обновлённый остаток."""
    return _missing(r, ("build_id", "evidence", "remaining"))

def not_a_substitute(artifact_kind: str) -> bool:
    """GOV-143: отчёты/MVP/презентации не заменяют бинарную приёмку: всегда False для приёмки."""
    return artifact_kind not in ("report", "mvp", "presentation")

def three_metrics_header(h: dict) -> list:
    """RULE-408: три метрики «настоящих 15» в шапке каждого отчёта."""
    return _missing(h, ("real_agents_running", "real_agents_accepted", "real_utilization"))

def functions_not_cut(before: set, after: set, owner_decision: bool) -> list:
    """RULE-414: функции не сокращаются без решения владельца."""
    return [] if owner_decision else [f"FUNCTION_CUT:{f}" for f in sorted(before - after)]

def newer_overrides(a: dict, b: dict) -> dict:
    """RULE-421: конфликт решений — новее перекрывает (по date ISO)."""
    return a if a["date"] >= b["date"] else b

def reuse_first(candidates: list, new_cost: float) -> str:
    """RULE-418: reuse-first / zero-duplication: есть готовое — берём его; новое только если готового нет."""
    return "REUSE:" + candidates[0] if candidates else ("NEW" if new_cost >= 0 else "INVALID")

def e07_ten_of_ten(results: list) -> bool:
    """RULE-423/GOV-108: Windows E07 10/10 не исчезает: засчитывается только полный набор из 10 PASS."""
    return len(results) == 10 and all(r == "PASS" for r in results)

def source_coverage(total_sources: int, covered: int, memory_total: bool) -> dict:
    """RULE-419: SOURCE COVERAGE & TOTAL MEMORY — покрытие считается от полного знаменателя."""
    return {"coverage": None if total_sources <= 0 else round(100 * covered / total_sources, 2), "total_memory": memory_total}

def owner_checkpoints(plan: list, required=("TRAIN_OK", "DEPLOY", "KEYS", "LICENSE", "IRREVERSIBLE")) -> list:
    """RULE-425: перечень чекпоинтов владельца в самодостройке обязан содержать необратимое, ключи, лицензии, обучение, деплой."""
    return [f"CHECKPOINT_MISSING:{r}" for r in required if r not in plan]

GOV_CARRIERS = {  # ID канона -> носитель (функция существует и покрыта tests/test_wave5_rules.py)
 "MECH-CAN-RULE-007": "nox/rules/guards.py::Hysteresis", "MECH-CAN-RULE-008": "nox/rules/governance.py::fairness_ok", "MECH-CAN-RULE-009": "nox/rules/governance.py::GpuBroker",
 "MECH-CAN-RULE-014": "nox/rules/governance.py::catalog_vs_installed", "MECH-CAN-RULE-015": "nox/rules/governance.py::catalog_vs_installed",
 "MECH-CAN-RULE-016": "nox/rules/governance.py::distillation_gates", "MECH-CAN-RULE-017": "nox/rules/governance.py::training_allowed", "MECH-CAN-RULE-212": "nox/rules/governance.py::training_allowed",
 "MECH-CAN-RULE-035": "nox/rules/governance.py::single_active_model", "MECH-CAN-RULE-204": "nox/rules/governance.py::single_active_model",
 "MECH-CAN-RULE-036": "nox/rules/governance.py::cold_not_deleted", "MECH-CAN-RULE-050": "nox/rules/governance.py::cold_not_deleted",
 "MECH-CAN-RULE-043": "nox/rules/governance.py::numbers_consistent", "MECH-CAN-RULE-044": "nox/rules/governance.py::slot_gate",
 "MECH-CAN-RULE-208": "nox/rules/mechanisms.py::SoftDeleteManifest", "MECH-CAN-RULE-039": "nox/rules/guards.py::no_public_receipts",
 "MECH-CAN-RULE-382": "nox/rules/governance.py::inventory_before_assign", "MECH-CAN-RULE-383": "nox/rules/governance.py::single_active_doc",
 "MECH-CAN-RULE-384": "nox/rules/governance.py::HeadGate", "MECH-CAN-RULE-385": "nox/rules/governance.py::HeadGate",
 "MECH-CAN-RULE-387": "nox/rules/governance.py::task_roles_ok", "MECH-CAN-RULE-389": "nox/rules/governance.py::matrix_gaps", "MECH-CAN-RULE-390": "nox/rules/governance.py::presence_state",
 "MECH-CAN-RULE-393": "nox/rules/governance.py::claim_class_ok", "MECH-CAN-RULE-394": "nox/rules/governance.py::originals_intact", "MECH-CAN-RULE-395": "nox/rules/governance.py::button_contract_gaps",
 "MECH-CAN-RULE-397": "nox/rules/governance.py::dep_gaps", "MECH-CAN-RULE-399": "nox/rules/governance.py::ci_failure_gaps", "MECH-CAN-RULE-300": "nox/rules/governance.py::diagnosis_gaps",
 "MECH-CAN-RULE-301": "nox/rules/governance.py::external_unavailable", "MECH-CAN-RULE-302": "nox/rules/governance.py::source_manifest_matches", "MECH-CAN-RULE-303": "nox/rules/governance.py::digests_comparable",
 "MECH-CAN-RULE-311": "nox/rules/governance.py::release_blockers", "MECH-CAN-RULE-312": "nox/rules/governance.py::critical_path", "MECH-CAN-RULE-330": "nox/rules/governance.py::critical_path",
 "MECH-CAN-RULE-316": "nox/rules/governance.py::promise_ok", "MECH-CAN-RULE-318": "nox/rules/governance.py::new_candidate_allowed", "MECH-CAN-RULE-319": "nox/rules/governance.py::dedup_key",
 "MECH-CAN-RULE-320": "nox/rules/governance.py::delete_allowed", "MECH-CAN-RULE-321": "nox/rules/governance.py::error_record_gaps", "MECH-CAN-RULE-322": "nox/rules/governance.py::ErrorLog",
 "MECH-CAN-RULE-323": "nox/rules/governance.py::schedule_change_ok", "MECH-CAN-RULE-324": "nox/rules/governance.py::automation_limit_ok", "MECH-CAN-RULE-325": "nox/rules/governance.py::agents_vs_roles",
 "MECH-CAN-RULE-327": "nox/rules/governance.py::partition_disjoint", "MECH-CAN-RULE-328": "nox/rules/governance.py::integrator_rights", "MECH-CAN-RULE-329": "nox/rules/governance.py::wave_size_ok",
 "MECH-CAN-RULE-331": "nox/rules/governance.py::scope_change_preserves", "MECH-CAN-RULE-333": "nox/rules/governance.py::intake_gaps", "MECH-CAN-RULE-334": "nox/rules/governance.py::freeze_allows",
 "MECH-CAN-RULE-335": "nox/rules/governance.py::report_from_snapshot", "MECH-CAN-RULE-338": "nox/rules/governance.py::report_from_snapshot", "MECH-CAN-RULE-337": "nox/rules/governance.py::unconfirmed_fields",
 "MECH-CAN-RULE-339": "nox/rules/governance.py::evidence_matrix_visible", "MECH-CAN-RULE-340": "nox/rules/governance.py::run_result_gaps", "MECH-CAN-RULE-343": "nox/rules/governance.py::not_a_substitute",
 "MECH-CAN-RULE-408": "nox/rules/governance.py::three_metrics_header", "MECH-CAN-RULE-414": "nox/rules/governance.py::functions_not_cut", "MECH-CAN-RULE-421": "nox/rules/governance.py::newer_overrides",
 "MECH-CAN-RULE-418": "nox/rules/governance.py::reuse_first", "MECH-CAN-RULE-423": "nox/rules/governance.py::e07_ten_of_ten", "MECH-CAN-RULE-308": "nox/rules/governance.py::e07_ten_of_ten",
 "MECH-CAN-RULE-419": "nox/rules/governance.py::source_coverage", "MECH-CAN-RULE-425": "nox/rules/governance.py::owner_checkpoints", "MECH-CAN-RULE-422": "nox/rules/governance.py::license_is_provenance",
 "MECH-CAN-RULE-424": "nox/rules/governance.py::one_prefix_per_meaning", "MECH-CAN-RULE-406": "nox/rules/governance.py::one_prefix_per_meaning",
 "MECH-CAN-RULE-407": "nox/rules/governance.py::fairness_ok",
}
