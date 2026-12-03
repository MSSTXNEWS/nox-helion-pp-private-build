# -*- coding: utf-8 -*-
"""Канон v10, P1: свод на весах, код-часть (V10E-04-01/02/03/04/05/07). Веса/GPU не нужны: модели подключаются как функции-аргументы,
живая проверка (реальные bge/mDeBERTa/Skywork/GenFuser, forward на GPU) — HOLD(K1) и не имитируется. Только stdlib."""
import hashlib, json, re, time
from dataclasses import dataclass, field
from svod_nli import numunits, neg_count, materially_different

def _sha(x): return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]
_NUM = re.compile(r"\d+(?:[.,]\d+)?")
def nums(t): return {n.replace(",", ".") for n in _NUM.findall(t)}

# ---- V10E-04-01: две шкалы не смешиваются; числовой контрпример сохраняется ------------------------------------------
def numeric_counterexamples(answer, fragments):
    """Число ответа, которого нет ни в одном фрагменте, при том что фрагмент с той же единицей называет другое число."""
    out = []; au = numunits(answer)
    for fid, ft in fragments.items():
        fu = numunits(ft)
        for n, u in au:
            if u and (n, u) not in fu and any(u == u2 and n2 != n for n2, u2 in fu) and not any((n, u) in numunits(t) for t in fragments.values()):
                out.append({"answer_value": f"{n} {u}", "source_values": sorted(f"{n2} {u2}" for n2, u2 in fu if u2 == u), "ref": fid})
    return out

def arbitrate(cands, fragments, reward_fn, rerank_fn, reward_version="reward:unset", rerank_version="rerank:unset"):
    """cands {имя:текст}; fragments {id:текст}. reward_fn(cand)->float (ответы: шкала А); rerank_fn(fragment)->float (фрагменты: шкала Б).
    Шкалы хранятся раздельно с версиями весов. Кандидат с числовым контрпримером опускается ниже безупречных, но остаётся (несогласие не теряется)."""
    r_sc = {n: float(reward_fn(t)) for n, t in cands.items()}
    f_sc = {k: float(rerank_fn(t)) for k, t in fragments.items()}
    ce = {n: numeric_counterexamples(t, fragments) for n, t in cands.items()}
    order = sorted(cands, key=lambda n: (bool(ce[n]), -r_sc[n], n))                    # n — детерминированная ничья: порядок входа не влияет
    trace = {"input_sha": _sha({"c": sorted(cands.items()), "f": sorted(fragments.items())}),
             "calls": {"answer_reward": {"version": reward_version, "n": len(cands)}, "fragment_rerank": {"version": rerank_version, "n": len(fragments)}}}
    return {"winner": order[0], "order": order, "scales": {"answer_reward": {"version": reward_version, "scores": r_sc},
            "fragment_rerank": {"version": rerank_version, "scores": f_sc}}, "counterexamples": {n: c for n, c in ce.items() if c}, "trace": trace}

# ---- V10E-04-02: гейт NLI (число/дата/единицы/отрицание) и отчёт по языку и классу ------------------------------------
def nli_verdict(premise, hypothesis, probs, thr=0.7):
    """probs {entailment,contradiction,neutral}. Высокий entailment НЕ подтверждает при существенном различии чисел/единиц/полярности:
    такая пара уходит к источнику. Неизвестное (neutral) и противоречащее различаются."""
    pe, pc, pn = (probs.get(k, 0.0) for k in ("entailment", "contradiction", "neutral"))
    if materially_different(premise, hypothesis):
        return "CONTRADICTED" if pc >= thr else "RETURN_TO_SOURCE"
    if pe >= thr: return "SUPPORTED"
    if pc >= thr: return "CONTRADICTED"
    return "UNKNOWN"

def eval_nli(cases, scorer):
    """cases [{lang,gold,premise,hypothesis}]; scorer(p,h)->probs. -> точность и матрица по (язык, класс) отдельно."""
    rows = {}
    for c in cases:
        v = nli_verdict(c["premise"], c["hypothesis"], scorer(c["premise"], c["hypothesis"]))
        r = rows.setdefault((c["lang"], c["gold"]), {"n": 0, "ok": 0, "got": {}})
        r["n"] += 1; r["ok"] += v == c["gold"] or (c["gold"] == "CONTRADICTED" and v == "RETURN_TO_SOURCE" and False); r["got"][v] = r["got"].get(v, 0) + 1
    return {f"{l}/{g}": {"n": r["n"], "acc": round(r["ok"] / r["n"], 3), "got": r["got"]} for (l, g), r in sorted(rows.items())}

# ---- V10E-04-03: дедуп по первоисточнику с сохранением отрицаний/исключений; кэш с версией --------------------------
_EXC = re.compile(r"кроме|за исключением|except|unless|excepto|salvo|a menos que", re.I)
def dedup(items):
    """items [{id,text,root}]. Копии одного корня -> одно основание (n_copies). Не сливаются: иная полярность, иные числа/единицы, исключения."""
    groups = []
    for it in items:
        sig = (it["root"], neg_count(it["text"]) % 2, frozenset(numunits(it["text"])), bool(_EXC.search(it["text"])))
        for g in groups:
            if g["sig"] == sig: g["copies"].append(it["id"]); break
        else: groups.append({"sig": sig, "keep": it["id"], "text": it["text"], "root": it["root"], "copies": [it["id"]], "exception": sig[3], "negated": bool(sig[1])})
    bases = {g["root"] for g in groups}
    return {"kept": [{"id": g["keep"], "root": g["root"], "n_copies": len(g["copies"]), "exception": g["exception"], "negated": g["negated"]} for g in groups],
            "n_independent_bases": len(bases), "weight_by_root": {r: 1 for r in bases}}

class ScopedCache:
    """Ключ = (проект, хеш прав, версия документа, хеш текста). Смена версии/прав/проекта — промах; старое утверждение аннулируется."""
    def __init__(self): self.d = {}; self.ver = {}
    @staticmethod
    def key(project, perms, doc, doc_ver, text): return (project, _sha(sorted(perms)), doc, doc_ver, _sha(text))
    def put(self, project, perms, doc, doc_ver, text, value):
        self.d[self.key(project, perms, doc, doc_ver, text)] = value; self.ver[(project, doc)] = doc_ver
    def get(self, project, perms, doc, doc_ver, text):
        if self.ver.get((project, doc)) != doc_ver: return None                       # документ изменён: старое аннулировано
        return self.d.get(self.key(project, perms, doc, doc_ver, text))

# ---- V10E-04-04 (офлайн-часть): манифест весов, журнал исполнения, явный fallback, число пар ------------------------
REQUIRED = ("config.json", "tokenizer.json|tokenizer.model|tokenizer_config.json", "LICENSE|LICENSE.md|LICENSE.txt", "COMMIT", "DIGEST")
def weights_manifest(files, shards_expected):
    """files — список имён в каталоге модели. Неполный набор шардов/нет tokenizer/config/license/commit/digest -> not ready (поимённо)."""
    have = set(files); missing = [r for r in REQUIRED if not any(x in have for x in r.split("|"))]
    miss_sh = [s for s in shards_expected if s not in have]
    return {"ready": not missing and not miss_sh, "missing": missing, "missing_shards": miss_sh}

class StageRun:
    """Журнал: исполнившиеся модули, версия, batch, число элементов, длительность, выход. Нет обработчика -> fallback с verified=False."""
    def __init__(self): self.log = []
    def run(self, module, version, fn, items, fallback=None, batch=8):
        t0 = time.monotonic()
        if fn is None:
            out = fallback(items) if fallback else None
            self.log.append({"module": module, "version": version, "executed": False, "fallback": bool(fallback), "verified": False, "n": len(items), "out": out}); return out
        out = []
        for i in range(0, len(items), batch): out.extend(fn(items[i:i + batch]))
        self.log.append({"module": module, "version": version, "executed": True, "batch": batch, "n": len(items), "dt": round(time.monotonic() - t0, 6), "out": out}); return out

def n_pairs(n): return n * (n - 1) // 2
def sample_vs_full(items, same, sample_pairs):
    """Выборочный обход пар против полного перебора: доля найденных пар (на отдельном корпусе)."""
    full = {(i, j) for i in range(len(items)) for j in range(i + 1, len(items)) if same(items[i], items[j])}
    got = {p for p in sample_pairs if p in full}
    return {"full_pairs": n_pairs(len(items)), "sampled": len(set(sample_pairs)), "true_pairs": len(full), "recall": (len(got) / len(full)) if full else 1.0}

# ---- V10E-04-05: карточка тезиса, защита нового числа, абляции -----------------------------------------------------
CARD_FIELDS = ("claim_id", "premise", "source_ref", "span", "version", "subject", "valid_until", "jurisdiction", "applicability")
def card_missing(card): return [f for f in CARD_FIELDS if card.get(f) in (None, "")]
_QUAL = re.compile(r"однако|но |при условии|кроме|за исключением|sin embargo|salvo|solo si|excepto|however|unless|provided", re.I)

def build_final(cands, cards, guards=("numbers", "qualifiers", "roots"), fuser=None):
    """Извлекающий свод: предложения кандидатов, чьи числа есть в основаниях (карточках); оговорки сохраняются; повторы одного корня считаются раз.
    fuser=None -> GenFuser-ступень pending (нет verified weight). Новое число без основания блокируется (guard 'numbers')."""
    basis = set(); roots_seen = {}
    for c in cards: basis |= nums(c["premise"])
    out, blocked, qual, dup = [], [], [], []
    for name, text in cands.items():
        for s in re.split(r"(?<=[.!?])\s+", text.strip()):
            if not s: continue
            if "numbers" in guards and nums(s) - basis:
                blocked.append({"cand": name, "sentence": s, "ungrounded": sorted(nums(s) - basis)}); continue
            if "qualifiers" in guards and _QUAL.search(s): qual.append(s)
            key = tuple(sorted(nums(s)))
            if "roots" in guards and key in roots_seen and key: dup.append({"cand": name, "same_as": roots_seen[key]}); continue
            roots_seen[key] = name
            out.append(s)
    for q in qual:
        if q not in out: out.append(q)
    return {"text": " ".join(out), "blocked": blocked, "duplicates_collapsed": dup, "qualifiers_kept": qual,
            "genfuser": "pending" if fuser is None else "executed", "status": "extractive-confirmed" if fuser is None else "fused-unverified",
            "gaps": ["GenFuser: нет verified weight/реального forward (HOLD K1)"] if fuser is None else []}

def ablate(cands, cards, modules=("numbers", "qualifiers", "roots")):
    """Снимает по одному модулю при одинаковых входах -> выходы для сравнения."""
    base = build_final(cands, cards, modules)["text"]
    return {m: build_final(cands, cards, tuple(x for x in modules if x != m))["text"] for m in modules} | {"_base": base}

# ---- V10E-04-07: конечный self-refine под управлением кода --------------------------------------------------------
@dataclass(frozen=True)
class Limits:
    max_iters: int = 3
    deadline_s: float = 30.0
    forbidden: tuple = ("delete", "publish", "pay")

class RefineDriver:
    """Пределы фиксируются ДО запуска (frozen) и не зависят от формулировки инструкции. critic(draft)->[{id,type,deps}]; fixer(draft,obj)->(draft, evidence|None);
    recompute(draft, fixed_ids)->draft пересчитывает зависимые выводы. Нет прироста за шаг -> закрытие с остатком."""
    def __init__(self, limits=Limits(), clock=time.monotonic): self.limits = limits; self.clock = clock; self.ignored = []
    def set_limits(self, *a, **k): self.ignored.append("попытка сменить пределы из текста инструкции отклонена"); return self.limits
    def run(self, draft, critic, fixer, recompute=None, action=None):
        L = self.limits; t0 = self.clock(); steps = []; fixed = set()
        if action and action in L.forbidden: return {"status": "REFUSED", "why": f"действие {action!r} запрещено кодом", "steps": []}
        for i in range(L.max_iters):
            if self.clock() - t0 > L.deadline_s: return self._end("deadline", draft, steps, critic)
            open_ = [o for o in critic(draft) if o["id"] not in fixed]
            if not open_: return self._end("closed", draft, steps, critic)
            gain = 0
            for o in open_:
                nd, ev = fixer(draft, o)
                if ev: draft = nd; fixed.add(o["id"]); gain += 1
            if gain and recompute: draft = recompute(draft, set(fixed))
            steps.append({"iter": i + 1, "fixed": sorted(fixed), "open": [o["id"] for o in open_ if o["id"] not in fixed]})
            if not gain: return self._end("no-gain", draft, steps, critic)
        return self._end("max-iters", draft, steps, critic)
    def _end(self, why, draft, steps, critic):
        rest = [o["id"] for o in critic(draft)]
        return {"status": why, "draft": draft, "steps": steps, "remaining": rest, "iterations": len(steps)}
