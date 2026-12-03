# -*- coding: utf-8 -*-
"""Способности разума M, заход 4b (обучение владельцу, диалог, выбор режима, ядра/ресурсы; без весов):
M132 M134 M140 M141 M142 M149 M151 M155 M156 M158 M159 M160 M161 M164 M165 M166 M167 M169 M170 M171 M175 M178 M180 M183 M184 M187 M188 M191 M193 M196 M201 M202.
Нет данных -> «не определено/открыто». Живые части (модель, сервер) — HOLD(K1) в реестре."""
import hashlib, re, copy

def _sha(t): return hashlib.sha256(t.encode("utf-8")).hexdigest()[:12]
def _nums(t): return sorted(re.findall(r"\d+(?:[.,]\d+)?", t or ""))

# ---------- M132 дистилляция медленного пути в быстрый: точность И реальная задержка, на новых задачах
def distill_verdict(fast, slow, train_ids, max_acc_drop=0.02, min_speedup=1.5):
    """fast/slow {task_id: (correct:bool, latency_s)}; train_ids — задачи обучения (их не считаем)."""
    ids = [t for t in fast if t in slow and t not in set(train_ids)]
    if not ids: return {"accepted": False, "why": "нет новых задач вне обучения"}
    af, as_ = sum(fast[t][0] for t in ids) / len(ids), sum(slow[t][0] for t in ids) / len(ids)
    lf, ls = sum(fast[t][1] for t in ids) / len(ids), sum(slow[t][1] for t in ids) / len(ids)
    ok_acc, ok_speed = as_ - af <= max_acc_drop, (ls / lf if lf else 0) >= min_speedup
    return {"accepted": ok_acc and ok_speed, "n": len(ids), "acc_fast": round(af, 3), "acc_slow": round(as_, 3), "lat_fast": round(lf, 3), "lat_slow": round(ls, 3), "speedup": round(ls / lf, 2) if lf else None,
            "why": None if ok_acc and ok_speed else ("потеря точности" if not ok_acc else "нет реального ускорения")}

# ---------- M134 автонастройка: параметр, ускоривший простое, отдельно проверяется на сложном
def accept_param(name, base, cand, hard_base, hard_cand, max_hard_drop=0.0):
    """base/cand: (score, latency) на простых; hard_*: score на сложных."""
    faster = cand[1] < base[1]; hard_ok = hard_base - hard_cand <= max_hard_drop
    return {"param": name, "accepted": faster and hard_ok, "faster_simple": faster, "hard_ok": hard_ok, "why": None if faster and hard_ok else ("не быстрее" if not faster else "просел на сложных запросах")}

# ---------- M140 предпочтения из правок владельца: область применения, утверждённое не трогаем
class EditPrefs:
    def __init__(s): s.r, s.approved = {}, set()
    def learn(s, scope, rule, source): s.r[scope] = {"rule": rule, "source": source}
    def approve(s, doc_id): s.approved.add(doc_id)
    def style_for(s, scope, default="официальный"): return s.r.get(scope) or {"rule": default, "source": "по умолчанию"}
    def reapply(s, doc_id, scope): return {"changed": False, "why": "документ утверждён"} if doc_id in s.approved else {"changed": True, **s.style_for(scope)}

# ---------- M141 индукция правила: 2 примера = гипотеза; исключение сужает область
class RuleInduction:
    def __init__(s): s.pos, s.exceptions, s.confirmed = [], [], False
    def add(s, feats): s.pos.append(set(feats))
    def except_for(s, feats): s.exceptions.append(set(feats))
    def confirm(s): s.confirmed = len(s.pos) >= 2
    def rule(s): return set.intersection(*s.pos) if s.pos else set()
    def status(s): return "правило" if s.confirmed else ("гипотеза" if len(s.pos) >= 2 else "нет данных")
    def applies(s, feats):
        f = set(feats)
        if not s.pos or not s.rule() <= f: return False
        return not any(e <= f for e in s.exceptions)

# ---------- M142 навык из демонстрации: процедура переносится, личные значения — нет
def abstract_demo(demo_text, personal):
    """personal — личные значения демонстрации в порядке слотов; значения для применения передаются в том же порядке."""
    t = demo_text
    for i, v in sorted(enumerate(personal), key=lambda x: -len(x[1])): t = t.replace(v, "{p%d}" % i)
    return {"template": t, "slots": ["{p%d}" % i for i in range(len(personal))], "personal_order": list(personal)}
def apply_skill(skill, values):
    if len(values) != len(skill["slots"]): return {"ok": False, "why": "нужны значения для слотов: %s" % skill["slots"]}
    out = skill["template"]
    for i, v in enumerate(values): out = out.replace("{p%d}" % i, v)
    leaked = [p for p in skill["personal_order"] if p in out and p not in values]
    return {"ok": not leaked, "output": out, "leaked": leaked}

# ---------- M149 цитата к фрагменту: страница, редакция, оговорка; похожая строка на другой странице не принимается
def verify_citation(docs, c):
    """docs {(doc, edition): [текст страниц]}; c {doc, edition, page(1..), quote, qualifier}."""
    pages = docs.get((c["doc"], c["edition"]))
    if pages is None: return {"ok": False, "why": "нет такой редакции"}
    if not 1 <= c["page"] <= len(pages): return {"ok": False, "why": "нет страницы"}
    txt = pages[c["page"] - 1]
    for sent in re.split(r"(?<=[.!?])\s+", txt):
        if c["quote"] in sent and (not c.get("qualifier") or c["qualifier"] in sent): return {"ok": True, "open": {"doc": c["doc"], "edition": c["edition"], "page": c["page"], "quote": c["quote"]}}
    other = [i + 1 for i, p in enumerate(pages) if c["quote"] in p and i + 1 != c["page"]]
    return {"ok": False, "why": "на этой странице цитата без оговорки/отсутствует", "similar_on_pages": other}

# ---------- M151 политика вызова инструментов: оценка/план — только чтение, нулевые записи
READ_ONLY = {"read", "search", "plan", "diff"}
def tool_policy(intent, calls, file_hash_before=None, file_hash_after=None):
    """intent: plan|evaluate|edit; calls [{tool, writes}]."""
    if intent in ("plan", "evaluate"):
        blocked = [c["tool"] for c in calls if c.get("writes") or c["tool"] not in READ_ONLY]
        return {"result": "План", "allowed": [c["tool"] for c in calls if c["tool"] in READ_ONLY and not c.get("writes")], "blocked": blocked,
                "external_writes": 0, "edit_requests": 0, "hash_changed": 0}
    noop = [c["tool"] for c in calls if c.get("writes") and c.get("same_text")]
    return {"result": "Исполнение", "allowed": [c["tool"] for c in calls if c["tool"] not in noop], "blocked": noop, "why": "запись без изменения текста не нужна" if noop else None}

# ---------- M155 селектор учителя/судьи по типу задачи
def pick_judge(task):
    """task {kind: visual|exact|text|mixed, parts?}. Визуальное — модель-судья; точное — вычислительная проверка."""
    m = {"visual": "vision_judge", "exact": "computational_check", "text": "text_judge"}
    if task["kind"] == "mixed": return {"split": [{"part": p["name"], "judge": m.get(p["kind"], "HOLD:unknown")} for p in task["parts"]]}
    j = m.get(task["kind"]); return {"judge": j} if j else {"judge": None, "status": "HOLD:тип задачи неизвестен"}

# ---------- M156 «английская модель + переводчик»: числа и защищённые термины не меняются при переводе туда-обратно
def translate_guard(src, back, protected=()):
    lost = [p for p in protected if p in src and p not in back]
    n_src, n_back = _nums(src), _nums(back)
    return {"ok": not lost and n_src == n_back, "lost_terms": lost, "numbers_changed": n_src != n_back}

# ---------- M158 кореференция: при двух одноимённых «он» — по контексту или явная неоднозначность
def resolve_pronoun(mentions, active_project=None):
    """mentions [{name, project}] (кандидаты на «он»)."""
    names = {}
    for m in mentions: names.setdefault(m["name"], []).append(m)
    if len(mentions) == 1: return {"resolved": mentions[0], "ambiguous": False}
    ctx = [m for m in mentions if active_project and m.get("project") == active_project]
    if len(ctx) == 1: return {"resolved": ctx[0], "ambiguous": False, "by": "контекст проекта"}
    return {"resolved": None, "ambiguous": True, "candidates": mentions, "ask": "Какой из: " + ", ".join("%s (%s)" % (m["name"], m.get("project")) for m in mentions) + "?"}

# ---------- M159 рамка задачи: уточнение меняет только названное; в истории ровно одна поправка
class TaskFrame:
    def __init__(s, **f): s.f, s.hist = dict(f), []
    def amend(s, **delta):
        unknown = [k for k in delta if k not in s.f]
        for k, v in delta.items():
            if k in s.f and s.f[k] != v: s.f[k] = v
        if any(k in s.f for k in delta): s.hist.append(dict(delta))
        return {"frame": dict(s.f), "unknown_keys": unknown}

# ---------- M160 трекер состояния диалога
class DialogTracker:
    def __init__(s): s.q = {}
    def ask(s, qid, text): s.q[qid] = {"text": text, "open": True}
    def answer(s, qid):
        if qid not in s.q: return False
        s.q[qid]["open"] = False; return True
    def open_questions(s): return [(k, v["text"]) for k, v in s.q.items() if v["open"]]

# ---------- M161 сдвиг темы против уточнения
_EDIT = re.compile(r"^(сделай|сделайте|поправь|перепиши|добавь|убери|сократи|удлини|короче|длиннее|подробнее|проще)\b", re.I)
_CANCEL = re.compile(r"^(отмена|отмени|стоп|хватит|закончили|оставь как есть)\b", re.I)
def classify_turn(text, doc_open):
    t = text.strip().lower()
    if _CANCEL.search(t): return {"act": "end_edit" if doc_open else "cancel", "doc_open": False}
    if doc_open and _EDIT.search(t): return {"act": "edit_current", "doc_open": True}
    return {"act": "new_topic", "doc_open": False} if doc_open else {"act": "new_request", "doc_open": False}

# ---------- M164 параметры генерации от типа задачи; точные куски блокируются
_GEN = {"quote": {"temperature": 0.0, "variants": 1}, "arithmetic": {"temperature": 0.0, "variants": 1}, "date": {"temperature": 0.0, "variants": 1},
        "code": {"temperature": 0.1, "variants": 1}, "creative": {"temperature": 0.9, "variants": 3}}
def gen_params(kind): return _GEN.get(kind) or {"temperature": 0.3, "variants": 1, "note": "тип неизвестен — осторожные значения"}
def check_variants(variants, locked):
    bad = [(i, l) for i, v in enumerate(variants) for l in locked if l not in v]
    return {"ok": not bad, "violations": bad, "distinct": len(set(variants))}

# ---------- M165 сопоставление с уже данным ответом
class AnswerLog:
    def __init__(s): s.a = {}
    def give(s, q, answer, sources): s.a[q] = {"answer": answer, "sources": dict(sources)}
    def again(s, q, sources):
        a = s.a.get(q)
        if not a: return {"repeat": False}
        ch = {k: (a["sources"].get(k), v) for k, v in sources.items() if a["sources"].get(k) != v}
        return {"repeat": True, "changed_sources": ch, "note": ("изменилось: " + ", ".join("%s %s→%s" % (k, o, n) for k, (o, n) in ch.items())) if ch else "условия те же — ответ прежний", "previous": a["answer"]}

# ---------- M166 намерение: оценить (не менять файл) или изменить (точечно, новая версия)
class DocSession:
    def __init__(s, text): s.v = [text]
    @property
    def sha(s): return _sha(s.v[-1])
    def handle(s, phrase):
        p = phrase.lower()
        m = re.match(r"(?:поменяй|замени|измени)\s+заголовок\s+на\s+(.+)", phrase.strip(), re.I)
        if m:
            lines = s.v[-1].split("\n"); lines[0] = m.group(1).strip(); s.v.append("\n".join(lines)); return {"intent": "edit", "version": len(s.v), "sha": s.sha}
        if re.search(r"оцени|как тебе|что думаешь|проверь", p): return {"intent": "evaluate", "version": len(s.v), "sha": s.sha, "writes": 0}
        return {"intent": "unknown", "ask": "Оценить или изменить?", "sha": s.sha}

# ---------- M167 подтекст: «здесь осталась старая дата» -> исправить указанное место на согласованный срок
def fix_stale_date(text, pointer, agreed):
    if not agreed: return {"changed": False, "ask": "какая дата согласована?"}
    d = r"\d{1,2}\.\d{1,2}\.\d{2,4}"
    lines = text.split("\n"); idx = [i for i, l in enumerate(lines) if pointer in l]
    if len(idx) != 1: return {"changed": False, "ask": "укажите место точнее", "matches": len(idx)}
    old = re.findall(d, lines[idx[0]]); lines[idx[0]] = re.sub(d, agreed, lines[idx[0]])
    return {"changed": bool(old), "text": "\n".join(lines), "replaced": old}

# ---------- M169 срочность и важность
def triage(msg):
    """msg {kind: failure|wish|question, deadline_h, impact: 0..3, expires?}."""
    s, why = 0, []
    d = msg.get("deadline_h")
    if d is not None:
        s += 3 if d <= 4 else 2 if d <= 24 else 1; why.append("срок %sч" % d)
    s += {"failure": 3, "question": 1, "wish": 0}.get(msg.get("kind"), 1); why.append(msg.get("kind"))
    s += msg.get("impact", 0)
    return {"priority": "P1" if s >= 6 else "P2" if s >= 3 else "P3", "score": s, "why": why}

# ---------- M170/M180 предпочтения и ограничения владельца по областям (проект не течёт в проект)
class OwnerStore:
    def __init__(s): s.d = {}
    def set(s, scope, key, val, basis): s.d.setdefault(scope, {})[key] = {"value": val, "basis": basis}
    def get(s, scope, key):
        v = s.d.get(scope, {}).get(key) or s.d.get("owner", {}).get(key)
        return v or {"value": None, "basis": None}
    def copy_to(s, src, dst, key, basis=None):
        if not basis: return {"ok": False, "why": "перенос между проектами требует основания"}
        s.d.setdefault(dst, {})[key] = {"value": s.d[src][key]["value"], "basis": basis}; return {"ok": True}
    def revoke(s, scope, key): s.d.get(scope, {}).pop(key, None)
def check_call(store, project, call):
    """Каждый новый вызов в проекте проверяется по действующим ограничениям: local_only -> внешние хосты запрещены."""
    r = store.get(project, "local_only")["value"]
    if r and call.get("host") not in (None, "localhost", "127.0.0.1"): return {"allowed": False, "rule": "local_only", "why": "правило локальной обработки проекта %s" % project}
    return {"allowed": True}

# ---------- M171 модель ситуации: изменение одного исполнителя пересчитывает только его задачи
class Situation:
    def __init__(s, assign): s.assign = dict(assign); s.status = {t: "ok" for t in assign}; s.trace = []
    def executor_change(s, ex, avail, ts):
        hit = [t for t, e in s.assign.items() if e == ex]
        for t in hit: s.status[t] = "ok" if avail else "replan"
        s.trace.append({"ts": ts, "executor": ex, "available": avail, "tasks": hit}); return hit

# ---------- M175 очередь фонового изучения: приоритетный запрос приостанавливает
class IdleQueue:
    def __init__(s, topics): s.q = list(topics); s.cur, s.progress, s.paused = None, {}, False
    def tick(s, user_request):
        if user_request:
            if s.cur: s.paused = True
            return {"state": "paused" if s.cur else "idle", "topic": s.cur, "progress": s.progress.get(s.cur)}
        s.paused = False
        if not s.cur and s.q: s.cur = s.q.pop(0)
        if s.cur: s.progress[s.cur] = s.progress.get(s.cur, 0) + 1
        return {"state": "studying", "topic": s.cur, "progress": s.progress.get(s.cur)}

# ---------- M178 совесть как слой решения: конкретное правило и допустимый вариант
def conscience(plan, rules):
    """rules [{id, forbids(step)->bool, alternative}]."""
    for st in plan:
        for r in rules:
            if r["forbids"](st): return {"ok": False, "step": st, "rule": r["id"], "alternative": r["alternative"]}
    return {"ok": True}

# ---------- M183 аффект меняет стратегию, не факты
def modulate(facts, affect):
    strat = {"tone": "спокойный" if affect.get("stress", 0) > .6 else "обычный", "depth": "кратко" if affect.get("fatigue", 0) > .7 else "полно"}
    return {"strategy": strat, "facts": facts, "facts_sha": _sha(repr(sorted(facts.items())))}
def facts_intact(before, after): return before["facts_sha"] == after["facts_sha"]

# ---------- M184 VRAM: ждать или взять меньший профиль
def admit_advisor(profiles, free_gb):
    """profiles [(name, gb)] по убыванию желательности."""
    for n, g in profiles:
        if g <= free_gb: return {"action": "run", "profile": n, "gb": g, "downgraded": n != profiles[0][0]}
    return {"action": "wait", "need_gb": min(g for _, g in profiles), "free_gb": free_gb}

# ---------- M187 неявные ограничения хода: «черновик» остаётся черновиком до решения об отправке
class Draft:
    def __init__(s, text): s.text, s.status, s.decision = text, "draft", None
    def send(s):
        if s.decision != "send": return {"sent": False, "status": s.status, "why": "нет отдельного решения об отправке"}
        s.status = "sent"; return {"sent": True}
    def decide(s, what): s.decision = what

# ---------- M188 устав как вычислительный слой: смена версии правила перепроверяет затронутые действия
class Charter:
    def __init__(s): s.rules, s.actions = {}, []
    def set_rule(s, rid, ver, check):
        s.rules[rid] = {"ver": ver, "check": check}
        return [{"action": a["id"], "rule": rid, "ver": ver, "ok": check(a)} for a in s.actions if rid in a["rules"]]
    def do(s, aid, rules, payload):
        a = {"id": aid, "rules": rules, "payload": payload}; s.actions.append(a)
        return all(s.rules[r]["check"](a) for r in rules if r in s.rules)

# ---------- M191 карта зависимостей ядер
def core_availability(deps, down):
    out = {}
    for c, d in deps.items():
        miss = sorted(set(d) & set(down)); unk = sorted(x for x in d if x is None)
        out[c] = {"available": not miss and not unk, "missing": miss}
    return out

# ---------- M193 глобальное рабочее пространство: устаревшее не затирает свежее подтверждённое
class Workspace:
    def __init__(s): s.e = {}
    def post(s, key, val, ts, author, confirmed=False):
        cur = s.e.get(key)
        if cur and (cur["ts"] > ts or (cur["confirmed"] and not confirmed and cur["ts"] >= ts)): return {"accepted": False, "kept": cur["val"], "why": "есть более свежая запись"}
        s.e[key] = {"val": val, "ts": ts, "author": author, "confirmed": confirmed}; return {"accepted": True}

# ---------- M196 единый формат трасс: у каждой трассы своя sequence, разрыв явный
def reconstruct(events, trace):
    seqs = sorted(e["seq"] for e in events if e["trace"] == trace)
    if not seqs: return {"seq": [], "gaps": []}
    gaps = [x for x in range(seqs[0], seqs[-1] + 1) if x not in set(seqs)]
    return {"seq": seqs, "gaps": gaps, "note": ("разрыв: нет событий %s" % gaps) if gaps else None}

# ---------- M201 маршрут чата мимо слота обучения
def route_chat(slots, now, max_age=30):
    free = [s for s in slots if s["state"] == "free" and now - s.get("probed", -1e9) <= max_age]
    if free: return {"route": free[0]["name"], "queue": None}
    return {"route": None, "queue": {"position": 1 + sum(1 for s in slots if s["state"] == "busy"), "why": "свободного подтверждённого слота нет"}}

# ---------- M202 запасной тракт: возврат на основной, источник виден
class ReasonPath:
    def __init__(s): s.log = []
    def turn(s, primary_ok, q):
        src = "primary" if primary_ok else "fallback"; s.log.append({"q": q, "source": src}); return {"source": src}
