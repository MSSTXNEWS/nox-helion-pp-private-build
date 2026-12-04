# -*- coding: utf-8 -*-
"""SRV-CASCADE-001-V4-01: один содержательный ход holder вместо обязательной цепочки генераторов. stdlib.

Для каждого типа задачи: critical path от ввода до проверенного ответа. CPU первым получает события/сырую выдачу поиска/признаки;
ОДИН holder/body выбирает ответ или пакет инструментов. Query rewrite, summary, decomposer, fuser, style pass и критик НЕ вызываются автоматически
последовательно. После инструментов holder делает нужную интеграцию (экономия не достигается выдачей непроверенного draft). Отдельный критик — только при
конкретном конфликте/риске/явной просьбе. Механический STOP и доставка уже принятого результата — без LLM.
Каждый вызов получает purpose, input/output tokens и receipt (Ledger). Метрики: последовательная глубина, model-call count, input/output tokens.
Измеренная задержка и сохранение RU/ES/характера — ТОЛЬКО на живом holder (K1): здесь они NOT_RUN и честно так помечены.
Включение в smart_chat — за флагом NOX_V4_HOLDER_TURN=1 (по умолчанию выкл.); откат = снять флаг (прежняя последовательность стадий не изменена).
"""
import concurrent.futures as cf
import os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V

AUTOMATIC_STAGES_FORBIDDEN = ("rewrite", "summary", "decomposer", "fuser", "style_pass", "critic")
MECHANICAL = {"stop", "deliver_accepted", "cancel"}
RISK_RX = re.compile(r"юридическ|договор|иск\b|суд|медицин|диагноз|дозировк|финанс|налог|необратим|удалени|удали\b|drop\s+table|rm\s+-rf|безопасност|парол[ьяею]|api[-_ ]?key|секретн\w*\s+ключ|приватн\w*\s+ключ", re.I)
COUNCIL_RX = re.compile(r"консилиум|созови совет|мнение старших|/council|/совет", re.I)

# Прежняя последовательность стадий smart_chat (статически из кода chat(), НЕ измерение): [(stage, group)] — один group = параллельно.
LEGACY = {
    0: [("body", 0)],
    1: [("body", 0), ("advisors", 1), ("council", 2), ("verify", 3), ("svod", 4)],
    2: [("body", 0), ("decompose", 0), ("advisors+selfconsist", 1), ("council", 2), ("verify", 3), ("svod", 4), ("refine", 5)],
    3: [("body", 0), ("decompose", 0), ("advisors+selfconsist", 1), ("council", 2), ("seniors", 2), ("verify", 3), ("svod", 4), ("refine", 5)],
}


class Ledger:
    """Журнал вызовов хода: purpose, input/output tokens, receipt. depth = число последовательных групп."""
    def __init__(self, turn_id):
        self.turn_id = turn_id; self.calls = []

    def record(self, stage, purpose, in_tokens, out_tokens, group=None, llm=True):
        g = group if group is not None else len(self.calls)
        rec = dict(stage=stage, purpose=purpose, in_tokens=int(in_tokens), out_tokens=int(out_tokens), group=g, llm=bool(llm), ts=time.time())
        rec["receipt"] = V.sha256_obj(dict(turn=self.turn_id, n=len(self.calls), stage=stage, purpose=purpose))[:16]
        self.calls.append(rec); return rec

    def summary(self):
        llm = [c for c in self.calls if c["llm"]]
        return dict(turn=self.turn_id, model_calls=len(llm), sequential_depth=len({c["group"] for c in llm}), input_tokens=sum(c["in_tokens"] for c in llm), output_tokens=sum(c["out_tokens"] for c in llm),
                    stages=[c["stage"] for c in self.calls], all_have_purpose_and_receipt=all(c["purpose"] and c["receipt"] for c in self.calls))


def features(request):
    """Дешёвые CPU-признаки (без LLM)."""
    q = request.get("text", "") or ""
    return dict(len=len(q), multi_part=len(re.findall(r"(?m)^\s*(?:\d+[.)]|[-*•])\s", q)) >= 3 or q.count("?") >= 3,
                risk=bool(RISK_RX.search(q)), council=bool(COUNCIL_RX.search(q)), has_tools=bool(request.get("tools")), type=request.get("type", "text"))


def plan_turn(request, signals=None):
    """-> dict(path, holder_calls, stages, critic, reasons). signals: conflict(bool), low_confidence(bool), tool_results(bool), owner_requested_council(bool)."""
    sg = dict(signals or {}); f = features(request); reasons = []
    if f["type"] in MECHANICAL:
        return dict(path="mechanical", holder_calls=0, stages=[], critic=False, reasons=["механический %s: без LLM" % f["type"]], cpu_first=[])
    stages = [("holder_answer", "один содержательный ход holder: выбор ответа или пакета инструментов")]
    if f["has_tools"] and not sg.get("tool_results"):
        stages = [("holder_tool_plan", "holder выбирает пакет инструментов")]
        reasons.append("инструментальный ход: после результатов нужна интеграция holder")
    elif f["has_tools"] and sg.get("tool_results"):
        stages = [("holder_integrate", "holder интегрирует результаты инструментов в ответ")]
    critic = False
    if sg.get("conflict"):
        critic = True; reasons.append("конфликт источников/кандидатов -> отдельный критик")
    if f["risk"]:
        critic = True; reasons.append("риск (юридическое/финансовое/необратимое) -> отдельный критик")
    if sg.get("low_confidence"):
        critic = True; reasons.append("низкая уверенность -> отдельный критик")
    council = f["council"] or sg.get("owner_requested_council")
    if council:
        reasons.append("явная просьба о совете -> прежний путь совета сохраняется")
    if critic:
        stages.append(("critic", "точечная проверка конкретного конфликта/риска (не автоматический критик)"))
    return dict(path="council" if council else "single_holder", holder_calls=len(stages), stages=[s for s, _ in stages], purposes=dict(stages), critic=critic, council=bool(council),
                cpu_first=["events", "raw_search", "features"], multi_part_merged=f["multi_part"], reasons=reasons or ["простой содержательный ход: ровно один holder"])


def typed_request(subtasks):
    """Объединить совместимые подзадачи в ОДИН typed request holder (вместо отдельных голов decomposer/rewrite/summary)."""
    return dict(kind="holder_request", items=[dict(i=n + 1, type=s.get("type", "text"), text=s.get("text", "")) for n, s in enumerate(subtasks)], one_call=True)


def cpu_prepare(fns, max_workers=4):
    """Независимые CPU-операции параллельно (чтение, поиск, признаки). Смысловой ответ новой головой НЕ запускают."""
    with cf.ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(fns) or 1))) as ex:
        futs = {k: ex.submit(f) for k, f in fns.items()}
        return {k: f.result() for k, f in futs.items()}


def effective_depth(d, q, source="owner", signals=None):
    """Мост к smart_chat (за флагом): прежняя глубина d -> эффективная. Явный совет сохраняется; конфликт/риск не выше 1 (точечный критик); иначе 0 (один holder)."""
    if os.environ.get("NOX_V4_HOLDER_TURN", "0") != "1":
        return d, None
    plan = plan_turn(dict(text=q, type="text"), signals)
    if plan["council"]:
        return d, plan
    if plan["critic"]:
        return min(d, 1), plan
    return 0, plan


def compare(before_stages, after_plan, in_tok=1000, out_tok=300):
    """Сухое сравнение before/after по числу LLM-вызовов и последовательной глубине (структура стадий; НЕ задержка)."""
    b_llm = len(before_stages); b_depth = len({g for _, g in before_stages})
    a_llm = after_plan["holder_calls"]; a_depth = a_llm
    return dict(before=dict(model_calls=b_llm, sequential_depth=b_depth, stages=[s for s, _ in before_stages]), after=dict(model_calls=a_llm, sequential_depth=a_depth, stages=after_plan["stages"]),
                saved_calls=b_llm - a_llm, saved_depth=b_depth - a_depth)


def minimal_calls_profile(cases):
    """Профиль минимального числа необходимых вызовов по типам задач с quality floor = NOT_RUN на живом holder."""
    out = {}
    for c in cases:
        p = plan_turn(c["request"], c.get("signals"))
        out.setdefault(c["request"].get("type", "text"), []).append(dict(case=c["id"], holder_calls=p["holder_calls"], critic=p["critic"], path=p["path"]))
    return dict(profile=out, quality_floor="NOT_RUN: сохранение RU/ES/цели/ограничений/характера проверяется только на живом holder (K1)", latency="NOT_RUN: задержка не измерялась")
