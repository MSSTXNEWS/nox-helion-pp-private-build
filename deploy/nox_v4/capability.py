# -*- coding: utf-8 -*-
"""SRV-SELFWORK-019-V4-01 / -02: назначение исполнителей по capability registry всего каталога + осмысленный выбор и пересмотр компетенций. stdlib.

Заменяет CODE_RX и сортировку по B*0.6. Принципы (из карточек):
  * каталог = deploy/model_map.json (92 записи) + candidates.json (кандидаты без весов) + exclusion_policy.json (23 снятых владельцем);
    23 снятые НЕ возвращаются автоматически; 35 conditional не трактуются как приказ удалить советников;
  * состояния компетенции: measured / partial / unknown / cold / unavailable. Отсутствие статистики != «лучшее» и != «не нужна»;
    объявленная способность (declared) не равна PASS; health=None и имя модели — не доказательство готовности и VRAM;
  * два alias одного checkpoint — НЕ два независимых проверяющих; одно семейство — явная корреляция;
  * каждый выбор/отказ пишется в трассу: качество, независимость, язык, стоимость, доступность;
  * опыт = verified outcome (квитанция) -> state/competence/outcomes.jsonl и КОМБАНК (state/kombank.json, ключ «компетенции_v4»);
    повтор квитанции не усиливает уверенность; непроверенная гипотеза хранится отдельно и правилом не становится;
  * все содержательные решения интегрирует ОДИН holder; эксперт получает ограниченный packet и не говорит от имени NOX;
  * веса НЕ обучаются (канон: обучение OFF); модуль только читает каталог/метрики и пишет метаданные.
"""
import json, math, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")

# Роли задачи -> какие fn_role каталога ВОЗМОЖНО подходят (допуск в shortlist; PASS даёт только измеренный outcome)
ROLE_FN = {
    "code": {"code", "body", "advisor"},
    "edit_apply": {"nextedit", "code"},
    "independent_review": {"code", "critic", "advisor", "reward", "factcheck", "prm"},
    "ui_vision": {"vision", "gui", "ocr", "vision_reward"},
    "docs_retrieval": {"embed", "reranker", "code_embed", "query_expand", "summarizer"},
    "data_sql": {"code", "tabular", "advisor"},
    "math_formal": {"math", "prm", "advisor"},
    "tests": {"code", "advisor"},
}
TASK_ROLES = {   # тип задачи -> нужные функции (не рассылка каждому заданию всем моделям)
    "small_edit": ["edit_apply"],
    "feature": ["code", "independent_review", "tests"],
    "multi_file": ["code", "edit_apply", "independent_review", "tests", "docs_retrieval"],
    "ui": ["code", "ui_vision", "independent_review"],
    "sql_data": ["data_sql", "independent_review", "tests"],
    "algorithm": ["code", "math_formal", "independent_review"],
}
TIER_COST = {"cpu": 0, "ram": 1, "vram": 2}
# Объявленные (НЕ проверенные) сильные стороны из полей role/note карты. declared != PASS.
DECLARED = {
    "devstral-small-2-24b": ["code", "multi_file", "agentic"], "coder-30b": ["code", "multi_file"], "qwen25-coder-7b": ["code", "patch_diff"],
    "coder-1.5b": ["code"], "nemotron-code-7b": ["code", "review"], "sweep-next-edit-1.5b": ["edit_apply", "next_edit"],
    "body": ["integrate", "holder"], "compassverifier-3b": ["review", "verify"], "ui-tars-1.5-7b": ["gui", "coordinates"],
    "paddleocr-vl-1.6": ["ocr"], "qwen3-vl-8b": ["vision"], "qwen3-embed-4b": ["retrieval"], "coderankembed-gguf": ["code_retrieval"],
    "qwen3-reranker-4b": ["rerank"], "math-7b": ["math"], "qwen3-4b-thinking-2507": ["math", "reasoning"], "math-prm": ["math_steps"],
    "tabicl-v2-clf": ["tabular"], "gpt-oss-120b": ["reasoning"], "qwq-32b": ["reasoning"], "glm-47": ["agentic"],
}
FAMILY_TOKENS = [("qwen", "qwen"), ("devstral", "mistral"), ("mistral", "mistral"), ("gemma", "gemma"), ("llama", "llama"), ("nemotron", "nvidia"), ("nvidia", "nvidia"),
                 ("glm", "glm"), ("gpt-oss", "gpt-oss"), ("skywork", "skywork"), ("bge", "bge"), ("t-lite", "tlite"), ("sweep", "sweep"), ("deberta", "deberta"),
                 ("opencompass", "opencompass"), ("ornith", "ornith"), ("swift", "swift-qwen")]
SAME_FAMILY_CORR = 0.5     # явная корреляция двух производных одного семейства (не 0 и не 1)


def family_of(entry):
    s = (entry.get("repo") or entry.get("name") or "").lower()
    for tok, fam in FAMILY_TOKENS:
        if tok in s:
            return fam
    return (s.split("/")[0] or entry.get("name", "?")).lower()


def checkpoint_id(entry):
    """alias одного checkpoint: тот же repo (+include/quant). mmproj и основная модель одного repo — РАЗНЫЕ артефакты, но не независимые проверяющие."""
    return (entry.get("repo") or entry.get("name") or "").lower()


# ---------- каталог ----------
def load_catalog(map_path=None, candidates_path=None, policy_path=None):
    mp = V.jload(map_path or os.path.join(os.path.dirname(HERE), "model_map.json"), [])
    if isinstance(mp, dict):
        mp = mp.get("models") or mp.get("map") or []
    cand = V.jload(candidates_path or os.path.join(HERE, "candidates.json"), {}).get("candidates", [])
    pol = V.jload(policy_path or os.path.join(HERE, "exclusion_policy.json"), {})
    return mp, cand, pol


def build_registry(catalog=None, live=None, evidence=None):
    """-> dict name -> card. live: {name: {"up": bool, "health": 200|None, "via": ...}} из topology; evidence: {(model,role,lang,runtime): {"s":..,"f":..,"receipts":[..],"failures":[..]}}."""
    mp, cand, pol = catalog or load_catalog()
    excluded = {x["name"]: x for x in pol.get("retired_by_owner", [])}
    evidence = evidence or {}
    reg = {}
    for e in list(mp) + list(cand):
        if not e.get("name"):
            continue
        n = e["name"]
        card = dict(name=n, repo=e.get("repo"), fn_role=e.get("fn_role", "candidate"), tier=e.get("tier"), size_gb=e.get("size_gb"), note=(e.get("role") or e.get("note") or "")[:120],
                    family=family_of(e), checkpoint=checkpoint_id(e), declared=list(DECLARED.get(n, [])), is_candidate=bool(e.get("candidate")),
                    cost=dict(load_class=e.get("tier"), size_gb=e.get("size_gb"), measured_load_s=None), evidence=[], failures=[])
        if n in excluded:
            card.update(state="unavailable", why="RETIRED_BY_OWNER: " + excluded[n].get("reason", "исключена владельцем"), excluded=True)
        elif e.get("candidate"):
            card.update(state="unavailable", why="кандидат без весов: загрузка ждёт owner_consent.json (гейт 4)", excluded=False)
        else:
            lv = (live or {}).get(n)
            card.update(excluded=False)
            if lv and lv.get("up") and lv.get("health") == 200:
                card.update(state="unknown", why="живой (health=200); статистики компетенции нет")
            elif lv and lv.get("up"):
                card.update(state="unknown", why="endpoint есть, но health=%r — готовность НЕ доказана" % (lv.get("health"),))
            else:
                card.update(state="cold", why="в каталоге/на диске, не загружена (готовность не заявляется)")
        reg[n] = card
    # проекция evidence на карты (по ключу model,role,lang,runtime)
    for (m, role, lang, rt), ev in evidence.items():
        c = reg.get(m)
        if not c:
            continue
        n = ev.get("s", 0) + ev.get("f", 0)
        c["evidence"].append(dict(role=role, language=lang, runtime=rt, successes=ev.get("s", 0), failures=ev.get("f", 0), n=n, confidence=round(n / (n + 5.0), 3)))
        c["failures"].extend(ev.get("failures", [])[-3:])
        if c["state"] in ("unknown", "cold") and n > 0:
            c["state"] = "partial" if n < 3 else "measured"
        elif c["state"] == "partial" and n >= 3:
            c["state"] = "measured"
    return reg


def quality(card, role, lang="any", runtime="any"):
    """-> (expected|None, confidence, n). None = нет статистики (НЕ «лучшее»)."""
    s = f = 0
    for ev in card["evidence"]:
        if ev["role"] == role and ev["language"] in (lang, "any") and ev["runtime"] in (runtime, "any"):
            s += ev["successes"]; f += ev["failures"]
    n = s + f
    return ((s + 1.0) / (n + 2.0) if n else None), n / (n + 5.0), n


def independence(a, b):
    """1.0 независимы; SAME_FAMILY_CORR-коррелированные -> 1-corr; alias одного checkpoint = 0 (не независимый проверяющий)."""
    if a["name"] == b["name"] or a["checkpoint"] == b["checkpoint"]:
        return 0.0
    return 1.0 - SAME_FAMILY_CORR if a["family"] == b["family"] else 1.0


def eligible(card, role):
    return card["fn_role"] in ROLE_FN.get(role, set()) or role in card["declared"]


def score(card, role, lang, runtime, chosen):
    q, conf, n = quality(card, role, lang, runtime)
    declared = 0.08 if (role in card["declared"] or any(role.startswith(d) or d.startswith(role) for d in card["declared"])) else 0.0
    base = q if q is not None else 0.45                      # неизвестный не лучше среднего: исследуется только малым бюджетом проб
    s = base * (0.5 + 0.5 * conf) + declared - 0.04 * TIER_COST.get(card.get("tier"), 1)
    ind = 1.0
    if role == "independent_review" and chosen:
        ind = min(independence(card, c) for c in chosen)     # проверяющий не должен быть alias/родственником автора
        s *= (0.1 + 0.9 * ind) if ind < 1.0 else 1.0
    return s, dict(quality=q, n=n, confidence=round(conf, 3), declared=bool(declared), independence=ind, cost_rank=TIER_COST.get(card.get("tier"), 1))


# ---------- назначение ----------
def assign(task, registry, *, language="any", runtime="any", probe_budget=1, topk=1):
    """task: {id,type}. -> trace (объяснимая трасса назначения). Holder один; эксперты получают ограниченный packet."""
    ttype = task.get("type", "feature")
    roles = TASK_ROLES.get(ttype, TASK_ROLES["feature"])
    trace = dict(task_id=task.get("id"), task_type=ttype, language=language, holder="body", roles=[], hold=[], ts=time.time(), policy="v4-capability")
    chosen_cards, used_probe = [], 0
    for role in roles:
        cands, rej = [], []
        for c in registry.values():
            if not eligible(c, role):
                continue
            if c["state"] == "unavailable":
                rej.append(dict(name=c["name"], reason="доступность: " + c["why"])); continue
            cands.append(c)
        scored = []
        for c in cands:
            if role == "independent_review" and chosen_cards and all(independence(c, x) == 0.0 for x in chosen_cards[:1]):
                rej.append(dict(name=c["name"], reason="независимость: alias/тот же checkpoint, что автор")); continue
            s, why = score(c, role, language, runtime, chosen_cards[:1])
            scored.append((s, c, why))
        scored.sort(key=lambda x: (-x[0], x[1]["name"]))
        if not scored:
            trace["hold"].append(dict(role=role, reason="нет доступного специалиста (HOLD), отказы: %d" % len(rej))); trace["roles"].append(dict(role=role, chosen=None, rejected=rej)); continue
        picks = scored[:topk]
        # малый бюджет адресной пробы: неизвестный кандидат с объявленной способностью (живой запрос не становится турниром всего банка)
        probe = next(((s, c, w) for s, c, w in scored[topk:] if w["n"] == 0 and w["declared"] and c["state"] != "unavailable"), None)
        if probe and used_probe < probe_budget and picks and picks[0][2]["n"] > 0:
            picks = picks + [probe]; used_probe += 1
        for s, c, w in picks:
            if c not in chosen_cards:
                chosen_cards.append(c)
        trace["roles"].append(dict(role=role, chosen=[dict(name=c["name"], state=c["state"], score=round(s, 3), family=c["family"], checkpoint=c["checkpoint"], probe=(w["n"] == 0), **w) for s, c, w in picks],
                                   rejected=rej + [dict(name=c["name"], reason="ниже по качеству/стоимости (score=%.3f)" % s) for s, c, w in scored[topk:] if (s, c, w) not in picks][:5]))
    trace["reviewer_independent"] = _review_independent(trace)
    trace["expert_packet_fields"] = ["goal", "region", "acceptance_ids", "allowed_tools", "base_commit"]   # эксперт не получает чужих целей и речи от имени NOX
    return trace


def _review_independent(trace):
    ch = {r["role"]: (r["chosen"] or []) for r in trace["roles"]}
    a = (ch.get("code") or ch.get("edit_apply") or ch.get("data_sql") or [None])[0]
    r = (ch.get("independent_review") or [None])[0]
    if not a or not r:
        return None
    return dict(author=a["name"], reviewer=r["name"], independent=(a["checkpoint"] != r["checkpoint"]), same_family=(a["family"] == r["family"]))


def expert_packet(task_packet, role):
    """Ограниченный packet для эксперта (не весь Drive-документ, не чужие цели)."""
    return dict(role=role, **{k: task_packet.get(k) for k in ("sheet_id", "desc", "files", "acceptance_ids", "allowed_tools", "base_commit")})


def coverage_report(registry):
    """Каждая запись каталога: роли, на которые она допущена, либо понятная причина HOLD (приёмка 019-V4-01)."""
    out = {}
    for n, c in registry.items():
        roles = [r for r in ROLE_FN if eligible(c, r)]
        if c["state"] == "unavailable":
            out[n] = dict(assigned=[], hold=c["why"])
        elif roles:
            out[n] = dict(assigned=roles, hold=None)
        else:
            out[n] = dict(assigned=[], hold="органы другого контура (%s): голос/гард/NLI/перевод/NER и т.п. — вне кодового назначения, подключаются своими маршрутами" % c["fn_role"])
    return out


# ---------- holder: цель, пробел, пересмотр ----------
def holder_decision(goal, missing, trace, expected):
    """Содержательное решение holder: goal, чего не хватает, кого выбрал, краткое основание, ожидаемый вклад. Хранится для оценки вклада."""
    return dict(goal=goal, missing_capability=missing, chosen=[(r["role"], [c["name"] for c in (r["chosen"] or [])]) for r in trace["roles"]],
                rationale="; ".join("%s: %s" % (r["role"], ",".join("%s(q=%s,n=%d)" % (c["name"], c["quality"] if c["quality"] is None else round(c["quality"], 2), c["n"]) for c in (r["chosen"] or []))) for r in trace["roles"]),
                expected_contribution=expected, ts=time.time())


FAIL_KINDS = {"tool_error", "contradiction", "insufficient_evidence", "no_progress", "patch_format"}


def revise(trace, registry, role, failed_name, kind, *, language="any", runtime="any"):
    """При ошибке инструмента/противоречии/недостатке доказательств/отсутствии прогресса — ДРУГОЙ профиль/семейство (не повтор того же промпта).
    -> dict(action, replacement|None, note)."""
    if kind not in FAIL_KINDS:
        raise ValueError("неизвестный вид провала " + kind)
    failed = registry[failed_name]
    penal = {c["name"] for r in trace["roles"] for c in (r["chosen"] or []) if c["name"] == failed_name}
    cand = [c for c in registry.values() if eligible(c, role) and c["state"] != "unavailable" and c["name"] not in penal and c["checkpoint"] != failed["checkpoint"]]
    scored = []
    for c in cand:
        s, w = score(c, role, language, runtime, [])
        if c["family"] != failed["family"]:
            s += 0.05                                       # смена семейства при провале — осмысленное разнообразие
        scored.append((s, c))
    scored.sort(key=lambda x: (-x[0], x[1]["name"]))
    if not scored:
        return dict(action="HOLD", replacement=None, note="замены нет: нужна адресная проба или внешняя помощь")
    rep = scored[0][1]
    return dict(action="swap_specialist", replacement=rep["name"], family_changed=(rep["family"] != failed["family"]), kind=kind,
                note="провал %s у %s: %s -> %s; повтор того же промпта не считается адаптацией" % (kind, failed_name, failed["family"], rep["family"]))


# ---------- опыт / КОМБАНК ----------
def _store(root=None):
    return (root or ROOT + "/state") + "/competence"


def record_outcome(model, role, *, task_id, receipt_id, ok, language="any", runtime="any", failure=None, verified_by=None, root=None):
    """Только ПРОВЕРЕННЫЙ outcome (есть receipt_id и verified_by — независимая проверка). Повтор квитанции игнорируется (не усиливает уверенность).
    Непроверенное -> hypotheses.jsonl, правилом не становится. -> 'recorded' | 'duplicate' | 'hypothesis'."""
    st = _store(root)
    if not receipt_id or not verified_by:
        V.jappend(st + "/hypotheses.jsonl", dict(model=model, role=role, language=language, runtime=runtime, task_id=task_id, ok=ok, failure=failure))
        return "hypothesis"
    seen = {(r.get("receipt_id"), r.get("model"), r.get("role")) for r in V.jlines(st + "/outcomes.jsonl")}
    if (receipt_id, model, role) in seen:
        return "duplicate"
    V.jappend(st + "/outcomes.jsonl", dict(model=model, role=role, language=language, runtime=runtime, task_id=task_id, receipt_id=receipt_id, ok=bool(ok), failure=failure, verified_by=verified_by))
    return "recorded"


def load_evidence(root=None):
    ev = {}
    for r in V.jlines(_store(root) + "/outcomes.jsonl"):
        k = (r["model"], r["role"], r.get("language", "any"), r.get("runtime", "any"))
        e = ev.setdefault(k, dict(s=0, f=0, receipts=[], failures=[]))
        e["s" if r["ok"] else "f"] += 1; e["receipts"].append(r["receipt_id"])
        if not r["ok"] and r.get("failure"):
            e["failures"].append(r["failure"])
    return ev


def sync_kombank(root=None):
    """Сводка проверенных компетенций -> state/kombank.json, ключ «компетенции_v4» (существующие ключи не трогаем; атомарно)."""
    ev = load_evidence(root); p = (root or ROOT + "/state") + "/kombank.json"
    data = V.jload(p, {}) or {}
    data["компетенции_v4"] = [dict(model=m, role=r, language=l, runtime=rt, successes=e["s"], failures=e["f"], confidence=round((e["s"] + e["f"]) / (e["s"] + e["f"] + 5.0), 3),
                                   last_failures=e["failures"][-3:], receipts=len(e["receipts"])) for (m, r, l, rt), e in sorted(ev.items())]
    data["обновлён"] = int(time.time())
    V.jsave_atomic(p, data)
    return len(data["компетенции_v4"])


# ---------- мост к selfwork ----------
def rank_live_models(models, registry, role="code", language="any"):
    """models: [{name,url,model,via,vram_gb}] из selfwork.code_models-подобного списка. Возвращает порядок по компетенции каталога, а не по B*0.6.
    Модель, которой нет в каталоге, остаётся кандидатом (unknown), а не отбрасывается по имени."""
    by_model = {}
    for c in registry.values():
        by_model[c["name"].lower()] = c; by_model[(c["repo"] or "").lower()] = c
    out = []
    for m in models:
        c = by_model.get((m.get("model") or "").lower()) or by_model.get((m.get("name") or "").lower())
        if c is None:
            out.append((0.0, m, dict(registry="нет в каталоге", state="unknown"))); continue
        if c["state"] == "unavailable" or not eligible(c, role):
            out.append((-1.0, m, dict(registry=c["name"], state=c["state"], skipped="не допущена к роли %s/недоступна" % role))); continue
        s, w = score(c, role, language, "any", [])
        out.append((s, m, dict(registry=c["name"], state=c["state"], **w)))
    out.sort(key=lambda x: (-x[0], x[1].get("name", "")))
    return [dict(m, _v4=info) for s, m, info in out if s >= 0.0]


if __name__ == "__main__":
    reg = build_registry()
    print(json.dumps(dict(entries=len(reg), states={s: sum(1 for c in reg.values() if c["state"] == s) for s in ("measured", "partial", "unknown", "cold", "unavailable")}), ensure_ascii=False))
